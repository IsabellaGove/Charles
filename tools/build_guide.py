#!/usr/bin/env python3
"""Write BUILD.md, the build guide: fitting the parts and wiring them, in one sequence. Also writes
the wiring pictures in images/wiring/ (each the wiring diagram cropped to one step: that step's wires
in full colour with numbered discs matching the table rows, earlier steps' wires faded, later ones
left out) and re-renders images/wiring.png.

Usage: python3 tools/build_guide.py          (BUILD.md and the wiring pictures)
       python3 tools/build_guide.py --pdf    (the same, then BUILD.pdf and BUILD_TOTAL.pdf: needs pandoc and Google Chrome)
       python3 tools/build_guide.py --pdf-only   (just the two PDFs, from the current .md files)
The PDF's page styling is in build_pdf.css.
The 3D pictures it uses come from render_images.py (slow; run it after changing car.scad).
The wires and their from/to text live in wiring_diagram.py; the step text here.
"""
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

import controller
import electronics_data as ed
import pinouts
import wiring_diagram as wd
import wire_pages as wp
from render_images import STAGE_DIR, STAGES, caption

from paths import DOCS, IMAGES, TOOLS
IMG_DIR = os.path.join(IMAGES, "wiring")
DOC = os.path.join(DOCS, "BUILD.md")                # the guide
DOC_TOTAL = os.path.join(DOCS, "BUILD_TOTAL.md")    # the same, with a page for every wire
TOTAL_ONLY = ("<!--total-->", "<!--/total-->")       # marks what only BUILD_TOTAL.md has
MARGIN, MIN_W, MIN_H = 22, 230, 150      # crop, mm


def cut_cm(wire_id, seg, rise=20, strip=12, spare=20):
    """Length to cut a lead to, in whole cm: its run in the car (wire_pages' route, seen from above),
    plus `rise` for climbing off the floor to its ends, the end stripped into a splice, and spare."""
    pts = next(w for w in wp.WIRES if w["id"] == wire_id)["segs"][seg][2]
    return math.ceil((sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) + rise + strip + spare) / 10)


_V = {m: i for i, m in enumerate(wp.MOTOR)}     # the vcc wire's segments, one per motor, in this order
LEN = dict(   # cm; each splice lead from the splice's tip to its far end
    plus_run=cut_cm("plus_run", 0, rise=120),    # up over the rear-left motor from the switch
    r_vbp=cut_cm("plus_run", 1), f_vbp=cut_cm("plus_run", 2), buck_p=cut_cm("plus_run", 3),
    sense=cut_cm("plus_run", 4),
    pig_n=cut_cm("minus_run", 1, rise=50),        # down off the rear-left motor, where the XT60 lies
    r_vbn=cut_cm("minus_run", 2), f_vbn=cut_cm("minus_run", 3), buck_n=cut_cm("minus_run", 4),
    g_FL=cut_cm("gnd_front", 0), g_FR=cut_cm("gnd_front", 1), j_13=cut_cm("gnd_front", 2, strip=5),
    g_RL=cut_cm("gnd_rear", 0), g_RR=cut_cm("gnd_rear", 1), j_38=cut_cm("gnd_rear", 2, strip=5),
    **{f"v_{m}": cut_cm("vcc", i) for m, i in _V.items()}, j_36=cut_cm("vcc", 4, strip=5),
    ab_front=cut_cm("enc_FL_A", 0, strip=0),
    buck_out=15,    # Mini560 OUT+/OUT- to the Pi's pins 4 and 6, before the half jumper
)
JUMPER_HALF = 10    # half a 20 cm jumper


def run_cm(wire_id, rise=20, spare=30):
    """Length a plug-in wire needs, in whole cm: its route in the car (wire_pages, seen from above), plus
    `rise` for climbing off the floor to the pins at its ends, and slack to plug it on."""
    pts = next(w for w in wp.WIRES if w["id"] == wire_id)["segs"][0][2]
    return math.ceil((sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) + rise + spare) / 10)


CTL_JUMPER = 30     # cm: the drivers' control jumpers; the rear ones run the length of the harness
NEED = {w["id"]: run_cm(w["id"]) for w in wp.WIRES if w["id"].startswith(("ctl_", "xshut_"))}
assert max(v for k, v in NEED.items() if k.startswith("ctl_")) <= CTL_JUMPER, "control jumpers too short"


def length_note(wire_id, page=False):
    """What to say about a plug-in wire's length: short for a table row, longer for its wire page; or None."""
    if wire_id not in NEED:
        return None
    if wire_id.startswith("ctl_"):
        return (f"a {CTL_JUMPER} cm female-female jumper; the route needs {NEED[wire_id]} cm" if page else
                f"{CTL_JUMPER} cm (route needs {NEED[wire_id]} cm)")
    return f"{NEED[wire_id]} cm, cut when it was soldered to the pad" if page else f"{NEED[wire_id]} cm"
assert max(LEN["j_13"], LEN["j_38"], LEN["j_36"]) <= JUMPER_HALF, "half a jumper doesn't reach the Pico"

# The build in order. Every step has the same parts, written out in this order:
#   asm    3D picture of an assembly stage (render_images.py), if the step fits parts
#   wire   wiring picture and connection table (wiring_diagram.py), if the step wires things
#   warn   warnings, each shown as a callout before anything else
#   need   what to have to hand (always)
#   figure an extra picture, shown after the connections
#   do     the actions, one per item, in order (always); tests start with **Test:**
#   notes  why, and background (optional)
# [[id]] in any text becomes that step's number.
BUILD = [
    dict(id="sw_pi", title="Set up the Raspberry Pi", phase=1, nopic=True,
         need=["Raspberry Pi 4 and the microSD card (16 GB or more)",
               "a USB-C power supply for the Pi (5 V, 3 A)",
               "a computer with a card reader and Raspberry Pi Imager (raspberrypi.com/software)",
               "your Wi-Fi name and password",
               "this project's `charles` folder, on the computer"],
         do=["In Raspberry Pi Imager choose device **Raspberry Pi 4**, OS **Raspberry Pi OS Lite (64-bit)** "
             "(under *Raspberry Pi OS (other)*) and your card.",
             "In the settings, set the hostname to **charles**, choose a username and password, enter your "
             "Wi-Fi and turn on **SSH** with password login. Then write the card.",
             "Push the card into the slot on the underside of the Pi, contacts facing the board.",
             "Plug the USB-C supply into the Pi and give it a few minutes for its first boot.",
             "On the computer, in a terminal, go to the `charles` folder and copy the Pi's programs across: "
             "`tar -C software/pi -czf - . | ssh <user>@charles.local 'mkdir -p charles && tar -xzf - -C charles'`. "
             "Answer `yes` if asked to trust the host, then give your password.",
             "Log in: `ssh <user>@charles.local`.",
             "Update the package list: `sudo apt update`.",
             "Install what `drive.py` needs: `sudo apt install -y python3-serial python3-gpiozero "
             "python3-lgpio python3-evdev python3-smbus python3-pip python3-dev i2c-tools bluez`.",
             "Install the distance sensor driver: `sudo pip3 install --break-system-packages "
             "adafruit-circuitpython-vl53l1x \"Adafruit-Blinka-Raspberry-Pi-PWM>=1.0.2\" \"rpi_ws281x>=4.0.0\"`.",
             "Turn on I2C for the sensors: `sudo raspi-config nonint do_i2c 0`.",
             "**Test:** `cd ~/charles`, then `python3 drive.py --list` runs without an error."],
         notes=["Wherever this guide says `<user>`, type the username you chose.",
                "The card can't be taken out once the Pi is in the car. After that, work over Wi-Fi with SSH."]),

    dict(id="sw_pad", title="Pair the controller", phase=1, nopic=True,
         need=["the Pi, still powered and logged in (step [[sw_pi]])",
               "the 8BitDo controller, charged"],
         do=["Set the controller to Bluetooth mode and put it in pairing mode, so its status light blinks "
             "rapidly (the button is in its manual).",
             "On the Pi run `bluetoothctl`, then `power on` and `scan on`.",
             "Wait for a line naming the 8BitDo and note its address (six pairs, like `AA:BB:CC:DD:EE:FF`).",
             "Type `pair`, `trust` and `connect`, one at a time, each followed by that address.",
             "Type `scan off`, then `exit`.",
             "**Test:** `cd ~/charles`, then `python3 drive.py --list` prints a `gamepad:` line.",
             "**Test:** `python3 drive.py --events`, then move the sticks and press the buttons: each prints a "
             "line. Stop it with Ctrl+C.",
             "Install the controller blink test: `sed \"s/__USER__/$USER/g\" pad-blink.service | sudo tee "
             "/etc/systemd/system/pad-blink.service`, then `sudo systemctl enable --now pad-blink`.",
             "**Test:** press buttons: the Pi's green light blinks.",
             "Shut down with `sudo shutdown -h now`, wait for the green light to stop, and unplug the supply."],
         notes=["`trust` lets the controller reconnect by itself: after this, just press HOME."]),

    dict(id="sw_pico", title="Set up the Pico", phase=1, nopic=True,
         need=["Raspberry Pi Pico",
               "a USB-A to micro-USB cable that carries data",
               "a computer with Python 3",
               "the MicroPython `.uf2` file for your board (Pico or Pico 2), from micropython.org/download"],
         do=["Hold **BOOTSEL** while plugging the Pico into the computer. A drive named RPI-RP2 (RP2350 on a "
             "Pico 2) appears.",
             "Copy the `.uf2` file onto it. The Pico restarts by itself and the drive disappears.",
             "Install the copy tool: `python3 -m venv ~/mpremote-env`, then "
             "`~/mpremote-env/bin/pip install mpremote`.",
             "In a terminal in the `charles` folder: `~/mpremote-env/bin/mpremote cp software/pico/main.py :main.py`.",
             "Restart it: `~/mpremote-env/bin/mpremote reset`.",
             "**Test:** the Pico's LED blinks. Unplug it."],
         notes=["The LED blinks while nothing talks to the Pico and stays on while `drive.py` runs."]),

    dict(id="sw_display", title="Flash the display", phase=1, nopic=True,
         need=["the e-paper display and a USB-C cable that carries data",
               "a computer with the Arduino IDE (arduino.cc/en/software) and git"],
         do=["Download Elecrow's driver, outside this project: `git clone https://github.com/Elecrow-RD/"
             "CrowPanel-ESP32-2.13-E-paper-HMI-Display-with-122-250`.",
             "From its `example/arduino/Example Code/2.13_partial_refresh/` folder, copy these seven files "
             "into `charles/software/display/car_display/`: `EPD.h`, `EPD.cpp`, `EPD_Init.h`, `EPD_Init.cpp`, `EPDfont.h`, "
             "`spi.h`, `spi.cpp`.",
             "In the Arduino IDE, add `https://espressif.github.io/arduino-esp32/package_esp32_index.json` "
             "under *Settings > Additional boards manager URLs*.",
             "In *Boards Manager*, install **esp32 by Espressif Systems**.",
             "Open `charles/software/display/car_display/car_display.ino`.",
             "Choose board **ESP32S3 Dev Module**. Under *Tools* set USB CDC On Boot **Disabled**, Flash Size "
             "**8MB** and PSRAM **OPI PSRAM**.",
             "Plug in the display, pick its port under *Tools > Port*, and upload.",
             "**Test:** the screen clears and shows NO DATA."],
         notes=["Elecrow's driver isn't part of this project: their repository has no licence.",
                "If the text is upside down once it's in the car, change `USE_HORIZONTIAL` from 2 to 0 in "
                "`EPD_Init.h` and upload again.",
                "If updates look garbled or don't change, set `FLASH_EVERY_UPDATE` to 1 in `car_display.ino` "
                "and upload again. The screen then flashes on every redraw."]),

    dict(id="base", title="Prepare the base", phase=2, asm="base",
         need=["`base.stl`, printed (it needs a 220 x 220 mm bed)",
               "4x 6 x 3 mm magnets",
               "CA glue"],
         do=["Clean out the M3 holes in the motor walls and the screw pilots.",
             "Glue a magnet into each corner boss, flush with the top, all with the same pole up."],
         notes=["The four lips beside the battery's place and the four capped posts (P1-P4) hold the "
                "wiring later; see *Wire routing* above.",
                "The four little bridges beside the battery's place take its two zip ties, and the low blocks "
                "at its ends stop it sliding."]),

    dict(id="battery", title="Battery lead, fuse and switch (on the bench)", wire="battery", phase=2,
         need=["XT60 pigtail: a short red and black lead ending in an XT60 plug that fits the battery's",
               "inline fuse holder and a 7.5 A fuse",
               "toggle switch",
               "red 18 AWG wire",
               "heat shrink"],
         do=["Work on the bench: the switch isn't in the car yet.",
             "Slide heat shrink onto the wire before each solder joint, and shrink it over the joint after.",
             "Cut the fuse holder's lead and splice it into the XT60 pigtail's red lead.",
             "Fit the 7.5 A fuse.",
             "Solder the pigtail's red lead to one lug of the switch.",
             f"Solder a red 18 AWG wire, {LEN['plus_run']} cm, to the switch's other lug. This is the "
             "**+ run**; it ends in the + splice in step [[plus_splice]]."],
         notes=["Everything here carries the full battery current: use 18 AWG and solder every joint.",
                "**Why 7.5 A:** we had a 6 A switch, and behind a 10 A fuse it could overheat before the fuse "
                "blew. If the fuse blows, find the cause; don't fit a bigger one.",
                "Solder both lugs now: once the rear-left motor is in (step [[motors]]), they're 6 mm from it."]),

    dict(id="mini_bench", title="Mini560 leads (on the bench)", phase=2, figure="images/wiring/mini560_leads.png",
         warn=["**Go by the labels printed on your Mini560, not by any picture.** Its pad order changes from "
               "batch to batch. Its output later goes to the Pi's pins 4 and 6, which skip the Pi's own "
               "protection, so 12 V or swapped leads there destroy the Pi."],
         need=["Mini560 regulator",
               f"red 18 AWG wire, {LEN['buck_p']} cm, and black 18 AWG, {LEN['buck_n']} cm",
               f"red and black 20 AWG wire, {LEN['buck_out']} cm each",
               "1 female-female Dupont jumper: a thin wire with a black socket at each end that pushes onto a "
               "header pin (bottom of the picture). You'll use about 20 in the build; buy a pack of 20 cm ones.",
               "heat shrink, 2-3 mm",
               "a little masking tape and a pen"],
         do=["Solder the red 18 AWG wire to the **IN+** pad and the black 18 AWG wire to **IN-** (often marked "
             "GND, at the same end as IN+). These are the input leads.",
             "Solder the red 20 AWG wire to **OUT+** and the black 20 AWG wire to **OUT-**. These are the "
             "output leads.",
             "Cut the jumper in half: you get two short leads, each with a socket on one end. Strip 5 mm off "
             "each cut end.",
             "Slide a 2 cm piece of heat shrink onto each output lead. Lap a half-jumper's stripped end against "
             "each output lead's end (side by side, overlapping, pointing opposite ways), solder, and shrink the "
             "tube over the joint. Red output lead to one half, black to the other.",
             "Flag each lead with tape: IN+, IN-, OUT+, OUT-. The picture shows the finished board."],
         notes=["Everything on the Mini560 is soldered now, while it's loose and easy to reach.",
                "The input leads end in the + and - splices (steps [[plus_splice]] and [[minus_splice]]); the output leads plug onto the "
                "Pi (step [[pi_power]])."]),

    dict(id="div_bench", title="Battery-sense harness (on the bench)", phase=2,
         figure="images/wiring/divider_harness.png",
         warn=["**Don't swap the two resistors.** The 47k goes to battery + and the 10k to GND. Swapped, the "
               "Pico's GP26 sees about 10 V and is destroyed. The 47k's bands are yellow-violet-orange, the "
               "10k's brown-black-orange (the fourth band, gold, is the tolerance). If in doubt, measure: "
               "the 47k reads 46-48 kΩ."],
         need=["47k and 10k resistors",
               "1 female-female Dupont jumper, 20 cm",
               f"red wire, 22-24 AWG, {LEN['sense']} cm",
               "4 pieces of heat shrink: three 2-3 mm wide x 2 cm, one about 8 mm wide x 5 cm"],
         do=["Cut the jumper in the middle and strip 5 mm off each cut end. Flag one piece with tape: it's "
             "the **GP26 lead**. The other is the **GND lead**.",
             "Trim all four resistor legs to about 10 mm.",
             "Thread the tubes on, well away from the ends: **tube 1** (small) on the GND lead, **tube 2** "
             "(small) on the red wire, **tube 3** (small) and then **tube 4** (wide) on the GP26 lead.",
             "**Junction:** lay the 47k and 10k side by side, both pointing away from the GP26 lead. Lay one "
             "leg of each against the lead's stripped end and solder all three together.",
             "Lap the 10k's free leg against the GND lead's end (side by side, overlapping about 8 mm, pointing "
             "opposite ways) and solder. Shrink tube 1 over the joint.",
             "Lap the 47k's free leg against the red wire's end and solder. Shrink tube 2 over the joint.",
             "Shrink tube 3 over the junction.",
             "Slide tube 4 over both resistors and all three joints, and shrink it.",
             "**Test:** meter on resistance. GP26 lead's socket to the red wire's free end: 46-48 kΩ. GP26 "
             "socket to the GND lead's socket: 9.5-10.5 kΩ. The other way round, the resistors are swapped: "
             "redo the harness.",
             "Leave the red wire's far end as it is: it goes into the + splice in step [[plus_splice]]."],
         notes=["**What it's for:** the Pico measures the battery so `drive.py` can warn you and shut down "
                "before the LiPo runs flat. A Pico pin takes only 0-3.3 V and the battery is 9.9-12.6 V, so "
                "the two resistors scale it down to battery x 10 / 57: 12.6 V reads as 2.2 V.",
                "Every joint is a *lap joint*: the two ends side by side, overlapping about 8 mm and pointing "
                "opposite ways. Nothing sticks out sideways, so each tube slides straight over its joint. "
                "That's why the tubes go on first."]),

    dict(id="plus_splice", title="The + splice, red (on the bench)", phase=2,
         figure=["images/wiring/splice_plus.png", "images/wiring/splice_steps.png"],
         need=["the switch with its + run (step [[battery]])",
               "the Mini560 with its leads (step [[mini_bench]])",
               "the battery-sense harness (step [[div_bench]])",
               f"red 18 AWG wire: one {LEN['r_vbp']} cm lead and one {LEN['f_vbp']} cm lead",
               "1 piece of adhesive-lined (dual-wall) heat shrink, 3:1, 9.5 mm (3/8 in), 30 mm long",
               "heat gun, soldering iron of 60 W or more with a chisel tip",
               "masking tape and a pen"],
         do=[f"**New leads:** cut red 18 AWG to {LEN['r_vbp']} cm (rear motor driver) and {LEN['f_vbp']} cm "
             "(front motor driver). Flag each at one end: **R VB+** and **F VB+**.",
             "Gather the five leads in the first picture: the + run from the switch, the two new leads (flagged "
             "ends away from you), the Mini560's IN+ lead and the battery-sense harness's red wire. Lay their "
             "ends side by side, pointing the same way, and trim them level.",
             "Slide the 30 mm heat-shrink tube over all five, well back from the ends.",
             "Strip 10-12 mm off each end and twist them all together.",
             "Solder: heat the twist, not the solder, until the solder runs right through to the middle. Clip "
             "off any sharp strands.",
             "Slide the tube over the joint so it covers 10 mm of insulation and sticks out 5 mm past the tip. "
             "Shrink it with the heat gun, from the joint back over the wires. While it's still hot, pinch "
             "the overhang flat with pliers: the glue seals the end.",
             "Leave the flagged ends free: they go into the motor drivers' terminals in step [[drivers_w]]."],
         notes=["**The lengths** run from the splice's tip, where it lies in the car (behind the rear motor "
                "driver's terminals), to each lead's far end, with 2 cm spare. Too long is fine: the spare loops "
                "in the bundle. Too short isn't, so measure twice. The picture isn't to scale.",
                "The splice is made once, with all its leads, so everything that joins it is ready first.",
                "A *pigtail splice*, with every lead coming in from the same side, is the only kind a tube can "
                "cover: a branch off the middle of a wire can't be sleeved.",
                "Use a heat gun, not a lighter. Adhesive-lined tube seals the joint and grips the wires."]),

    dict(id="minus_splice", title="The − splice, black (on the bench)", phase=2,
         figure="images/wiring/splice_minus.png",
         need=["the XT60 pigtail's black lead (step [[battery]])",
               "the Mini560's IN- lead (step [[mini_bench]])",
               f"black 18 AWG wire: one {LEN['r_vbn']} cm lead and one {LEN['f_vbn']} cm lead",
               "1 piece of adhesive-lined heat shrink, 3:1, 9.5 mm, 30 mm long",
               "heat gun, soldering iron, masking tape and a pen"],
         do=[f"**New leads:** cut black 18 AWG to {LEN['r_vbn']} cm (rear motor driver) and {LEN['f_vbn']} cm "
             "(front motor driver). Flag each at one end: **R VB-** and **F VB-**.",
             f"Check the XT60 pigtail's black lead is at least {LEN['pig_n']} cm. If it's shorter, extend it "
             "with black 18 AWG: lap joint, soldered, heat shrink over it.",
             "Gather the four leads in the picture: the pigtail's black lead, the two new leads (flagged ends "
             "away from you) and the Mini560's IN- lead.",
             "Make the splice exactly as the + splice (step [[plus_splice]]): tube on, strip, twist, solder, "
             "shrink, pinch the end shut.",
             "Leave the flagged ends free: they go into the motor drivers' terminals in step [[drivers_w]]."],
         notes=["Same rules as the + splice: lengths from the splice's tip with 2 cm spare; the picture isn't "
                "to scale."]),

    dict(id="enc_gnd_front", title="Front encoder GND splice (on the bench)", phase=2,
         figure="images/wiring/splice_gnd_front.png",
         need=["4x 6-pin encoder cables",
               "2 female-female Dupont jumpers, 20 cm (three of their halves are used, in this step and the "
               "next two)",
               "female Dupont sockets, only if your cable ends are bare or in a 6-pin housing",
               "heat shrink, 3-4 mm, soldering iron, heat gun",
               "masking tape and a pen"],
         do=["Flag each cable by its plug with the motor it'll go on: **FL**, **FR**, **RL**, **RR** (front "
             "left, front right, rear left, rear right). The cables are all alike, so the flag decides it.",
             f"Check each front cable's yellow and green wires reach at least {LEN['ab_front']} cm from the "
             "plug. If they're shorter, extend each wire with a male-female jumper.",
             "If the cable ends are bare or in a housing, solder or crimp a female Dupont socket onto each "
             "yellow and green wire.",
             "Cut both jumpers in half. Strip 5 mm off three of the cut ends; keep the fourth half spare.",
             f"Cut the black wires of FL and FR to the lengths in the picture, measured from the plug "
             f"({LEN['g_FL']} and {LEN['g_FR']} cm).",
             "Splice them to a half-jumper the same way as the power splices (step [[plus_splice]]), just "
             "smaller: ends side by side, all pointing the same way, twist, solder, heat shrink over the tip.",
             "Flag the jumper **GND 13**."],
         notes=["The encoder splices sit where the harness reaches the Pico, in the rear right corner. That's "
                "why the front motors' wires are cut much longer than the rear ones. The picture isn't to "
                "scale.",
                "The jumper plugs onto the Pico in step [[enc_sig]]."]),

    dict(id="enc_gnd_rear", title="Rear encoder GND splice (on the bench)", phase=2,
         figure="images/wiring/splice_gnd_rear.png",
         need=["the flagged encoder cables and the half-jumpers (step [[enc_gnd_front]])",
               "heat shrink, 3-4 mm, soldering iron, heat gun, masking tape and a pen"],
         do=[f"Cut the black wires of RL and RR to {LEN['g_RL']} and {LEN['g_RR']} cm, measured from the plug.",
             "Splice them to a half-jumper, as in step [[enc_gnd_front]].",
             "Flag the jumper **GND 38**."],
         notes=["The jumper plugs onto the Pico in step [[enc_sig]]."]),

    dict(id="enc_3v3", title="Encoder 3V3 splice (on the bench)", phase=2,
         figure="images/wiring/splice_3v3.png",
         need=["the flagged encoder cables and the last stripped half-jumper (step [[enc_gnd_front]])",
               "heat shrink, 3-4 mm, soldering iron, heat gun, masking tape and a pen"],
         do=[f"Cut all four blue wires: FL {LEN['v_FL']}, FR {LEN['v_FR']}, RL {LEN['v_RL']}, RR {LEN['v_RR']} "
             "cm, measured from the plug.",
             "Splice the four to a half-jumper, as in step [[enc_gnd_front]].",
             "Flag the jumper **3V3 36**."],
         notes=["From now on the four cables are joined into one loom: they go onto the motor drivers next, and "
                "onto the motors themselves in step [[motors]].",
                "The jumper plugs onto the Pico in step [[enc_sig]]."]),

    dict(id="drivers_w", title="Wire the motor drivers, then test the power (on the bench)", wire="drivers",
         phase=2,
         warn=["**VB+ is + and VB- is -.** Swapped, they destroy an MDD3A. Go by the labels printed on each "
               "board.",
               "**Leave each MDD3A's 5VO pin empty.** It's a 5 V output and the Pico doesn't need it.",
               "**This is the first time the LiPo is plugged in.** If anything gets hot, a LED stays dark or "
               "a reading is wrong, switch off, unplug it and find out why before going on."],
         need=["2x Cytron MDD3A",
               "the power loom: switch, splices, Mini560 and battery-sense harness (steps [[plus_splice]]-[[minus_splice]])",
               "the four flagged encoder cables, spliced (steps [[enc_gnd_front]]-[[enc_3v3]])",
               f"10 female-female Dupont jumpers, {CTL_JUMPER} cm (20 cm ones don't reach)",
               "small flat screwdriver, masking tape and a pen",
               "3S LiPo, multimeter"],
         do=["Strip 6 mm off each driver lead's free end and twist the strands (don't tin them).",
             "Screw the R VB+ and R VB- leads into the rear MDD3A's VB+ and VB- terminals, and the F leads into "
             "the front one's. Tug each one.",
             "Find each cable's two motor leads: the outer pins of its plug, usually red (M+) and white (M-). "
             "Check against the pin labels on your motor's encoder board.",
             "Screw each motor lead into its driver terminal as in the table: FL and FR to the front MDD3A, RL "
             "and RR to the rear one. Tug each one.",
             "Plug five jumpers onto each MDD3A's input header: M1A, M1B, GND, M2A, M2B. Flag each jumper's "
             "free end with the Pico pin it goes to: front **21, 22, 23, 24, 11**, rear **6, 7, 8, 9, 10**, "
             "in that order.",
             "**Test:** lay everything on a dry, non-metal surface with no bare end touching another: keep the "
             "Mini560's two output sockets apart. Plug the LiPo into the pigtail and switch on. Both MDD3A "
             "power LEDs light.",
             "**Test:** measure across the Mini560's two output sockets, red + and black -: 5.0-5.1 V.",
             "Switch off and unplug the LiPo."],
         notes=["The terminals are wired now because in the car they face the motors about 8 mm away: there's "
                "room for a screwdriver from above, but not to feed a wire in from the side.",
                "Which motor lead goes to A or B doesn't matter: `drive.py --test` works out each wheel's "
                "direction later.",
                "Sellers' wire colours vary, so go by the motor's labels.",
                "The drivers, the switch, the Mini560 and the four cables are now one loom. Carry it as one."]),

    dict(id="switch", title="Mount the switch", asm="switch", phase=3,
         need=["the loom, with the switch on it (steps [[battery]]-[[drivers_w]])",
               "1 mini zip tie"],
         do=["Rest the loom in the base, beside the rear panel.",
             "Push the switch through the rear panel from inside, lever out.",
             "Seat the tab of its washer in the small notch beside the hole.",
             "Fit the nut on the outside and tighten it.",
             "Zip-tie the switch's leads to post **P1**, beside the switch."],
         notes=["The switch goes in first because the rear-left motor hides the back of the panel once it's in.",
                "The tie on P1 takes any tug on the battery lead, so it never pulls on the solder lugs."]),

    dict(id="drivers_fit", title="Motor drivers, Pico and Mini560", asm="drivers", phase=3,
         need=["the loom",
               "Raspberry Pi Pico, headers soldered on, pins up",
               "8x M2.5 x 6 screws",
               "4x M2 x 5 screws",
               "double-sided foam tape"],
         do=["Lay the front driver's VB+ and VB- leads along the floor beside the left wall, from the rear "
             "driver's place to the front one's (run B in *Wire routing*).",
             "Screw each MDD3A onto its four standoffs along the left wall, terminals toward its motors' "
             "places (4x M2.5 x 6 each). Keep the leads off the standoff tops.",
             "Lay the + and - splices behind the rear MDD3A's terminals. They lie in the rear-left motor's way "
             "for now: you'll lift them while it goes in.",
             "Lay the front cables' plug ends in the gap between the front motors' places, and the rear "
             "cables' in the rear gap. The encoder splices and their flagged jumpers go to the rear right "
             "corner, where the Pico goes.",
             "Screw the Pico onto its standoffs in the rear right corner, USB end toward the middle "
             "(4x M2 x 5).",
             "Stick the Mini560 into its bay behind the Pi's place with double-sided foam tape, IN end toward "
             "the battery."],
         notes=["Every board's place: the overhead view at the start of this guide.",
                "The Mini560 was tested on the bench (step [[drivers_w]]), so it can be stuck down now."]),

    dict(id="motors", title="Motors and their hold-down ties", asm="motors", phase=3,
         need=["4x JGA25-370 encoder motors",
               "8x M3 x 8 countersunk screws",
               "4x zip ties, 3.6 x 150 mm"],
         do=["Thread a zip tie under both little bridges in the gap of each split saddle. Leave both ends "
             "standing up, one either side of the saddle.",
             "For each motor in turn: lift any wires out of its place. For the rear-left motor that's the "
             "switch's leads and the + and - splices.",
             "Hold the motor just above its place and plug its flagged cable into its encoder.",
             "Set it inside its side wall: boss in the shaft hole, can down in its saddle between the tie's "
             "ends. Check no wire is under the can or pinched between it and the driver's terminals.",
             "Fix it with 2x M3 x 8 countersunk screws from outside the wall.",
             "Wrap its tie up over the can, head on top. Pull it snug and trim the tail.",
             "When all four are in, lay the wires back: the splices behind the rear MDD3A's terminals, the "
             "switch's leads over the rear-left motor, and each motor's leads up over the end of its own "
             "motor to its driver. The cables leave their plugs upward, out through the gap between each "
             "pair of motors."],
         notes=["The cables go up, not along the floor, because the ToF brackets and the IMU need the floor.",
                "The bridges hold the tie level with the bottom of the can, so it only pulls the motor down "
                "into the saddle."]),

    dict(id="enc_sig", title="Encoder wires to the Pico", wire="enc_sig", phase=4,
         warn=["**3V3 goes on pin 36, 3V3(OUT).** Not pin 37 (3V3_EN), and not pin 39 (VSYS): that carries "
               "5 V, which would damage the Pico's inputs through the encoders."],
         need=["the encoder wires and the three flagged splice jumpers (steps [[enc_gnd_front]]-[[enc_3v3]])"],
         do=["Plug each yellow (A) and green (B) wire onto its Pico pin, one wire at a time<!--total-->, as on the "
             "following pages<!--/total-->.",
             "Plug the **GND 13** jumper onto Pico pin 13, **GND 38** onto pin 38 and **3V3 36** onto pin 36.",
             "Lay the front motors' wires loosely along the floor (run A in *Wire routing*). They go under "
             "the lips in step [[batt_fit]]."],
         notes=["The Pico's pin 1 is next to the USB socket, with a square pad. Pins 1-20 run down one side "
                "and 21-40 back up the other. The numbers are printed on the underside.",
                "The motor drivers' GND jumpers (step [[control]]) and the battery sense (step [[divider]]) "
                "keep their own GND pins: the drivers are at opposite sides of the car, and the battery "
                "reading is steadier on a ground that carries nothing else."]),

    dict(id="control", title="Pico to the motor drivers", wire="control", phase=4,
         need=["the ten flagged jumpers on the drivers' headers (step [[drivers_w]])"],
         do=["Plug each jumper's free end onto the Pico pin on its flag, one at a time<!--total-->, as on the following "
             "pages<!--/total-->: front driver 21-24 and 11, rear driver 6-10."],
         notes=["The rear driver's five pins are side by side on the Pico, so its jumpers can share one 5-pin "
                "housing if you have them. The front driver's first four can share a 4-pin one.",
                "The front driver's M2B uses pin 11 because pin 25 on our Pico gave no signal, even with a new "
                "jumper. Pin 25 stays empty."]),

    dict(id="divider", title="Battery sense to the Pico", wire="divider", phase=4,
         need=["the battery-sense harness's two leads (step [[div_bench]])", "3S LiPo, multimeter"],
         do=["Plug the GND lead onto Pico pin 28 (GND). Leave the GP26 lead unplugged.",
             "**Test:** stand the LiPo in its place, plug it in and switch on. Meter black probe on the "
             "MDD3A's VB- terminal, red probe into the GP26 lead's socket: 1.7-2.2 V. **Above 3.3 V, stop**: "
             "the resistors are swapped or wrong.",
             "Switch off and unplug the LiPo.",
             "Plug the GP26 lead onto Pico pin 31 (GP26)."],
         notes=["The test works now, not earlier, because the drivers' GND jumpers (step [[control]]) join the "
                "Pico's GND to the battery's -. Before that, the 10k's end floats and the meter would read "
                "nearly the whole battery voltage.",
                "The + splice is after the switch, so switching off stops the resistors' 0.2 mA drain too.",
                "Once the Pi and Pico are set up, `python3 drive.py --sensors` prints the battery voltage. It "
                "should match your meter across the battery within about 0.1 V."]),

    dict(id="pi_sensors", title="Pi 4 and sensors", phase=5, asm="pi_sensors",
         need=["the battery's 2 zip ties, 3.6 x 300 mm",
               "Raspberry Pi 4, with its card in (set up in step [[sw_pi]])",
               "Adafruit MPU-6050",
               "2x Adafruit VL53L1X",
               "2 thin wires, each with a female Dupont socket on one end",
               "16x M2.5 x 6 screws"],
         do=["Thread the battery's ties while the Pi is still out: push the tail of each under its bridge on "
             "the Pi side of the battery's place, from the battery's side outward. Pull it through until "
             "about 9 cm is left on the head side, and lay both ends aside.",
             "Check the microSD card is pushed fully into its slot.",
             f"Solder a wire to each VL53L1X's XSHUT pad: {NEED['xshut_rear']} cm for the rear one, "
             f"{NEED['xshut_front']} cm for the front one. Crimp or solder a female Dupont socket on each far "
             f"end. Easiest: cut a {CTL_JUMPER} cm jumper to length and solder its cut end to the pad.",
             "Label the two wires front and rear.",
             "Screw the Pi onto its four standoffs, USB and Ethernet to the rear.",
             "Screw the MPU-6050 down flat at the front right.",
             "Screw each VL53L1X onto its bracket, front centre and rear, sensor facing out."],
         notes=["The battery's Pi-side bridges end 2 mm from the Pi's edge: too close to thread a tie once "
                "the Pi is in.",
                "**Check the card now, because you can't later.** Its end of the Pi faces the front-right "
                "motor's saddle, about 4 mm away, too close to pull the card out. You won't need to: "
                "everything after this is done over Wi-Fi with SSH. To reflash it, unplug the Pi's leads and "
                "unscrew the Pi.",
                "The XSHUT wires are soldered before the boards go on their brackets, while the pads are "
                "easy to reach. They plug onto the Pi in step [[xshut]]."]),

    dict(id="sensors", title="Sensor cables", phase=5, wire="sensors",
         need=["STEMMA QT cable to female sockets, 150 mm",
               "STEMMA QT cable, 100 mm",
               "STEMMA QT cable, 400-500 mm"],
         do=["Plug the 150 mm cable's sockets onto the Pi's header: red on pin 1 (3V3), blue on pin 3 "
             "(SDA), yellow on pin 5 (SCL), black on pin 9 (GND). Check your cable's colours.",
             "Plug its other end into the IMU.",
             "Plug the 100 mm cable from the IMU to the front ToF.",
             "Plug the 400-500 mm cable from the front ToF to the rear ToF.",
             "Coil any slack."],
         notes=["Each board has two identical STEMMA QT sockets; either one works."]),

    dict(id="xshut", title="ToF XSHUT wires to the Pi", phase=5, wire="xshut",
         need=["the two XSHUT wires from step [[pi_sensors]]"],
         do=["Plug the rear ToF's wire onto Pi pin 16 (GPIO23).",
             "Plug the front ToF's wire onto Pi pin 18 (GPIO24)."],
         notes=["`drive.py` uses these to give the two identical sensors different addresses at start-up, so "
                "they mustn't be swapped."]),

    dict(id="pi_power", title="Pi power from the Mini560", phase=5, wire="pi_power",
         warn=["**Measure before plugging in.** Pins 4 and 6 skip the Pi's own protection: 12 V or swapped "
               "leads destroy it.",
               "**Never plug the USB-C supply into the Pi once these leads are on and the switch is on.**"],
         need=["the Mini560's output leads from step [[mini_bench]]",
               "multimeter"],
         do=["**Test:** plug in the LiPo and switch on. Measure the two sockets, red + and black -: "
             "5.0-5.1 V.",
             "Switch off and unplug the LiPo.",
             "Plug red onto Pi pin 4 (5V).",
             "Plug black onto Pi pin 6 (GND)."],
         notes=["Pin 1 (boxed in the enlarged header) is at the end of the header away from the USB ports, on "
                "the inner row. Even pins are on the outer row, along the board's edge: pin 4 is the second "
                "pin along that row and pin 6 the third."]),

    dict(id="usb", title="Pico USB", phase=5, wire="usb",
         need=["right-angle micro-USB cable"],
         do=["Plug the cable into the Pico.",
             "Plug its other end into the Pi's USB pair nearest the middle of the car."],
         notes=["The cable powers the Pico and carries its data."]),

    dict(id="batt_fit", title="Battery", phase=6, asm="battery",
         need=["3S LiPo",
               "its two zip ties, already through their bridges on the Pi side (step [[pi_sensors]])",
               "3 mini zip ties",
               "side cutters"],
         do=["If the LiPo is sitting in place from the tests, unplug it and lift it out.",
             "Press the main harness (run A) under the four lips along the floor.",
             "Zip-tie the bundles to posts **P2-P4** (*Wire routing* above): snug, not tight.",
             "Stand the LiPo on one long edge in its place, between the two low end blocks, leads to the "
             "rear. Each battery tie's head end now comes up between the battery and its bridge, and its "
             "tail end outside the bridge.",
             "Take each head end up over the battery and down the motor-driver side, against the battery.",
             "Take each tail end up over the battery too, and down the motor-driver side outside the bridge "
             "there. Push it under the bridge toward the battery, then up into the head.",
             "Pull both ties snug, so the battery can't rock, but don't squeeze the pack hard. Trim the tails.",
             "Lay the battery's XT60 and balance lead across the top of the rear-left motor, next to the "
             "pigtail's XT60. Leave them unplugged until step [[checks]]."],
         notes=["The battery stands on its edge because lying flat it's too wide: there'd be no room beside "
                "it for the bridges, with the Pi on one side and the harness on the other.",
                "Each tie goes down the battery's side, under the bridge and back up, on both sides, and over "
                "the top twice. It never goes under the battery or through the base.",
                "The heads go on the side because there's no room for them on top, under the lid.",
                "To charge, lift the lid off and unplug the XT60 on the rear-left motor; the battery stays "
                "tied in. To take the battery out, cut the ties."]),

    dict(id="display", title="E-paper dashboard", phase=6, asm="display", wire="display",
         need=["the e-paper display, flashed in step [[sw_display]]",
               "`display_tray.stl`, printed",
               "the printed lid (`shell.stl`), upside down on the bench",
               "4x M2.5 x 6 self-tapping screws",
               "USB-C to USB-A cable, about 30 cm",
               "USB-C magnetic adapter, one that carries data as well as power"],
         do=["Press the display into the tray, screen up, with its USB-C edge toward the middle of the car, away from the lid's right-hand wall.",
             "Offer the tray up to the four posts under the lid, the screen going into the roof opening. "
             "The screen's face ends up flush with the lid's top.",
             "Screw the tray to the posts with the four screws, from underneath.",
             "Push one half of the magnetic adapter into the display's USB-C port and the other onto the cable's "
             "USB-C end, then click them together. Leave the cable's other end loose until step [[shell]]."],
         notes=["The screen is uncovered: nothing protects it from a knock or a finger.",
                "The Pico uses the USB pair nearest the middle; the dashboard goes in the blue pair.",
                "The cable powers the display and carries the numbers from `drive.py`.",
                "If the display sits loose in the clips, put thin foam tape on the tray's ring under its edges; "
                "if it won't snap in, shave the clip lips, or change `disp_glass_t` in `cad/car.scad` and reprint.",
                "The Pi's vents are the upright slots in the lid's right-hand wall."]),

    dict(id="wheels", title="Wheels and bumpers", phase=6, asm="wheels",
         need=["4x `wheel.stl`, printed",
               "4x M3 nuts",
               "4x M3 x 5 grub screws",
               "`bumper.stl` and `bumper_rear.stl`, printed",
               "4x M3 x 16 screws"],
         do=["Drop an M3 nut into the slot in each hub's inner face.",
             "Press each wheel on, dished side in, with the bore's flat on the shaft's flat.",
             "Tighten a grub screw through the hole in each tread.",
             "Screw each bumper to its two corner bosses with 2x M3 x 16."]),

    dict(id="checks", title="First power-up", phase=6, nopic=True,
         warn=["**If anything smells hot or a board stays dark, switch off at once and unplug the LiPo.**"],
         need=["the *Electrical diagram* near the front",
               "a box to stand the car on (leave the lid off until all this works)"],
         do=["Check the whole car against the *Electrical diagram* and this list:\n"
             "   - [ ] Every screw terminal tight; no stray strands touching a neighbour.\n"
             "   - [ ] VB+ / VB- the right way round on both MDD3As; both 5VO pins empty.\n"
             "   - [ ] Encoder 3V3 on Pico pin 36, GND splices on 13 and 38; nothing on pins 37, 39 or 40.\n"
             "   - [ ] Pi: red on pin 4, black on pin 6, STEMMA QT on 1 / 3 / 5 / 9, XSHUT on 16 / 18.\n"
             "   - [ ] Heat shrink over every solder joint; the + and - splices sealed and tied down; no bare "
             "copper anywhere.\n"
             "   - [ ] Motor ties snug, heads on top of the cans.\n"
             "   - [ ] Battery ties snug, heads on the motor-driver side; the XT60s on the rear-left motor.\n"
             "   - [ ] Main harness under the four lips; ties snug on posts P1-P4; nothing on the wall tops "
             "or corner bosses, where the lid sits.\n"
             "   - [ ] Dashboard: tray screws tight, cable plugged into the display.",
             "Stand the car on the box, wheels off the ground.",
             "Plug the battery's XT60 into the pigtail's and switch on.",
             "**Test:** the Pi boots and the Pico's LED blinks (until `drive.py` starts).",
             "Log in over Wi-Fi: `ssh <user>@charles.local`, then `cd ~/charles`.",
             "**Test:** `i2cdetect -y 1` shows 29 and 68, and `ls /dev/serial/by-id` lists the Pico.",
             "**Test:** `python3 drive.py --test` turns each wheel in turn and asks which way it went, then "
             "runs all four at full power.",
             "It prints `MOTOR_INVERT`, `ENCODER_FLIP` and `FULL_CPS`. Open `nano drive.py`, replace those "
             "three lines in the *Tuning* section, and save.",
             "Run `python3 drive.py --sensors`. Compare its voltage with a meter on the battery and set "
             "`BATT_CAL` to meter / shown.",
             "Turn one wheel exactly 10 times by hand: its count should change by 10 x `COUNTS_PER_REV`. If "
             "not, set `COUNTS_PER_REV` to a tenth of the change.",
             "Keep the car still while `--sensors` starts, then turn it left by hand: the heading should go "
             "up. If it goes down, set `YAW_SIGN = -1`.",
             "**Test:** `python3 drive.py`, press START to arm (keep the car still for a second), and drive "
             "the wheels with the sticks. Stop with Ctrl+C.",
             "Start driving at boot: `sed \"s/__USER__/$USER/g\" car-drive.service | sudo tee "
             "/etc/systemd/system/car-drive.service`, then `sudo systemctl enable --now car-drive`."]),

    dict(id="shell", title="Lid", phase=6, asm="shell",
         need=["`shell.stl`, printed",
               "4x 6 x 3 mm magnets",
               "CA glue"],
         do=["Glue a magnet into each of the lid's corner pockets, poles chosen so each pulls toward the "
             "base's magnet below it. Check each one pulls before the glue sets.",
             "Plug the display cable's USB-A end into one of the Pi's blue USB 3 ports. With the lid held beside "
             "the car, click the magnetic adapter together and tuck the slack under the lid.",
             "Lower the lid on: the skirts round the corner bosses locate it."],
         notes=["Lift the lid off at one end to charge the battery. The magnetic adapter lets the dashboard's "
                "cable come apart, so the lid comes right off with nothing to unplug."]),
]


ROUTING = """## Wire routing

Where the wire bundles run, and what holds them:

![Wire runs and holders](images/wire_runs.png)

The base has two kinds of wire holder printed in:

- **Four lips** along the floor between the battery and the motor drivers. The main signal
  harness (A) runs under them. Press it under them *before* the battery goes in. They reach to
  within 4 mm of the battery, so the harness can't work its way back out.
- **Four tie posts, P1-P4**, each with a cap. Wrap a 2.5 mm zip tie round the post and the bundle,
  under the cap, and pull it snug but not tight (thin signal wires shouldn't be crushed). Each post
  sits where a bundle turns, or where a tug would otherwise pull a plug off:
  - **P1**, by the main switch: the switch and fuse leads, before they go up over the rear-left motor.
  - **P2**, at the back by the Pico: the main harness, just before it fans out onto the Pico's pins.
  - **P3**, by the IMU: the sensor cable, where it comes down off the right-front motor.
  - **P4**, by the front ToF: the long sensor cable, where it turns into the gap between the front motors.

| Run | What's in it | Where it goes |
|---|---|---|
| A, main signal harness | front motors' encoder wires (A, B, GND, VCC), both drivers' control jumpers, the long front-to-rear STEMMA QT cable | through the gap between the front motors, along the floor under the lips, through the gap between the rear motors (under their plugs), past P2 to the Pico. The rear motors' encoder wires join it in the rear gap; the control jumpers drop into it between the two drivers; the sensor cable branches off to the rear ToF just before P2 |
| B, power | XT60 lead, fuse, switch, the + and - runs | from the battery's rear end up over the rear-left motor, where the XT60 pair lies, to P1 and the switch; from the switch over the same motor to the + and - splices behind the rear driver, and from them to its terminals; along the floor between the drivers and the left wall to the front driver; over the battery's rear end to the Mini560's IN end |
| C, sensor cable | 150 mm STEMMA QT, Pi to IMU; then IMU to front ToF; front ToF XSHUT wire | from the front end of the Pi's header over the right-front motor, down past P3 to the IMU |
| D, Pi power | Mini560 OUT to Pi pins 4 and 6 | along the Pi's header edge, by the right wall |
| E, Pico USB | the right-angle USB cable | up from the Pico's USB end, through the rear motor gap, into the Pi's USB pair nearest the middle. The rear ToF's XSHUT wire follows it to the Pi, then runs along the header edge to pin 16 (XSHUT_REAR cm in all) |
| F, motor leads | each motor's red and white wires | from the motor's plug up over the end of its own motor to its driver's terminals |

A few rules that keep it reliable:

- Leave a small slack loop (2-3 cm) before every Dupont plug and screw terminal, so a tug pulls
  the loop and not the pin.
- Nothing on the wall tops or the corner bosses: the lid sits there. Bundles lying over the motors
  are fine, because the lid is hollow above the walls.
- Nothing in front of either ToF sensor's face, or it will see the wire as an obstacle.
- Keep wires off the Pi's processor (the big square chip): it runs hot.
- Run A is long: the front motors' encoder wires need about 25 cm to reach the Pico. If your motor
  cables are shorter, extend each wire with a male-female jumper.
""".replace("XSHUT_REAR", str(NEED["xshut_rear"]))



# Everything to have, on one page: (group, [(part, size or type, quantity)]), in the order you'd gather it
PARTS = [
    ("Cables", [
        ("STEMMA QT to female sockets", "150 mm (Pi to IMU)", "1"),
        ("STEMMA QT cable", "100 mm (IMU to front ToF)", "1"),
        ("STEMMA QT cable", "400-500 mm (to the rear ToF)", "1"),
        ("USB-A to micro-USB, right-angle", "15 cm (Pico to Pi)", "1"),
    ]),
    ("Wire and joining", [
        ("XT60 female pigtail", "14 AWG leads", "1"),
        ("Silicone wire, red and black", "18 AWG", "1 m each"),
        ("Wire, red and black", "20 AWG", "15 cm each"),
        ("Wire, red", "22-24 AWG", "25 cm"),
        ("Female-female Dupont jumpers", "20 cm", "about 10"),
        ("Female-female Dupont jumpers", f"{CTL_JUMPER} cm (drivers to Pico, XSHUT)", "12"),
        ("Adhesive-lined heat shrink, 3:1", "9.5 mm (3/8 in), cut to 30 mm", "2 pieces"),
        ("Heat shrink", "8 mm, cut to 5 cm", "1 piece"),
        ("Heat shrink assortment", "2-4 mm", "1 pack"),
        ("Solder", "rosin-core, about 0.8 mm", "-"),
        ("Double-sided foam tape", "for the Mini560", "small piece"),
    ]),
    ("Screws and hardware", [
        ("Screws, M2.5 x 6", "into the printed posts", "24 (+4 dashboard)"),
        ("Screws, M2 x 5", "Pico", "4"),
        ("Screws, M3 x 8 countersunk", "motors", "8"),
        ("Screws, M3 x 16", "bumpers", "4"),
        ("Grub screws, M3 x 5", "wheels", "4"),
        ("Nuts, M3", "wheels", "4"),
        ("Neodymium magnets", "6 x 3 mm (4 base, 4 lid)", "8"),
        ("Zip ties", "3.6 x 150 mm (motors)", "4"),
        ("Zip ties", "3.6 x 300 mm (battery)", "2"),
        ("Mini zip ties", "2.5 x 100 mm (posts P1-P4)", "4"),
        ("CA glue", "for the magnets", "-"),
    ]),
    ("Printed parts", [
        ("base.stl", "PLA or PETG; needs a 220 x 220 mm bed", "1"),
        ("shell.stl (the lid)", "PLA or PETG", "1"),
        ("bumper.stl, bumper_rear.stl", "TPU 90A", "1 each"),
        ("wheel.stl", "TPU 90A", "4"),
    ]),
    ("Dashboard", [
        ("display_tray.stl", "PLA or PETG", "1"),
        ("Self-tapping screws", "M2.5 x 6", "4"),
        ("USB-C to USB-A cable", "about 30 cm", "1"),
        ("USB-C magnetic adapter", "carries data (display end)", "1"),
    ]),
    ("Tools", [
        ("Soldering iron", "60 W or more, chisel tip", ""),
        ("Heat gun", "not a lighter", ""),
        ("Wire strippers and side cutters", "", ""),
        ("Screwdrivers", "M2, M2.5, M3; small flat for terminals", ""),
        ("Hex key", "1.5 mm (the grub screws)", ""),
        ("Multimeter", "volts", ""),
        ("Balance charger", "3S LiPo, XT60", ""),
        ("Computer and card reader", "Raspberry Pi Imager, Arduino IDE, Python", ""),
        ("USB-C power supply", "5 V 3 A (Pi on the bench)", ""),
        ("Micro-USB data cable", "Pico setup", ""),
        ("Masking tape, pen; a box", "flags; the car stands on the box", ""),
    ]),
]


def parts_page():
    """Everything you'll need, grouped, as small tables in two columns: one printed page."""
    md = ["## Everything you'll need", "",
          "The electronic parts are in *Electronic parts* above; this is everything else. "
          "Where to buy: the README, *Parts*. Keep the LiPo **unplugged** throughout the build; plug it "
          "in only for the measurements, and unplug it again straight after.", "",
          '<div class="parts">', ""]
    for group, rows in PARTS:
        md += [f"| {group} | Size / type | {'Qty' if group != 'Tools' else ''} |", "|---|---|---|"]
        md += [f"| {a} | {b} | {c} |" for a, b, c in rows] + [""]
    md += ["</div>", "", '<div class="pagebreak"></div>', ""]
    return "\n".join(md)



def _fig_tools(W_, H_):
    from PIL import ImageDraw, ImageFont
    from render_images import BOLD, REGULAR
    im = Image.new("RGB", (W_, H_), (250, 250, 248))
    d = ImageDraw.Draw(im, "RGBA")
    f = lambda n, b=False: ImageFont.truetype(BOLD if b else REGULAR, n)

    def wire(pts, col, w=9):
        d.line(pts, fill=(40, 40, 40), width=w + 4, joint="curve")
        d.line(pts, fill=col, width=w, joint="curve")

    def socket(x, y, horiz=True):
        if horiz:
            d.rectangle([x, y - 13, x + 64, y + 13], fill=(25, 25, 25), outline=(90, 90, 90), width=2)
            d.rectangle([x + 50, y - 4, x + 62, y + 4], fill=(200, 160, 40))
        else:
            d.rectangle([x - 13, y, x + 13, y + 64], fill=(25, 25, 25), outline=(90, 90, 90), width=2)

    def flag(x, y, text):
        d.rounded_rectangle([x - 36, y - 16, x + 36, y + 16], radius=4, fill=(245, 235, 190), outline=(150, 130, 60), width=2)
        d.text((x, y), text, font=f(20, True), fill=(60, 50, 20), anchor="mm")

    def shrink(x0, x1, y, h=26, col=(45, 45, 50)):
        d.rounded_rectangle([x0, y - h / 2, x1, y + h / 2], radius=h / 2, fill=col + (230,), outline=(15, 15, 15), width=2)

    return im, d, f, wire, socket, flag, shrink


def pill(d, f, cx, y, label):
    """A length tag sitting on a wire."""
    lw = d.textlength(label, font=f(26, True)) + 30
    d.rounded_rectangle([cx - lw / 2, y - 22, cx + lw / 2, y + 22], radius=22, fill=(255, 255, 255),
                        outline=(40, 40, 40), width=3)
    d.text((cx, y), label, font=f(26, True), fill=(20, 20, 20), anchor="mm")


def mini560_leads(path):
    """The Mini560 with its four leads, as made on the bench, not to scale: on each wire what it's for,
    its gauge and the length to cut it to. Below, what a cut jumper looks like."""
    RED, BLK = (215, 35, 35), (35, 35, 38)
    im, d, f, wire, socket, flag, shrink = _fig_tools(1700, 900)
    d.text((40, 30), "Mini560 (voltage regulator) with its leads, made on the bench", font=f(34, True), fill=(30, 30, 30))
    d.text((40, 78), "Pad names as printed on the board; the order changes from batch to batch, so go by the labels "
           "on yours. Not to scale.", font=f(24), fill=(70, 70, 70))
    bx, by, bw, bh = 700, 270, 300, 180
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=10, fill=(30, 70, 150), outline=(15, 30, 70), width=3)
    d.rectangle([bx + 110, by + 55, bx + 190, by + 125], fill=(25, 25, 30))
    d.text((bx + bw / 2, by + bh + 34), "Mini560", font=f(26, True), fill=(30, 30, 30), anchor="mm")
    pads = {"IN+": (bx + 30, by + 45), "IN-": (bx + 30, by + 135), "OUT+": (bx + bw - 30, by + 45), "OUT-": (bx + bw - 30, by + 135)}
    for name, (x, y) in pads.items():
        d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(200, 160, 40), outline=(120, 90, 20), width=2)
        d.text((x + (34 if name.startswith("IN") else -34), y), name.replace("-", "−"), font=f(20, True),
               fill=(235, 235, 245), anchor="lm" if name.startswith("IN") else "rm")
    rows = {"IN+": 190, "IN-": 540, "OUT+": 190, "OUT-": 540}
    # input leads: 18 AWG, free ends to the splices
    for name, col, cm, sp in (("IN+", RED, LEN["buck_p"], "plus_splice"), ("IN-", BLK, LEN["buck_n"], "minus_splice")):
        x, py = pads[name]
        y = rows[name]
        wire([(x, py), (bx - 50, py), (bx - 50, y), (60, y)], col, 13)
        flag(110, y - 34, name.replace("-", "−"))
        d.text((170, y - 30), f"To the {name[2]} splice (step {_nums()[sp]})".replace("-", "−"),
               font=f(25, True), fill=(30, 30, 30), anchor="ls")
        d.text((170, y + 30), "18 AWG  ·  free end, not stripped yet", font=f(22), fill=(80, 80, 80), anchor="lt")
        pill(d, f, 560, y, f"{cm} cm")
    # output leads: 20 AWG, each ending in half a jumper
    for name, col, pin in (("OUT+", RED, "4 (5V)"), ("OUT-", BLK, "6 (GND)")):
        x, py = pads[name]
        y = rows[name]
        wire([(x, py), (bx + bw + 50, py), (bx + bw + 50, y), (1400, y)], col, 9)
        wire([(1430, y), (1560, y)], col, 6)
        shrink(1375, 1460, y)
        socket(1560, y)
        flag(1600, y - 34, name.replace("-", "−"))
        d.text((1100, y - 30), f"To the Pi, pin {pin}", font=f(25, True), fill=(30, 30, 30), anchor="ls")
        d.text((1100, y + 30), "20 AWG, then half a jumper", font=f(22), fill=(80, 80, 80), anchor="lt")
        pill(d, f, 1250, y, f"{LEN['buck_out']} cm")
    d.text((1500, y + 30), f"half jumper, {JUMPER_HALF} cm", font=f(20), fill=(80, 80, 80), anchor="ma")
    # inset: a female-female jumper, cut in half
    y = 820
    d.line([(40, 680), (1660, 680)], fill=(215, 215, 215), width=2)
    d.text((40, 705), "A female-female Dupont jumper: a thin wire with a socket at each end that pushes onto a header pin.",
           font=f(22, True), fill=(60, 60, 60))
    d.text((40, 737), "Cut one in half and you get two leads, each with a socket on one end:", font=f(22), fill=(60, 60, 60))
    socket(60, y)
    wire([(124, y), (420, y)], (240, 140, 30), 6)
    d.line([(272, y - 30), (272, y + 30)], fill=(200, 30, 30), width=4)
    d.text((272, y + 34), "cut here", font=f(20, True), fill=(200, 30, 30), anchor="ma")
    socket(420, y, True)
    im.save(path)


def splice_steps(path):
    """Making a soldered pigtail splice under adhesive heat shrink, in five pictures."""
    cols = [(215, 35, 35), (215, 35, 35), (215, 35, 35), (215, 35, 35), (190, 40, 40)]
    im, d, f, wire, socket, flag, shrink = _fig_tools(1500, 960)
    d.text((40, 30), "A soldered splice, step by step", font=f(34, True), fill=(30, 30, 30))
    d.text((40, 78), "Every lead comes in from the same side, so one tube covers the joint like a cap.",
           font=f(24), fill=(70, 70, 70))
    panels = [(40, 140), (780, 140), (40, 420), (780, 420), (40, 700)]
    titles = ["1. Tube over all the leads, well back from the ends", "2. Strip 10-12 mm, ends level; twist together",
              "3. Solder: heat the twist until it runs through", "4. Tube over: 10 mm on the insulation, 5 mm past the tip",
              "5. Shrink from the joint back; pinch the hot end shut"]
    for k, ((px_, py_), title) in enumerate(zip(panels, titles)):
        d.rounded_rectangle([px_, py_, px_ + 700, py_ + 255], radius=14, fill=(255, 255, 255), outline=(210, 210, 210), width=2)
        d.text((px_ + 20, py_ + 16), title, font=f(23, True), fill=(40, 40, 40))
        ys = [py_ + 95 + i * 22 for i in range(5)]
        tip = px_ + 560
        for i, y in enumerate(ys):
            end = tip - (110 if k >= 1 else 0)
            wire([(px_ + 30, y), (end, y)], cols[i], 9)
            if k >= 1:
                d.line([(end, y), (tip, ys[2] + (y - ys[2]) * 0.25)], fill=(205, 125, 60), width=7)
        if k == 0:
            shrink(px_ + 110, px_ + 380, (ys[0] + ys[-1]) / 2, 128)
        if k == 2:
            d.rounded_rectangle([tip - 115, ys[1] - 12, tip + 6, ys[3] + 12], radius=12, fill=(200, 200, 205), outline=(120, 120, 120), width=2)
            d.text((tip - 55, ys[-1] + 40), "solder", font=f(20, True), fill=(110, 110, 110), anchor="mm")
        if k >= 3:
            x0, x1 = tip - 230, tip + 45
            if k == 4:
                shrink(x0, x1 - 10, (ys[0] + ys[-1]) / 2, 104, (35, 35, 40))
                d.rounded_rectangle([x1 - 14, ys[2] - 9, x1 + 34, ys[2] + 9], radius=4, fill=(35, 35, 40), outline=(15, 15, 15), width=2)
                d.text((x1 + 10, ys[0] - 22), "pinched flat", font=f(20, True), fill=(90, 90, 90), anchor="md")
            else:
                shrink(x0, x1, (ys[0] + ys[-1]) / 2, 104, (45, 45, 50))
                yy = ys[-1] + 32
                d.line([(x0, yy), (tip - 110, yy)], fill=(120, 120, 120), width=3)
                d.text(((x0 + tip - 110) / 2, yy + 4), "10 mm", font=f(19), fill=(90, 90, 90), anchor="ma")
                d.line([(tip, yy), (x1, yy)], fill=(120, 120, 120), width=3)
                d.text(((tip + x1) / 2, yy + 4), "5 mm", font=f(19), fill=(90, 90, 90), anchor="ma")
    d.text((780, 740), "Use adhesive-lined (dual-wall) 3:1 tube and a heat gun, not a lighter.", font=f(23), fill=(70, 70, 70))
    d.text((780, 780), "Then tie the splice to its bundle on both sides, so the stiff", font=f(23), fill=(70, 70, 70))
    d.text((780, 814), "soldered part can't flex where it meets the free wire.", font=f(23), fill=(70, 70, 70))
    im.save(path)


RED_W, BLACK_W, BLUE_W = (215, 35, 35), (35, 35, 38), (40, 110, 220)
GAUGE_PX = {"14 AWG": 18, "18 AWG": 14, "22-24 AWG": 9, "~26 AWG": 7}


def splice_figure(path, title, sub, leads):
    """One splice and its leads, not to scale: one row per lead, with the part on its far end (name and
    common name, and where on it), and on the wire what it's for, its gauge and the length to cut it to.
    leads: [(part, where, purpose, colour, gauge, cm, status)]."""
    n = len(leads)
    W_, row, top = 1700, 140, 150
    H_ = top + n * row + 40
    im, d, f, wire, socket, flag, shrink = _fig_tools(W_, H_)
    d.text((40, 30), title, font=f(36, True), fill=(30, 30, 30))
    d.text((40, 82), sub, font=f(24), fill=(70, 70, 70))
    ys = [top + row / 2 + row * i for i in range(n)]
    mid = (ys[0] + ys[-1]) / 2
    into = [mid + (i - (n - 1) / 2) * 17 for i in range(n)]
    bx0, bx1, tx = 40, 560, 1500                     # part box; where the tube starts
    for (part, where, purpose, col, gauge, cm, status), y, yi in zip(leads, ys, into):
        wire([(bx1, y), (1250, y), (tx - 80, yi), (tx + 10, yi)], col, GAUGE_PX[gauge])
        d.rounded_rectangle([bx0, y - 50, bx1, y + 50], radius=10, fill=(232, 236, 242), outline=(120, 125, 135), width=3)
        d.text((bx0 + 20, y - 12), part, font=f(27, True), fill=(30, 30, 40), anchor="ls")
        d.text((bx0 + 20, y + 26), where, font=f(22), fill=(70, 70, 80), anchor="ls")
        d.text((bx1 + 30, y - 16), purpose, font=f(25, True), fill=(30, 30, 30), anchor="ls")
        d.text((bx1 + 30, y + 18), f"{gauge}  ·  {status}", font=f(22), fill=(80, 80, 80), anchor="lt")
        pill(d, f, 1150, y, f"{cm} cm")
    shrink(tx - 10, tx + 170, mid, 17 * n + 44, (38, 38, 42))
    d.text((tx + 80, mid + 8.5 * n + 34), "splice", font=f(22, True), fill=(80, 80, 80), anchor="ma")
    im.save(path)


def _nums():
    return {s["id"]: n for n, s in enumerate(BUILD, 1)}


def splice_pictures(out):
    """The five bench splices, one picture each: images/wiring/splice_*.png."""
    L, J, st = LEN, JUMPER_HALF, _nums()
    made = lambda sid: f"already made in step {st[sid]}"
    new = lambda flag_: f"new lead: cut it now, flag {flag_}"
    common = "Lengths run from the splice's tip to the far end, stripped ends included. Not to scale."
    splice_figure(os.path.join(out, "splice_plus.png"), "The + splice: five red leads", common, [
        ("Switch (main power switch)", "its second lug", "Battery +, after the switch", RED_W, "18 AWG",
         L["plus_run"], made("battery")),
        ("MDD3A rear (motor driver)", "VB+ terminal", "Powers the rear motor driver", RED_W, "18 AWG",
         L["r_vbp"], new("R VB+")),
        ("MDD3A front (motor driver)", "VB+ terminal", "Powers the front motor driver", RED_W, "18 AWG",
         L["f_vbp"], new("F VB+")),
        ("Mini560 (voltage regulator)", "IN+ pad", "Feeds the 5 V supply for the Pi", RED_W, "18 AWG",
         L["buck_p"], made("mini_bench")),
        ("47k resistor (battery sense)", "in the battery-sense harness", "Lets the Pico measure the battery",
         RED_W, "22-24 AWG", L["sense"], made("div_bench")),
    ])
    splice_figure(os.path.join(out, "splice_minus.png"), "The − splice: four black leads", common, [
        ("XT60 pigtail (battery plug)", "its black lead", "Battery −, from the battery's plug", BLACK_W,
         "14 AWG", L["pig_n"], f"the pigtail's own lead, at least {L['pig_n']} cm"),
        ("MDD3A rear (motor driver)", "VB− terminal", "Ground for the rear motor driver", BLACK_W, "18 AWG",
         L["r_vbn"], new("R VB−")),
        ("MDD3A front (motor driver)", "VB− terminal", "Ground for the front motor driver", BLACK_W, "18 AWG",
         L["f_vbn"], new("F VB−")),
        ("Mini560 (voltage regulator)", "IN− pad (may be marked GND)", "Ground for the 5 V supply", BLACK_W,
         "18 AWG", L["buck_n"], made("mini_bench")),
    ])
    enc = "Motor-cable wires are cut this far from their plug; the rest of the wire is spare. Not to scale."
    cable = lambda m, name: (f"Motor cable {m} ({name} motor)", "6-pin plug end")
    cut = "cut this far from the plug"
    jump = lambda pin, fl: (f"Pico (microcontroller) pin {pin}", f"half a 20 cm jumper; flag it {fl}")
    for fname, title, colour, rows, (pin, fl, what) in [
        ("splice_gnd_front.png", "Front encoder GND splice: three leads", BLACK_W,
         [("FL", "front-left", L["g_FL"]), ("FR", "front-right", L["g_FR"])], (13, "GND 13", "Ground")),
        ("splice_gnd_rear.png", "Rear encoder GND splice: three leads", BLACK_W,
         [("RL", "rear-left", L["g_RL"]), ("RR", "rear-right", L["g_RR"])], (38, "GND 38", "Ground")),
        ("splice_3v3.png", "Encoder 3V3 splice: five leads", BLUE_W,
         [(m, nm, L[f"v_{m}"]) for m, nm in (("FL", "front-left"), ("FR", "front-right"), ("RL", "rear-left"),
                                              ("RR", "rear-right"))], (36, "3V3 36", "3.3 V")),
    ]:
        wcol = "blue (VCC)" if colour == BLUE_W else "black (GND)"
        leads = [(*cable(m, nm), f"Encoder {'3.3 V' if what == '3.3 V' else 'ground'}: its {wcol} wire",
                  colour, "~26 AWG", cm, cut) for m, nm, cm in rows]
        leads.append((*jump(pin, fl), f"{what} {'from' if what == '3.3 V' else 'to'} the Pico", colour,
                      "~26 AWG", J, "Dupont socket on its far end"))
        splice_figure(os.path.join(out, fname), title, enc, leads)


def divider_harness(path):
    """The battery divider as built: an in-line harness, every joint a straight lap joint so heat shrink
    slides over it. Not to scale: on each lead what it's for, its gauge and the length to cut it to."""
    im, d, f, wire, socket, flag, shrink = _fig_tools(1700, 620)
    ya, yj, yb = 230, 310, 390        # 10k row, junction, 47k row
    leg = (175, 175, 180)

    def resistor(x0, x1, y, bands, label):
        d.line([(x0 - 70, y), (x1 + 70, y)], fill=leg, width=4)
        d.rounded_rectangle([x0, y - 17, x1, y + 17], radius=14, fill=(222, 196, 150), outline=(140, 115, 80), width=2)
        for k, c in enumerate(bands):
            x = x0 + 22 + k * 24
            d.rectangle([x, y - 15, x + 10, y + 15], fill=c)
        d.rectangle([x1 - 30, y - 15, x1 - 20, y + 15], fill=(200, 165, 60))   # gold
        d.text(((x0 + x1) / 2 + 20, y), label, font=f(22, True), fill=(90, 70, 40), anchor="lm")

    def tube(x0, x1, y0, y1):
        d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(60, 60, 70, 70), outline=(60, 60, 70, 200), width=3)

    def labels(x, y, purpose, sub, above=True):
        if above:
            d.text((x, y - 30), purpose, font=f(25, True), fill=(30, 30, 30), anchor="ls")
            d.text((x, y - 62), sub, font=f(22), fill=(80, 80, 80), anchor="ls")
        else:
            d.text((x, y + 30), purpose, font=f(25, True), fill=(30, 30, 30), anchor="lt")
            d.text((x, y + 62), sub, font=f(22), fill=(80, 80, 80), anchor="lt")

    # GP26 lead: half a jumper, socket on the left, into the junction
    socket(60, yj)
    wire([(124, yj), (560, yj)], (150, 150, 150), 6)
    flag(330, yj + 40, "GP26")
    labels(140, yj, "To the Pico, pin 31 (GP26)", f"half a 20 cm jumper  ·  ~26 AWG")
    pill(d, f, 400, yj, f"{JUMPER_HALF} cm")
    # junction: the lead's end with both resistors' left legs, all pointing right
    d.line([(560, yj), (610, yj), (645, ya), (700, ya)], fill=leg, width=4)
    d.line([(560, yj), (610, yj), (645, yb), (700, yb)], fill=leg, width=4)
    resistor(770, 960, ya, [(120, 70, 30), (30, 30, 30), (245, 135, 20)], "10k")
    resistor(770, 960, yb, [(245, 200, 40), (140, 70, 190), (245, 135, 20)], "47k")
    # far ends: lap joints straight on
    wire([(1020, ya), (1560, ya)], (35, 35, 38), 6)
    socket(1560, ya)
    flag(1600, ya + 40, "GND")
    labels(1110, ya, "To the Pico, pin 28 (GND)", "half a 20 cm jumper  ·  ~26 AWG")
    pill(d, f, 1450, ya, f"{JUMPER_HALF} cm")
    wire([(1020, yb), (1640, yb)], (215, 35, 35), 9)
    labels(1110, yb, f"To the + splice (step {_nums()['plus_splice']})", "red, 22-24 AWG  ·  far end free", above=False)
    pill(d, f, 1450, yb, f"{LEN['sense']} cm")
    for x, y in [(585, yj), (1010, ya), (1010, yb)]:   # solder
        d.ellipse([x - 16, y - 10, x + 16, y + 10], fill=(190, 190, 195), outline=(110, 110, 110), width=2)
    # heat shrink, numbered in the order it goes on
    tube(535, 660, yj - 23, yj + 23)
    tube(985, 1065, ya - 16, ya + 16)
    tube(985, 1065, yb - 16, yb + 16)
    tube(515, 1085, ya - 60, yb + 60)
    for x, y, t in [(1025, ya - 82, "tube 1"), (1025, yb + 82, "tube 2"), (597, yj - 42, "tube 3")]:
        d.text((x, y), t, font=f(21, True), fill=(70, 70, 80), anchor="mm")
    d.text((800, yb + 140), "tube 4: one wide piece over both resistors and all three joints",
           font=f(21, True), fill=(70, 70, 80), anchor="mm")
    d.text((40, 30), "Battery-sense harness, as built", font=f(34, True), fill=(30, 30, 30))
    d.text((40, 78), "All three solder joints are straight lap joints, so each tube slides over its joint. "
           "Thread tubes 1-4 on before soldering. Not to scale.", font=f(24), fill=(70, 70, 70))
    im.save(path)


def crop_box(numbered):
    xs, ys = [], []
    for w in numbered:
        for x, y in list(w.path) + list(getattr(w, "extra", [])):
            xs.append(x), ys.append(y)
    x0, x1, y0, y1 = min(xs) - MARGIN, max(xs) + MARGIN, min(ys) - MARGIN, max(ys) + MARGIN
    if x1 - x0 < MIN_W:
        c = (x0 + x1) / 2
        x0, x1 = c - MIN_W / 2, c + MIN_W / 2
    if y1 - y0 < MIN_H:
        c = (y0 + y1) / 2
        y0, y1 = c - MIN_H / 2, c + MIN_H / 2
    x0, x1 = max(0, x0), min(wd.W, x1)
    y0, y1 = max(0, y0), min(wd.H, y1)
    return x0, y0, x1, y1


def number(text, nums):
    def sub(m):
        if m.group(1) not in nums:
            raise KeyError(f"unknown step id [[{m.group(1)}]]")
        return str(nums[m.group(1)])
    return re.sub(r"\[\[(\w+)\]\]", sub, text)


PHASES = {
    1: ("Software setup", "The Pi, the controller, the Pico and the display, on the bench before anything "
        "is wired or fitted."),
    2: ("On the bench", "Everything that's easier loose: every solder joint and every splice, each lead cut to "
        "the length it needs in the car; then all the wires onto the motor drivers, and a first power test "
        "of the whole loom before it goes in."),
    3: ("Into the base", "The switch first, before the rear-left motor hides it; then the wired drivers, the "
        "Pico and the Mini560; then the motors, each one's cable plugged in as it goes in."),
    4: ("Wire the Pico", "The encoder wires, the drivers' control jumpers and the battery sense: plug-in work, "
        "one wire at a time."),
    5: ("Pi and sensors", "The Pi goes in last of the boards, so its header stays clear until the sensor, XSHUT, "
        "power and USB wires go on."),
    6: ("Finish", "The battery holds the harness down, then the dashboard, wheels, the first power-up and the lid."),
}


def wire_pages_md(n, s, nums):
    """The step's wires, four to a page: where each runs in the car and its numbered connections."""
    ws = [w for w in wp.WIRES if w["step"] == s["id"]]
    md = []
    for k, w in enumerate(ws, 1):
        if k % 4 == 1:
            md += ['<div class="wiresheet">', ""]
        md += ['<div class="wire">', ""]
        md += [f"### Step {n}, wire {k} of {len(ws)}: {w['title']}", "",
               f"![Step {n}, wire {k}]({wp.image_name(wp.WIRES.index(w) + 1, w)})", ""]
        if length_note(w["id"]):
            md += [f"**Length:** {length_note(w['id'], page=True)}", ""]
        for i, (_, text, cid) in enumerate(w["conns"], 1):
            when = ("**make it now**" if cid == s["id"] else
                    f"already done in step {nums[cid]}" if nums[cid] < n else f"comes later, in step {nums[cid]}")
            md.append(f"{i}. {text}: {when}")
        md += ["", "</div>", ""]
        if k % 4 == 0 or k == len(ws):
            md += ["</div>", ""]
    return md


# What each step brings into the pictures, from then on: parts made on the bench or fitted in the car.
# The in-car pictures (wiring steps, wire pages) show only these, so nothing appears before it's in.
ADDS = {"battery": {"switch", "xt60"}, "mini_bench": {"buck"}, "drivers_w": {"mdd"}, "drivers_fit": {"pico"},
        "motors": {"motors"}, "pi_sensors": {"pi", "imu", "tof"}, "usb": {"dongle", "pico_usb"},
        "batt_fit": {"battery"}, "display": {"display"}, "wheels": {"wheels"}}
ALL_PARTS = set().union(*ADDS.values())


def present(step_id):
    k = [s["id"] for s in BUILD].index(step_id)
    return set().union(*(ADDS.get(s["id"], set()) for s in BUILD[:k + 1]))


def hidden_car(step_id):
    """car.scad part names not yet in at this step (layout_diagram / wire pages)."""
    return (ALL_PARTS - present(step_id)) - {"xt60"}


def hidden_flat(step_id):
    """wiring_diagram part names not yet in at this step."""
    gone = ALL_PARTS - present(step_id)
    return {"lipo" if p == "battery" else p for p in gone if p not in ("dongle", "pico_usb")}


# buying details for the Electronic parts table, by part number
SIZES = {
    1: "106 x 35 x 25 mm", 2: "14 AWG holder", 3: "SPST, 6 A, 6 mm bushing", 4: "7-20 V in",
    5: "2 GB or more", 6: "A1 or A2", 7: "or Pico 2; 2x 20-pin headers, soldered pins up",
    8: "4-16 V, 3 A per channel", 9: "4-16 V, 3 A per channel", 10: "620 rpm, 4 mm D shaft, 6-pin cable",
    11: "1/4 W", 12: "1/4 W", 13: "Adafruit 3886", 14: "Adafruit 3967", 15: "Adafruit 3967",
    16: "CrowPanel, 122 x 250",
}


def contents(nums):
    """The contents page. The page numbers are filled in when the PDF is made."""
    def page(key):
        return f'<span id="toc-{key}">-</span>'

    md = ['<div class="toc">', "", "## Contents", "", "| Phase and step | Page |", "|---|--:|"]
    for key, title in (("parts", "Electronic parts"), ("overhead", "Overhead view"), ("diagram", "Electrical diagram"),
                       ("pinouts", "Pinouts"),
                       ("howto", "How to use this guide"), ("need", "Everything you'll need"), ("routing", "Wire routing")):
        md.append(f"| {title} | {page(key)} |")
    for k, (name, _) in PHASES.items():
        first = next(nums[s["id"]] for s in BUILD if s["phase"] == k)
        md.append(f"| **Phase {k}: {name}** | **{page(f'step-{first}')}** |")
        md += [f"| &emsp;{nums[s['id']]}. [{s['title']}](#step-{nums[s['id']]}) | {page('step-' + str(nums[s['id']]))} |"
               for s in BUILD if s["phase"] == k]
    md.append(f"| **Driving with the controller** | **{page('driving')}** |")
    return "\n".join(md + ["", "</div>", ""])


def overview_pages(nums):
    """The opening pages: Charles and the expected figures, the electronic parts, then the numbered
    overhead view and diagram (made by electronics_pdf.py)."""
    brk = ['<div class="pagebreak"></div>', ""]
    md = ['<div class="front">', "", "# Charles: Build Guide", "", "![Charles, assembled](images/overview/car.png) ![Charles with the lid off](images/open.png)", "",
          "| Expected performance | |", "|---|---|"]
    md += [f"| {a} | {b} |".replace("*", "\\*") for a, b in ed.PERFORMANCE]
    md += ["", "| Speed | Stopping distance | Braking starts at |", "|---|---|---|"]
    md += [f"| {a} | {b} | {c} |" for a, b, c in ed.STOPPING]
    md += ["", ed.STOPPING_NOTE]
    md += ["", "\\" + ed.ESTIMATE_NOTE, ""] + brk + [contents(nums), "</div>", ""]
    md += ["## Electronic parts", "", "| No. | Part | Size / type | Qty | What it is used for |",
           "|---|---|---|---|---|"]
    md += [f"| {n} | {name} | {SIZES.get(n, '')} | {q} | {use} |" for n, (name, q, use) in ed.PARTS.items()] + [""]
    md += brk + ["## Overhead view, lid off (front up)", "",
                 "![Overhead view with part numbers](images/overview/overhead.png)", "",
                 "Numbers match the electronic parts table. " + ed.OVERHEAD_NOTE, ""]
    md += ['<div class="wide">', "", "## Electrical diagram", "",
           "![Electrical diagram with part labels](images/overview/diagram.png)", "", "</div>", ""]
    md += ["## Pinouts", "", "![Raspberry Pi Pico pinout](images/pinout/pico.png)", "",
           "![Raspberry Pi 4 header pinout](images/pinout/pi.png)", ""] + brk
    return "\n".join(md)


DRIVING = """## Driving with the controller

Press **HOME** to wake and connect the controller. Charles starts **disarmed**: nothing moves until you
press **START**.

![The controller's buttons and what they do](images/controller.png)

| Button | What it does |
|---|---|
| START | arm / disarm |
| B | stop and disarm at once. **Held for 3 seconds, it shuts the Pi down** |
| SELECT | next drive mode: split arcade, tank, triggers, then split arcade again |
| LB / RB | lower / raise the top speed: 0.5, 1.0 (at start-up), 1.5, 2.0 m/s |
| X | obstacle stop on / off (on at start-up) |
| A | heading hold on / off (on at start-up) |

Let go of the sticks and triggers before changing mode. The further you push, the faster it goes.

<div class="pagebreak"></div>

## Drive modes

### Split arcade (at start-up)

One thumb for speed, the other for steering.

| To | Do this |
|---|---|
| go forward / backward | left stick up / down |
| turn while moving | right stick left / right |
| spin on the spot | right stick left / right, left stick centred |

### Tank

Each stick drives the two wheels on its own side.

| To | Do this |
|---|---|
| go forward / backward | both sticks up / down, equally |
| curve | push one stick further than the other: it curves away from that side |
| spin on the spot | one stick up, the other down |
| pivot round one side's wheels | move only the other side's stick |

### Triggers

Drive it like a racing game.

| To | Do this |
|---|---|
| go forward | squeeze RT |
| go backward | squeeze LT |
| turn | left stick left / right |
| spin on the spot | left stick left / right, no trigger |

### What Charles does by itself

- **Obstacle stop** slows it and stops it short of things ahead, or behind when reversing. You can still turn.
- **Heading hold** keeps it straight while you aren't steering.
- It disarms after a crash or roll-over, and stops if the controller drops out. Press START to carry on.
- A stalled wheel has its power cut until you let go of the stick.
- On a low battery it warns you, then slows down, then stops and shuts the Pi down.
"""


# steps set a little closer in the PDF, which would otherwise run a few lines onto a second page
TIGHT = {"mini_bench", "div_bench", "pi_power"}


def main(make_wire_pictures=True):
    os.makedirs(IMG_DIR, exist_ok=True)
    if make_wire_pictures:
        wp.make_all(hidden_car)
    divider_harness(os.path.join(IMG_DIR, "divider_harness.png"))
    mini560_leads(os.path.join(IMG_DIR, "mini560_leads.png"))
    splice_steps(os.path.join(IMG_DIR, "splice_steps.png"))
    splice_pictures(IMG_DIR)
    pinouts.make_all()
    controller.make_all()
    base = wd.render_scene().convert("RGBA")
    flat = {frozenset(): base}

    im, _ = wd.draw(base)
    wd.legend_and_notes(im)
    im.convert("RGB").resize((wd.W * wd.FINAL, wd.H * wd.FINAL), Image.LANCZOS).save(wd.OUT)
    print(wd.OUT)

    assert [s["wire"] for s in BUILD if s.get("wire")] == wd.STEP_ORDER, "wiring steps out of diagram order"
    stages = {name for name, _, _ in STAGES}
    for s in BUILD:
        assert s.get("asm") is None or s["asm"] in stages, s["asm"]
        missing = s.get("asm") and not os.path.exists(os.path.join(STAGE_DIR, s["asm"] + ".png"))
        if missing:
            print(f"warning: images/assembly/{s['asm']}.png missing: run python3 tools/render_images.py")
    nums = {s["id"]: n for n, s in enumerate(BUILD, 1)}

    md = [overview_pages(nums),
          "## How to use this guide", "",
          "Fitting and wiring go together, in the order below. Every step is laid out the same way:", "",
          "1. **Pictures:** a 3D picture when the step fits parts (the new parts lifted above their places, "
          "with their screws), a wiring picture when it wires things, or both.",
          "2. **Warnings**, if any, in a box.",
          "3. **You need:** the parts and tools to have to hand.",
          "4. **Connections:** for wiring, a table whose numbers match the discs in the wiring picture.",
          "5. **Do this:** the actions, one per line, in order. Measurements start with **Test:**.",
          "6. **Notes:** why it's done that way, and background. Optional reading.",
          TOTAL_ONLY[0],
          "7. **Wire by wire:** after a wiring step's instructions, each of its wires, four to a page: where it "
          "runs in the car, with every numbered connection marked *make it now*, *already done* or *comes "
          "later*.",
          TOTAL_ONLY[1], "",
          "The wiring pictures draw the boards flat and spread out, not where they sit in the car. That step's "
          "wires are in full colour; earlier steps' wires are faded. **Always go by the labels printed on "
          "your boards**: pin positions on yours may differ.", "",
          "## Phases", "",
          f"{len(PHASES)} phases, in this order. The order matters: some parts block others once they're in, "
          "and each splice is soldered once, with all its leads.", ""]
    for k, (name, why) in PHASES.items():
        md += [f"**Phase {k}: {name}.** {why}", ""]
    md += ['<div class="pagebreak"></div>', "", parts_page(), ROUTING]

    for n, s in enumerate(BUILD, 1):
        assert s.get("need") and s.get("do"), f"step {s['id']} needs `need` and `do`"
        if s["id"] in TIGHT:
            md += ['<div class="tight">', ""]
        md += [f'## <a id="step-{n}"></a>Step {n} - {s["title"]}', "",       # anchor inside: it can't strand on a page
               f"*Phase {s['phase']} of {len(PHASES)}: {PHASES[s['phase']][0]}*", ""]
        figs = [s["figure"]] if isinstance(s.get("figure"), str) else list(s.get("figure", []))
        assert s.get("asm") or s.get("wire") or figs or s.get("nopic"), f"step {s['id']} has no picture"
        if s.get("asm"):
            md += [f"![Step {n}](images/assembly/{s['asm']}.png)", ""]
        if not s.get("asm") and not s.get("wire"):
            md += [f"![Step {n}]({x})" + "\n" for x in figs]
            figs = []
        numbered = []
        if s.get("wire"):
            hide = frozenset(hidden_flat(s["id"]))
            if hide not in flat:
                flat[hide] = wd.render_scene(hide).convert("RGBA")
            im, numbered = wd.draw(flat[hide], s["wire"], hide)
            x0, y0, x1, y1 = crop_box(numbered)
            px = wd.PX
            part = im.crop((int(x0 * px), int((wd.H - y1) * px), int(x1 * px), int((wd.H - y0) * px))).convert("RGB")
            scale = min(wd.FINAL * 1.2 / px, 2000 / part.width)
            part = part.resize((int(part.width * scale), int(part.height * scale)), Image.LANCZOS)
            name = f"{s['wire']}.png"
            caption(part, f"Wiring - {s['title']}", ["Faded wires were done in earlier steps."]).save(
                os.path.join(IMG_DIR, name))
            print(name)
            md += [f"![Step {n} wiring](images/wiring/{name})", ""]
        for w in s.get("warn", []):
            md += ["> [!WARNING]", "> " + number(w, nums), ""]
        md += ["**You need:**", ""] + [f"- {number(x, nums)}" for x in s["need"]] + [""]
        if numbered:
            md += ["**Connections** (the numbers match the picture):", "",
                   "| # | From | To | Wire |", "|---|---|---|---|"]
            md += [f"| {i} | {w.frm} | {w.to} | {w.what}" + (f", **{length_note(w.key)}**" if length_note(w.key) else "")
                   + " |" for i, w in enumerate(numbered, 1)] + [""]
        for x in figs:
            md += [f"![Step {n} detail]({x})", ""]
        md += ["**Do this:**", ""] + [f"{i}. {number(x, nums)}" for i, x in enumerate(s["do"], 1)] + [""]
        if s.get("notes"):
            md += ["**Notes:**", ""] + [f"- {number(x, nums)}" for x in s["notes"]] + [""]
        if s["id"] in TIGHT:
            md += ["</div>", ""]
        md += [TOTAL_ONLY[0], *wire_pages_md(n, s, nums), TOTAL_ONLY[1]]
    md += ['<div class="pagebreak"></div>', "", DRIVING]
    md += ["---", "", "*Generated by `python3 tools/build_guide.py` (the 3D pictures by `python3 tools/render_images.py`); "
           "edit the text there, not here.*", ""]
    text = "\n".join(md)
    start, end = TOTAL_ONLY
    versions = {DOC: re.sub(f"{start}.*?{end}\n?", "", text, flags=re.S),
                DOC_TOTAL: text.replace(start + "\n", "").replace(end + "\n", "").replace(start, "").replace(end, "")}
    for path, body in versions.items():
        open(path, "w").write(body)
        print(path)


PDF = os.path.join(DOCS, "BUILD.pdf")
PDF_TOTAL = os.path.join(DOCS, "BUILD_TOTAL.pdf")
PDF_CSS = os.path.join(TOOLS, "build_pdf.css")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def print_pdf(doc, pdf, total=0):
    pandoc = shutil.which("pandoc")
    if not pandoc or not os.path.exists(CHROME):
        raise SystemExit("--pdf needs pandoc (brew install pandoc) and Google Chrome")
    with tempfile.TemporaryDirectory() as tmp:
        html = os.path.join(tmp, "build.html")
        subprocess.run([pandoc, doc, "-f", "gfm", "-t", "html5", "-s", "--metadata",
                        "pagetitle=Charles: Build Guide", "-o", html], check=True)
        text = open(html).read()
        text = text.replace("<head>", f'<head><base href="file://{DOCS}/">', 1)
        text = text.replace("</head>", f'<link rel="stylesheet" href="file://{PDF_CSS}"></head>', 1)   # after pandoc's own styles
        # the footer's "of N" counts numbered pages only, so Chrome's own page total can't be used
        text = text.replace("</head>", '<style>@page { @bottom-center { content: "Page " counter(numbered) '
                                       f'" of {total}"; }} }} @page front {{ @bottom-center {{ content: none; }} }}</style></head>', 1)
        open(html, "w").write(text)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                        "--no-pdf-header-footer", f"--print-to-pdf={pdf}", f"file://{html}"],
                       check=True, capture_output=True)


SECTIONS = {"parts": "Electronic parts", "overhead": "Overhead view", "diagram": "Electrical diagram",
            "howto": "How to use this guide", "need": "Everything you'll need", "routing": "Wire routing", "pinouts": "Pinouts", "driving": "Driving with the controller"}


def page_numbers(pdf):
    """(contents key -> the page number it starts on, how many numbered pages), read back from the PDF.
    Numbering starts at the electronic parts: the title and contents pages have none."""
    pages = subprocess.run(["pdftotext", pdf, "-"], check=True, capture_output=True, text=True).stdout.split("\f")
    found = {}
    for n, text in enumerate(pages, 1):
        top = text.strip().split("\n")[0].replace("\u2019", "'")
        for key, title in SECTIONS.items():
            if top.startswith(title):
                found.setdefault(key, n)
        for step in re.findall(r"^Step (\d+) - ", text, flags=re.M):
            found.setdefault(f"step-{step}", n)
    front = found["parts"] - 1
    return {k: n - front for k, n in found.items()}, len(pages) - 1 - front     # the text ends with a form feed


def fill_contents(doc, numbers):
    text = open(doc).read()
    missing = [k for k in re.findall(r'<span id="toc-([\w-]+)">', text) if k not in numbers]
    assert not missing, f"{doc}: no page found for {missing}"
    open(doc, "w").write(re.sub(r'(<span id="toc-([\w-]+)">)[^<]*(</span>)',
                                lambda m: f"{m[1]}{numbers[m[2]]}{m[3]}", text))


def make_pdf():
    """BUILD.md and BUILD_TOTAL.md -> HTML (pandoc, GitHub-flavoured) -> PDF (headless Chrome), each step on
    a new page, on US Letter. Printed twice: the first finds the page numbers for the contents.
    Needs pdftotext (poppler). Pictures are found relative to docs/."""
    for doc, pdf in ((DOC, PDF), (DOC_TOTAL, PDF_TOTAL)):
        print_pdf(doc, pdf)
        numbers, total = page_numbers(pdf)
        fill_contents(doc, numbers)
        print_pdf(doc, pdf, total)
        assert page_numbers(pdf) == (numbers, total), f"{pdf}: pages moved after filling the contents"
        print(pdf)


if __name__ == "__main__":
    if "--pdf-only" not in sys.argv:
        main()
    if "--pdf" in sys.argv or "--pdf-only" in sys.argv:
        make_pdf()
