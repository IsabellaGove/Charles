#!/usr/bin/env python3
"""Render the 3D assembly pictures (images/assembly/*.png and the whole-car views in images/)
from car.scad, each with its title. BUILD.md (build_guide.py) puts them in order with the wiring.

Usage: python3 tools/render_images.py
Needs OpenSCAD (path below) and Pillow.
"""
import os
import subprocess
from PIL import Image, ImageChops, ImageDraw, ImageFont

OPENSCAD = "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD"
from paths import CAD, DOCS, IMAGES
OUT = IMAGES
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
REGULAR = "/System/Library/Fonts/Supplemental/Arial.ttf"
VIEW = ["--imgsize=1400,1100", "--viewall", "--autocenter", "--colorscheme=Tomorrow"]
ISO = "--camera=0,0,0,58,0,35,600"
REAR = "--camera=0,0,0,70,0,215,600"
OPEN = "--camera=0,0,0,45,0,35,600"      # higher up, to see into the car

# 3D pictures of each assembly stage: (name, assembly stage in car.scad, title). The step text that
# goes with them is in build_guide.py, which writes BUILD.md.
STAGES = [
    ("base", 0, "The base"),
    ("switch", 1, "Main switch"),
    ("drivers", 2, "Motor drivers, Pico and Mini560"),
    ("motors", 3, "Motors and their hold-down ties"),
    ("pi_sensors", 4, "Pi 4 and sensors"),
    ("battery", 5, "Battery"),
    ("display", 8, "Dashboard"),
    ("wheels", 7, "Wheels and bumpers"),
    ("shell", 8, "Lid"),
]
STAGE_DIR = os.path.join(OUT, "assembly")

# whole-car views: (output file, defines, camera, title)
VIEWS = [
    ("exploded.png", {"part": "exploded"}, ISO, "Exploded view"),
    ("assembled.png", {"part": "assembly"}, ISO, "Assembled"),
    ("assembled_rear.png", {"part": "assembly"}, REAR, "Assembled - rear"),
    ("open.png", {"part": "layout"}, OPEN, None),          # lid off, uncaptioned: the README's picture
]


def scad_value(v):
    return f'"{v}"' if isinstance(v, str) else str(v)


def render(path, defines, camera):
    args = [OPENSCAD, "-o", path, camera, *VIEW]
    for k, v in defines.items():
        args += ["-D", f"{k}={scad_value(v)}"]
    subprocess.run(args + [os.path.join(CAD, "car.scad")], check=True, capture_output=True)


def trim(im, pad=40):
    bg = im.getpixel((im.width - 2, im.height - 2))
    bbox = ImageChops.difference(im, Image.new("RGB", im.size, bg)).getbbox()
    return im.crop((0, max(0, bbox[1] - pad), im.width, min(im.height, bbox[3] + pad)))


def caption(im, title, lines):
    head = 70 + 38 * len(lines) + 20
    out = Image.new("RGB", (im.width, im.height + head), "white")
    out.paste(im, (0, head))
    d = ImageDraw.Draw(out)
    d.text((40, 25), title, font=ImageFont.truetype(BOLD, 44), fill=(30, 30, 30))
    for i, line in enumerate(lines):
        d.text((40, 85 + 38 * i), line, font=ImageFont.truetype(REGULAR, 28), fill=(70, 70, 70))
    d.line([(40, head - 8), (im.width - 40, head - 8)], fill=(200, 200, 200), width=2)
    return out


def main():
    os.makedirs(STAGE_DIR, exist_ok=True)
    jobs = [(os.path.join(STAGE_DIR, f"{name}.png"), {"part": "step", "step": n}, ISO, title)
            for name, n, title in STAGES]
    jobs += [(os.path.join(OUT, f), d, cam, title) for f, d, cam, title in VIEWS]
    for path, defines, camera, title in jobs:
        render(path, defines, camera)
        im = trim(Image.open(path).convert("RGB"))
        (caption(im, title, []) if title else im).save(path)
        print(os.path.relpath(path, DOCS))


if __name__ == "__main__":
    main()
