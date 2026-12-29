"""El catálogo: qué esquema, qué indicaciones y qué reglas usa cada tipo de documento."""

from collections.abc import Callable
from typing import NamedTuple

from pydantic import BaseModel

from pipeline.esquema import Factura, OrdenDeCompra, Remito
from pipeline.reglas import revisar_factura, revisar_orden, revisar_remito


class Documento(NamedTuple):
    esquema: type[BaseModel]
    indicaciones: str
    revisar: Callable[..., list[str]]


DOCUMENTOS = {
    'factura': Documento(
        Factura,
        'Es una factura. El proveedor es quien la emite y cobra; el cliente es quien la recibe.',
        revisar_factura,
    ),
    'orden_de_compra': Documento(
        OrdenDeCompra,
        'Es una orden de compra. El cliente es quien la emite y pide mercadería, no el proveedor.',
        revisar_orden,
    ),
    'remito': Documento(
        Remito,
        'Es un remito. Importan las cantidades entregadas y quién recibió. No busques precios.',
        revisar_remito,
    ),
}
