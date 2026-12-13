#!/usr/bin/env python3
"""NAFSAN ROBOTICS R1 - body shell v2: honeycomb roof and side panels, so you can see inside.

Run:  python shell_v2.py
Writes STL/v2/02_body_shell_v2.stl (print orientation: roof-down, like v1), the combined bed
STL/v2/BED_2_body_shell_v2_bumper.stl (shell v2 + front bumper, 200 x 200 bed) and preview
pictures in STL/v2/. Everything else (fixing posts, sensor rails, eyes, switch, branding, rear notches)
is the same as the v1 shell, so it fits the same chassis with the same 4 x M3 x 10 screws.
"""
import math
import os

import robot1_generator as g
import hardware_models as h

OUT = os.path.join(g.STL_DIR, "v2")

HEX_FLAT = 2.6        # hole: 5.2 mm across the flats
PITCH_A = 6.6         # column spacing
PITCH_B = 7.6         # spacing along a column (webs between holes are 2.4 mm)
RC = HEX_FLAT / math.cos(math.radians(30))      # hole corner radius (3.0)
BORDER = 4.0          # solid frame left round every panel


def roof_holes():
    """Same honeycomb as the v1 vents (x = 24 + i * 6.6), spread over the roof.
    Kept solid: the NAFSAN badge, the 2 x 4 brick studs, the switch, the 2 front screw posts and the strip over the HC-SR04."""
    H = g.SHELL_H
    out = []
    for i in range(-14, 9):
        x = 24 + i * PITCH_A
        for j in range(-5, 6):
            y = j * PITCH_B + (PITCH_B / 2 if i % 2 else 0)
            if not (-60 <= x <= 70 and abs(y) <= 37.5 - BORDER - RC):
                continue
            if -31 <= x <= 12.5 and abs(y) <= 32:                       # badge panel
                continue
            if abs(x - g.SWITCH_XY[0]) <= 15.6 and abs(y - g.SWITCH_XY[1]) <= 12.5:   # rocker switch
                continue
            if g.lego.near(x, y, g.ROOF_MOUNT, g.lego.PAD_GROW + RC + 1.0):   # sunk brick studs
                continue
            if any(math.hypot(x - cx, y - cy) < 3.5 + 2.0 + RC for cx, cy in g.COLUMNS):
                continue
            out.append(g.hex_cs(HEX_FLAT, vertex_up=False).extrude(10).translate((x, y, H - 6)))
    return out


def side_holes():
    """Honeycomb panels in both side walls. Flat-top holes: in print orientation (roof-down) the
    top of each hole is only a 3 mm bridge and the other edges are 60 degree slopes."""
    H = g.SHELL_H
    out = []
    for i in range(-12, 12):
        x = 4 + i * PITCH_A
        for j in range(0, 7):
            z = 8.6 + j * PITCH_B + (PITCH_B / 2 if i % 2 else 0)
            if z > H - 6 - HEX_FLAT:                                       # solid strip under the roof
                continue
            x_rear = g.SHELL_BASE["x0"] + (g.SHELL_TOP["x0"] - g.SHELL_BASE["x0"]) * z / H
            if x - RC < x_rear + g.PLATE_R + BORDER - 1 or x + RC > g.PLATE_X - g.PLATE_R - 3.5:
                continue                                                   # stay off the round corners
            cs = g.hex_cs(HEX_FLAT, vertex_up=False).translate((x, z))     # (u = x, v = z)
            for sy in (1, -1):
                # prism across the wall only (|y| 34 ... 50), clear of the posts and rails inside
                out.append(g.along_y(cs.extrude(16), 50.0 if sy > 0 else -34.0))
    return out


def shell_v2():
    shell = g.body_shell(stripes=False)                  # already lifted onto the plate (z + PLATE_T)
    holes = g.union(roof_holes() + side_holes()).translate((0, 0, g.PLATE_T))
    return shell - holes


def bed_v2(v2):
    """Same layout as BED_2 of bed_layouts.py, with the v2 shell: shell at the back, bumper in front."""
    import bed_layouts as bl
    shell = g.flip_z(v2)
    bumper = g.flip_z(g.front_bumper()).rotate((0, 0, 90))       # lies along x on the bed
    hw, hd, _ = bl.footprint(shell)
    bw, bd, _ = bl.footprint(bumper)
    parts = [("body shell v2", bl.place(shell, -hw / 2, 0.0)), ("bumper", bl.place(bumper, -bw / 2, -bl.GAP - bd))]
    allb = g.union([p for _, p in parts]).bounding_box()
    dx, dy = -(allb[0] + allb[3]) / 2, -(allb[1] + allb[4]) / 2
    parts = [(n, p.translate((dx, dy, 0))) for n, p in parts]
    bl.check("BED 2 (v2)", parts)
    g.save_stl(g.union([p for _, p in parts]), os.path.join("v2", "BED_2_body_shell_v2_bumper.stl"))
    bl.render_bed(parts, {"body shell v2": h.ORANGE, "bumper": h.PLATE_GREY},
                  os.path.join(OUT, "v2_bed_2_layout.png"))


def main():
    os.makedirs(OUT, exist_ok=True)
    print("Building shell v2 ...")
    v2 = shell_v2()
    g.save_stl(g.on_bed(g.flip_z(v2)), os.path.join("v2", "02_body_shell_v2.stl"))
    print("Combined bed ...")
    bed_v2(v2)

    print("Rendering previews ...")
    plate, bumper, lsb = g.chassis_plate(), g.front_bumper(), g.line_sensor_bracket()
    wheel, tire = g.wheel_rim(), g.tyre()
    it = h.chassis_items(plate, bumper, lsb) + h.painted(v2, "shell", h.ORANGE) + h.sr04() + h.switch_and_leds()
    for sx in (1, -1):
        for sy in (1, -1):
            it += h.wheel_items(wheel, tire, sx, sy)
    it = h.shift(it, dz=-(g.SHAFT_Z - g.ROLL_R))
    g.render(it, os.path.join(OUT, "v2_front_view.png"), az=-30, el=22)
    g.render(it, os.path.join(OUT, "v2_rear_view.png"), az=150, el=25)
    g.render(it, os.path.join(OUT, "v2_top_view.png"), az=-90, el=89.95, W=1100, Hh=900)
    g.render([(g.on_bed(g.flip_z(v2)), h.ORANGE)], os.path.join(OUT, "v2_shell_print_orientation.png"),
             az=-50, el=35, W=1100, Hh=800)
    print("Done.")


if __name__ == "__main__":
    main()
