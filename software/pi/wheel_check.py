"""Run one wheel at a time at 40% and show which encoders count.

    python3 wheel_check.py

Each wheel should change only its own column, with a positive number, and roll
forward. Run on the Pi with the wheels off the ground, and drive.py not running.
"""
import time

import drive

base = drive.Base()   # applies MOTOR_INVERT and ENCODER_FLIP from drive.py
print("encoder counts ->  " + "".join(f"{name:>13}" for name in drive.WHEELS))
try:
    for i, name in enumerate(drive.WHEELS):
        moved = drive.run_duty(base, [0.4 if k == i else 0 for k in range(4)], 1.5)
        print(f"drove {name:<13}" + "".join(f"{m:+13d}" for m in moved))
        time.sleep(1)
finally:
    base.stop()
