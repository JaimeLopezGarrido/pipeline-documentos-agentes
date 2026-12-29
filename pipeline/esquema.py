"""La forma de los datos: qué se extrae de una factura.

Los campos que pueden no verse aceptan None. Si el esquema los exigiera siempre, el modelo
tendría que inventar un valor para cumplirlo.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, WithJsonSchema

# Decimal hace cuentas exactas con plata. Al modelo se le muestra como un número común.
Numero = Annotated[Decimal, Field(ge=0), WithJsonSchema({'type': 'number'})]


class Renglon(BaseModel):
    descripcion: str
    cantidad: Numero
    precio_unitario: Numero
    importe: Numero


class Factura(BaseModel):
    numero: str | None = Field(description='Número de factura tal como figura, con guiones')
    fecha: date | None = Field(description='Fecha de emisión en formato AAAA-MM-DD')
    proveedor: str | None = Field(description='Quien emite la factura, no quien la recibe')
    cuit_proveedor: str | None = Field(description='CUIT de quien emite la factura')
    renglones: list[Renglon]
    neto: Numero | None
    iva: Numero | None
    total: Numero | None = Field(description='Total impreso, aunque la suma no cierre')
