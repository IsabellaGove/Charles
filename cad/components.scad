// Visual models of the bought-in parts, used only by the assembly views in
// car.scad. Shapes and colours follow the real parts; outer sizes are passed
// in from car.scad so the models always match the bays they sit in.

$fn = 32;

pcb_t = 1.6;
function pcb_thickness() = pcb_t;   // for files that `use` this one

/* ---------- Helpers ---------- */

// rounded box, centred in XY, bottom at z = 0
module rbox(size, r) {
    hull() for (x = [-1, 1], y = [-1, 1])
        translate([x * (size.x / 2 - r), y * (size.y / 2 - r), 0]) cylinder(r = r, h = size.z);
}

// flexible lead through a list of points
module wire(points, d, c) {
    color(c) for (i = [0 : len(points) - 2]) hull() {
        translate(points[i]) sphere(d = d, $fn = 12);
        translate(points[i + 1]) sphere(d = d, $fn = 12);
    }
}

module label(t, size, c = "white") {
    color(c) linear_extrude(0.2)
        text(t, size = size, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
}

module pcb(size, c, holes = [], hole_d = 3.2) {
    color(c) difference() {
        rbox([size.x, size.y, pcb_t], 1.5);
        for (h = holes) translate([h.x, h.y, -1]) cylinder(d = hole_d, h = pcb_t + 2);
    }
}

// screw terminal block, n ways at 5 mm pitch, wire entries facing -y
module terminal(n, c = "dodgerblue") {
    w = 5 * n;
    color(c) difference() {
        translate([-w / 2, -4, 0]) cube([w, 8, 10]);
        for (i = [0 : n - 1]) translate([-w / 2 + 2.5 + 5 * i, -5, 3]) cube([3, 5, 3.5]);
    }
    color("silver") for (i = [0 : n - 1]) translate([-w / 2 + 2.5 + 5 * i, 1, 10])
        difference() { cylinder(d = 3.6, h = 0.4); translate([-0.3, -2, 0]) cube([0.6, 4, 1]); }
}

module cap(d, h) {
    color([0.1, 0.1, 0.35]) cylinder(d = d, h = h - 0.4);
    color("silver") translate([0, 0, h - 0.4]) cylinder(d = d - 0.6, h = 0.4);
}

module chip(size) {
    color([0.12, 0.12, 0.12]) translate([-size.x / 2, -size.y / 2, 0]) cube(size);
}

module led(c) { color(c) cube([1.6, 0.8, 0.6], center = true); }

/* ---------- JGA25-370 metal gear motor ---------- */

// gearbox face at y = 0, shaft along +Y, body toward -Y, axis at x = z = 0
module jga25_motor(d, gear_l, can_d, can_l, term_l, boss_d, boss_h, shaft_d, shaft_flat, shaft_len,
                   hole_dx, hole_d, leads = true) {
    // gearbox with its face screw holes
    color([0.78, 0.78, 0.8]) difference() {
        rotate([90, 0, 0]) cylinder(d = d, h = gear_l);
        for (sz = [-1, 1]) translate([0, 1, sz * hole_dx / 2]) rotate([90, 0, 0]) cylinder(d = hole_d - 0.5, h = 5);   // above and below the shaft
        for (y = [-gear_l * 0.35, -gear_l * 0.7]) translate([0, y, 0]) rotate([90, 0, 0])   // plate seams
            difference() { cylinder(d = d + 1, h = 0.5, center = true); cylinder(d = d - 0.6, h = 1, center = true); }
    }
    // bearing boss and D shaft
    color([0.85, 0.85, 0.87]) rotate([-90, 0, 0]) cylinder(d = boss_d, h = boss_h);
    color("silver") rotate([-90, 0, 0]) linear_extrude(boss_h + shaft_len) intersection() {
        circle(d = shaft_d);
        translate([0, (shaft_d - shaft_flat) / 2]) square([shaft_d, shaft_flat], center = true);
    }
    // 370 can, black end cap, solder tabs
    translate([0, -gear_l, 0]) {
        color([0.6, 0.6, 0.63]) rotate([90, 0, 0]) cylinder(d = can_d, h = can_l - 3);
        color([0.12, 0.12, 0.12]) translate([0, -(can_l - 3), 0]) rotate([90, 0, 0]) cylinder(d = can_d - 4, h = 3);
        translate([0, -can_l / 2, can_d / 2 - 0.1]) rotate([0, 0, 90]) label("JGA25-370", 2.2, [0.25, 0.25, 0.25]);
    }
    if (term_l > 0) for (s = [-1, 1]) {
        tab = [s * 5, -gear_l - can_l - term_l / 2, 0];
        color("goldenrod") translate(tab - [1.2, term_l / 2, 0.3]) cube([2.4, term_l, 0.6]);
        if (leads) wire([tab, tab + [0, -4, 2], tab + [s * 2, -8, 6]], 1.4, s > 0 ? "red" : "black");
    }
}

/* ---------- LiPo pack ---------- */

module lipo(size, label_rot = 0, cells = 3, folded = false, leads = true) {
    end = -size.x / 2;
    color([0.1, 0.1, 0.1]) rbox(size, 3);
    translate([0, 0, size.z]) {
        color("firebrick") linear_extrude(0.1) square([size.x - 24, size.y - 8], center = true);
        rotate(label_rot) {
            translate([0, 4, 0.1]) label("OVONIC", 6);
            translate([0, -6, 0.1]) label(str(cells, "S ", cells * 3.7, "V 2200mAh 50C"), 2.8);
        }
    }
    bal = [for (i = [0 : cells]) i == 0 ? "black" : i == cells ? "red" : "white"];
    if (!leads) {
    } else if (folded) {
        // leads bent up over the end, XT60 and balance plug lying on top
        for (s = [-1, 1]) wire([[end, s * 3, size.z / 2], [end - 3, s * 3, size.z / 2 + 2], [end - 3.5, s * 3, size.z + 3],
                                [end + 3, s * 3, size.z + 5.5]], 3.2, s > 0 ? "red" : "black");
        color("gold") translate([end + 3, -4, size.z + 2]) cube([16, 8, 8]);
        for (i = [0 : cells]) wire([[end, 10 + i * 1.2, size.z - 4], [end - 2, 10 + i * 1.2, size.z],
                                    [end + 5, 10 + i * 1.2, size.z + 3]], 1, bal[i]);
        color("white") translate([end + 5, 9, size.z + 0.5]) cube([5 + 2.5 * cells, 6, 5]);
    } else {
        // main leads to a yellow XT60
        for (s = [-1, 1]) wire([[end, s * 3, size.z / 2], [end - 8, s * 3, size.z / 2],
                                [end - 12, s * 3, size.z / 2 + 4], [end - 14, s * 2.5, size.z / 2 + 6]],
                               3.2, s > 0 ? "red" : "black");
        color("gold") translate([end - 29, -4, size.z / 2 + 2]) cube([16, 8, 8]);
        // balance lead to a white JST-XH
        for (i = [0 : cells]) wire([[end, 10 + i * 1.2, size.z - 4], [end - 6, 10 + i * 1.2, size.z],
                                    [end - 10, 12 + i * 1.2, size.z + 3]], 1, bal[i]);
        color("white") translate([end - 18, 10, size.z]) cube([5 + 2.5 * cells, 6, 5]);
    }
}

/* ---------- JGA25-370 with Hall encoder ---------- */

// jga25_motor plus the encoder on the back of the can: a magnet disc, a round
// board, and a 6-pin PH2.0 socket with the cable's plug in it. plug = [width,
// height, depth past the board]. The cable leaves the plug and turns up.
ENC_WIRES = ["red", "white", "black", "dodgerblue", "yellow", "limegreen"];   // M+ M- GND VCC A B
module jga25_enc_motor(d, gear_l, can_d, can_l, enc_l, plug, boss_d, boss_h, shaft_d, shaft_flat, shaft_len,
                       hole_dx, hole_d, cable = true) {
    jga25_motor(d, gear_l, can_d, can_l, 0, boss_d, boss_h, shaft_d, shaft_flat, shaft_len, hole_dx, hole_d, leads = false);
    translate([0, -gear_l - can_l, 0]) {
        color([0.12, 0.12, 0.12]) rotate([90, 0, 0]) cylinder(d = 14, h = enc_l - pcb_t);
        color([0.1, 0.35, 0.2]) translate([0, -(enc_l - pcb_t), 0]) rotate([90, 0, 0]) cylinder(d = d, h = pcb_t);
        translate([0, -enc_l, 0]) {
            color([0.95, 0.95, 0.92]) translate([-plug.x / 2, -6, -plug.y / 2]) cube([plug.x, 6, plug.y]);
            color([0.99, 0.99, 0.97]) translate([-plug.x / 2 + 0.6, -plug.z, -plug.y / 2 + 0.4]) cube([plug.x - 1.2, plug.z - 6, plug.y - 0.8]);
            if (cable) for (i = [0 : 5]) let(x = (i - 2.5) * 2)
                wire([[x, -plug.z, 0], [x, -plug.z - 2, 1.5], [x * 0.6, -plug.z - 2.5, 6], [x * 0.5, -plug.z - 2.5, 16]], 1.1, ENC_WIRES[i]);
        }
    }
}

/* ---------- Cytron MDD3A dual motor driver ---------- */

// board centred on the origin, underside at z = 0. Screw terminal along the -x
// edge (M1A M1B VB+ VB- M2A M2B from +y), input header along the +x edge
// (M1A M1B 5VO GND M2A M2B from +y), male pins pointing up
mdd_board = [48.26, 41.66];
mdd_holes = [for (x = [-1, 1], y = [-1, 1]) [x * 43.18 / 2, y * 36.58 / 2]];
mdd_header_x = 20.4;
function mdd3a_size() = mdd_board;
function mdd3a_holes() = mdd_holes;
function mdd3a_header(i) = [mdd_header_x, 6.35 - 2.54 * i];   // i = 0..5 from +y
function mdd3a_terminal(i) = [-mdd_board.x / 2 + 3, 12.5 - 5 * i];

module mdd3a() {
    pcb(mdd_board, [0.08, 0.08, 0.08], mdd_holes, 3);
    translate([0, 0, pcb_t]) {
        translate([-mdd_board.x / 2 + 4, 0, 0]) rotate(-90) terminal(6, [0.2, 0.7, 0.3]);
        color([0.1, 0.1, 0.1]) translate([mdd_header_x - 1.27, -7.6, 0]) cube([2.54, 15.2, 2.5]);
        color("gold") for (i = [0 : 5]) translate([each mdd3a_header(i), 0] - [0.3, 0.3, 0]) cube([0.6, 0.6, 8.5]);
        for (y = [-16.5, -11, 11, 16.5]) translate([13, y, 0]) {
            color("silver") translate([-2.5, -2, 0]) cube([5, 4, 1.5]);
            color("white") translate([-1.5, -1.2, 1.5]) cube([3, 2.4, 0.8]);
        }
        translate([-6, 0, 0]) cap(6.3, 7.7);
        for (x = [-12, -2], y = [-12, 12]) translate([x, y, 0]) chip([5, 6, 1.6]);
        translate([4, -6, 0]) chip([6.5, 6.5, 3]);
        translate([4, 6, 0]) chip([6.5, 6.5, 3]);
        translate([-14, 18.5, 0.3]) led("lime");
        translate([-11, 18.5, 0.3]) led("red");
        translate([4, -16, 0]) rotate(90) label("MDD3A", 2.2);
    }
}

/* ---------- Raspberry Pi Pico ---------- */

// board centred on the origin, underside at z = 0, micro-USB at the +x end.
// Headers soldered pins up. Pin 1 (GP0) at the USB end of the +y row; pins
// 1-20 run down the +y row, 21-40 back up the -y row.
pico_board = [51, 21];
pico_holes = [for (x = [-1, 1], y = [-1, 1]) [x * 23.5, y * 5.7]];
function pico_size() = pico_board;
function pico_holes() = pico_holes;
function pico_pin(n) = n <= 20 ? [24.13 - 2.54 * (n - 1), 8.89] : [-24.13 + 2.54 * (n - 21), -8.89];

module pico() {
    color([0.1, 0.45, 0.2]) difference() {
        rbox([pico_board.x, pico_board.y, 1], 1);
        for (h = pico_holes) translate([h.x, h.y, -1]) cylinder(d = 2.1, h = 3, $fn = 16);
    }
    translate([0, 0, 1]) {
        chip([7, 7, 0.9]);
        translate([-8, 0, 0]) chip([5, 6, 0.9]);
        color("silver") translate([pico_board.x / 2 - 5.2, -4, 0]) cube([5.7, 8, 2.8]);   // micro-USB
        color("white") translate([pico_board.x / 2 - 12, 4, 0]) cube([3.5, 4.5, 1.8]); // BOOTSEL
        translate([pico_board.x / 2 - 9, -6, 0.3]) led("lime");
        color([0.1, 0.1, 0.1]) for (s = [-1, 1]) translate([-25.4, s * 8.89 - 1.27, 0]) cube([50.8, 2.54, 2.5]);
        color("gold") for (n = [1 : 40]) translate([each pico_pin(n), 0] - [0.3, 0.3, 0]) cube([0.6, 0.6, 8.5]);
        translate([-3, 0, 0.9]) label("Pico", 3);
    }
}

/* ---------- Mini560 5 V 5 A buck regulator ---------- */

// board centred on the origin, underside at z = 0; no mounting holes (taped
// into its bay). Input pads at the -y end, output pads at the +y end. The
// pad order varies by batch: wire by the labels printed on the board.
buck_board = [18, 30];
function buck_size() = buck_board;
BUCK_PINS = ["IN+", "IN-", "OUT+", "OUT-"];
function buck_pin(i) = [(i % 2 == 0 ? -1 : 1) * 4.5, (i < 2 ? -1 : 1) * (buck_board.y / 2 - 2)];

module buck() {
    pcb(buck_board, [0.1, 0.25, 0.55]);
    translate([0, 0, pcb_t]) {
        color([0.2, 0.2, 0.22]) translate([0, 2, 0]) rbox([10, 10, 4], 1);   // inductor
        translate([-4, -7, 0]) chip([3, 3, 1]);
        translate([4, -7, 0]) cap(3, 3);
        color("gold") for (i = [0 : 3]) translate([each buck_pin(i), 0]) cylinder(d = 2.2, h = 0.05);
        translate([0, -buck_board.y / 2 + 5.5, 0]) label("IN", 2);
        translate([0, buck_board.y / 2 - 5.5, 0]) label("OUT", 2);
    }
}

/* ---------- CrowPanel ESP32-S3 2.13" e-paper board ---------- */

// In Elecrow's PCB coordinates (x 0..63.2, y -1..30.2), screen face at z = 0 and the board
// above it: screen glass, then the PCB, then its parts. USB-C on the y = -1 edge.
module crowpanel(glass_t = 1.2, pcb_th = 1.6) {
    color([0.92, 0.92, 0.88]) translate([2, 0, 0]) cube([59.2, 29.2, glass_t]);             // screen
    color([0.75, 0.75, 0.72]) translate([3.5, 2.75, -0.01]) cube([48.6, 23.7, 0.02]);       // active area
    translate([0, 0, glass_t]) {
        color([0.1, 0.1, 0.12]) translate([1, -1, 0]) cube([61.2, 31.2, pcb_th]);
        color([0.1, 0.1, 0.12]) translate([0, 0, 0]) cube([63.2, 29.2, pcb_th]);
        translate([0, 0, pcb_th]) {
            color("silver") translate([32.2 - 4.5, -1, 0]) cube([9, 7.4, 3.2]);            // USB-C
            color([0.2, 0.2, 0.2]) translate([3, 10, 0]) cube([8, 9.2, 4]);               // dial
            color([0.95, 0.95, 0.95]) translate([11, -0.5, 0]) cube([10.5, 6, 5.5]);      // UART plug
            translate([12, 9, 0]) chip([18, 18, 3.2]);                                     // ESP32-S3 module
        }
    }
}

/* ---------- MTS-101 mini toggle switch ---------- */

// panel back face at z = 0: bushing and lever out along +z, body along -z
module toggle_switch(panel_t = 3) {
    color([0.75, 0.75, 0.78]) {
        cylinder(d = 6, h = panel_t + 6);
        translate([0, 0, panel_t]) cylinder(d = 10, h = 1, $fn = 6);
        translate([0, 0, panel_t + 4]) cylinder(d = 10, h = 2, $fn = 6);     // nut
        translate([0, 0, panel_t + 6]) rotate([18, 0, 0]) cylinder(d1 = 3, d2 = 2.4, h = 11);
    }
    color([0.15, 0.15, 0.15]) translate([-4, -6.5, -10]) cube([8, 13, 10]);
    color("silver") for (y = [-3, 3]) translate([-1.5, y - 0.3, -15]) cube([3, 0.6, 5]);
}

/* ---------- Small parts ---------- */

module magnet(d = 6, h = 3) { color([0.75, 0.75, 0.8]) cylinder(d = d, h = h); }

// USB-A plug or dongle in a Pi port: port face at x = 0, sticking out along +x
module usb_dongle(l = 19) {
    color("silver") translate([0, -6, -2.25]) cube([5, 12, 4.5]);
    color([0.1, 0.1, 0.1]) translate([5, -7, -3]) cube([l - 5, 14, 6]);
}
module usb_plug_ra() {   // right-angle plug, cable up
    color("silver") translate([0, -6, -2.25]) cube([5, 12, 4.5]);
    color([0.12, 0.12, 0.12]) translate([5, -8, -4]) cube([12, 16, 9]);
    wire([[11, 0, 5], [11, 0, 9], [13, 0, 13]], 3.5, [0.12, 0.12, 0.12]);
}

/* ---------- Raspberry Pi 4 ---------- */

// origin at the board corner, underside at z = 0; USB and Ethernet at the +x end
module pi4(board, holes) {
    pi_t = 1.4;
    translate([board.x / 2, board.y / 2, 0]) pcb([board.x, board.y], [0.1, 0.45, 0.2],
        [for (h = holes) h - board / 2], 2.7);
    translate([0, 0, pi_t]) {
        // GPIO header
        color([0.1, 0.1, 0.1]) translate([7.1, board.y - 6, 0]) cube([51, 5, 2.5]);
        color("gold") for (i = [0 : 19], j = [0 : 1])
            translate([8.4 + i * 2.54, board.y - 5 + j * 2.54, 0]) cube([0.6, 0.6, 8.5]);
        // SoC, RAM, USB controller
        color("silver") translate([22, 25, 0]) cube([15, 15, 2.4]);
        translate([48, 32, 0]) chip([10, 15, 1]);
        translate([58, 20, 0]) chip([7, 7, 1]);
        // USB-A pairs and Ethernet, overhanging the edge by 2 mm
        color("silver") for (y = [9, 27]) translate([board.x - 15.5, y - 6.5, 0]) cube([17.5, 13, 16]);
        color("dodgerblue") for (y = [9, 27], z = [3, 10]) translate([board.x + 1.6, y - 5, z]) cube([0.5, 10, 2]);
        color("silver") translate([board.x - 19, 45.75 - 8, 0]) cube([21, 16, 13.5]);
        color([0.1, 0.1, 0.1]) translate([board.x + 1.6, 45.75 - 6, 2]) cube([0.5, 12, 9]);
        // USB-C, two micro-HDMI, audio jack along the -y edge
        color("silver") {
            translate([11.2 - 4.5, -1, 0]) cube([9, 7.5, 3.2]);
            for (x = [26, 39.5]) translate([x - 3.5, -1, 0]) cube([7, 7.5, 3.4]);
        }
        color([0.1, 0.1, 0.1]) translate([54 - 3.5, 0, 0]) cube([7, 12, 6]);
        // CSI camera connector between the HDMI ports and the audio jack
        color([0.92, 0.9, 0.84]) translate([45 - 1.5, 11.5 - 11, 0]) cube([3, 22, 5.5]);
        color([0.15, 0.15, 0.15]) translate([45 - 1.5, 11.5 - 11, 5.5]) cube([3, 22, 0.8]);
        translate([30, 10, 0]) label("Raspberry Pi 4", 3);
    }
    // micro-SD card under the far end
    color([0.15, 0.15, 0.2]) translate([-2.5, board.y / 2 - 6, -1.5]) cube([14, 12, 1.2]);
}

/* ---------- Adafruit STEMMA QT breakouts ---------- */

// board centred on the origin, underside at z = 0, parts on top; STEMMA QT
// sockets on the short (+-x) edges, a row of header pads along -y
module stemma_board(size, holes, pads = 7) {
    pcb(size, [0.1, 0.13, 0.32], holes, 2.6);
    translate([0, 0, pcb_t]) {
        for (s = [-1, 1]) translate([s * (size.x / 2 - 2.2), 0, 0]) {
            color([0.93, 0.91, 0.85]) translate([-2.2, -3, 0]) cube([4.4, 6, 2.9]);   // JST SH 4-pin
            color([0.3, 0.3, 0.3]) translate([s * 1.8 - 0.4, -2.2, 0.6]) cube([0.8, 4.4, 2.3]);
        }
        color("gold") for (i = [0 : pads - 1]) translate([(i - (pads - 1) / 2) * 2.54, -size.y / 2 + 1.6, 0])
            difference() { cylinder(d = 1.7, h = 0.05, $fn = 16); cylinder(d = 1, h = 1, center = true, $fn = 12); }
        children();
    }
}

// VL53L1X time-of-flight sensor (Adafruit 3967)
module vl53l1x(size, holes) {
    stemma_board(size, holes) {
        color([0.08, 0.08, 0.08]) translate([-2.45, -1.25 + 1, 0]) cube([4.9, 2.5, 1.56]);
        color([0.4, 0.3, 0.5]) for (x = [-1.2, 1.2]) translate([x, 1, 1.56]) cylinder(d = 0.9, h = 0.05, $fn = 12);
        translate([0, 5.5, 0]) label("VL53L1X", 1.8);
        translate([7.62, -4.6, 0]) label("XSHUT", 1.1);
    }
}

// MPU-6050 accelerometer + gyro (Adafruit 3886); arrow = its X axis
module mpu6050(size, holes) {
    stemma_board(size, holes, pads = 8) {
        chip([4, 4, 0.9]);
        translate([0, 5.5, 0]) label("MPU-6050", 1.8);
        color("white") translate([-6, -4, 0]) linear_extrude(0.2) {
            translate([0, -0.25]) square([3.5, 0.5]);
            polygon([[3.5, -1], [5, 0], [3.5, 1]]);
            translate([-1.5, 0]) text("X", size = 1.6, halign = "center", valign = "center");
        }
    }
}
