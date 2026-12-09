"""Hold all wheels at a steady speed for a few seconds, printing what each one does.

    python3 speed_test.py           0.3 m/s
    python3 speed_test.py 0.5       another speed (negative = backward)
    python3 speed_test.py 0.5 0.5 2   speed, then KP and KI to try instead of drive.py's

Run on the Pi with the wheels off the ground, and drive.py not running.
"""
import sys
import time

import drive

SECONDS = 3

speed = float(sys.argv[1]) if len(sys.argv) > 1 else 0.3
if len(sys.argv) > 3:
    drive.KP, drive.KI = float(sys.argv[2]), float(sys.argv[3])
base = drive.Base()
print(f"asking for {speed} m/s with KP {drive.KP}, KI {drive.KI}, battery {base.volts:.1f} V")
print("".join(f"{name:>13}" for name in drive.WHEELS) + "   flags")
try:
    start = next_print = time.monotonic()
    while time.monotonic() < start + SECONDS:
        base.drive(speed, speed)
        if time.monotonic() >= next_print:
            next_print += 0.15
            print("".join(f"{v:+13.2f}" for v in base.speeds) + f"   {base.flags}")
        time.sleep(0.05)
except KeyboardInterrupt:
    pass
finally:
    base.stop()
    print("stopped")
