"""The guide's controller picture: a front view of the 8BitDo Ultimate 2C Wireless with each control labelled
with what it does on Charles. build_guide.py calls make_all().
"""
import os

from PIL import Image, ImageDraw, ImageFont

from paths import IMAGES
from wire_pages import BOLD, REGULAR

OUT = os.path.join(IMAGES, "controller.png")
W, H = 1800, 1080
INK, GREY, PAPER = (30, 30, 30), (110, 110, 110), (255, 255, 255)
BODY, EDGE, KNOB, LINE = (204, 224, 207), (112, 140, 116), (92, 122, 98), (30, 90, 190)
PALE = (226, 240, 228)
SS = 3                                  # drawn this many times larger, then reduced, for smooth edges

# Positions below are on the controller's own grid (about 1760 x 1230), placed on the sheet by at()
OUTLINE = [(590, 42), (900, 36), (1240, 42), (1450, 68), (1600, 130), (1675, 300), (1730, 600), (1765, 950),
           (1720, 1150), (1620, 1215), (1510, 1140), (1390, 960), (1265, 870), (1100, 852), (900, 850),
           (700, 852), (545, 872), (430, 975), (295, 1135), (175, 1212), (80, 1135), (48, 930), (82, 600),
           (140, 300), (215, 130), (370, 68)]


def at(x, y):
    return (402 + 0.55 * x, 210 + 0.55 * y)


def _font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REGULAR, size)


def _smooth(points, steps=12):
    """A closed curve through the points (Catmull-Rom)."""
    out = []
    n = len(points)
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k - 1) % n] for k in range(4))
        for j in range(steps):
            t = j / steps
            out.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                    + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    return out


def _controller():
    im = Image.new("RGB", (W * SS, H * SS), PAPER)
    d = ImageDraw.Draw(im)
    px = lambda p: tuple(v * SS for v in at(*p))

    def circle(c, r, **kw):
        x, y = px(c)
        r *= 0.55 * SS
        kw["width"] = kw.get("width", 1) * SS
        d.ellipse([x - r, y - r, x + r, y + r], **kw)

    def box(x0, y0, x1, y1, r, **kw):
        d.rounded_rectangle([*px((x0, y0)), *px((x1, y1))], radius=r * 0.55 * SS, **kw)

    # triggers, then bumpers, peeking over the top from behind
    for x0, x1 in ((270, 520), (1290, 1540)):
        box(x0, -70, x1, 90, 60, fill=KNOB)
    for x0, x1 in ((215, 585), (1230, 1600)):
        box(x0, 8, x1, 170, 60, fill=BODY, outline=EDGE, width=3 * SS)

    pts = [px(p) for p in _smooth(OUTLINE)]
    d.polygon(pts, fill=BODY)
    d.line(pts + pts[:2], fill=EDGE, width=3 * SS, joint="curve")

    for c in ((385, 345), (1158, 632)):                          # sticks
        circle(c, 135, fill=PALE, outline=EDGE, width=2)
        circle(c, 108, fill=KNOB)
        circle(c, 78, fill=(108, 140, 114))
    circle((662, 632), 170, fill=PALE)                           # d-pad
    box(613, 482, 713, 782, 18, fill=KNOB)
    box(512, 582, 812, 682, 18, fill=KNOB)

    circle((673, 190), 45, fill=PALE, outline=EDGE, width=2)     # SELECT (-)
    box(650, 185, 696, 195, 3, fill=INK)
    circle((1142, 190), 45, fill=PALE, outline=EDGE, width=2)    # START (+)
    box(1119, 185, 1165, 195, 3, fill=INK)
    box(1137, 167, 1147, 213, 3, fill=INK)
    circle((908, 190), 56, fill=PALE, outline=INK, width=5)      # HOME
    for c in ((787, 325), (1030, 325)):                          # the two smaller buttons
        circle(c, 42, fill=PALE, outline=EDGE, width=2)

    for (x, y), name in (((1422, 217), "Y"), ((1295, 345), "X"), ((1550, 345), "B"), ((1422, 472), "A")):
        circle((x, y), 62, fill=KNOB)
        d.text(px((x, y)), name, font=_font(40 * SS, True), fill=PAPER, anchor="mm")
    return im.resize((W, H), Image.LANCZOS)


def make_all():
    im = _controller()
    d = ImageDraw.Draw(im)

    def label(from_, to, name, what, side, via=()):
        """A line from a point on the controller to a two-line label ending at sheet position `to`.
        side: which way the text runs from it."""
        start = at(*from_)
        d.line([start, *[at(*v) for v in via], to], fill=LINE, width=4, joint="curve")
        d.ellipse([start[0] - 8, start[1] - 8, start[0] + 8, start[1] + 8], fill=LINE, outline=PAPER, width=2)
        x, y = to
        if side in ("up", "down"):
            top = y - 66 if side == "up" else y + 6
            d.text((x, top + 18), name, font=_font(34, True), fill=INK, anchor="mm")
            d.text((x, top + 52), what, font=_font(29), fill=GREY, anchor="mm")
            return
        anchor, dx = ("rm", -14) if side == "left" else ("lm", 14)
        d.text((x + dx, y - 17), name, font=_font(34, True), fill=INK, anchor=anchor)
        d.text((x + dx, y + 19), what, font=_font(29), fill=GREY, anchor=anchor)

    label((340, -40), (400, 150), "LT", "reverse (triggers mode)", "left")
    label((250, 75), (400, 260), "LB", "top speed down", "left")
    label((310, 345), (400, 420), "Left stick", "see the drive modes", "left")
    label((540, 632), (400, 600), "D-pad", "not used", "left")
    label((1470, -40), (1420, 150), "RT", "forward (triggers mode)", "right")
    label((1560, 75), (1420, 245), "RB", "top speed up", "right")
    label((1440, 190), (1420, 335), "Y", "not used", "right")
    label((1580, 345), (1420, 430), "B", "stop; hold 3 s: shut down", "right")
    label((1450, 495), (1420, 535), "A", "heading hold on / off", "right")
    label((1295, 380), (1420, 640), "X", "obstacle stop on / off", "right", via=[(1320, 560)])   # round A
    label((1180, 690), (1420, 850), "Right stick", "see the drive modes", "right")
    label((673, 150), (700, 150), "SELECT (\u2212)", "next drive mode", "up")
    label((1142, 150), (1100, 150), "START (+)", "arm / disarm", "up")
    label((908, 215), (902, 800), "HOME", "wake and connect", "down")
    label((787, 335), (650, 800), "Lower small buttons", "both not used", "down", via=[(840, 460), (840, 850)])

    im.crop((0, 60, W, 900)).save(OUT)
    print(OUT)
