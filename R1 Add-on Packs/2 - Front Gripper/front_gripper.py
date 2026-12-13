#!/usr/bin/env python3
"""
NAFSAN ROBOTICS R1 add-on 2 - FRONT GRIPPER
===========================================
A lifting claw in place of the front bumper. One servo lifts the arm, one opens and closes the
claw. Grips things 15-42 mm wide (a ping-pong ball, a small can, a foam cube) and lifts them about
40 mm. The line-sensor bracket can stay fitted.

Printed parts (STL/):
  gripper_base     bolts on with the 2 bumper screws; holds the LIFT servo on its side
  gripper_arm      the U-shaped lift arm with the claw frame and the fixed finger (one piece)
  claw_jaw         the moving finger, on the CLAW servo's horn
  pivot_spacer     3.6 mm spacer for the arm's free pivot

Run:  python front_gripper.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import addon_common as a                      # noqa: E402
from addon_common import box, cyl_y, cyl_z, union, rrect, g, h, np   # noqa: E402

# ---------------- parameters ----------------
XL, ZL = 112.0, -8.35            # lift axis (along y)
FLOOR = 6.0                      # cage floor behind the lift servo (the pivot screw threads into it)
SPACER = 3.6                     # pivot spacer between the cage floor and the left arm
ARM_T = 4.0
HB = a.HORN_TOP - a.HORN_T       # 29.3: underside of a part sitting on a horn
YB = (33.3 - (FLOOR + SPACER + ARM_T)) / 2     # lift servo body bottom (world y): arms symmetric
LIFT_MAX = 55.0                  # degrees up

XS, YS = 140.0, 27.0             # claw servo shaft (vertical, pointing down)
FRAME_Z = (0.5, 3.5)             # claw frame plate
ZBB = FRAME_Z[0] + a.SV_TAB_Z    # claw servo body bottom (world z, the servo stands upside down)
FINGER_X = (XS + 8.0, XS + 40.0)
FINGER_BOTTOM = a.GROUND_Z + 2.0
FIXED_Y = (-20.45 - 3.0, -20.45)  # fixed finger (inner face at -20.45)
JAW_W = 10.0
CLAW_CLOSE_MAX = 70.0

LIFT_M = a.frame_matrix((XL, YB, ZL), (1, 0, 0), (0, -1, 0))   # lift servo local -> world
CLAW_M = a.frame_matrix((XS, YS, ZBB), (-1, 0, 0), (0, 0, -1))  # claw servo local -> world


def right_arm_y():
    return (YB - HB - ARM_T, YB - HB)


def left_arm_y():
    y0 = YB + FLOOR + SPACER
    return (y0, y0 + ARM_T)


# ============================ PARTS ==========================================
def gripper_base():
    fl, fl_cut = a.front_flanges(75.0, 95.0, 4.0)
    add = [fl, box(88.5, 95.0, -36.0, 36.0, -6.0, 0.0)]
    t_add, t_cut = a.servo_tab_mount(cage=True, floor=FLOOR, slots=True)
    cage = a.place(t_add, LIFT_M)
    # open the lower side of the cage (prints upside down: no bridge)
    cage = cage - box(60, 160, -60, 60, ZL - 30, ZL - a.SV_W / 2 - a.POCKET)
    add.append(cage)
    cut = [fl_cut, a.place(t_cut, LIFT_M)]
    # notch in the beam for the servo's rear tab (it sticks out of the cage on the -y side)
    cut.append(box(89.8, 96.0, YB - a.SV_TAB_Z - a.SV_TAB_T - 0.6, YB - a.SV_TAB_Z + 0.3, -6.5, -1.8))
    # pivot: M3 pilot through the floor, on the shaft axis
    cut.append(cyl_y(YB - 1, YB + FLOOR + 1, XL, ZL, a.M3_TAP / 2, seg=32))
    try:   # NAFSAN on the front of the beam
        txt = g._text("NAFSAN", 4.0, g.BLACK, 0.06, lambda u, v: (u, -5.0 + v))
        cut.append(g.along_x(txt.extrude(1.6), 94.4))
    except (FileNotFoundError, ValueError, KeyError):
        pass
    return union(add) - union(cut)


def arm_outline():
    """Side outline (x, z) of one arm at alpha = 0: round end on the pivot, rising to the claw frame."""
    end = a.CrossSection.circle(7.0, 48).translate((XL, ZL))
    tip = a.CrossSection.square((XS - 12.0 - (XS - 22.0), FRAME_Z[1] + 1.5 - (-6.0))).translate((XS - 22.0, -6.0))
    return (end + tip).hull()


def gripper_arm():
    prof = arm_outline()                           # (u = x, v = z) -> extrude along y
    arms = []
    for y0, y1 in (right_arm_y(), left_arm_y()):
        arms.append(g.along_y(prof.extrude(y1 - y0), y1))
    frame_y0, frame_y1 = FIXED_Y[0], YS + a.SV_W / 2 + a.POCKET + 2.0
    frame = box(XS - 22.0, FINGER_X[1], frame_y0, frame_y1, FRAME_Z[0], FRAME_Z[1])
    # claw servo holder in the frame plate
    t_add, t_cut = a.servo_tab_mount(t=FRAME_Z[1] - FRAME_Z[0])
    frame = frame + a.place(t_add, CLAW_M)
    fixed = box(FINGER_X[0] - 6.0, FINGER_X[1], FIXED_Y[0], FIXED_Y[1], FINGER_BOTTOM, FRAME_Z[1])
    # grip ribs on the inside of the fixed finger
    ribs = [box(x - 0.8, x + 0.8, FIXED_Y[1] - 0.1, FIXED_Y[1] + 1.2, FINGER_BOTTOM + 2, FRAME_Z[0] - 6)
            for x in np.arange(FINGER_X[0] + 4, FINGER_X[1] - 2, 6.0)]
    part = union(arms + [frame, fixed] + ribs)
    cut = [a.place(t_cut, CLAW_M)]
    # right arm: horn slot + M2 screw into the lift servo shaft
    cut.append(a.place(a.horn_socket(HB, ARM_T), LIFT_M))
    # left arm: M3 clearance for the pivot screw
    ly0, ly1 = left_arm_y()
    cut.append(cyl_y(ly0 - 1, ly1 + 1, XL, ZL, a.M3 / 2, seg=32))
    # lighten the frame plate between the arms (and see the jaw from above)
    cut.append(rrect(XS - 19.0, XS - 11.5, -15.0, 15.0, 2.5).extrude(10).translate((0, 0, -2)))
    cut.append(rrect(FINGER_X[0] + 2, FINGER_X[1] - 4, -14.0, 14.0, 4.0).extrude(10).translate((0, 0, -2)))
    return part - union(cut)


def claw_jaw_local():
    """Moving jaw in the claw servo's local frame (sits on the horn, arm of the horn towards -x local
    = forward in the world). The finger hangs below (local +z)."""
    hub = a.CrossSection.circle(6.0, 48)
    bar = rrect(-(FINGER_X[1] - XS), 0.0, -JAW_W / 2, JAW_W / 2, 3.0)   # local x = -(world x - XS)
    plate = (hub + bar).hull().extrude(4.0).translate((0, 0, HB))
    # finger: on the inner side (world -y side = local -y), from the plate down (local +z) to the floor
    fz1 = ZBB - FINGER_BOTTOM
    finger = box(-(FINGER_X[1] - XS), -(FINGER_X[0] - XS), -JAW_W / 2, -JAW_W / 2 + 3.0, HB, fz1)
    ribs = [box(-(x - XS) - 0.8, -(x - XS) + 0.8, -JAW_W / 2 - 1.2, -JAW_W / 2 + 0.1, HB + 8, fz1 - 2)
            for x in np.arange(FINGER_X[0] + 4, FINGER_X[1] - 2, 6.0)]
    jaw = union([plate, finger] + ribs)
    return jaw - a.horn_socket(HB, 4.0).rotate((0, 0, 180))


def pivot_spacer():
    return cyl_z(0, 0, 0, SPACER - 0.2, 4.5, seg=48) - cyl_z(0, 0, -1, SPACER + 1, a.M3 / 2, seg=32)


# ============================ POSES ==========================================
def lift(m, alpha):
    """Turn a part of the arm assembly up by alpha degrees about the lift axis."""
    return a.rot_about_axis(m, (XL, 0, ZL), (0, -1, 0), alpha)


def jaw_at(jaw_local, close):
    """Moving jaw (world) closed by `close` degrees (0 = open). Closing turns the finger towards -y."""
    m = jaw_local.rotate((0, 0, close))
    return a.place(m, CLAW_M)


def claw_servo_items():
    return a.place_items(a.sg90_model(horn_deg=180), CLAW_M)


def lift_servo_items():
    return a.place_items(a.sg90_model(), LIFT_M)


def hardware():
    s = [h.screw(12, "pan").rotate((90, 0, 0)).translate((XL, left_arm_y()[1] + 0.01, ZL))]
    sp = [cyl_y(YB + FLOOR, YB + FLOOR + SPACER - 0.2, XL, ZL, 4.5) - cyl_y(0, 40, XL, ZL, a.M3 / 2)]
    return [(union(s), h.STEEL), (union(sp), a.ADDON)] + a.front_hardware()


# ============================ CHECKS =========================================
def checks(base, arm, jaw_l):
    print("  Checks")
    ok = a.pieces("gripper base", base) & a.pieces("gripper arm", arm) & a.pieces("claw jaw", jaw_l) \
        & a.pieces("pivot spacer", pivot_spacer())
    obs = a.obstacles(("plate", "shell", "lsb", "line", "motors", "wheels"))
    ok &= a.collide("gripper base (bumper removed)", base, obs)
    lift_sv = a.place(a.sg90_solid(), LIFT_M)
    claw_sv = a.place(a.sg90_solid(), CLAW_M)
    ok &= a.collide("lift servo", lift_sv, {"gripper base": base})
    ok &= a.collide("claw servo", claw_sv, {"gripper arm": arm})
    # lift the arm 0 .. LIFT_MAX: arm, claw servo and jaw must clear the base, lift servo and robot
    sweep = True
    for al in range(0, int(LIFT_MAX) + 1, 5):
        parts = {"arm": lift(arm, al), "claw servo": lift(claw_sv, al), "jaw": lift(jaw_at(jaw_l, 0), al)}
        for pn, p in parts.items():
            for on, o in list(obs.items()) + [("gripper base", base), ("lift servo", lift_sv)]:
                if pn == "arm" and on == "lift servo":
                    o = o - a.place(cyl_z(0, 0, 25, 40, 4.5), LIFT_M)    # the spline sits in the horn slot
                v = (p ^ o).volume()
                if v > 0.5:
                    sweep = False
                    print(f"    COLLISION lift {al} deg: {pn} x {on}: {v:.1f} mm3")
    print(f"    arm lifts 0..{LIFT_MAX:.0f} deg: {'clear' if sweep else 'PROBLEM'}")
    ok &= sweep
    # claw: open (0) .. closed (CLAW_CLOSE_MAX) without touching the arm/frame/fixed finger or servo
    claw_ok = True
    for c in range(0, int(CLAW_CLOSE_MAX) + 1, 10):
        j = jaw_at(jaw_l, c)
        for on, o in (("gripper arm", arm), ("claw servo", claw_sv - a.place(cyl_z(0, 0, 25, 40, 4.5), CLAW_M))):
            v = (j ^ o).volume()
            if v > 0.5:
                claw_ok = False
                print(f"    COLLISION claw closed {c} deg: jaw x {on}: {v:.1f} mm3")
    print(f"    claw closes 0..{CLAW_CLOSE_MAX:.0f} deg: {'clear' if claw_ok else 'PROBLEM'}")
    ok &= claw_ok
    # opening and lift height
    gap = (YS - JAW_W / 2) - FIXED_Y[1]
    jb = lift(jaw_at(jaw_l, 0), LIFT_MAX).bounding_box()
    print(f"    claw opening {gap:.1f} mm, fingers {FINGER_BOTTOM - a.GROUND_Z:.1f} mm above the floor, "
          f"lifted {jb[2] - FINGER_BOTTOM:.0f} mm at {LIFT_MAX:.0f} deg")
    print("  ALL CHECKS PASSED" if ok else "  SOME CHECKS FAILED")
    return ok


def main():
    print("Front gripper")
    base, arm, jaw_l = gripper_base(), gripper_arm(), claw_jaw_local()
    ok = checks(base, arm, jaw_l)

    print("  STL files")
    base_p = g.on_bed(g.flip_z(base))                            # top face on the bed
    arm_p = g.on_bed(arm.rotate((0, 90, 0)))                     # claw front on the bed, arms up
    jaw_p = g.on_bed(jaw_l)                                      # horn face on the bed, finger up
    sp_p = g.on_bed(pivot_spacer())
    a.save(base_p, HERE, "gripper_base.stl")
    a.save(arm_p, HERE, "gripper_arm.stl")
    a.save(jaw_p, HERE, "claw_jaw.stl")
    a.save(sp_p, HERE, "pivot_spacer.stl")
    bed = a.bed_layout([("base", base_p), ("arm", arm_p), ("jaw", jaw_p), ("spacer", sp_p)])
    a.save(union([p for _, p in bed]), HERE, "BED_front_gripper_all_parts.stl")

    print("  Pictures")
    a.render_bed(bed, a.ADDON, HERE, "bed_layout.png")
    for al, cl, name, az, el in ((0, 0, "R1_with_gripper.png", -32, 18), (45, 35, "R1_gripper_lifted.png", -60, 15)):
        it = a.robot_items(bumper=False) + [(base, a.ADDON)] + lift_servo_items() + hardware()
        moving = [(arm, a.ADDON), (jaw_at(jaw_l, cl), a.ADDON2)] + claw_servo_items()
        it += [(lift(m, al), c) for m, c in moving]
        if cl:   # a ping-pong ball in the claw
            ball = a.Manifold.sphere(20.0, 64).translate(((FINGER_X[0] + FINGER_X[1]) / 2 - 2, 0.0, FINGER_BOTTOM + 18))
            it.append((lift(ball, al), (250, 140, 40)))
        a.image(a.ground(it), HERE, name, az=az, el=el)
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
