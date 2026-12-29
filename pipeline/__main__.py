"""Procesa un documento desde la terminal: python -m pipeline archivo.pdf"""

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

from pipeline.errores import ErrorDePipeline
from pipeline.grafo import crear_grafo
from pipeline.modelo import Gemini

RAIZ = Path(__file__).resolve().parent.parent
SALIDAS = RAIZ / 'salidas'


def resumir(paso: str, cambios: dict) -> str:
    if paso == 'leer':
        return f'{len(cambios["texto"])} caracteres transcriptos'
    if paso == 'extraer':
        return f'{len(cambios["factura"]["renglones"])} renglones encontrados'
    return f'{len(cambios["problemas"])} problemas'


def procesar(ruta: str) -> dict:
    """Corre el grafo, muestra cada paso y devuelve el estado final."""
    estado = {'ruta': ruta}
    grafo = crear_grafo(Gemini())
    for evento in grafo.stream(dict(estado), stream_mode='updates'):
        for paso, cambios in evento.items():
            estado.update(cambios)
            print(f'✓ {paso}: {resumir(paso, cambios)}', flush=True)
    return estado


def main() -> int:
    parser = argparse.ArgumentParser(description='Convierte una factura en un registro validado')
    parser.add_argument('archivo', help='PDF, JPG o PNG')
    args = parser.parse_args()
    load_dotenv(RAIZ / '.env')
    try:
        estado = procesar(args.archivo)
    except ErrorDePipeline as e:
        print(f'✗ {e}', file=sys.stderr)
        return 1
    registro = {
        'archivo': Path(args.archivo).name,
        'resultado': estado['resultado'],
        'problemas': estado['problemas'],
        'factura': estado['factura'],
    }
    texto = json.dumps(registro, ensure_ascii=False, indent=2)
    SALIDAS.mkdir(exist_ok=True)
    destino = SALIDAS / f'{Path(args.archivo).stem}.json'
    destino.write_text(texto + '\n', encoding='utf-8')
    print(f'\n{texto}\n\nGuardado en salidas/{destino.name}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
