"""El modelo de respaldo, con un cliente falso que falla a pedido."""

from types import SimpleNamespace

import pytest
from google.genai import errors

from pipeline.errores import ErrorDePipeline
from pipeline.esquema import Factura
from pipeline.modelo import Gemini


class ClienteFalso:
    """Imita cliente.models.generate_content. `fallas` dice qué código devuelve cada modelo."""

    def __init__(self, fallas: dict[str, int] | None = None) -> None:
        self.fallas = fallas or {}
        self.pedidos: list[str] = []
        self.models = self

    def generate_content(self, *, model, contents, config):
        self.pedidos.append(model)
        if model in self.fallas:
            raise errors.APIError(self.fallas[model], {'error': {'message': 'falla simulada'}})
        return SimpleNamespace(text='respuesta')


@pytest.fixture(autouse=True)
def nombres(monkeypatch):
    monkeypatch.setenv('GEMINI_MODEL', 'principal')
    monkeypatch.setenv('GEMINI_MODEL_LITE', 'barato')


def test_clasifica_el_barato():
    cliente = ClienteFalso()
    assert Gemini(cliente).clasificar('texto').modelo == 'barato'
    assert cliente.pedidos == ['barato']


@pytest.mark.parametrize('codigo', [429, 503])
def test_una_falla_pasajera_usa_el_respaldo(codigo):
    cliente = ClienteFalso({'principal': codigo})
    respuesta = Gemini(cliente).extraer('texto', Factura, 'Es una factura.')
    assert respuesta == ('respuesta', 'barato')
    assert cliente.pedidos == ['principal', 'barato']


def test_si_fallan_todos_lo_explica():
    cliente = ClienteFalso({'principal': 503, 'barato': 429})
    with pytest.raises(ErrorDePipeline, match='ningún modelo'):
        Gemini(cliente).clasificar('texto')


@pytest.mark.parametrize('codigo', [400, 404])
def test_un_pedido_mal_hecho_no_cambia_de_modelo(codigo):
    cliente = ClienteFalso({'principal': codigo})
    with pytest.raises(ErrorDePipeline, match=str(codigo)):
        Gemini(cliente).extraer('texto', Factura, 'Es una factura.')
    assert cliente.pedidos == ['principal']
