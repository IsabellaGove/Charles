#!/usr/bin/env python3
"""Render images/wiring.png: the board models from components.scad laid out
flat (OpenSCAD, top-down orthographic), with the wires drawn over them.

Usage: python3 tools/wiring_diagram.py
Needs OpenSCAD (path in render_images.py) and Pillow.

Layout is in millimetres, X right, Y up, on a W x H sheet. Each part has a
placement (x, y, rotation, mirror-x); terminal positions are given in the
part's own coordinates and run through the same transform, so the wires land
on the rendered terminals.
"""
import math
import os
import subprocess
import tempfile
from PIL import Image, ImageChops, ImageDraw, ImageFont

from render_images import BOLD, OPENSCAD, REGULAR

from paths import CAD, DOCS, IMAGES
OUT = os.path.join(IMAGES, "wiring.png")
W, H = 700, 485          # sheet, mm
PX = 8                   # render resolution, px per mm
FINAL = 5                # output resolution, px per mm

# ---------- Placements ----------

LIPO = (64, 405, 180, False)
XT60_MATE = (147, 401, 16, 8)   # x, y, length, width of the mating plug
SWITCH = (190, 412)             # toggle switch, lugs down
MOTORS = {   # gearbox face, rotation, flip (turned over on its axis so the leads land neatly)
    "FL": (165, 300, 90, True), "RL": (165, 120, 90, False),
    "FR": (445, 300, -90, False), "RR": (445, 120, -90, True),
}
PICO = (305, 210, 0, False)     # drawn at twice its size, USB to the right
PICO_SCALE = 2
MDD_F = (317.7, 380, -90, False)  # front driver: screw terminals on top, header facing the Pico
MDD_R = (266.9, 40, 90, False)    # rear driver: header on top facing the Pico, terminals underneath
BUCK = (520, 400, -90, False)   # Mini560: IN pads on the left, OUT pads on the right
PI = (560, 25, 0, False)        # Pi board corner
DISP = (527, 39)                # e-paper dashboard: right end and USB-C edge of the board, screen up
QT_Y = 222                      # STEMMA QT chain, right to left as it is wired: Pi -> IMU -> front ToF -> rear ToF
SENSORS = {"imu": (655, QT_Y, 0, False), "front": (613, QT_Y, 0, False), "rear": (571, QT_Y, 0, False)}
QT_HALF = 25.4 / 2

ENC_L = 19 + 31 + 9 + 12        # gearbox face to the end of the encoder plug, as car.scad
# The + and - joints: two soldered pigtail splices (every lead laid side by side, pointing the same
# way, soldered and capped with adhesive heat shrink). + takes 5 leads, - 4. Drawn at the top, open
# end down; each lead's place along the open end is a "port" here, numbered 0-4 from the left, only
# so the drawing's leads stay apart.
LEVER = {"+": (232, 466), "-": (276, 466)}
LEVER_SIZE, LEVER_PITCH = (29.8, 12), 5.6


def lever_port(sign, k):
    cx, cy = LEVER[sign]
    return (cx + (k - 2) * LEVER_PITCH, cy - LEVER_SIZE[1] / 2)


# Lanes for the long leads out of the connectors: (top y, right corridor x, bottom y)
LANE_RVBP, LANE_RVBN, LANE_47K = (448, 694, 3), (444.5, 690, 6), (441, 686, 8.5)


def place(p, local, scale=1):
    """Part placement (x, y, rot, mirror) applied to a local (x, y)."""
    x, y = local[0] * scale, local[1] * scale
    if p[3]:
        x = -x
    a = math.radians(p[2])
    return (p[0] + x * math.cos(a) - y * math.sin(a), p[1] + x * math.sin(a) + y * math.cos(a))


# ---------- Terminals (local coordinates from components.scad) ----------

def mdd_terminal(i):
    return (-48.26 / 2 + 3, 12.5 - 5 * i)


def mdd_header(i):
    return (20.4, 6.35 - 2.54 * i)


def pico_pin(n):
    return (24.13 - 2.54 * (n - 1), 8.89) if n <= 20 else (-24.13 + 2.54 * (n - 21), -8.89)


MDD_TERMS = ["M1A", "M1B", "VB+", "VB-", "M2A", "M2B"]
MDD_PINS = ["M1A", "M1B", "5VO", "GND", "M2A", "M2B"]
ENC = ["M+", "M-", "GND", "VCC", "A", "B"]   # motor cable, plug order
BUCK_PINS = ["IN+", "IN-", "OUT+", "OUT-"]

T = {}
T["bat+"] = (XT60_MATE[0] + XT60_MATE[2], XT60_MATE[1] + 1)
T["bat-"] = (XT60_MATE[0] + XT60_MATE[2], XT60_MATE[1] + 7)
T["sw_in"], T["sw_out"] = (SWITCH[0] - 3, SWITCH[1] - 14.5), (SWITCH[0] + 3, SWITCH[1] - 14.5)
for b, p in (("F", MDD_F), ("R", MDD_R)):
    for i, name in enumerate(MDD_TERMS):
        T[f"{b}.{name}"] = place(p, mdd_terminal(i))
    for i, name in enumerate(MDD_PINS):
        T[f"{b}.h{name}"] = place(p, mdd_header(i))
for n in range(1, 41):
    T[f"P{n}"] = place(PICO, pico_pin(n), PICO_SCALE)
for i, name in enumerate(BUCK_PINS):
    T["buck_" + name] = place(BUCK, ((-1 if i % 2 == 0 else 1) * 4.5, (-1 if i < 2 else 1) * 13))   # buck_pin() in components.scad
for m, p in MOTORS.items():
    for i, name in enumerate(ENC):
        T[f"{m}.{name}"] = place(p, ((i - 2.5) * 2, -ENC_L))
for k in ("front", "rear"):
    T["xshut_" + k] = place(SENSORS[k], (7.62, -7.3))   # last header pad
QT = ["V+", "SDA", "SCL", "GND"]   # top to bottom where a cable leaves a socket
QT_COL = {"GND": (35, 35, 38), "SCL": (240, 210, 40), "SDA": (40, 110, 220), "V+": (215, 35, 35)}
QT_DY = {n: 1.65 - 1.1 * i for i, n in enumerate(QT)}

# Pi header callout, drawn enlarged over empty sheet: pin n -> position
CALL_X0, CALL_PITCH, CALL_Y = 545, 6.1, 150


def pin(n):
    i, j = (n - 1) // 2, (n - 1) % 2
    return (CALL_X0 + i * CALL_PITCH, CALL_Y + (j - 0.5) * CALL_PITCH)


PI_PINS = {"V+": 1, "SDA": 3, "SCL": 5, "QGND": 9, "5V": 4, "GND": 6,
           "xshut_rear": 16, "xshut_front": 18}
PIN_NAMES = {1: "3V3", 3: "SDA", 4: "5V", 5: "SCL", 6: "GND", 9: "GND", 16: "GPIO23", 18: "GPIO24"}
XSHUT_COL = {"front": (235, 235, 235), "rear": (40, 170, 200)}

# Pico pins used: pin -> (name, what)
PICO_USE = {
    1: ("GP0", "FL B"), 2: ("GP1", "FL A"),
    6: ("GP4", "R M1A"), 7: ("GP5", "R M1B"), 8: ("GND", "R GND"), 9: ("GP6", "R M2A"), 10: ("GP7", "R M2B"),
    11: ("GP8", "F M2B"), 14: ("GP10", "RL A"), 15: ("GP11", "RL B"), 19: ("GP14", "RR B"), 20: ("GP15", "RR A"),
    21: ("GP16", "F M1A"), 22: ("GP17", "F M1B"), 23: ("GND", "F GND"), 24: ("GP18", "F M2A"),
    28: ("GND", "10k"), 31: ("GP26", "47k"), 32: ("GP27", "FR A"), 34: ("GP28", "FR B"), 36: ("3V3", "enc VCC"),
    13: ("GND", "front enc GND"), 38: ("GND", "rear enc GND"),
}

# ---------- Wires ----------

RED, BLACK, WHITE = (215, 35, 35), (35, 35, 38), (238, 238, 238)
ENC_COL = {"M+": RED, "M-": WHITE, "GND": BLACK, "VCC": (40, 110, 220), "A": (240, 210, 40), "B": (60, 170, 70)}
SIG = [(245, 135, 20), (140, 70, 190), BLACK, (130, 85, 50), (40, 170, 200)]   # driver control wires
USB_COL = (70, 70, 74)
POWER, MOTOR, SIGNAL, THIN, QT_G, USB_G = 2.4, 1.5, 1.1, 0.8, 0.75, 3.2

# Encoder GND: the front pair and the rear pair each spliced onto one jumper to a Pico GND pin
G_SPLICE = {"front": ((292.3, 248), 13), "rear": ((343.1, 150), 38)}
V_SPLICE = (332.9, 160)
DIV_Y = 125               # battery divider junction   # the four encoder VCC wires and the jumper from 3V3(OUT) [36]
BUS_TAP = {"F": 0, "buck": 0}
MOTOR_NAME = {"FL": "front left", "FR": "front right", "RL": "rear left", "RR": "rear right"}


class Wire:
    def __init__(self, step, colour, gauge, path, kind, frm="", to="", what="", mark=None, key=None):
        self.step, self.colour, self.gauge, self.path, self.kind = step, colour, gauge, path, kind
        self.key = key                                 # the matching wire in wire_pages, for its length
        self.frm, self.to, self.what = frm, to, what   # for the guide's tables; empty = not listed
        self.mark = mark                               # where its number goes; default mid longest run


def wires():
    w = []

    # 1 battery lead: XT60 -> fuse -> switch
    w.append(Wire("battery", RED, POWER, [T["bat+"], (176, T["bat+"][1]), (176, 391), (T["sw_in"][0], 391), T["sw_in"]], "lug",
                  "XT60 pigtail + (red)", "fuse holder, then one switch lug", "the pigtail's own lead; 7.5 A fuse in the holder"))
    # 2 the + and - splices: in from the switch / XT60, out to both drivers
    P, N = (lambda k: lever_port("+", k)), (lambda k: lever_port("-", k))
    ey = P(0)[1]
    w.append(Wire("drivers", RED, POWER, [T["sw_out"], (T["sw_out"][0], 389), (200, 389), (200, 418), (P(0)[0], 418), P(0)],
                  "splice_end", "switch, other lug", "+ splice", "red 18 AWG"))
    w.append(Wire("drivers", BLACK, POWER, [T["bat-"], (168, T["bat-"][1]), (168, 421.5), (N(0)[0], 421.5), N(0)],
                  "splice_end", "XT60 pigtail - (black)", "- splice", "the pigtail's own lead"))
    for sign, k, lane, term, col in (("+", 4, LANE_RVBP, "R.VB+", RED), ("-", 3, LANE_RVBN, "R.VB-", BLACK)):
        q = lever_port(sign, k)
        ty, cx, by = lane
        w.append(Wire("drivers", col, POWER, [q, (q[0], ty), (cx, ty), (cx, by), (T[term][0], by), T[term]], "splice_screw",
                      f"{sign} splice", f"rear MDD3A {term[2:]}", f"{'red' if sign == '+' else 'black'} 18 AWG"))
    for sign, k, y, term, col in (("+", 1, 428, "F.VB+", RED), ("-", 1, 424.5, "F.VB-", BLACK)):
        q = lever_port(sign, k)
        w.append(Wire("drivers", col, POWER, [q, (q[0], y), (T[term][0], y), T[term]], "splice_screw",
                      f"{sign} splice", f"front MDD3A {term[2:]}", f"{'red' if sign == '+' else 'black'} 18 AWG"))
    # 3 regulator input
    for sign, y, x, pad, col in (("+", 437.5, 502, "IN+", RED), ("-", 434, 498, "IN-", BLACK)):
        q = lever_port(sign, 2)
        w.append(Wire("drivers", col, POWER, [q, (q[0], y), (x, y), (x, T["buck_" + pad][1]),
                                                                     T["buck_" + pad]], "splice_start",
                      f"{sign} splice", "Mini560 " + (pad if pad == "IN+" else "IN- (may be marked GND)"),
                      f"{'red' if sign == '+' else 'black'} 18 AWG"))

    # 4 motor power: front motors up to the front driver, rear motors down to the rear driver
    for m, board, (near, far) in [("FL", "F", ("M2A", "M2B")), ("FR", "F", ("M1B", "M1A")),
                                  ("RL", "R", ("M1B", "M1A")), ("RR", "R", ("M2A", "M2B"))]:
        up = m[0] == "F"
        out = 1 if m[1] == "L" else -1   # direction the leads leave the plug
        for k, (wire, term) in enumerate([("M+", near), ("M-", far)]):
            x0, y0 = T[f"{m}.{wire}"]
            tx, ty = T[f"{board}.{term}"]
            lane_x = x0 + out * (4 + 3 * k)
            lane_y = (416 - 3 * k) if up else (11.5 + 2.5 * k)
            w.append(Wire("drivers", ENC_COL[wire], MOTOR, [(x0, y0), (lane_x, y0), (lane_x, lane_y), (tx, lane_y), (tx, ty)],
                          "screw", f"{MOTOR_NAME[m]} motor, {'red' if wire == 'M+' else 'white'} ({wire})",
                          f"{'front' if up else 'rear'} MDD3A {term}", "in the motor's cable"))

    # 5 encoder A / B to the Pico
    routes = {   # motor: [(wire, pico pin, lane x, turn y)]
        "FL": [("A", 2, 251, 242), ("B", 1, 248, 239)],
        "RL": [("A", 14, 246, 235), ("B", 15, 243, 232)],
        "FR": [("A", 32, 359, 176), ("B", 34, 362, 180)],
        "RR": [("A", 20, 364, 245), ("B", 19, 367, 252)],
    }
    for m, rs in routes.items():
        for wire, pn, lx, ty in rs:
            x0, y0 = T[f"{m}.{wire}"]
            px, py = T[f"P{pn}"]
            gp = PICO_USE[pn][0]
            w.append(Wire("enc_sig", ENC_COL[wire], THIN, [(x0, y0), (lx, y0), (lx, ty), (px, ty), (px, py)], "pin",
                          f"{MOTOR_NAME[m]} motor, {'yellow' if wire == 'A' else 'green'} ({wire})", f"Pico {gp} [{pn}]",
                          "in the motor's cable",
                          mark={("FL", "B"): (332, 239), ("RL", "B"): (243, 190)}.get((m, wire))))

    # 6 encoder power: GND spliced in front and rear pairs, VCC all four into one splice on 3V3(OUT)
    fg, rg = G_SPLICE["front"][0], G_SPLICE["rear"][0]
    gnd_routes = {
        "FL": ("front", [(257, 301), (257, fg[1]), fg]),
        "FR": ("front", [(353, 301), (353, fg[1]), fg]),
        "RL": ("rear", [(253, 119), (253, rg[1]), rg]),
        "RR": ("rear", [(357, 119), (357, rg[1]), rg]),
    }
    for m, (end, rest) in gnd_routes.items():
        w.append(Wire("enc_sig", BLACK, THIN, [T[f"{m}.GND"]] + rest, "end",
                      f"{MOTOR_NAME[m]} motor, black (GND)", f"{end} GND splice", "in the motor's cable"))
    for end, (xy, pn) in G_SPLICE.items():
        w.append(Wire("enc_sig", BLACK, THIN, [T[f"P{pn}"], xy], "pin_joint_end",
                      f"{end} GND splice", f"Pico GND [{pn}]", "half a female-female jumper"))
    sv = V_SPLICE
    vcc_routes = {
        "RR": [(360, 121), (360, sv[1]), sv],
        "RL": [(250, 121), (250, sv[1]), sv],
        "FL": [(241, 299), (241, 171), (sv[0] - 5, 171), (sv[0] - 2, sv[1] + 2), sv],
        "FR": [(371, 299), (371, 171), (sv[0] + 5, 171), (sv[0] + 2, sv[1] + 2), sv],
    }
    for m, rest in vcc_routes.items():
        w.append(Wire("enc_sig", ENC_COL["VCC"], THIN, [T[f"{m}.VCC"]] + rest, "end",
                      f"{MOTOR_NAME[m]} motor, blue (VCC)", "3V3 splice", "in the motor's cable"))
    w.append(Wire("enc_sig", ENC_COL["VCC"], THIN, [T["P36"], sv], "pin_joint_end",
                  "3V3 splice", "Pico 3V3(OUT) [36]", "half a female-female jumper"))

    # 7 driver control: each driver's header to the Pico. The front driver's pins are on the Pico's
    # rear-side row and the rear driver's on its front-side row, so both sets pass round an end of it
    for b, pins in [("F", [21, 22, 23, 24, 11]), ("R", [6, 7, 8, 9, 10])]:
        names = ["M1A", "M1B", "GND", "M2A", "M2B"]
        for k, (pn, name) in enumerate(zip(pins, names)):
            px, py = T[f"P{pn}"]
            hx, hy = T[f"{b}.h{name}"]
            mark = None                   # numbers staggered so those on neighbouring wires don't overlap
            if b == "F" and pn <= 20:     # already on the side facing the front driver
                path = [(px, py), (px, 285), (hx, 285), (hx, hy)]
            elif b == "F":                # under the Pico, up past its left end
                low, side, high = 188 - 2.5 * k, 239 - 2.5 * k, 292 - 2.5 * k
                path = [(px, py), (px, low), (side, low), (side, high), (hx, high), (hx, hy)]
                mark = (side, 250 - 8 * k)
            else:                         # over the Pico, down past its right end
                high, side, low = 256 + 2.5 * k, 374 + 2.5 * k, 84 + 2.5 * k
                path = [(px, py), (px, high), (side, high), (side, low), (hx, low), (hx, hy)]
                mark = (side, 200 - 8 * k)
            w.append(Wire("control", SIG[k], SIGNAL, path, "pin2",
                          f"Pico {PICO_USE[pn][0]} [{pn}]", f"{'front' if b == 'F' else 'rear'} MDD3A header {name}",
                          "female-female jumper", key=f"ctl_{b}_{name}", mark=mark))

    # 8 battery divider, below the busy band under the Pico: GP26 -> junction; 10k to GND [28];
    # 47k down to the + run along the bottom
    gx, gy = T["P31"]
    nx, ny = T["P28"]
    jy = DIV_Y
    w.append(Wire("divider", (150, 150, 150), THIN, [(gx, jy), (gx, gy)], "pin",
                  "junction (47k + 10k + GP26 lead)", "Pico GP26 [31]", "GP26 lead (half a jumper)", mark=(gx, jy + 13)))
    w.append(Wire("divider", (150, 150, 150), THIN, [(gx, jy), (gx - 3, jy)], "joint_start"))
    w.append(Wire("divider", BLACK, THIN, [(gx - 11.5, jy), (nx, jy), (nx, ny)], "pin",
                  "junction, through the 10k", "Pico GND [28]", "10k leg + GND lead (half a jumper)", mark=(nx, jy + 13)))
    w.append(Wire("divider", (150, 150, 150), THIN, [(gx, jy), (gx, jy - 4)], "end"))
    q = lever_port("+", 3)
    ty, cx, by = LANE_47K
    w.append(Wire("drivers", RED, THIN, [q, (q[0], ty), (cx, ty), (cx, by), (gx, by), (gx, jy - 20)], "splice_start",
                  "+ splice", "battery-sense harness: the red wire to the 47k", "red wire, 22-24 AWG",
                  mark=(gx, 60)))

    # 9 regulator -> Pi 5V / GND
    w.append(Wire("pi_power", RED, SIGNAL, [T["buck_OUT+"], (548, T["buck_OUT+"][1]), (548, 172), (pin(4)[0], 172), pin(4)],
                  "dupont", "Mini560 OUT+", "Pi pin 4 (5V)", "red 20 AWG, female Dupont end"))
    w.append(Wire("pi_power", BLACK, SIGNAL, [T["buck_OUT-"], (544, T["buck_OUT-"][1]), (544, 176), (pin(6)[0], 176), pin(6)],
                  "dupont", "Mini560 OUT- (may be marked GND)", "Pi pin 6 (GND)", "black 20 AWG, female Dupont end"))
    # 10 STEMMA QT: Pi header -> IMU (round the right of the sensors), then board to board
    x0 = SENSORS["imu"][0] + QT_HALF
    for i, n in enumerate(QT):
        lane_x, lane_y = 680 - 2 * i, 120 + 2 * i
        pn = PI_PINS["QGND" if n == "GND" else n]
        px, py = pin(pn)
        w.append(Wire("sensors", QT_COL[n], QT_G, [(x0, QT_Y + QT_DY[n]), (lane_x, QT_Y + QT_DY[n]), (lane_x, lane_y),
                                                  (px, lane_y), (px, py)], "dupont",
                      "Pi pins 1, 3, 5, 9" if i == 0 else "", "IMU STEMMA QT socket" if i == 0 else "",
                      "150 mm STEMMA QT to female sockets cable: red 3V3 on pin 1, blue SDA 3, yellow SCL 5, black GND 9"
                      if i == 0 else ""))
    for a, b, length in [("imu", "front", "100 mm"), ("front", "rear", "400-500 mm")]:
        xa, xb = SENSORS[a][0] - QT_HALF, SENSORS[b][0] + QT_HALF
        for i, n in enumerate(QT):
            y = QT_Y + QT_DY[n]
            name = {"imu": "IMU", "front": "front ToF", "rear": "rear ToF"}
            w.append(Wire("sensors", QT_COL[n], QT_G, [(xa, y), (xa - 3, y), ((xa + xb) / 2, y - 6), (xb + 3, y), (xb, y)],
                          "qt", f"{name[a]}, other STEMMA QT socket" if i == 0 else "",
                          f"{name[b]} STEMMA QT socket" if i == 0 else "", f"{length} STEMMA QT cable" if i == 0 else ""))
    # 11 XSHUT -> GPIO23 / GPIO24
    for k, y in [("rear", 196), ("front", 200)]:
        x, y0 = T["xshut_" + k]
        pn = PI_PINS["xshut_" + k]
        px, py = pin(pn)
        w.append(Wire("xshut", XSHUT_COL[k], SIGNAL, [(x, y0), (x, y), (px, y), (px, py)], "dupont",
                      f"{k} ToF XSHUT pad", f"Pi pin {pn} ({PIN_NAMES[pn]})", "wire soldered to the pad, female Dupont end",
                      key=f"xshut_{k}"))
    # 12 Pico USB cable to the Pi's inner USB pair
    ux, uy = place(PICO, (25.5 + 3, 0), PICO_SCALE)
    w.append(Wire("usb", USB_COL, USB_G, [(ux, uy), (530, uy), (530, 15), (657, 15), (657, PI[1] + 9), (PI[0] + 88, PI[1] + 9)],
                  "usb", "Pico micro-USB", "Pi USB port (the pair nearest the middle of the car)", "right-angle USB cable"))
    # 13 e-paper dashboard: USB-C to one of the Pi's blue USB 3 ports
    dx, dy = DISP[0] - 32.2, DISP[1]
    w.append(Wire("display", USB_COL, USB_G, [(dx, dy), (dx, 10.8), (665, 10.8), (665, PI[1] + 27), (PI[0] + 88, PI[1] + 27)],
                  "usbc", "dashboard USB-C (on its lower long edge)", "Pi USB 3 port (blue)", "USB-C to USB-A cable, about 30 cm, with a magnetic adapter at the display"))
    w[-1].extra = [(DISP[0] - 66, DISP[1] + 42), (W, PI[1] + 40)]   # keep the board and the USB label in its step picture
    return w


# ---------- OpenSCAD scene ----------

PARTS = {"lipo", "xt60", "switch", "mdd", "buck", "pico", "motors", "wheels", "pi", "display", "imu", "tof"}


def scad_scene(hide=()):
    """The boards laid out flat. `hide`: PARTS to leave out (not in the car yet at that step)."""
    on = lambda name: name not in hide

    def tr(p, body, z=0):
        return f"translate([{p[0]}, {p[1]}, {z}]) rotate({p[2]}) mirror([{int(p[3])}, 0, 0]) {body}\n"

    s = f'include <{os.path.join(CAD, "car.scad")}>\npart = "none";\n'
    s += f"color([1, 1, 1]) translate([0, 0, -60]) cube([{W}, {H}, 1]);\n"
    if on("lipo"):
        s += tr(LIPO, "lipo(batt, label_rot = 180);")
    if on("xt60"):
        x, y, l, wd = XT60_MATE
        s += f'color("gold") translate([{x}, {y}, 9]) cube([{l}, {wd}, 8]);\n'
        s += f'color([0.3, 0.25, 0]) translate([{x + l / 2}, {y + wd / 2}, 17]) linear_extrude(0.2) ' \
             f'text("XT60", size = 2.6, halign = "center", valign = "center");\n'
    if on("switch"):
        s += f"translate([{SWITCH[0]}, {SWITCH[1]}, 0]) rotate([0, -90, -90]) toggle_switch(3);\n"
    if on("mdd"):
        s += tr(MDD_F, "mdd3a();") + tr(MDD_R, "mdd3a();")
    if on("buck"):
        s += tr(BUCK, "buck();")
    if on("pico"):
        s += tr(PICO, f"scale([{PICO_SCALE}, {PICO_SCALE}, 1]) pico();")
    for m, p in MOTORS.items():
        if on("motors"):
            s += f"translate([{p[0]}, {p[1]}, 0]) rotate({p[2]}) rotate([0, {180 if p[3] else 0}, 0]) motor(cable = false);\n"
        if on("wheels"):
            right = m[1] == "R"
            wx = p[0] + (4 + 2) * (1 if right else -1)
            s += f"translate([{wx}, {p[1]}, 0]) rotate([0, {90 if right else -90}, 0]) wheel();\n"
    if on("pi"):
        s += tr(PI, "pi4(pi_board, pi_holes);")
    if on("display"):   # turned screen up: board x runs leftward from DISP, board y up from its USB-C edge
        s += f"translate([{DISP[0]}, {DISP[1] + 1}, 8]) rotate([0, 180, 0]) crowpanel();\n"
    for k, p in SENSORS.items():
        if on("imu" if k == "imu" else "tof"):
            s += tr(p, "mpu6050(qt_board, qt_holes);" if k == "imu" else "vl53l1x(qt_board, qt_holes);")
    return s


def render_scene(hide=()):
    with tempfile.TemporaryDirectory() as tmp:
        scad, png = os.path.join(tmp, "wiring.scad"), os.path.join(tmp, "wiring.png")
        open(scad, "w").write(scad_scene(hide))
        subprocess.run([OPENSCAD, "-o", png, f"--imgsize={W * PX + 200},{H * PX + 200}", "--projection=ortho",
                        f"--camera={W / 2},{H / 2},0,0,0,0,1000", "--viewall", "--colorscheme=Tomorrow Night",
                        scad], check=True, capture_output=True)
        im = Image.open(png).convert("RGB")
    # crop to the white sheet
    bg = im.getpixel((2, 2))
    sheet = Image.eval(ImageChops.difference(im, Image.new("RGB", im.size, bg)).convert("L"),
                       lambda v: 255 if v > 60 else 0)
    im = im.crop(sheet.getbbox()).resize((W * PX, H * PX), Image.LANCZOS)
    # the lit sheet renders grey: lift it to near white
    paper = im.getpixel((10, 10))
    mask = Image.eval(ImageChops.difference(im, Image.new("RGB", im.size, paper)).convert("L"),
                      lambda v: 255 if v < 4 else 0)
    im.paste((250, 250, 248), mask=mask)
    return im


# ---------- Drawing ----------

def to_px(p):
    return (p[0] * PX, (H - p[1]) * PX)


def font(size_mm, bold=False):
    return ImageFont.truetype(BOLD if bold else REGULAR, int(size_mm * PX))


def fillet(points, r=2.5):
    """Round the corners of a polyline."""
    if len(points) < 3:
        return points
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        d1 = math.dist(a, b)
        d2 = math.dist(b, c)
        rr = min(r, d1 / 2, d2 / 2)
        if rr < 0.1:
            out.append(b)
            continue
        p1 = (b[0] + (a[0] - b[0]) * rr / d1, b[1] + (a[1] - b[1]) * rr / d1)
        p2 = (b[0] + (c[0] - b[0]) * rr / d2, b[1] + (c[1] - b[1]) * rr / d2)
        for t in [i / 8 for i in range(9)]:   # quadratic Bezier through the corner
            out.append(((1 - t) ** 2 * p1[0] + 2 * (1 - t) * t * b[0] + t * t * p2[0],
                        (1 - t) ** 2 * p1[1] + 2 * (1 - t) * t * b[1] + t * t * p2[1]))
    out.append(points[-1])
    return out


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


PAPER = (250, 250, 248)


def fade_col(c, f):
    return tuple(int(v + (p - v) * f) for v, p in zip(c, PAPER))


def draw_wire(d, colour, gauge, path, kind, fade=0.0):
    if fade:   # earlier steps: the same wire, washed out towards the paper
        d0 = d
        class Faded:
            def line(self, xy, fill, **k): d0.line(xy, fill=fade_col(fill, fade), **k)
            def ellipse(self, xy, fill=None, outline=None, **k):
                d0.ellipse(xy, fill=fill and fade_col(fill, fade), outline=outline and fade_col(outline, fade), **k)
            def rectangle(self, xy, fill=None, outline=None, **k):
                d0.rectangle(xy, fill=fill and fade_col(fill, fade), outline=outline and fade_col(outline, fade), **k)
        d = Faded()
    pts = [to_px(p) for p in fillet(path)]
    wpx = int(gauge * PX)
    outline = shade(colour, 0.45) if sum(colour) > 200 else (10, 10, 10)
    if sum(colour) > 600:
        outline = (120, 120, 120)
    d.line(pts, fill=outline, width=wpx + 4, joint="curve")
    d.line(pts, fill=colour, width=wpx, joint="curve")
    hl = shade(colour, 1.5) if sum(colour) > 150 else (95, 95, 100)
    d.line([(x - wpx * 0.18, y - wpx * 0.18) for x, y in pts], fill=hl, width=max(2, wpx // 4), joint="curve")
    for end in (pts[0], pts[-1]):
        r = wpx / 2 + 2
        d.ellipse([end[0] - r, end[1] - r, end[0] + r, end[1] + r], fill=outline)
        r = wpx / 2
        d.ellipse([end[0] - r, end[1] - r, end[0] + r, end[1] + r], fill=colour)
    if kind == "screw":   # bare copper under the screw
        x, y = pts[-1]
        r = wpx * 0.35
        d.ellipse([x - r, y - r, x + r, y + r], fill=(205, 125, 60))
    if kind == "splice_screw":
        x, y = pts[-1]
        r = wpx * 0.35
        d.ellipse([x - r, y - r, x + r, y + r], fill=(205, 125, 60))
    if kind == "joint_screw":
        x, y = pts[-1]
        r = wpx * 0.35
        d.ellipse([x - r, y - r, x + r, y + r], fill=(205, 125, 60))
    if kind in ("joint", "joint_start", "joint_screw"):   # solder joint
        x, y = pts[-1] if kind == "joint" else pts[0]
        r = wpx * 0.9
        d.ellipse([x - r, y - r, x + r, y + r], fill=(185, 185, 190), outline=(90, 90, 90), width=3)
    if kind == "qt":   # JST SH plugs in the sockets
        pass
    if kind in ("pin", "pin2", "pin_joint", "pin_start"):   # female Dupont housing on a header pin
        for x, y in ([pts[0], pts[-1]] if kind == "pin2" else [pts[0]] if kind == "pin_start" else [pts[-1]]):
            s = 1.15 * PX
            d.rectangle([x - s, y - s, x + s, y + s], fill=(25, 25, 25), outline=(90, 90, 90), width=1)
    if kind == "pin_joint_end":   # Dupont on the pin, splice at the far end
        x, y = pts[0]
        s = 1.15 * PX
        d.rectangle([x - s, y - s, x + s, y + s], fill=(25, 25, 25), outline=(90, 90, 90), width=1)
    if kind == "usbc":   # USB-C plug on the dashboard's lower edge, USB-A plug in the Pi
        x, y = pts[0]
        d.rectangle([x - 2.6 * PX, y, x + 2.6 * PX, y + 7 * PX], fill=(40, 40, 44), outline=(10, 10, 10), width=2)
        x, y = pts[-1]
        d.rectangle([x, y - 3.5 * PX, x + 9 * PX, y + 3.5 * PX], fill=(40, 40, 44), outline=(10, 10, 10), width=2)
    if kind == "usb":   # micro-USB plug on the Pico end, USB-A plug in the Pi
        x, y = pts[0]
        d.rectangle([x - 1 * PX, y - 2.2 * PX, x + 4 * PX, y + 2.2 * PX], fill=(40, 40, 44), outline=(10, 10, 10), width=2)
        x, y = pts[-1]
        d.rectangle([x, y - 3.5 * PX, x + 9 * PX, y + 3.5 * PX], fill=(40, 40, 44), outline=(10, 10, 10), width=2)
    if kind == "pin_joint":
        x, y = pts[0]
        r = wpx * 1.6
        d.ellipse([x - r, y - r, x + r, y + r], fill=(185, 185, 190), outline=(90, 90, 90), width=3)
    if kind == "lug":   # soldered onto a switch lug
        x, y = pts[-1]
        r = wpx * 0.6
        d.ellipse([x - r, y - r, x + r, y + r], fill=(190, 190, 195), outline=(110, 110, 110), width=2)
    if kind == "dupont":   # female Dupont housing on the header pin
        x, y = pts[-1]
        s = CALL_PITCH * PX * 0.42
        d.rectangle([x - s, y - s, x + s, y + s], fill=(25, 25, 25), outline=(80, 80, 80), width=2)
        d.rectangle([x - s * 0.3, y - s * 0.3, x + s * 0.3, y + s * 0.3], fill=(200, 160, 40))


def tag(im, xy, text, size=2.8, fill=(255, 255, 255), ink=(30, 30, 30), rotate=0, bold=True):
    f = font(size, bold)
    l, t, r, b = f.getbbox(text)
    pad = int(0.8 * PX)
    box = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle([0, 0, box.width - 1, box.height - 1], radius=pad, fill=fill + (235,),
                         outline=shade(ink, 1) + (255,), width=2)
    bd.text((pad - l, pad - t), text, font=f, fill=ink)
    if rotate:
        box = box.rotate(rotate, expand=True, resample=Image.BICUBIC)
    x, y = to_px(xy)
    im.alpha_composite(box, (int(x - box.width / 2), int(y - box.height / 2)))


def text(d, xy, s, size, bold=False, fill=(40, 40, 40), anchor="la"):
    d.text(to_px(xy), s, font=font(size, bold), fill=fill, anchor=anchor)


def draw_callout(d):
    x0, y0 = pin(1)
    x1, y1 = pin(40)
    m = CALL_PITCH * 0.75
    box = [to_px((x0 - m, y1 + m)), to_px((x1 + m, y0 - m))]
    # leader lines back to the real header on the Pi
    hx0, hx1, hy = PI[0] + 8.7, PI[0] + 8.7 + 19 * 2.54, PI[1] + 56 - 2.5
    for a, b in [((hx0, hy), (x0 - m, y0 - m)), ((hx1, hy), (x1 + m, y0 - m))]:
        pa, pb = to_px(a), to_px(b)
        n = int(math.dist(pa, pb) / 18)
        for i in range(0, n, 2):
            d.line([(pa[0] + (pb[0] - pa[0]) * i / n, pa[1] + (pb[1] - pa[1]) * i / n),
                    (pa[0] + (pb[0] - pa[0]) * (i + 1) / n, pa[1] + (pb[1] - pa[1]) * (i + 1) / n)],
                   fill=(120, 120, 120), width=3)
    d.rounded_rectangle([box[0][0] - 12, box[0][1] - 12, box[1][0] + 12, box[1][1] + 12], radius=18,
                        fill=(30, 30, 32), outline=(110, 110, 110), width=3)
    f = font(1.7, True)
    for n in range(1, 41):
        x, y = to_px(pin(n))
        s = CALL_PITCH * PX * 0.18
        used = n in PIN_NAMES
        col = (225, 185, 60) if used else (150, 125, 60)
        if n == 1:
            d.rectangle([x - s * 1.9, y - s * 1.9, x + s * 1.9, y + s * 1.9], outline=(255, 255, 255), width=3)
        d.rectangle([x - s, y - s, x + s, y + s], fill=col)
        d.text((x, y + (s + 6) * (1 if n % 2 else -1)), str(n), font=f,
               fill=(200, 200, 200), anchor="mt" if n % 2 else "mb")


def resistor(d, a, b, bands, label):
    """Through-hole resistor body between points a and b (horizontal or vertical)."""
    pa, pb = to_px(a), to_px(b)
    horiz = abs(pa[1] - pb[1]) < 1
    t = 1.6 * PX
    box = [min(pa[0], pb[0]) - (0 if horiz else t), min(pa[1], pb[1]) - (t if horiz else 0),
           max(pa[0], pb[0]) + (0 if horiz else t), max(pa[1], pb[1]) + (t if horiz else 0)]
    d.rounded_rectangle(box, radius=t * 0.8, fill=(222, 196, 150), outline=(140, 115, 80), width=2)
    for k, c in enumerate(bands):
        f = 0.25 + 0.18 * k
        if horiz:
            x = box[0] + (box[2] - box[0]) * f
            d.rectangle([x - 4, box[1] + 2, x + 4, box[3] - 2], fill=c)
        else:
            y = box[3] - (box[3] - box[1]) * f
            d.rectangle([box[0] + 2, y - 4, box[2] - 2, y + 4], fill=c)
    text(d, ((a[0] + b[0]) / 2 + (0 if horiz else 2.6), (a[1] + b[1]) / 2 + (2.4 if horiz else 0)), label, 2.4,
         True, (90, 70, 40), "mb" if horiz else "lm")


def splice(d, sign, fade=0.0):
    """A soldered pigtail splice: the leads' ends side by side inside black adhesive heat shrink,
    its far end pinched shut."""
    cx, cy = LEVER[sign]
    w, h = LEVER_SIZE
    c = lambda col: fade_col(col, fade) if fade else col
    a, b = to_px((cx - w / 2, cy + h / 2)), to_px((cx + w / 2, cy - h / 2))
    d.rounded_rectangle([a[0], a[1], b[0], b[1]], radius=int(3 * PX), fill=c((38, 38, 42)), outline=c((10, 10, 10)), width=3)
    p, q = to_px((cx - w / 2 + 2, cy + h / 2 + 2.2)), to_px((cx + w / 2 - 2, cy + h / 2 - 0.5))
    d.rounded_rectangle([p[0], p[1], q[0], q[1]], radius=6, fill=c((60, 60, 66)), outline=c((10, 10, 10)), width=2)
    p, q = to_px((cx - w / 2 + 2.5, cy + h / 2 - 2)), to_px((cx + w / 2 - 2.5, cy + h / 2 - 3.2))
    d.rounded_rectangle([p[0], p[1], q[0], q[1]], radius=4, fill=c((95, 95, 102)))
    d.text(to_px((cx, cy)), "+" if sign == "+" else "\u2212", font=font(6, True),
           fill=c((235, 70, 70) if sign == "+" else (230, 230, 230)), anchor="mm")


def fuse(d, xy):
    x, y = to_px(xy)
    w, h = 5 * PX, 2.2 * PX
    d.rounded_rectangle([x - w, y - h, x + w, y + h], radius=6, fill=(230, 60, 60), outline=(120, 20, 20), width=3)
    d.text((x, y), "7.5A", font=font(2.2, True), fill=(255, 255, 255), anchor="mm")


STEP_ORDER = ["battery", "drivers", "enc_sig", "control", "divider",
              "sensors", "xshut", "pi_power", "usb", "display"]
FADE = 0.72


def number_mark(im, xy, n):
    """Numbered disc on a wire, matching the row in the guide's table."""
    x, y = to_px(xy)
    r = int(2.3 * PX)
    d = ImageDraw.Draw(im)
    d.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill=(255, 255, 255))
    d.ellipse([x - r, y - r, x + r, y + r], fill=(20, 90, 200), outline=(255, 255, 255), width=3)
    d.text((x, y), str(n), font=font(2.6, True), fill=(255, 255, 255), anchor="mm")


def mark_point(path):
    """Middle of the longest straight run of a path."""
    segs = list(zip(path, path[1:]))
    a, b = max(segs, key=lambda ab: math.dist(*ab))
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def draw(base, step=None, hide=()):
    """The diagram with every wire (step None), or with the wires of `step` in full colour,
    earlier steps' wires faded and later ones left out. `hide`: the PARTS left out of `base`, whose
    labels are left out too. Returns (image, numbered wires)."""
    im = base.copy()
    d = ImageDraw.Draw(im)
    on = lambda name: name not in hide
    k = STEP_ORDER.index(step) if step else len(STEP_ORDER)
    state = lambda st: 0 if step is None or st == step else (FADE if STEP_ORDER.index(st) < k else None)

    if on("pi"):
        draw_callout(d)
    ws = wires()
    for w in sorted(ws, key=lambda w: (state(w.step) != FADE, w.colour != BLACK)):   # faded, then black, under the rest
        f = state(w.step)
        if f is not None:
            draw_wire(d, w.colour, w.gauge, w.path, w.kind, f)
    gx = T["P31"][0]
    if state("drivers") is not None:    # the battery-sense harness: spliced on the bench, first shown in the car here
        resistor(d, (gx, DIV_Y - 4), (gx, DIV_Y - 20), [(245, 200, 40), (140, 70, 190), (245, 135, 20)], "47k")
        resistor(d, (gx - 11.5, DIV_Y), (gx - 3, DIV_Y), [(120, 70, 30), (30, 30, 30), (245, 135, 20)], "10k")
    if state("battery") is not None:
        fuse(d, (181.5, 391))
    for sign in ("+", "-"):
        f = state("drivers")
        if f is not None:
            splice(d, sign, f)
            if not f:
                cx, cy = LEVER[sign]
                tag(im, (cx, cy + LEVER_SIZE[1] / 2 + 5), f"{sign.replace('-', '−')} splice: "
                    + ("5 leads" if sign == "+" else "4 leads") + ", soldered", 1.9, fill=(235, 235, 235))
    f = state("enc_sig")
    if f is not None:   # the 3V3 splice
        x, y = to_px(V_SPLICE)
        r = 1.6 * PX
        col, edge = fade_col((185, 185, 190), f), fade_col((60, 60, 60), f)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=edge, width=3)
        if not f:
            tag(im, (V_SPLICE[0] - 10, V_SPLICE[1] - 5), "3V3 splice", 1.9, fill=(225, 235, 255))
        for end, (xy, pn) in G_SPLICE.items():
            x, y = to_px(xy)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=edge, width=3)
            if not f:
                tag(im, (xy[0] + (-11 if end == "front" else 11), xy[1] + (4 if end == "front" else -4)),
                    f"GND splice", 1.9, fill=(230, 230, 230))

    # terminal and pin tags
    for b, dy in (("F", 6.5), ("R", -6.5)):
        for name in MDD_TERMS if on("mdd") else []:
            x, y = T[f"{b}.{name}"]
            tag(im, (x, y + dy), name.replace("-", "−"), 1.7, rotate=90)
    for name in BUCK_PINS if on("buck") else []:
        x, y = T["buck_" + name]
        tag(im, (x + (-3 if name.startswith("IN") else 3), y + (6.5 if name.endswith("+") else -6.5)),
            name.replace("-", "−"), 1.9)
    for n, (gp, what) in PICO_USE.items() if on("pico") else []:
        x, y = T[f"P{n}"]
        tag(im, (x, y + (-6.5 if n <= 20 else 6.5)), f"{n} {gp}", 1.6, rotate=90)
    for name in PI_PINS.values() if on("pi") else []:
        x, y = pin(name)
        label = f"{name} {PIN_NAMES[name]}"
        tag(im, (x, y + (-14 if name % 2 else 15)), label, 2.2, rotate=90)
    for k_ in ("rear", "front") if on("tof") else []:
        x, y = T["xshut_" + k_]
        tag(im, (x, y - 6), "XSHUT", 2.0)
    if on("pi"):
        tag(im, (612, 20), "lower USB pair: Pico cable", 2.2, fill=(235, 235, 235))
    if state("display") is not None and on("pi"):
        tag(im, (681, 64), "USB 3: dashboard", 2.2, fill=(235, 235, 235))

    # part names
    bold = lambda xy, s, a="ma", size=4: text(d, xy, s, size, True, anchor=a)
    small = lambda xy, s, a="ma", size=3: text(d, xy, s, size, False, (85, 85, 85), anchor=a)
    if on("lipo"):
        bold((64, 384), "3S LiPo"), small((64, 379), "11.1 V 2200 mAh 50C, XT60")
    if on("switch"):
        bold((205, 404), "Main switch", "la", 3.4), small((205, 399.5), "MTS-101, 6 A", "la", 2.6)
    if on("mdd"):
        bold((294, 393), "MDD3A front", "ra", 3.4), small((294, 388.5), "M1 front right,", "ra", 2.6)
        small((294, 384.5), "M2 front left", "ra", 2.6)
        bold((312, 47), "MDD3A rear", "la", 3.4), small((312, 42.5), "M1 rear left, M2 rear right", "la", 2.6)
    if on("pico"):
        bold((227, 268), "Raspberry Pi Pico", "ra", 3.4), small((227, 263.5), "drawn at twice its size", "ra", 2.6)
    if on("buck"):
        bold((520, 424), "Mini560", size=3.4), small((520, 419.5), "5 V regulator for the Pi", size=2.6)
    if on("motors"):
        for m, (lbl, xy) in {"FL": ("Left front", (190, 340)), "RL": ("Left rear", (190, 80)),
                             "FR": ("Right front", (420, 340)), "RR": ("Right rear", (420, 80))}.items():
            text(d, xy, lbl, 3.2, True, (60, 60, 60), "ma")
        text(d, (190, 334.5), "JGA25-370 + encoder", 2.6, False, (110, 110, 110), "ma")
    text(d, (195, 208), "▲ FRONT", 3.4, True, (130, 130, 130), "ma")
    if on("pi"):
        bold((602.5, 90), "Raspberry Pi 4", size=3.4)
        text(d, (603, 134), "Pi GPIO header", 3, True, (50, 50, 50), "ma")
        text(d, (603, 129.5), "enlarged, pin 1 boxed", 2.6, False, (90, 90, 90), "ma")
    if on("display"):
        bold((DISP[0] - 31.6, DISP[1] + 41), "E-paper dashboard", size=3.4)
        small((DISP[0] - 31.6, DISP[1] + 36.5), "CrowPanel ESP32-S3 2.13 in., screen up", size=2.6)
    for k_, (title, sub_) in {"rear": ("Rear ToF", "VL53L1X  0x29"), "imu": ("IMU", "MPU-6050  0x68"),
                              "front": ("Front ToF", "VL53L1X  0x30")}.items():
        if on("imu" if k_ == "imu" else "tof"):
            x = SENSORS[k_][0]
            bold((x, QT_Y + 17), title, size=3.4), small((x, QT_Y + 12.5), sub_, size=2.6)
    if on("imu") or on("tof"):
        bold((613, 262), "Sensors: STEMMA QT chain", size=3.6)
        small((613, 257), "I2C, 3.3 V; front ToF moved to 0x30 at start-up", size=2.6)

    numbered = []
    if step:
        for w in ws:
            if w.step == step and w.frm:
                numbered.append(w)
                number_mark(im, w.mark or mark_point(w.path), len(numbered))
    return im, numbered


def legend_and_notes(im):
    d = ImageDraw.Draw(im)
    # title, legend, notes
    text(d, (8, H - 8), "Charles - wiring", 9, True, (25, 25, 25), "lt")
    text(d, (8, H - 20), "Connect by the printed labels on each board; positions on yours may differ.",
         3.2, False, (80, 80, 80), "lt")
    y = 368
    text(d, (8, y), "Wires", 4.2, True, (30, 30, 30), "lt")
    legend = [(RED, POWER, "Battery +, 18 AWG"), (BLACK, POWER, "Battery −, 18 AWG"),
              (RED, MOTOR, "Motor + / − (red / white,"), (WHITE, MOTOR, "  in the motor's cable)"),
              (ENC_COL["A"], THIN, "Encoder A / B (yellow / green)"),
              (SIG[0], SIGNAL, "Signals: female Dupont jumpers")]
    for i, (c, g, s_) in enumerate(legend):
        yy = y - 10 - i * 6.5
        draw_wire(d, c, g, [(10, yy), (26, yy)], "end")
        text(d, (30, yy), s_, 2.9, False, (50, 50, 50), "lm")
    yy = y - 10 - len(legend) * 6.5
    for n in QT:
        draw_wire(d, QT_COL[n], QT_G, [(10, yy + QT_DY[n]), (26, yy + QT_DY[n])], "end")
    text(d, (30, yy), "STEMMA QT cable", 2.9, False, (50, 50, 50), "lm")
    jx, jy = to_px((18, yy - 7))
    d.ellipse([jx - 12, jy - 12, jx + 12, jy + 12], fill=(185, 185, 190), outline=(90, 90, 90), width=3)
    text(d, (30, yy - 7), "Solder joint, heat shrink", 2.9, False, (50, 50, 50), "lm")
    notes = [
        "Notes",
        "1  7.5 A inline fuse (the switch is 6 A).",
        "2  The switch cuts everything, the divider",
        "    too: off means no drain on the LiPo.",
        "3  The + and − leads join in two soldered",
        "    splices under adhesive heat shrink.",
        "4  Motor and encoder wires come in each",
        "    motor's 6-pin cable: red M+, white M−,",
        "    black GND, blue VCC, yellow A, green B.",
        "    Sellers' colours vary: check yours.",
        "5  Encoder GND (black): front pair spliced to",
        "    one jumper on pin 13, rear pair on 38. The",
        "    four VCC (blue) spliced to one on pin 36.",
        "6  Battery divider: 47k from BATT+ (after",
        "    the switch) to GP26, 10k from GP26 to",
        "    GND. Solder in line, heat shrink.",
        "7  A wheel turning or counting backwards is",
        "    fixed in software: drive.py --test.",
        "8  Pi 5 V: short 20 AWG leads with Dupont",
        "    ends on pins 4 and 6. Check the Mini560",
        "    reads 5.0-5.1 V before plugging them on.",
        "9  STEMMA QT: Pi to IMU 150 mm socket cable,",
        "    IMU to front ToF 100 mm, front to rear",
        "    ToF 400-500 mm. Solder the XSHUT wires.",
        "10 E-paper dashboard: one USB cable to a",
        "    blue USB 3 port on the Pi, with a USB-C",
        "    magnetic adapter at the display.",
    ]
    for i, s_ in enumerate(notes):
        text(d, (8, yy - 18 - i * 5.3), s_, 4.2 if i == 0 else 2.9, i == 0,
             (30, 30, 30) if i == 0 else (60, 60, 60), "lt")



def main():
    base = render_scene().convert("RGBA")
    im, _ = draw(base)
    legend_and_notes(im)
    out = im.convert("RGB").resize((W * FINAL, H * FINAL), Image.LANCZOS)
    out.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
