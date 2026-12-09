"""The guide's pinout pictures: every pin of the Pico and of the Pi's header, with what Charles
puts on each. build_guide.py calls make_all().
"""
import os

from PIL import Image, ImageDraw, ImageFont

import wiring_diagram as wd
from paths import IMAGES
from wire_pages import BOLD, REGULAR

OUT = os.path.join(IMAGES, "pinout")

PICO_NAMES = ("GP0 GP1 GND GP2 GP3 GP4 GP5 GND GP6 GP7 GP8 GP9 GND GP10 GP11 GP12 GP13 GND GP14 GP15 "
              "GP16 GP17 GND GP18 GP19 GP20 GP21 GND GP22 RUN GP26 GP27 GND GP28 ADC_VREF 3V3(OUT) 3V3_EN GND "
              "VSYS VBUS").split()
PI_NAMES = ("3V3 5V GPIO2/SDA 5V GPIO3/SCL GND GPIO4 GPIO14 GND GPIO15 GPIO17 GPIO18 GPIO27 GND GPIO22 GPIO23 "
            "3V3 GPIO24 GPIO10 GND GPIO9 GPIO25 GPIO11 GPIO8 GND GPIO7 GPIO0 GPIO1 GPIO5 GND GPIO6 GPIO12 "
            "GPIO13 GND GPIO19 GPIO16 GPIO26 GPIO20 GND GPIO21").split()

# pin -> (what's on it, kind)
PICO_USE = {
    1: ("front left encoder B (green)", "enc"), 2: ("front left encoder A (yellow)", "enc"),
    6: ("rear driver M1A (rear left)", "motor"), 7: ("rear driver M1B (rear left)", "motor"),
    8: ("rear driver GND", "gnd"),
    9: ("rear driver M2A (rear right)", "motor"), 10: ("rear driver M2B (rear right)", "motor"),
    11: ("front driver M2B (front left)", "motor"), 13: ("front encoders' GND splice", "gnd"),
    14: ("rear left encoder A (yellow)", "enc"), 15: ("rear left encoder B (green)", "enc"),
    19: ("rear right encoder B (green)", "enc"), 20: ("rear right encoder A (yellow)", "enc"),
    21: ("front driver M1A (front right)", "motor"), 22: ("front driver M1B (front right)", "motor"),
    23: ("front driver GND", "gnd"), 24: ("front driver M2A (front left)", "motor"),
    28: ("battery sense GND (10k)", "gnd"), 31: ("battery sense (47k + 10k)", "sense"),
    32: ("front right encoder A (yellow)", "enc"), 34: ("front right encoder B (green)", "enc"),
    36: ("encoders' 3V3 splice", "power"), 38: ("rear encoders' GND splice", "gnd"),
}
PI_USE = {
    1: ("sensor cable, red (3V3)", "power"), 3: ("sensor cable, blue (SDA)", "sensor"),
    4: ("5 V from the Mini560 OUT+", "power"), 5: ("sensor cable, yellow (SCL)", "sensor"),
    6: ("Mini560 OUT-", "gnd"), 9: ("sensor cable, black (GND)", "gnd"),
    16: ("rear distance sensor XSHUT", "sensor"), 18: ("front distance sensor XSHUT", "sensor"),
}
# the pictures must not drift from the wiring diagram
assert set(PICO_USE) == set(wd.PICO_USE), "pinout and wiring diagram disagree on the Pico"
assert set(PI_USE) == set(wd.PI_PINS.values()), "pinout and wiring diagram disagree on the Pi"

COLOURS = {"motor": (190, 90, 10), "enc": (30, 130, 60), "sensor": (30, 90, 190), "power": (190, 30, 30),
           "gnd": (40, 40, 44), "sense": (120, 60, 160)}
INK, FAINT, PAPER = (30, 30, 30), (150, 150, 150), (255, 255, 255)

W, TOP, ROW = 1800, 150, 44
MID = W // 2


def _font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REGULAR, size)


def _picture(path, title, note, names, use, rows):
    """`rows`: (left pin, right pin) from the top of the board down."""
    im = Image.new("RGB", (W, TOP + ROW * len(rows) + 20), PAPER)
    d = ImageDraw.Draw(im)
    d.text((MID, 45), title, font=_font(44, True), fill=INK, anchor="mm")
    d.text((MID, 105), note, font=_font(27), fill=(80, 80, 80), anchor="mm")
    d.rounded_rectangle([MID - 70, TOP - 8, MID + 70, TOP + ROW * len(rows) + 8], radius=12, fill=(22, 90, 45))
    for r, pair in enumerate(rows):
        y = TOP + ROW * r + ROW // 2
        for pin, side in zip(pair, (-1, 1)):      # -1: to the left of the board
            what, kind = use.get(pin, ("", None))
            colour = COLOURS.get(kind)
            x = MID + side * 36
            d.rounded_rectangle([x - 28, y - 18, x + 28, y + 18], radius=7, fill=colour or (225, 225, 225))
            d.text((x, y), str(pin), font=_font(23, True), fill=PAPER if colour else (90, 90, 90), anchor="mm")
            d.text((MID + side * 90, y), names[pin - 1], font=_font(25, bool(colour)),
                   fill=INK if colour else FAINT, anchor="lm" if side > 0 else "rm")
            if what:
                d.text((MID + side * 290, y), what, font=_font(28, True), fill=colour,
                       anchor="lm" if side > 0 else "rm")
    im.save(path)
    print(path)


def make_all():
    os.makedirs(OUT, exist_ok=True)
    _picture(os.path.join(OUT, "pico.png"), "Raspberry Pi Pico",
             "Seen from above, USB socket at the top. Grey pins stay empty.",
             PICO_NAMES, PICO_USE, [(n, 41 - n) for n in range(1, 21)])
    _picture(os.path.join(OUT, "pi.png"), "Raspberry Pi 4, 40-pin header",
             "Pin 1 is at the end away from the USB ports. Grey pins stay empty.",
             PI_NAMES, PI_USE, [(n, n + 1) for n in range(1, 40, 2)])
