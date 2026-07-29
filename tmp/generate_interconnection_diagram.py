from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.colors import HexColor, white, black


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "pdf" / "Esquema_Interconexion_VeriSpector_22X.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)

PAGE_W, PAGE_H = landscape(A3)

NAVY = HexColor("#17365D")
BLUE = HexColor("#1976D2")
TEAL = HexColor("#007C83")
GREEN = HexColor("#198754")
RED = HexColor("#C62828")
AMBER = HexColor("#D97706")
GRAY = HexColor("#5B6573")
LIGHT_GRAY = HexColor("#EEF2F6")
MID_GRAY = HexColor("#CBD5E1")
DARK = HexColor("#17202A")
PALE_BLUE = HexColor("#EAF4FF")
PALE_TEAL = HexColor("#E6F5F5")
PALE_GREEN = HexColor("#EAF7EF")
PALE_RED = HexColor("#FDEEEE")
PALE_AMBER = HexColor("#FFF5E5")


def text(c, value, x, y, size=8, color=DARK, font="Helvetica", align="left"):
    c.setFont(font, size)
    c.setFillColor(color)
    if align == "center":
        c.drawCentredString(x, y, value)
    elif align == "right":
        c.drawRightString(x, y, value)
    else:
        c.drawString(x, y, value)


def panel(c, x, y, w, h, title, subtitle, accent, fill=white):
    c.setStrokeColor(accent)
    c.setFillColor(fill)
    c.setLineWidth(1.2)
    c.roundRect(x, y, w, h, 10, fill=1, stroke=1)
    c.setFillColor(accent)
    c.roundRect(x, y + h - 39, w, 39, 10, fill=1, stroke=0)
    c.rect(x, y + h - 39, w, 10, fill=1, stroke=0)
    text(c, title, x + 14, y + h - 22, 11, white, "Helvetica-Bold")
    text(c, subtitle, x + 14, y + h - 34, 7, white)


def section(c, x, y, w, h, heading, fill):
    c.setFillColor(fill)
    c.setStrokeColor(MID_GRAY)
    c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
    text(c, heading, x + 9, y + h - 15, 7, GRAY, "Helvetica-Bold")


def terminal(c, x, y, w, label, description, fill=LIGHT_GRAY):
    c.setFillColor(fill)
    c.setStrokeColor(MID_GRAY)
    c.roundRect(x, y, w, 23, 3, fill=1, stroke=1)
    text(c, label, x + 7, y + 9, 8, DARK, "Helvetica-Bold")
    text(c, description, x + 50, y + 9, 6.6, GRAY)


def wire(c, points, color, label=None, label_xy=None, width=2.0, arrow=None):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.setLineJoin(1)
    path = c.beginPath()
    path.moveTo(points[0][0], points[0][1])
    for px, py in points[1:]:
        path.lineTo(px, py)
    c.drawPath(path, stroke=1, fill=0)
    if arrow:
        x1, y1 = points[-2]
        x2, y2 = points[-1]
        if abs(x2 - x1) >= abs(y2 - y1):
            sign = 1 if x2 > x1 else -1
            c.line(x2, y2, x2 - 7 * sign, y2 + 4)
            c.line(x2, y2, x2 - 7 * sign, y2 - 4)
        else:
            sign = 1 if y2 > y1 else -1
            c.line(x2, y2, x2 + 4, y2 - 7 * sign)
            c.line(x2, y2, x2 - 4, y2 - 7 * sign)
    if label and label_xy:
        c.setFillColor(white)
        c.roundRect(label_xy[0] - 3, label_xy[1] - 3, len(label) * 4.0 + 7, 12, 2, fill=1, stroke=0)
        text(c, label, label_xy[0], label_xy[1], 6.7, color, "Helvetica-Bold")


def note(c, x, y, w, number, value):
    c.setFillColor(NAVY)
    c.circle(x + 8, y + 7, 7, fill=1, stroke=0)
    text(c, str(number), x + 8, y + 4.3, 7, white, "Helvetica-Bold", "center")
    text(c, value, x + 22, y + 3.5, 7.3, DARK)


def draw_tower(c, x, y):
    c.setStrokeColor(DARK)
    c.setLineWidth(1)
    c.setFillColor(RED)
    c.circle(x + 18, y + 48, 13, fill=1, stroke=1)
    c.setFillColor(GREEN)
    c.circle(x + 18, y + 22, 13, fill=1, stroke=1)
    c.setFillColor(GRAY)
    c.roundRect(x + 8, y, 20, 7, 2, fill=1, stroke=1)
    text(c, "BALIZA", x + 45, y + 31, 8, DARK, "Helvetica-Bold")
    text(c, "R4 verde / R5 roja", x + 45, y + 19, 7, GRAY)


def draw_mac(c, x, y, w, h):
    panel(c, x, y, w, h, "MAC", "Equipo de vision", NAVY, PALE_BLUE)
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.2)
    c.roundRect(x + 42, y + 60, w - 84, 58, 5, fill=0, stroke=1)
    c.line(x + 58, y + 48, x + w - 58, y + 48)
    c.line(x + 70, y + 48, x + 58, y + 40)
    c.line(x + w - 70, y + 48, x + w - 58, y + 40)
    text(c, "MEK 22X", x + w / 2, y + 85, 9, NAVY, "Helvetica-Bold", "center")
    text(c, "Marantz - software de vision", x + w / 2, y + 72, 6.7, GRAY, align="center")
    text(c, "Inicio de inspeccion desde teclado", x + w / 2, y + 61, 6.4, GRAY, align="center")
    text(c, "USB", x + w / 2, y + 24, 8, NAVY, "Helvetica-Bold", "center")


def build():
    c = canvas.Canvas(str(OUT), pagesize=(PAGE_W, PAGE_H), pageCompression=1)
    c.setTitle("Esquema de interconexion VeriSpector 22X - Conveyor")
    c.setAuthor("AB Electronic")
    c.setSubject("Plano funcional de interconexion PLC, Ardbox y VeriSpector 22X")

    # Marco y cabecera.
    c.setFillColor(white)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    c.setFillColor(NAVY)
    c.rect(0, PAGE_H - 84, PAGE_W, 84, fill=1, stroke=0)
    text(c, "ESQUEMA ELECTRICO DE INTERCONEXION", 34, PAGE_H - 37, 20, white, "Helvetica-Bold")
    text(c, "VERISPECTOR 22X - CONVEYOR", 34, PAGE_H - 57, 11, HexColor("#DCEBFA"), "Helvetica-Bold")
    text(c, "Plano funcional | Revision A | 29/07/2026", PAGE_W - 34, PAGE_H - 52, 8, white, align="right")

    # Titulos de zona.
    text(c, "INTERFAZ DE MAQUINA", 44, 710, 8, GRAY, "Helvetica-Bold")
    text(c, "COMUNICACION CON SISTEMA DE VISION", 755, 710, 8, GRAY, "Helvetica-Bold")

    # PLC Panasonic.
    plc_x, plc_y, plc_w, plc_h = 42, 250, 278, 420
    panel(c, plc_x, plc_y, plc_w, plc_h, "PLC PANASONIC FP0R-C16T", "Control del conveyor", NAVY)
    section(c, plc_x + 16, plc_y + 210, plc_w - 32, 130, "SEÑALES DE LA INTERFAZ", PALE_BLUE)
    terminal(c, plc_x + 31, plc_y + 278, 215, "Y3", "Solicitud de inspeccion", PALE_BLUE)
    terminal(c, plc_x + 31, plc_y + 244, 215, "X6", "PASS / autorizar avance", PALE_GREEN)
    section(c, plc_x + 16, plc_y + 63, plc_w - 32, 114, "REFERENCIAS DEL CONVEYOR", LIGHT_GRAY)
    text(c, "X7  Sensor PCB intermedio", plc_x + 30, plc_y + 135, 7.3, DARK)
    text(c, "Y3  Indicador PASS reutilizado como solicitud", plc_x + 30, plc_y + 119, 7.3, DARK)
    text(c, "X6  Entrada PASS del conveyor", plc_x + 30, plc_y + 103, 7.3, DARK)
    text(c, "Fuente existente: +24 VDC / 0 V", plc_x + 30, plc_y + 78, 7.3, AMBER, "Helvetica-Bold")
    text(c, "Consultar bornes del cuadro antes de intervenir.", plc_x + 30, plc_y + 38, 6.6, GRAY)
    text(c, "No modifica la cadena de seguridad.", plc_x + 30, plc_y + 25, 6.6, GRAY)

    # Ardbox.
    ar_x, ar_y, ar_w, ar_h = 422, 190, 310, 480
    panel(c, ar_x, ar_y, ar_w, ar_h, "ARDBOX RELAY HF+", "Industrial Shields | IS.AB20REL.HF+", TEAL, PALE_TEAL)
    section(c, ar_x + 18, ar_y + 294, ar_w - 36, 110, "ENTRADAS Y RELES", white)
    terminal(c, ar_x + 34, ar_y + 364, 240, "I0.1", "Entrada desde PLC Y3", PALE_BLUE)
    terminal(c, ar_x + 34, ar_y + 331, 240, "R1", "Contacto de rele hacia PLC X6", PALE_GREEN)
    terminal(c, ar_x + 34, ar_y + 298, 240, "R4", "Baliza verde", PALE_GREEN)
    terminal(c, ar_x + 34, ar_y + 265, 240, "R5", "Baliza roja", PALE_RED)
    section(c, ar_x + 18, ar_y + 95, ar_w - 36, 130, "PUERTO TTL SOFTWARE", white)
    terminal(c, ar_x + 34, ar_y + 174, 240, "MISO / 14", "RX - recibe desde TXD", PALE_TEAL)
    terminal(c, ar_x + 34, ar_y + 141, 240, "SCK / 15", "TX - envia hacia RXD", PALE_TEAL)
    terminal(c, ar_x + 34, ar_y + 108, 240, "GND", "Referencia comun de comunicaciones", LIGHT_GRAY)
    text(c, "Alimentacion Ardbox: 24 VDC / GND", ar_x + 34, ar_y + 57, 7.3, AMBER, "Helvetica-Bold")
    text(c, "Configuracion serie: 19200, 8N1, sin flow control", ar_x + 34, ar_y + 39, 7, GRAY)

    # Adaptador TTL.
    ad_x, ad_y, ad_w, ad_h = 790, 332, 144, 258
    panel(c, ad_x, ad_y, ad_w, ad_h, "USB A TTL", "Adaptador Waveshare", TEAL, PALE_TEAL)
    text(c, "Selector: TTL 5 V", ad_x + ad_w / 2, ad_y + 174, 10, TEAL, "Helvetica-Bold", "center")
    section(c, ad_x + 16, ad_y + 55, ad_w - 32, 94, "BORNES TTL", white)
    terminal(c, ad_x + 27, ad_y + 116, 90, "TXD", "", PALE_TEAL)
    terminal(c, ad_x + 27, ad_y + 86, 90, "RXD", "", PALE_TEAL)
    terminal(c, ad_x + 27, ad_y + 56, 90, "GND", "", LIGHT_GRAY)
    c.setFillColor(PALE_AMBER)
    c.setStrokeColor(AMBER)
    c.roundRect(ad_x + 16, ad_y + 17, ad_w - 32, 25, 4, fill=1, stroke=1)
    text(c, "VCC: SIN CONECTAR", ad_x + ad_w / 2, ad_y + 26, 7, AMBER, "Helvetica-Bold", "center")

    # Mac.
    mac_x, mac_y, mac_w, mac_h = 992, 382, 160, 200
    draw_mac(c, mac_x, mac_y, mac_w, mac_h)

    # Baliza.
    tower_x, tower_y = 798, 210
    draw_tower(c, tower_x, tower_y)

    # Fuente 24VDC de referencia.
    ps_x, ps_y, ps_w, ps_h = 82, 144, 238, 62
    panel(c, ps_x, ps_y, ps_w, ps_h, "ALIMENTACION EXISTENTE", "Referencia de cuadro", AMBER, PALE_AMBER)
    text(c, "+24 VDC", ps_x + 28, ps_y + 12, 10, AMBER, "Helvetica-Bold")
    text(c, "0 V", ps_x + 155, ps_y + 12, 10, AMBER, "Helvetica-Bold")

    # Cables PLC - Ardbox.
    wire(c, [(plc_x + plc_w, plc_y + 289), (370, plc_y + 289), (370, ar_y + 375), (ar_x, ar_y + 375)], BLUE,
         "Y3 -> I0.1", (333, plc_y + 298), 2.3, "right")
    wire(c, [(ar_x, ar_y + 342), (385, ar_y + 342), (385, plc_y + 255), (plc_x + plc_w, plc_y + 255)], GREEN,
         "R1 -> X6", (340, plc_y + 264), 2.3, "left")

    # Cables Ardbox - baliza.
    wire(c, [(ar_x + ar_w, ar_y + 309), (759, ar_y + 309), (759, tower_y + 22), (tower_x + 5, tower_y + 22)], GREEN,
         "R4", (748, ar_y + 318), 2.0, "right")
    wire(c, [(ar_x + ar_w, ar_y + 276), (775, ar_y + 276), (775, tower_y + 48), (tower_x + 5, tower_y + 48)], RED,
         "R5", (765, ar_y + 285), 2.0, "right")

    # Cables TTL.
    text(c, "TTL 5 V - 3 hilos", 790, 611, 7, TEAL, "Helvetica-Bold", "center")
    wire(c, [(ar_x + ar_w, ar_y + 185), (758, ar_y + 185), (758, ad_y + 127), (ad_x, ad_y + 127)], TEAL,
         width=2.1, arrow="left")
    wire(c, [(ad_x, ad_y + 97), (773, ad_y + 97), (773, ar_y + 152), (ar_x + ar_w, ar_y + 152)], TEAL,
         width=2.1, arrow="right")
    wire(c, [(ar_x + ar_w, ar_y + 119), (742, ar_y + 119), (742, ad_y + 67), (ad_x, ad_y + 67)], GRAY,
         width=1.5, arrow="left")

    # USB Mac-adaptador.
    wire(c, [(ad_x + ad_w, ad_y + 203), (960, ad_y + 203), (960, mac_y + 102), (mac_x, mac_y + 102)], NAVY,
         "USB", (950, ad_y + 212), 2.3, "right")

    # Alimentacion de referencia.
    wire(c, [(ps_x + 64, ps_y + ps_h), (ps_x + 64, 229), (plc_x + 64, 229), (plc_x + 64, plc_y)], AMBER,
         "+24 VDC", (151, 230), 1.8, "up")
    wire(c, [(ps_x + 166, ps_y + ps_h), (ps_x + 166, 216), (ar_x + 32, 216), (ar_x + 32, ar_y)], AMBER,
         "0 V / GND", (286, 225), 1.8, "up")

    # Leyenda y notas.
    legend_y = 72
    c.setStrokeColor(MID_GRAY)
    c.setFillColor(LIGHT_GRAY)
    c.roundRect(32, legend_y, 1130, 53, 6, fill=1, stroke=1)
    text(c, "LEYENDA", 46, legend_y + 35, 8, NAVY, "Helvetica-Bold")
    wire(c, [(112, legend_y + 37), (145, legend_y + 37)], BLUE, width=2.3)
    text(c, "Solicitud PLC", 151, legend_y + 33, 7, GRAY)
    wire(c, [(249, legend_y + 37), (282, legend_y + 37)], GREEN, width=2.3)
    text(c, "PASS / baliza verde", 288, legend_y + 33, 7, GRAY)
    wire(c, [(428, legend_y + 37), (461, legend_y + 37)], RED, width=2.3)
    text(c, "Baliza roja", 467, legend_y + 33, 7, GRAY)
    wire(c, [(552, legend_y + 37), (585, legend_y + 37)], TEAL, width=2.3)
    text(c, "Datos TTL", 591, legend_y + 33, 7, GRAY)
    wire(c, [(670, legend_y + 37), (703, legend_y + 37)], AMBER, width=2.3)
    text(c, "24 VDC / 0 V", 709, legend_y + 33, 7, GRAY)
    note(c, 802, legend_y + 13, 330, 1, "Plano de interconexion funcional; verificar bornes y tensiones en maquina.")
    note(c, 802, legend_y - 3, 330, 2, "No utilizar como plano de seguridad ni alterar cableado sin autorizacion.")

    # Cajetin.
    c.setStrokeColor(NAVY)
    c.setLineWidth(1)
    c.rect(PAGE_W - 272, 16, 240, 38, fill=0, stroke=1)
    text(c, "Documento: VIS-EL-001", PAGE_W - 260, 40, 7, NAVY, "Helvetica-Bold")
    text(c, "Revision: A", PAGE_W - 260, 27, 7, DARK)
    text(c, "Pagina 1 de 1", PAGE_W - 42, 27, 7, DARK, align="right")
    text(c, "Estado: para verificacion en maquina", PAGE_W - 42, 40, 7, DARK, align="right")

    c.showPage()
    c.save()


if __name__ == "__main__":
    build()
