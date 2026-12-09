<div class="front">

# Charles: Build Guide

![Charles, assembled](images/overview/car.png) ![Charles with the lid off](images/open.png)

| Expected performance | |
|---|---|
| Top speed | about 1.7 m/s (3.8 mph) |
| Speed settings | 0.5, 1.0, 1.5, 2.0 m/s |
| Acceleration limit | 4 m/s per second |
| Runtime, on but not driving\* | 3 to 4 hours |
| Runtime, normal driving\* | 1 to 1.5 hours |
| Runtime, hard driving\* | 30 to 45 minutes |
| Charge time at 2.2 A\* | about 1 hour |
| Size with bumpers and wheels | 226 x 212 mm |

| Speed | Stopping distance | Braking starts at |
|---|---|---|
| 0.5 m/s | 14 cm | 29 cm |
| 1.0 m/s | 40 cm | 55 cm |
| 1.5 m/s | 79 cm | 94 cm |
| 1.7 m/s | 98 cm | 113 cm |

With obstacle stop on, Charles aims to stop 15 cm short of obstacles. Distances are calculated, not measured.

\* Rough estimate, not measured. Top speed is from the wheels-off-the-ground calibration in drive.py, so expect a little less on the floor.

<div class="pagebreak"></div>

<div class="toc">

## Contents

| Phase and step | Page |
|---|--:|
| Electronic parts | <span id="toc-parts">1</span> |
| Overhead view | <span id="toc-overhead">2</span> |
| Electrical diagram | <span id="toc-diagram">3</span> |
| Pinouts | <span id="toc-pinouts">4</span> |
| How to use this guide | <span id="toc-howto">5</span> |
| Everything you'll need | <span id="toc-need">6</span> |
| Wire routing | <span id="toc-routing">7</span> |
| **Phase 1: Software setup** | **<span id="toc-step-1">9</span>** |
| &emsp;1. [Set up the Raspberry Pi](#step-1) | <span id="toc-step-1">9</span> |
| &emsp;2. [Pair the controller](#step-2) | <span id="toc-step-2">10</span> |
| &emsp;3. [Set up the Pico](#step-3) | <span id="toc-step-3">11</span> |
| &emsp;4. [Flash the display](#step-4) | <span id="toc-step-4">12</span> |
| **Phase 2: On the bench** | **<span id="toc-step-5">13</span>** |
| &emsp;5. [Prepare the base](#step-5) | <span id="toc-step-5">13</span> |
| &emsp;6. [Battery lead, fuse and switch (on the bench)](#step-6) | <span id="toc-step-6">14</span> |
| &emsp;7. [Mini560 leads (on the bench)](#step-7) | <span id="toc-step-7">15</span> |
| &emsp;8. [Battery-sense harness (on the bench)](#step-8) | <span id="toc-step-8">16</span> |
| &emsp;9. [The + splice, red (on the bench)](#step-9) | <span id="toc-step-9">17</span> |
| &emsp;10. [The − splice, black (on the bench)](#step-10) | <span id="toc-step-10">19</span> |
| &emsp;11. [Front encoder GND splice (on the bench)](#step-11) | <span id="toc-step-11">20</span> |
| &emsp;12. [Rear encoder GND splice (on the bench)](#step-12) | <span id="toc-step-12">21</span> |
| &emsp;13. [Encoder 3V3 splice (on the bench)](#step-13) | <span id="toc-step-13">22</span> |
| &emsp;14. [Wire the motor drivers, then test the power (on the bench)](#step-14) | <span id="toc-step-14">23</span> |
| **Phase 3: Into the base** | **<span id="toc-step-15">28</span>** |
| &emsp;15. [Mount the switch](#step-15) | <span id="toc-step-15">28</span> |
| &emsp;16. [Motor drivers, Pico and Mini560](#step-16) | <span id="toc-step-16">30</span> |
| &emsp;17. [Motors and their hold-down ties](#step-17) | <span id="toc-step-17">31</span> |
| **Phase 4: Wire the Pico** | **<span id="toc-step-18">32</span>** |
| &emsp;18. [Encoder wires to the Pico](#step-18) | <span id="toc-step-18">32</span> |
| &emsp;19. [Pico to the motor drivers](#step-19) | <span id="toc-step-19">37</span> |
| &emsp;20. [Battery sense to the Pico](#step-20) | <span id="toc-step-20">41</span> |
| **Phase 5: Pi and sensors** | **<span id="toc-step-21">43</span>** |
| &emsp;21. [Pi 4 and sensors](#step-21) | <span id="toc-step-21">43</span> |
| &emsp;22. [Sensor cables](#step-22) | <span id="toc-step-22">44</span> |
| &emsp;23. [ToF XSHUT wires to the Pi](#step-23) | <span id="toc-step-23">46</span> |
| &emsp;24. [Pi power from the Mini560](#step-24) | <span id="toc-step-24">48</span> |
| &emsp;25. [Pico USB](#step-25) | <span id="toc-step-25">50</span> |
| **Phase 6: Finish** | **<span id="toc-step-26">52</span>** |
| &emsp;26. [Battery](#step-26) | <span id="toc-step-26">52</span> |
| &emsp;27. [E-paper dashboard](#step-27) | <span id="toc-step-27">53</span> |
| &emsp;28. [Wheels and bumpers](#step-28) | <span id="toc-step-28">56</span> |
| &emsp;29. [First power-up](#step-29) | <span id="toc-step-29">57</span> |
| &emsp;30. [Lid](#step-30) | <span id="toc-step-30">58</span> |
| **Driving with the controller** | **<span id="toc-driving">59</span>** |

</div>

</div>

## Electronic parts

| No. | Part | Size / type | Qty | What it is used for |
|---|---|---|---|---|
| 1 | 3S LiPo battery (11.1 V, 2200 mAh, XT60) | 106 x 35 x 25 mm | 1 | The car's only battery. Powers the motors and, through the regulator, all the electronics. |
| 2 | 7.5 A blade fuse in an inline holder | 14 AWG holder | 1 | Blows if there is a short or a heavy overload, protecting the battery, wiring and switch. 7.5 A, not higher, because the switch is rated only 6 A. |
| 3 | Main toggle switch (MTS-101) | SPST, 6 A, 6 mm bushing | 1 | Turns the whole car on and off. When off, nothing drains the battery. |
| 4 | Mini560 5 V step-down regulator | 7-20 V in | 1 | Turns the battery voltage into a steady 5 V to power the Raspberry Pi. |
| 5 | Raspberry Pi 4 Model B | 2 GB or more | 1 | The main computer. Reads the controller and sensors, decides how to drive, sends speed commands to the Pico, watches the battery level and updates the display. |
| 6 | microSD card (16 GB or more) | A1 or A2 | 1 | Holds the Pi's operating system and the driving program. |
| 7 | Raspberry Pi Pico | or Pico 2; 2x 20-pin headers, soldered pins up | 1 | Motor controller. Reads the four encoders, holds each wheel at the requested speed, measures battery voltage, and brakes the motors if the Pi stops sending commands. |
| 8 | Cytron MDD3A motor driver, front | 4-16 V, 3 A per channel | 1 | Switches battery power to the two front motors as the Pico directs (direction and speed). |
| 9 | Cytron MDD3A motor driver, rear | 4-16 V, 3 A per channel | 1 | The same job for the two rear motors. |
| 10 | JGA25-370 12 V gear motor with Hall encoder | 620 rpm, 4 mm D shaft, 6-pin cable | 4 | Each drives one wheel. Its encoder reports how far and how fast the wheel has turned. |
| 11 | 47k resistor | 1/4 W | 1 | Upper half of the battery-sensing voltage divider, from switched battery + to the Pico's GP26. |
| 12 | 10k resistor | 1/4 W | 1 | Lower half of the divider, from GP26 to ground. Together they scale the battery voltage down to a level the Pico can safely measure. |
| 13 | MPU-6050 motion sensor (IMU) | Adafruit 3886 | 1 | Senses turning and jolts: keeps the car driving straight and disarms it after a crash or roll-over. |
| 14 | VL53L1X distance sensor, front | Adafruit 3967 | 1 | Measures the distance to obstacles ahead so the car stops before hitting them. |
| 15 | VL53L1X distance sensor, rear | Adafruit 3967 | 1 | Does the same behind the car when reversing. |
| 16 | 2.13 in. e-paper display with ESP32-S3 | CrowPanel, 122 x 250 | 1 | Dashboard in the lid: battery, distance, speed, drive mode and warnings. |
| 17 | 8BitDo Ultimate 2C controller |  | 1 | The hand-held remote for driving, paired with the Pi over Bluetooth Low Energy. Rumbles on arming, warnings and faults. |

<div class="pagebreak"></div>

## Overhead view, lid off (front up)

![Overhead view with part numbers](images/overview/overhead.png)

Numbers match the electronic parts table. Not shown: 2 (fuse), 11 and 12 (resistors), 16 (display, in the lid), 17 (controller).

<div class="wide">

## Electrical diagram

![Electrical diagram with part labels](images/overview/diagram.png)

</div>

## Pinouts

![Raspberry Pi Pico pinout](images/pinout/pico.png)

![Raspberry Pi 4 header pinout](images/pinout/pi.png)

<div class="pagebreak"></div>

## How to use this guide

Fitting and wiring go together, in the order below. Every step is laid out the same way:

1. **Pictures:** a 3D picture when the step fits parts (the new parts lifted above their places, with their screws), a wiring picture when it wires things, or both.
2. **Warnings**, if any, in a box.
3. **You need:** the parts and tools to have to hand.
4. **Connections:** for wiring, a table whose numbers match the discs in the wiring picture.
5. **Do this:** the actions, one per line, in order. Measurements start with **Test:**.
6. **Notes:** why it's done that way, and background. Optional reading.
7. **Wire by wire:** after a wiring step's instructions, each of its wires, four to a page: where it runs in the car, with every numbered connection marked *make it now*, *already done* or *comes later*.

The wiring pictures draw the boards flat and spread out, not where they sit in the car. That step's wires are in full colour; earlier steps' wires are faded. **Always go by the labels printed on your boards**: pin positions on yours may differ.

## Phases

6 phases, in this order. The order matters: some parts block others once they're in, and each splice is soldered once, with all its leads.

**Phase 1: Software setup.** The Pi, the controller, the Pico and the display, on the bench before anything is wired or fitted.

**Phase 2: On the bench.** Everything that's easier loose: every solder joint and every splice, each lead cut to the length it needs in the car; then all the wires onto the motor drivers, and a first power test of the whole loom before it goes in.

**Phase 3: Into the base.** The switch first, before the rear-left motor hides it; then the wired drivers, the Pico and the Mini560; then the motors, each one's cable plugged in as it goes in.

**Phase 4: Wire the Pico.** The encoder wires, the drivers' control jumpers and the battery sense: plug-in work, one wire at a time.

**Phase 5: Pi and sensors.** The Pi goes in last of the boards, so its header stays clear until the sensor, XSHUT, power and USB wires go on.

**Phase 6: Finish.** The battery holds the harness down, then the dashboard, wheels, the first power-up and the lid.

<div class="pagebreak"></div>

## Everything you'll need

The electronic parts are in *Electronic parts* above; this is everything else. Where to buy: the README, *Parts*. Keep the LiPo **unplugged** throughout the build; plug it in only for the measurements, and unplug it again straight after.

<div class="parts">

| Cables | Size / type | Qty |
|---|---|---|
| STEMMA QT to female sockets | 150 mm (Pi to IMU) | 1 |
| STEMMA QT cable | 100 mm (IMU to front ToF) | 1 |
| STEMMA QT cable | 400-500 mm (to the rear ToF) | 1 |
| USB-A to micro-USB, right-angle | 15 cm (Pico to Pi) | 1 |

| Wire and joining | Size / type | Qty |
|---|---|---|
| XT60 female pigtail | 14 AWG leads | 1 |
| Silicone wire, red and black | 18 AWG | 1 m each |
| Wire, red and black | 20 AWG | 15 cm each |
| Wire, red | 22-24 AWG | 25 cm |
| Female-female Dupont jumpers | 20 cm | about 10 |
| Female-female Dupont jumpers | 30 cm (drivers to Pico, XSHUT) | 12 |
| Adhesive-lined heat shrink, 3:1 | 9.5 mm (3/8 in), cut to 30 mm | 2 pieces |
| Heat shrink | 8 mm, cut to 5 cm | 1 piece |
| Heat shrink assortment | 2-4 mm | 1 pack |
| Solder | rosin-core, about 0.8 mm | - |
| Double-sided foam tape | for the Mini560 | small piece |

| Screws and hardware | Size / type | Qty |
|---|---|---|
| Screws, M2.5 x 6 | into the printed posts | 24 (+4 dashboard) |
| Screws, M2 x 5 | Pico | 4 |
| Screws, M3 x 8 countersunk | motors | 8 |
| Screws, M3 x 16 | bumpers | 4 |
| Grub screws, M3 x 5 | wheels | 4 |
| Nuts, M3 | wheels | 4 |
| Neodymium magnets | 6 x 3 mm (4 base, 4 lid) | 8 |
| Zip ties | 3.6 x 150 mm (motors) | 4 |
| Zip ties | 3.6 x 300 mm (battery) | 2 |
| Mini zip ties | 2.5 x 100 mm (posts P1-P4) | 4 |
| CA glue | for the magnets | - |

| Printed parts | Size / type | Qty |
|---|---|---|
| base.stl | PLA or PETG; needs a 220 x 220 mm bed | 1 |
| shell.stl (the lid) | PLA or PETG | 1 |
| bumper.stl, bumper_rear.stl | TPU 90A | 1 each |
| wheel.stl | TPU 90A | 4 |

| Dashboard | Size / type | Qty |
|---|---|---|
| display_tray.stl | PLA or PETG | 1 |
| Self-tapping screws | M2.5 x 6 | 4 |
| USB-C to USB-A cable | about 30 cm | 1 |
| USB-C magnetic adapter | carries data (display end) | 1 |

| Tools | Size / type |  |
|---|---|---|
| Soldering iron | 60 W or more, chisel tip |  |
| Heat gun | not a lighter |  |
| Wire strippers and side cutters |  |  |
| Screwdrivers | M2, M2.5, M3; small flat for terminals |  |
| Hex key | 1.5 mm (the grub screws) |  |
| Multimeter | volts |  |
| Balance charger | 3S LiPo, XT60 |  |
| Computer and card reader | Raspberry Pi Imager, Arduino IDE, Python |  |
| USB-C power supply | 5 V 3 A (Pi on the bench) |  |
| Micro-USB data cable | Pico setup |  |
| Masking tape, pen; a box | flags; the car stands on the box |  |

</div>

<div class="pagebreak"></div>

## Wire routing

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
| E, Pico USB | the right-angle USB cable | up from the Pico's USB end, through the rear motor gap, into the Pi's USB pair nearest the middle. The rear ToF's XSHUT wire follows it to the Pi, then runs along the header edge to pin 16 (27 cm in all) |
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

## <a id="step-1"></a>Step 1 - Set up the Raspberry Pi

*Phase 1 of 6: Software setup*

**You need:**

- Raspberry Pi 4 and the microSD card (16 GB or more)
- a USB-C power supply for the Pi (5 V, 3 A)
- a computer with a card reader and Raspberry Pi Imager (raspberrypi.com/software)
- your Wi-Fi name and password
- this project's `charles` folder, on the computer

**Do this:**

1. In Raspberry Pi Imager choose device **Raspberry Pi 4**, OS **Raspberry Pi OS Lite (64-bit)** (under *Raspberry Pi OS (other)*) and your card.
2. In the settings, set the hostname to **charles**, choose a username and password, enter your Wi-Fi and turn on **SSH** with password login. Then write the card.
3. Push the card into the slot on the underside of the Pi, contacts facing the board.
4. Plug the USB-C supply into the Pi and give it a few minutes for its first boot.
5. On the computer, in a terminal, go to the `charles` folder and copy the Pi's programs across: `tar -C software/pi -czf - . | ssh <user>@charles.local 'mkdir -p charles && tar -xzf - -C charles'`. Answer `yes` if asked to trust the host, then give your password.
6. Log in: `ssh <user>@charles.local`.
7. Update the package list: `sudo apt update`.
8. Install what `drive.py` needs: `sudo apt install -y python3-serial python3-gpiozero python3-lgpio python3-evdev python3-smbus python3-pip python3-dev i2c-tools bluez`.
9. Install the distance sensor driver: `sudo pip3 install --break-system-packages adafruit-circuitpython-vl53l1x "Adafruit-Blinka-Raspberry-Pi-PWM>=1.0.2" "rpi_ws281x>=4.0.0"`.
10. Turn on I2C for the sensors: `sudo raspi-config nonint do_i2c 0`.
11. **Test:** `cd ~/charles`, then `python3 drive.py --list` runs without an error.

**Notes:**

- Wherever this guide says `<user>`, type the username you chose.
- The card can't be taken out once the Pi is in the car. After that, work over Wi-Fi with SSH.

## <a id="step-2"></a>Step 2 - Pair the controller

*Phase 1 of 6: Software setup*

**You need:**

- the Pi, still powered and logged in (step 1)
- the 8BitDo controller, charged

**Do this:**

1. Set the controller to Bluetooth mode and put it in pairing mode, so its status light blinks rapidly (the button is in its manual).
2. On the Pi run `bluetoothctl`, then `power on` and `scan on`.
3. Wait for a line naming the 8BitDo and note its address (six pairs, like `AA:BB:CC:DD:EE:FF`).
4. Type `pair`, `trust` and `connect`, one at a time, each followed by that address.
5. Type `scan off`, then `exit`.
6. **Test:** `cd ~/charles`, then `python3 drive.py --list` prints a `gamepad:` line.
7. **Test:** `python3 drive.py --events`, then move the sticks and press the buttons: each prints a line. Stop it with Ctrl+C.
8. Install the controller blink test: `sed "s/__USER__/$USER/g" pad-blink.service | sudo tee /etc/systemd/system/pad-blink.service`, then `sudo systemctl enable --now pad-blink`.
9. **Test:** press buttons: the Pi's green light blinks.
10. Shut down with `sudo shutdown -h now`, wait for the green light to stop, and unplug the supply.

**Notes:**

- `trust` lets the controller reconnect by itself: after this, just press HOME.

## <a id="step-3"></a>Step 3 - Set up the Pico

*Phase 1 of 6: Software setup*

**You need:**

- Raspberry Pi Pico
- a USB-A to micro-USB cable that carries data
- a computer with Python 3
- the MicroPython `.uf2` file for your board (Pico or Pico 2), from micropython.org/download

**Do this:**

1. Hold **BOOTSEL** while plugging the Pico into the computer. A drive named RPI-RP2 (RP2350 on a Pico 2) appears.
2. Copy the `.uf2` file onto it. The Pico restarts by itself and the drive disappears.
3. Install the copy tool: `python3 -m venv ~/mpremote-env`, then `~/mpremote-env/bin/pip install mpremote`.
4. In a terminal in the `charles` folder: `~/mpremote-env/bin/mpremote cp software/pico/main.py :main.py`.
5. Restart it: `~/mpremote-env/bin/mpremote reset`.
6. **Test:** the Pico's LED blinks. Unplug it.

**Notes:**

- The LED blinks while nothing talks to the Pico and stays on while `drive.py` runs.

## <a id="step-4"></a>Step 4 - Flash the display

*Phase 1 of 6: Software setup*

**You need:**

- the e-paper display and a USB-C cable that carries data
- a computer with the Arduino IDE (arduino.cc/en/software) and git

**Do this:**

1. Download Elecrow's driver, outside this project: `git clone https://github.com/Elecrow-RD/CrowPanel-ESP32-2.13-E-paper-HMI-Display-with-122-250`.
2. From its `example/arduino/Example Code/2.13_partial_refresh/` folder, copy these seven files into `charles/software/display/car_display/`: `EPD.h`, `EPD.cpp`, `EPD_Init.h`, `EPD_Init.cpp`, `EPDfont.h`, `spi.h`, `spi.cpp`.
3. In the Arduino IDE, add `https://espressif.github.io/arduino-esp32/package_esp32_index.json` under *Settings > Additional boards manager URLs*.
4. In *Boards Manager*, install **esp32 by Espressif Systems**.
5. Open `charles/software/display/car_display/car_display.ino`.
6. Choose board **ESP32S3 Dev Module**. Under *Tools* set USB CDC On Boot **Disabled**, Flash Size **8MB** and PSRAM **OPI PSRAM**.
7. Plug in the display, pick its port under *Tools > Port*, and upload.
8. **Test:** the screen clears and shows NO DATA.

**Notes:**

- Elecrow's driver isn't part of this project: their repository has no licence.
- If the text is upside down once it's in the car, change `USE_HORIZONTIAL` from 2 to 0 in `EPD_Init.h` and upload again.
- If updates look garbled or don't change, set `FLASH_EVERY_UPDATE` to 1 in `car_display.ino` and upload again. The screen then flashes on every redraw.

## <a id="step-5"></a>Step 5 - Prepare the base

*Phase 2 of 6: On the bench*

![Step 5](images/assembly/base.png)

**You need:**

- `base.stl`, printed (it needs a 220 x 220 mm bed)
- 4x 6 x 3 mm magnets
- CA glue

**Do this:**

1. Clean out the M3 holes in the motor walls and the screw pilots.
2. Glue a magnet into each corner boss, flush with the top, all with the same pole up.

**Notes:**

- The four lips beside the battery's place and the four capped posts (P1-P4) hold the wiring later; see *Wire routing* above.
- The four little bridges beside the battery's place take its two zip ties, and the low blocks at its ends stop it sliding.

## <a id="step-6"></a>Step 6 - Battery lead, fuse and switch (on the bench)

*Phase 2 of 6: On the bench*

![Step 6 wiring](images/wiring/battery.png)

**You need:**

- XT60 pigtail: a short red and black lead ending in an XT60 plug that fits the battery's
- inline fuse holder and a 7.5 A fuse
- toggle switch
- red 18 AWG wire
- heat shrink

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | XT60 pigtail + (red) | fuse holder, then one switch lug | the pigtail's own lead; 7.5 A fuse in the holder |

**Do this:**

1. Work on the bench: the switch isn't in the car yet.
2. Slide heat shrink onto the wire before each solder joint, and shrink it over the joint after.
3. Cut the fuse holder's lead and splice it into the XT60 pigtail's red lead.
4. Fit the 7.5 A fuse.
5. Solder the pigtail's red lead to one lug of the switch.
6. Solder a red 18 AWG wire, 19 cm, to the switch's other lug. This is the **+ run**; it ends in the + splice in step 9.

**Notes:**

- Everything here carries the full battery current: use 18 AWG and solder every joint.
- **Why 7.5 A:** we had a 6 A switch, and behind a 10 A fuse it could overheat before the fuse blew. If the fuse blows, find the cause; don't fit a bigger one.
- Solder both lugs now: once the rear-left motor is in (step 17), they're 6 mm from it.

<div class="tight">

## <a id="step-7"></a>Step 7 - Mini560 leads (on the bench)

*Phase 2 of 6: On the bench*

![Step 7](images/wiring/mini560_leads.png)

> [!WARNING]
> **Go by the labels printed on your Mini560, not by any picture.** Its pad order changes from batch to batch. Its output later goes to the Pi's pins 4 and 6, which skip the Pi's own protection, so 12 V or swapped leads there destroy the Pi.

**You need:**

- Mini560 regulator
- red 18 AWG wire, 15 cm, and black 18 AWG, 14 cm
- red and black 20 AWG wire, 15 cm each
- 1 female-female Dupont jumper: a thin wire with a black socket at each end that pushes onto a header pin (bottom of the picture). You'll use about 20 in the build; buy a pack of 20 cm ones.
- heat shrink, 2-3 mm
- a little masking tape and a pen

**Do this:**

1. Solder the red 18 AWG wire to the **IN+** pad and the black 18 AWG wire to **IN-** (often marked GND, at the same end as IN+). These are the input leads.
2. Solder the red 20 AWG wire to **OUT+** and the black 20 AWG wire to **OUT-**. These are the output leads.
3. Cut the jumper in half: you get two short leads, each with a socket on one end. Strip 5 mm off each cut end.
4. Slide a 2 cm piece of heat shrink onto each output lead. Lap a half-jumper's stripped end against each output lead's end (side by side, overlapping, pointing opposite ways), solder, and shrink the tube over the joint. Red output lead to one half, black to the other.
5. Flag each lead with tape: IN+, IN-, OUT+, OUT-. The picture shows the finished board.

**Notes:**

- Everything on the Mini560 is soldered now, while it's loose and easy to reach.
- The input leads end in the + and - splices (steps 9 and 10); the output leads plug onto the Pi (step 24).

</div>

<div class="tight">

## <a id="step-8"></a>Step 8 - Battery-sense harness (on the bench)

*Phase 2 of 6: On the bench*

![Step 8](images/wiring/divider_harness.png)

> [!WARNING]
> **Don't swap the two resistors.** The 47k goes to battery + and the 10k to GND. Swapped, the Pico's GP26 sees about 10 V and is destroyed. The 47k's bands are yellow-violet-orange, the 10k's brown-black-orange (the fourth band, gold, is the tolerance). If in doubt, measure: the 47k reads 46-48 kΩ.

**You need:**

- 47k and 10k resistors
- 1 female-female Dupont jumper, 20 cm
- red wire, 22-24 AWG, 16 cm
- 4 pieces of heat shrink: three 2-3 mm wide x 2 cm, one about 8 mm wide x 5 cm

**Do this:**

1. Cut the jumper in the middle and strip 5 mm off each cut end. Flag one piece with tape: it's the **GP26 lead**. The other is the **GND lead**.
2. Trim all four resistor legs to about 10 mm.
3. Thread the tubes on, well away from the ends: **tube 1** (small) on the GND lead, **tube 2** (small) on the red wire, **tube 3** (small) and then **tube 4** (wide) on the GP26 lead.
4. **Junction:** lay the 47k and 10k side by side, both pointing away from the GP26 lead. Lay one leg of each against the lead's stripped end and solder all three together.
5. Lap the 10k's free leg against the GND lead's end (side by side, overlapping about 8 mm, pointing opposite ways) and solder. Shrink tube 1 over the joint.
6. Lap the 47k's free leg against the red wire's end and solder. Shrink tube 2 over the joint.
7. Shrink tube 3 over the junction.
8. Slide tube 4 over both resistors and all three joints, and shrink it.
9. **Test:** meter on resistance. GP26 lead's socket to the red wire's free end: 46-48 kΩ. GP26 socket to the GND lead's socket: 9.5-10.5 kΩ. The other way round, the resistors are swapped: redo the harness.
10. Leave the red wire's far end as it is: it goes into the + splice in step 9.

**Notes:**

- **What it's for:** the Pico measures the battery so `drive.py` can warn you and shut down before the LiPo runs flat. A Pico pin takes only 0-3.3 V and the battery is 9.9-12.6 V, so the two resistors scale it down to battery x 10 / 57: 12.6 V reads as 2.2 V.
- Every joint is a *lap joint*: the two ends side by side, overlapping about 8 mm and pointing opposite ways. Nothing sticks out sideways, so each tube slides straight over its joint. That's why the tubes go on first.

</div>

## <a id="step-9"></a>Step 9 - The + splice, red (on the bench)

*Phase 2 of 6: On the bench*

![Step 9](images/wiring/splice_plus.png)

![Step 9](images/wiring/splice_steps.png)

**You need:**

- the switch with its + run (step 6)
- the Mini560 with its leads (step 7)
- the battery-sense harness (step 8)
- red 18 AWG wire: one 7 cm lead and one 21 cm lead
- 1 piece of adhesive-lined (dual-wall) heat shrink, 3:1, 9.5 mm (3/8 in), 30 mm long
- heat gun, soldering iron of 60 W or more with a chisel tip
- masking tape and a pen

**Do this:**

1. **New leads:** cut red 18 AWG to 7 cm (rear motor driver) and 21 cm (front motor driver). Flag each at one end: **R VB+** and **F VB+**.
2. Gather the five leads in the first picture: the + run from the switch, the two new leads (flagged ends away from you), the Mini560's IN+ lead and the battery-sense harness's red wire. Lay their ends side by side, pointing the same way, and trim them level.
3. Slide the 30 mm heat-shrink tube over all five, well back from the ends.
4. Strip 10-12 mm off each end and twist them all together.
5. Solder: heat the twist, not the solder, until the solder runs right through to the middle. Clip off any sharp strands.
6. Slide the tube over the joint so it covers 10 mm of insulation and sticks out 5 mm past the tip. Shrink it with the heat gun, from the joint back over the wires. While it's still hot, pinch the overhang flat with pliers: the glue seals the end.
7. Leave the flagged ends free: they go into the motor drivers' terminals in step 14.

**Notes:**

- **The lengths** run from the splice's tip, where it lies in the car (behind the rear motor driver's terminals), to each lead's far end, with 2 cm spare. Too long is fine: the spare loops in the bundle. Too short isn't, so measure twice. The picture isn't to scale.
- The splice is made once, with all its leads, so everything that joins it is ready first.
- A *pigtail splice*, with every lead coming in from the same side, is the only kind a tube can cover: a branch off the middle of a wire can't be sleeved.
- Use a heat gun, not a lighter. Adhesive-lined tube seals the joint and grips the wires.

## <a id="step-10"></a>Step 10 - The − splice, black (on the bench)

*Phase 2 of 6: On the bench*

![Step 10](images/wiring/splice_minus.png)

**You need:**

- the XT60 pigtail's black lead (step 6)
- the Mini560's IN- lead (step 7)
- black 18 AWG wire: one 7 cm lead and one 23 cm lead
- 1 piece of adhesive-lined heat shrink, 3:1, 9.5 mm, 30 mm long
- heat gun, soldering iron, masking tape and a pen

**Do this:**

1. **New leads:** cut black 18 AWG to 7 cm (rear motor driver) and 23 cm (front motor driver). Flag each at one end: **R VB-** and **F VB-**.
2. Check the XT60 pigtail's black lead is at least 14 cm. If it's shorter, extend it with black 18 AWG: lap joint, soldered, heat shrink over it.
3. Gather the four leads in the picture: the pigtail's black lead, the two new leads (flagged ends away from you) and the Mini560's IN- lead.
4. Make the splice exactly as the + splice (step 9): tube on, strip, twist, solder, shrink, pinch the end shut.
5. Leave the flagged ends free: they go into the motor drivers' terminals in step 14.

**Notes:**

- Same rules as the + splice: lengths from the splice's tip with 2 cm spare; the picture isn't to scale.

## <a id="step-11"></a>Step 11 - Front encoder GND splice (on the bench)

*Phase 2 of 6: On the bench*

![Step 11](images/wiring/splice_gnd_front.png)

**You need:**

- 4x 6-pin encoder cables
- 2 female-female Dupont jumpers, 20 cm (three of their halves are used, in this step and the next two)
- female Dupont sockets, only if your cable ends are bare or in a 6-pin housing
- heat shrink, 3-4 mm, soldering iron, heat gun
- masking tape and a pen

**Do this:**

1. Flag each cable by its plug with the motor it'll go on: **FL**, **FR**, **RL**, **RR** (front left, front right, rear left, rear right). The cables are all alike, so the flag decides it.
2. Check each front cable's yellow and green wires reach at least 26 cm from the plug. If they're shorter, extend each wire with a male-female jumper.
3. If the cable ends are bare or in a housing, solder or crimp a female Dupont socket onto each yellow and green wire.
4. Cut both jumpers in half. Strip 5 mm off three of the cut ends; keep the fourth half spare.
5. Cut the black wires of FL and FR to the lengths in the picture, measured from the plug (27 and 28 cm).
6. Splice them to a half-jumper the same way as the power splices (step 9), just smaller: ends side by side, all pointing the same way, twist, solder, heat shrink over the tip.
7. Flag the jumper **GND 13**.

**Notes:**

- The encoder splices sit where the harness reaches the Pico, in the rear right corner. That's why the front motors' wires are cut much longer than the rear ones. The picture isn't to scale.
- The jumper plugs onto the Pico in step 18.

## <a id="step-12"></a>Step 12 - Rear encoder GND splice (on the bench)

*Phase 2 of 6: On the bench*

![Step 12](images/wiring/splice_gnd_rear.png)

**You need:**

- the flagged encoder cables and the half-jumpers (step 11)
- heat shrink, 3-4 mm, soldering iron, heat gun, masking tape and a pen

**Do this:**

1. Cut the black wires of RL and RR to 12 and 13 cm, measured from the plug.
2. Splice them to a half-jumper, as in step 11.
3. Flag the jumper **GND 38**.

**Notes:**

- The jumper plugs onto the Pico in step 18.

## <a id="step-13"></a>Step 13 - Encoder 3V3 splice (on the bench)

*Phase 2 of 6: On the bench*

![Step 13](images/wiring/splice_3v3.png)

**You need:**

- the flagged encoder cables and the last stripped half-jumper (step 11)
- heat shrink, 3-4 mm, soldering iron, heat gun, masking tape and a pen

**Do this:**

1. Cut all four blue wires: FL 27, FR 29, RL 13, RR 14 cm, measured from the plug.
2. Splice the four to a half-jumper, as in step 11.
3. Flag the jumper **3V3 36**.

**Notes:**

- From now on the four cables are joined into one loom: they go onto the motor drivers next, and onto the motors themselves in step 17.
- The jumper plugs onto the Pico in step 18.

## <a id="step-14"></a>Step 14 - Wire the motor drivers, then test the power (on the bench)

*Phase 2 of 6: On the bench*

![Step 14 wiring](images/wiring/drivers.png)

> [!WARNING]
> **VB+ is + and VB- is -.** Swapped, they destroy an MDD3A. Go by the labels printed on each board.

> [!WARNING]
> **Leave each MDD3A's 5VO pin empty.** It's a 5 V output and the Pico doesn't need it.

> [!WARNING]
> **This is the first time the LiPo is plugged in.** If anything gets hot, a LED stays dark or a reading is wrong, switch off, unplug it and find out why before going on.

**You need:**

- 2x Cytron MDD3A
- the power loom: switch, splices, Mini560 and battery-sense harness (steps 9-10)
- the four flagged encoder cables, spliced (steps 11-13)
- 10 female-female Dupont jumpers, 30 cm (20 cm ones don't reach)
- small flat screwdriver, masking tape and a pen
- 3S LiPo, multimeter

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | switch, other lug | + splice | red 18 AWG |
| 2 | XT60 pigtail - (black) | - splice | the pigtail's own lead |
| 3 | + splice | rear MDD3A VB+ | red 18 AWG |
| 4 | - splice | rear MDD3A VB- | black 18 AWG |
| 5 | + splice | front MDD3A VB+ | red 18 AWG |
| 6 | - splice | front MDD3A VB- | black 18 AWG |
| 7 | + splice | Mini560 IN+ | red 18 AWG |
| 8 | - splice | Mini560 IN- (may be marked GND) | black 18 AWG |
| 9 | front left motor, red (M+) | front MDD3A M2A | in the motor's cable |
| 10 | front left motor, white (M-) | front MDD3A M2B | in the motor's cable |
| 11 | front right motor, red (M+) | front MDD3A M1B | in the motor's cable |
| 12 | front right motor, white (M-) | front MDD3A M1A | in the motor's cable |
| 13 | rear left motor, red (M+) | rear MDD3A M1B | in the motor's cable |
| 14 | rear left motor, white (M-) | rear MDD3A M1A | in the motor's cable |
| 15 | rear right motor, red (M+) | rear MDD3A M2A | in the motor's cable |
| 16 | rear right motor, white (M-) | rear MDD3A M2B | in the motor's cable |
| 17 | + splice | battery-sense harness: the red wire to the 47k | red wire, 22-24 AWG |

**Do this:**

1. Strip 6 mm off each driver lead's free end and twist the strands (don't tin them).
2. Screw the R VB+ and R VB- leads into the rear MDD3A's VB+ and VB- terminals, and the F leads into the front one's. Tug each one.
3. Find each cable's two motor leads: the outer pins of its plug, usually red (M+) and white (M-). Check against the pin labels on your motor's encoder board.
4. Screw each motor lead into its driver terminal as in the table: FL and FR to the front MDD3A, RL and RR to the rear one. Tug each one.
5. Plug five jumpers onto each MDD3A's input header: M1A, M1B, GND, M2A, M2B. Flag each jumper's free end with the Pico pin it goes to: front **21, 22, 23, 24, 11**, rear **6, 7, 8, 9, 10**, in that order.
6. **Test:** lay everything on a dry, non-metal surface with no bare end touching another: keep the Mini560's two output sockets apart. Plug the LiPo into the pigtail and switch on. Both MDD3A power LEDs light.
7. **Test:** measure across the Mini560's two output sockets, red + and black -: 5.0-5.1 V.
8. Switch off and unplug the LiPo.

**Notes:**

- The terminals are wired now because in the car they face the motors about 8 mm away: there's room for a screwdriver from above, but not to feed a wire in from the side.
- Which motor lead goes to A or B doesn't matter: `drive.py --test` works out each wheel's direction later.
- Sellers' wire colours vary, so go by the motor's labels.
- The drivers, the switch, the Mini560 and the four cables are now one loom. Carry it as one.

<div class="wiresheet">

<div class="wire">

### Step 14, wire 1 of 10: The + run: switch to the + splice, then both drivers, the Mini560 and the 47k

![Step 14, wire 1](images/wires/02_plus_run.png)

1. Switch, second lug: the + run: already done in step 6
2. The + splice: all five leads soldered together: already done in step 9
3. Rear MDD3A, VB+ terminal: **make it now**
4. Front MDD3A, VB+ terminal: **make it now**
5. Mini560, IN+ pad: already done in step 7
6. 47k resistor, in the battery-sense harness: already done in step 8

</div>

<div class="wire">

### Step 14, wire 2 of 10: Battery -: XT60 to the - splice, then both drivers and the Mini560

![Step 14, wire 2](images/wires/03_minus_run.png)

1. XT60: the battery plugs into the pigtail: comes later, in step 29
2. The - splice: all four leads soldered together: already done in step 10
3. Rear MDD3A, VB- terminal: **make it now**
4. Front MDD3A, VB- terminal: **make it now**
5. Mini560, IN- pad (may be marked GND): already done in step 7

</div>

<div class="wire">

### Step 14, wire 3 of 10: Motor lead: front left motor, red (M+)

![Step 14, wire 3](images/wires/04_lead_FL_Mplus.png)

1. Front left motor: its cable's plug in the encoder socket: comes later, in step 17
2. Front MDD3A, M2A terminal: **make it now**

</div>

<div class="wire">

### Step 14, wire 4 of 10: Motor lead: front left motor, white (M-)

![Step 14, wire 4](images/wires/05_lead_FL_Mminus.png)

1. Front left motor: its cable's plug in the encoder socket: comes later, in step 17
2. Front MDD3A, M2B terminal: **make it now**

</div>

</div>

<div class="wiresheet">

<div class="wire">

### Step 14, wire 5 of 10: Motor lead: front right motor, red (M+)

![Step 14, wire 5](images/wires/06_lead_FR_Mplus.png)

1. Front right motor: its cable's plug in the encoder socket: comes later, in step 17
2. Front MDD3A, M1B terminal: **make it now**

</div>

<div class="wire">

### Step 14, wire 6 of 10: Motor lead: front right motor, white (M-)

![Step 14, wire 6](images/wires/07_lead_FR_Mminus.png)

1. Front right motor: its cable's plug in the encoder socket: comes later, in step 17
2. Front MDD3A, M1A terminal: **make it now**

</div>

<div class="wire">

### Step 14, wire 7 of 10: Motor lead: rear left motor, red (M+)

![Step 14, wire 7](images/wires/08_lead_RL_Mplus.png)

1. Rear left motor: its cable's plug in the encoder socket: comes later, in step 17
2. Rear MDD3A, M1B terminal: **make it now**

</div>

<div class="wire">

### Step 14, wire 8 of 10: Motor lead: rear left motor, white (M-)

![Step 14, wire 8](images/wires/09_lead_RL_Mminus.png)

1. Rear left motor: its cable's plug in the encoder socket: comes later, in step 17
2. Rear MDD3A, M1A terminal: **make it now**

</div>

</div>

<div class="wiresheet">

<div class="wire">

### Step 14, wire 9 of 10: Motor lead: rear right motor, red (M+)

![Step 14, wire 9](images/wires/10_lead_RR_Mplus.png)

1. Rear right motor: its cable's plug in the encoder socket: comes later, in step 17
2. Rear MDD3A, M2A terminal: **make it now**

</div>

<div class="wire">

### Step 14, wire 10 of 10: Motor lead: rear right motor, white (M-)

![Step 14, wire 10](images/wires/11_lead_RR_Mminus.png)

1. Rear right motor: its cable's plug in the encoder socket: comes later, in step 17
2. Rear MDD3A, M2B terminal: **make it now**

</div>

</div>

## <a id="step-15"></a>Step 15 - Mount the switch

*Phase 3 of 6: Into the base*

![Step 15](images/assembly/switch.png)

**You need:**

- the loom, with the switch on it (steps 6-14)
- 1 mini zip tie

**Do this:**

1. Rest the loom in the base, beside the rear panel.
2. Push the switch through the rear panel from inside, lever out.
3. Seat the tab of its washer in the small notch beside the hole.
4. Fit the nut on the outside and tighten it.
5. Zip-tie the switch's leads to post **P1**, beside the switch.

**Notes:**

- The switch goes in first because the rear-left motor hides the back of the panel once it's in.
- The tie on P1 takes any tug on the battery lead, so it never pulls on the solder lugs.

<div class="wiresheet">

<div class="wire">

### Step 15, wire 1 of 1: Battery +: battery to the switch, through the XT60 and the fuse

![Step 15, wire 1](images/wires/01_bat_plus.png)

1. XT60: the battery plugs into the pigtail: comes later, in step 29
2. Fuse holder, spliced into the pigtail's red lead: already done in step 6
3. Switch, first lug: already done in step 6

</div>

</div>

## <a id="step-16"></a>Step 16 - Motor drivers, Pico and Mini560

*Phase 3 of 6: Into the base*

![Step 16](images/assembly/drivers.png)

**You need:**

- the loom
- Raspberry Pi Pico, headers soldered on, pins up
- 8x M2.5 x 6 screws
- 4x M2 x 5 screws
- double-sided foam tape

**Do this:**

1. Lay the front driver's VB+ and VB- leads along the floor beside the left wall, from the rear driver's place to the front one's (run B in *Wire routing*).
2. Screw each MDD3A onto its four standoffs along the left wall, terminals toward its motors' places (4x M2.5 x 6 each). Keep the leads off the standoff tops.
3. Lay the + and - splices behind the rear MDD3A's terminals. They lie in the rear-left motor's way for now: you'll lift them while it goes in.
4. Lay the front cables' plug ends in the gap between the front motors' places, and the rear cables' in the rear gap. The encoder splices and their flagged jumpers go to the rear right corner, where the Pico goes.
5. Screw the Pico onto its standoffs in the rear right corner, USB end toward the middle (4x M2 x 5).
6. Stick the Mini560 into its bay behind the Pi's place with double-sided foam tape, IN end toward the battery.

**Notes:**

- Every board's place: the overhead view at the start of this guide.
- The Mini560 was tested on the bench (step 14), so it can be stuck down now.

## <a id="step-17"></a>Step 17 - Motors and their hold-down ties

*Phase 3 of 6: Into the base*

![Step 17](images/assembly/motors.png)

**You need:**

- 4x JGA25-370 encoder motors
- 8x M3 x 8 countersunk screws
- 4x zip ties, 3.6 x 150 mm

**Do this:**

1. Thread a zip tie under both little bridges in the gap of each split saddle. Leave both ends standing up, one either side of the saddle.
2. For each motor in turn: lift any wires out of its place. For the rear-left motor that's the switch's leads and the + and - splices.
3. Hold the motor just above its place and plug its flagged cable into its encoder.
4. Set it inside its side wall: boss in the shaft hole, can down in its saddle between the tie's ends. Check no wire is under the can or pinched between it and the driver's terminals.
5. Fix it with 2x M3 x 8 countersunk screws from outside the wall.
6. Wrap its tie up over the can, head on top. Pull it snug and trim the tail.
7. When all four are in, lay the wires back: the splices behind the rear MDD3A's terminals, the switch's leads over the rear-left motor, and each motor's leads up over the end of its own motor to its driver. The cables leave their plugs upward, out through the gap between each pair of motors.

**Notes:**

- The cables go up, not along the floor, because the ToF brackets and the IMU need the floor.
- The bridges hold the tie level with the bottom of the can, so it only pulls the motor down into the saddle.

## <a id="step-18"></a>Step 18 - Encoder wires to the Pico

*Phase 4 of 6: Wire the Pico*

![Step 18 wiring](images/wiring/enc_sig.png)

> [!WARNING]
> **3V3 goes on pin 36, 3V3(OUT).** Not pin 37 (3V3_EN), and not pin 39 (VSYS): that carries 5 V, which would damage the Pico's inputs through the encoders.

**You need:**

- the encoder wires and the three flagged splice jumpers (steps 11-13)

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | front left motor, yellow (A) | Pico GP1 [2] | in the motor's cable |
| 2 | front left motor, green (B) | Pico GP0 [1] | in the motor's cable |
| 3 | rear left motor, yellow (A) | Pico GP10 [14] | in the motor's cable |
| 4 | rear left motor, green (B) | Pico GP11 [15] | in the motor's cable |
| 5 | front right motor, yellow (A) | Pico GP27 [32] | in the motor's cable |
| 6 | front right motor, green (B) | Pico GP28 [34] | in the motor's cable |
| 7 | rear right motor, yellow (A) | Pico GP15 [20] | in the motor's cable |
| 8 | rear right motor, green (B) | Pico GP14 [19] | in the motor's cable |
| 9 | front left motor, black (GND) | front GND splice | in the motor's cable |
| 10 | front right motor, black (GND) | front GND splice | in the motor's cable |
| 11 | rear left motor, black (GND) | rear GND splice | in the motor's cable |
| 12 | rear right motor, black (GND) | rear GND splice | in the motor's cable |
| 13 | front GND splice | Pico GND [13] | half a female-female jumper |
| 14 | rear GND splice | Pico GND [38] | half a female-female jumper |
| 15 | rear right motor, blue (VCC) | 3V3 splice | in the motor's cable |
| 16 | rear left motor, blue (VCC) | 3V3 splice | in the motor's cable |
| 17 | front left motor, blue (VCC) | 3V3 splice | in the motor's cable |
| 18 | front right motor, blue (VCC) | 3V3 splice | in the motor's cable |
| 19 | 3V3 splice | Pico 3V3(OUT) [36] | half a female-female jumper |

**Do this:**

1. Plug each yellow (A) and green (B) wire onto its Pico pin, one wire at a time, as on the following pages.
2. Plug the **GND 13** jumper onto Pico pin 13, **GND 38** onto pin 38 and **3V3 36** onto pin 36.
3. Lay the front motors' wires loosely along the floor (run A in *Wire routing*). They go under the lips in step 26.

**Notes:**

- The Pico's pin 1 is next to the USB socket, with a square pad. Pins 1-20 run down one side and 21-40 back up the other. The numbers are printed on the underside.
- The motor drivers' GND jumpers (step 19) and the battery sense (step 20) keep their own GND pins: the drivers are at opposite sides of the car, and the battery reading is steadier on a ground that carries nothing else.

<div class="wiresheet">

<div class="wire">

### Step 18, wire 1 of 11: Encoder A: front left motor, yellow, to the Pico

![Step 18, wire 1](images/wires/12_enc_FL_A.png)

1. Front left motor: its cable's plug in the encoder socket: already done in step 17
2. Pico GP1, pin 2: **make it now**

</div>

<div class="wire">

### Step 18, wire 2 of 11: Encoder B: front left motor, green, to the Pico

![Step 18, wire 2](images/wires/13_enc_FL_B.png)

1. Front left motor: its cable's plug in the encoder socket: already done in step 17
2. Pico GP0, pin 1: **make it now**

</div>

<div class="wire">

### Step 18, wire 3 of 11: Encoder A: rear left motor, yellow, to the Pico

![Step 18, wire 3](images/wires/14_enc_RL_A.png)

1. Rear left motor: its cable's plug in the encoder socket: already done in step 17
2. Pico GP10, pin 14: **make it now**

</div>

<div class="wire">

### Step 18, wire 4 of 11: Encoder B: rear left motor, green, to the Pico

![Step 18, wire 4](images/wires/15_enc_RL_B.png)

1. Rear left motor: its cable's plug in the encoder socket: already done in step 17
2. Pico GP11, pin 15: **make it now**

</div>

</div>

<div class="wiresheet">

<div class="wire">

### Step 18, wire 5 of 11: Encoder A: front right motor, yellow, to the Pico

![Step 18, wire 5](images/wires/16_enc_FR_A.png)

1. Front right motor: its cable's plug in the encoder socket: already done in step 17
2. Pico GP27, pin 32: **make it now**

</div>

<div class="wire">

### Step 18, wire 6 of 11: Encoder B: front right motor, green, to the Pico

![Step 18, wire 6](images/wires/17_enc_FR_B.png)

1. Front right motor: its cable's plug in the encoder socket: already done in step 17
2. Pico GP28, pin 34: **make it now**

</div>

<div class="wire">

### Step 18, wire 7 of 11: Encoder A: rear right motor, yellow, to the Pico

![Step 18, wire 7](images/wires/18_enc_RR_A.png)

1. Rear right motor: its cable's plug in the encoder socket: already done in step 17
2. Pico GP15, pin 20: **make it now**

</div>

<div class="wire">

### Step 18, wire 8 of 11: Encoder B: rear right motor, green, to the Pico

![Step 18, wire 8](images/wires/19_enc_RR_B.png)

1. Rear right motor: its cable's plug in the encoder socket: already done in step 17
2. Pico GP14, pin 19: **make it now**

</div>

</div>

<div class="wiresheet">

<div class="wire">

### Step 18, wire 9 of 11: Encoder GND: the front motors, spliced, to Pico GND pin 13

![Step 18, wire 9](images/wires/20_gnd_front.png)

1. Front left motor's plug (black wire): already done in step 17
2. Front right motor's plug (black wire): already done in step 17
3. Front GND splice, onto half a jumper: already done in step 11
4. Pico GND, pin 13: **make it now**

</div>

<div class="wire">

### Step 18, wire 10 of 11: Encoder GND: the rear motors, spliced, to Pico GND pin 38

![Step 18, wire 10](images/wires/21_gnd_rear.png)

1. Rear left motor's plug (black wire): already done in step 17
2. Rear right motor's plug (black wire): already done in step 17
3. Rear GND splice, onto half a jumper: already done in step 12
4. Pico GND, pin 38: **make it now**

</div>

<div class="wire">

### Step 18, wire 11 of 11: Encoder VCC: all four motors, spliced, to Pico 3V3(OUT) pin 36

![Step 18, wire 11](images/wires/22_vcc.png)

1. Front left motor's plug (blue wire): already done in step 17
2. Front right motor's plug (blue wire): already done in step 17
3. Rear left motor's plug (blue wire): already done in step 17
4. Rear right motor's plug (blue wire): already done in step 17
5. 3V3 splice, onto half a jumper: already done in step 13
6. Pico 3V3(OUT), pin 36: **make it now**

</div>

</div>

## <a id="step-19"></a>Step 19 - Pico to the motor drivers

*Phase 4 of 6: Wire the Pico*

![Step 19 wiring](images/wiring/control.png)

**You need:**

- the ten flagged jumpers on the drivers' headers (step 14)

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | Pico GP16 [21] | front MDD3A header M1A | female-female jumper, **30 cm (route needs 28 cm)** |
| 2 | Pico GP17 [22] | front MDD3A header M1B | female-female jumper, **30 cm (route needs 28 cm)** |
| 3 | Pico GND [23] | front MDD3A header GND | female-female jumper, **30 cm (route needs 28 cm)** |
| 4 | Pico GP18 [24] | front MDD3A header M2A | female-female jumper, **30 cm (route needs 28 cm)** |
| 5 | Pico GP8 [11] | front MDD3A header M2B | female-female jumper, **30 cm (route needs 25 cm)** |
| 6 | Pico GP4 [6] | rear MDD3A header M1A | female-female jumper, **30 cm (route needs 23 cm)** |
| 7 | Pico GP5 [7] | rear MDD3A header M1B | female-female jumper, **30 cm (route needs 23 cm)** |
| 8 | Pico GND [8] | rear MDD3A header GND | female-female jumper, **30 cm (route needs 23 cm)** |
| 9 | Pico GP6 [9] | rear MDD3A header M2A | female-female jumper, **30 cm (route needs 23 cm)** |
| 10 | Pico GP7 [10] | rear MDD3A header M2B | female-female jumper, **30 cm (route needs 23 cm)** |

**Do this:**

1. Plug each jumper's free end onto the Pico pin on its flag, one at a time, as on the following pages: front driver 21-24 and 11, rear driver 6-10.

**Notes:**

- The rear driver's five pins are side by side on the Pico, so its jumpers can share one 5-pin housing if you have them. The front driver's first four can share a 4-pin one.
- The front driver's M2B uses pin 11 because pin 25 on our Pico gave no signal, even with a new jumper. Pin 25 stays empty.

<div class="wiresheet">

<div class="wire">

### Step 19, wire 1 of 10: Driver control: Pico GP16 to the front MDD3A's M1A

![Step 19, wire 1](images/wires/23_ctl_F_M1A.png)

**Length:** a 30 cm female-female jumper; the route needs 28 cm

1. Pico GP16, pin 21: **make it now**
2. Front MDD3A input header, M1A: already done in step 14

</div>

<div class="wire">

### Step 19, wire 2 of 10: Driver control: Pico GP17 to the front MDD3A's M1B

![Step 19, wire 2](images/wires/24_ctl_F_M1B.png)

**Length:** a 30 cm female-female jumper; the route needs 28 cm

1. Pico GP17, pin 22: **make it now**
2. Front MDD3A input header, M1B: already done in step 14

</div>

<div class="wire">

### Step 19, wire 3 of 10: Driver control: Pico GND to the front MDD3A's GND

![Step 19, wire 3](images/wires/25_ctl_F_GND.png)

**Length:** a 30 cm female-female jumper; the route needs 28 cm

1. Pico GND, pin 23: **make it now**
2. Front MDD3A input header, GND: already done in step 14

</div>

<div class="wire">

### Step 19, wire 4 of 10: Driver control: Pico GP18 to the front MDD3A's M2A

![Step 19, wire 4](images/wires/26_ctl_F_M2A.png)

**Length:** a 30 cm female-female jumper; the route needs 28 cm

1. Pico GP18, pin 24: **make it now**
2. Front MDD3A input header, M2A: already done in step 14

</div>

</div>

<div class="wiresheet">

<div class="wire">

### Step 19, wire 5 of 10: Driver control: Pico GP8 to the front MDD3A's M2B

![Step 19, wire 5](images/wires/27_ctl_F_M2B.png)

**Length:** a 30 cm female-female jumper; the route needs 25 cm

1. Pico GP8, pin 11: **make it now**
2. Front MDD3A input header, M2B: already done in step 14

</div>

<div class="wire">

### Step 19, wire 6 of 10: Driver control: Pico GP4 to the rear MDD3A's M1A

![Step 19, wire 6](images/wires/28_ctl_R_M1A.png)

**Length:** a 30 cm female-female jumper; the route needs 23 cm

1. Pico GP4, pin 6: **make it now**
2. Rear MDD3A input header, M1A: already done in step 14

</div>

<div class="wire">

### Step 19, wire 7 of 10: Driver control: Pico GP5 to the rear MDD3A's M1B

![Step 19, wire 7](images/wires/29_ctl_R_M1B.png)

**Length:** a 30 cm female-female jumper; the route needs 23 cm

1. Pico GP5, pin 7: **make it now**
2. Rear MDD3A input header, M1B: already done in step 14

</div>

<div class="wire">

### Step 19, wire 8 of 10: Driver control: Pico GND to the rear MDD3A's GND

![Step 19, wire 8](images/wires/30_ctl_R_GND.png)

**Length:** a 30 cm female-female jumper; the route needs 23 cm

1. Pico GND, pin 8: **make it now**
2. Rear MDD3A input header, GND: already done in step 14

</div>

</div>

<div class="wiresheet">

<div class="wire">

### Step 19, wire 9 of 10: Driver control: Pico GP6 to the rear MDD3A's M2A

![Step 19, wire 9](images/wires/31_ctl_R_M2A.png)

**Length:** a 30 cm female-female jumper; the route needs 23 cm

1. Pico GP6, pin 9: **make it now**
2. Rear MDD3A input header, M2A: already done in step 14

</div>

<div class="wire">

### Step 19, wire 10 of 10: Driver control: Pico GP7 to the rear MDD3A's M2B

![Step 19, wire 10](images/wires/32_ctl_R_M2B.png)

**Length:** a 30 cm female-female jumper; the route needs 23 cm

1. Pico GP7, pin 10: **make it now**
2. Rear MDD3A input header, M2B: already done in step 14

</div>

</div>

## <a id="step-20"></a>Step 20 - Battery sense to the Pico

*Phase 4 of 6: Wire the Pico*

![Step 20 wiring](images/wiring/divider.png)

**You need:**

- the battery-sense harness's two leads (step 8)
- 3S LiPo, multimeter

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | junction (47k + 10k + GP26 lead) | Pico GP26 [31] | GP26 lead (half a jumper) |
| 2 | junction, through the 10k | Pico GND [28] | 10k leg + GND lead (half a jumper) |

**Do this:**

1. Plug the GND lead onto Pico pin 28 (GND). Leave the GP26 lead unplugged.
2. **Test:** stand the LiPo in its place, plug it in and switch on. Meter black probe on the MDD3A's VB- terminal, red probe into the GP26 lead's socket: 1.7-2.2 V. **Above 3.3 V, stop**: the resistors are swapped or wrong.
3. Switch off and unplug the LiPo.
4. Plug the GP26 lead onto Pico pin 31 (GP26).

**Notes:**

- The test works now, not earlier, because the drivers' GND jumpers (step 19) join the Pico's GND to the battery's -. Before that, the 10k's end floats and the meter would read nearly the whole battery voltage.
- The + splice is after the switch, so switching off stops the resistors' 0.2 mA drain too.
- Once the Pi and Pico are set up, `python3 drive.py --sensors` prints the battery voltage. It should match your meter across the battery within about 0.1 V.

<div class="wiresheet">

<div class="wire">

### Step 20, wire 1 of 1: Battery sense: the 47k / 10k harness to the Pico

![Step 20, wire 1](images/wires/33_divider.png)

1. The + splice: the harness's red wire: already done in step 9
2. 47k resistor: already done in step 8
3. Junction: 47k, 10k and the GP26 lead: already done in step 8
4. Pico GP26, pin 31 (the GP26 lead): **make it now**
5. Pico GND, pin 28 (through the 10k): **make it now**

</div>

</div>

## <a id="step-21"></a>Step 21 - Pi 4 and sensors

*Phase 5 of 6: Pi and sensors*

![Step 21](images/assembly/pi_sensors.png)

**You need:**

- the battery's 2 zip ties, 3.6 x 300 mm
- Raspberry Pi 4, with its card in (set up in step 1)
- Adafruit MPU-6050
- 2x Adafruit VL53L1X
- 2 thin wires, each with a female Dupont socket on one end
- 16x M2.5 x 6 screws

**Do this:**

1. Thread the battery's ties while the Pi is still out: push the tail of each under its bridge on the Pi side of the battery's place, from the battery's side outward. Pull it through until about 9 cm is left on the head side, and lay both ends aside.
2. Check the microSD card is pushed fully into its slot.
3. Solder a wire to each VL53L1X's XSHUT pad: 27 cm for the rear one, 20 cm for the front one. Crimp or solder a female Dupont socket on each far end. Easiest: cut a 30 cm jumper to length and solder its cut end to the pad.
4. Label the two wires front and rear.
5. Screw the Pi onto its four standoffs, USB and Ethernet to the rear.
6. Screw the MPU-6050 down flat at the front right.
7. Screw each VL53L1X onto its bracket, front centre and rear, sensor facing out.

**Notes:**

- The battery's Pi-side bridges end 2 mm from the Pi's edge: too close to thread a tie once the Pi is in.
- **Check the card now, because you can't later.** Its end of the Pi faces the front-right motor's saddle, about 4 mm away, too close to pull the card out. You won't need to: everything after this is done over Wi-Fi with SSH. To reflash it, unplug the Pi's leads and unscrew the Pi.
- The XSHUT wires are soldered before the boards go on their brackets, while the pads are easy to reach. They plug onto the Pi in step 23.

## <a id="step-22"></a>Step 22 - Sensor cables

*Phase 5 of 6: Pi and sensors*

![Step 22 wiring](images/wiring/sensors.png)

**You need:**

- STEMMA QT cable to female sockets, 150 mm
- STEMMA QT cable, 100 mm
- STEMMA QT cable, 400-500 mm

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | Pi pins 1, 3, 5, 9 | IMU STEMMA QT socket | 150 mm STEMMA QT to female sockets cable: red 3V3 on pin 1, blue SDA 3, yellow SCL 5, black GND 9 |
| 2 | IMU, other STEMMA QT socket | front ToF STEMMA QT socket | 100 mm STEMMA QT cable |
| 3 | front ToF, other STEMMA QT socket | rear ToF STEMMA QT socket | 400-500 mm STEMMA QT cable |

**Do this:**

1. Plug the 150 mm cable's sockets onto the Pi's header: red on pin 1 (3V3), blue on pin 3 (SDA), yellow on pin 5 (SCL), black on pin 9 (GND). Check your cable's colours.
2. Plug its other end into the IMU.
3. Plug the 100 mm cable from the IMU to the front ToF.
4. Plug the 400-500 mm cable from the front ToF to the rear ToF.
5. Coil any slack.

**Notes:**

- Each board has two identical STEMMA QT sockets; either one works.

<div class="wiresheet">

<div class="wire">

### Step 22, wire 1 of 4: STEMMA QT V+: Pi pin 1 to the IMU, the front ToF and the rear ToF

![Step 22, wire 1](images/wires/36_qt_Vplus.png)

1. Pi pin 1: the 150 mm cable's socket: **make it now**
2. IMU, first STEMMA QT socket: **make it now**
3. IMU, second socket: the 100 mm cable: **make it now**
4. Front ToF, first socket: **make it now**
5. Front ToF, second socket: the long cable: **make it now**
6. Rear ToF socket: **make it now**

</div>

<div class="wire">

### Step 22, wire 2 of 4: STEMMA QT SDA: Pi pin 3 to the IMU, the front ToF and the rear ToF

![Step 22, wire 2](images/wires/37_qt_SDA.png)

1. Pi pin 3: the 150 mm cable's socket: **make it now**
2. IMU, first STEMMA QT socket: **make it now**
3. IMU, second socket: the 100 mm cable: **make it now**
4. Front ToF, first socket: **make it now**
5. Front ToF, second socket: the long cable: **make it now**
6. Rear ToF socket: **make it now**

</div>

<div class="wire">

### Step 22, wire 3 of 4: STEMMA QT SCL: Pi pin 5 to the IMU, the front ToF and the rear ToF

![Step 22, wire 3](images/wires/38_qt_SCL.png)

1. Pi pin 5: the 150 mm cable's socket: **make it now**
2. IMU, first STEMMA QT socket: **make it now**
3. IMU, second socket: the 100 mm cable: **make it now**
4. Front ToF, first socket: **make it now**
5. Front ToF, second socket: the long cable: **make it now**
6. Rear ToF socket: **make it now**

</div>

<div class="wire">

### Step 22, wire 4 of 4: STEMMA QT GND: Pi pin 9 to the IMU, the front ToF and the rear ToF

![Step 22, wire 4](images/wires/39_qt_GND.png)

1. Pi pin 9: the 150 mm cable's socket: **make it now**
2. IMU, first STEMMA QT socket: **make it now**
3. IMU, second socket: the 100 mm cable: **make it now**
4. Front ToF, first socket: **make it now**
5. Front ToF, second socket: the long cable: **make it now**
6. Rear ToF socket: **make it now**

</div>

</div>

## <a id="step-23"></a>Step 23 - ToF XSHUT wires to the Pi

*Phase 5 of 6: Pi and sensors*

![Step 23 wiring](images/wiring/xshut.png)

**You need:**

- the two XSHUT wires from step 21

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | rear ToF XSHUT pad | Pi pin 16 (GPIO23) | wire soldered to the pad, female Dupont end, **27 cm** |
| 2 | front ToF XSHUT pad | Pi pin 18 (GPIO24) | wire soldered to the pad, female Dupont end, **20 cm** |

**Do this:**

1. Plug the rear ToF's wire onto Pi pin 16 (GPIO23).
2. Plug the front ToF's wire onto Pi pin 18 (GPIO24).

**Notes:**

- `drive.py` uses these to give the two identical sensors different addresses at start-up, so they mustn't be swapped.

<div class="wiresheet">

<div class="wire">

### Step 23, wire 1 of 2: ToF XSHUT: rear ToF to Pi pin 16 (GPIO23)

![Step 23, wire 1](images/wires/40_xshut_rear.png)

**Length:** 27 cm, cut when it was soldered to the pad

1. Rear ToF, XSHUT pad (soldered): already done in step 21
2. Pi pin 16 (GPIO23): **make it now**

</div>

<div class="wire">

### Step 23, wire 2 of 2: ToF XSHUT: front ToF to Pi pin 18 (GPIO24)

![Step 23, wire 2](images/wires/41_xshut_front.png)

**Length:** 20 cm, cut when it was soldered to the pad

1. Front ToF, XSHUT pad (soldered): already done in step 21
2. Pi pin 18 (GPIO24): **make it now**

</div>

</div>

<div class="tight">

## <a id="step-24"></a>Step 24 - Pi power from the Mini560

*Phase 5 of 6: Pi and sensors*

![Step 24 wiring](images/wiring/pi_power.png)

> [!WARNING]
> **Measure before plugging in.** Pins 4 and 6 skip the Pi's own protection: 12 V or swapped leads destroy it.

> [!WARNING]
> **Never plug the USB-C supply into the Pi once these leads are on and the switch is on.**

**You need:**

- the Mini560's output leads from step 7
- multimeter

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | Mini560 OUT+ | Pi pin 4 (5V) | red 20 AWG, female Dupont end |
| 2 | Mini560 OUT- (may be marked GND) | Pi pin 6 (GND) | black 20 AWG, female Dupont end |

**Do this:**

1. **Test:** plug in the LiPo and switch on. Measure the two sockets, red + and black -: 5.0-5.1 V.
2. Switch off and unplug the LiPo.
3. Plug red onto Pi pin 4 (5V).
4. Plug black onto Pi pin 6 (GND).

**Notes:**

- Pin 1 (boxed in the enlarged header) is at the end of the header away from the USB ports, on the inner row. Even pins are on the outer row, along the board's edge: pin 4 is the second pin along that row and pin 6 the third.

</div>

<div class="wiresheet">

<div class="wire">

### Step 24, wire 1 of 2: Pi power: Mini560 OUT+ to Pi pin 4 (5V)

![Step 24, wire 1](images/wires/34_pipower_4.png)

1. Mini560, OUT+ pad (its lead and Dupont end): already done in step 7
2. Pi pin 4 (5V): **make it now**

</div>

<div class="wire">

### Step 24, wire 2 of 2: Pi power: Mini560 OUT- to Pi pin 6 (GND)

![Step 24, wire 2](images/wires/35_pipower_6.png)

1. Mini560, OUT- pad (its lead and Dupont end): already done in step 7
2. Pi pin 6 (GND): **make it now**

</div>

</div>

## <a id="step-25"></a>Step 25 - Pico USB

*Phase 5 of 6: Pi and sensors*

![Step 25 wiring](images/wiring/usb.png)

**You need:**

- right-angle micro-USB cable

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | Pico micro-USB | Pi USB port (the pair nearest the middle of the car) | right-angle USB cable |

**Do this:**

1. Plug the cable into the Pico.
2. Plug its other end into the Pi's USB pair nearest the middle of the car.

**Notes:**

- The cable powers the Pico and carries its data.

<div class="wiresheet">

<div class="wire">

### Step 25, wire 1 of 1: USB: the Pico to the Pi

![Step 25, wire 1](images/wires/42_usb_pico.png)

1. Pico micro-USB (right-angle plug): **make it now**
2. Pi USB port, the pair nearest the middle: **make it now**

</div>

</div>

## <a id="step-26"></a>Step 26 - Battery

*Phase 6 of 6: Finish*

![Step 26](images/assembly/battery.png)

**You need:**

- 3S LiPo
- its two zip ties, already through their bridges on the Pi side (step 21)
- 3 mini zip ties
- side cutters

**Do this:**

1. If the LiPo is sitting in place from the tests, unplug it and lift it out.
2. Press the main harness (run A) under the four lips along the floor.
3. Zip-tie the bundles to posts **P2-P4** (*Wire routing* above): snug, not tight.
4. Stand the LiPo on one long edge in its place, between the two low end blocks, leads to the rear. Each battery tie's head end now comes up between the battery and its bridge, and its tail end outside the bridge.
5. Take each head end up over the battery and down the motor-driver side, against the battery.
6. Take each tail end up over the battery too, and down the motor-driver side outside the bridge there. Push it under the bridge toward the battery, then up into the head.
7. Pull both ties snug, so the battery can't rock, but don't squeeze the pack hard. Trim the tails.
8. Lay the battery's XT60 and balance lead across the top of the rear-left motor, next to the pigtail's XT60. Leave them unplugged until step 29.

**Notes:**

- The battery stands on its edge because lying flat it's too wide: there'd be no room beside it for the bridges, with the Pi on one side and the harness on the other.
- Each tie goes down the battery's side, under the bridge and back up, on both sides, and over the top twice. It never goes under the battery or through the base.
- The heads go on the side because there's no room for them on top, under the lid.
- To charge, lift the lid off and unplug the XT60 on the rear-left motor; the battery stays tied in. To take the battery out, cut the ties.

## <a id="step-27"></a>Step 27 - E-paper dashboard

*Phase 6 of 6: Finish*

![Step 27](images/assembly/display.png)

![Step 27 wiring](images/wiring/display.png)

**You need:**

- the e-paper display, flashed in step 4
- `display_tray.stl`, printed
- the printed lid (`shell.stl`), upside down on the bench
- 4x M2.5 x 6 self-tapping screws
- USB-C to USB-A cable, about 30 cm
- USB-C magnetic adapter, one that carries data as well as power

**Connections** (the numbers match the picture):

| # | From | To | Wire |
|---|---|---|---|
| 1 | dashboard USB-C (on its lower long edge) | Pi USB 3 port (blue) | USB-C to USB-A cable, about 30 cm, with a magnetic adapter at the display |

**Do this:**

1. Press the display into the tray, screen up, with its USB-C edge toward the middle of the car, away from the lid's right-hand wall.
2. Offer the tray up to the four posts under the lid, the screen going into the roof opening. The screen's face ends up flush with the lid's top.
3. Screw the tray to the posts with the four screws, from underneath.
4. Push one half of the magnetic adapter into the display's USB-C port and the other onto the cable's USB-C end, then click them together. Leave the cable's other end loose until step 30.

**Notes:**

- The screen is uncovered: nothing protects it from a knock or a finger.
- The Pico uses the USB pair nearest the middle; the dashboard goes in the blue pair.
- The cable powers the display and carries the numbers from `drive.py`.
- If the display sits loose in the clips, put thin foam tape on the tray's ring under its edges; if it won't snap in, shave the clip lips, or change `disp_glass_t` in `cad/car.scad` and reprint.
- The Pi's vents are the upright slots in the lid's right-hand wall.

<div class="wiresheet">

<div class="wire">

### Step 27, wire 1 of 1: USB: the dashboard to the Pi

![Step 27, wire 1](images/wires/43_usb_disp.png)

1. Dashboard USB-C, through the magnetic adapter: **make it now**
2. Pi USB 3 port (blue): **make it now**

</div>

</div>

## <a id="step-28"></a>Step 28 - Wheels and bumpers

*Phase 6 of 6: Finish*

![Step 28](images/assembly/wheels.png)

**You need:**

- 4x `wheel.stl`, printed
- 4x M3 nuts
- 4x M3 x 5 grub screws
- `bumper.stl` and `bumper_rear.stl`, printed
- 4x M3 x 16 screws

**Do this:**

1. Drop an M3 nut into the slot in each hub's inner face.
2. Press each wheel on, dished side in, with the bore's flat on the shaft's flat.
3. Tighten a grub screw through the hole in each tread.
4. Screw each bumper to its two corner bosses with 2x M3 x 16.

## <a id="step-29"></a>Step 29 - First power-up

*Phase 6 of 6: Finish*

> [!WARNING]
> **If anything smells hot or a board stays dark, switch off at once and unplug the LiPo.**

**You need:**

- the *Electrical diagram* near the front
- a box to stand the car on (leave the lid off until all this works)

**Do this:**

1. Check the whole car against the *Electrical diagram* and this list:
   - [ ] Every screw terminal tight; no stray strands touching a neighbour.
   - [ ] VB+ / VB- the right way round on both MDD3As; both 5VO pins empty.
   - [ ] Encoder 3V3 on Pico pin 36, GND splices on 13 and 38; nothing on pins 37, 39 or 40.
   - [ ] Pi: red on pin 4, black on pin 6, STEMMA QT on 1 / 3 / 5 / 9, XSHUT on 16 / 18.
   - [ ] Heat shrink over every solder joint; the + and - splices sealed and tied down; no bare copper anywhere.
   - [ ] Motor ties snug, heads on top of the cans.
   - [ ] Battery ties snug, heads on the motor-driver side; the XT60s on the rear-left motor.
   - [ ] Main harness under the four lips; ties snug on posts P1-P4; nothing on the wall tops or corner bosses, where the lid sits.
   - [ ] Dashboard: tray screws tight, cable plugged into the display.
2. Stand the car on the box, wheels off the ground.
3. Plug the battery's XT60 into the pigtail's and switch on.
4. **Test:** the Pi boots and the Pico's LED blinks (until `drive.py` starts).
5. Log in over Wi-Fi: `ssh <user>@charles.local`, then `cd ~/charles`.
6. **Test:** `i2cdetect -y 1` shows 29 and 68, and `ls /dev/serial/by-id` lists the Pico.
7. **Test:** `python3 drive.py --test` turns each wheel in turn and asks which way it went, then runs all four at full power.
8. It prints `MOTOR_INVERT`, `ENCODER_FLIP` and `FULL_CPS`. Open `nano drive.py`, replace those three lines in the *Tuning* section, and save.
9. Run `python3 drive.py --sensors`. Compare its voltage with a meter on the battery and set `BATT_CAL` to meter / shown.
10. Turn one wheel exactly 10 times by hand: its count should change by 10 x `COUNTS_PER_REV`. If not, set `COUNTS_PER_REV` to a tenth of the change.
11. Keep the car still while `--sensors` starts, then turn it left by hand: the heading should go up. If it goes down, set `YAW_SIGN = -1`.
12. **Test:** `python3 drive.py`, press START to arm (keep the car still for a second), and drive the wheels with the sticks. Stop with Ctrl+C.
13. Start driving at boot: `sed "s/__USER__/$USER/g" car-drive.service | sudo tee /etc/systemd/system/car-drive.service`, then `sudo systemctl enable --now car-drive`.

## <a id="step-30"></a>Step 30 - Lid

*Phase 6 of 6: Finish*

![Step 30](images/assembly/shell.png)

**You need:**

- `shell.stl`, printed
- 4x 6 x 3 mm magnets
- CA glue

**Do this:**

1. Glue a magnet into each of the lid's corner pockets, poles chosen so each pulls toward the base's magnet below it. Check each one pulls before the glue sets.
2. Plug the display cable's USB-A end into one of the Pi's blue USB 3 ports. With the lid held beside the car, click the magnetic adapter together and tuck the slack under the lid.
3. Lower the lid on: the skirts round the corner bosses locate it.

**Notes:**

- Lift the lid off at one end to charge the battery. The magnetic adapter lets the dashboard's cable come apart, so the lid comes right off with nothing to unplug.

<div class="pagebreak"></div>

## Driving with the controller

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

---

*Generated by `python3 tools/build_guide.py` (the 3D pictures by `python3 tools/render_images.py`); edit the text there, not here.*
