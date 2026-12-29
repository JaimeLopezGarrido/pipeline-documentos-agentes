"""Reglas del negocio: revisan en código lo que extrajo el modelo."""

import re
from datetime import UTC, date, datetime
from decimal import Decimal

from pipeline.esquema import Factura

OBLIGATORIOS = ('numero', 'fecha', 'proveedor', 'cuit_proveedor', 'neto', 'iva', 'total')
TOLERANCIA = Decimal('0.02')  # centavos de diferencia por redondeo
PESOS_CUIT = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def pesos(monto: Decimal | int) -> str:
    """1234.5 -> 1.234,50 (formato argentino)."""
    return f'{monto:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def cuit_valido(cuit: str) -> bool:
    """El último dígito de un CUIT se calcula con los otros diez."""
    digitos = [int(c) for c in cuit if c.isdigit()]
    if len(digitos) != 11:
        return False
    suma = sum(d * p for d, p in zip(digitos[:10], PESOS_CUIT, strict=True))
    return digitos[10] == (11 - suma % 11) % 11


def cierra(calculado: Decimal, impreso: Decimal) -> bool:
    return abs(calculado - impreso) <= TOLERANCIA


def figura_en(monto: Decimal, texto: str) -> bool:
    """¿El monto aparece en la transcripción? Compara solo dígitos: 1.234,50 -> 123450."""
    escritos = {re.sub(r'\D', '', n) for n in re.findall(r'\d[\d.,]*', texto)}
    formas = {re.sub(r'\D', '', f'{monto:.2f}')}
    if monto == int(monto):
        formas.add(str(int(monto)))
    return bool(formas & escritos)


def revisar(factura: Factura, texto: str, hoy: date | None = None) -> list[str]:
    """Devuelve los problemas encontrados. Lista vacía: la factura está bien."""
    hoy = hoy or datetime.now(UTC).date()
    problemas = [f'Falta el dato: {c}' for c in OBLIGATORIOS if getattr(factura, c) is None]
    if factura.cuit_proveedor and not cuit_valido(factura.cuit_proveedor):
        problemas.append(f'El CUIT {factura.cuit_proveedor} no es válido')
    if factura.fecha and factura.fecha > hoy:
        problemas.append(f'La fecha {factura.fecha} es futura')
    if not factura.renglones:
        problemas.append('La factura no tiene renglones')
    problemas += [
        f'Renglón {i}: cantidad por precio da {pesos(r.cantidad * r.precio_unitario)} y dice {pesos(r.importe)}'
        for i, r in enumerate(factura.renglones, 1)
        if not cierra(r.cantidad * r.precio_unitario, r.importe)
    ]
    suma = sum((r.importe for r in factura.renglones), Decimal(0))
    if factura.renglones and factura.neto is not None and not cierra(suma, factura.neto):
        problemas.append(f'Los renglones suman {pesos(suma)} y el neto dice {pesos(factura.neto)}')
    if factura.neto is not None and factura.iva is not None and factura.total is not None:
        esperado = factura.neto + factura.iva
        if not cierra(esperado, factura.total):
            problemas.append(f'neto + IVA da {pesos(esperado)} y el total dice {pesos(factura.total)}')
    if factura.numero and factura.numero not in texto:
        problemas.append(f'El número {factura.numero} no figura en el texto leído')
    if factura.total is not None and not figura_en(factura.total, texto):
        problemas.append(f'El total {pesos(factura.total)} no figura en el texto leído')
    return problemas
