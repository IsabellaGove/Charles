# Charles

Charles is a four-wheel-drive robot car. You print the parts, wire and solder the electronics and set up the software, then drive it with a game controller.

Under the lid are a Raspberry Pi 4 that makes the decisions, a Raspberry Pi Pico that holds each wheel at its speed, four motors with encoders, and sensors that stop the car before it hits things. Everything is in this repository: the printable parts, the software and a step-by-step [build guide](docs/BUILD.md) that starts from a blank SD card.

The design, code and documentation were all generated with Claude, then refined over many iterations until the car did what we wanted ([more on that](#made-with-claude)).

<img src="docs/images/photos/build4.jpeg" width="420" alt="Charles with the lid on, the dashboard showing battery and distance">

*Our Charles, still under construction: one motor was bad, and we're waiting on a replacement.*

![Charles with the lid off (3D render): battery in the middle, motors in the corners, electronics around them](docs/images/open.png)

## Why this exists

Charles is a hands-on project for learning four things:

- **Wiring:** taking power and signals from a LiPo battery to two computers, two motor drivers, four motors and the sensors, with a fuse and a switch in the right places.
- **Soldering:** splices, resistors, header pins and leads, many of them small enough to be good practice.
- **Motor control:** PWM, Hall encoders and a speed loop on each wheel, so that asking for a speed gets you that speed.
- **3D printing:** a chassis, lid and display tray in PLA or PETG, and wheels and bumpers in TPU, designed around real parts.

The finished car is the fun part. Building it is the point.

## Made with Claude

**All parts of this project were generated with [Claude](https://claude.ai), Anthropic's AI model:** the 3D models, the wiring, the software, the diagrams, the build guide and this README.

It was not a single request. We went through many iterations, changing the design and the software until they did what we wanted.

So read it as AI-generated work:

- Speeds, runtimes and stopping distances are estimates or calculations, not measurements.
- Some part sizes are typical values, because sellers don't publish them. Measure yours before printing.
- No electrical engineer has reviewed it. Check the wiring yourself, and treat the LiPo with care.

Checking, measuring and fixing things is part of the learning.

## Build it

**Follow the [build guide](docs/BUILD.md)** ([PDF](docs/BUILD.pdf)). It goes from a blank SD card to the first drive, one step at a time, with a picture for each stage of fitting and wiring. If you'd like to see every wire on its own, use the [longer version](docs/BUILD_TOTAL.md) ([PDF](docs/BUILD_TOTAL.pdf)).

The guide also has pinouts for the Pi and Pico, and ends with how to drive with the controller.

| Skill | Where you practise it |
|---|---|
| Wiring and soldering | Bench leads and splices first, then wiring in the car, with checks before the first power-up |
| Motor control | [`software/pico/main.py`](software/pico/main.py) runs the wheel speed loops; [`software/pi/drive.py`](software/pi/drive.py) decides what speed to ask for |
| 3D printing | [`cad/car.scad`](cad/car.scad) is the whole model; ready-to-print files are in [`cad/stl/`](cad/stl) |

## What you end up with

- A Raspberry Pi 4 that reads a Bluetooth game controller and the sensors.
- A Raspberry Pi Pico that holds each of the four wheels at its speed.
- A top speed of about 1.7 m/s (3.8 mph), and about 1 to 1.5 hours of normal driving (both estimates).
- Obstacle stop front and rear, heading hold, and a stop after a crash or roll-over.
- A small e-paper dashboard in the lid.

## Parts

You also need a soldering iron, a multimeter, a 3D printer with a 220 x 220 mm bed, and a balance charger for 3S packs. Wire, screws and other supplies are listed in the build guide under *Everything you'll need*. Prices are approximate.

### Power and motors

| Part | Qty | Approx. price | Buy |
|---|---|---|---|
| JGA25-370 12 V **620 rpm** gear motor with Hall encoder (6-pin cable) | 4 | $12-15 each | [Amazon](https://www.amazon.com/dp/B0H8J8X4B4), pick the 12V 620RPM variant |
| Cytron MDD3A dual motor driver (4-16 V, 3 A per channel) | 2 | $9-12 each | [Amazon](https://www.amazon.com/dp/B07PSM74FR); if out of stock, [Cytron](https://www.cytron.io/p-3amp-4v-16v-dc-motor-driver-2-channels) |
| OVONIC 3S 11.1 V 2200 mAh 50C LiPo, XT60 (2-pack) | 1 | $35 | [Amazon](https://www.amazon.com/dp/B07CVCKHQ8) |
| Zip ties, 3.6 x 150 mm (motor hold-downs) | 4 | - | any hardware store |
| Zip ties, 3.6 x 300 mm (battery hold-down) | 2 | - | any hardware store |
| MTS-101 mini toggle switch (SPST, 6 A), 10-pack | 1 | $7 | [Amazon](https://www.amazon.com/dp/B09KPFJWTW) |
| 14 AWG inline blade fuse holders with assorted fuses (use a 7.5 A, see below) | 1 | $10 | [Amazon](https://www.amazon.com/dp/B07FQCBSJ5) |
| 6 x 3 mm neodymium magnets, 50-pack | 1 | $7 | [Amazon](https://www.amazon.com/dp/B08TQMV921) |
| Right-angle USB-A to micro-USB cable, 15 cm | 1 | $8 | [Amazon](https://www.amazon.com/dp/B01M1UWJT8) (2-pack) |
| 47k and 10k resistors | 1 each | - | any resistor kit, e.g. [Amazon search](https://www.amazon.com/s?k=resistor+assortment+kit) |
| Mini560 5 V 5 A step-down regulator (fixed 5 V, 7-20 V in) | 1 | see listing | [Amazon](https://www.amazon.com/dp/B0CWL8YMRZ) |
| Raspberry Pi Pico with loose headers (solder them pins up) | 1 | $5 | [Adafruit 4883](https://www.adafruit.com/product/4883) |

### Computers, sensors and controller

| Part | Qty | Approx. price | Buy |
|---|---|---|---|
| Raspberry Pi 4 Model B (2 GB or more) | 1 | $45-75 | [Raspberry Pi](https://www.raspberrypi.com/products/raspberry-pi-4-model-b/) (lists resellers); on Amazon mostly as kits, e.g. [CanaKit 4 GB basic kit](https://www.amazon.com/dp/B07TXKY4Z9) |
| microSD card, 16 GB or more | 1 | $8 | any brand, A1 or A2 rated |
| Adafruit VL53L1X time-of-flight sensor (3967) | 2 | $15 each | [Adafruit 3967](https://www.adafruit.com/product/3967), [Amazon](https://www.amazon.com/dp/B09K4V92H1) |
| Adafruit MPU-6050 IMU (3886) | 1 | $13 | [Adafruit 3886](https://www.adafruit.com/product/3886), [Amazon](https://www.amazon.com/dp/B09PY1DHSM) (reseller, includes a cable) |
| Qwiic / STEMMA QT to female sockets cable, 150 mm (Pi to IMU) | 1 | $2 | [Adafruit 4397](https://www.adafruit.com/product/4397), [Amazon](https://www.amazon.com/dp/B09WLRBKWT); or [SparkFun CAB-17261](https://www.sparkfun.com/flexible-qwiic-cable-female-jumper-4-pin.html) |
| Qwiic / STEMMA QT cable, 100 mm (IMU to front ToF) | 1 | $2 | [Adafruit 4210](https://www.adafruit.com/product/4210), [Amazon](https://www.amazon.com/dp/B07SD226QW); or [SparkFun PRT-17259](https://www.sparkfun.com/flexible-qwiic-cable-100mm.html) |
| Qwiic / STEMMA QT cable, 400-500 mm (front ToF to rear ToF) | 1 | $3 | [Adafruit 5385](https://www.adafruit.com/product/5385) (400 mm); or [SparkFun PRT-17257](https://www.sparkfun.com/flexible-qwiic-cable-500mm.html) (500 mm) |
| 8BitDo Ultimate 2C controller, paired over Bluetooth | 1 | $25-30 | [Amazon](https://www.amazon.com/dp/B0D736BCNM) (Mint; other colours on the same page) |
| TPU 90A filament, 1.75 mm, for the wheels and bumpers | 1 | $20-25 | e.g. [Polymaker TPU90](https://www.amazon.com/dp/B09KZLBKW2) or [SUNLU 90A](https://www.amazon.com/dp/B0FB95N266) |

### Dashboard

| Dashboard part | Qty | Notes |
|---|---|---|
| 2.13" e-paper display with ESP32-S3 (Elecrow CrowPanel, DIE01021S, 122 x 250) | 1 | also sold unbranded, e.g. [Amazon](https://www.amazon.com/dp/B0GQZFJR6X) |
| M2.5 x 6 mm self-tapping screws | 4 | the tray onto the lid's posts |
| USB-C to USB-A cable, about 30 cm | 1 | a right-angle USB-A end makes a neater run |
| USB-C magnetic adapter | 1 | at the display, so the lid lifts straight off; it must carry data, not only power |

Before ordering:

- **Switch and fuse:** we used a 6 A switch because that's what we had, so the fuse is 7.5 A. With 10 A, the switch could overheat before the fuse blew. 7.5 A is close to the switch's rating and should still ride through brief motor peaks (estimated, not measured). A switch rated 10 A DC or more would allow a 10 A fuse, but check that it fits the printed switch panel.
- **Motors:** look for a 4 mm D shaft and an encoder that runs on 3.3 V.
- **Pico:** the headers must point up. A Pico sold with headers already soldered has them pointing down.
- **Controller:** it connects over Bluetooth, so check that the edition you buy supports it.
- **Qwiic / STEMMA QT cables:** Adafruit and SparkFun cables use the same connector. One [Amazon kit](https://www.amazon.com/dp/B0FN4ZDV36) covers all three.

## Printing

| File in `cad/stl/` | Material | Notes |
|---|---|---|
| `base.stl` | PLA/PETG | 214 x 156 mm |
| `shell.stl` | PLA/PETG | the lid; prints upside down, as exported, without supports |
| `display_tray.stl` | PLA/PETG | prints flat |
| `bumper.stl`, `bumper_rear.stl` | TPU 90A | print standing |
| `wheel.stl` | TPU 90A | print 4 |

Measure your parts before printing, above all the motor with its encoder (`mot_enc_l`, `enc_plug` in `car.scad`) and the battery (`batt`).

## Driving

| Input | Action |
|---|---|
| START | arm / disarm (starts disarmed) |
| B | stop and disarm; hold 3 s to shut the Pi down |
| SELECT | drive mode: split arcade, tank, triggers |
| LB / RB | top speed: 0.5, 1.0, 1.5 or 2.0 m/s |
| X | obstacle stop on / off |
| A | heading hold on / off |

| Drive mode | Controls |
|---|---|
| Split arcade | left stick throttle, right stick steering |
| Tank | each stick drives its own side |
| Triggers | RT forward, LT reverse, left stick steering |

The car protects itself too:

- It stops if the controller drops out, and the Pico brakes if the Pi stops sending.
- It cuts power to a stalled wheel.
- On a low battery it warns you, then slows down, then stops the motors and shuts the Pi down.

If X doesn't toggle the obstacle stop but Y does, swap `BTN_X` and `BTN_Y` in `drive.py`. The controller may not rumble, depending on its driver; everything else works the same.

## Troubleshooting

Run these on the Pi, in `~/charles`, with the **wheels off the ground**. If Charles starts driving at boot, stop that first with `sudo systemctl stop car-drive`.

| Problem | Run | What it shows |
|---|---|---|
| The wrong wheel turns, or its count doesn't change | `python3 wheel_check.py` | drives one wheel at a time and shows which encoders count. Fix mismatches in `MOTOR_PINS` and `ENCODER_PINS` in [`main.py`](software/pico/main.py), or move the wires |
| A wheel runs backwards | `python3 drive.py --test` | works out `MOTOR_INVERT`, `ENCODER_FLIP` and `FULL_CPS` for `drive.py` |
| Wheels surge back and forth | `python3 speed_test.py` | holds a steady speed and prints what each wheel does |
| A motor won't turn one way | `python3 pico_motor.py 0 400`, then `0 -400` | drives one channel each way until Ctrl+C: 0 front left, 1 rear left, 2 front right, 3 rear right |

## What's where

| Folder | What's in it |
|---|---|
| [`docs/`](docs) | Build guides, [electronics.pdf](docs/electronics.pdf) and pictures |
| [`software/`](software) | `pi/`, `pico/` and `display/`: everything that runs on the car |
| [`cad/`](cad) | OpenSCAD model and STLs |
| [`tools/`](tools) | Scripts that generate the guides and pictures |

## Changing things

### Update the Pico

The build guide covers the first install. To update it with the Pico in the car, copy the file to the Pi from this folder:

```sh
scp software/pico/main.py <user>@charles.local:charles/
```

Then on the Pi:

```sh
python3 -m venv ~/mpremote-env && ~/mpremote-env/bin/pip install mpremote   # once
sudo systemctl stop car-drive      # drive.py holds the Pico's serial port
~/mpremote-env/bin/mpremote cp ~/charles/main.py :main.py
~/mpremote-env/bin/mpremote reset
sudo systemctl start car-drive
```

### Remake the docs

The guide's text lives in `tools/build_guide.py`, so edit it there, not in `docs/`.

```sh
python3 tools/render_images.py        # 3D pictures (slow; after changing the model)
python3 tools/layout_diagram.py       # board layout and wire runs (after changing the model)
python3 tools/electronics_pdf.py      # electronics.pdf and the guide's opening pictures (needs reportlab)
python3 tools/build_guide.py --pdf    # both guides and PDFs (needs pandoc, Chrome, poppler)
```

## License

[MIT](LICENSE), covering the software, 3D models and documentation: build it, change it and share it, with no warranty. Elecrow's display driver, which you download separately, is not part of this project and isn't covered.

The license is here to make it clear that you can do whatever you want with this, even though most of it was generated.
