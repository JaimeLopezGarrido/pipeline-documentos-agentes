"""El grafo completo con un modelo falso: sin red, sin claves y sin cupo."""

import json

import pytest

from pipeline.errores import ErrorDePipeline
from pipeline.grafo import crear_grafo

TEXTO = '''FACTURA A Nro. 0003-00000127 Fecha: 14/12/2026
Yerba mate 1 kg | 40 | 3.500,00 | 140.000,00
Neto: $ 140.000,00 IVA 21%: $ 29.400,00 TOTAL: $ 169.400,00'''
FACTURA = {
    'numero': '0003-00000127',
    'fecha': '2026-12-14',
    'proveedor': 'Almacenes Cordillera Ficticia S.A.',
    'cuit_proveedor': '30-00000001-5',
    'renglones': [{'descripcion': 'Yerba mate 1 kg', 'cantidad': 40, 'precio_unitario': 3500, 'importe': 140000}],
    'neto': 140000,
    'iva': 29400,
    'total': 169400,
}


class ModeloFalso:
    def __init__(self, texto: str = TEXTO, salida: str | None = None) -> None:
        self.texto = texto
        self.salida = json.dumps(FACTURA) if salida is None else salida
        self.llamadas: list[str] = []

    def transcribir(self, datos: bytes, mime: str) -> str:
        self.llamadas.append(mime)
        return self.texto

    def extraer(self, texto: str) -> str:
        self.llamadas.append('extraer')
        return self.salida


@pytest.fixture
def archivo(tmp_path):
    ruta = tmp_path / 'factura.pdf'
    ruta.write_bytes(b'contenido de prueba')
    return str(ruta)


def test_factura_correcta_queda_validada(archivo):
    modelo = ModeloFalso()
    final = crear_grafo(modelo).invoke({'ruta': archivo})
    assert final['resultado'] == 'validado'
    assert final['problemas'] == []
    assert modelo.llamadas == ['application/pdf', 'extraer']


def test_los_pasos_van_en_orden(archivo):
    eventos = crear_grafo(ModeloFalso()).stream({'ruta': archivo}, stream_mode='updates')
    assert [paso for evento in eventos for paso in evento] == ['leer', 'extraer', 'validar']


@pytest.mark.parametrize(
    ('cambio', 'esperado'),
    [
        ({'total': 196400}, 'neto + IVA'),
        ({'neto': 150000}, 'Los renglones suman'),
        ({'cuit_proveedor': '30-00000001-9'}, 'CUIT'),
        ({'fecha': '2999-01-01'}, 'futura'),
        ({'numero': None}, 'Falta el dato: numero'),
        ({'renglones': []}, 'no tiene renglones'),
    ],
)
def test_cada_regla_avisa(archivo, cambio, esperado):
    modelo = ModeloFalso(salida=json.dumps(FACTURA | cambio))
    final = crear_grafo(modelo).invoke({'ruta': archivo})
    assert final['resultado'] == 'con_problemas'
    assert any(esperado in p for p in final['problemas'])


def test_detecta_un_total_que_no_esta_en_el_documento(archivo):
    inventada = FACTURA | {'iva': 30000, 'total': 170000}  # la cuenta cierra, pero el papel dice otra cosa
    final = crear_grafo(ModeloFalso(salida=json.dumps(inventada))).invoke({'ruta': archivo})
    assert final['problemas'] == ['El total 170.000,00 no figura en el texto leído']


def test_sin_texto_no_hace_la_segunda_llamada(archivo):
    modelo = ModeloFalso(texto='')
    with pytest.raises(ErrorDePipeline, match='No pude leer'):
        crear_grafo(modelo).invoke({'ruta': archivo})
    assert modelo.llamadas == ['application/pdf']


def test_extension_desconocida_no_llama_al_modelo():
    modelo = ModeloFalso()
    with pytest.raises(ErrorDePipeline, match='No sé leer'):
        crear_grafo(modelo).invoke({'ruta': 'planilla.xlsx'})
    assert modelo.llamadas == []


def test_json_invalido_se_explica(archivo):
    with pytest.raises(ErrorDePipeline, match='no cumple el esquema'):
        crear_grafo(ModeloFalso(salida='{"numero": 5}')).invoke({'ruta': archivo})
