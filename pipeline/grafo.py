"""El pipeline como grafo de LangGraph: leer -> extraer -> validar."""

from pathlib import Path
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from pipeline.errores import ErrorDePipeline
from pipeline.esquema import Factura
from pipeline.modelo import Modelo
from pipeline.reglas import revisar

TIPOS = {'.pdf': 'application/pdf', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png'}
MAXIMO_BYTES = 10 * 1024 * 1024
MINIMO_TEXTO = 40  # con menos caracteres que esto no hay una factura


class Estado(TypedDict, total=False):
    """Lo que viaja de nodo en nodo. Cada nodo devuelve solo las claves que cambia."""

    ruta: str
    texto: str
    factura: dict  # datos simples y no un objeto: más fácil de guardar más adelante
    problemas: list[str]
    resultado: Literal['validado', 'con_problemas']


def crear_grafo(modelo: Modelo):
    """Recibe el modelo desde afuera para poder probar el grafo sin red."""

    def leer(estado: Estado) -> dict:
        ruta = Path(estado['ruta'])
        mime = TIPOS.get(ruta.suffix.lower())
        if mime is None:
            raise ErrorDePipeline(f'No sé leer archivos {ruta.suffix or "sin extensión"}: usá PDF, JPG o PNG')
        if not ruta.is_file():
            raise ErrorDePipeline(f'No existe el archivo {ruta}')
        if ruta.stat().st_size > MAXIMO_BYTES:
            raise ErrorDePipeline('El archivo pesa más de 10 MB')
        texto = modelo.transcribir(ruta.read_bytes(), mime).strip()
        # Compuerta: sin texto no tiene sentido pagar la segunda llamada
        if len(texto) < MINIMO_TEXTO:
            raise ErrorDePipeline('No pude leer texto en el documento')
        return {'texto': texto}

    def extraer(estado: Estado) -> dict:
        try:
            factura = Factura.model_validate_json(modelo.extraer(estado['texto']))
        except ValidationError as e:
            raise ErrorDePipeline(f'La extracción no cumple el esquema ({e.error_count()} errores)') from e
        return {'factura': factura.model_dump(mode='json')}

    def validar(estado: Estado) -> dict:
        problemas = revisar(Factura.model_validate(estado['factura']), estado['texto'])
        return {'problemas': problemas, 'resultado': 'con_problemas' if problemas else 'validado'}

    constructor = StateGraph(Estado)
    constructor.add_node('leer', leer)
    constructor.add_node('extraer', extraer)
    constructor.add_node('validar', validar)
    constructor.add_edge(START, 'leer')
    constructor.add_edge('leer', 'extraer')
    constructor.add_edge('extraer', 'validar')
    constructor.add_edge('validar', END)
    return constructor.compile()
