#!/usr/bin/env python3
"""
NAFSAN ROBOTICS R1 add-on 5 - FRONT PLATE PACK
==============================================
Three swappable fronts. Each one replaces the standard bumper and uses its 2 screws
(x = 81, y = +-30); the line-sensor bracket can stay fitted with all of them.

  bump_bumper   a sprung bumper bar (printed flexure springs) that presses 2 micro switches:
                the robot feels what it hits, even things the HC-SR04 misses (chair legs, glass,
                soft things, low edges). 2 switches wired together, 1 input pin.
  sumo_wedge    a low wedge for robot-sumo pushing games (no electronics)
  ball_scoop    a C-shaped catcher that dribbles a 40 mm ping-pong ball (no electronics)

Switches: the common 20 x 10 x 6.4 mm micro switch with a lever (SS-5GL / KW12-3 size), fixed
with 2 x M2 x 10 screws in slots (slide them until the lever just touches the bar).

Run:  python front_plate_pack.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import addon_common as a                      # noqa: E402
from addon_common import box, cyl_z, union, rrect, g, h, np, CrossSection, Manifold   # noqa: E402

def ccw(pts):
    """Polygon with positive (counter-clockwise) winding, as manifold3d needs."""
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return CrossSection([pts if area > 0 else pts[::-1]])


# ---------------- bump bumper ----------------
BB_T = 10.0                      # the whole bumper is one 10 mm layer (prints flat) + the 2 pusher tabs
CROSS_X = (88.0, 98.0)           # frame crossbar
LEAF_X = (100.0, 100.9)          # flexure leaves (0.9 mm = 2 perimeters with a 0.4 nozzle)
LEAF_Y = (6.0, 38.0)
BAR_C, BAR_K, BAR_T = 110.0, 0.004, 4.0      # bar front x = BAR_C - BAR_K * y^2
BAR_HALF = 44.0
SW = (20.0, 10.2, 6.4)           # micro switch (along y, along x, tall)
SW_Y = 20.0                      # switch centres at y = +-20
SW_FACE = 99.7                   # button face (x), lever rests ~2.5 mm in front of it
TAB_X0 = 102.2                   # pusher tabs start here (back face)
TRAVEL_STOP = LEAF_X[0] - CROSS_X[1]       # 2 mm: the leaves hit the crossbar


def bar_front(y):
    return BAR_C - BAR_K * y * y


def bump_bumper():
    z0, z1 = -BB_T, 0.0
    fl, fl_cut = a.front_flanges(75.0, 95.0, BB_T)
    frame = [fl, rrect(CROSS_X[0], CROSS_X[1], -37.0, 37.0, 2.0).extrude(BB_T).translate((0, 0, z0)),
             box(CROSS_X[1] - 0.5, LEAF_X[1], -LEAF_Y[0], LEAF_Y[0], z0, z1)]      # centre tongue (leaf roots)
    leaves = []
    for sy in (1, -1):
        y0, y1 = sorted((sy * (LEAF_Y[0] - 0.5), sy * LEAF_Y[1]))
        leaves.append(box(LEAF_X[0], LEAF_X[1], y0, y1, z0, z1))
        yb0, yb1 = sorted((sy * LEAF_Y[1], sy * (LEAF_Y[1] + 4.0)))
        leaves.append(box(LEAF_X[0], bar_front(sy * LEAF_Y[1]) - BAR_T + 0.8, yb0, yb1, z0, z1))   # tip block
    ys = np.linspace(-BAR_HALF, BAR_HALF, 45)
    band = ccw([(bar_front(y), y) for y in ys] + [(bar_front(y) - BAR_T, y) for y in ys[::-1]])
    bar = [band.extrude(BB_T).translate((0, 0, z0))]
    for y in (-BAR_HALF, BAR_HALF):
        bar.append(cyl_z(bar_front(y) - BAR_T / 2, y, z0, z1, BAR_T / 2, seg=32))
    # pusher tabs behind the bar, as tall as the switches (they press the levers)
    for sy in (1, -1):
        y0, y1 = sorted((sy * (SW_Y - 8.0), sy * (SW_Y + 8.0)))
        xb = min(bar_front(y0), bar_front(y1)) - BAR_T + 0.8
        bar.append(box(TAB_X0, xb, y0, y1, z0, SW[2] + 0.5))
    cut = [fl_cut]
    # switch slots: 2 x M2 pilots per switch, slotted +-2.5 mm along x
    for sy in (1, -1):
        for dy in (-4.75, 4.75):
            y = sy * SW_Y + dy
            xc = SW_FACE - 6.5
            cut.append(rrect(xc - 2.5 - 0.9, xc + 2.5 + 0.9, y - 0.9, y + 0.9, 0.89).extrude(9).translate((0, 0, z1 - 8.0)))
    return union(frame + leaves + bar) - union(cut)


def switch_models():
    """The 2 micro switches (picture/checks): body + lever."""
    out = []
    for sy in (1, -1):
        y = sy * SW_Y
        body = box(SW_FACE - SW[1], SW_FACE, y - SW[0] / 2, y + SW[0] / 2, 0.0, SW[2])
        lever = box(SW_FACE, SW_FACE + 2.3, y - SW[0] / 2 + 2.0, y + SW[0] / 2 + 1.0, 1.4, SW[2] - 1.4)
        out += [(body, (30, 30, 34)), (lever, h.STEEL)]
    return out


# ---------------- sumo wedge ----------------
def sumo_wedge():
    t = 6.0
    fl, fl_cut = a.front_flanges(75.0, 95.0, t)
    frame = [fl, rrect(88.0, 100.0, -40.0, 40.0, 2.0).extrude(t).translate((0, 0, -t))]
    # blade: from the frame front (x 96, z -6) down to 1 mm above the floor at x 122
    zf = a.GROUND_Z + 1.0
    prof = ccw([(96.0, -t), (121.0, zf), (124.0, zf), (124.0, zf + 0.6), (100.0, -t)])
    blade = g.along_y(prof.extrude(92.0), 46.0)
    sides = []
    for sy in (1, -1):        # side cheeks (stiffen the blade)
        y0, y1 = sorted((sy * 43.0, sy * 46.0))
        cheek = ccw([(88.0, -t), (121.0, zf), (124.0, zf), (124.0, zf + 0.6), (100.0, 0.0), (88.0, 0.0)])
        sides.append(g.along_y(cheek.extrude(y1 - y0), y1))
    w = union(frame + [blade] + sides) - fl_cut
    return w


# ---------------- ball scoop ----------------
BALL_R = 20.0
SCOOP_C = (131.0, 0.0)
SCOOP_R = 23.5
SCOOP_OPEN = 64.0                # half-angle of the opening (front)


def ball_scoop():
    t = 6.0
    fl, fl_cut = a.front_flanges(75.0, 95.0, t)
    zf = a.GROUND_Z + 2.0
    frame = [fl, rrect(88.0, 99.0, -37.0, 37.0, 2.0).extrude(t).translate((0, 0, -t))]
    # neck: from the frame forward to the C (above the line sensors' view)
    neck = rrect(96.0, SCOOP_C[0] - SCOOP_R + 1.0, -10.0, 10.0, 2.0).extrude(t).translate((0, 0, -t))
    cx, cy = SCOOP_C
    n = 120
    a0, a1 = math.radians(SCOOP_OPEN), math.radians(360 - SCOOP_OPEN)
    outer = [(cx + (SCOOP_R + 2.4) * math.cos(a0 + (a1 - a0) * i / n), cy + (SCOOP_R + 2.4) * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    inner = [(cx + SCOOP_R * math.cos(a1 - (a1 - a0) * i / n), cy + SCOOP_R * math.sin(a1 - (a1 - a0) * i / n)) for i in range(n + 1)]
    c_wall = ccw(outer + inner).extrude(0.0 - zf).translate((0, 0, zf))
    post = box(SCOOP_C[0] - SCOOP_R - 2.4, SCOOP_C[0] - SCOOP_R + 1.0, -10.0, 10.0, zf, 0.0)
    s = union(frame + [neck, c_wall, post]) - fl_cut
    return s


def ball(r=BALL_R):
    return Manifold.sphere(r, 64).translate((SCOOP_C[0] + 4.0, 0.0, a.GROUND_Z + r))


# ============================ CHECKS / OUTPUT ================================
def checks(bump, wedge, scoop):
    print("  Checks")
    ok = a.pieces("bump bumper", bump) & a.pieces("sumo wedge", wedge) & a.pieces("ball scoop", scoop)
    obs = a.obstacles(("plate", "shell", "lsb", "line", "motors", "wheels"))
    for nm, p in (("bump bumper", bump), ("sumo wedge", wedge), ("ball scoop", scoop)):
        ok &= a.collide(nm, p, obs)
    sw = union([m for m, c in switch_models()])
    ok &= a.collide("micro switches", sw, dict(obs, **{"bump bumper": bump}))
    # the flexure: the moving part (bar + leaves) must be separate from the frame except at the roots
    # cut the 2 leaf roots: what is left must fall apart into exactly 2 pieces, the fixed frame and
    # the moving bar with its leaves (so nothing else joins them)
    roots = box(CROSS_X[1] - 0.6, LEAF_X[1] + 0.02, -LEAF_Y[0] - 0.4, LEAF_Y[0] + 0.4, -20, 20)
    n = len((bump - roots).decompose())
    print(f"    flexure: bar + leaves joined to the frame only at the leaf roots: {'OK' if n == 2 else 'PROBLEM'}")
    ok &= n == 2
    # spring: 2 guided leaves, PLA E ~ 3.5 GPa
    L = LEAF_Y[1] - LEAF_Y[0]
    t = LEAF_X[1] - LEAF_X[0]
    k = 2 * 12 * 3500 * (BB_T * t ** 3 / 12) / L ** 3
    strain = 3 * t * TRAVEL_STOP / L ** 2 * 100
    print(f"    spring {k:.2f} N/mm (about {k * 100:.0f} g per mm), stops after {TRAVEL_STOP:.1f} mm, "
          f"leaf strain {strain:.2f} % (PLA is fine below ~1 %)")
    ok &= strain < 1.0
    # wedge edge height, scoop: the ball fits in and through the opening
    wb = wedge.bounding_box()
    print(f"    sumo wedge: edge {wb[2] - a.GROUND_Z:.1f} mm above the floor, reaches x = {wb[3]:.0f}")
    gap = 2 * SCOOP_R * math.sin(math.radians(SCOOP_OPEN))
    print(f"    ball scoop: opening {gap:.1f} mm for a {2 * BALL_R:.0f} mm ball; ball inside clear of the scoop: "
          f"{(ball() ^ scoop).volume():.2f} mm3")
    ok &= gap > 2 * BALL_R + 1 and (ball() ^ scoop).volume() < 0.5
    print("  ALL CHECKS PASSED" if ok else "  SOME CHECKS FAILED")
    return ok


def main():
    print("Front plate pack")
    bump, wedge, scoop = bump_bumper(), sumo_wedge(), ball_scoop()
    ok = checks(bump, wedge, scoop)

    print("  STL files")
    bump_p = g.on_bed(bump)                           # flat side (z = -10) on the bed, tabs up
    wedge_p = g.on_bed(g.flip_z(wedge))               # top face on the bed, blade leans out at 35 deg
    scoop_p = g.on_bed(g.flip_z(scoop))
    a.save(bump_p, HERE, "bump_bumper.stl")
    a.save(wedge_p, HERE, "sumo_wedge.stl")
    a.save(scoop_p, HERE, "ball_scoop.stl")

    print("  Pictures")
    a.render_bed(a.bed_layout([("bump", bump_p)]), a.ADDON, HERE, "bed_bump_bumper.png")
    base = a.robot_items(bumper=False) + a.front_hardware()
    a.image(a.ground(base + [(bump, a.ADDON)] + switch_models()), HERE, "R1_with_bump_bumper.png", az=-35, el=28)
    a.image(a.ground(base + [(wedge, a.ADDON)]), HERE, "R1_with_sumo_wedge.png", az=-30, el=15)
    a.image(a.ground(base + [(scoop, a.ADDON), (ball(), (250, 140, 40))]), HERE, "R1_with_ball_scoop.png", az=-35, el=30)
    top = [(bump, a.ADDON)] + switch_models()
    a.image(top, HERE, "bump_bumper_top.png", az=-90, el=89.9, W=1000, Hh=700)
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
