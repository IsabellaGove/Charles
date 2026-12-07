"""Where things are, for the scripts in this folder."""
import os

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
CAD = os.path.join(ROOT, "cad")                 # car.scad, components.scad, stl/
DOCS = os.path.join(ROOT, "docs")               # the guides and their pictures
IMAGES = os.path.join(DOCS, "images")
