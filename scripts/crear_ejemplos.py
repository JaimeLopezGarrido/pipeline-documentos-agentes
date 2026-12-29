"""Crea dos facturas ficticias: un PDF correcto y una foto con el total mal.

Uso: python -m scripts.crear_ejemplos
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from pipeline.reglas import pesos

DESTINO = Path(__file__).resolve().parent.parent / 'datos' / 'ejemplos'
ENCABEZADO = ('Detalle', 'Cantidad', 'Precio unit.', 'Importe')


@dataclass(frozen=True)
class Ejemplo:
    numero: str
    fecha: str
    proveedor: str
    cuit: str
    renglones: tuple[tuple[str, int, int], ...]  # detalle, cantidad, precio
    error_total: int = 0  # diferencia que se suma a propósito al total impreso

    def datos(self) -> list[str]:
        return [
            'FACTURA A (documento ficticio)',
            f'Nro. {self.numero}',
            f'Fecha: {self.fecha}',
            f'Proveedor: {self.proveedor}',
            f'CUIT: {self.cuit}',
            'Cliente: Mayorista Demo S.A. - CUIT 30-00000003-1',
        ]

    def filas(self) -> list[tuple[str, str, str, str]]:
        return [(d, str(c), pesos(p), pesos(c * p)) for d, c, p in self.renglones]

    def totales(self) -> list[str]:
        neto = sum(c * p for _, c, p in self.renglones)
        iva = neto * 21 // 100
        return [
            f'Neto: $ {pesos(neto)}',
            f'IVA 21%: $ {pesos(iva)}',
            f'TOTAL: $ {pesos(neto + iva + self.error_total)}',
        ]


CORDILLERA = Ejemplo(
    numero='0003-00000127',
    fecha='14/12/2026',
    proveedor='Almacenes Cordillera Ficticia S.A.',
    cuit='30-00000001-5',
    renglones=(('Yerba mate 1 kg', 40, 3500), ('Aceite de girasol 1,5 L', 24, 2750), ('Harina 000 1 kg', 100, 980)),
)
LAGO = Ejemplo(
    numero='0001-00000458',
    fecha='18/12/2026',
    proveedor='Quesos del Lago Ficticia S.R.L.',
    cuit='30-00000002-3',
    renglones=(('Queso cremoso por kg', 12, 8200), ('Leche larga vida 1 L', 60, 1450)),
    error_total=18000,
)


def crear_pdf(ejemplo: Ejemplo, ruta: Path) -> None:
    pdf = FPDF()
    pdf.set_creation_date(datetime(2026, 12, 28, tzinfo=UTC))
    pdf.add_page()
    pdf.set_font('helvetica', size=12)
    for linea in ejemplo.datos():
        pdf.cell(0, 8, linea, new_x='LMARGIN', new_y='NEXT')
    pdf.ln(6)
    with pdf.table(col_widths=(5, 2, 3, 3), text_align=('LEFT', 'RIGHT', 'RIGHT', 'RIGHT')) as tabla:
        for fila in (ENCABEZADO, *ejemplo.filas()):
            tabla.row(fila)
    pdf.ln(6)
    for linea in ejemplo.totales():
        pdf.cell(0, 8, linea, align='R', new_x='LMARGIN', new_y='NEXT')
    pdf.output(str(ruta))


def crear_foto(ejemplo: Ejemplo, ruta: Path) -> None:
    hoja = Image.new('RGB', (1100, 900), (244, 241, 232))
    lapiz = ImageDraw.Draw(hoja)
    letra = ImageFont.load_default(size=26)
    y = 50
    for linea in ejemplo.datos():
        lapiz.text((60, y), linea, fill=(35, 35, 45), font=letra)
        y += 44
    y += 30
    for fila in (ENCABEZADO, *ejemplo.filas()):
        for x, texto in zip((60, 480, 640, 860), fila, strict=True):
            lapiz.text((x, y), texto, fill=(35, 35, 45), font=letra)
        y += 48
    y += 30
    for linea in ejemplo.totales():
        lapiz.text((640, y), linea, fill=(35, 35, 45), font=letra)
        y += 46
    foto = hoja.rotate(2.5, expand=True, fillcolor=(120, 105, 90), resample=Image.Resampling.BICUBIC)
    foto.filter(ImageFilter.GaussianBlur(0.8)).save(ruta, quality=75)


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    crear_pdf(CORDILLERA, DESTINO / 'factura-cordillera.pdf')
    crear_foto(LAGO, DESTINO / 'factura-lago.jpg')
    print(f'Dos facturas ficticias en {DESTINO}')


if __name__ == '__main__':
    main()
