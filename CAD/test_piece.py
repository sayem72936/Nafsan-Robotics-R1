#!/usr/bin/env python3
"""ROBOT 1 - quick fit-test piece (about 15-20 min on an Ender 3 V3 KE).

Checks, before the big prints:
  * TT motor shaft fit in the wheel hub   - 3 hubs: 1 bump = tight (-0.1), 2 = default, 3 = loose (+0.1)
  * TT motor mounting-hole position        - the same bracket, slots and nut trap as the chassis
  * HC-SR04 "eye" holes                     - the same 2 holes as the body shell
  * M3 screws                               - one clearance hole (3.4) and one self-tap pilot column (2.6)

Run: python test_piece.py   ->  ../STL/08_FIT_TEST_print_first.stl and ../Images/part_fit_test.png
"""
import os

from manifold3d import CrossSection, Manifold

import robot1_generator as g

T = g.PLATE_T                 # 3.5 mm, same as the chassis plate
SLAB_X, SLAB_Y0, SLAB_Y1 = 103.0, -7.0, 45.0
BR_Y0, BR_Y1 = 20.0, 20.0 + g.BRACKET_T       # bracket wall; the motor rests on y > 25
BR_X = 50.0                                     # centre of the motor holes


def build():
    add = [g.rrect(0, SLAB_X, SLAB_Y0, SLAB_Y1, 4).extrude(T)]
    cut = []

    # ---- motor bracket: identical to the chassis one, printed the same way up --------------------
    # On the robot the plate is on top and the bracket hangs down; here the plate is on the bed and
    # the bracket stands up, exactly like the chassis plate STL.
    z_top = T + (g.MOTOR_HOLE_DZ * 2 + 4.5 + (g.MOTOR_HEIGHT / 2 - g.MOTOR_HOLE_DZ))   # 28 mm
    add.append(g.box(BR_X - 11, BR_X + 11, BR_Y0, BR_Y1, T - 0.5, z_top))
    for hz in (T + g.MOTOR_HEIGHT / 2 - g.MOTOR_HOLE_DZ, T + g.MOTOR_HEIGHT / 2 + g.MOTOR_HOLE_DZ):
        cut.append(Manifold.hull(g.cyl_y(BR_Y0 - 1, BR_Y1 + 1, BR_X - g.SLOT_PLAY, hz, g.M3 / 2, 32) +
                                 g.cyl_y(BR_Y0 - 1, BR_Y1 + 1, BR_X + g.SLOT_PLAY, hz, g.M3 / 2, 32)))
        hx = g.hex_cs(5.7 / 2)
        nut = Manifold.hull(hx.extrude(2.6).translate((-g.SLOT_PLAY, 0, 0)) +
                            hx.extrude(2.6).translate((g.SLOT_PLAY, 0, 0)))
        cut.append(g.along_y(nut, BR_Y0 + 2.6, BR_X, hz))     # nut trap on the side away from the motor

    # ---- 3 wheel hubs with the TT double-D shaft hole -----------------------------------------
    for k, (x, delta) in enumerate(((10.0, -0.1), (27.0, 0.0), (44.0, 0.1))):
        add.append(g.cyl_z(x, 9.0, T - 0.5, T + 10.0, 7.0))
        d, flat = g.SHAFT_D + delta, g.SHAFT_FLAT + delta
        dhole = (Manifold.cylinder(9.0, d / 2, d / 2, 48) ^
                 Manifold.cube((flat, 10, 10), True).translate((0, 0, 4.5)))
        cut.append(dhole.translate((x, 9.0, T + 10.0 - 8.5)))
        for j in range(k + 1):                                   # 1, 2 or 3 bumps
            add.append(g.cyl_z(x - (k) * 2.0 + j * 4.0, -3.5, T - 0.5, T + 1.2, 1.2, seg=20))

    # ---- HC-SR04 eye holes (same size + spacing as the shell) ---------------------------------
    for x in (79.5 - g.EYE_DY, 79.5 + g.EYE_DY):
        cut.append(g.cyl_z(x, 9.0, -1, T + 1, g.EYE_HOLE_R))

    # ---- M3 tests: clearance hole and a self-tap pilot column (like the shell columns) --------
    cut.append(g.cyl_z(95.0, 26.0, -1, T + 1, g.M3 / 2, seg=32))
    add.append(g.cyl_z(95.0, 38.0, T - 0.5, T + 12.0, 3.5, seg=40))
    cut.append(g.cyl_z(95.0, 38.0, T + 0.6, T + 13.0, g.M3_TAP / 2, seg=24))

    return g.union(add) - g.union(cut)


def main():
    part = build()
    g.save_stl(g.on_bed(part), "08_FIT_TEST_print_first.stl")
    g.render([(g.on_bed(part), (255, 120, 20))], os.path.join(g.IMG_DIR, "part_fit_test.png"),
             az=-120, el=38, W=1000, Hh=650)


if __name__ == "__main__":
    main()
