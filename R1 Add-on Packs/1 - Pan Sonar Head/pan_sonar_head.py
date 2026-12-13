#!/usr/bin/env python3
"""
NAFSAN ROBOTICS R1 add-on 1 - PAN SONAR HEAD
============================================
The HC-SR04 moves from inside the shell into a robot head on top of an SG90 servo, so the robot
can look left and right before it turns (obstacle-avoid mode picks the side with more room).

Printed parts (STL/):
  pan_base_tower      roof base + servo tower (4 x M3 x 12 through the roof honeycomb)
  pan_head            the head: holds the HC-SR04 (clicks in from behind), sits on the servo horn
  eye_cap_cable       C-shaped cap for the LEFT eye hole of the shell: the wires go in through it
  eye_cap_blank       cap for the RIGHT eye hole

Run:  python pan_sonar_head.py      (needs manifold3d + numpy, like the R1 generator)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import addon_common as a                      # noqa: E402
from addon_common import box, cyl_x, cyl_z, union, rrect, g, h   # noqa: E402

# ---------------- parameters ----------------
PX = 50.0                          # servo shaft (x) on the roof centre line
BASE_T = 4.0
BASE = dict(x0=17.0, x1=64.0, y=21.0, r=6.0)
SCREWS = [(24.0, 15.2), (24.0, -15.2), (50.4, 15.2), (50.4, -15.2)]
Z0 = a.ROOF_Z + BASE_T             # servo floor = top of the base; origin of the servo frame

# head (servo-local coordinates: origin on the shaft axis at the servo floor, x forward)
HB = a.HORN_TOP - a.HORN_T         # underside of the head = underside of the horn arm
HEAD_FRONT, HEAD_BACK = 16.0, -12.0
HEAD_W = 28.5                      # half width
WALL = 2.0
FLOOR_T = 4.0
INNER_H = 43.0                     # room for the board + the jumper plugs under it
SR_GAP = 5.0                       # PCB front -> inside of the front wall (crystal)
PCB = (45.0, 20.0, 1.6)
EYE_R = 8.5                        # transducers are 16 mm
WIRE_HOLE = (8.0, 0.0, 3.5)        # (x, y, r) in the floor
TOP = HB + FLOOR_T + INNER_H       # underside of the head's top plate

# shell eye holes (for the caps)
EYE_Z = g.PLATE_T + g.SHELL_H - g.SHELL_WALL - g.SR04_BOARD[1] / 2
EYE_HOLE_D = 2 * g.EYE_HOLE_R      # 17.4
BEZEL_X = g.PLATE_X + 2.0          # front face of the eye bezel


def world(m):
    """servo-local -> plate coordinates (the servo stands upright, shaft up, body towards -x)."""
    return m.translate((PX, 0, Z0))


# ============================ PARTS ==========================================
def base_tower():
    o = BASE
    add = [rrect(o["x0"], o["x1"], -o["y"], o["y"], o["r"]).extrude(BASE_T).translate((0, 0, a.ROOF_Z))]
    t_add, t_cut = a.servo_tab_mount(cage=True, floor=0.0)
    add.append(world(t_add))
    cut = [world(t_cut), a.roof_screw_cuts(SCREWS, Z0)]
    # cable groove from the tower's front slot to the front edge of the base (wires go to the eye hole)
    cut.append(box(PX + a.SV_X1, o["x1"] + 1, -2.6, 2.6, Z0 - 1.2, Z0 + 1))
    # NAFSAN on the base, behind the tower
    try:
        txt = g._text("NAFSAN", 4.0, g.BLACK, 0.06, lambda u, v: (21.5 + v, -u))
        cut.append(txt.extrude(1.6).translate((0, 0, Z0 - 0.6)))
    except (FileNotFoundError, ValueError, KeyError):
        pass
    return union(add) - union(cut)


def head_local():
    """The head in servo-local coordinates, facing +x."""
    f0, f1 = HEAD_FRONT - WALL, HEAD_FRONT
    zb, zt = HB, TOP + WALL
    add = [box(HEAD_BACK, f1, -HEAD_W, HEAD_W, zb, zb + FLOOR_T),          # floor
           box(f0, f1, -HEAD_W, HEAD_W, zb, zt),                              # front
           box(HEAD_BACK, f1, -HEAD_W, HEAD_W, TOP, zt)]                       # top
    for sy in (1, -1):                                                         # sides
        add.append(box(HEAD_BACK, f1, min(sy * (HEAD_W - WALL), sy * HEAD_W),
                       max(sy * (HEAD_W - WALL), sy * HEAD_W), zb, zt))
    cut = []
    pf = f0 - SR_GAP                       # PCB front face
    pb = pf - PCB[2]                       # PCB back face
    hw = PCB[0] / 2
    pcb_top = TOP - 0.5
    ez = pcb_top - PCB[1] / 2
    bz0 = ez - PCB[1] / 2
    # eyes
    for sy in (1, -1):
        cut.append(cyl_x(f0 - 1, f1 + 1, sy * g.EYE_DY, ez, EYE_R))
        ring = cyl_x(f1 - 0.6, f1 + 1, sy * g.EYE_DY, ez, EYE_R + 2.6) - cyl_x(f1 - 1, f1 + 2, sy * g.EYE_DY, ez, EYE_R + 1.6)
        cut.append(ring)                                                       # engraved bezel ring
    # board stops: 4 pads on the inside of the front wall, at the corners of the board
    for sy in (1, -1):
        y0, y1 = sorted((sy * 14.0, sy * (hw + 0.3)))
        add.append(box(pf, f0 + 0.5, y0, y1, ez + 8.7, TOP + 0.5))
        add.append(box(pf, f0 + 0.5, y0, y1, zb + FLOOR_T - 0.5, ez - 8.7))
    # 2 flexible fingers with hooks (as in the R1 shell): they hang from the front wall
    for sy in (1, -1):
        y0, y1 = sorted((sy * (hw + 0.5), sy * (hw + 2.7)))
        add.append(box(pb - 5.0, f0 + 0.5, y0, y1, ez - 7.0, ez + 7.0))
        face, tip = sy * (hw + 0.5), sy * (hw - 0.5)
        pts = []
        for z in (ez - 7.0, ez + 7.0):
            pts += [(pb - 3.6, face, z), (pb - 0.8, tip, z), (pb - 0.6, tip, z), (pb + 0.4, face, z)]
        add.append(g.Manifold.hull_points(g.np.array(pts, float)))
    # mouth grille under the eyes
    for z, w, n in ((zb + 21.0, 30.0, 5), (zb + 15.5, 24.0, 4), (zb + 10.0, 16.0, 3)):
        seg = (w - (n - 1) * 1.6) / n
        for k in range(n):
            y0 = -w / 2 + k * (seg + 1.6)
            cut.append(g.along_x(rrect(y0, y0 + seg, z - 1.6, z + 1.6, 1.0).extrude(10), f0 - 3))
    # floor: horn slot (arm towards +y, clear of the wire hole), wire hole
    cut.append(a.horn_socket(HB, FLOOR_T).rotate((0, 0, 90)))
    wx, wy, wr = WIRE_HOLE
    cut.append(cyl_z(wx, wy, zb - 1, zb + FLOOR_T + 1, wr, seg=40))
    # screwdriver hole in the top, over the shaft (for the horn screw)
    cut.append(cyl_z(0, 0, TOP - 1, zt + 1, 3.0, seg=40))
    # NAFSAN on the top, reads from behind
    try:
        txt = g._text("NAFSAN", 5.0, g.BLACK, 0.06, lambda u, v: (-6.0 + v, -u))
        cut.append(txt.extrude(1.6).translate((0, 0, zt - 0.6)))
    except (FileNotFoundError, ValueError, KeyError):
        pass
    return union(add) - union(cut), dict(pf=pf, pb=pb, ez=ez, bz0=bz0)


def eye_cap(cable):
    """Cap for an eye hole of the shell, in its own frame: face on z = 0, plug up (+z)."""
    plug_len = (BEZEL_X - (g.PLATE_X - g.SHELL_WALL)) - 0.3
    face = cyl_z(0, 0, 0, 1.6, 10.4, seg=64)
    plug = cyl_z(0, 0, 1.6, 1.6 + plug_len, EYE_HOLE_D / 2 - 0.25, seg=64)
    ribs = union([box(-0.6, 0.6, EYE_HOLE_D / 2 - 0.6, EYE_HOLE_D / 2 + 0.15, 1.6, 1.6 + plug_len)
                  .rotate((0, 0, k * 120 + 30)) for k in range(3)])
    lens = cyl_z(0, 0, -0.01, 0.6, 6.0, seg=64) - cyl_z(0, 0, -1, 1, 5.0, seg=64)   # engraved ring
    cap = face + plug + ribs - lens
    if cable:   # open slot for the wires (servo lead + 4 jumpers), open at the bottom (-y)
        cap = cap - box(-5.0, 5.0, -20, -1.0, -1, 20)
    else:
        cap = cap - cyl_z(0, 0, 3.0, 20, EYE_HOLE_D / 2 - 1.8, seg=48)    # hollow plug
    return cap


def place_cap(cap, sy):
    """Cap frame -> plate coordinates (face against the bezel, plug pointing back into the hole)."""
    m = cap.transform(g.np.array([[0, 0, -1, BEZEL_X + 1.6], [1, 0, 0, sy * g.EYE_DY], [0, -1, 0, EYE_Z]], float))
    return m


# ============================ ASSEMBLY / CHECKS ==============================
def head_at(head, deg):
    return world(head.rotate((0, 0, deg)))


def sr04_in_head(info, deg):
    """Picture of the HC-SR04 inside the head (servo-local -> world, turned by deg)."""
    items = h.sr04()
    ez_world = g.PLATE_T + g.SHELL_H - g.SHELL_WALL - g.SR04_BOARD[1] / 2
    dx = info["pf"] - g.SR04_PCB_FRONT
    dz = info["ez"] - ez_world
    out = []
    for m, c in items:
        out.append((world(m.translate((dx, 0, dz)).rotate((0, 0, deg))), c))
    return out


def checks(base, head, info):
    print("  Checks")
    ok = a.pieces("base + tower", base) & a.pieces("head", head) & a.pieces("eye cap (cable)", eye_cap(True)) \
        & a.pieces("eye cap (blank)", eye_cap(False))
    a.check_roof_holes(SCREWS)
    servo = world(a.sg90_solid())
    obs = a.obstacles(("shell", "plate", "electronics"))
    ok &= a.collide("base + tower", base, {"body shell": obs["body shell"]})
    ok &= a.collide("servo in tower", servo, {"base + tower": base})
    hw_parts = a.roof_hardware(SCREWS, BASE_T)
    ok &= a.collide("roof screws/nuts", union([m for m, c in hw_parts]),
                    {"electronics (L298N heatsink)": obs["electronics"]})
    # the head must turn +-90 degrees without touching the servo, tower, base or screws
    turn = True
    for deg in range(-90, 91, 15):
        hd = head_at(head, deg)
        for nm, o in (("servo", servo), ("base + tower", base), ("screws", hw_parts[0][0])):
            v = (hd ^ o).volume()
            if v > 0.5:
                turn = False
                print(f"    COLLISION head at {deg:+d} deg x {nm}: {v:.1f} mm3")
    print(f"    head turns -90..+90 deg: {'clear' if turn else 'PROBLEM'}")
    ok &= turn
    # the HC-SR04 board must sit between the stops and the hooks
    sr = union([m for m, c in sr04_in_head(info, 0)[:2]])
    ok &= a.collide("HC-SR04 in the head", sr, {"head": head_at(head, 0)}, tol=1.0)
    # eye caps fit the shell holes (no overlap with the shell beyond the crush ribs)
    for sy, cable in ((1, True), (-1, False)):
        cap = place_cap(eye_cap(cable), sy)
        v = (cap ^ obs["body shell"]).volume()
        print(f"    eye cap {'left ' if sy > 0 else 'right'}: overlap with shell {v:.1f} mm3 (crush ribs only, expect < 3)")
        ok &= v < 3.0
    print("  ALL CHECKS PASSED" if ok else "  SOME CHECKS FAILED")
    return ok


def main():
    print("Pan sonar head")
    base = base_tower()
    head_l, info = head_local()
    head = head_l
    ok = checks(base, head, info)

    print("  STL files")
    a.save(g.on_bed(base), HERE, "pan_base_tower.stl")
    head_print = g.on_bed(head.rotate((0, 90, 0)))           # front face on the bed
    a.save(head_print, HERE, "pan_head.stl")
    a.save(g.on_bed(eye_cap(True)), HERE, "eye_cap_cable_LEFT.stl")
    a.save(g.on_bed(eye_cap(False)), HERE, "eye_cap_blank_RIGHT.stl")
    bed = a.bed_layout([("base", g.on_bed(base)), ("head", head_print),
                        ("cap L", g.on_bed(eye_cap(True))), ("cap R", g.on_bed(eye_cap(False)))])
    a.save(union([p for _, p in bed]), HERE, "BED_pan_sonar_head_all_parts.stl")

    print("  Pictures")
    a.render_bed(bed, a.ADDON, HERE, "bed_layout.png")
    servo_items = a.place_items(a.sg90_model(horn_deg=90), g.np.hstack([g.np.eye(3), g.np.array([[PX], [0], [Z0]])]))
    for deg, name, az in ((0, "R1_with_pan_head.png", -30), (55, "R1_pan_head_looking_left.png", -38)):
        it = a.robot_items(sr04=False) + [(base, a.ADDON)] + servo_items + a.roof_hardware(SCREWS, BASE_T)
        it += [(head_at(head, deg), a.ADDON)] + sr04_in_head(info, deg)
        it += [(place_cap(eye_cap(True), 1), a.ADDON), (place_cap(eye_cap(False), -1), a.ADDON)]
        a.image(a.ground(it), HERE, name, az=az, el=20)
    # close-up of the parts, exploded
    ex = [(base, a.ADDON)] + servo_items + [(head_at(head, 0).translate((0, 0, 25)), a.ADDON)] + \
        [(m.translate((0, 0, 25)), c) for m, c in sr04_in_head(info, 0)]
    a.image(ex, HERE, "parts_exploded.png", az=-145, el=18, W=900, Hh=1000)
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
