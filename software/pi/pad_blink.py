#!/usr/bin/env python3
"""Blink the Pi's green ACT LED whenever the gamepad is used, so the controller
can be tested without a console. Runs as root (pad-blink.service).

Buttons always blink it; sticks and triggers blink it once they move more than
10% of their range from where they last blinked, so stick drift stays quiet.
While no gamepad is connected the LED is left alone (normal SD activity).
"""
import os
import select
import time

LED = "/sys/class/leds/ACT"
BLINK_S = 0.06
MOVE = 0.10


def led(path, value):
    with open(os.path.join(LED, path), "w") as f:
        f.write(str(value))


def find_pad():
    from evdev import InputDevice, ecodes, list_devices
    for path in list_devices():
        try:
            dev = InputDevice(path)
            caps = dev.capabilities()
        except OSError:
            continue
        axes = [a[0] for a in caps.get(ecodes.EV_ABS, [])]
        if ecodes.BTN_SOUTH in caps.get(ecodes.EV_KEY, []) and ecodes.ABS_X in axes and ecodes.ABS_Y in axes:
            return dev
        dev.close()
    return None


def watch(dev):
    from evdev import ecodes
    spans = {code: info for code, info in dev.capabilities().get(ecodes.EV_ABS, [])}
    last = {code: info.value for code, info in spans.items()}   # where each axis last blinked
    off_at = 0.0
    led("trigger", "none")
    try:
        while True:
            timeout = max(0.0, off_at - time.monotonic()) if off_at else None
            ready, _, _ = select.select([dev.fd], [], [], timeout)
            if not ready:
                led("brightness", 0)
                off_at = 0.0
                continue
            blink = False
            for ev in dev.read():
                if ev.type == ecodes.EV_KEY:
                    blink = True
                elif ev.type == ecodes.EV_ABS:
                    info = spans[ev.code]
                    span = max(1, info.max - info.min)
                    if abs(ev.value - last[ev.code]) > MOVE * span or info.max - info.min <= 2:
                        last[ev.code] = ev.value
                        blink = True
            if blink:
                led("brightness", 1)
                off_at = time.monotonic() + BLINK_S
    finally:
        led("trigger", "mmc0")


def main():
    while True:
        dev = find_pad()
        if dev is None:
            time.sleep(1)
            continue
        try:
            watch(dev)
        except OSError:    # controller went away
            pass
        finally:
            dev.close()


if __name__ == "__main__":
    main()
