"""Procesa documentos desde la terminal: python -m pipeline archivo.pdf otro.jpg"""

import argparse
import json
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

from pipeline.errores import ErrorDePipeline
from pipeline.grafo import crear_grafo
from pipeline.modelo import Gemini

RAIZ = Path(__file__).resolve().parent.parent
SALIDAS = RAIZ / 'salidas'
REVISION = SALIDAS / 'revision'  # la cola: lo que tiene que mirar una persona
CLAVES = ('tipo', 'motivo', 'resultado', 'problemas', 'modelos', 'datos')


def resumir(paso: str, cambios: dict) -> str:
    if paso == 'leer':
        return f'{len(cambios["texto"])} caracteres'
    if paso == 'clasificar':
        return f'{cambios["tipo"]} ({cambios["motivo"]})'
    if paso == 'validar':
        return f'{len(cambios["problemas"])} problemas'
    if paso == 'revision':
        return 'queda en la cola para una persona'
    return f'{len(cambios["datos"]["renglones"])} renglones'


def procesar(grafo, ruta: Path) -> dict:
    """Corre el grafo, muestra cada paso y devuelve el estado final."""
    estado = {}
    for modo, contenido in grafo.stream({'ruta': str(ruta)}, stream_mode=['updates', 'values']):
        if modo == 'values':
            estado = contenido
            continue
        for paso, cambios in contenido.items():
            modelo = ''.join(f' [{m}]' for m in cambios.get('modelos', {}).values())
            print(f'  ✓ {paso}: {resumir(paso, cambios)}{modelo}', flush=True)
    return estado


def guardar(ruta: Path, estado: dict) -> None:
    """Un archivo por documento. Si ya se había procesado, reemplaza el resultado anterior."""
    nombre = f'{ruta.name}.json'
    for carpeta in (SALIDAS, REVISION):
        (carpeta / nombre).unlink(missing_ok=True)
    carpeta = REVISION if estado['resultado'] == 'a_revision' else SALIDAS
    carpeta.mkdir(parents=True, exist_ok=True)
    registro = {'archivo': ruta.name} | {c: estado.get(c) for c in CLAVES}
    texto = json.dumps(registro, ensure_ascii=False, indent=2)
    (carpeta / nombre).write_text(texto + '\n', encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser(description='Clasifica documentos y los convierte en registros')
    parser.add_argument('archivos', nargs='+', help='PDF, JPG o PNG')
    args = parser.parse_args()
    load_dotenv(RAIZ / '.env')
    logging.basicConfig(level=logging.WARNING, format='  ! %(message)s')
    try:
        grafo = crear_grafo(Gemini())
    except ErrorDePipeline as e:
        print(f'✗ {e}', file=sys.stderr)
        return 1
    filas = []
    for archivo in args.archivos:
        ruta = Path(archivo)
        print(f'\n{ruta.name}', flush=True)
        try:
            estado = procesar(grafo, ruta)
        except ErrorDePipeline as e:
            print(f'  ✗ {e}', flush=True)
            filas.append((ruta.name, '-', 'error'))
            continue
        guardar(ruta, estado)
        for problema in estado['problemas']:
            print(f'  > {problema}', flush=True)
        filas.append((ruta.name, estado['tipo'], estado['resultado']))
    print()
    for nombre, tipo, resultado in (('DOCUMENTO', 'TIPO', 'RESULTADO'), *filas):
        print(f'{nombre:<28}{tipo:<18}{resultado}')
    print('\nRegistros en salidas/ y cola de revisión en salidas/revision/')
    return int(any(resultado == 'error' for *_, resultado in filas))


if __name__ == '__main__':
    sys.exit(main())
