#!/usr/bin/env python3
"""The "Wire by wire" appendix of BUILD.md: one picture per wire, drawn where it runs in the car
(top view, front up, lid and dashboard off), with every branch where it splits and a numbered
circle on each connection. build_guide.py lists each connection under its picture, with the step
(and, for the PDF, the page) where it's made.

Pictures go to images/wires/. Run through build_guide.py, or on its own: python3 tools/wire_pages.py

Coordinates are chassis millimetres (X forward, Y to the left), as car.scad. The routes follow
the wire runs in images/wire_runs.png (layout_diagram.RUNS): the main harness along the floor
under the lips, the power runs over the rear-left motor and along the left wall, and so on.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

import layout_diagram as ld
from render_images import BOLD, REGULAR

from paths import DOCS, IMAGES
DIR = os.path.join(IMAGES, "wires")
CROP = (-118, 118, -128, 122)       # sheet mm kept: x from, to; y from, to (the car, front up)

# ---------- Pins and fixed points, chassis mm (from car.scad's placements) ----------

ENC = ["M+", "M-", "GND", "VCC", "A", "B"]
MOTOR = {"FL": (1, 1), "FR": (1, -1), "RL": (-1, 1), "RR": (-1, -1)}
MOTOR_NAME = {"FL": "front left", "FR": "front right", "RL": "rear left", "RR": "rear right"}


def plug(m, name):
    """Pin of a motor's encoder plug (the plug sits in the gap between the motors)."""
    sx, sy = MOTOR[m]
    return (sx * 70.5 + (ENC.index(name) - 2.5) * 2, sy * 3)


TERM = ["M1A", "M1B", "VB+", "VB-", "M2A", "M2B"]
HDR = ["M1A", "M1B", "5VO", "GND", "M2A", "M2B"]


def term(b, name):        # MDD3A screw terminal: front board turned 180, rear not
    i = TERM.index(name)
    return (47.71, 35.97 + 5 * i) if b == "F" else (-47.71, 60.97 - 5 * i)


def hdr(b, name):         # MDD3A input header pin
    i = HDR.index(name)
    return (6.18, 42.12 + 2.54 * i) if b == "F" else (-6.18, 54.82 - 2.54 * i)


def pico(n):              # Pico pin, turned 90 at (-95, -40.5): pins 1-20 on the rear side
    return (-103.89, -16.37 - 2.54 * (n - 1)) if n <= 20 else (-86.11, -64.63 + 2.54 * (n - 21))


def pi(n):                # Pi GPIO pin (odd pins on the inner row)
    i, j = (n - 1) // 2, (n - 1) % 2
    return (45.3 - 2.54 * i, -68.8 - 2.54 * j)


BUCK = {"IN+": (-41.5, -38), "IN-": (-50.5, -38), "OUT+": (-41.5, -64), "OUT-": (-50.5, -64)}
QT = ["V+", "SDA", "SCL", "GND"]
QT_DY = {n: 1.9 - 1.27 * k for k, n in enumerate(QT)}


def qt(board, side, n):   # STEMMA QT socket conductor: a / b = the board's two sockets
    dy = QT_DY[n]
    if board == "imu":
        return (96 - dy, -54.7 if side == "a" else -29.3)
    x, y0 = (100, 0) if board == "front" else (-100, 22)
    return (x - dy * (1 if board == "front" else -1), y0 + (-12.7 if side == "a" else 12.7))


XSHUT = {"front": (100, 7.6), "rear": (-100, 29.6)}
PICO_USB, PI_USB_IN, PI_USB3, DISP_USB = (-95, -12.5), (-36, -26.5), (-36, -44.5), (10.9, -61.1)
BATT = {"+": (-53, 5), "-": (-53, -1)}
XT60_B = {"+": (-57.5, 31), "-": (-57.5, 25)}     # the XT60 pair lies across the rear-left motor:
XT60_P = {"+": (-88.5, 31), "-": (-88.5, 25)}     # battery side toward the battery, pigtail side out
SW = {"in": (-89, 51.5), "out": (-89, 54.5)}
FUSE = (-92, 38)
# The + and - joints: two soldered pigtail splices under black adhesive heat shrink, lying in the
# power bundle behind the rear MDD3A's terminals. All their leads come in from the same side.
PJ, NJ = (-56, 57), (-56, 41)
GF, GR, VS = (-100, -9), (-95, -11), (-91, -8)    # encoder splices, where the harness reaches the Pico
DJ = (-78, -40)                                   # battery divider junction, by the Pico

# ---------- Routes ----------

A_REAR = [(55, 18.5), (48, 23), (-48, 23), (-55, 18.5), (-62, 12), (-84, 6), (-97, 4), (-103, 3), (-103, -14)]
A_FROM = {   # each motor's cable into the main harness
    "FL": [(68, 8), (62, 14)] + A_REAR,
    "FR": [(70, -9), (64, 2), (62, 14)] + A_REAR,
    "RL": [(-70, 9), (-76, 7), (-84, 6), (-97, 4), (-103, 3), (-103, -14)],
    "RR": [(-70, -9), (-76, 4), (-84, 6), (-97, 4), (-103, 3), (-103, -14)],
}
C_RUN = [(46, -70.5), (57, -68), (72, -62), (94, -64)]     # Pi header over the right-front motor to P3


def to_pico(n, last=(-103, -14)):
    """The last stretch from the harness's end into a Pico pin, between the pin rows for the
    rear-side pins and round the front side for the others."""
    p = pico(n)
    if n <= 20:
        return [(p[0] + 2.4, last[1]), (p[0] + 2.4, p[1]), p]
    return [(-81, last[1]), (-81, p[1]), p]


def enc_run(m, name, end):
    return [plug(m, name)] + A_FROM[m] + end


# ---------- The wires ----------

RED, BLACK, WHITE = (215, 35, 35), (35, 35, 38), (238, 238, 238)
BLUE, YELLOW, GREEN, GREY = (40, 110, 220), (240, 210, 40), (60, 170, 70), (150, 150, 150)
SIG = [(245, 135, 20), (140, 70, 190), BLACK, (130, 85, 50), (40, 170, 200)]
QT_COL = {"V+": RED, "SDA": BLUE, "SCL": YELLOW, "GND": BLACK}
USB = (70, 70, 74)
THICK, WIRE, CABLE = 2.6, 1.6, 3.4

WIRES = []   # dict(id, title, segs: [(colour, width, points)], conns: [(point, text, step id)], display)


def W(id_, title, step, segs, conns, display=False, splices=()):
    """A wire: `step` is the guide step it's run in; each connection names the step that makes it."""
    WIRES.append(dict(id=id_, title=title, step=step, segs=segs, conns=conns, display=display, splices=splices))


W("bat_plus", "Battery +: battery to the switch, through the XT60 and the fuse", "switch",
  [(RED, THICK, [BATT["+"], (-55, 12), (-54, 24), (-55, 31), XT60_B["+"]]),
   (RED, THICK, [XT60_P["+"], (-92, 33), FUSE, (-91, 45), SW["in"]])],
  [(XT60_B["+"], "XT60: the battery plugs into the pigtail", "checks"),
   (FUSE, "Fuse holder, spliced into the pigtail's red lead", "battery"),
   (SW["in"], "Switch, first lug", "battery")])
W("plus_run", "The + run: switch to the + splice, then both drivers, the Mini560 and the 47k", "drivers_w",
  [(RED, THICK, [SW["out"], (-80, 56.5), (-66, 57), PJ]),
   (RED, THICK, [PJ, (-52, 54), (-51, 51), term("R", "VB+")]),
   (RED, THICK, [PJ, (-54, 62), (-54, 71.5), (54, 71.5), (54, 46), term("F", "VB+")]),
   (RED, THICK, [PJ, (-58, 50), (-53, 18), (-46, -14), (-44, -30), BUCK["IN+"]]),
   (RED, WIRE, [PJ, (-60, 50), (-56, 18), (-50, -14), (-62, -28), (-70, -34)])],
  [(SW["out"], "Switch, second lug: the + run", "battery"),
   (PJ, "The + splice: all five leads soldered together", "plus_splice"),
   (term("R", "VB+"), "Rear MDD3A, VB+ terminal", "drivers_w"),
   (term("F", "VB+"), "Front MDD3A, VB+ terminal", "drivers_w"),
   (BUCK["IN+"], "Mini560, IN+ pad", "mini_bench"),
   ((-70, -34), "47k resistor, in the battery-sense harness", "div_bench")], splices=(PJ,))
W("minus_run", "Battery -: XT60 to the - splice, then both drivers and the Mini560", "drivers_w",
  [(BLACK, THICK, [BATT["-"], (-55, 4), (-56, 14), (-56, 25), XT60_B["-"]]),
   (BLACK, THICK, [XT60_P["-"], (-91, 27), (-93, 40), (-75, 42), NJ]),
   (BLACK, THICK, [NJ, (-52, 44), (-51, 46), term("R", "VB-")]),
   (BLACK, THICK, [NJ, (-57, 48), (-56.5, 73), (56, 73), (56, 51), term("F", "VB-")]),
   (BLACK, THICK, [NJ, (-55, 30), (-53, 18), (-49, -14), (-50.5, -28), BUCK["IN-"]])],
  [(XT60_B["-"], "XT60: the battery plugs into the pigtail", "checks"),
   (NJ, "The - splice: all four leads soldered together", "minus_splice"),
   (term("R", "VB-"), "Rear MDD3A, VB- terminal", "drivers_w"),
   (term("F", "VB-"), "Front MDD3A, VB- terminal", "drivers_w"),
   (BUCK["IN-"], "Mini560, IN- pad (may be marked GND)", "mini_bench")], splices=(NJ,))

LEAD_ROUTE = {"FL": [(70, 12), (62, 40)], "FR": [(70, -12), (62, 8)], "RL": [(-70, 12), (-62, 40)], "RR": [(-70, -12), (-62, 8)]}
for m, b, (plus, minus) in [("FL", "F", ("M2A", "M2B")), ("FR", "F", ("M1B", "M1A")),
                            ("RL", "R", ("M1B", "M1A")), ("RR", "R", ("M2A", "M2B"))]:
    for wire, t, col, cname in [("M+", plus, RED, "red"), ("M-", minus, WHITE, "white")]:
        p, q = plug(m, wire), term(b, t)
        W(f"lead_{m}_{wire}", f"Motor lead: {MOTOR_NAME[m]} motor, {cname} ({wire})", "drivers_w",
          [(col, WIRE, [p] + LEAD_ROUTE[m] + [(q[0] + (4 if b == "F" else -4) * (1 if q[0] > 0 else 1), q[1]), q])],
          [(p, f"{MOTOR_NAME[m].capitalize()} motor: its cable's plug in the encoder socket", "motors"),
           (q, f"{'Front' if b == 'F' else 'Rear'} MDD3A, {t} terminal", "drivers_w")])

for m, a, bb in [("FL", 2, 1), ("RL", 14, 15), ("FR", 32, 34), ("RR", 20, 19)]:
    for wire, pn, col, cname in [("A", a, YELLOW, "yellow"), ("B", bb, GREEN, "green")]:
        gp = {14: "GP10", 15: "GP11", 20: "GP15", 19: "GP14", 2: "GP1", 1: "GP0", 32: "GP27", 34: "GP28"}[pn]
        W(f"enc_{m}_{wire}", f"Encoder {wire}: {MOTOR_NAME[m]} motor, {cname}, to the Pico", "enc_sig",
          [(col, WIRE, enc_run(m, wire, to_pico(pn)))],
          [(plug(m, wire), f"{MOTOR_NAME[m].capitalize()} motor: its cable's plug in the encoder socket", "motors"),
           (pico(pn), f"Pico {gp}, pin {pn}", "enc_sig")])

for end, ms, pn, sp in [("front", ("FL", "FR"), 13, GF), ("rear", ("RL", "RR"), 38, GR)]:
    segs = [(BLACK, WIRE, enc_run(m, "GND", [sp])) for m in ms]
    segs.append((BLACK, WIRE, [sp] + to_pico(pn, sp)))
    W(f"gnd_{end}", f"Encoder GND: the {end} motors, spliced, to Pico GND pin {pn}", "enc_sig", segs,
      [(plug(ms[0], "GND"), f"{MOTOR_NAME[ms[0]].capitalize()} motor's plug (black wire)", "motors"),
       (plug(ms[1], "GND"), f"{MOTOR_NAME[ms[1]].capitalize()} motor's plug (black wire)", "motors"),
       (sp, f"{end.capitalize()} GND splice, onto half a jumper", f"enc_gnd_{end}"),
       (pico(pn), f"Pico GND, pin {pn}", "enc_sig")])
W("vcc", "Encoder VCC: all four motors, spliced, to Pico 3V3(OUT) pin 36", "enc_sig",
  [(BLUE, WIRE, enc_run(m, "VCC", [VS])) for m in MOTOR] + [(BLUE, WIRE, [VS] + to_pico(36, VS))],
  [(plug(m, "VCC"), f"{MOTOR_NAME[m].capitalize()} motor's plug (blue wire)", "motors") for m in MOTOR]
  + [(VS, "3V3 splice, onto half a jumper", "enc_3v3"), (pico(36), "Pico 3V3(OUT), pin 36", "enc_sig")])

for b, pins in (("F", [21, 22, 23, 24, 11]), ("R", [6, 7, 8, 9, 10])):
    for k, (pn, name) in enumerate(zip(pins, ["M1A", "M1B", "GND", "M2A", "M2B"])):
        h = hdr(b, name)
        gp = {6: "GP4", 7: "GP5", 8: "GND", 9: "GP6", 10: "GP7", 11: "GP8", 21: "GP16", 22: "GP17", 23: "GND", 24: "GP18"}[pn]
        side = 1 if b == "F" else -1
        route = [h, (side * 2.5 + (k - 2) * 0.4, h[1]), (side * 1 + (k - 2) * 0.4, 40), (0, 23)] + A_REAR[2:] + to_pico(pn)
        W(f"ctl_{b}_{name}", f"Driver control: Pico {gp} to the {'front' if b == 'F' else 'rear'} MDD3A's {name}", "control",
          [(SIG[k], WIRE, route)],
          [(pico(pn), f"Pico {gp}, pin {pn}", "control"),
           (h, f"{'Front' if b == 'F' else 'Rear'} MDD3A input header, {name}", "drivers_w")])

W("divider", "Battery sense: the 47k / 10k harness to the Pico", "divider",
  [(RED, WIRE, [PJ, (-60, 50), (-56, 18), (-50, -14), (-62, -28), (-70, -34)]),
   (RED, WIRE, [(-70, -34), DJ]),
   (GREY, WIRE, [DJ, (-80, pico(31)[1]), pico(31)]),
   (BLACK, WIRE, [DJ, (-80, pico(28)[1]), pico(28)])],
  [(PJ, "The + splice: the harness's red wire", "plus_splice"),
   ((-70, -34), "47k resistor", "div_bench"),
   (DJ, "Junction: 47k, 10k and the GP26 lead", "div_bench"),
   (pico(31), "Pico GP26, pin 31 (the GP26 lead)", "divider"),
   (pico(28), "Pico GND, pin 28 (through the 10k)", "divider")])

for name, pn, col in (("OUT+", 4, RED), ("OUT-", 6, BLACK)):
    p, q = BUCK[name], pi(pn)
    W(f"pipower_{pn}", f"Pi power: Mini560 {name} to Pi pin {pn} ({'5V' if pn == 4 else 'GND'})", "pi_power",
      [(col, WIRE, [p, (p[0] - 3, -68), (-38, -73), (q[0], -73), q])],
      [(p, f"Mini560, {name} pad (its lead and Dupont end)", "mini_bench"), (q, f"Pi pin {pn} ({'5V' if pn == 4 else 'GND'})", "pi_power")])

for n, pn in zip(QT, [1, 3, 5, 9]):
    a, b1, b2, b3, b4 = pi(pn), qt("imu", "a", n), qt("imu", "b", n), qt("front", "a", n), qt("front", "b", n)
    c = qt("rear", "a", n)
    W(f"qt_{n}", f"STEMMA QT {n}: Pi pin {pn} to the IMU, the front ToF and the rear ToF", "sensors",
      [(QT_COL[n], WIRE, [a] + C_RUN + [(96, -60), b1]),
       (QT_COL[n], WIRE, [b2, (97, -20), (98, -14), b3]),
       (QT_COL[n], WIRE, [b4, (95, 20), (91, 26), (84, 15), (62, 14)] + A_REAR[:6] + [(-95, 9.5), c])],
      [(a, f"Pi pin {pn}: the 150 mm cable's socket", "sensors"),
       (b1, "IMU, first STEMMA QT socket", "sensors"), (b2, "IMU, second socket: the 100 mm cable", "sensors"),
       (b3, "Front ToF, first socket", "sensors"), (b4, "Front ToF, second socket: the long cable", "sensors"),
       (c, "Rear ToF socket", "sensors")])

W("xshut_rear", "ToF XSHUT: rear ToF to Pi pin 16 (GPIO23)", "xshut",
  [((40, 170, 200), WIRE, [XSHUT["rear"], (-97, 9.5), (-95, -2), (-75, -1), (-60, -12), (-52, -26), (-38, -28),
                           (-38, -74), (pi(16)[0], -74), pi(16)])],
  [(XSHUT["rear"], "Rear ToF, XSHUT pad (soldered)", "pi_sensors"), (pi(16), "Pi pin 16 (GPIO23)", "xshut")])
W("xshut_front", "ToF XSHUT: front ToF to Pi pin 18 (GPIO24)", "xshut",
  [((200, 200, 200), WIRE, [XSHUT["front"], (97, 0), (97, -14), (98, -28), (99, -60), (94, -64), (72, -62),
                            (57, -68), (46, -74), (pi(18)[0], -74), pi(18)])],
  [(XSHUT["front"], "Front ToF, XSHUT pad (soldered)", "pi_sensors"), (pi(18), "Pi pin 18 (GPIO24)", "xshut")])
W("usb_pico", "USB: the Pico to the Pi", "usb",
  [(USB, CABLE, [PICO_USB, (-95, -2), (-75, -1), (-60, -12), (-52, -26), PI_USB_IN])],
  [(PICO_USB, "Pico micro-USB (right-angle plug)", "usb"), (PI_USB_IN, "Pi USB port, the pair nearest the middle", "usb")])
W("usb_disp", "USB: the dashboard to the Pi", "display",
  [(USB, CABLE, [DISP_USB, (-8, -62), (-28, -55), PI_USB3])],
  [(DISP_USB, "Dashboard USB-C, through the magnetic adapter", "display"), (PI_USB3, "Pi USB 3 port (blue)", "display")], display=True)


# ---------- Pictures ----------

def font(mm, bold=False):
    return ImageFont.truetype(BOLD if bold else REGULAR, int(mm * ld.PX))


def crop_box():
    a, b = ld.px((CROP[0], CROP[3])), ld.px((CROP[1], CROP[2]))
    return (int(a[0]), int(a[1]), int(b[0]), int(b[1]))


def badges(conns):
    """Where each connection's number goes: next to its point, clear of the others."""
    placed = []
    for p, _, _ in conns:
        q = ld.car(p)
        best = None
        for k in range(16):
            a = math.radians(45 + k * 22.5 + (90 if k >= 8 else 0))
            r = (7 if k < 8 else 12) * ld.PX
            c = (q[0] + r * math.cos(a), q[1] - r * math.sin(a))
            clear = min([math.dist(c, o) for o in placed] + [1e9])
            if clear > 6.5 * ld.PX:
                best = c
                break
            if best is None or clear > best[1]:
                best = (c, clear)
        placed.append(best if isinstance(best[0], float) else best[0])
    return placed


def splice(d, p):
    """A soldered splice under black heat shrink, over the point where its leads meet."""
    q = ld.car(p)
    w, h = 4.2 * ld.PX, 7 * ld.PX
    d.rounded_rectangle([q[0] - w, q[1] - h, q[0] + w, q[1] + h], radius=int(2.5 * ld.PX), fill=(38, 38, 42),
                        outline=(10, 10, 10), width=3)
    d.rounded_rectangle([q[0] - w * 0.6, q[1] - h - 1.6 * ld.PX, q[0] + w * 0.6, q[1] - h + 2], radius=6,
                        fill=(60, 60, 66), outline=(10, 10, 10), width=2)


def picture(w, base):
    im = Image.blend(base, Image.new("RGBA", base.size, (250, 250, 248, 255)), 0.62)
    d = ImageDraw.Draw(im)
    for col, width, pts in w["segs"]:
        xy = [ld.car(p) for p in pts]
        wpx = int(width * ld.PX)
        d.line(xy, fill=(20, 20, 20), width=wpx + 6, joint="curve")
        d.line(xy, fill=col, width=wpx, joint="curve")
    for p in w.get("splices", ()):
        splice(d, p)
    for (p, _, _), c, n in zip(w["conns"], badges(w["conns"]), range(1, 99)):
        q = ld.car(p)
        r = 1.3 * ld.PX
        d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=(255, 255, 255), outline=(20, 20, 20), width=4)
        d.line([q, c], fill=(20, 20, 20), width=4)
        r = 3.4 * ld.PX
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(20, 20, 20), outline=(255, 255, 255), width=4)
        d.text(c, str(n), font=font(4.2, True), fill=(255, 255, 255), anchor="mm")
    d.text(ld.px((0, CROP[3] - 5)), "FRONT  ↑", font=font(5, True), fill=(120, 120, 120), anchor="mm")
    return im.crop(crop_box())


def make_all(hidden=None):
    """hidden(step id) -> the car.scad parts not yet in the car at that step (default: none hidden,
    the dashboard only on its own wire)."""
    os.makedirs(DIR, exist_ok=True)
    for f in os.listdir(DIR):
        if f.endswith(".png"):
            os.remove(os.path.join(DIR, f))
    bases = {}
    for n, w in enumerate(WIRES, 1):
        hide = frozenset(hidden(w["step"]) if hidden else ([] if w["display"] else ["display"]))
        if hide not in bases:
            bases[hide] = ld.render(display="display" not in hide, hide=hide)
        im = picture(w, bases[hide])
        im.convert("RGB").resize((im.width * ld.FINAL // ld.PX, im.height * ld.FINAL // ld.PX), Image.LANCZOS).save(
            os.path.join(DOCS, image_name(n, w)))
    print(f"{len(WIRES)} wire pictures in {DIR}")


def image_name(n, w):
    return f"images/wires/{n:02d}_{w['id'].replace('+', 'plus').replace('-', 'minus')}.png"


if __name__ == "__main__":
    make_all()
