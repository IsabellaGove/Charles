#!/usr/bin/env python3
"""Drive the 4WD car from an 8BitDo Ultimate 2C controller.

Runs on the Raspberry Pi. The motors, encoders and battery reading hang off a
Raspberry Pi Pico on a USB cable (software/pico/main.py); the distance sensors and
IMU are on the Pi itself. Wiring is in docs/images/wiring.png. The
controller is paired with the Pi over Bluetooth Low Energy and shows
up as a normal Linux gamepad.

    python3 drive.py            drive (waits for the controller)
    python3 drive.py --list     list input devices and exit
    python3 drive.py --events   print raw controller events (check mapping)
    python3 drive.py --test     guided motor and encoder check (wheels off the ground)
    python3 drive.py --sensors  print the distance sensors, IMU, wheel counts and battery
    python3 drive.py --no-tof   run without the VL53L1X distance sensors
    python3 drive.py --no-imu   run without the MPU-6050
    python3 drive.py --no-display   don't look for the e-paper dashboard

Controls:
    START          arm / disarm (starts disarmed, motors off)
    B              stop and disarm; hold 3 s to shut the Pi down
    SELECT         change drive mode: split arcade -> tank -> triggers
    LB / RB        top speed down / up (0.5, 1.0, 1.5, 2.0 m/s)
    X              obstacle stop on / off
    A              heading hold on / off

    split arcade   left stick up/down = throttle, right stick left/right = steer
    tank           left stick = left wheels, right stick = right wheels
    triggers       RT = forward, LT = reverse, left stick = steer

Speeds are real: the Pico holds each wheel at the speed asked for, whatever
the battery voltage or the load. The front and rear VL53L1X sensors slow the
car early enough to stop short of obstacles in the direction it is moving.
The MPU-6050 keeps it on a straight line while the steering is centred
(heading hold), and disarms it after a crash or a roll-over. The controller
rumbles on arm, on warnings and on faults. If the e-paper dashboard
(software/display/) is plugged into a USB port, it shows the battery, trip and total
distance, top and average speed and any warning, updated about once a second.

Needs: python3-serial, python3-gpiozero, python3-lgpio, python3-evdev,
python3-smbus and adafruit-circuitpython-vl53l1x. See the
build guide (docs/BUILD.md).
"""
import argparse
import glob
import math
import os
import select
import signal
import sys
import time

# ---------- Pins (BCM numbers; physical header pin in brackets) ----------

# Motors, encoders and the battery divider are on the Pico (software/pico/main.py), which
# plugs into a USB port. The Pi itself has:
# I2C: SDA [3], SCL [5], 3V3 [1], GND [9] -> STEMMA QT chain: IMU, front ToF, rear ToF
PIN_XSHUT_REAR = 23   # [16] rear VL53L1X XSHUT
PIN_XSHUT_FRONT = 24  # [18] front VL53L1X XSHUT

# 5 V from the Mini560 regulator -> [4], its GND -> [6]

# ---------- Tuning ----------

WHEELS = ["front left", "rear left", "front right", "rear right"]   # Pico order
WHEEL_D = 0.066        # m, over the tread
COUNTS_PER_REV = 211   # encoder counts per wheel turn: 2 x 11 pulses x 9.6 gearbox. Check with --sensors
FULL_CPS = 1725     # counts/s at full power on 12 V with the wheels in the air; --test measures it
MOTOR_INVERT = "0101"  # FL RL FR RR: 1 = this motor runs backwards on positive power; --test finds these
ENCODER_FLIP = "0100"  # FL RL FR RR: 1 = this encoder counts backwards when its wheel rolls forward
KP = 1.5               # wheel speed loop on the Pico: power per unit of speed error...
KI = 8.0               # ...and how fast the error is integrated away, per second

DEADZONE = 0.08        # stick centre dead band
EXPO = 0.4             # 0 = linear, 1 = cubic; softens small stick moves
ACCEL = 4.0            # m/s per s, speeding up and slowing down
SPEED_LIMITS = [0.5, 1.0, 1.5, 2.0]   # m/s; 2.0 is flat out on a full battery
START_LIMIT = 1        # index into SPEED_LIMITS

STOP_CM = 15           # obstacle stop: no motion toward an obstacle closer than this
BRAKE = 2.0            # m/s per s the obstacle stop plans to brake at (the tyres manage more)
LATENCY_S = 0.15       # sensor, loop and motor delay the obstacle stop allows for
TOF_FRONT_ADDR = 0x30  # the front sensor is moved here at start-up; the rear keeps 0x29
TOF_BUDGET_MS = 33     # per reading; 33 ms is the shortest for long-distance mode
TOF_STALE_S = 0.3      # a sensor that stops reporting counts as blocked

IMU_ADDR = 0x68        # MPU-6050
YAW_SIGN = 1           # flip to -1 if --sensors shows heading falling as the car turns left
HOLD_GAIN = 0.01       # heading hold: m/s of turn per degree off course
HOLD_MAX = 0.3         # most turn heading hold may add, m/s
HOLD_SETTLE_DPS = 30   # take the heading to hold once the yaw rate drops below this
CRASH_G = 2.0          # horizontal jolt that counts as a crash
FLIP_G = 0.3           # vertical gravity below this means on the side or the roof...
FLIP_S = 0.5           # ...for this long

BATT_CELLS = 3
BATT_CAL = 1.0         # multiply the Pico's battery reading by this (compare with a meter)
BATT_LOW_V = 3.5       # per cell: warn (and rumble) every 30 s
BATT_LIMP_V = 3.4      # per cell: top speed held at the lowest limit
BATT_EMPTY_V = 3.3     # per cell: motors off after 10 s below it, Pi shuts down after 30 s
HOLD_B_S = 3           # hold B this long to shut the Pi down

DASH_PERIOD_S = 1.0    # e-paper dashboard: one stats line this often (it redraws at most once a second)
MOVING_MPS = 0.05      # faster than this counts as moving, for the average speed
ODO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".odometer")   # total distance, m
# resting LiPo volts per cell -> percent (under load it reads lower)
CELL_PCT = [(3.30, 0), (3.50, 5), (3.60, 12), (3.65, 20), (3.70, 30), (3.75, 40), (3.80, 50),
            (3.90, 65), (4.00, 78), (4.10, 90), (4.20, 100)]

LOOP_DT = 0.02         # control loop period, s
MODES = ["split arcade", "tank", "triggers"]
COUNTS_PER_M = COUNTS_PER_REV / (math.pi * WHEEL_D)


# ---------- Drive maths (pure functions, no hardware) ----------

def clamp(v, lo=-1.0, hi=1.0):
    return max(lo, min(hi, v))


def shape(v):
    """Dead band, then expo, keeping the sign."""
    if abs(v) < DEADZONE:
        return 0.0
    v = (abs(v) - DEADZONE) / (1 - DEADZONE) * (1 if v > 0 else -1)
    return (1 - EXPO) * v + EXPO * v ** 3


def mix(throttle, turn, top=1.0):
    """Arcade mix to (left, right), scaled so neither exceeds top."""
    left, right = throttle + turn, throttle - turn
    m = max(top, abs(left), abs(right)) / top
    return left / m, right / m


def sticks_to_sides(mode, ax):
    """ax: dict of normalised axes lx, ly, rx, ry (-1..1, up = +) and lt, rt (0..1)."""
    if mode == "tank":
        return shape(ax["ly"]), shape(ax["ry"])
    if mode == "triggers":
        return mix(shape(ax["rt"] - ax["lt"]), shape(ax["lx"]))
    return mix(shape(ax["ly"]), shape(ax["rx"]))


def allowed(distance_cm):
    """Top speed (m/s) that still stops STOP_CM short of an obstacle this far away (None = nothing in range)."""
    if distance_cm is None:
        return math.inf
    room = max(0.0, (distance_cm - STOP_CM) / 100)
    lag = BRAKE * LATENCY_S
    return -lag + math.sqrt(lag * lag + 2 * BRAKE * room)


def obstacle_limit(left, right, front_cm, rear_cm):
    """Cap forward speed near an obstacle ahead and reverse speed near one behind; turning still works."""
    fwd, turn = (left + right) / 2, (left - right) / 2
    if fwd > 0:
        fwd = min(fwd, allowed(front_cm))
    elif fwd < 0:
        fwd = max(fwd, -allowed(rear_cm))
    return fwd + turn, fwd - turn


def heading_hold(left, right, error_deg, top):
    """Add the turn that steers back onto the held heading (error > 0: turned left of it)."""
    fwd, turn = (left + right) / 2, (left - right) / 2
    return mix(fwd, turn + clamp(HOLD_GAIN * error_deg, -HOLD_MAX, HOLD_MAX), top)


def slew(current, target, dt):
    step = ACCEL * dt
    return current + clamp(target - current, -step, step)


def counts_per_s(mps):
    return mps * COUNTS_PER_M


# ---------- Hardware ----------

FLAG_STALL, FLAG_REVERSED = 0x01, 0x10   # << wheel index, as software/pico/main.py


def find_pico():
    ports = sorted(glob.glob("/dev/serial/by-id/usb-MicroPython*")) or sorted(glob.glob("/dev/ttyACM*"))
    if not ports:
        raise OSError("no Pico on USB (nothing in /dev/serial/by-id or /dev/ttyACM*)")
    return ports[0]


class Base:
    """The Pico on the USB cable: wheel speeds out; encoder counts, battery and faults back."""

    def __init__(self, port=None):
        import serial
        self.ser = serial.Serial(port or find_pico(), 115200, timeout=0.5)
        ident = self.handshake()
        if not ident.startswith("charles pico"):
            raise OSError(f"unexpected reply from the Pico: {ident!r} (is software/pico/main.py on it?)")
        self.counts = [0, 0, 0, 0]
        self.speeds = [0.0, 0.0, 0.0, 0.0]   # m/s per wheel
        self.volts = 0.0
        self.flags = 0
        self.ms = None
        self.configure()
        self.stop()

    def handshake(self, tries=5):
        """Resync with the Pico: drop stale bytes, then retry '?' until it identifies itself."""
        ident = ""
        for _ in range(tries):
            time.sleep(0.2)
            self.ser.reset_input_buffer()
            try:
                ident = self.ask("?")
            except OSError:
                continue
            if ident.startswith("charles pico"):
                break
        return ident

    def ask(self, line):
        self.ser.reset_input_buffer()   # a late reply to an earlier command must not pass for this one's
        self.ser.write((line + "\n").encode())
        reply = self.ser.readline().decode(errors="replace").strip()
        if not reply:
            raise OSError("the Pico stopped answering")
        return reply

    def configure(self, invert=MOTOR_INVERT, flip=ENCODER_FLIP, full_cps=FULL_CPS):
        reply = self.ask(f"C {full_cps:.0f} {KP} {KI} {invert} {flip}")
        if reply != "OK":
            raise OSError(f"the Pico refused its settings: {reply}")

    def drive(self, left, right):
        """Wheel speeds in m/s, left and right side."""
        self.update(self.ask(f"S {counts_per_s(left):.0f} {counts_per_s(right):.0f}"))

    def duty(self, duties):
        """Open-loop power per motor, -1..1, FL RL FR RR."""
        self.update(self.ask("D " + " ".join(str(round(clamp(d) * 1000)) for d in duties)))

    def stop(self):
        self.drive(0, 0)

    def update(self, reply):
        parts = reply.split()
        if len(parts) != 8 or parts[0] != "T":
            raise OSError(f"bad reply from the Pico: {reply!r}")
        ms, counts = int(parts[1]), [int(p) for p in parts[2:6]]
        if self.ms is not None and ms > self.ms:
            dt = (ms - self.ms) / 1000
            for i in range(4):
                v = (counts[i] - self.counts[i]) / COUNTS_PER_M / dt
                self.speeds[i] += 0.3 * (v - self.speeds[i])
        self.ms, self.counts = ms, counts
        self.volts = int(parts[6]) / 1000 * BATT_CAL
        self.flags = int(parts[7])

    def distance(self):
        """Distance driven since the Pico started, m (average of the four wheels)."""
        return sum(self.counts) / 4 / COUNTS_PER_M

    def speed(self):
        return sum(self.speeds) / 4

    def close(self):
        try:
            self.stop()
        except OSError:
            pass
        self.ser.close()


def fault_messages(old, new):
    """Text for wheel faults that have just appeared."""
    out = []
    for i, name in enumerate(WHEELS):
        if new & (FLAG_STALL << i) and not old & (FLAG_STALL << i):
            out.append(f"{name} wheel stalled - power cut until you let go of the stick")
        if new & (FLAG_REVERSED << i) and not old & (FLAG_REVERSED << i):
            out.append(f"{name} encoder counts against its motor - run drive.py --test")
    return out


def i2c_bus():
    try:
        from smbus2 import SMBus
    except ImportError:
        from smbus import SMBus
    return SMBus(1)


class Tof:
    """Front and rear VL53L1X time-of-flight sensors.

    Both start at I2C address 0x29, so XSHUT holds the rear one off while the
    front one is moved to TOF_FRONT_ADDR. Pulling both low first resets them,
    so this works on every start, not only after power-up.
    """

    def __init__(self):
        import adafruit_vl53l1x
        import board
        import busio
        from gpiozero import DigitalOutputDevice
        self.xshut = [DigitalOutputDevice(p, initial_value=False) for p in (PIN_XSHUT_FRONT, PIN_XSHUT_REAR)]
        time.sleep(0.01)
        i2c = busio.I2C(board.SCL, board.SDA)
        self.sensors = []
        for xshut, addr in zip(self.xshut, (TOF_FRONT_ADDR, None)):
            xshut.on()
            time.sleep(0.01)
            s = adafruit_vl53l1x.VL53L1X(i2c)
            if addr:
                s.set_address(addr)
            s.distance_mode = 2   # long: up to ~4 m
            s.timing_budget = TOF_BUDGET_MS
            s.start_ranging()
            self.sensors.append(s)
        self.cm = [None, None]
        self.seen = [time.monotonic()] * 2

    def read(self):
        """(front, rear) in cm; None = nothing in range, 0 = sensor not reporting."""
        now = time.monotonic()
        for i, s in enumerate(self.sensors):
            try:
                if s.data_ready:
                    self.cm[i] = s.distance
                    s.clear_interrupt()
                    self.seen[i] = now
            except OSError:
                pass
        return tuple(0.0 if now - seen > TOF_STALE_S else cm for cm, seen in zip(self.cm, self.seen))

    def close(self):
        for s in self.sensors:
            try:
                s.stop_ranging()
            except OSError:
                pass
        for x in self.xshut:
            x.close()


class Imu:
    """MPU-6050, mounted flat with its X arrow pointing forward."""

    def __init__(self, bus):
        self.bus = bus
        for reg, v in [(0x6B, 0x01),    # wake, clock from the gyro
                       (0x1A, 0x03),    # 44 Hz low-pass
                       (0x1B, 0x08),    # gyro +-500 deg/s
                       (0x1C, 0x08)]:   # accel +-4 g
            bus.write_byte_data(IMU_ADDR, reg, v)
            time.sleep(0.01)
        self.bias = 0.0

    def read(self):
        """(ax, ay, az) in g and yaw rate in deg/s, left turn positive."""
        d = self.bus.read_i2c_block_data(IMU_ADDR, 0x3B, 14)
        v = [int.from_bytes(bytes(d[i:i + 2]), "big", signed=True) for i in range(0, 14, 2)]
        return v[0] / 8192, v[1] / 8192, v[2] / 8192, YAW_SIGN * v[6] / 65.5 - self.bias

    def calibrate(self, n=100):
        """Average the gyro over half a second; the car must be still."""
        total = 0.0
        for _ in range(n):
            total += self.read()[3]
            time.sleep(0.005)
        self.bias += total / n


# ---------- Controller ----------

def gamepads():
    from evdev import InputDevice, ecodes, list_devices
    pads = []
    for path in list_devices():
        dev = InputDevice(path)
        caps = dev.capabilities()
        keys = caps.get(ecodes.EV_KEY, [])
        axes = [a[0] for a in caps.get(ecodes.EV_ABS, [])]   # (code, AbsInfo) pairs
        if ecodes.BTN_SOUTH in keys and ecodes.ABS_X in axes and ecodes.ABS_Y in axes:
            pads.append(dev)
        else:
            dev.close()
    # prefer the 8BitDo if several gamepads are attached
    pads.sort(key=lambda d: "8bitdo" not in d.name.lower())
    return pads


class Pad:
    """Normalised view of an evdev gamepad.

    X-input mode (dongle, xpad driver): right stick ABS_RX/RY, triggers ABS_Z/RZ.
    Bluetooth / D-input mode (hid driver): right stick ABS_Z/RZ, triggers ABS_BRAKE/GAS.
    """

    def __init__(self, dev):
        from evdev import ecodes as e
        self.dev = dev
        caps = dev.capabilities()
        axes = {a[0] for a in caps.get(e.EV_ABS, [])}   # (code, AbsInfo) pairs
        if e.ABS_RX in axes:
            rx, ry, lt, rt = e.ABS_RX, e.ABS_RY, e.ABS_Z, e.ABS_RZ
        else:
            rx, ry, lt, rt = e.ABS_Z, e.ABS_RZ, e.ABS_BRAKE, e.ABS_GAS
        self.sticks = {e.ABS_X: "lx", e.ABS_Y: "ly", rx: "rx", ry: "ry"}
        self.triggers = {lt: "lt", rt: "rt"}
        self.info = {code: dev.absinfo(code) for code in list(self.sticks) + list(self.triggers) if code in axes}
        self.ax = dict.fromkeys(["lx", "ly", "rx", "ry", "lt", "rt"], 0.0)
        # BTN_X / BTN_Y are the codes the xpad driver sends for X and Y; if --events
        # shows them the other way round on your controller, swap them here
        self.buttons = {e.BTN_START: "start", e.BTN_SELECT: "select", e.BTN_EAST: "b", e.BTN_SOUTH: "a",
                        e.BTN_X: "x", e.BTN_Y: "y", e.BTN_TL: "lb", e.BTN_TR: "rb"}
        self.held = set()
        self.can_rumble = e.EV_FF in caps
        self.effect = None

    def read(self):
        """Apply pending events; return the names of buttons just pressed."""
        from evdev import ecodes as e
        pressed = []
        for ev in self.dev.read():
            if ev.type == e.EV_ABS and ev.code in self.info:
                info = self.info[ev.code]
                if ev.code in self.sticks:
                    mid, half = (info.max + info.min) / 2, (info.max - info.min) / 2
                    v = clamp((ev.value - mid) / half)
                    name = self.sticks[ev.code]
                    self.ax[name] = -v if name in ("ly", "ry") else v   # evdev Y is down-positive
                else:
                    self.ax[self.triggers[ev.code]] = clamp((ev.value - info.min) / (info.max - info.min), 0, 1)
            elif ev.type == e.EV_KEY and ev.code in self.buttons:
                name = self.buttons[ev.code]
                if ev.value == 1:
                    pressed.append(name)
                    self.held.add(name)
                elif ev.value == 0:
                    self.held.discard(name)
        return pressed

    def rumble(self, ms=150, strength=0xA000):
        """Buzz the controller, if it and its driver can."""
        if not self.can_rumble:
            return
        from evdev import ecodes, ff
        try:
            if self.effect is not None:
                self.dev.erase_effect(self.effect)
            effect = ff.Effect(ecodes.FF_RUMBLE, -1, 0, ff.Trigger(0, 0), ff.Replay(ms, 0),
                               ff.EffectType(ff_rumble_effect=ff.Rumble(strong_magnitude=strength,
                                                                       weak_magnitude=strength)))
            self.effect = self.dev.upload_effect(effect)
            self.dev.write(ecodes.EV_FF, self.effect, 1)
        except OSError:
            self.can_rumble = False


def wait_for_pad(base, idle=None):
    """Wait for a controller; idle() runs about once a second meanwhile (the dashboard)."""
    base.stop()
    shown = False
    while True:
        pads = gamepads()
        if pads:
            for extra in pads[1:]:
                extra.close()
            print(f"controller: {pads[0].name} ({pads[0].path})", flush=True)
            return Pad(pads[0])
        if not shown:
            print("waiting for controller... (press HOME to wake it)", flush=True)
            shown = True
        for _ in range(10):   # keep the Pico's watchdog fed while waiting
            base.stop()
            time.sleep(0.1)
        if idle:
            idle()


# ---------- Modes ----------

def list_devices_cmd():
    from evdev import InputDevice, list_devices
    for path in list_devices():
        dev = InputDevice(path)
        print(f"{dev.path:22} {dev.name}")
    found = gamepads()
    print("gamepad:", found[0].name if found else "none found")


def events_cmd():
    from evdev import categorize
    pads = gamepads()
    if not pads:
        sys.exit("no gamepad found")
    print(f"{pads[0].name}: move sticks and press buttons, Ctrl-C to stop")
    for ev in pads[0].read_loop():
        if ev.type != 0:   # skip SYN
            print(categorize(ev), ev.value)


def run_duty(base, duties, seconds, settle=0.0):
    """Hold open-loop power for settle + seconds; returns the counts moved per wheel after settling."""
    t0 = time.monotonic()
    start = None
    while time.monotonic() < t0 + settle + seconds:
        base.duty(duties)
        if start is None and time.monotonic() >= t0 + settle:
            start = list(base.counts)
        time.sleep(LOOP_DT)
    base.duty(duties)
    moved = [c - s for c, s in zip(base.counts, start)]
    base.stop()
    return moved


def test_cmd(base, answer=input):
    """Spin each wheel on its own, ask which way it went, and work out the settings."""
    print("Lift the car so the wheels are off the ground.")
    base.configure("0000", "0000")
    base.stop()
    invert, flip = "", ""
    for i, name in enumerate(WHEELS):
        answer(f"Enter -> {name.upper()} wheel turns slowly for 1.5 s ")
        moved = run_duty(base, [0.4 if k == i else 0 for k in range(4)], 1.5)[i]
        reply = ""
        while reply not in ("f", "b", "n"):
            reply = answer("Which way did it turn? f = forward (top of the tyre to the front), b = backward, "
                           "n = not at all: ").strip().lower()[:1]
        if reply == "n":
            print(f"  {name}: motor not turning - check its red/white wires at the MDD3A and the board's power.")
            invert, flip = invert + "0", flip + "0"
            continue
        backward = reply == "b"
        if abs(moved) < 20:
            print(f"  {name}: only {moved} encoder counts - check its blue/black/yellow/green wires at the Pico.")
        invert += "1" if backward else "0"
        flip += "1" if (moved < 0) != backward else "0"
        print(f"  {name}: {'backward' if backward else 'forward'}, {moved} counts")
    base.configure(invert, flip)
    answer("Enter -> all wheels forward at full power for 3 s ")
    moved = run_duty(base, [1, 1, 1, 1], 2.0, settle=1.0)
    volts = base.volts
    print("  counts per second:", [round(m / 2) for m in moved], f"at {volts:.1f} V")
    full = sum(abs(m) for m in moved) / 4 / 2.0 * 12 / max(volts, 6)
    print("\nPut these in the Tuning section of drive.py:")
    print(f'MOTOR_INVERT = "{invert}"')
    print(f'ENCODER_FLIP = "{flip}"')
    print(f"FULL_CPS = {full:.0f}")
    if any(m <= 0 for m in moved):
        print("A wheel did not count forward at full power: run --test again.")
    return invert, flip, full


def sensors_cmd(base, tof, imu):
    if imu is not None:
        print("Keep the car still...")
        imu.calibrate()
        print("Turn the car left by hand: heading should go up.")
    print("Turn a wheel by hand exactly 10 times: its count should change by 10 x COUNTS_PER_REV.")
    heading, last, next_print, shown = 0.0, time.monotonic(), 0.0, 0
    while True:
        time.sleep(LOOP_DT)
        now = time.monotonic()
        dt, last = now - last, now
        out = []
        if base is not None:
            base.stop()
            out.append(f"Battery       {base.volts:6.2f} V")
            out += [f"{name.capitalize():<12}  {c:+6d} counts" for name, c in zip(WHEELS, base.counts)]
        if tof is not None:
            front, rear = tof.read()
            out += [f"Front sensor  {fmt_cm(front)}", f"Rear sensor   {fmt_cm(rear)}"]
        if imu is not None:
            ax, ay, az, rate = imu.read()
            heading += rate * dt
            out += [f"Heading       {heading:+6.1f} deg", f"Accel (g)     {ax:+.2f} {ay:+.2f} {az:+.2f}"]
        if now >= next_print:
            next_print = now + 0.2
            if shown:
                print(f"\033[{shown}F", end="")   # back to the top of the last block
            print("".join(line + "\033[K\n" for line in out), end="", flush=True)
            shown = len(out)


def fmt_cm(cm):
    return "  -   " if cm is None else f"{cm:4.0f} cm"


class Battery:
    """Low-battery handling from the Pico's reading: warn, limp, stop, shut down."""

    def __init__(self):
        self.low_since = self.empty_since = None
        self.next_warn = 0.0
        self.empty = False

    def check(self, volts, now):
        """Returns (limp, empty, shutdown, warning text or None)."""
        cell = volts / BATT_CELLS
        warn = None
        self.empty_since = (self.empty_since or now) if cell < BATT_EMPTY_V else None
        self.empty = self.empty_since is not None and now - self.empty_since > 10
        shutdown = self.empty_since is not None and now - self.empty_since > 30
        if cell < BATT_LOW_V and now >= self.next_warn:
            self.next_warn = now + 30
            warn = f"battery low: {volts:.1f} V ({cell:.2f} V per cell) - charge it soon"
        return cell < BATT_LIMP_V, self.empty, shutdown, warn


def battery_percent(volts):
    cell = volts / BATT_CELLS
    if cell <= CELL_PCT[0][0]:
        return 0
    for (v0, p0), (v1, p1) in zip(CELL_PCT, CELL_PCT[1:]):
        if cell <= v1:
            return round(p0 + (p1 - p0) * (cell - v0) / (v1 - v0))
    return 100


def pi_temp():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return round(int(f.read()) / 1000)
    except (OSError, ValueError):
        return -1


def find_dashboard():
    """The dashboard's USB serial chip is a CH340 (USB ID 1a86), so it is never the Pico."""
    ports = sorted(glob.glob("/dev/serial/by-id/usb-1a86*"))
    return ports[0] if ports else None


class Dashboard:
    """The e-paper dashboard on USB (software/display/car_display): one line of stats every DASH_PERIOD_S.

    Optional: if it isn't plugged in, or comes unplugged, nothing else is affected.
    Writes never block the control loop.
    """

    def __init__(self, port=None, enabled=True):
        self.port, self.enabled = port, enabled
        self.ser = None
        self.next_try = self.next_send = 0.0

    def due(self, now):
        return self.enabled and now >= self.next_send

    def _open(self, now):
        if self.ser is not None or now < self.next_try:
            return self.ser is not None
        self.next_try = now + 10
        port = self.port or find_dashboard()
        if not port:
            return False
        try:
            import serial
            self.ser = serial.Serial(port, 115200, timeout=0, write_timeout=0)
        except (OSError, ImportError):
            self.ser = None
        return self.ser is not None

    def send(self, now, force=False, **fields):
        if not self.enabled or (not force and now < self.next_send):
            return
        self.next_send = now + DASH_PERIOD_S
        if not self._open(now):
            return
        line = "D " + " ".join(f"{k}={str(v).replace(' ', '_')}" for k, v in fields.items()) + "\n"
        try:
            self.ser.write(line.encode())
        except Exception:   # unplugged, or its buffer is full: drop the line, retry the port later
            self.close()

    def close(self):
        if self.ser is not None:
            try:
                self.ser.close()
            except OSError:
                pass
        self.ser = None


class Trip:
    """Distance, moving time and top speed for the dashboard; the odometer lives in ODO_FILE."""

    def __init__(self):
        self.distance = self.moving_s = self.top = 0.0
        self.last = None
        try:
            with open(ODO_FILE) as f:
                self.odo_start = float(f.read())
        except (OSError, ValueError):
            self.odo_start = 0.0
        self.saved = self.odo_start
        self.next_save = 0.0

    def update(self, base, dt, now):
        d = base.distance()
        if self.last is not None:
            self.distance += abs(d - self.last)
        self.last = d
        if abs(base.speed()) > MOVING_MPS:
            self.moving_s += dt
        self.top = max(self.top, abs(base.speed()))
        if now >= self.next_save:
            self.next_save = now + 60
            self.save()

    def avg(self):
        return self.distance / self.moving_s if self.moving_s > 1 else 0.0

    def odo(self):
        return self.odo_start + self.distance

    def save(self):
        if abs(self.odo() - self.saved) < 1:
            return
        try:
            with open(ODO_FILE, "w") as f:
                f.write(f"{self.odo():.1f}\n")
            self.saved = self.odo()
        except OSError:
            pass


def drive_cmd(base, tof, imu, dash=None):
    armed = False
    mode = 0
    limit = START_LIMIT
    guard = tof is not None
    hold_on = imu is not None
    heading, hold, tipped_since = 0.0, None, None
    left = right = 0.0
    battery = Battery()
    b_since = None
    top_speed = 0.0
    next_status = 0.0
    last = time.monotonic()
    trip = Trip()
    dash = dash or Dashboard(enabled=False)
    note, note_until = "-", 0.0          # warning shown on the dashboard
    front = rear = None

    def show(now, state, force=False):
        if not (force or dash.due(now)):
            return
        cm = lambda d: -1 if d is None else round(d)
        dash.send(now, force, v=f"{base.volts:.2f}", pct=battery_percent(base.volts), trip=f"{trip.distance:.1f}",
                  odo=f"{trip.odo():.1f}", max=f"{trip.top:.2f}", avg=f"{trip.avg():.2f}", move=round(trip.moving_s),
                  state=state, mode=MODES[mode], top=SPEED_LIMITS[limit], front=cm(front), rear=cm(rear),
                  temp=pi_temp(), warn=note if now < note_until else "-")

    def warn_dash(text):
        nonlocal note, note_until
        note, note_until = text[:30], time.monotonic() + 60

    pad = wait_for_pad(base, lambda: show(time.monotonic(), "NO PAD"))

    def disarm(text):
        nonlocal armed, left, right
        print(f"\n{text} - disarmed", flush=True)
        warn_dash(text)
        armed, left, right = False, 0.0, 0.0
        pad.rumble(500)

    print("START to arm.  SELECT mode, LB/RB speed, X obstacle stop, A heading hold, B stop "
          f"(hold {HOLD_B_S} s: shut down).")
    while True:
        try:
            ready, _, _ = select.select([pad.dev.fd], [], [], LOOP_DT)
            pressed = pad.read() if ready else []
        except OSError:   # controller switched off or out of range
            print("controller lost - stopped", flush=True)
            armed, left, right = False, 0.0, 0.0
            warn_dash("controller lost")
            pad = wait_for_pad(base, lambda: show(time.monotonic(), "NO PAD"))
            continue

        now = time.monotonic()
        for b in pressed:
            if b == "start":
                if not armed and battery.empty:
                    print("battery empty - charge it", flush=True)
                    pad.rumble(500)
                    continue
                armed = not armed
                pad.rumble(120 if armed else 60)
            elif b == "b":
                armed = False
            elif b == "select":
                mode = (mode + 1) % len(MODES)
            elif b == "lb":
                limit = max(0, limit - 1)
            elif b == "rb":
                limit = min(len(SPEED_LIMITS) - 1, limit + 1)
            elif b == "x" and tof is not None:
                guard = not guard
            elif b == "a" and imu is not None:
                hold_on = not hold_on
            print(f"{'ARMED' if armed else 'disarmed'}  mode: {MODES[mode]}  "
                  f"top speed: {SPEED_LIMITS[limit]:.1f} m/s  obstacle stop: {'on' if guard else 'off'}  "
                  f"heading hold: {'on' if hold_on else 'off'}", flush=True)

        b_since = (b_since or now) if "b" in pad.held else None
        if b_since and now - b_since > HOLD_B_S:
            print("\nB held - shutting down", flush=True)
            pad.rumble(800)
            base.stop()
            trip.save()
            warn_dash("Pi shut down")
            show(now, "OFF", force=True)
            os.system("shutdown -h now")
            return

        dt, last = now - last, now
        front, rear = tof.read() if tof is not None else (None, None)

        if imu is not None:
            try:
                ax, ay, az, rate = imu.read()
            except OSError:
                ax, ay, az, rate = 0.0, 0.0, 1.0, 0.0
            heading += rate * dt
            if not armed and abs(rate) < 3:   # parked: keep trimming the gyro bias
                imu.bias += 0.02 * rate
            if armed and math.hypot(ax, ay) > CRASH_G:
                disarm(f"crash ({math.hypot(ax, ay):.1f} g)")
            tipped_since = (tipped_since or now) if az < FLIP_G else None
            if armed and tipped_since and now - tipped_since > FLIP_S:
                disarm("rolled over")

        limp, empty, shutdown, warning = battery.check(base.volts, now)
        if warning:
            print("\n" + warning, flush=True)
            pad.rumble(400)
            warn_dash(f"battery low {base.volts:.1f}V")
        if empty and armed:
            disarm(f"battery empty ({base.volts:.1f} V)")
        if shutdown:
            print(f"battery {base.volts:.1f} V for 30 s - shutting down", flush=True)
            base.stop()
            trip.save()
            warn_dash("battery empty - shut down")
            show(now, "OFF", force=True)
            os.system("shutdown -h now")
            return

        top = SPEED_LIMITS[0] if limp else SPEED_LIMITS[limit]
        if armed:
            target = tuple(v * top for v in sticks_to_sides(MODES[mode], pad.ax))
            fwd, turn = (target[0] + target[1]) / 2, (target[0] - target[1]) / 2
            if hold_on and imu is not None and abs(turn) < 0.03 * top and abs(fwd) > 0.05 * top:
                if hold is None and abs(rate) < HOLD_SETTLE_DPS:
                    hold = heading
                if hold is not None:
                    target = heading_hold(*target, heading - hold, top)
            else:
                hold = None
            if guard:
                target = obstacle_limit(*target, front, rear)
        else:
            target = (0.0, 0.0)
            hold = None
        if pressed and not armed:   # B / disarm stops at once, no ramp
            left = right = 0.0
        left, right = slew(left, target[0], dt), slew(right, target[1], dt)

        old_flags = base.flags
        try:
            base.drive(left, right)
        except OSError as err:
            print(f"\nPico: {err} - stopped, reconnecting", flush=True)
            armed, left, right = False, 0.0, 0.0
            base = reconnect(base)
            continue
        for text in fault_messages(old_flags, base.flags):
            print("\n" + text, flush=True)
            pad.rumble(500)
            warn_dash(text)
        top_speed = max(top_speed, abs(base.speed()))
        trip.update(base, dt, now)
        show(now, "ARMED" if armed else "READY", force=bool(pressed))

        if armed and now >= next_status and sys.stdout.isatty():
            next_status = now + 0.5
            line = (f"\r{base.speed():+5.2f} m/s (best {top_speed:.2f})  trip {base.distance():6.1f} m  "
                    f"{base.volts:4.1f} V")
            if tof is not None:
                line += f"  front {fmt_cm(front)}  rear {fmt_cm(rear)}"
            if imu is not None:
                line += f"  heading {heading:+6.1f}{' hold' if hold is not None else '     '}"
            print(line + "   ", end="", flush=True)


def reconnect(base):
    try:
        base.ser.close()
    except OSError:
        pass
    while True:
        try:
            return Base()
        except OSError:
            time.sleep(1)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--list", action="store_true", help="list input devices")
    p.add_argument("--events", action="store_true", help="print raw controller events")
    p.add_argument("--test", action="store_true", help="guided motor and encoder check")
    p.add_argument("--sensors", action="store_true", help="print the sensors, wheel counts and battery")
    p.add_argument("--no-tof", action="store_true", help="run without the VL53L1X distance sensors")
    p.add_argument("--no-imu", action="store_true", help="run without the MPU-6050")
    p.add_argument("--port", help="the Pico's serial port (found automatically)")
    p.add_argument("--no-display", action="store_true", help="don't look for the e-paper dashboard")
    p.add_argument("--display-port", help="the dashboard's serial port (found automatically)")
    args = p.parse_args()

    if args.list:
        return list_devices_cmd()
    if args.events:
        return events_cmd()

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))   # systemd stop -> clean exit
    base = tof = imu = None
    try:
        try:
            base = Base(args.port)
        except (OSError, ImportError) as err:
            if not args.sensors:
                sys.exit(f"Pico not reachable: {err}\n"
                         "Is it plugged into the Pi with software/pico/main.py on it? (see docs/BUILD.md)")
            print(f"Pico not reachable ({err}); no wheel counts or battery")
        else:
            print(f"Pico on {base.ser.port}, battery {base.volts or 0:.1f} V")
        if args.test:
            return test_cmd(base)
        if not args.no_tof:
            tof = Tof()   # a fault here stops the program: drive with --no-tof to go without
        if not args.no_imu:
            try:
                imu = Imu(i2c_bus())
                if not args.sensors:
                    print("IMU: calibrating, keep the car still")
                    imu.calibrate()
            except (OSError, ImportError) as err:
                print(f"MPU-6050 not found ({err}); no heading hold or crash stop")
                imu = None
        if args.sensors:
            return sensors_cmd(base, tof, imu)
        dash = Dashboard(args.display_port, enabled=not args.no_display)
        try:
            drive_cmd(base, tof, imu, dash)
        finally:
            dash.send(time.monotonic(), True, state="OFF")
            dash.close()
    except KeyboardInterrupt:
        pass
    finally:
        if base is not None:
            base.close()
        if tof is not None:
            tof.close()


if __name__ == "__main__":
    main()
