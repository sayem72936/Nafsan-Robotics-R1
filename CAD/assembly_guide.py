#!/usr/bin/env python3
"""ROBOT 1 - step-by-step assembly pictures with labels (callouts) for the build guide.

Run: python assembly_guide.py   ->  ../Images/guide/*.png   (takes a few minutes)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hardware_models as h          # noqa: E402
import robot1_generator as g         # noqa: E402

OUT = os.path.join(g.IMG_DIR, "guide")
BG = (244, 246, 250)
INK = (38, 50, 56)
ACCENT = (230, 81, 0)
FONT_B = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_R = r"C:\Windows\Fonts\segoeui.ttf"
SS = 2                      # supersampling


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


F_TITLE, F_LAB, F_SUB = font(FONT_B, 30), font(FONT_B, 19), font(FONT_R, 16)


def shot(items, name, title, labels, az=-35, el=28, W=1100, H=820, margin=300):
    """Render items, then add a title and labels in the side margins with leader lines.
    labels: list of (text, xyz) or (text, xyz, 'L'/'R'). Text: 'Bold line|smaller line|...'."""
    only = os.environ.get("ONLY")
    if only and not any(k in name for k in only.split(",")):
        return
    tmp = os.path.join(OUT, "_tmp.png")
    g.render(items, tmp, az=az, el=el, W=W * SS, Hh=H * SS, bg=BG)
    img = Image.open(tmp).convert("RGB").resize((W, H), Image.LANCZOS)
    os.remove(tmp)
    top = 70
    canvas = Image.new("RGB", (W + 2 * margin, H + top + 20), BG)
    canvas.paste(img, (margin, top))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, canvas.width, 8], fill=ACCENT)
    d.text((28, 22), title, font=F_TITLE, fill=INK)

    anchors = []
    for lab in labels:
        text, p = lab[0], lab[1]
        ax, ay = g.project([p])[0] / SS
        ax, ay = ax + margin, ay + top
        side = lab[2] if len(lab) > 2 else ("L" if ax < margin + W / 2 else "R")
        lines = text.split("|")
        hgt = 24 + 20 * (len(lines) - 1)
        anchors.append(dict(ax=ax, ay=ay, side=side, lines=lines, h=hgt))
    for side in "LR":
        grp = sorted([a for a in anchors if a["side"] == side], key=lambda a: a["ay"])
        y = top + 10
        for a in grp:                                   # push down so labels don't overlap
            a["ly"] = max(a["ay"] - a["h"] / 2, y)
            y = a["ly"] + a["h"] + 12
        ymax = canvas.height - 10
        for a in reversed(grp):                         # pull back up if we ran off the bottom
            if a["ly"] + a["h"] > ymax:
                a["ly"] = ymax - a["h"]
            ymax = a["ly"] - 12
    for a in anchors:
        left = a["side"] == "L"
        tx = margin - 22 if left else margin + W + 22
        ly_mid = a["ly"] + 12
        ex = margin - 12 if left else margin + W + 12
        d.line([(a["ax"], a["ay"]), (ex, ly_mid)], fill=ACCENT, width=2)
        d.line([(ex, ly_mid), (tx + (6 if left else -6), ly_mid)], fill=ACCENT, width=2)
        d.ellipse([a["ax"] - 5, a["ay"] - 5, a["ax"] + 5, a["ay"] + 5], fill=ACCENT, outline=(255, 255, 255), width=2)
        y = a["ly"]
        for i, ln in enumerate(a["lines"]):
            f = F_LAB if i == 0 else F_SUB
            w = d.textlength(ln, font=f)
            d.text((tx - w if left else tx, y), ln, font=f, fill=INK if i == 0 else (84, 110, 122))
            y += 24 if i == 0 else 20
    path = os.path.join(OUT, name)
    canvas.save(path, optimize=True)
    print("  picture", name)


def items_of(parts, colour):
    return [(parts, colour)]


def main():
    os.makedirs(OUT, exist_ok=True)
    print("Building parts ...")
    plate, shell = g.chassis_plate(), g.body_shell()
    bumper, lsb = g.front_bumper(), g.line_sensor_bracket()
    wheel, tire = g.wheel_rim(), g.tyre()
    P, O = h.PLATE_GREY, h.ORANGE
    zp = h.Z_PCB + 1.6
    ez = g.PLATE_T + g.SHELL_H - g.SHELL_WALL - 10
    motors = lambda skip=(): sum([h.tt_motor(sx, sy) + h.motor_screws(sx, sy)  # noqa: E731
                                  for sx in (1, -1) for sy in (1, -1) if (sx, sy) not in skip], [])

    # ------------------------------------------------------------------ 0. parts map (exploded)
    it = h.painted(plate, "plate", P)
    for sx in (1, -1):
        for sy in (1, -1):
            it += h.shift(h.tt_motor(sx, sy, with_wires=False), dy=sy * 28, dz=-12)
            it += h.shift(h.wheel_items(wheel, tire, sx, sy), dy=sy * 62, dz=-12)
    it += h.shift(h.battery_pack()[:4], dz=-48)
    it += h.shift(h.painted(bumper, "bumper", P), dx=28, dz=-14)
    it += h.shift(h.painted(lsb, "lsb", P) + h.line_sensors(), dx=40, dz=-48)
    it += h.shift(h.board_spacers(), dz=10)
    it += h.shift(h.arduino_uno(), dz=24) + h.shift(h.l298n(), dz=24) + h.shift(h.hc05()[:-1], dz=14)
    it += h.shift(h.shell_items(shell), dz=95)
    S = 95
    shot(it, "guide_00_parts_map.png", "Which part goes where", [
        ("Body shell|printed, orange", (-10, -38.0, 47 + S)),
        ("HC-SR04 ultrasonic|the eyes - clicks in from inside", (g.PLATE_X + 9, -g.EYE_DY, ez + S)),
        ("Rocker switch|clips into the roof", (*g.SWITCH_XY, 57.5 + S)),
        ("Arduino Uno|USB at the rear", (-40, -10, zp + 24 + 6)),
        ("L298N motor driver|heatsink to the front", (50, -8, zp + 24 + 22)),
        ("HC-05 Bluetooth|lies in the plate pocket", (6.2, -12, 6 + 14)),
        ("8 board spacers|printed", (-60.0, -24.1, g.PLATE_T + 16)),
        ("Chassis plate|printed", (-30, -42, g.PLATE_T)),
        ("TT motor x4|under the plate", (-45, -48 - 28, -12 - 6)),
        ("Stock wheel x4", (60, -(g.MOTOR_FACE_Y + g.WHEEL_GAP + g.RIM_W) - 62, -12 - 11)),
        ("2 x 18650 holder|strapped under the plate", (38.5, -5, -48 - 10)),
        ("Front bumper|printed", (97 + 28, -10, -8 - 14)),
        ("Line-sensor bracket|printed (optional) + 3 x TCRT5000", (100 + 40, -18, -30 - 48)),
    ], az=-38, el=20, W=1150, H=980)

    # ------------------------------------------------------------------ 1. motors
    mot = h.shift(h.tt_motor(1, -1, with_wires=False), dy=-34)        # front-right motor pulled out
    it = h.painted(plate, "plate", P) + motors(skip={(1, -1)}) + mot + h.motor_screws(1, -1, out_y=62, nut_y=14)
    hx = g.AXLE_X - g.MOTOR_HOLE_DX
    shot(it, "guide_01_motors.png", "Step 1 - Motors (plate upside down)", [
        ("M3 nut into each nut trap|2 per motor, inside face of the bracket", (hx, -11.4, g.SHAFT_Z - g.MOTOR_HOLE_DZ)),
        ("Motor bracket|printed on the plate", (hx + 10, -26.0, -18)),
        ("TT motor|shaft outward, gearbox to the end", (55, -48 - 34, -11)),
        ("2 x M3 x 25 pan-head|outside in, through motor + bracket", (hx, -48 - 62 - 1, g.SHAFT_Z - g.MOTOR_HOLE_DZ)),
        ("Motor wires|up through the oval hole", (0, 36, -2), "R"),
        ("Front", (80, 0, 0), "R"),
    ], az=-62, el=-38, W=1150, H=860)

    # ------------------------------------------------------------------ 2. battery
    it = h.painted(plate, "plate", P) + motors() + h.battery_pack() + h.straps()
    shot(it, "guide_02_battery.png", "Step 2 - Battery holder (plate upside down)", [
        ("2 x 18650 holder|cells facing down so you can swap them", (10, -10, -21)),
        ("Velcro strap x2|through the 4 slots, around the holder", (g.STRAP_X, 5, -22.4)),
        ("Front", (80, 0, 0), "R"),
    ], az=-62, el=-38, W=1150, H=860)

    # ------------------------------------------------------------------ 3. boards
    L = 26
    it = h.painted(plate, "plate", P) + motors() + h.battery_pack() + h.straps() + h.board_spacers(lift=L * 0.4)
    it += h.shift(h.arduino_uno(), dz=L) + h.shift(h.l298n(), dz=L) + h.board_screws(lift=L * 1.9)
    uh = g.uno_holes()[0]
    lh = g.l298_holes()[0]
    shot(it, "guide_03_boards.png", "Step 3 - Arduino Uno and L298N", [
        ("Printed spacer x8|one under each board hole", (uh[0], uh[1], g.PLATE_T + L * 0.4 + 6)),
        ("8 x M3 x 10 from the top|they cut their own thread in the plate|no nuts needed", (uh[0], uh[1], zp + L * 1.9 + 2)),
        ("Arduino Uno|USB + power jack face the rear", (g.UNO_X0 + 47, -9.2, zp + L + 6.6)),
        ("L298N|motor terminals to the sides", (lh[0] + 5, lh[1] + 5, zp + L + 12)),
        ("Rear", (-87, 0, 3.5), "L"),
    ], az=-125, el=38, W=1150, H=860)

    # ------------------------------------------------------------------ 4. HC-05
    it = h.painted(plate, "plate", P) + motors() + h.board_spacers() + h.arduino_uno() + h.l298n() + h.board_screws()
    it += h.hc05() + h.wires_up()
    shot(it, "guide_04_hc05_wires.png", "Step 4 - HC-05 and motor wires", [
        ("HC-05 / HC-06|in the pocket between the boards", (6.2, 12, 5.6)),
        ("Zip tie|through the 2 small slots", (6.2 + 10.1, 0, 7.5)),
        ("Motor wires|to the side terminals OUT1-OUT4", (g.L298_C[0] - 1, 21.5, h.Z_PCB + 7), "R"),
        ("Header pins|to the Arduino (see wiring)", (6.2, -26, 4.5)),
    ], az=-145, el=48, W=1150, H=860)

    # ------------------------------------------------------------------ 5. bumper + line sensors
    D = 22
    it = h.painted(plate, "plate", P) + motors() + h.battery_pack() + h.straps()
    it += h.shift(h.painted(bumper, "bumper", P), dz=-D) + h.shift(h.painted(lsb, "lsb", P) + h.line_sensors(), dz=-D * 1.6)
    it += h.shift(h.front_screws()[:1], dz=-D * 2.6)
    shot(it, "guide_05_bumper_line_sensors.png", "Step 5 - Bumper and line sensors (plate upside down)", [
        ("Front bumper|2 x M3 x 10 + nuts (outer front holes)", (97 - 2, 25, -8 - D)),
        ("Line-sensor bracket|3 x M3 x 12 + nuts (middle holes)", (73, -10, -15 - D * 1.6)),
        ("TCRT5000 x3|face-down, slide to adjust", (97, 15, -38 - D * 1.6)),
        ("Screws from below|nuts on top of the plate", (g.FRONT_HOLES_X, -30, -2.2 - D * 2.6 - 3)),
    ], az=25, el=-28, W=1150, H=860)

    # ------------------------------------------------------------------ 6. shell preparation
    it = h.painted(shell, "shell", O) + h.sr04(x_shift=-22) + h.switch_and_leds()
    shot(it, "guide_06_shell_prep.png", "Step 6 - Prepare the shell (seen from below)", [
        ("HC-SR04|push it forward into the eye holes|until it clicks behind the 2 hooks", (g.PLATE_X - 6 - 22, 18, ez - 10)),
        ("Screw post x4|2.6 mm pilot hole", (70, 24.5, 4)),
        ("Hook finger x2|holds the sensor", (g.SR04_PCB_FRONT - 4, 24.0, ez - 8)),
        ("Rocker switch|press into the roof from outside", (*g.SWITCH_XY, 40)),
        ("5 mm LEDs|white at the front, red at the rear|a drop of glue holds them", (g.PLATE_X - 5, -31, 18.5)),
    ], az=-35, el=-52, W=1150, H=860)

    # ------------------------------------------------------------------ 7. shell on (cut-away)
    half = shell ^ g.box(-200, 200, -200, 0.0, -10, 200)
    lift = 55
    it = h.chassis_items(plate, bumper, lsb) + h.shift([(half, O)] + h.sr04(), dz=lift)
    it += h.shift(h.shell_screws(), dz=-26)
    cc = g.COLUMNS
    shot(it, "guide_07_shell_fix.png", "Step 7 - Fit the shell (cut open to show the posts)", [
        ("Front post|line the 4 posts up with the plate holes", (cc[1][0], cc[1][1] + 3.4, 30 + lift)),
        ("Rear post|merged into the rear wall", (cc[3][0] + 3.5, cc[3][1], 10 + lift)),
        ("4 x M3 x 10|from under the plate into the posts|snug, don't over-tighten", (cc[3][0], cc[3][1], -26 - 3)),
        ("HC-SR04 clipped in", (g.PLATE_X - 5.3, -18, ez + lift)),
        ("Do the wiring first|(section 5)", (-40, -10, zp + 4)),
    ], az=100, el=14, W=1150, H=900)

    # ------------------------------------------------------------------ 8. wheels + finished
    lift_g = -(g.SHAFT_Z - g.ROLL_R)
    it = h.chassis_items(plate, bumper, lsb) + h.shell_items(shell)
    for sx in (1, -1):
        for sy in (1, -1):
            it += h.wheel_items(wheel, tire, sx, sy, out=28 if (sx, sy) == (1, -1) else 0)
    it = h.shift(it, dz=lift_g)
    yo = -(g.MOTOR_FACE_Y + g.WHEEL_GAP + g.RIM_W) - 28
    shot(it, "guide_08_wheels.png", "Step 8 - Wheels", [
        ("Stock TT wheel|push onto the shaft (flats line up)", (g.AXLE_X, yo, g.SHAFT_Z + lift_g + 20)),
        ("Small screw|locks the wheel on the shaft", (g.AXLE_X, yo, g.SHAFT_Z + lift_g)),
        ("Leave a 2-3 mm gap|wheel must not rub the motor screws", (g.AXLE_X - g.MOTOR_HOLE_DX, -(g.MOTOR_FACE_Y + 1.2), g.SHAFT_Z + g.MOTOR_HOLE_DZ + lift_g)),
    ], az=-30, el=18, W=1150, H=860)

    # ------------------------------------------------------------------ finished robot
    it = h.full_robot(plate, shell, bumper, lsb, wheel, tire)
    shot(it, "guide_09_finished.png", "Finished!", [], az=-32, el=22, W=1150, H=860, margin=40)
    print("Done.")


if __name__ == "__main__":
    main()
