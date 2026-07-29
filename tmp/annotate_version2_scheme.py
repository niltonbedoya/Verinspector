from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Version 2 ARDUINO MEK.pdf"
OUTPUT = ROOT / "output" / "pdf" / "Version_2_ARDUINO_MEK_Esquema_Comentado.pdf"

BLUE = HexColor("#126CC2")
GREEN = HexColor("#168A4D")
RED = HexColor("#C62828")
TEAL = HexColor("#007C83")
AMBER = HexColor("#C66B00")
NAVY = HexColor("#17365D")
GRAY = HexColor("#4B5563")
LIGHT = HexColor("#F7FAFC")


def label(c, x, y, value, color, size=6.2):
    width = c.stringWidth(value, "Helvetica-Bold", size) + 10
    c.setFillColor(white)
    c.setStrokeColor(color)
    c.setLineWidth(0.55)
    c.roundRect(x, y, width, 13, 3, fill=1, stroke=1)
    c.setFillColor(color)
    c.setFont("Helvetica-Bold", size)
    c.drawString(x + 5, y + 4, value)


def arrow(c, points, color, width=2.0):
    # Blanco debajo del trazo para separar visualmente la conexion de las lineas antiguas.
    c.setStrokeColor(white)
    c.setLineWidth(width + 3.4)
    path = c.beginPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    c.drawPath(path, stroke=1, fill=0)

    c.setStrokeColor(color)
    c.setLineWidth(width)
    path = c.beginPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    c.drawPath(path, stroke=1, fill=0)

    x1, y1 = points[-2]
    x2, y2 = points[-1]
    if abs(x2 - x1) >= abs(y2 - y1):
        sign = 1 if x2 > x1 else -1
        c.line(x2, y2, x2 - 6 * sign, y2 + 3.5)
        c.line(x2, y2, x2 - 6 * sign, y2 - 3.5)
    else:
        sign = 1 if y2 > y1 else -1
        c.line(x2, y2, x2 + 3.5, y2 - 6 * sign)
        c.line(x2, y2, x2 - 3.5, y2 - 6 * sign)


def add_legend(c, page_w, page_h):
    x, y, w, h = 34, page_h - 100, 286, 73
    c.setFillColor(LIGHT)
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.9)
    c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 7.4)
    c.drawString(x + 10, y + h - 14, "CONEXIONES PRINCIPALES")
    lines = [
        (BLUE, "1  Y3 -> I0.1  Solicitud de inspeccion"),
        (GREEN, "2  R1 -> X6  PASS / avance de PCB"),
        (TEAL, "3  TTL 5 V  TXD/RXD/GND con Mac"),
        (RED, "4  R4 verde / R5 roja  Baliza"),
    ]
    for index, (color, value) in enumerate(lines):
        row_y = y + h - 29 - index * 12
        c.setStrokeColor(color)
        c.setLineWidth(2.4)
        c.line(x + 11, row_y + 2, x + 25, row_y + 2)
        c.setFillColor(GRAY)
        c.setFont("Helvetica", 6.5)
        c.drawString(x + 32, row_y, value)


def build_overlay(page_w, page_h):
    stream = BytesIO()
    c = canvas.Canvas(stream, pagesize=(page_w, page_h))

    add_legend(c, page_w, page_h)

    # 1. Solicitud de captura: PLC Y3 -> I0.1 del Ardbox.
    arrow(c, [(226, 220), (151, 220), (151, 416), (179, 416)], BLUE)
    label(c, 121, 298, "Y3 -> I0.1", BLUE)

    # 2. Confirmacion PASS: rele R1 del Ardbox -> entrada X6 del PLC.
    arrow(c, [(454, 402), (402, 402), (402, 195), (276, 195)], GREEN)
    label(c, 330, 347, "R1 -> X6  PASS", GREEN)

    # 3. Comunicacion TTL entre el adaptador USB y el Ardbox.
    arrow(c, [(330, 430), (370, 430), (370, 473), (454, 473)], TEAL, 1.8)
    arrow(c, [(454, 456), (385, 456), (385, 415), (330, 415)], TEAL, 1.8)
    arrow(c, [(330, 400), (398, 400), (398, 440), (454, 440)], GRAY, 1.3)
    label(c, 333, 487, "TTL 5 V: TXD->MISO / RXD->SCK / GND", TEAL, 5.8)
    label(c, 318, 384, "VCC: no conectar", AMBER, 6.0)

    # 4. Baliza: los dos reles del Ardbox se distinguen por color.
    arrow(c, [(180, 481), (226, 481), (226, 447), (235, 447)], GREEN, 1.8)
    arrow(c, [(180, 468), (243, 468), (243, 458), (235, 458)], RED, 1.8)
    label(c, 142, 494, "R4 verde / R5 roja", RED)

    # Comentarios breves en las zonas libres del esquema original.
    label(c, 302, 178, "Solo B01 activa PASS", GREEN)
    label(c, 333, 510, "Mac: MEK 22X a 19200, 8N1, CR", TEAL, 5.7)

    c.showPage()
    c.save()
    stream.seek(0)
    return PdfReader(stream).pages[0]


def main():
    source_reader = PdfReader(str(SOURCE))
    first_page = source_reader.pages[0]
    box = first_page.mediabox
    page_w = float(box.width)
    page_h = float(box.height)

    first_page.merge_page(build_overlay(page_w, page_h))

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    writer = PdfWriter()
    writer.add_page(first_page)
    for page in source_reader.pages[1:]:
        writer.add_page(page)
    with OUTPUT.open("wb") as file:
        writer.write(file)

    # Comprobacion basica del documento creado.
    check = PdfReader(str(OUTPUT))
    if len(check.pages) != len(source_reader.pages):
        raise RuntimeError("El PDF generado no conserva todas las paginas del original.")


if __name__ == "__main__":
    main()
