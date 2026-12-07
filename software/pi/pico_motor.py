"""Drive one motor channel at 40% until Ctrl+C, printing the Pico's replies.

    python3 pico_motor.py 0     front-left channel  (front MDD3A M2, GP6/GP7)
    python3 pico_motor.py 1     rear-left channel   (rear MDD3A M1, GP16/GP17)
    python3 pico_motor.py 2     front-right channel (front MDD3A M1, GP4/GP5)
    python3 pico_motor.py 3     rear-right channel  (rear MDD3A M2, GP18/GP19)

An optional second number sets the power in thousandths (default 400 = 40%):
    python3 pico_motor.py 2 1000   channel 2 at full power

Run on the Pi with the wheels off the ground.
"""
import glob
import sys
import time

import serial

if len(sys.argv) not in (2, 3) or sys.argv[1] not in ("0", "1", "2", "3"):
    sys.exit(__doc__)
index = int(sys.argv[1])
power = sys.argv[2] if len(sys.argv) == 3 else "400"   # thousandths of full power, 0 to 1000
duties = ["0", "0", "0", "0"]
duties[index] = power

s = serial.Serial(sorted(glob.glob("/dev/ttyACM*"))[0], 115200, timeout=1.0)
time.sleep(0.5)
s.reset_input_buffer()


def ask(cmd):
    s.reset_input_buffer()
    s.write((cmd + "\n").encode())
    return s.readline().decode().strip()


print(ask("C 2285 1.5 8.0 0000 0000"))
print(f"channel {index} at 40% until Ctrl+C")
try:
    while True:
        print(ask("D " + " ".join(duties)))
        time.sleep(0.1)
except KeyboardInterrupt:
    pass
finally:
    print(ask("D 0 0 0 0"))
    print("stopped")
