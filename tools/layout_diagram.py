#!/usr/bin/env python3
"""Render images/layout.png (where each board goes on the base and how it is fixed) and
images/wire_runs.png (where the wires run and what holds them), both from a top-down
orthographic view of car.scad's "layout" part.

Usage: python3 tools/layout_diagram.py
Needs OpenSCAD (path in render_images.py) and Pillow.

Coordinates are chassis millimetres: X forward, Y to the left, origin in the middle. Both pictures
are drawn front up, page-shaped, to fill a printed page of BUILD.pdf.
"""
import os
import subprocess
import tempfile
from itertools import permutations

from PIL import Image, ImageChops, ImageDraw, ImageFont

from render_images import BOLD, OPENSCAD, REGULAR

from paths import CAD, IMAGES
# Both pictures are drawn front up, sized to print the full width of a US Letter page (188 mm inside
# the margins) with readable labels: sheet x = -chassis y (the car's left on the left), sheet y =
# chassis x (the front at the top), origin at the car's middle.
SW, SH = 440, 370      # sheet, mm
PX = 8                 # render px per mm
FINAL = 5              # output px per mm
COL = 118              # label columns start this far either side of the middle (the car is 212 wide)
TXT = 4.9              # label text, mm on the sheet (about 6 pt when the sheet is printed 188 mm wide)
# label: (anchor point on the part, chassis mm; column: -1 left, 1 right; title; text, wrapped to the
# column). Each column's labels are stacked in the order that keeps the leader lines from crossing.
BOARDS = [
    # left column: the car's left side
    ((70.5, 50), -1, "Motors x4 (JGA25-370)", "2x M3 x 8 countersunk each, from outside the wall. A zip tie round the middle of the can, under the two bridges between the saddle halves."),
    ((40, 56), -1, "E-paper dashboard", "Tray screwed to the lid's four posts; screen up, flush with the lid's top, USB-C toward the middle of the car."),
    ((14, 40), -1, "MDD3A front", "4x M2.5 x 6 on 4 mm posts; terminals toward the front motors."),
    ((-26, 48), -1, "MDD3A rear", "4x M2.5 x 6 on 4 mm posts; terminals toward the rear motors."),
    ((-62, 30), -1, "Battery XT60", "Plugged into the switch lead, lying on the rear-left motor."),
    ((-97, 22), -1, "Rear ToF (VL53L1X)", "4x M2.5 x 6 on the tilted rear bracket."),
    ((-100, 53), -1, "Main switch", "Through the rear panel, nut outside."),
    # right column: the car's right side
    ((97, 0), 1, "Front ToF (VL53L1X)", "4x M2.5 x 6 on the tilted front bracket."),
    ((96, -42), 1, "MPU-6050 IMU", "4x M2.5 x 6 on 5 mm posts; flat, any rotation."),
    ((5, 2), 1, "3S LiPo", "On its long edge, leads to the rear. Two zip ties over it, under the bridges on each side; end blocks at both ends."),
    ((12, -45), 1, "Raspberry Pi 4", "4x M2.5 x 6 on 5 mm posts; USB and Ethernet to the rear."),
    ((-46, -51), 1, "Mini560 regulator", "Foam tape in its bay; IN end toward the battery."),
    ((-95, -40), 1, "Raspberry Pi Pico", "4x M2 x 5 on 3 mm posts; header pins up, USB toward the middle."),
]

# wire runs: (colour, width mm, dashed, points, label, label position)
RUNS = {
    "A": ((235, 175, 20), 4.0, False, "Main signal harness: front motor encoders, both drivers' control "
          "jumpers, the front-to-rear sensor cable. Along the floor under the lips, to the Pico (the sensor "
          "cable branches off to the rear ToF).",
          [(97, 13), (91, 22), (84, 15), (62, 14), (55, 18.5), (48, 23), (-48, 23), (-55, 18.5), (-62, 12),
           (-84, 6), (-97, 4), (-103, 3), (-103, -14)]),
    "A2": ((235, 175, 20), 2.5, False, None,
           [[(6, 48), (1, 40), (0, 23)], [(-6, 48), (-1, 40), (0, 23)], [(70, -9), (64, 2), (62, 14)],
            [(-70, 9), (-76, 7)], [(-70, -9), (-76, 4)], [(-86, 5), (-86, -14)], [(-84, 6), (-95, 9.5)]]),
    "B": ((215, 40, 40), 3.5, False, "Power: XT60, fuse and switch over the rear-left motor to the rear "
          "driver, along the left wall to the front driver, over the battery's rear end to the Mini560.",
          [(-50, 6), (-62, 30), (-80, 40), (-90, 41), (-92, 52)]),
    "B2": ((215, 40, 40), 3.5, False, None,
           [[(-90, 52), (-72, 51), (-51, 48.5)], [(-54, 48.5), (-54, 71.5), (54, 71.5), (54, 48.5), (51, 48.5)],
            [(-50, 18), (-46, -14), (-46, -34)]]),
    "C": ((40, 110, 220), 3.0, False, "Sensor cable: Pi header over the right-front motor to the IMU, "
          "then to the front ToF. The front ToF XSHUT wire follows it.",
          [(46, -69), (57, -68), (72, -62), (94, -64), (96, -57)]),
    "C2": ((40, 110, 220), 3.0, False, None, [[(96, -28), (96, -14)]]),
    "D": ((245, 130, 30), 3.0, False, "Pi power: Mini560 OUT along the Pi's header edge to pins 4 and 6.",
          [(-46, -66), (-38, -71.5), (41, -71.5)]),
    "E": ((90, 90, 95), 3.5, True, "Pico USB cable: up from the Pico, through the rear motor gap, to the "
          "Pi's inner USB pair.", [(-95, -14), (-95, -2), (-75, -1), (-60, -12), (-52, -26)]),
    "G": ((60, 60, 64), 3.5, True, "Dashboard USB cable: from the display's USB-C edge, which faces the middle of the car, above the Pi, "
          "down to the Pi's blue USB 3 pair.", [(12, -30), (-8, -38), (-28, -47), (-36, -44.5)]),
    "F": ((240, 240, 240), 2.5, False, "Motor leads (red/white): from each motor's plug up over its own "
          "motor to its driver's terminals.", []),
    "F2": ((240, 240, 240), 2.5, False, None,
           [[(70, 12), (62, 40), (51, 58)], [(70, -12), (62, 8), (51, 38)],
            [(-70, 12), (-62, 40), (-51, 58)], [(-70, -12), (-62, 8), (-51, 38)]]),
}

# holders: (kind, xy, label position, text)
HOLDERS = [
    ("lip", (40, 23), None, ""), ("lip", (14, 23), None, ""), ("lip", (-14, 23), None, ""),
    ("lip", (-40, 23), None, ""),
    ("post", (-90, 41), None, "switch and fuse leads"),
    ("post", (-103, 3), None, "Pico harness strain relief"),
    ("post", (94, -64), None, "sensor cable to the IMU"),
    ("post", (91, 26), None, "front ToF's long cable"),
]


def render(display=True, hide=()):
    """The car from above, lid off. `hide`: car.scad part names to leave out (see its `hide`)."""
    scene = (f'include <{os.path.join(CAD, "car.scad")}>\npart = "none";\n'
             + ("" if display else "disp = false;\n")
             + "hide = [" + ", ".join(f'"{h}"' for h in sorted(hide)) + "];\n" +
             f'color([1, 1, 1]) translate([{-SW / 2}, {-SH / 2}, -60]) cube([{SW}, {SH}, 1]);\n'
             'rotate(90) assembly(step = 98);\n')
    with tempfile.TemporaryDirectory() as tmp:
        scad, png = os.path.join(tmp, "l.scad"), os.path.join(tmp, "l.png")
        open(scad, "w").write(scene)
        subprocess.run([OPENSCAD, "-o", png, f"--imgsize={SW * PX + 200},{SH * PX + 200}", "--projection=ortho",
                        "--camera=0,0,0,0,0,0,1000", "--viewall", "--colorscheme=Tomorrow Night", scad],
                       check=True, capture_output=True)
        im = Image.open(png).convert("RGB")
    bg = im.getpixel((2, 2))
    sheet = Image.eval(ImageChops.difference(im, Image.new("RGB", im.size, bg)).convert("L"),
                       lambda v: 255 if v > 60 else 0)
    im = im.crop(sheet.getbbox()).resize((SW * PX, SH * PX), Image.LANCZOS)
    paper = im.getpixel((10, 10))
    mask = Image.eval(ImageChops.difference(im, Image.new("RGB", im.size, paper)).convert("L"),
                      lambda v: 255 if v < 4 else 0)
    im.paste((250, 250, 248), mask=mask)
    return im.convert("RGBA")


def px(p):
    """sheet mm -> px"""
    return ((p[0] + SW / 2) * PX, (SH / 2 - p[1]) * PX)


def car(p):
    """chassis mm -> px (front up)"""
    return px((-p[1], p[0]))


def font(mm, bold=False):
    return ImageFont.truetype(BOLD if bold else REGULAR, int(mm * PX))


def wrap(text, f, width_mm):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and f.getlength(t) > width_mm * PX:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


def header(d, title, sub):
    d.text(px((-SW / 2 + 6, SH / 2 - 6)), title, font=font(11, True), fill=(25, 25, 25), anchor="lt")
    for i, t in enumerate(wrap(sub, font(5.4), SW - 12)):
        d.text(px((-SW / 2 + 6, SH / 2 - 22 - i * 7)), t, font=font(5.4), fill=(80, 80, 80), anchor="lt")
    d.text(px((SW / 2 - 6, SH / 2 - 8)), "top view, lid off", font=font(5.4), fill=(110, 110, 110), anchor="rt")
    d.text(px((0, 124)), "FRONT  ↑", font=font(6.5, True), fill=(120, 120, 120), anchor="mm")


def boards(base):
    """Where each board sits, labels in a column each side, stacked in the order of their parts."""
    im = base.copy()
    d = ImageDraw.Draw(im)
    header(d, "Charles - board layout", "Where each part sits on the base and how it is fixed. "
           "Screws are self-tapping into the printed posts.")
    f1, f2 = font(TXT * 1.25, True), font(TXT)
    width = SW / 2 - COL - 6
    lh, top, bottom, gap = TXT * 1.35, SH / 2 - 40, -SH / 2 + 6, 8

    def stack(blocks):
        """Label tops: each as level with its part as it can be, no overlaps, inside the sheet."""
        hs = [TXT * 1.6 + len(ls) * lh for _, ls in blocks]
        want = [b[0][0] * 1.2 + 8 for b, _ in blocks]
        ys, y = [], top
        for w, h in zip(want, hs):
            y = min(w, y)
            ys.append(y)
            y = y - h - gap
        over = bottom - (ys[-1] - hs[-1])
        if over > 0:
            ys[-1] += over
            for i in range(len(ys) - 2, -1, -1):
                ys[i] = max(ys[i], ys[i + 1] + hs[i] + gap)
        return ys

    def near(sg, q):
        (x1, y1), (x2, y2) = sg
        t = max(0, min(1, ((q[0] - x1) * (x2 - x1) + (q[1] - y1) * (y2 - y1)) / ((x2 - x1) ** 2 + (y2 - y1) ** 2)))
        return ((x1 + t * (x2 - x1) - q[0]) ** 2 + (y1 + t * (y2 - y1) - q[1]) ** 2) ** 0.5

    def crosses(p, q, r, t):
        o = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return o(p, q, r) * o(p, q, t) < 0 and o(r, t, p) * o(r, t, q) < 0

    for side in (-1, 1):
        items = [b for b in BOARDS if b[1] == side]
        best = None
        for order in permutations(items):
            blocks = [(b, wrap(b[3], f2, width)) for b in order]
            ys = stack(blocks)
            segs = [((-b[0][1], b[0][0]), (side * (COL - 2), y - TXT * 0.45)) for (b, _), y in zip(blocks, ys)]
            n = sum(crosses(*segs[i], *segs[j]) for i in range(len(segs)) for j in range(i + 1, len(segs)))
            # a leader passing within 6 mm of another part's dot reads as pointing at it
            dots = [(-b[0][1], b[0][0]) for b in BOARDS]
            n += sum(near(sg, q) < 6 for sg in segs for q in dots if q != sg[0])
            cost = (n, sum(abs(y - b[0][0]) for (b, _), y in zip(blocks, ys)))
            if best is None or cost < best[0]:
                best = (cost, blocks, ys)
        _, blocks, ys = best
        for (b, ls), y in zip(blocks, ys):
            ax, ay = car(b[0])
            x = side * COL
            lx, ly = px((x, y))
            end = (lx - side * 2 * PX, ly - TXT * 0.45 * PX)
            d.line([(ax, ay), end], fill=(30, 30, 30), width=6)
            d.line([(ax, ay), end], fill=(255, 255, 255), width=2)
            r = 2 * PX
            d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=(255, 255, 255), outline=(30, 30, 30), width=5)
            a = "l" if side > 0 else "r"
            d.text((lx, ly), b[2], font=f1, fill=(25, 25, 25), anchor=a + "s")
            for i, t in enumerate(ls):
                d.text(px((x, y - TXT * 1.6 - i * lh)), t, font=f2, fill=(70, 70, 70), anchor=a + "s")
    return im


def runs(base):
    im = Image.blend(base, Image.new("RGBA", base.size, (250, 250, 248, 255)), 0.45)
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)

    def path(pts, col, w, dashed):
        pts = [car(p) for p in pts]
        wpx = int(w * PX)
        if dashed:
            for a, b in zip(pts, pts[1:]):
                n = max(1, int(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 / (3 * wpx)))
                for i in range(0, n, 2):
                    p0 = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                    p1 = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
                    d.line([p0, p1], fill=(20, 20, 20, 255), width=wpx + 6)
                    d.line([p0, p1], fill=col + (255,), width=wpx)
            return
        d.line(pts, fill=(20, 20, 20, 255), width=wpx + 6, joint="curve")
        d.line(pts, fill=col + (255,), width=wpx, joint="curve")
        for p in (pts[0], pts[-1]):
            r = wpx / 2 + 3
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=(20, 20, 20, 255))
            r = wpx / 2
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col + (255,))

    for k in ["F2", "E", "G", "D", "B2", "B", "C2", "C", "A2", "A"]:
        col, w, dashed, _, pts = RUNS[k]
        for p in (pts if isinstance(pts[0], list) else [pts]):
            path(p, col, w, dashed)
    im = Image.alpha_composite(im, over)
    d = ImageDraw.Draw(im)

    def lip(x, y, s=1):
        w, h = 3 * PX * s, 1.6 * PX * s
        d.rectangle([x - 2 * h, y - w, x, y + w], fill=(20, 90, 200), outline=(255, 255, 255), width=3)

    def post(x, y, n, r):
        d.ellipse([x - r, y - r, x + r, y + r], fill=(20, 90, 200), outline=(255, 255, 255), width=4)
        d.text((x, y), f"P{n}", font=font(r / PX * 0.95, True), fill=(255, 255, 255), anchor="mm")

    n = 0
    for kind, xy, _, what in HOLDERS:
        x, y = car(xy)
        if kind == "lip":                   # along the run, on its driver (car's left) side
            lip(x - 0.5 * PX, y)
        else:
            n += 1
            post(x, y, n, 3.4 * PX)

    header(d, "Charles - wire runs and holders", "Where the wire bundles go and what holds them. "
           "Wires drawn over a motor go over the top of it, under the lid.")
    f, fb = font(TXT), font(TXT * 1.25, True)
    lh, width = TXT * 1.35, SW / 2 - COL - 26
    # route legend, left column
    x0, y = -SW / 2 + 6, SH / 2 - 40
    d.text(px((x0, y)), "Wire runs", font=fb, fill=(25, 25, 25), anchor="ls")
    y -= 10
    for k in ["A", "B", "C", "D", "E", "F", "G"]:
        col, w, dashed, label, _ = RUNS[k]
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(ov)
        a, b = px((x0, y + 1.5)), px((x0 + 14, y + 1.5))
        dd.line([a, b], fill=(20, 20, 20, 255), width=int(w * PX) + 6)
        dd.line([a, b], fill=col + (255,), width=int(w * PX))
        im = Image.alpha_composite(im, ov)
        d = ImageDraw.Draw(im)
        d.text(px((x0 + 7, y + 1.5)), k, font=font(TXT * 0.9, True), fill=(255, 255, 255) if k not in "F" else (40, 40, 40), anchor="mm")
        ls = wrap(label, f, width)
        for j, t in enumerate(ls):
            d.text(px((x0 + 18, y - j * lh)), t, font=f, fill=(50, 50, 50), anchor="ls")
        y -= len(ls) * lh + 7
    # holder legend, right column
    x0, y = COL + 4, SH / 2 - 40
    d.text(px((x0, y)), "Holders on the base", font=fb, fill=(25, 25, 25), anchor="ls")
    y -= 12
    lip(*px((x0 + 6, y + 1.5)))
    ls = wrap("Lips (4): press the harness under them before the battery goes in.", f, width)
    for j, t in enumerate(ls):
        d.text(px((x0 + 12, y - j * lh)), t, font=f, fill=(50, 50, 50), anchor="ls")
    y -= len(ls) * lh + 7
    n = 0
    for kind, xy, _, what in HOLDERS:
        if kind != "post":
            continue
        n += 1
        post(*px((x0 + 4, y + 1.5)), n, 3.2 * PX)
        ls = wrap(f"Tie post: {what}", f, width)
        for j, t in enumerate(ls):
            d.text(px((x0 + 12, y - j * lh)), t, font=f, fill=(50, 50, 50), anchor="ls")
        y -= len(ls) * lh + 7
    for j, t in enumerate(wrap("Zip tie (2.5 mm) round post and bundle, under the cap. Snug, not tight.", f, width + 8)):
        d.text(px((x0, y - j * lh)), t, font=f, fill=(50, 50, 50), anchor="ls")
    return im


def save(im, name):
    out = os.path.join(IMAGES, name)
    im.convert("RGB").resize((SW * FINAL, SH * FINAL), Image.LANCZOS).save(out)
    print(out)


def main():
    base = render()
    save(boards(base), "layout.png")
    save(runs(base), "wire_runs.png")


if __name__ == "__main__":
    main()
