"""El pipeline como grafo de LangGraph: leer, clasificar, extraer según el tipo y validar."""

import operator
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from pipeline.documentos import DOCUMENTOS, Documento
from pipeline.errores import ErrorDePipeline
from pipeline.esquema import Clasificacion
from pipeline.modelo import Modelo

TIPOS = {'.pdf': 'application/pdf', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png'}
MAXIMO_BYTES = 10 * 1024 * 1024
MINIMO_TEXTO = 40  # con menos caracteres legibles que esto no hay un documento para clasificar


class Estado(TypedDict, total=False):
    """Lo que viaja de nodo en nodo. Cada nodo devuelve solo las claves que cambia."""

    ruta: str
    texto: str
    tipo: str  # factura, orden_de_compra, remito, desconocido o ilegible
    motivo: str
    datos: dict  # datos simples y no un objeto: más fácil de guardar más adelante
    problemas: list[str]
    resultado: Literal['validado', 'con_problemas', 'a_revision']
    modelos: Annotated[dict[str, str], operator.or_]  # qué modelo hizo cada paso: se une, no se pisa


def elegir_camino(estado: Estado) -> str:
    """El modelo pone la etiqueta; el camino lo decide este código."""
    tipo = estado['tipo']
    return f'extraer_{tipo}' if tipo in DOCUMENTOS else 'revision'


def crear_grafo(modelo: Modelo):
    """Recibe el modelo desde afuera para poder probar el grafo sin red."""

    def leer(estado: Estado) -> dict:
        ruta = Path(estado['ruta'])
        mime = TIPOS.get(ruta.suffix.lower())
        if mime is None:
            raise ErrorDePipeline(f'No sé leer {ruta.name}: usá PDF, JPG o PNG')
        if not ruta.is_file():
            raise ErrorDePipeline(f'No existe el archivo {ruta}')
        if ruta.stat().st_size > MAXIMO_BYTES:
            raise ErrorDePipeline('El archivo pesa más de 10 MB')
        r = modelo.transcribir(ruta.read_bytes(), mime)
        return {'texto': r.texto.strip(), 'modelos': {'leer': r.modelo}}

    def clasificar(estado: Estado) -> dict:
        # Compuerta: si casi no hay texto legible, no vale la pena preguntarle a un modelo
        legible = estado['texto'].replace('[ilegible]', '').strip()
        if len(legible) < MINIMO_TEXTO:
            return {'tipo': 'ilegible', 'motivo': 'No se pudo leer texto suficiente'}
        r = modelo.clasificar(estado['texto'])
        modelos = {'clasificar': r.modelo}
        try:
            c = Clasificacion.model_validate_json(r.texto)
        except ValidationError:
            motivo = 'El clasificador dio una respuesta inválida'
            return {'tipo': 'desconocido', 'motivo': motivo, 'modelos': modelos}
        return {'tipo': c.tipo, 'motivo': c.motivo, 'modelos': modelos}

    def crear_extractor(documento: Documento):
        def extraer(estado: Estado) -> dict:
            r = modelo.extraer(estado['texto'], documento.esquema, documento.indicaciones)
            try:
                datos = documento.esquema.model_validate_json(r.texto)
            except ValidationError as e:
                aviso = f'La extracción no cumple el esquema ({e.error_count()} errores)'
                raise ErrorDePipeline(aviso) from e
            return {'datos': datos.model_dump(mode='json'), 'modelos': {'extraer': r.modelo}}

        return extraer

    def validar(estado: Estado) -> dict:
        documento = DOCUMENTOS[estado['tipo']]
        problemas = documento.revisar(documento.esquema.model_validate(estado['datos']), estado['texto'])
        return {'problemas': problemas, 'resultado': 'con_problemas' if problemas else 'validado'}

    def revision(estado: Estado) -> dict:
        return {'problemas': [estado['motivo']], 'resultado': 'a_revision'}

    constructor = StateGraph(Estado)
    constructor.add_node('leer', leer)
    constructor.add_node('clasificar', clasificar)
    constructor.add_node('validar', validar)
    constructor.add_node('revision', revision)
    extractores = []
    for tipo, documento in DOCUMENTOS.items():
        nombre = f'extraer_{tipo}'
        constructor.add_node(nombre, crear_extractor(documento))
        constructor.add_edge(nombre, 'validar')
        extractores.append(nombre)
    constructor.add_edge(START, 'leer')
    constructor.add_edge('leer', 'clasificar')
    constructor.add_conditional_edges('clasificar', elegir_camino, [*extractores, 'revision'])
    constructor.add_edge('validar', END)
    constructor.add_edge('revision', END)
    return constructor.compile()
