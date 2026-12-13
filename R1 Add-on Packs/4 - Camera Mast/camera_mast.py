#!/usr/bin/env python3
"""
NAFSAN ROBOTICS R1 add-on 4 - CAMERA MAST
=========================================
A tilting mast on the back of the roof for an ESP32-CAM (live video to your phone's browser over
Wi-Fi while you drive with the R1 app), or a phone holder for a video call.
Fits together with the pan sonar head (that one sits on the front of the roof).

Printed parts (STL/):
  mast_base          3 x M3 x 12 through the roof honeycomb; tilt hinge
  mast               70 mm arm, hinge at both ends (or leave it out: heads also fit the base)
  esp32cam_cradle    holds an ESP32-CAM (27 x 40.5 mm); a small zip tie or band across the back
  phone_holder       phone in landscape, held by a rubber band (mount it on the base, no mast)

Hinges: M3 x 16 screw + nut (the nut sits in a hex pocket). Tighten until the joint holds its angle.
The base and the top of the mast have 2 ears; the mast foot and both heads have a tongue, so a
head fits on the mast or straight on the base.

Run:  python camera_mast.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import addon_common as a                      # noqa: E402
from addon_common import box, cyl_y, cyl_z, union, rrect, g, h, np, CrossSection   # noqa: E402

# ---------------- parameters ----------------
SCREWS = [(-55.2, -15.2), (-55.2, -30.4), (-35.4, -26.6)]
WIRE_HEX = (-42.0, -30.4)              # the 2 power jumpers go down through this roof hole
BASE_T = 4.0
BASE = (-61.0, -30.0, -35.0, -10.0)    # x0, x1, y0, y1
HINGE = (-46.0, -22.0)                 # x, y of the base hinge
AXIS_H = 8.0                           # hinge axis above the base top
TONGUE = 6.0                           # mast tongue thickness
GAP = TONGUE + 0.5                     # between the ears
EAR_T = 4.0
EAR_L = 11.0                           # ear length (x)
MAST_L = 70.0                          # hinge to hinge
MAST_W = 12.0
NUT_FLATS = 5.7

CAM = (27.0, 40.5, 1.2)                # ESP32-CAM board
Z0 = a.ROOF_Z + BASE_T


# ============================ HINGE PIECES ===================================
HEAD_LIFT = 9.0                        # heads: underside this far above their hinge axis (clear of the ears)
EAR_R = 5.5


def clevis(axis=AXIS_H, length=EAR_L, nut=True):
    """Two ears standing on z = 0, hinge axis along y at height `axis`, centred on x = 0, y = 0."""
    ears = []
    for sy in (1, -1):
        y0, y1 = sorted((sy * GAP / 2, sy * (GAP / 2 + EAR_T)))
        prof = (CrossSection.square((length, 0.01)).translate((-length / 2, 0)) +
                CrossSection.circle(EAR_R, 48).translate((0, axis))).hull()
        ears.append(g.along_y(prof.extrude(y1 - y0), y1))
    cut = [cyl_y(-20, 20, 0, axis, a.M3 / 2, seg=32)]
    if nut:     # hex pocket on the outside of the -y ear
        hexp = g.hex_cs(NUT_FLATS / 2).extrude(2.6)
        cut.append(g.along_y(hexp, -(GAP / 2 + EAR_T) + 2.6, 0, axis))
    return union(ears), union(cut)


def tongue(z_top, x0=-5.0, x1=5.0):
    """Hanging tongue: round end on the hinge axis (origin), up to z_top (joins the head)."""
    prof = (CrossSection.circle(MAST_W / 2, 48) + CrossSection.square((x1 - x0, 0.01)).translate((x0, z_top))).hull()
    t = g.along_y(prof.extrude(TONGUE), TONGUE / 2)
    return t - cyl_y(-10, 10, 0, 0, a.M3 / 2, seg=32)


# ============================ PARTS ==========================================
def mast_base():
    x0, x1, y0, y1 = BASE
    add = [rrect(x0, x1, y0, y1, 5.0).extrude(BASE_T).translate((0, 0, a.ROOF_Z))]
    ears, ecut = clevis()
    add.append(ears.translate((HINGE[0], HINGE[1], Z0)))
    cut = [ecut.translate((HINGE[0], HINGE[1], Z0)), a.roof_screw_cuts(SCREWS, Z0)]
    wx, wy = WIRE_HEX
    cut.append(cyl_z(wx, wy, a.ROOF_Z - 1, Z0 + 1, 3.0, seg=32))
    return union(add) - union(cut)


def mast():
    """Hinge axes at (0, 0) [tongue] and (0, MAST_L) [ears] in the x-z plane, thickness along y."""
    r = MAST_W / 2
    top_base = MAST_L - AXIS_H                       # the top ears stand on this level
    bar = g.along_y((CrossSection.circle(r, 48) +
                     CrossSection.square((MAST_W, 0.01)).translate((-r, top_base))).hull().extrude(TONGUE), TONGUE / 2)
    wide = GAP + 2 * EAR_T
    block = box(-r, r, -wide / 2, wide / 2, top_base - 8.0, top_base)
    ears, ecut = clevis(length=MAST_W)
    m = union([bar, block, ears.translate((0, 0, top_base))])
    cut = [cyl_y(-10, 10, 0, 0, a.M3 / 2, seg=32), ecut.translate((0, 0, top_base))]
    for z in (18.0, 32.0, 46.0):                     # wire clips: notches on the back edge
        cut.append(box(-r - 1, -r + 2.2, -TONGUE, TONGUE, z - 1.5, z + 1.5))
    return m - union(cut)


def esp32cam_cradle():
    """Hinge axis at the origin, board above it facing +x (board front plane x = 0)."""
    bw, bh, bt = CAM
    zb = HEAD_LIFT + 2.5                    # bottom edge of the board
    side = bw / 2 + 0.3
    add, cut = [], []
    for sy in (1, -1):                      # side rails
        y0, y1 = sorted((sy * (side - 2.2), sy * (side + 2.2)))
        add.append(box(-bt - 2.0, 1.6, y0, y1, zb - 2.5, zb + bh + 1.0))
    add.append(box(-bt - 2.0, 1.6, -side - 2.2, side + 2.2, zb - 2.5, zb + 0.5))     # bottom rail
    # board slot: the board slides down from the top behind the front lips
    cut.append(box(-bt - 0.4, 0.0, -side, side, zb - 0.01, zb + bh + 5))
    # front window (lip 2 mm round the board)
    cut.append(box(-1, 5, -bw / 2 + 2.0, bw / 2 - 2.0, zb + 2.0, zb + bh + 5))
    # behind the board: open between the rails (pin headers and jumpers)
    cut.append(box(-10, -bt - 0.4 + 0.01, -side + 1.2, side - 1.2, zb + 0.5, zb + bh + 5))
    # band / zip-tie notches on the rail backs
    for z in (zb + 10.0, zb + bh - 8.0):
        for sy in (1, -1):
            y0, y1 = sorted((sy * (side + 0.8), sy * (side + 2.3)))
            cut.append(box(-bt - 2.1, 0.5, y0, y1, z - 2.0, z + 2.0))
    ax = -bt / 2
    add.append(tongue(zb - 2.0, -bt - 2.0 - ax, 1.6 - ax).translate((ax, 0, 0)))
    return union(add) - union(cut), ax


def phone_holder():
    """Phone in landscape behind (-x of) a back plate, standing on a ledge; a band round the top.
    Hinge axis at the origin, under the ledge."""
    pw, ph, pt = 70.0, 46.0, 3.0
    zb = HEAD_LIFT + 3.0
    ledge_d = 13.0                     # phones up to 12 mm thick (with case)
    add = [box(-pt, 0, -pw / 2, pw / 2, zb, zb + ph),                       # back plate
           box(-pt - ledge_d, 0, -pw / 2, pw / 2, zb - 3.0, zb),            # ledge
           box(-pt - ledge_d - 2.5, -pt - ledge_d, -pw / 2, pw / 2, zb - 3.0, zb + 5.0)]   # lip
    for sy in (1, -1):                 # band hooks at the top corners, on the front
        y = sy * (pw / 2 - 5)
        add.append(box(0, 5.0, y - 3, y + 3, zb + ph - 10, zb + ph - 7))
        add.append(box(3.0, 5.0, y - 3, y + 3, zb + ph - 10, zb + ph - 2))
    ax = -pt - ledge_d / 2
    add.append(tongue(zb - 2.0, -8.0, 8.0).translate((ax, 0, 0)))
    cut = []
    for sy in (1, -1):                 # lighten the plate
        cut.append(g.along_x(rrect(sy * 12 - 8, sy * 12 + 8, zb + 10, zb + ph - 14, 4).extrude(10), -5))
    return union(add) - union(cut), ax


# ============================ POSES ==========================================
def base_axis():
    return np.array([HINGE[0], HINGE[1], Z0 + AXIS_H])


def mast_world(m, tilt):
    """Mast standing on the base hinge, leaning back by `tilt` degrees (0 = vertical)."""
    p = base_axis()
    return a.rot_about_axis(m.translate(tuple(p)), tuple(p), (0, 1, 0), -tilt)


def head_world(head, head_ax, top, tilt):
    """A head on the hinge at `top` (world point), pitched down by tilt degrees."""
    m = head.translate((-head_ax, 0, 0)).translate(tuple(top))
    return a.rot_about_axis(m, tuple(top), (0, 1, 0), tilt)


def cam_board_items(cx_ax):
    """ESP32-CAM picture in the cradle frame."""
    bw, bh, bt = CAM
    zb = HEAD_LIFT + 2.5
    pcb = box(-bt, 0, -bw / 2, bw / 2, zb, zb + bh)
    shield = box(0, 3.2, -9.0, 9.0, zb + 6.0, zb + 31.5)
    cam = box(3.2, 7.0, -4.25, 4.25, zb + 26.0, zb + 34.5)
    lens = g.cyl_x(7.0, 9.5, 0, zb + 30.3, 3.0, seg=32)
    hdr = box(-bt - 2.5, -bt, -bw / 2 + 0.6, -bw / 2 + 3.1, zb + 1.0, zb + 21.3) + \
        box(-bt - 2.5, -bt, bw / 2 - 3.1, bw / 2 - 0.6, zb + 1.0, zb + 21.3)
    out = [(pcb, (20, 20, 22)), (shield, h.SILVER), (cam, (30, 30, 34)), (lens, (60, 80, 140)), (hdr, (20, 20, 22))]
    return [(m.translate((-cx_ax, 0, 0)), c) for m, c in out]


# ============================ CHECKS / OUTPUT ================================
def checks(base, m, cradle, phone):
    print("  Checks")
    ok = a.pieces("mast base", base) & a.pieces("mast", m) & a.pieces("ESP32-CAM cradle", cradle[0]) \
        & a.pieces("phone holder", phone[0])
    a.check_roof_holes(SCREWS + [WIRE_HEX])
    obs = a.obstacles(("shell", "electronics"))
    ok &= a.collide("mast base", base, {"body shell": obs["body shell"]})
    hw = union([mm for mm, c in a.roof_hardware(SCREWS, BASE_T)])
    ok &= a.collide("roof screws/nuts", hw, {"Uno + battery + L298N": obs["electronics"]})
    sw = union([mm for mm, c in h.switch_and_leds()])
    ok &= a.collide("mast base", base, {"roof switch": sw})
    # tilt range of the mast on the base, and of the cradle on the mast
    rng = True
    for t in range(-30, 31, 10):
        mw = mast_world(m, t)
        v = (mw ^ base).volume() + (mw ^ obs["body shell"]).volume()
        if v > 0.5:
            rng = False
            print(f"    COLLISION mast at {t} deg: {v:.1f} mm3")
    print(f"    mast tilts -30..+30 deg: {'clear' if rng else 'PROBLEM'}")
    ok &= rng
    # the tongue must fit between the ears
    ears_gap = (mast_world(m, 0) ^ base).volume()
    print(f"    mast tongue in the base hinge: overlap {ears_gap:.2f} mm3")
    print("  ALL CHECKS PASSED" if ok else "  SOME CHECKS FAILED")
    return ok


def main():
    print("Camera mast")
    base, m = mast_base(), mast()
    cradle, phone = esp32cam_cradle(), phone_holder()
    ok = checks(base, m, cradle, phone)

    print("  STL files")
    base_p = g.on_bed(base)
    mast_p = g.on_bed(m.rotate((0, 90, 0)))                 # on its edge: the top ears stand up
    cr_p = g.on_bed(cradle[0].rotate((0, 90, 0)))           # front lip on the bed
    ph_p = g.on_bed(phone[0].rotate((0, 90, 0)))            # front of the plate on the bed
    a.save(base_p, HERE, "mast_base.stl")
    a.save(mast_p, HERE, "mast.stl")
    a.save(cr_p, HERE, "esp32cam_cradle.stl")
    a.save(ph_p, HERE, "phone_holder.stl")
    bed = a.bed_layout([("base", base_p), ("mast", mast_p), ("cradle", cr_p), ("phone", ph_p)])
    a.save(union([p for _, p in bed]), HERE, "BED_camera_mast_all_parts.stl")

    print("  Pictures")
    a.render_bed(bed, a.ADDON, HERE, "bed_layout.png")
    tilt, cam_tilt = 0.0, 10.0
    mw = mast_world(m, tilt)
    top = base_axis() + np.array([0, 0, MAST_L])
    it = a.robot_items() + [(base, a.ADDON), (mw, a.ADDON)] + a.roof_hardware(SCREWS, BASE_T)
    it += [(head_world(cradle[0], cradle[1], top, cam_tilt), a.ADDON)]
    it += [(head_world(mm, cradle[1], top, cam_tilt), c) for mm, c in cam_board_items(0.0)]
    a.image(a.ground(it), HERE, "R1_with_camera_mast.png", az=-35, el=18)
    it2 = a.robot_items() + [(base, a.ADDON)] + a.roof_hardware(SCREWS, BASE_T)
    ph_world = head_world(phone[0], phone[1], base_axis(), -8.0)
    phone_dummy = head_world(box(-3.0 - 9.5, -3.0, -76, 76, HEAD_LIFT + 3.0, HEAD_LIFT + 3.0 + 72), phone[1], base_axis(), -8.0)
    it2 += [(ph_world, a.ADDON), (phone_dummy, (35, 36, 40))]
    a.image(a.ground(it2), HERE, "R1_with_phone_holder.png", az=150, el=20)
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
