"""Charles's electronic parts and expected figures, shared by electronics_pdf.py and build_guide.py."""

# number: (name, quantity, use)
PARTS = {
    1: ("3S LiPo battery (11.1 V, 2200 mAh, XT60)", 1,
        "The car's only battery. Powers the motors and, through the regulator, all the electronics."),
    2: ("7.5 A blade fuse in an inline holder", 1,
        "Blows if there is a short or a heavy overload, protecting the battery, wiring and switch. "
        "7.5 A, not higher, because the switch is rated only 6 A."),
    3: ("Main toggle switch (MTS-101)", 1,
        "Turns the whole car on and off. When off, nothing drains the battery."),
    4: ("Mini560 5 V step-down regulator", 1,
        "Turns the battery voltage into a steady 5 V to power the Raspberry Pi."),
    5: ("Raspberry Pi 4 Model B", 1,
        "The main computer. Reads the controller and sensors, decides how to drive, sends speed "
        "commands to the Pico, watches the battery level and updates the display."),
    6: ("microSD card (16 GB or more)", 1,
        "Holds the Pi's operating system and the driving program."),
    7: ("Raspberry Pi Pico", 1,
        "Motor controller. Reads the four encoders, holds each wheel at the requested speed, measures "
        "battery voltage, and brakes the motors if the Pi stops sending commands."),
    8: ("Cytron MDD3A motor driver, front", 1,
        "Switches battery power to the two front motors as the Pico directs (direction and speed)."),
    9: ("Cytron MDD3A motor driver, rear", 1,
        "The same job for the two rear motors."),
    10: ("JGA25-370 12 V gear motor with Hall encoder", 4,
         "Each drives one wheel. Its encoder reports how far and how fast the wheel has turned."),
    11: ("47k resistor", 1,
         "Upper half of the battery-sensing voltage divider, from switched battery + to the Pico's GP26."),
    12: ("10k resistor", 1,
         "Lower half of the divider, from GP26 to ground. Together they scale the battery voltage "
         "down to a level the Pico can safely measure."),
    13: ("MPU-6050 motion sensor (IMU)", 1,
         "Senses turning and jolts: keeps the car driving straight and disarms it after a crash or roll-over."),
    14: ("VL53L1X distance sensor, front", 1,
         "Measures the distance to obstacles ahead so the car stops before hitting them."),
    15: ("VL53L1X distance sensor, rear", 1,
         "Does the same behind the car when reversing."),
    16: ("2.13 in. e-paper display with ESP32-S3", 1,
         "Dashboard in the lid: battery, distance, speed, drive mode and warnings."),
    17: ("8BitDo Ultimate 2C controller", 1,
         "The hand-held remote for driving, paired with the Pi over Bluetooth Low Energy. Rumbles on arming, warnings and faults."),
}

PERFORMANCE = [
    ("Top speed", "about 1.7 m/s (3.8 mph)"),
    ("Speed settings", "0.5, 1.0, 1.5, 2.0 m/s"),
    ("Acceleration limit", "4 m/s per second"),
    ("Runtime, on but not driving*", "3 to 4 hours"),
    ("Runtime, normal driving*", "1 to 1.5 hours"),
    ("Runtime, hard driving*", "30 to 45 minutes"),
    ("Charge time at 2.2 A*", "about 1 hour"),
    ("Size with bumpers and wheels", "226 x 212 mm"),
]

# speed, stopping distance, sensor reading at which braking starts
STOPPING = [
    ("0.5 m/s", "14 cm", "29 cm"),
    ("1.0 m/s", "40 cm", "55 cm"),
    ("1.5 m/s", "79 cm", "94 cm"),
    ("1.7 m/s", "98 cm", "113 cm"),
]

STOPPING_NOTE = ("With obstacle stop on, Charles aims to stop 15\u00a0cm short of obstacles. "
                 "Distances are calculated, not measured.")
ESTIMATE_NOTE = ("* Rough estimate, not measured. Top speed is from the wheels-off-the-ground calibration "
                 "in drive.py, so expect a little less on the floor.")
OVERHEAD_NOTE = "Not shown: 2 (fuse), 11 and 12 (resistors), 16 (display, in the lid), 17 (controller)."
