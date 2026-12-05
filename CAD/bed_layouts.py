#!/usr/bin/env python3
"""ROBOT 1 - combined print beds for a 200 x 200 mm bed (Ender 3 V3 KE: 220 x 220).

Uses the stock TT-motor wheels, so no wheels are printed.
  BED_1  chassis plate + board spacers (x8) + line-sensor bracket (optional)
  BED_2  body shell + front bumper

Every part keeps the same print orientation as its single STL. Parts are at least 10 mm apart and
the whole layout stays inside 190 x 190 mm (5 mm margin on a 200 x 200 bed).

Run: python bed_layouts.py  ->  ../STL/Combined_beds_200x200/BED_*.stl and ../Images/bed_*.png
"""
import os

import robot1_generator as g

BED = 200.0
MARGIN = 5.0
GAP = 10.0
SUB = "Combined_beds_200x200"     # sub-folder of STL/; the single-part STLs stay as they are


def place(m, x0, y0):
    """Move a part so its footprint's lower-left corner is at (x0, y0), sitting on z = 0."""
    bb = m.bounding_box()
    return m.translate((x0 - bb[0], y0 - bb[1], -bb[2]))


def footprint(m):
    bb = m.bounding_box()
    return bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]


def check(name, parts):
    """Fail if any parts overlap/are too close, or the layout does not fit on the bed."""
    boxes = [(n, p.bounding_box()) for n, p in parts]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            (na, a), (nb, b) = boxes[i], boxes[j]
            gx = max(b[0] - a[3], a[0] - b[3])
            gy = max(b[1] - a[4], a[1] - b[4])
            gap = max(gx, gy)
            assert gap >= GAP - 0.01, f"{name}: {na} and {nb} are only {gap:.1f} mm apart"
    allb = g.union([p for _, p in parts]).bounding_box()
    w, d = allb[3] - allb[0], allb[4] - allb[1]
    assert w <= BED - 2 * MARGIN and d <= BED - 2 * MARGIN, f"{name}: {w:.0f} x {d:.0f} mm is too big"
    print(f"  {name}: layout {w:.0f} x {d:.0f} mm, smallest gap >= {GAP:.0f} mm  OK")


def render_bed(parts, colours, path):
    bed_plate = g.box(-BED / 2, BED / 2, -BED / 2, BED / 2, -1.2, -0.2)
    items = [(bed_plate, (95, 130, 175))] + [(p, colours[n]) for n, p in parts]
    g.render(items, path, az=-35, el=48, W=1200, Hh=900)


def main():
    os.makedirs(os.path.join(g.STL_DIR, SUB), exist_ok=True)
    print("Building parts ...")
    plate = g.flip_z(g.chassis_plate())
    shell = g.flip_z(g.body_shell())
    bumper = g.flip_z(g.front_bumper()).rotate((0, 0, 90))       # lies along x on the bed
    lsb = g.line_sensor_bracket().rotate((90, 0, 0))
    spc = g.spacers()

    ORANGE, DARK, GREY = (255, 120, 20), (60, 66, 78), (205, 210, 218)

    # ---- BED 1: chassis plate at the back, small parts in front -------------------------------
    pw, pd, _ = footprint(plate)
    p1 = place(plate, -pw / 2, 0.0)
    sw, sd, _ = footprint(spc)
    lw, ld, _ = footprint(lsb)
    s1 = place(spc, -pw / 2 + 15, -GAP - sd)
    l1 = place(lsb, pw / 2 - 15 - lw, -GAP - ld)
    bed1 = [("chassis plate", p1), ("spacers", s1), ("line bracket", l1)]

    # ---- BED 2: body shell at the back, bumper in front --------------------------------------
    hw, hd, _ = footprint(shell)
    bw, bd, _ = footprint(bumper)
    h2 = place(shell, -hw / 2, 0.0)
    b2 = place(bumper, -bw / 2, -GAP - bd)
    bed2 = [("body shell", h2), ("bumper", b2)]

    colours = {"chassis plate": DARK, "spacers": GREY, "line bracket": GREY,
               "body shell": ORANGE, "bumper": DARK}

    print("Writing combined beds ...")
    for name, parts, stl, png in (
            ("BED 1", bed1, "BED_1_chassis_spacers_linebracket.stl", "bed_1_layout.png"),
            ("BED 2", bed2, "BED_2_body_shell_bumper.stl", "bed_2_layout.png")):
        # centre the whole layout on the bed, keeping the parts' positions relative to each other
        allb = g.union([p for _, p in parts]).bounding_box()
        dx, dy = -(allb[0] + allb[3]) / 2, -(allb[1] + allb[4]) / 2
        parts = [(n, p.translate((dx, dy, 0))) for n, p in parts]
        check(name, parts)
        g.save_stl(g.union([p for _, p in parts]), os.path.join(SUB, stl))
        render_bed(parts, colours, os.path.join(g.IMG_DIR, png))
    print("Done.")


if __name__ == "__main__":
    main()
