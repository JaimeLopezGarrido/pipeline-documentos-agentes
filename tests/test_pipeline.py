"""El grafo completo con un modelo falso: sin red, sin claves y sin cupo."""

import json

import pytest

from pipeline.errores import ErrorDePipeline
from pipeline.grafo import crear_grafo
from pipeline.modelo import Respuesta

TEXTO_FACTURA = '''FACTURA A Nro. 0003-00000127 Fecha: 14/12/2026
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
TEXTO_ORDEN = '''ORDEN DE COMPRA Nro. OC-2026-0045 Fecha: 15/12/2026 Entrega: 22/12/2026
Yerba mate 1 kg | 20 | 4.200,00 | 84.000,00
TOTAL: $ 84.000,00'''
ORDEN = {
    'numero': 'OC-2026-0045',
    'fecha': '2026-12-15',
    'fecha_entrega': '2026-12-22',
    'cliente': 'Mercado Arrayan Ficticio S.R.L.',
    'cuit_cliente': '30-00000005-8',
    'renglones': [{'descripcion': 'Yerba mate 1 kg', 'cantidad': 20, 'precio_unitario': 4200, 'importe': 84000}],
    'total': 84000,
}
TEXTO_REMITO = '''REMITO R Documento no valido como factura Nro. 0002-00000981 Fecha: 21/12/2026
Yerba mate 1 kg | 40
Recibido por: Operario Demo'''
REMITO = {
    'numero': '0002-00000981',
    'fecha': '2026-12-21',
    'proveedor': 'Almacenes Cordillera Ficticia S.A.',
    'cuit_proveedor': '30-00000001-5',
    'recibido_por': 'Operario Demo',
    'renglones': [{'descripcion': 'Yerba mate 1 kg', 'cantidad': 40}],
}
EJEMPLOS = {
    'factura': (TEXTO_FACTURA, FACTURA),
    'orden_de_compra': (TEXTO_ORDEN, ORDEN),
    'remito': (TEXTO_REMITO, REMITO),
}


class ModeloFalso:
    """Clasifica siempre como `tipo` y extrae siempre `datos`."""

    def __init__(self, tipo: str = 'factura', texto: str | None = None, datos: dict | None = None) -> None:
        texto_base, datos_base = EJEMPLOS.get(tipo, EJEMPLOS['factura'])
        self.tipo = tipo
        self.texto = texto_base if texto is None else texto
        self.datos = datos_base if datos is None else datos
        self.llamadas: list[str] = []

    def transcribir(self, datos: bytes, mime: str) -> Respuesta:
        self.llamadas.append('transcribir')
        return Respuesta(self.texto, 'principal')

    def clasificar(self, texto: str) -> Respuesta:
        self.llamadas.append('clasificar')
        return Respuesta(json.dumps({'motivo': 'Lo dice el título', 'tipo': self.tipo}), 'barato')

    def extraer(self, texto: str, esquema: type, indicaciones: str) -> Respuesta:
        self.llamadas.append(esquema.__name__)
        return Respuesta(json.dumps(self.datos), 'principal')


@pytest.fixture
def archivo(tmp_path):
    ruta = tmp_path / 'documento.pdf'
    ruta.write_bytes(b'contenido de prueba')
    return str(ruta)


@pytest.mark.parametrize(
    ('tipo', 'esquema'), [('factura', 'Factura'), ('orden_de_compra', 'OrdenDeCompra'), ('remito', 'Remito')],
)
def test_cada_tipo_va_por_su_camino(archivo, tipo, esquema):
    modelo = ModeloFalso(tipo)
    eventos = list(crear_grafo(modelo).stream({'ruta': archivo}, stream_mode='updates'))
    pasos = [paso for evento in eventos for paso in evento]
    assert pasos == ['leer', 'clasificar', f'extraer_{tipo}', 'validar']
    assert modelo.llamadas == ['transcribir', 'clasificar', esquema]
    assert eventos[-1]['validar'] == {'problemas': [], 'resultado': 'validado'}


def test_guarda_que_modelo_hizo_cada_paso(archivo):
    final = crear_grafo(ModeloFalso()).invoke({'ruta': archivo})
    assert final['modelos'] == {'leer': 'principal', 'clasificar': 'barato', 'extraer': 'principal'}


@pytest.mark.parametrize(
    ('tipo', 'cambio', 'esperado'),
    [
        ('factura', {'total': 196400}, 'neto + IVA'),
        ('factura', {'neto': 150000}, 'Los renglones suman'),
        ('factura', {'cuit_proveedor': '30-00000001-9'}, 'CUIT'),
        ('factura', {'fecha': '2999-01-01'}, 'futura'),
        ('factura', {'numero': None}, 'Falta el dato: numero'),
        ('factura', {'renglones': []}, 'no tiene renglones'),
        ('orden_de_compra', {'total': 80000}, 'Los renglones suman'),
        ('orden_de_compra', {'fecha_entrega': '2026-12-01'}, 'es anterior a la orden'),
        ('remito', {'recibido_por': None}, 'Falta el dato: recibido_por'),
        ('remito', {'renglones': [{'descripcion': 'Yerba', 'cantidad': 0}]}, 'la cantidad es cero'),
    ],
)
def test_cada_regla_avisa(archivo, tipo, cambio, esperado):
    modelo = ModeloFalso(tipo, datos=EJEMPLOS[tipo][1] | cambio)
    final = crear_grafo(modelo).invoke({'ruta': archivo})
    assert final['resultado'] == 'con_problemas'
    assert any(esperado in p for p in final['problemas'])


def test_detecta_un_total_que_no_esta_en_el_documento(archivo):
    inventada = FACTURA | {'iva': 30000, 'total': 170000}  # la cuenta cierra, pero el papel dice otra cosa
    final = crear_grafo(ModeloFalso(datos=inventada)).invoke({'ruta': archivo})
    assert final['problemas'] == ['El total 170.000,00 no figura en el texto leído']


def test_lo_desconocido_va_a_revision_sin_extraer(archivo):
    modelo = ModeloFalso('desconocido')
    final = crear_grafo(modelo).invoke({'ruta': archivo})
    assert final['resultado'] == 'a_revision'
    assert final['problemas'] == ['Lo dice el título']
    assert 'datos' not in final
    assert modelo.llamadas == ['transcribir', 'clasificar']


@pytest.mark.parametrize('texto', ['', '[ilegible] ' * 20])
def test_lo_ilegible_va_a_revision_sin_clasificar(archivo, texto):
    modelo = ModeloFalso(texto=texto)
    final = crear_grafo(modelo).invoke({'ruta': archivo})
    assert (final['tipo'], final['resultado']) == ('ilegible', 'a_revision')
    assert modelo.llamadas == ['transcribir']


def test_una_etiqueta_inventada_va_a_revision(archivo):
    final = crear_grafo(ModeloFalso('presupuesto')).invoke({'ruta': archivo})
    assert (final['tipo'], final['resultado']) == ('desconocido', 'a_revision')


def test_extension_desconocida_no_llama_al_modelo():
    modelo = ModeloFalso()
    with pytest.raises(ErrorDePipeline, match='No sé leer'):
        crear_grafo(modelo).invoke({'ruta': 'planilla.xlsx'})
    assert modelo.llamadas == []


def test_json_invalido_se_explica(archivo):
    with pytest.raises(ErrorDePipeline, match='no cumple el esquema'):
        crear_grafo(ModeloFalso(datos={'numero': 5})).invoke({'ruta': archivo})
