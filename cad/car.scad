// Charles, a 4WD robot car: one battery, closed-loop encoder motors, everything on one level
//
// Components housed:
//   - 3S 11.1V 2200mAh 50C LiPo, XT60 (e.g. OVONIC)                        -> base, middle, on its long edge, 2 zip ties over it
//   - 4x JGA25-370 12V 620rpm metal gear motors with Hall encoders          -> base, screwed inside side walls
//   - 2x Cytron MDD3A dual motor driver (one channel per motor)             -> base, left side
//   - Raspberry Pi Pico (or Pico 2): encoders, PWM, speed control           -> base, rear right
//   - Raspberry Pi 4                                                        -> base, right side, ports to the rear
//   - Mini560 5V 5A step-down regulator (powers the Pi)                     -> base bay, behind the Pi
//   - MTS-101 mini toggle switch (main power)                               -> rear panel
//   - 2x Adafruit VL53L1X time-of-flight sensor (3967)                      -> front centre and rear brackets
//   - Adafruit MPU-6050 IMU (3886)                                          -> base, front right
//
// Everything sits on the base plate, under the 35 mm wall tops, so the shell
// is a flat low lid (46 mm tall) held on by 4 magnets. TPU bumpers screw to
// the front and rear corner bosses.
//
// Parts (set `part`, or pass -D 'part="wheel"' on the command line):
//   "assembly" - preview of everything, with models of the bought-in parts (components.scad)
//   "exploded" - same, with every part pulled apart (spacing set by `explode`)
//   "step"     - assembly stage `step` (0-8): earlier stages in place, new parts lifted out.
//                docs/BUILD.md interleaves these with the wiring steps
//   "base"     - bottom plate, motor walls, standoffs, sensor brackets, switch panel, wire holders,
//                battery tie bridges and end stops (PLA/PETG)
//   "shell"    - body lid (PLA/PETG), exported upside down: prints without supports.
//                Opening for the e-paper dashboard display (disp = false: none)
//   "display_tray" - tray for the dashboard display on standoffs over the front MDD3A (PLA/PETG), prints flat
//   "bumper"   - front bumper, print in TPU 90A, standing up
//   "bumper_rear" - rear bumper (ToF and switch windows), TPU 90A, standing up
//   "wheel"    - one textured wheel, print 4x in TPU 90A
//
// Coordinates: X = forward, Y = left, Z = up. Base underside is z = 0.
//
// Component sizes not published on the listings are typical values for
// these parts. Measure your actual parts and adjust the parameters below
// before printing -- especially the motor and battery values.

part = "assembly"; // [assembly, exploded, step, layout, base, shell, display_tray, bumper, bumper_rear, wheel]

// Assembly step to show when part = "step" (0 = bare base)
step = 1; // [0:1:8]

// Separation between layers in the exploded view
explode = 40; // [0:5:120]

$fn = 64;

use <components.scad>

/* ---------- Components ---------- */

// JGA25-370 gear motor with Hall encoder (12 V 620 rpm version). Axial: the
// shaft comes out of the gearbox face, which screws to the inside of the side
// wall. The encoder sits on the back of the can; its 6-pin cable plugs in
// axially, so facing motors need room between their ends for the plugs.
mot_d          = 25;    // gearbox diameter
mot_gear_l     = 19;    // gearbox length (shortest for the fast ratios)
mot_can_d      = 24.4;  // 370 motor can
mot_can_l      = 31;    // can including its end cap
mot_enc_l      = 9;     // magnet disc + encoder board behind the end cap
enc_plug       = [14, 5, 12];   // socket + cable plug: width, height, depth past the encoder board
mot_boss_d     = 7;     // bearing boss on the gearbox face
mot_boss_h     = 2.5;
mot_shaft_d    = 4;     // D shaft
mot_shaft_flat = 3.5;   // round side to flat
mot_shaft_len  = 12;    // past the boss
mot_hole_dx    = 17;    // 2x M3 in the gearbox face, this far apart, above and below the shaft
mot_hole_d     = 3.3;   // M3 clearance
mot_len        = mot_gear_l + mot_can_l + mot_enc_l;

// 3S 2200mAh LiPo, envelope: length, width, thickness (packs vary: 105 x 33 x 21 to 106 x 35 x 26)
batt = [106, 35, 25];
// It stands on one long edge: as placed, length along x, thickness across the car, width up.
// Lying flat it would be too wide to leave room for its tie bridges beside the Pi.
batt_up = [batt.x, batt.z, batt.y];

// Raspberry Pi 4
pi_board    = [85, 56];
pi_holes    = [[3.5, 3.5], [61.5, 3.5], [3.5, 52.5], [61.5, 52.5]];   // from the board corner
pi_standoff = 5;

// boards from components.scad: Cytron MDD3A 48.26 x 41.66, Pico 51 x 21, Mini560 18 x 30
mdd_standoff   = 4;
pico_standoff  = 3;
buck_bay       = [1.2, 2.5];   // Mini560 bay: rim thickness, rim height (board taped to the floor)

// Adafruit STEMMA QT breakouts: the VL53L1X and MPU-6050 boards share this
// 1.0 x 0.7 in outline with an M2.5 hole in each corner (0.1 in from the edges)
qt_board = [25.4, 17.8];
qt_holes = [for (x = [-1, 1], y = [-1, 1]) [x * 10.16, y * 6.35]];
qt_standoff = 2;      // clears solder joints on the back of the board

magnet = [6, 3];       // shell magnets, diameter x thickness

/* ---------- Chassis ---------- */

base_t     = 3;
wall_t     = 4;
motor_gap  = 2 * enc_plug.z + 6;          // between the encoder boards of facing motors
inner_w    = 2 * mot_len + motor_gap;     // clear width between the side walls
body_l     = 214;       // motors in the middle, ToF and IMU in front of them, Pico behind
wall_h     = 35;        // side walls and corner bosses; the shell sits on them
corner_r   = 6;

boss         = 10;      // corner bosses at the wall ends
screw_tap_d  = 2.6;     // M3 self-tapping pilot
screw_clr_d  = 3.4;     // M3 clearance
m25_tap_d    = 2.2;     // M2.5 self-tapping pilot
m2_tap_d     = 1.6;     // M2 self-tapping pilot

body_w  = inner_w + 2 * wall_t;
wall_y  = inner_w / 2;                    // inner face of side wall = motor gearbox face
shaft_x = 70.5;                           // wheelbase 141 mm, as v2 and v3
shaft_z = base_t + mot_d / 2 + 1.5;
mot_x0  = shaft_x - mot_d / 2;            // motors fill |x| from here out to shaft_x + mot_d / 2

/* ---------- Layout ---------- */

batt_pos = [0, 2];                        // centre: lengthwise in the middle, leads to the rear

// Battery hold-down: two zip ties (3.6 x 300 mm) cross over the battery. Each passes under a low
// bridge on the floor beside each long side: down that side, under the bridge and back up, so it
// goes over the top twice and is closed on itself. It never goes under the battery or out
// through the base. The ties cross at x = +-batt_tie_x: on the Pi side that's the gap between
// its two micro-HDMI sockets, and on the other side it's clear of the harness lips.
batt_tie    = [3.6, 1.2];                 // tie width, thickness
batt_tie_x  = 21.25;
batt_bridge = [2, 3, 2.4, 2, 2];          // battery side to bar (room for the tie), bar thickness
                                          // across the tie, bar height, gap under the bar, post width
batt_stop   = [2.5, 14, 5];               // end stops on the floor: thickness, width, height

// Pi 4 along the right wall, turned so its USB and Ethernet face the rear;
// board corner (0, 0) lands at pi_t
pi_t = [54, -17.5];
module pi_frame() { translate(pi_t) rotate(180) children(); }
function pi_xy(p) = pi_t - p;
pi_usb_x = pi_t.x - pi_board.x - 2;       // face of the USB ports
pi_usb_z = base_t + pi_standoff + 1.4;    // underside of the USB stacks

// MDD3A drivers along the left wall: front board drives the front motors,
// rear board the rear ones; screw terminals toward their motors
mdd_y   = wall_y - 4.7 - mdd3a_size().y / 2;
mdd_pos = [[mdd3a_size().x / 2 + 2.45, mdd_y], [-mdd3a_size().x / 2 - 2.45, mdd_y]];
mdd_rot = [180, 0];

// Pico in the rear right corner, USB toward the middle
pico_pos = [-95, -40.5];
pico_rot = 90;

buck_pos = [-46, -51];
buck_rot = 180;                           // input pads toward the battery, output toward the right wall and the Pi header

// Sensors. VL53L1X brackets: front centre and rear left of centre. The sensor's
// cone is 27 deg wide, so it is tilted up by half that to keep the floor out.
tof_tilt  = 15;
tof_plate = [3, 28, 26];        // thickness, width, height
tof_c     = 14;                 // board centre up the plate
tof_x     = body_l / 2 - 4;     // outer face of the plate foot
tof_y     = [0, 22];            // front, rear

imu_pos      = [96, -42];       // MPU-6050 on the base floor, turned 90 deg (only its Z axis matters)
imu_standoff = 5;

// Main switch in a panel at the back, left of the rear ToF
switch_panel = [3, 28, 27];     // thickness, width, height above the base
switch_pos   = [53, 18];        // y, z of the toggle's bushing

// Wire holders (see docs/images/wire_runs.png).
// Harness lips: the main signal harness runs front to rear on the floor between the
// battery and the MDD3As. Hooks on the driver side hold it down; press it under them
// before the battery goes in. The hooks reach to within 4 mm of the battery, so the
// harness can't work its way out sideways.
harness_y = [batt_pos.y + batt_up.y / 2, mdd_y - mdd3a_size().y / 2];   // battery side, driver side
lip_x     = [-40, -14, 14, 40];
lip       = [6, 2, 20, 6.5];    // length along the run, rib thickness, top height, overhang
// Tie posts: wrap a 2.5 mm zip tie round the post and the bundle, under the cap.
// [x, y, height above the base top]
tie_posts = [
    [-90,   41, 26],    // switch and fuse leads, before they go over the rear-left motor
    [-103,   3, 18],    // the Pico harness: strain relief before it fans out onto the pins
    [  94, -64, 18],    // sensor cable coming down off the right-front motor to the IMU
    [  91,  26, 18],    // front ToF's long cable, turning into the front motor gap
];
post_d = [5, 8];                // post, cap

// Motor hold-down: each can sits in a saddle split into two halves, and a zip tie (3.6 x 150 mm)
// goes round the can in the gap between them, pulling it down into both halves. Two bridges
// span the gap, one each side of the can, their undersides level with the can's lowest point.
// The tie passes under both, so under the can it's pulled straight at that level: the bridges
// take its pull, and it never presses up on the can. The halves keep it from sliding along.
saddle       = [20, 22, 4.4];                         // saddle: width, overall length, gap for the tie (3.6 mm tie + 0.4 each side): a short bridge
mot_tie_y    = wall_y - mot_gear_l - mot_can_l / 2;   // |y| of the tie: the middle of the saddle
mot_tie      = [3.6, 1.1];                           // tie width, thickness
mot_bridge   = [7, 9.5, 1.6];                        // bridge: from, to (distance from the motor's
                                                     // axis), thickness. Its top clears the can.
mot_can_low  = shaft_z - mot_can_d / 2;              // the can's lowest point

boss_xy  = [for (sx = [-1, 1], sy = [-1, 1]) [sx * (body_l / 2 - boss / 2), sy * (wall_y + wall_t - boss / 2)]];
magnet_xy = [for (p = boss_xy) p - [sign(p.x), sign(p.y)]];   // inset 1 mm so the lid covers them

/* ---------- Wheel ---------- */

wheel_d      = 66;      // over the tread lugs
wheel_w      = 26;
wheel_gap    = 2;       // motor face to wheel inner face
rim_t        = 2.5;
lug_h        = 2;
lug_count    = 22;
lug_w        = 3;
lug_angle    = 28;      // chevron angle
hub_d        = 15;
bore_d       = 3.8;     // slightly under the 4 mm D shaft for a TPU press fit
bore_flat    = 3.3;
bore_l       = mot_boss_h + mot_shaft_len - wall_t - wheel_gap;   // shaft length inside the hub
grub_z       = bore_l / 2;  // M3 grub screw onto the shaft flat, nut dropped in from the inner face
spoke_count  = 6;
spoke_t      = 2.6;
dish         = 5;       // spokes recessed from the inner face to clear motor bolt heads

/* ---------- Shell and bumper ---------- */

shell_t  = 2;
shell_z0 = wall_h;
shell_top = 66;   // was 46: 2 cm taller for extra room
// Loft stations along X: [x, half width, top height, top corner radius]. The
// shell is the hull of these, so keep the profile convex. The top is flat so
// the lid prints upside down without supports.
// The roof is full height over the middle and slopes down to shell_nose at each end. The slope is
// 45 deg (drop = run), the steepest overhang that prints upside down without supports.
shell_nose = 46;
shell_run  = shell_top - shell_nose;      // length of each slope along X
shell_stations = [
    [ body_l / 2,             body_w / 2 - 2, shell_nose, 6],
    [ body_l / 2 - shell_run, body_w / 2,     shell_top,  6],
    [-body_l / 2 + shell_run, body_w / 2,     shell_top,  6],
    [-body_l / 2,             body_w / 2 - 2, shell_nose, 6],
];
skirt = [1.6, 4, 0.3];          // locating skirt round the bosses: thickness, depth, clearance

// Dashboard display: a CrowPanel ESP32-S3 2.13" e-paper board (Elecrow DIE01021S; also sold
// unbranded as "2.13 Inch E-Ink Display with ESP32-S3 Development Board"), screen up in a
// printed tray (part "display_tray") hung under the lid, above the Pi. The tray hangs from four
// posts on the lid's underside, each with an M2.5 x 6 self-tapping screw up through the tray's
// corners, so the screen lifts off with the lid (leave the USB cable to the Pi some slack). The
// screen is uncovered: its face is flush with the lid's top, in an opening round the whole board.
// Positions marked "board" are in Elecrow's PCB
// coordinates (x 0..63.2, y -1..30.2, USB-C on the y = -1 edge). The screen is on the PCB's
// underside, so the board is turned over: chassis x runs with board x and chassis y against board y, which
// puts the USB-C edge toward the middle of the car.
disp          = true;                         // false: plain lid, no screen
disp_c        = pi_t - pi_board / 2;          // the board's middle: over the middle of the Pi
disp_mid      = [31.6, 14.6];                 // board coords of that middle
disp_glass_t  = 1.2;                          // screen glass plus its tape, on the PCB's underside
disp_pcb_t    = 1.6;
disp_clear    = 0.3;
disp_frame    = [5.2, 2];                     // tray ring: width beyond the board's clearance, thickness
disp_parts    = 4.4;                          // the board's parts hang this far below its PCB, above the ring
disp_top      = shell_top - shell_t;          // underside of the lid's top
disp_face_z   = shell_top;                                     // screen face: flush with the lid's top
disp_back_z   = disp_face_z - disp_glass_t - disp_pcb_t;       // PCB back (parts side)
disp_frame_z  = disp_back_z - disp_parts - disp_frame[1];      // tray underside
disp_post_d   = 7;                            // lid posts the tray screws into
disp_pilot    = [2.2, 4.5];                     // M2.5 self-tapping pilot hole: diameter, depth
disp_open     = 2.2;                          // lid opening: clearance round the board, for the clips and stops
disp_clips    = [[5.5, -1], [48, -1], [16, 30.2], [26, 30.2]]; // [board x, edge]: clear of edge parts and screws
disp_stops    = [[0, 20.5], [63.2, 1.5], [63.2, 27.5]];        // [end, board y]: clear of the keys and dial
disp_usb_x    = 32.2;                         // USB-C on the y = -1 edge
function disp_xy(p) = [disp_c.x + (p.x - disp_mid.x), disp_c.y - (p.y - disp_mid.y)];   // turned 180 deg in plan: USB-C faces the middle of the car (+y)
// screw positions: the tray ring's four corners, in the middle of the ring's width
disp_hole_o  = disp_clear + disp_frame[0] / 2;
disp_hole_xy = [for (bx = [-disp_hole_o, 63.2 + disp_hole_o], by = [-1 - disp_hole_o, 30.2 + disp_hole_o]) disp_xy([bx, by])];

bumper_d   = 6;                 // depth in front of the base
bumper_z   = [1, 31];
bumper_screw_z = 17;            // M3 into the corner bosses
// The openings have 45 deg pointed tops so nothing bridges when the bumper prints standing.
tof_window = [18, 11, 27];      // width, bottom, peak of the ToF opening (the sensor's cone stays under the roof)
switch_window = [16, 8, 21, 29];// switch opening: width, bottom, top of the straight sides, peak

/* ---------- Helpers ---------- */

module rrect(size, r) {
    offset(r) offset(-r) square(size, center = true);
}

module plate(size, t, r = corner_r) {
    linear_extrude(t) rrect(size, r);
}

// D shaft, flat toward -Y
module shaft_profile(d, flat) {
    intersection() {
        circle(d = d);
        translate([0, (d - flat) / 2]) square([d, flat], center = true);
    }
}

module motor_holes_2d() {
    // in the YZ plane of the wall (local x = chassis X, local y = chassis Z)
    for (sx = [-1, 1]) {
        translate([sx * shaft_x, shaft_z]) circle(d = mot_boss_d + 0.8);
        for (dz = [-1, 1]) translate([sx * shaft_x, shaft_z + dz * mot_hole_dx / 2]) circle(d = mot_hole_d);
    }
}

// Bridge for a battery tie, on the floor beside the battery: two posts and a bar between them.
// Origin at the bar's battery-side face, centred on the tie; the bar runs from y = 0 outward
// (+y). The tie comes down the battery's side, passes under the bar and goes back up its
// outer face, whose top edge is rounded. The bar spans only the tie's width, so it prints
// without support.
module batt_tie_bridge() {
    o = batt_tie[0] + 0.8;                                  // opening for the tie
    t = batt_bridge[1]; h = batt_bridge[2]; g = batt_bridge[3]; p = batt_bridge[4];
    for (sx = [-1, 1]) translate([sx > 0 ? o / 2 : -o / 2 - p, 0, 0]) cube([p, t, base_t + g + h]);
    translate([-o / 2 - 0.01, 0, base_t + g]) rotate([90, 0, 90]) linear_extrude(o + 0.02)
        hull() {
            square([t, h - 1]);
            square([0.01, h]);
            translate([t - 1, h - 1]) circle(1, $fn = 24);
        }
}

// The battery on its long edge, centred on the origin, bottom at z = 0 (no leads)
module batt_on_edge() {
    translate([0, 0, batt_up.z / 2]) rotate([90, 0, 0]) translate([0, 0, -batt.z / 2]) lipo(batt, leads = false);
}

// One battery tie at x = 0, for the assembly views: under the bridge on each side, over the
// top twice, its head on the driver (+y) side just above the bridge.
module batt_tie_model() {
    w = batt_tie[0]; t = batt_tie[1];
    top = base_t + batt_up.z;
    bar_top = base_t + batt_bridge[3] + batt_bridge[2];
    module seg(a, b) hull() for (q = [a, b]) translate([-w / 2, q[0], q[1]]) rotate([0, 90, 0]) cylinder(d = t, h = w, $fn = 8);
    color([0.92, 0.92, 0.9]) {
        for (sy = [-1, 1]) {
            f = batt_pos.y + sy * batt_up.y / 2;                                    // battery side
            out = f + sy * (batt_bridge[0] + batt_bridge[1] + 0.2 + t / 2);       // outer leg
            seg([f + sy * t / 2, top + t / 2], [f + sy * t / 2, base_t + t / 2]);  // inner leg
            seg([f + sy * t / 2, base_t + t / 2], [out, base_t + t / 2]);          // under the bar
            seg([out, base_t + t / 2], [out, bar_top]);
            seg([out, bar_top], [f + sy * 1.5 * t, top + 1.5 * t]);                // outer leg
        }
        for (k = [0.5, 1.5]) seg([batt_pos.y - batt_up.y / 2 - k * t, top + k * t], [batt_pos.y + batt_up.y / 2 + k * t, top + k * t]);
        // the head, against the battery's side
        translate([-w / 2 - 0.5, batt_pos.y + batt_up.y / 2 + t, bar_top + 0.5]) cube([w + 1, 3.8, 5.5]);
    }
}

// The battery's leads: out of its rear end, up over the rear-left motor, where the XT60 pair and
// the balance plug lie across the top of the motor by the switch
module batt_leads() {
    end = batt_pos.x - batt_up.x / 2;
    zc = base_t + batt_up.z / 2;
    xt = [-shaft_x + 13, 28, shaft_z + mot_d / 2 + 0.2];     // XT60 pair: battery-side end, centre y, bottom
    for (s = [-1, 1]) wire([[end, batt_pos.y, zc + s * 3], [end - 2, batt_pos.y + 2, zc + s * 3 + 4],
                            [end - 3, 12, xt.z + 6], [xt.x + 4, xt.y + s * 3, xt.z + 4], [xt.x, xt.y + s * 3, xt.z + 4]],
                           3.2, s > 0 ? "red" : "black");
    color("gold") translate([xt.x - 31, xt.y - 8, xt.z]) cube([31, 16, 8.2]);
    for (s = [-1, 1]) wire([[xt.x - 31, xt.y + s * 3, xt.z + 4], [xt.x - 36, xt.y + s * 3 + 6, xt.z + 3]], 2.4, s > 0 ? "red" : "black");
    bal = ["black", "white", "white", "red"];
    for (i = [0 : 3]) wire([[end, batt_pos.y + 6 + i * 1.2, base_t + batt_up.z - 4], [end - 2, batt_pos.y + 7 + i * 1.2, base_t + batt_up.z + 1],
                            [xt.x - 8, xt.y + 10 + i * 1.2, xt.z + 9.5], [xt.x - 16, xt.y + 14 + i * 1.2, xt.z + 3]], 1, bal[i]);
    color("white") translate([xt.x - 26, xt.y + 13, xt.z]) cube([10, 6, 5]);
}

// Bridge for a motor's tie, centred at the origin, spanning the saddle's gap along y. Its
// underside is a half-round across the tie, lowest at the can's lowest point, so the tie runs
// over a smooth curve; its top is flat.
module motor_tie_bridge() {
    w = mot_bridge[1] - mot_bridge[0];
    r = w / 2;
    top = mot_can_low + mot_bridge[2];
    translate([0, saddle[2] / 2 + 0.01, 0]) rotate([90, 0, 0]) linear_extrude(saddle[2] + 0.02)
        intersection() {
            union() {
                translate([0, mot_can_low + r]) circle(r, $fn = 48);
                translate([-r, mot_can_low + r]) square([w, top - mot_can_low - r]);
            }
            translate([-r, mot_can_low]) square([w, top - mot_can_low]);
        }
}

// Zip tie round a motor can, at the motor's axis (x = 0, y = 0): over the can, down its sides
// and straight across under it, below the two bridges. For the assembly views.
module motor_tie() {
    w = mot_tie[0]; t = mot_tie[1];
    r = mot_can_d / 2 + t / 2 + 0.1;
    color([0.92, 0.92, 0.9]) {
        translate([0, w / 2, shaft_z]) rotate([90, 0, 0]) linear_extrude(w) difference() {
            circle(r + t / 2, $fn = 64);
            circle(r - t / 2, $fn = 64);
            translate([-r - 1, -r - 1]) square([2 * r + 2, r + 1]);
        }
        z0 = mot_can_low - t;                               // under the bridges, level with the can's bottom
        for (dx = [-1, 1]) translate([dx * r - t / 2, -w / 2, z0]) cube([t, w, shaft_z - z0]);
        translate([-r - t / 2, -w / 2, z0]) cube([2 * r + t, w, t]);
    }
}

// standoffs: d5 posts with a pilot hole, at holes (already in chassis xy)
module standoffs(holes, h, d = 5) {
    for (p = holes) translate([p.x, p.y, 0]) cylinder(d = d, h = base_t + h);
}
module standoff_pilots(holes, h, pilot, depth = 7) {
    for (p = holes) translate([p.x, p.y, base_t + h - depth]) cylinder(d = pilot, h = depth + 1, $fn = 20);
}

function placed(pos, rot, holes) = [for (h = holes) pos + [cos(rot) * h.x - sin(rot) * h.y, sin(rot) * h.x + cos(rot) * h.y]];

mdd_hole_xy  = [for (i = [0, 1]) each placed(mdd_pos[i], mdd_rot[i], mdd3a_holes())];
pico_hole_xy = placed(pico_pos, pico_rot, pico_holes());
pi_hole_xy   = [for (h = pi_holes) pi_xy(h)];
imu_hole_xy  = placed(imu_pos, 90, qt_holes);

/* ---------- ToF bracket ---------- */

// z = 0 is the base top. Plate local frame: x = out of the outer face, z = up the plate.
module tof_frame() {
    translate([tof_x, 0, 0]) rotate([0, -tof_tilt, 0]) children();
}

module tof_bracket() {
    difference() {
        union() {
            tof_frame() {
                translate([-tof_plate.x, -tof_plate.y / 2, -1]) cube(tof_plate + [0, 0, 1]);
                for (h = qt_holes) translate([0, h.x, tof_c + h.y]) rotate([0, 90, 0])
                    cylinder(d = 5, h = qt_standoff);
            }
            // gussets back to the base plate
            for (sy = [-1, 1]) hull() {
                tof_frame() translate([-tof_plate.x, sy * (tof_plate.y / 2 - 1) - 1, 0]) cube([0.01, 2, 18]);
                translate([tof_x - tof_plate.x - 12, sy * (tof_plate.y / 2 - 1) - 1, 0]) cube([12, 2, 0.01]);
            }
        }
        tof_frame() for (h = qt_holes) translate([qt_standoff + 1, h.x, tof_c + h.y]) rotate([0, -90, 0])
            cylinder(d = m25_tap_d, h = qt_standoff + tof_plate.x + 2);
        translate([0, 0, -10]) cube([400, 400, 20], center = true);   // trim below the base top
    }
}

// i = 0 front, 1 rear (mirrored)
module tof_place(i) {
    mirror([i, 0, 0]) translate([0, tof_y[i], base_t]) children();
}

/* ---------- Base ---------- */

module base() {
    difference() {
        union() {
            plate([body_l, body_w], base_t);

            // motor walls with corner bosses at the ends
            for (sy = [-1, 1]) {
                translate([-body_l / 2 + boss, sy > 0 ? wall_y : -wall_y - wall_t, 0])
                    cube([body_l - 2 * boss, wall_t, wall_h]);
            }
            for (p = boss_xy) translate([p.x - boss / 2, p.y - boss / 2, 0]) cube([boss, boss, wall_h]);

            // split saddles under the motor cans, the tie's gap in the middle
            for (sx = [-1, 1], sy = [-1, 1], h = [-1, 1])
                translate([sx * shaft_x - saddle[0] / 2, sy * mot_tie_y + (h < 0 ? -saddle[1] / 2 : saddle[2] / 2), 0])
                    cube([saddle[0], (saddle[1] - saddle[2]) / 2, shaft_z]);

            // bridges across each saddle's gap, one each side of the can, for the tie to pass under
            for (sx = [-1, 1], sy = [-1, 1], dx = [-1, 1])
                translate([sx * shaft_x + dx * (mot_bridge[0] + mot_bridge[1]) / 2, sy * mot_tie_y, 0]) motor_tie_bridge();

            // board standoffs
            standoffs(pi_hole_xy, pi_standoff);
            standoffs(mdd_hole_xy, mdd_standoff);
            standoffs(pico_hole_xy, pico_standoff, 4.5);
            // Mini560 bay, open in the middle of each end for its leads
            translate([buck_pos.x, buck_pos.y, base_t]) rotate(buck_rot) difference() {
                translate([0, 0, buck_bay[1] / 2]) cube([buck_size().x + 0.6 + 2 * buck_bay[0], buck_size().y + 0.6 + 2 * buck_bay[0], buck_bay[1]], center = true);
                cube([buck_size().x + 0.6, buck_size().y + 0.6, 3 * buck_bay[1]], center = true);
                cube([buck_size().x - 6, buck_size().y + 10, 3 * buck_bay[1]], center = true);
            }
            standoffs(imu_hole_xy, imu_standoff);

            // ToF sensor brackets, switch panel
            for (i = [0, 1]) tof_place(i) tof_bracket();
            switch_panel();

            // wire holders
            for (x = lip_x) translate([x, harness_y[1] - 0.6 - lip[1], 0]) harness_lip();
            for (p = tie_posts) translate([p.x, p.y, 0]) tie_post(p[2]);

            // battery: a tie bridge on each side for each tie, and a low stop at each end
            for (sx = [-1, 1], sy = [-1, 1])
                translate([batt_pos.x + sx * batt_tie_x, batt_pos.y + sy * (batt_up.y / 2 + batt_bridge[0]), 0])
                    mirror([0, sy < 0 ? 1 : 0, 0]) batt_tie_bridge();
            for (sx = [-1, 1]) translate([batt_pos.x + sx * (batt_up.x / 2 + 0.5 + batt_stop[0] / 2), batt_pos.y, 0])
                translate([-batt_stop[0] / 2, -batt_stop[1] / 2, 0]) cube([batt_stop[0], batt_stop[1], base_t + batt_stop[2]]);
        }
        for (sx = [-1, 1], sy = [-1, 1]) translate([sx * shaft_x, 0, shaft_z]) rotate([90, 0, 0])
            cylinder(d = mot_can_d + 0.6, h = 2 * wall_y - 2 * mot_gear_l, center = true);

        // motor shaft and screw holes through both walls, screws countersunk on the outside
        for (sy = [-1, 1])
            translate([0, sy > 0 ? wall_y - 1 : -wall_y - wall_t - 1, 0])
                rotate([-90, 0, 0]) mirror([0, 1, 0]) linear_extrude(wall_t + 2) motor_holes_2d();
        for (sx = [-1, 1], sy = [-1, 1], dz = [-1, 1])
            translate([sx * shaft_x, sy * (wall_y + wall_t + 0.01), shaft_z + dz * mot_hole_dx / 2])
                rotate([sy * 90, 0, 0]) cylinder(d1 = 6.4, d2 = 0, h = 3.2, $fn = 24);

        // magnet pockets in the boss tops
        for (p = magnet_xy) translate([p.x, p.y, wall_h - magnet[1] - 0.2]) cylinder(d = magnet[0] + 0.3, h = magnet[1] + 1);
        // bumper screw pilots in all four bosses
        for (p = boss_xy) translate([sign(p.x) * (body_l / 2 - 12), p.y, bumper_screw_z]) rotate([0, 90, 0])
            translate([0, 0, p.x > 0 ? 0 : -13]) cylinder(d = screw_tap_d, h = 13);

        // board pilots
        standoff_pilots(pi_hole_xy, pi_standoff, m25_tap_d);
        standoff_pilots(mdd_hole_xy, mdd_standoff, m25_tap_d);
        standoff_pilots(pico_hole_xy, pico_standoff, m2_tap_d, 5);
        standoff_pilots(imu_hole_xy, imu_standoff, m25_tap_d, 6);

    }
}

// Rear panel left of the rear ToF, joined to the corner boss, with the toggle
// switch through it (6.2 mm hole, nut on the outside)
module switch_panel() {
    x0 = -body_l / 2;
    y1 = wall_y + wall_t - boss + 0.01;
    difference() {
        union() {
            translate([x0, y1 - switch_panel.y, 0]) cube([switch_panel.x, switch_panel.y, base_t + switch_panel.z]);
            // gusset forward, below the switch
            translate([x0, switch_pos[0] - 1, 0]) hull() {
                cube([switch_panel.x, 2, switch_pos[1] - 8]);
                cube([16, 2, base_t]);
            }
        }
        translate([x0 - 1, switch_pos[0], switch_pos[1]]) rotate([0, 90, 0]) cylinder(d = 6.4, h = switch_panel.x + 2);
        // tab of the switch's anti-rotation washer
        translate([x0 - 1, switch_pos[0] - 1, switch_pos[1] + 5.5]) cube([switch_panel.x + 2, 2, 2.5]);
    }
}

/* ---------- Wire holders ---------- */

// Rib along the run with a lip overhanging toward -y; the lip's underside is 45 deg so it
// prints without support. Origin at the rib's -y face, mid-length, on the plate bottom.
module harness_lip() {
    translate([-lip[0] / 2, 0, 0]) cube([lip[0], lip[1], base_t + lip[2]]);
    hull() {
        translate([-lip[0] / 2, -lip[3], base_t + lip[2] - 2]) cube([lip[0], lip[3] + lip[1], 2]);
        translate([-lip[0] / 2, 0, base_t + lip[2] - 2 - lip[3]]) cube([lip[0], lip[1], 0.01]);
    }
}

// Post with a cap; a zip tie round post and bundle sits under the cap. Cone under the cap
// keeps the overhang printable.
module tie_post(h) {
    cylinder(d = post_d[0], h = base_t + h - 2, $fn = 24);
    translate([0, 0, base_t + h - 2 - (post_d[1] - post_d[0]) / 2])
        cylinder(d1 = post_d[0], d2 = post_d[1], h = (post_d[1] - post_d[0]) / 2, $fn = 24);
    translate([0, 0, base_t + h - 2]) cylinder(d = post_d[1], h = 2, $fn = 24);
}

/* ---------- Shell ---------- */

module shell_station(s, grow = 0, z0 = shell_z0) {
    hw = s[1] + grow; top = s[2] + grow; r = s[3] + grow;
    translate([s[0], 0, 0]) rotate([90, 0, 90]) linear_extrude(0.01, center = true) intersection() {
        hull() {
            translate([-hw, z0]) square([2 * hw, 0.01]);
            for (sy = [-1, 1]) translate([sy * (hw - r), top - r]) circle(r = r);
        }
        translate([-hw, z0]) square([2 * hw, top - z0]);
    }
}

module shell_solid(grow = 0, z0 = shell_z0) {
    n = len(shell_stations);
    hull() for (i = [0 : n - 1]) let(s = shell_stations[i])
        shell_station([s[0] + (i == 0 ? grow : i == n - 1 ? -grow : 0), s[1], s[2], s[3]], grow, z0);
}

// corner post (full height, joined to the roof) over a boss, with the magnet pocket and a skirt down the boss's inner faces
module shell_corner(p) {
    sx = sign(p.x); sy = sign(p.y);
    ix = p.x - sx * (boss / 2 + skirt[2]);          // boss inner faces, plus clearance
    iy = p.y - sy * (boss / 2 + skirt[2]);
    wy = sy * (wall_y - skirt[2]);                  // wall inner face
    intersection() {
        shell_solid();
        translate([min(ix - sx * skirt[0], p.x + sx * 6), min(iy - sy * skirt[0], p.y + sy * 6), shell_z0])
            cube([abs(ix - sx * skirt[0] - p.x - sx * 6), abs(iy - sy * skirt[0] - p.y - sy * 6), shell_top - shell_z0]);   // full-height post: fuses with the roof and both walls
    }
    translate([0, 0, shell_z0 - skirt[1]]) linear_extrude(skirt[1] + 0.01) {
        translate([min(ix, ix - sx * skirt[0]), min(iy - sy * skirt[0], wy)])
            square([skirt[0], abs(wy - iy + sy * skirt[0])]);
        translate([min(ix - sx * skirt[0], p.x + sx * (boss / 2 - 0.5)), min(iy, iy - sy * skirt[0])])
            square([abs(p.x + sx * (boss / 2 - 0.5) - ix + sx * skirt[0]), skirt[0]]);
    }
}

// Display tray, in chassis coordinates: a ring round the board on the four standoffs, with
// C-clips that grip the PCB's long edges (a pad under, a lip over the 1 mm strip outside the
// glass) and stops at the ends. Prints flat on its underside.
module disp_rect(a, b, z0, h, grow = 0) {
    p = disp_xy(a); q = disp_xy(b);
    translate([min(p.x, q.x) - grow, min(p.y, q.y) - grow, z0]) cube([abs(p.x - q.x) + 2 * grow, abs(p.y - q.y) + 2 * grow, h]);
}

module disp_clip(p) {
    e = disp_xy(p);
    sy = p.y < disp_mid.y ? 1 : -1;              // outward, in chassis y
    z0 = disp_frame_z + disp_frame[1];
    b = disp_back_z;
    f = disp_back_z + disp_pcb_t;
    c = disp_clear;
    translate([e.x - 2, e.y, 0]) mirror([0, sy < 0 ? 1 : 0, 0]) rotate([90, 0, 90]) linear_extrude(4)
        polygon([[c + 1.6, z0 - 0.01], [c + 1.6, f + 1.2], [c, f + 1.2], [-0.7, f + 0.8], [-0.7, f + 0.1], [c, f + 0.1],
                 [c, b], [-1.0, b], [-1.0, b - 0.6], [c, b - 1.9], [c, z0 - 0.01]]);
}

module disp_stop(p) {
    e = disp_xy(p);
    sx = p.x < disp_mid.x ? -1 : 1;              // outward, in chassis x
    z0 = disp_frame_z + disp_frame[1];
    translate([e.x + sx * disp_clear + (sx > 0 ? 0 : -1.2), e.y - 1, z0 - 0.01]) cube([1.2, 2, disp_back_z + disp_pcb_t - z0]);
}

module display_tray() {
    w = disp_frame[0];
    c = disp_clear;
    difference() {
        union() {
            difference() {
                disp_rect([0, -1], [63.2, 30.2], disp_frame_z, disp_frame[1], c + w);
                disp_rect([0, -1], [63.2, 30.2], disp_frame_z - 1, disp_frame[1] + 2, c);
            }
            for (p = disp_clips) disp_clip(p);
            for (p = disp_stops) disp_stop(p);
        }
        for (p = disp_hole_xy) translate([p.x, p.y, disp_frame_z - 1]) cylinder(d = 2.8, h = 10, $fn = 20);
        // thinner ring under the USB-C plug's moulding
        disp_rect([disp_usb_x - 7, -1], [disp_usb_x + 7, -1 - c - w - 1], disp_frame_z + 1, 5);
    }
}

// Opening through the lid round the whole board: the glass stands up into it, flush with the lid's
// top, and the clips and stops sit inside it, level with or below the surface.
module disp_cut() {
    disp_rect([0, -1], [63.2, 30.2], disp_top - 1, shell_t + 2, disp_open);
}

module shell() {
    difference() {
        union() {
            difference() {
                shell_solid();
                shell_solid(-shell_t, shell_z0 - 1);
            }
            for (p = boss_xy) shell_corner(p);
            // posts the display tray screws up into: they grow up from the bed when the lid prints upside down
            if (disp) for (p = disp_hole_xy) translate([p.x, p.y, disp_frame_z + disp_frame[1]]) difference() {
                cylinder(d = disp_post_d, h = disp_top - disp_frame_z - disp_frame[1] + 1, $fn = 32);
                translate([0, 0, -1]) cylinder(d = disp_pilot[0], h = disp_pilot[1] + 1, $fn = 20);
            }
        }
        if (disp) disp_cut();
        // keep inside the body outline
        translate([0, 0, shell_z0 + 1]) difference() {
            translate([0, 0, 50]) cube([3 * body_l, 3 * body_w, 100], center = true);
            translate([0, 0, -1]) plate([body_l, body_w], 102);
        }
        // magnet pockets from below
        for (p = magnet_xy) translate([p.x, p.y, shell_z0 - 1]) cylinder(d = magnet[0] + 0.3, h = magnet[1] + 1.2);
        // with the display over the Pi, the Pi's vents go in the side wall instead: upright slots
        if (disp) for (i = [-3 : 3]) translate([disp_c.x + i * 8 - 1.5, -body_w / 2 - 1, shell_z0 + 8]) cube([3, 8, 16]);
        // vents over the Pi and the rear motor driver (the display window is over the front one)
        translate([0, 0, shell_z0 + 5]) linear_extrude(100) for (i = [-3 : 3]) {
            if (!disp) translate([12 + i * 7, -44]) rrect([3, 40], 1.4);
            translate([-26.6 + i * 6, 48]) rrect([3, 30], 1.4);
        }
    }
}

/* ---------- Bumper (TPU 90A) ---------- */

// Front and rear bumpers, each across its end of the base ahead of that
// end's ToF; vertical cells make them squash on impact. Two M3 x 16 through
// each into its corner bosses. The rear one has a window round the main
// switch, whose nut and lever stand out past the panel. Both openings have
// 45 deg pointed tops, so the bumper prints standing without bridging.
// Built at the front (+X); the rear one is mirrored.

// Opening through the bumper, centred on y: straight sides from z0 to z1, then a 45 deg roof
module bumper_opening(y, w, z0, z1) {
    x0 = body_l / 2;
    translate([x0 - 1, y, 0]) rotate([90, 0, 90]) linear_extrude(bumper_d + 2)
        polygon([[-w / 2, z0], [w / 2, z0], [w / 2, z1], [0, z1 + w / 2], [-w / 2, z1]]);
}

module bumper_body(tof_sensor_y, switch_cut = false) {
    x0 = body_l / 2;
    difference() {
        translate([0, 0, bumper_z[0]]) linear_extrude(bumper_z[1] - bumper_z[0]) intersection() {
            rrect([body_l + 2 * bumper_d, body_w], corner_r + bumper_d);
            translate([x0, -body_w / 2]) square([bumper_d, body_w]);
        }
        // cells, clear of the screws and the switch window
        for (y = [-body_w / 2 + 5 : 5 : body_w / 2 - 5])
            if (abs(abs(y) - (wall_y + wall_t - boss / 2)) > 5 &&
                (!switch_cut || abs(y - switch_pos[0]) > switch_window[0] / 2 + 3))
                translate([x0 + bumper_d / 2, y, bumper_z[0] - 1]) cylinder(d = 3.2, h = 40, $fn = 6);
        // ToF window
        bumper_opening(tof_sensor_y, tof_window[0], tof_window[1], tof_window[2] - tof_window[0] / 2);
        // window round the switch's nut and lever
        if (switch_cut) bumper_opening(switch_pos[0], switch_window[0], switch_window[1], switch_window[2]);
        // screws into the corner bosses, heads in a counterbore
        for (sy = [-1, 1]) translate([x0 - 1, sy * (wall_y + wall_t - boss / 2), bumper_screw_z]) rotate([0, 90, 0]) {
            cylinder(d = screw_clr_d, h = bumper_d + 2, $fn = 20);
            translate([0, 0, bumper_d - 1.5]) cylinder(d = 6.2, h = 3, $fn = 24);
        }
    }
}

module bumper()      { bumper_body(tof_y[0]); }
module bumper_rear() { mirror([1, 0, 0]) bumper_body(tof_y[1], switch_cut = true); }

/* ---------- Wheel (TPU 90A) ---------- */

rim_r = wheel_d / 2 - lug_h;

module chevron_lug() {
    // one V-shaped lug on the rim surface; local x = radial, z = axial
    bar = (wheel_w / 2) / cos(lug_angle) + lug_w / 2;
    for (s = [-1, 1])
        translate([rim_r - 2, 0, wheel_w / 2])
            rotate([s * lug_angle, 0, 0])
                translate([0, -lug_w / 2, s > 0 ? 0 : -bar])
                    cube([lug_h + 2, lug_w, bar]);
}

module spoke_2d() {
    // curved spoke from hub to rim; the curve lets TPU flex a little
    steps = 10;
    for (i = [0 : steps - 1]) hull() {
        for (j = [i, i + 1]) {
            t = j / steps;
            r = hub_d / 2 - 1 + t * (rim_r - rim_t - hub_d / 2 + 2);
            a = 40 * sin(t * 180);
            rotate(a) translate([r, 0]) circle(d = spoke_t, $fn = 16);
        }
    }
}

module wheel() {
    difference() {
        union() {
            // rim with tread lugs and sidewall bands
            difference() {
                cylinder(r = rim_r, h = wheel_w, $fn = 128);
                translate([0, 0, -1]) cylinder(r = rim_r - rim_t, h = wheel_w + 2, $fn = 128);
            }
            intersection() {
                for (i = [0 : lug_count - 1]) rotate(i * 360 / lug_count) chevron_lug();
                translate([0, 0, 0.6]) cylinder(r = wheel_d / 2, h = wheel_w - 1.2, $fn = 128);
            }
            // hub
            cylinder(d = hub_d, h = wheel_w);
            // dished spokes
            translate([0, 0, dish]) linear_extrude(wheel_w - dish)
                for (i = [0 : spoke_count - 1]) rotate(i * 360 / spoke_count) spoke_2d();
        }

        // blind D bore from the inner face (z = 0 faces the motor)
        translate([0, 0, -1]) linear_extrude(bore_l + 2) shaft_profile(bore_d, bore_flat);
        // M3 grub screw onto the flat: nut slot open at the inner face, screw hole out through the tread
        translate([-3, -5.6, -1]) cube([6, 2.6, grub_z + 4.2]);
        translate([0, 0, grub_z]) rotate([90, 0, 0]) cylinder(d = 3.2, h = wheel_d, $fn = 20);

        // circumferential sipes between lugs for extra grip texture
        for (i = [0 : lug_count - 1]) rotate((i + 0.5) * 360 / lug_count)
            translate([rim_r - 0.6, -0.4, 2]) cube([1, 0.8, wheel_w - 4]);
    }
}

/* ---------- Assembly preview ---------- */

module motor(cable = true) {
    jga25_enc_motor(mot_d, mot_gear_l, mot_can_d, mot_can_l, mot_enc_l, enc_plug, mot_boss_d, mot_boss_h,
                    mot_shaft_d, mot_shaft_flat, mot_shaft_len, mot_hole_dx, mot_hole_d, cable);
}

module screw(d, l, head_d) {
    // shank pointing down -Z from the underside of the head at z = 0
    color("dimgray") {
        cylinder(d = head_d, h = d * 0.6);
        translate([0, 0, -l]) cylinder(d = d, h = l, $fn = 16);
    }
}

module board_screws(holes, z, d, l, head) {
    for (p = holes) translate([p.x, p.y, z]) screw(d, l, head);
}

// the sensor boards on their brackets
module tof_board(i) {
    tof_place(i) tof_frame() translate([qt_standoff, 0, tof_c]) rotate([0, 90, 0]) rotate(90) children();
}

// Parts left out of a picture, by name: the build guide's in-car pictures show only what's in by
// that step. Names: switch, mdd, pico, buck, motors, wheels, pi, dongle, pico_usb, imu, tof, battery, display
hide = [];
function shown(n) = len([for (h = hide) if (h == n) 1]) == 0;

// Build order used by the step-by-step assembly pictures
STEP_SWITCH  = 1;   // main switch through the rear panel (before the rear-left motor blocks it)
STEP_DRIVERS = 2;   // motor drivers (wired on the bench), Pico, regulator
STEP_MOTORS  = 3;   // motors bolted to the base walls, with their hold-down ties
STEP_PI      = 4;   // Pi, IMU, ToF sensors
STEP_BATTERY = 5;   // LiPo on its edge, tied down
STEP_DISPLAY = 6;   // optional dashboard on its standoffs
STEP_WHEELS  = 7;   // wheels and bumpers
STEP_SHELL   = 8;   // shell on its magnets

// e    = explode distance for the exploded view (0 = assembled)
// step = show only steps <= step, with the parts of `step` lifted out
//        and their screws shown; 99 shows everything, 98 everything but the lid
module assembly(e = 0, step = 99) {
    lift = 45;  // how far the current step's parts float above/out
    function off(s, k) = step == 99 ? k * e : (s == step ? lift : 0);
    show = function(s) s <= step && !(step == 98 && s == STEP_SHELL);
    screws = function(s) step == s;

    color("lightsteelblue") base();
    if (step == 0) color([0.75, 0.75, 0.8]) for (p = magnet_xy) translate([p.x, p.y, wall_h + 25]) magnet(magnet[0], magnet[1]);

    if (show(STEP_SHELL)) translate([0, 0, off(STEP_SHELL, 4)]) {
        color("tomato", step == STEP_SHELL ? 1 : 0.55) shell();
        for (p = magnet_xy) translate([p.x, p.y, shell_z0 - 0.2]) magnet(magnet[0], magnet[1]);
        // display on its tray, hung from posts under the lid: it travels with the lid
        if (disp && shown("display")) {
            color([0.25, 0.25, 0.28]) display_tray();
            translate([disp_c.x, disp_c.y, disp_face_z]) rotate([180, 0, 0])
                translate([-disp_mid.x, -disp_mid.y, 0]) crowpanel(disp_glass_t, disp_pcb_t);
        }
    }

    for (sx = [-1, 1], sy = [-1, 1]) {
        translate([sx * shaft_x, sy * wall_y, shaft_z])
            mirror([0, sy < 0 ? 1 : 0, 0]) {
                if (show(STEP_MOTORS) && shown("motors")) {
                    translate(step == 99 ? [0, -0.5 * e, 0] : [0, 0, off(STEP_MOTORS, 0)]) motor();
                    // countersunk M3 x 8 from the outside of the wall into the gearbox face
                    if (screws(STEP_MOTORS)) for (dz = [-1, 1])
                        translate([0, wall_t + 20, dz * mot_hole_dx / 2]) rotate([-90, 0, 0]) screw(3, 8, 6);
                }
                if (show(STEP_WHEELS) && shown("wheels")) color("dimgray")
                    translate([0, wall_t + wheel_gap + (step == 99 ? 1.2 * e : off(STEP_WHEELS, 0)), 0])
                        rotate([-90, 0, 0]) wheel();
            }
    }

    // main switch: it goes in from inside, before the rear-left motor, whose can stands 21 mm off
    // the panel (the switch is 24 mm long from bushing tip to lugs)
    if (show(STEP_SWITCH) && shown("switch")) translate([0, 0, off(STEP_SWITCH, 0)])
        translate([-body_l / 2 + switch_panel.x, switch_pos[0], switch_pos[1]]) rotate([0, -90, 0]) rotate(90) toggle_switch(switch_panel.x);
    if (show(STEP_MOTORS) && shown("motors")) translate([0, 0, step == 99 ? 0 : off(STEP_MOTORS, 0)])
        for (sx = [-1, 1], sy = [-1, 1]) translate([sx * shaft_x, sy * mot_tie_y, 0]) motor_tie();

    // bought-in components (models in components.scad)
    if (show(STEP_DRIVERS)) translate([0, 0, off(STEP_DRIVERS, 0.5)]) {
        if (shown("mdd")) for (i = [0, 1]) translate([mdd_pos[i].x, mdd_pos[i].y, base_t + mdd_standoff]) rotate(mdd_rot[i]) mdd3a();
        if (shown("pico")) translate([pico_pos.x, pico_pos.y, base_t + pico_standoff]) rotate(pico_rot) pico();
        if (shown("buck")) translate([buck_pos.x, buck_pos.y, base_t + 0.5]) rotate(buck_rot) buck();   // on foam tape
        if (screws(STEP_DRIVERS)) {
            board_screws(mdd_hole_xy, base_t + mdd_standoff + 25, 2.5, 6, 4.5);
            board_screws(pico_hole_xy, base_t + pico_standoff + 25, 2, 5, 3.8);
        }
    }
    if (show(STEP_PI)) translate([0, 0, off(STEP_PI, 1)]) {
        if (shown("pi")) translate([0, 0, base_t + pi_standoff]) pi_frame() pi4(pi_board, pi_holes);
        // the Pico's cable in the inner USB stack
        if (shown("pico_usb")) translate([pi_usb_x, pi_t.y - 9, pi_usb_z + 11.5]) rotate(180) usb_plug_ra();
        if (shown("imu")) translate([imu_pos.x, imu_pos.y, base_t + imu_standoff]) rotate(90) mpu6050(qt_board, qt_holes);
        if (shown("tof")) for (i = [0, 1]) tof_board(i) vl53l1x(qt_board, qt_holes);
        if (screws(STEP_PI)) {
            board_screws(pi_hole_xy, base_t + pi_standoff + 30, 2.5, 6, 4.5);
            board_screws(imu_hole_xy, base_t + imu_standoff + 20, 2.5, 6, 4.5);
            for (i = [0, 1]) tof_board(i) for (h = qt_holes) translate([h.x, h.y, pcb_thickness() + 15]) screw(2.5, 6, 4.5);
        }
    }
    if (show(STEP_BATTERY) && shown("battery")) translate([0, 0, off(STEP_BATTERY, 2)]) {
        translate([batt_pos.x, batt_pos.y, base_t]) batt_on_edge();
        for (sx = [-1, 1]) translate([batt_pos.x + sx * batt_tie_x, 0, 0]) batt_tie_model();
        batt_leads();
    }
    // front bumper out along +X, rear along -X
    if (show(STEP_WHEELS) && shown("wheels")) for (sx = [1, -1]) translate([sx * (step == 99 ? 1.8 * e : off(STEP_WHEELS, 0)), 0, 0]) {
        color([0.3, 0.3, 0.32]) if (sx > 0) bumper(); else bumper_rear();
        if (screws(STEP_WHEELS)) for (p = boss_xy) if (sign(p.x) == sx)
            translate([sx * (body_l / 2 + bumper_d + 20), p.y, bumper_screw_z]) rotate([0, sx * 90, 0]) screw(3, 16, 5.5);   // shank toward the car
    }
}

/* ---------- Part select ---------- */

if (part == "assembly") assembly();
else if (part == "exploded") assembly(explode);
else if (part == "step") assembly(step = step);
else if (part == "layout") assembly(step = 98);      // everything but the lid, for docs/images/layout.png
else if (part == "base")   base();
else if (part == "shell")  translate([0, 0, shell_top]) rotate([180, 0, 0]) shell();   // upside down for printing
else if (part == "display_tray") translate([0, 0, -disp_frame_z]) display_tray();
else if (part == "bumper") translate([0, 0, -bumper_z[0]]) bumper();
else if (part == "bumper_rear") translate([0, 0, -bumper_z[0]]) bumper_rear();
else if (part == "wheel")  translate([0, 0, wheel_w]) rotate([180, 0, 0]) wheel();  // outer face down for printing
