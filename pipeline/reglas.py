"""Reglas del negocio: revisan en código lo que extrajo el modelo."""

import re
from datetime import UTC, datetime
from decimal import Decimal

from pipeline.esquema import Factura, OrdenDeCompra, Remito, Renglon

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


def revisar_comun(
    datos: Factura | OrdenDeCompra | Remito, texto: str, obligatorios: tuple[str, ...], cuit: str | None,
) -> list[str]:
    """Lo que se le pide a cualquier documento."""
    problemas = [f'Falta el dato: {c}' for c in obligatorios if getattr(datos, c) is None]
    if cuit and not cuit_valido(cuit):
        problemas.append(f'El CUIT {cuit} no es válido')
    if datos.fecha and datos.fecha > datetime.now(UTC).date():
        problemas.append(f'La fecha {datos.fecha} es futura')
    if not datos.renglones:
        problemas.append('El documento no tiene renglones')
    if datos.numero and datos.numero not in texto:
        problemas.append(f'El número {datos.numero} no figura en el texto leído')
    return problemas


def revisar_importes(
    renglones: list[Renglon], esperado: Decimal | None, nombre: str, total: Decimal | None, texto: str,
) -> list[str]:
    """Las cuentas de los documentos con precios. `esperado` es lo que deberían sumar los renglones."""
    problemas = [
        f'Renglón {i}: cantidad por precio da {pesos(r.cantidad * r.precio_unitario)} y dice {pesos(r.importe)}'
        for i, r in enumerate(renglones, 1)
        if not cierra(r.cantidad * r.precio_unitario, r.importe)
    ]
    suma = sum((r.importe for r in renglones), Decimal(0))
    if renglones and esperado is not None and not cierra(suma, esperado):
        problemas.append(f'Los renglones suman {pesos(suma)} y el {nombre} dice {pesos(esperado)}')
    if total is not None and not figura_en(total, texto):
        problemas.append(f'El total {pesos(total)} no figura en el texto leído')
    return problemas


def revisar_factura(f: Factura, texto: str) -> list[str]:
    obligatorios = ('numero', 'fecha', 'proveedor', 'cuit_proveedor', 'neto', 'iva', 'total')
    problemas = revisar_comun(f, texto, obligatorios, f.cuit_proveedor)
    problemas += revisar_importes(f.renglones, f.neto, 'neto', f.total, texto)
    if f.neto is not None and f.iva is not None and f.total is not None:
        esperado = f.neto + f.iva
        if not cierra(esperado, f.total):
            problemas.append(f'neto + IVA da {pesos(esperado)} y el total dice {pesos(f.total)}')
    return problemas


def revisar_orden(o: OrdenDeCompra, texto: str) -> list[str]:
    obligatorios = ('numero', 'fecha', 'fecha_entrega', 'cliente', 'cuit_cliente', 'total')
    problemas = revisar_comun(o, texto, obligatorios, o.cuit_cliente)
    problemas += revisar_importes(o.renglones, o.total, 'total', o.total, texto)
    if o.fecha and o.fecha_entrega and o.fecha_entrega < o.fecha:
        problemas.append(f'La entrega ({o.fecha_entrega}) es anterior a la orden ({o.fecha})')
    return problemas


def revisar_remito(r: Remito, texto: str) -> list[str]:
    obligatorios = ('numero', 'fecha', 'proveedor', 'cuit_proveedor', 'recibido_por')
    problemas = revisar_comun(r, texto, obligatorios, r.cuit_proveedor)
    problemas += [
        f'Renglón {i}: la cantidad es cero'
        for i, renglon in enumerate(r.renglones, 1)
        if renglon.cantidad == 0
    ]
    return problemas
