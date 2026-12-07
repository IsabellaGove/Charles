#!/usr/bin/env python3
"""Write electronics.pdf: the assembled car and its expected figures, a table of what each
electronic part is for, an overhead view with the lid off, then the wiring diagram.

Usage: python3 tools/electronics_pdf.py
Needs OpenSCAD, Pillow and reportlab.
"""
import os
import subprocess
import tempfile

from PIL import Image, ImageChops, ImageDraw
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

import wiring_diagram as wd
from electronics_data import ESTIMATE_NOTE, OVERHEAD_NOTE, PARTS, PERFORMANCE, STOPPING, STOPPING_NOTE
from render_images import OPENSCAD, VIEW, trim

OUT = os.path.join(wd.DOCS, "electronics.pdf")
BLUE = colors.Color(0.08, 0.35, 0.78)

# Labels, in diagram millimetres: (number, text, label centre, point on the part or None)
LABELS = [
    (1, "LiPo battery", (62, 376), None),
    (2, "7.5 A fuse", (178, 372), (181, 388)),
    (3, "Main switch", (234, 403), (197, 408)),
    (4, "5 V regulator", (463, 400), (505, 400)),
    (5, "Raspberry Pi 4", (632, 94), (620, 80)),
    (6, "microSD card", (574, 108), (559, 54)),
    (7, "Raspberry Pi Pico", (198, 262), (256, 228)),
    (8, "Motor driver (front)", (251, 381), (298, 381)),
    (9, "Motor driver (rear)", (359, 38), (288, 38)),
    (10, "Motor, front left", (190, 328), (190, 313)),
    (10, "Motor, front right", (420, 328), (420, 313)),
    (10, "Motor, rear left", (190, 89), (190, 106)),
    (10, "Motor, rear right", (420, 89), (420, 106)),
    (11, "47k resistor", (345, 111), (310, 113)),
    (12, "10k resistor", (345, 129), (300, 126)),
    (13, "IMU", (665, 247), (655, 231)),
    (14, "Front ToF", (613, 267), (613, 231)),
    (15, "Rear ToF", (560, 247), (571, 231)),
    (16, "E-paper display", (496, 89), (495, 71)),
    (17, "Game controller", (145, 150), None),
]


def draw_controller(im):
    """The controller, which the wiring diagram leaves out (it is not wired)."""
    d = ImageDraw.Draw(im)

    def box(x0, y0, x1, y1, r, fill):
        x0, x1, y0, y1 = x0 + 75, x1 + 75, y0 - 55, y1 - 55
        d.rounded_rectangle([wd.to_px((x0, y1)), wd.to_px((x1, y0))], radius=int(r * wd.PX), fill=fill)

    def dot(x, y, r, fill):
        x, y = x + 75, y - 55
        a, b = wd.to_px((x - r, y + r)), wd.to_px((x + r, y - r))
        d.ellipse([a, b], fill=fill)

    body, dark, light = (120, 195, 175), (45, 45, 50), (235, 235, 235)
    box(30, 218, 55, 262, 11, body)          # grips
    box(85, 218, 110, 262, 11, body)
    box(36, 236, 104, 272, 13, body)
    dot(52, 255, 7, dark)                    # sticks
    dot(83, 242, 7, dark)
    box(53, 237, 63, 241, 1, dark)           # d-pad
    box(56, 234, 60, 244, 1, dark)
    for x, y in ((90, 262), (96, 256), (84, 256), (90, 250)):
        dot(x, y, 2.6, light)


def diagram():
    base = wd.render_scene(hide=("wheels",)).convert("RGBA")
    text = wd.text
    wd.text = lambda *a, **k: None   # the numbered labels replace the part names; pin labels stay
    try:
        im, _ = wd.draw(base, hide=("wheels",))
    finally:
        wd.text = text
    wd.legend_and_notes(im)
    draw_controller(im)
    return im.convert("RGB").resize((wd.W * wd.FINAL, wd.H * wd.FINAL))


def page_diagram(c, size):
    pw, ph = size
    scale = min((pw - 36) / wd.W, (ph - 64) / wd.H)        # points per diagram mm
    ox, oy = (pw - wd.W * scale) / 2, 18
    at = lambda p: (ox + p[0] * scale, oy + p[1] * scale)

    c.setFont("Helvetica-Bold", 18)
    c.drawString(24, ph - 32, "Charles: electrical diagram")
    c.setFont("Helvetica", 9)
    c.drawRightString(pw - 24, ph - 32, "Numbers match the parts table on page 2")
    c.drawImage(ImageReader(diagram()), ox, oy, wd.W * scale, wd.H * scale)

    def note(p, s):
        c.setFillColor(colors.Color(0.3, 0.3, 0.3))
        c.setFont("Helvetica", 7.5)
        c.drawCentredString(*at(p), s)

    note((632, 131), "Pi GPIO header, enlarged")
    note((145, 138), "Bluetooth to the Pi")

    font, fs, h = "Helvetica-Bold", 8.5, 13
    for n, label, centre, target in LABELS:
        x, y = at(centre)
        w = stringWidth(label, font, fs) + h + 7
        if target:
            tx, ty = at(target)
            c.setStrokeColor(BLUE)
            c.setLineWidth(1)
            c.line(x, y, tx, ty)
            c.setFillColor(BLUE)
            c.circle(tx, ty, 2, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setStrokeColor(BLUE)
        c.setLineWidth(0.9)
        c.roundRect(x - w / 2, y - h / 2, w, h, h / 2, stroke=1, fill=1)
        c.setFillColor(BLUE)
        c.circle(x - w / 2 + h / 2, y, h / 2, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont(font, 7.5)
        c.drawCentredString(x - w / 2 + h / 2, y - 2.7, str(n))
        c.setFillColor(colors.black)
        c.setFont(font, fs)
        c.drawString(x - w / 2 + h + 3, y - 3, label)


def page_table(c, size):
    pw, ph = size
    cell = getSampleStyleSheet()["BodyText"]
    cell.fontSize, cell.leading = 9.5, 11.5
    rows = [["No.", "Part", "Qty", "What it is used for"]]
    rows += [[str(n), Paragraph(f"<b>{name}</b>", cell), str(q), Paragraph(use, cell)]
             for n, (name, q, use) in PARTS.items()]
    t = Table(rows, colWidths=[34, 220, 30, pw - 48 - 284])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"), ("ALIGN", (2, 0), (2, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(0.94, 0.95, 0.97)]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.7, 0.7, 0.72)),
    ]))
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(24, ph - 32, "Charles: electronic parts")
    _, th = t.wrapOn(c, pw - 48, ph)
    assert th <= ph - 56, "table does not fit on one page"
    t.drawOn(c, 24, ph - 44 - th)


# part numbers on the overhead view: (number, x, y) in pixels of the rendered picture
OVERHEAD_MARKS = [
    (1, 751, 396), (3, 392, 228), (4, 569, 574), (5, 827, 523), (6, 898, 551), (7, 409, 517),
    (8, 806, 244), (9, 633, 244), (10, 486, 186), (10, 951, 186), (10, 486, 606), (10, 951, 606),
    (13, 1033, 540), (14, 1055, 403), (15, 383, 330),
]


def page_picture(c, size, title, im, marks=(), footer=""):
    pw, ph = size
    scale = min(pw / im.width, (ph - 56) / im.height)
    w, h = im.width * scale, im.height * scale
    c.drawImage(ImageReader(im), (pw - w) / 2, (ph - 44 - h) / 2, w, h)
    bottom = (ph - 44 - h) / 2
    for n, x, y in marks:
        px, py = (pw - w) / 2 + x * scale, bottom + h - y * scale
        c.setFillColor(BLUE)
        c.setStrokeColor(colors.white)
        c.setLineWidth(1.5)
        c.circle(px, py, 9, stroke=1, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(px, py - 3.5, str(n))
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(24, ph - 32, title)
    c.setFont("Helvetica", 9)
    c.drawString(24, 24, footer)


def car_assembled():
    im = Image.open(os.path.join(wd.IMAGES, "assembled.png")).convert("RGB")
    return im.crop((0, 90, im.width, im.height))   # drop the picture's own title bar


def spec_table(c, rows, widths, x, top):
    t = Table(rows, colWidths=widths)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(0.94, 0.95, 0.97)]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.7, 0.7, 0.72)),
    ]))
    _, h = t.wrapOn(c, sum(widths), top)
    t.drawOn(c, x, top - h)
    return top - h


def page_first(c, size):
    """The assembled car with its expected figures underneath."""
    pw, ph = size
    im = car_assembled()
    im = im.crop((200, 0, 1200, im.height))      # trim the empty sides
    h = 310
    w = h * im.width / im.height
    c.drawImage(ImageReader(im), (pw - w) / 2, ph - 44 - h, w, h)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(24, ph - 32, "Charles")

    top = ph - 56 - h
    spec_table(c, [
        ["Expected performance", ""],
        *[list(r) for r in PERFORMANCE],
    ], [180, 160], 24, top)
    y = spec_table(c, [
        ["Speed", "Stopping distance", "Braking starts at"],
        *[list(r) for r in STOPPING],
    ], [90, 140, 140], pw - 24 - 370, top)
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 8.5)
    for i, line in enumerate(simpleSplit(STOPPING_NOTE, "Helvetica", 8.5, 270)):
        c.drawString(pw - 24 - 370, y - 14 - 11 * i, line)
    c.drawString(24, 20, ESTIMATE_NOTE)


def car_overhead():
    """Straight down with the lid off, front up."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "overhead.png")
        subprocess.run([OPENSCAD, "-o", path, "--camera=0,0,0,0,0,0,600", *VIEW, "-D", 'part="layout"',
                        "-D", 'hide=["dongle"]', os.path.join(wd.CAD, "car.scad")], check=True, capture_output=True)
        return trim(Image.open(path).convert("RGB")).rotate(90, expand=True)


def export_pictures():
    """The pictures the build guide uses, in images/overview/. Needs pdftoppm (poppler)."""
    out = os.path.join(wd.IMAGES, "overview")
    os.makedirs(out, exist_ok=True)
    car_assembled().crop((200, 0, 1200, car_assembled().height)).save(os.path.join(out, "car.png"))
    dpi = 220
    for page, name, bottom in ((3, "overhead", 40), (4, "diagram", 0)):    # bottom: points to cut off
        path = os.path.join(out, name)
        subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(page), "-l", str(page), "-singlefile", "-png",
                        OUT, path], check=True)
        im = Image.open(path + ".png").convert("RGB")
        im = im.crop((0, 44 * dpi // 72, im.width, im.height - bottom * dpi // 72))   # drop title and footer
        ink = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
        im.crop(ink).save(path + ".png")


def main():
    size = landscape(letter)
    c = canvas.Canvas(OUT, pagesize=size)
    c.setTitle("Charles: electronics")
    page_first(c, size)
    c.showPage()
    page_table(c, size)
    c.showPage()
    c.setPageSize(letter)
    overhead = car_overhead()
    # the marks are given on the unturned picture; turn them with it
    marks = [(n, y, overhead.height - x) for n, x, y in OVERHEAD_MARKS]
    page_picture(c, letter, "Charles: overhead view, lid off (front up)", overhead, marks,
                 "Numbers match the parts table on page 2. " + OVERHEAD_NOTE)
    c.showPage()
    c.setPageSize(size)
    page_diagram(c, size)
    c.save()
    print(OUT)
    export_pictures()


if __name__ == "__main__":
    main()
