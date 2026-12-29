"""Crea cuatro documentos ficticios para probar el ruteo.

Uso: python -m scripts.crear_ejemplos_ruteo
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DESTINO = Path(__file__).resolve().parent.parent / 'datos' / 'ejemplos'
TINTA = (35, 35, 45)


@dataclass(frozen=True)
class Ejemplo:
    encabezado: tuple[str, ...]
    tabla: tuple[tuple[str, ...], ...]
    pie: tuple[str, ...]


ORDEN = Ejemplo(
    encabezado=(
        'ORDEN DE COMPRA (documento ficticio)',
        'Nro. OC-2026-0045',
        'Fecha: 15/12/2026',
        'Fecha de entrega: 22/12/2026',
        'Cliente: Mercado Arrayan Ficticio S.R.L.',
        'CUIT: 30-00000005-8',
        'Proveedor: Mayorista Demo S.A. - CUIT 30-00000003-1',
    ),
    tabla=(
        ('Detalle', 'Cantidad', 'Precio unit.', 'Importe'),
        ('Yerba mate 1 kg', '20', '4.200,00', '84.000,00'),
        ('Fideos secos 500 g', '50', '1.100,00', '55.000,00'),
    ),
    pie=('TOTAL: $ 139.000,00',),
)
REMITO = Ejemplo(
    encabezado=(
        'REMITO R (documento ficticio)',
        'Documento no valido como factura',
        'Nro. 0002-00000981',
        'Fecha: 21/12/2026',
        'Proveedor: Almacenes Cordillera Ficticia S.A.',
        'CUIT: 30-00000001-5',
        'Cliente: Mayorista Demo S.A. - CUIT 30-00000003-1',
    ),
    tabla=(
        ('Detalle', 'Cantidad'),
        ('Yerba mate 1 kg', '40'),
        ('Aceite de girasol 1,5 L', '24'),
        ('Harina 000 1 kg', '100'),
    ),
    pie=('Recibido por: Operario Demo',),
)
PRECIOS = Ejemplo(
    encabezado=(
        'LISTA DE PRECIOS - ENERO 2027 (documento ficticio)',
        'Almacenes Cordillera Ficticia S.A.',
        'Precios sin IVA, sujetos a cambios',
    ),
    tabla=(
        ('Producto', 'Precio'),
        ('Yerba mate 1 kg', '3.700,00'),
        ('Aceite de girasol 1,5 L', '2.900,00'),
        ('Harina 000 1 kg', '1.050,00'),
    ),
    pie=('Consultas: ventas@ejemplo.com',),
)


def crear_pdf(ejemplo: Ejemplo, ruta: Path) -> None:
    pdf = FPDF()
    pdf.set_creation_date(datetime(2026, 12, 29, tzinfo=UTC))
    pdf.add_page()
    pdf.set_font('helvetica', size=12)
    for linea in ejemplo.encabezado:
        pdf.cell(0, 8, linea, new_x='LMARGIN', new_y='NEXT')
    pdf.ln(6)
    with pdf.table(text_align='LEFT') as tabla:
        for fila in ejemplo.tabla:
            tabla.row(fila)
    pdf.ln(6)
    for linea in ejemplo.pie:
        pdf.cell(0, 8, linea, new_x='LMARGIN', new_y='NEXT')
    pdf.output(str(ruta))


def crear_foto(ejemplo: Ejemplo, ruta: Path, desenfoque: float) -> None:
    hoja = Image.new('RGB', (1100, 900), (244, 241, 232))
    lapiz = ImageDraw.Draw(hoja)
    letra = ImageFont.load_default(size=26)
    y = 50
    for linea in ejemplo.encabezado:
        lapiz.text((60, y), linea, fill=TINTA, font=letra)
        y += 44
    y += 30
    for fila in ejemplo.tabla:
        for i, texto in enumerate(fila):
            lapiz.text((60 + i * 460, y), texto, fill=TINTA, font=letra)
        y += 48
    y += 30
    for linea in ejemplo.pie:
        lapiz.text((60, y), linea, fill=TINTA, font=letra)
        y += 46
    foto = hoja.rotate(-2, expand=True, fillcolor=(120, 105, 90), resample=Image.Resampling.BICUBIC)
    foto.filter(ImageFilter.GaussianBlur(desenfoque)).save(ruta, quality=75)


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    crear_pdf(ORDEN, DESTINO / 'orden-arrayan.pdf')
    crear_foto(REMITO, DESTINO / 'remito-cordillera.jpg', desenfoque=0.8)
    crear_pdf(PRECIOS, DESTINO / 'lista-precios.pdf')
    crear_foto(REMITO, DESTINO / 'foto-borrosa.jpg', desenfoque=22)
    print(f'Cuatro documentos ficticios en {DESTINO}')


if __name__ == '__main__':
    main()
