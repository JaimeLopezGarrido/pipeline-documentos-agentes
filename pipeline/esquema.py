"""La forma de los datos: qué se extrae de cada tipo de documento.

Los campos que pueden no verse aceptan None. Si el esquema los exigiera siempre, el modelo
tendría que inventar un valor para cumplirlo.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, WithJsonSchema

# Decimal hace cuentas exactas con plata. Al modelo se le muestra como un número común.
Numero = Annotated[Decimal, Field(ge=0), WithJsonSchema({'type': 'number'})]


class Clasificacion(BaseModel):
    motivo: str = Field(description='Una frase corta: qué se ve en el documento que define el tipo')
    tipo: Literal['factura', 'orden_de_compra', 'remito', 'desconocido']


class Renglon(BaseModel):
    descripcion: str
    cantidad: Numero
    precio_unitario: Numero
    importe: Numero


class RenglonRemito(BaseModel):
    descripcion: str
    cantidad: Numero


class Factura(BaseModel):
    numero: str | None = Field(description='Número de factura tal como figura, con guiones')
    fecha: date | None = Field(description='Fecha de emisión en formato AAAA-MM-DD')
    proveedor: str | None = Field(description='Quien emite la factura, no quien la recibe')
    cuit_proveedor: str | None = Field(description='CUIT de quien emite la factura')
    renglones: list[Renglon]
    neto: Numero | None
    iva: Numero | None
    total: Numero | None = Field(description='Total impreso, aunque la suma no cierre')


class OrdenDeCompra(BaseModel):
    numero: str | None = Field(description='Número de la orden tal como figura, con letras y guiones')
    fecha: date | None = Field(description='Fecha de emisión en formato AAAA-MM-DD')
    fecha_entrega: date | None = Field(description='Fecha de entrega pedida en formato AAAA-MM-DD')
    cliente: str | None = Field(description='Quien compra y emite la orden, no el proveedor')
    cuit_cliente: str | None = Field(description='CUIT de quien compra')
    renglones: list[Renglon]
    total: Numero | None = Field(description='Total impreso, aunque la suma no cierre')


class Remito(BaseModel):
    numero: str | None = Field(description='Número de remito tal como figura, con guiones')
    fecha: date | None = Field(description='Fecha de emisión en formato AAAA-MM-DD')
    proveedor: str | None = Field(description='Quien entrega la mercadería')
    cuit_proveedor: str | None = Field(description='CUIT de quien entrega')
    recibido_por: str | None = Field(description='Nombre de quien recibió la mercadería')
    renglones: list[RenglonRemito]
