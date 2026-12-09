"""Motor controller for Charles: Raspberry Pi Pico (or Pico 2), MicroPython.

Counts the four wheel encoders (PIO), runs a speed loop per wheel at 100 Hz,
drives the two Cytron MDD3A boards with 20 kHz PWM, and reads the battery
through a 47k / 10k divider. The Pi talks to it over the USB cable, one text
line per command, and every command gets exactly one reply line, so nothing
is sent unless the Pi is reading.

Commands:
    S <left> <right>              wheel speed targets, encoder counts per second
    D <fl> <rl> <fr> <rr>         open-loop duty per motor, -1000..1000 (wiring test)
    C <full_cps> <kp> <ki> <motor_invert> <encoder_flip>
                                  settings; the last two are 4 digits 0/1 for FL RL FR RR
    ?                             identify

Replies:
    S, D -> T <ms> <fl> <rl> <fr> <rr> <battery_mv> <flags>
            wheel counts since start, battery millivolts, FLAG_* bits below
    C    -> OK
    ?    -> charles pico <VERSION>
    anything else -> ERR <line>

The motors brake to a stop if no S or D arrives for COMMAND_TIMEOUT_MS.

Install: copy this file to the Pico as main.py (see docs/BUILD.md).
"""
import select
import sys
import time

import rp2
from machine import ADC, PWM, Pin

VERSION = 1

# ---------- Pins (GP numbers; physical pin in brackets) ----------

# MDD3A inputs, (A, B) per motor. Front board: M1 = front right, M2 = front left.
# Rear board: M1 = rear left, M2 = rear right.
# Front M2B is on GP8 [11] because GP19 [25] gave no signal on our Pico, even with a new jumper.
MOTOR_PINS = [(18, 8),      # FL: front MDD3A M2A [24], M2B [11]
              (4, 5),       # RL: rear MDD3A M1A [6], M1B [7]
              (16, 17),     # FR: front MDD3A M1A [21], M1B [22]
              (6, 7)]       # RR: rear MDD3A M2A [9], M2B [10]
# GND [23] -> front MDD3A GND, GND [8] -> rear MDD3A GND
# Encoder (A, B) per motor. Encoder GND: front pair spliced to GND [13], rear pair to GND [38]; VCC all spliced to 3V3(OUT) [36]
ENCODER_PINS = [(1, 0),     # FL [2, 1]
                (10, 11),   # RL [14, 15]
                (27, 28),   # FR [32, 34]
                (15, 14)]   # RR [20, 19]
BATTERY_ADC = 26            # [31] via 47k from battery + (after the switch), 10k to GND [28]
BATTERY_DIVIDER = (47 + 10) / 10

PWM_HZ = 20000
LOOP_MS = 10
SPEED_WINDOW = 4            # speed is measured over this many loops
COMMAND_TIMEOUT_MS = 300
INTEGRAL_MAX = 0.5          # share of full duty the integral term may add

STALL_DUTY = 0.5            # a wheel driven this hard...
STALL_SPEED = 0.03          # ...turning slower than this share of full speed...
STALL_MS = 1500             # ...for this long is stalled: it is cut until its target goes to 0
REVERSED_SPEED = 0.05       # driven one way but turning ever faster the other, past this share of full speed...
REVERSED_MS = 100           # ...for this long: motor and encoder disagree, the wheel is cut

FLAG_STALL = 0x01           # << wheel index
FLAG_REVERSED = 0x10        # << wheel index
FLAG_TIMEOUT = 0x100        # no command lately, motors braked

WHEELS = 4


# ---------- Encoders ----------

# Counts both edges of A, direction from B. Forward edges decrement X,
# backward edges decrement Y; each update is a single instruction, so the CPU
# can read X and Y at any moment and count = (-X) - (-Y).
@rp2.asm_pio()
def quadrature():
    label("rise")
    wait(1, pin, 0)
    jmp(pin, "rise_b")
    jmp(x_dec, "fall")        # A up, B low: forward
    jmp("fall")
    label("rise_b")
    jmp(y_dec, "fall")        # A up, B high: backward
    label("fall")
    wait(0, pin, 0)
    jmp(pin, "fall_b")
    jmp(y_dec, "rise")        # A down, B low: backward
    jmp("rise")
    label("fall_b")
    jmp(x_dec, "rise")        # A down, B high: forward
    jmp("rise")


MASK = 0xFFFFFFFF

# assembled once: handing exec() text makes it assemble on every call, too slow for the loop
READ_X = rp2.asm_pio_encode("in_(x, 32)", 0)
READ_Y = rp2.asm_pio_encode("in_(y, 32)", 0)
PUSH = rp2.asm_pio_encode("push()", 0)


class Encoder:
    def __init__(self, sm_id, pin_a, pin_b):
        a = Pin(pin_a, Pin.IN, Pin.PULL_UP)
        b = Pin(pin_b, Pin.IN, Pin.PULL_UP)
        self.sm = rp2.StateMachine(sm_id, quadrature, in_base=a, jmp_pin=b)
        self.sm.active(1)

    def _reg(self, read):
        self.sm.exec(read)
        self.sm.exec(PUSH)
        return self.sm.get()

    def count(self):
        fwd = (-self._reg(READ_X)) & MASK
        back = (-self._reg(READ_Y)) & MASK
        return fwd - back


# ---------- Motors ----------

class Motor:
    """One MDD3A channel: PWM on A drives forward, PWM on B backward, both low brakes."""

    def __init__(self, pin_a, pin_b):
        self.a = PWM(Pin(pin_a))
        self.b = PWM(Pin(pin_b))
        for p in (self.a, self.b):
            p.freq(PWM_HZ)
            p.duty_u16(0)

    def set(self, duty):
        d = int(min(1.0, abs(duty)) * 65535)
        if duty > 0:
            self.b.duty_u16(0)
            self.a.duty_u16(d)
        else:
            self.a.duty_u16(0)
            self.b.duty_u16(d)


# ---------- Controller ----------

class Controller:
    def __init__(self, motors, encoders, adc):
        self.motors = motors
        self.encoders = encoders
        self.adc = adc
        self.full_cps = 2200.0      # until the Pi sends C
        self.kp = 1.5
        self.ki = 8.0
        self.motor_inv = [False] * WHEELS
        self.enc_flip = [False] * WHEELS
        self.mode = "S"
        self.target = [0.0] * WHEELS
        self.duty_cmd = [0.0] * WHEELS
        self.integral = [0.0] * WHEELS
        self.raw = [0] * WHEELS
        self.total = [0] * WHEELS
        self.history = [[0] * (SPEED_WINDOW + 1) for _ in range(WHEELS)]
        self.speed = [0.0] * WHEELS
        now_us = time.ticks_us()    # when each history entry was taken
        self.times = [time.ticks_add(now_us, (k - SPEED_WINDOW) * LOOP_MS * 1000) for k in range(SPEED_WINDOW + 1)]
        self.speed_hist = [[0.0] * (SPEED_WINDOW + 1) for _ in range(WHEELS)]
        self.stall_ms = [0] * WHEELS
        self.reversed_ms = [0] * WHEELS
        self.flags = FLAG_TIMEOUT
        self.last_cmd = time.ticks_ms() - COMMAND_TIMEOUT_MS
        self.volts = 0.0
        self.battery()

    def counts(self):
        """Wheel counts since start, forward positive. Flips apply to new counts only."""
        for i, e in enumerate(self.encoders):
            raw = e.count()
            d, self.raw[i] = raw - self.raw[i], raw
            self.total[i] += -d if self.enc_flip[i] else d
        return self.total

    def battery(self):
        raw = 0
        for _ in range(8):
            raw += self.adc.read_u16()
        v = raw / 8 * 3.3 / 65535 * BATTERY_DIVIDER
        self.volts = v if self.volts == 0 else self.volts + 0.1 * (v - self.volts)
        return self.volts

    def command(self, line):
        parts = line.split()
        if not parts:
            return None
        op, args = parts[0], parts[1:]
        if op == "?":
            return "charles pico %d" % VERSION
        try:
            if op == "S" and len(args) == 2:
                left, right = float(args[0]), float(args[1])
                self.target = [left, left, right, right]
                self.mode = "S"
            elif op == "D" and len(args) == 4:
                self.duty_cmd = [max(-1.0, min(1.0, int(a) / 1000)) for a in args]
                self.mode = "D"
            elif op == "C" and len(args) == 5:
                self.full_cps = max(1.0, float(args[0]))
                self.kp, self.ki = float(args[1]), float(args[2])
                self.motor_inv = [c == "1" for c in args[3][:WHEELS]]
                self.enc_flip = [c == "1" for c in args[4][:WHEELS]]
                self.flags &= ~0xFF   # settings changed: clear wheel faults
                return "OK"
            else:
                return "ERR " + line
        except ValueError:
            return "ERR " + line
        self.last_cmd = time.ticks_ms()
        self.flags &= ~FLAG_TIMEOUT
        c = self.counts()
        return "T %d %d %d %d %d %d %d" % (time.ticks_ms(), c[0], c[1], c[2], c[3],
                                           int(self.volts * 1000), self.flags)

    def step(self, dt):
        now = time.ticks_ms()
        if time.ticks_diff(now, self.last_cmd) > COMMAND_TIMEOUT_MS:
            self.flags |= FLAG_TIMEOUT
            self.target = [0.0] * WHEELS
            self.duty_cmd = [0.0] * WHEELS
            self.mode = "S"
        volts = self.battery()
        full_now = self.full_cps * max(6.0, min(13.0, volts)) / 12.0
        counts = self.counts()
        self.times.pop(0)
        self.times.append(time.ticks_us())
        # real times, not LOOP_MS: a late loop must not read as a fast wheel
        dt = time.ticks_diff(self.times[-1], self.times[-2]) / 1000000
        window = time.ticks_diff(self.times[-1], self.times[0]) / 1000000
        ms = int(dt * 1000)
        for i in range(WHEELS):
            h = self.history[i]
            h.pop(0)
            h.append(counts[i])
            self.speed[i] = (h[-1] - h[0]) / window
            sh = self.speed_hist[i]
            sh.pop(0)
            sh.append(self.speed[i])
            if self.mode == "D":
                duty = self.duty_cmd[i]
                self.integral[i] = 0.0
            else:
                duty = self.speed_loop(i, full_now, dt)
            duty = self.faults(i, duty, ms)
            self.motors[i].set(-duty if self.motor_inv[i] else duty)

    def speed_loop(self, i, full_now, dt):
        target = self.target[i]
        if target == 0:
            # stopping: brake (both MDD3A inputs low) and never drive against the wheel, so a
            # wound-up integral cannot push it backward and start it hunting
            self.integral[i] = 0.0
            return 0.0
        err = (target - self.speed[i]) / self.full_cps
        self.integral[i] = max(-INTEGRAL_MAX, min(INTEGRAL_MAX, self.integral[i] + self.ki * err * dt))
        duty = target / full_now + self.kp * err + self.integral[i]
        return max(-1.0, min(1.0, duty))

    def faults(self, i, duty, ms):
        """Cut a wheel that is stalled or whose encoder disagrees with its motor."""
        stall_bit, rev_bit = FLAG_STALL << i, FLAG_REVERSED << i
        speed = self.speed[i] / self.full_cps
        wants = self.duty_cmd[i] if self.mode == "D" else self.target[i]
        if self.flags & stall_bit:
            if wants != 0:
                return 0.0
            self.flags &= ~stall_bit
        if self.flags & rev_bit:
            return 0.0
        if abs(duty) > STALL_DUTY and abs(speed) < STALL_SPEED:
            self.stall_ms[i] += ms
            if self.stall_ms[i] > STALL_MS:
                self.flags |= stall_bit
                self.integral[i] = 0.0
                return 0.0
        else:
            self.stall_ms[i] = 0
        # pushed one way, turning the other and speeding up that way: positive feedback.
        # (Braking also pushes against the turning direction, but the speed falls.)
        speeding_up = abs(self.speed[i]) - abs(self.speed_hist[i][0]) > 0.01 * self.full_cps
        if self.mode == "S" and abs(duty) > 0.3 and speed * duty < 0 and abs(speed) > REVERSED_SPEED and speeding_up:
            self.reversed_ms[i] += ms
            if self.reversed_ms[i] > REVERSED_MS:
                self.flags |= rev_bit
                self.integral[i] = 0.0
                return 0.0
        else:
            self.reversed_ms[i] = 0
        return duty

    def stop(self):
        for m in self.motors:
            m.set(0.0)


def main():
    motors = [Motor(*p) for p in MOTOR_PINS]
    # two state machines on each PIO block, so each block holds one copy of the program
    encoders = [Encoder(sm, *p) for sm, p in zip((0, 1, 4, 5), ENCODER_PINS)]
    ctl = Controller(motors, encoders, ADC(BATTERY_ADC))
    led = Pin("LED", Pin.OUT)
    poll = select.poll()
    poll.register(sys.stdin, select.POLLIN)
    line = ""
    next_tick = time.ticks_add(time.ticks_ms(), LOOP_MS)
    try:
        while True:
            while poll.poll(0):
                ch = sys.stdin.read(1)
                if ch == "\n":
                    reply = ctl.command(line.strip())
                    if reply is not None:
                        sys.stdout.write(reply + "\n")
                    line = ""
                elif ch != "\r" and len(line) < 80:
                    line += ch
            now = time.ticks_ms()
            if time.ticks_diff(now, next_tick) >= 0:
                next_tick = time.ticks_add(next_tick, LOOP_MS)
                if time.ticks_diff(now, next_tick) > LOOP_MS:   # fell behind: don't try to catch up
                    next_tick = time.ticks_add(now, LOOP_MS)
                ctl.step(LOOP_MS / 1000)
                led.value(0 if ctl.flags & FLAG_TIMEOUT and (now // 500) % 2 else 1)
            else:
                time.sleep_us(200)
    finally:
        ctl.stop()


main()
