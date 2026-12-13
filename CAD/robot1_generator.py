#!/usr/bin/env python3
"""
ROBOT 1 - parametric 3D model generator
=======================================
4WD Bluetooth robot: Arduino Uno + HC-05 + L298N + 4x TT gear motors + HC-SR04.

Run:   python robot1_generator.py
Needs: pip install manifold3d numpy

Writes every printable part to ../STL and preview pictures to ../Images.
All dimensions are millimetres. Change the PARAMETERS block and re-run to
adapt the design (for example if your TT motors measure differently).

Coordinate system used for the assembly
  x = forward (front of robot is +x)
  y = left
  z = up, z = 0 is the UNDERSIDE of the chassis plate
"""
import math
import os
import struct
import zlib
from functools import lru_cache

import numpy as np
from manifold3d import CrossSection, FillRule, JoinType, Manifold, OpType

import lego

import text3d

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# every generated STL goes to CAD/build/ (working files, not on GitHub); CAD/release.py copies the
# final print beds into STL/
STL_DIR = os.path.join(ROOT, "CAD", "build")
IMG_DIR = os.path.join(ROOT, "Images")

# ============================ PARAMETERS ===================================
SEG = 96                      # smoothness of round features

# chassis plate
PLATE_X = 87.5                # half length  -> 175 mm long
PLATE_Y = 47.5                # half width   -> 95 mm wide
PLATE_R = 10.0                # corner radius
PLATE_T = 3.5                 # thickness
M3 = 3.4                      # M3 clearance hole
M3_TAP = 2.9                  # M3 pilot hole: the screw cuts its own thread (2.6 printed too tight)

# TT gear motor (yellow, double shaft) - measure yours and adjust if needed
AXLE_X = 62.0                 # wheel axle distance from centre (wheelbase 124)
MOTOR_THICK = 18.8            # body thickness along the shaft
MOTOR_HEIGHT = 22.5           # body height
MOTOR_LEN = 70.0              # overall length incl. motor can
MOTOR_FRONT = 11.0            # gearbox end -> shaft centre
MOTOR_FACE_Y = 48.0           # outer face of motor from centre line
MOTOR_HOLE_DX = 20.0          # shaft -> mounting holes (towards motor can)
MOTOR_HOLE_DZ = 8.75          # holes are +/- this from shaft (17.5 spacing)
SLOT_PLAY = 3.0               # mounting holes are slots +/- this in x
BRACKET_T = 5.0               # motor bracket thickness
SHAFT_Z = -MOTOR_HEIGHT / 2   # motor top face touches the plate underside

# wheel + tyre
WHEEL_STYLE = "stock"         # "stock": the 65 mm rubber-tyre wheels that come with TT motors (nothing to print)
                              # "pla":   one-piece PLA wheel + 2 O-rings / rubber bands for grip (optional STL)
                              # "tpu":   PLA rim + printed TPU tyre
STOCK_R = 32.5                # stock TT wheel: 65 mm diameter
TYRE_R = 34.0                 # printed wheel: 68 mm
RIM_SEAT_R = 29.0
BAND_Z = (6.5, 19.5)          # PLA wheel: centres of the 2 O-ring grooves (across the 26 mm width)
BAND_GROOVE_W = 2.6           # groove bottom width
BAND_GROOVE_DEPTH = 1.3
BAND_CORD = 3.0               # O-ring cord thickness (60 x 3 mm O-rings)
ROLL_R = {"stock": STOCK_R, "pla": TYRE_R - BAND_GROOVE_DEPTH + BAND_CORD, "tpu": TYRE_R}[WHEEL_STYLE]
WHEEL_DESC = {"stock": "Ø65 mm stock TT wheels (rubber tyres)",
              "pla": "Ø68 mm one-piece PLA + 2 O-rings each",
              "tpu": "Ø68 mm PLA rim + TPU tyre"}[WHEEL_STYLE]
RIM_W = 26.0
WHEEL_GAP = 4.0               # motor face -> wheel inner face (stock wheels sit on their hub, clear of the screw heads)
SHAFT_D = 5.45                # TT shaft diameter (with a little play)
SHAFT_FLAT = 3.75             # TT shaft across flats

# body shell
# ---- brick-compatible mounts (fit LEGO(R) bricks, see lego.py) ----
# The shell prints roof-down, so its studs are SUNK: they stand in a pocket, tops flush with the roof.
ROOF_MOUNT = (-45.5, 22.5, 90.0)              # 2 x 4 studs in the roof, beside the power switch (x, y, turn)
UNDER_MOUNT = (-63.5, 0.0, 90.0)             # 2 x 4 sockets under the plate, behind the battery
SHELL_H = 52.0
SHELL_WALL = 2.4
SHELL_TOP = dict(x0=-70.0, x1=PLATE_X, y=37.5, r=10.0)
SHELL_BASE = dict(x0=-PLATE_X, x1=PLATE_X, y=PLATE_Y, r=PLATE_R)

# Arduino Uno (board 68.6 x 53.3) - USB edge faces the rear
UNO_X0 = -74.0
UNO_HOLES = [(13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56)]
UNO_W = 53.34
STANDOFF_H = 6.0

# L298N module (43 x 43, holes 37 x 37)
L298_C = (38.5, 0.0)
L298_HOLE = 37.0

# HC-05 module on its breakout board (approx 44.5 x 16.5)
HC05_C = (6.2, 0.0)
HC05_SIZE = (17.0, 45.5)

# HC-SR04 ultrasonic "eyes"
EYE_DY = 13.0                 # transducer centre spacing 26 mm
EYE_HOLE_R = 8.7
SR04_BOARD = (45.0, 20.0, 1.6)
SR04_GAP = 5.0                # PCB front face -> inside of the front wall (room for the crystal)
SR04_CAN = 12.0               # transducer length in front of the PCB
SR04_PCB_FRONT = PLATE_X - SHELL_WALL - SR04_GAP
FRONT_POST_H = 14.0           # front shell posts: short, so the HC-SR04 can be pushed in over them
SWITCH_XY = (-42.0, 0.0)      # roof rocker switch, on the centre line: clear of the Uno's 5V/GND/VIN plugs
USB_NOTCH_W = 18.0            # rear notch for the USB-B plug (the moulded grip is 15.5-16.5 mm wide)

# shell fixing columns (screws from under the plate)
# kept clear of the motors underneath (front: inside the motors; rear: behind them, in the corners)
COLUMNS = [(70.0, 24.5), (70.0, -24.5), (-80.0, 31.0), (-80.0, -31.0)]
FRONT_HOLES_X = 81.0
FRONT_HOLES_Y = [-30.0, -15.0, 0.0, 15.0, 30.0]
STRAP_X = 31.5

# branding: engraved text (fill it with white paint / a paint marker if you like)
BRAND_TOP = "NAFSAN"          # big line
BRAND_SUB = "ROBOTICS"        # small line
MODEL = "R1"
BOLD, BLACK = "arialbd.ttf", "ariblk.ttf"     # Windows fonts (Arial Bold / Arial Black)
ROOF_DEPTH = 0.8              # engraving depth on the roof
SMALL_DEPTH = 0.6             # engraving depth on the other parts

# ============================ HELPERS ======================================


def rrect_pts(x0, x1, y0, y1, r, n=14):
    r = max(0.01, min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01))
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90),
                       (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def rrect(x0, x1, y0, y1, r):
    return CrossSection([rrect_pts(x0, x1, y0, y1, r)])


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl_z(x, y, z0, z1, r, r2=None, seg=SEG):
    r2 = r if r2 is None else r2
    return Manifold.cylinder(z1 - z0, r, r2, seg).translate((x, y, z0))


# matrices that map a "local" (u, v, w) solid (w = extrusion axis) into space
def along_x(m, x0, y0=0.0, z0=0.0):      # u->y, v->z, w->x
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, y0], [0, 1, 0, z0]], float))


def along_y(m, y0, x0=0.0, z0=0.0):      # u->x, v->z, w->-y  (det +1)
    return m.transform(np.array([[1, 0, 0, x0], [0, 0, -1, y0], [0, 1, 0, z0]], float))


def cyl_x(x0, x1, y, z, r, r2=None, seg=SEG):
    r2 = r if r2 is None else r2
    c = Manifold.cylinder(x1 - x0, r, r2, seg)
    return along_x(c, x0, y, z)


def cyl_y(y_from, y_to, x, z, r, seg=SEG):
    """cylinder along y between y_from and y_to (any order)."""
    lo, hi = min(y_from, y_to), max(y_from, y_to)
    c = Manifold.cylinder(hi - lo, r, r, seg)
    return along_y(c, hi, x, z)          # extrudes towards -y from hi


def union(parts):
    parts = [p for p in parts if p is not None]
    return Manifold.batch_boolean(parts, OpType.Add) if parts else Manifold()


def hex_cs(r_flat, vertex_up=True):
    rc = r_flat / math.cos(math.radians(30))
    a0 = 90 if vertex_up else 0
    return CrossSection([[(rc * math.cos(math.radians(a0 + 60 * i)),
                           rc * math.sin(math.radians(a0 + 60 * i))) for i in range(6)]])


def lerp_outline(a, b, t):
    return {k: a[k] + (b[k] - a[k]) * t for k in a}


def outline_pts3(o, z, shrink=0.0):
    pts = rrect_pts(o["x0"] + shrink, o["x1"] - shrink, -o["y"] + shrink,
                    o["y"] - shrink, max(1.0, o["r"] - shrink), n=16)
    return [(x, y, z) for x, y in pts]


def shell_hull(shrink, z_lo, z_hi):
    """Tapered body volume, optionally shrunk inwards, between two heights."""
    lo = lerp_outline(SHELL_BASE, SHELL_TOP, z_lo / SHELL_H)
    hi = lerp_outline(SHELL_BASE, SHELL_TOP, z_hi / SHELL_H)
    pts = outline_pts3(lo, z_lo, shrink) + outline_pts3(hi, z_hi, shrink)
    return Manifold.hull_points(np.array(pts, float))


def flip_z(m):
    """Turn a part upside down and put it on the bed (z >= 0)."""
    m = m.rotate((180, 0, 0))
    bb = m.bounding_box()
    return m.translate((0, 0, -bb[2]))


def on_bed(m):
    bb = m.bounding_box()
    return m.translate((-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]))


def save_stl(m, name):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float32)
    t = np.asarray(mesh.tri_verts).astype(np.int64)
    tri = v[t]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = (n / np.where(ln == 0, 1, ln)).astype(np.float32)
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    path = os.path.join(STL_DIR, name)
    with open(path, "wb") as f:
        f.write(b"ROBOT 1 - " + name.encode()[:60].ljust(70, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(rec.tobytes())
    bb = m.bounding_box()
    print(f"  {name:38s} {len(t):7d} tris  {bb[3]-bb[0]:6.1f} x {bb[4]-bb[1]:6.1f} x "
          f"{bb[5]-bb[2]:5.1f} mm  vol {m.volume()/1000:6.1f} cm3  genus {m.genus()}")
    return path


# ============================ PARTS ========================================


def uno_holes():
    return [(UNO_X0 + xu, yu - UNO_W / 2) for xu, yu in UNO_HOLES]


def l298_holes():
    h = L298_HOLE / 2
    return [(L298_C[0] + sx * h, L298_C[1] + sy * h) for sx in (-1, 1) for sy in (-1, 1)]


def chassis_plate():
    plate = rrect(-PLATE_X, PLATE_X, -PLATE_Y, PLATE_Y, PLATE_R).extrude(PLATE_T)
    add, cut = [plate], []

    # ---- 4 motor brackets hanging under the plate ------------------------
    y_in = MOTOR_FACE_Y - MOTOR_THICK            # motor inner face (29.2)
    for sx in (1, -1):
        hx = sx * (AXLE_X - MOTOR_HOLE_DX)       # hole x
        for sy in (1, -1):
            yb0, yb1 = sy * (y_in - BRACKET_T), sy * y_in
            ylo, yhi = min(yb0, yb1), max(yb0, yb1)
            zb = SHAFT_Z - MOTOR_HOLE_DZ - 4.5
            br = box(hx - 11, hx + 11, ylo, yhi, zb, 0.5)
            # chamfer the free bottom corners for looks
            add.append(br)
            for hz in (SHAFT_Z + MOTOR_HOLE_DZ, SHAFT_Z - MOTOR_HOLE_DZ):
                slot = Manifold.hull(cyl_y(ylo - 1, yhi + 1, hx - SLOT_PLAY, hz, M3 / 2, 32) +
                                     cyl_y(ylo - 1, yhi + 1, hx + SLOT_PLAY, hz, M3 / 2, 32))
                cut.append(slot)
                # nut trap on the battery side of the bracket (2.6 deep)
                face = sy * (y_in - BRACKET_T)
                hx_cs = hex_cs(5.7 / 2)
                nut = Manifold.hull(hx_cs.extrude(2.6).translate((-SLOT_PLAY, 0, 0)) +
                                    hx_cs.extrude(2.6).translate((SLOT_PLAY, 0, 0)))
                # local (u,v,w) -> x=u, z=v, y = -w ; then place
                if sy > 0:
                    nut = along_y(nut, face + 2.6, hx, hz)
                else:
                    nut = along_y(nut, face, hx, hz)
                cut.append(nut)

    # ---- holes ------------------------------------------------------------
    holes = []
    # board screws go in from the top and cut their own thread in the plate (nothing sticks out
    # underneath, so the battery holder sits flat)
    holes += [(x, y, M3_TAP) for x, y in uno_holes()]
    holes += [(x, y, M3_TAP) for x, y in l298_holes()]
    holes += [(x, y, M3) for x, y in COLUMNS]
    holes += [(FRONT_HOLES_X, y, M3) for y in FRONT_HOLES_Y]
    for x, y, d in holes:
        cut.append(cyl_z(x, y, -1, PLATE_T + 1, d / 2, seg=40))

    # motor / battery wire pass-throughs
    for sy in (1, -1):
        cut.append(Manifold.hull(cyl_z(-1.5, sy * 36, -1, 5, 5.5) + cyl_z(1.5, sy * 36, -1, 5, 5.5)))
    # battery strap slots (16 mm velcro strap)
    for sx in (1, -1):
        for sy in (1, -1):
            cut.append(rrect(sx * STRAP_X - 8.5, sx * STRAP_X + 8.5, sy * 22.45 - 1.25,
                             sy * 22.45 + 1.25, 1.2).extrude(PLATE_T + 2).translate((0, 0, -1)))
    # HC-05 pocket (1.5 deep, top side) + zip-tie slots
    hw, hl = HC05_SIZE[0] / 2, HC05_SIZE[1] / 2
    cut.append(rrect(HC05_C[0] - hw, HC05_C[0] + hw, -hl, hl, 1.5)
               .extrude(2).translate((0, 0, PLATE_T - 1.5)))
    for x in (HC05_C[0] - hw - 1.6, HC05_C[0] + hw + 1.6):
        cut.append(rrect(x - 1.1, x + 1.1, -2.8, 2.8, 0.8).extrude(PLATE_T + 2).translate((0, 0, -1)))
    # decorative vent / weight-saving slots in the free area under the L298N
    for i in range(2):                       # (the front 2 made room for the underside badge)
        x = L298_C[0] - 12 + i * 8
        cut.append(rrect(x - 2, x + 2, -11, 11, 2).extrude(PLATE_T + 2).translate((0, 0, -1)))
    # engraved arrow on the underside showing FRONT
    arrow = CrossSection([[(55, -6), (63, -6), (63, -11), (75, 0), (63, 11), (63, 6), (55, 6)]])
    cut.append(arrow.extrude(1.0).translate((0, 0, -0.01)))
    # NAFSAN ROBOTICS R1 engraved on the underside, in front of the battery
    badge = plate_badge()
    if badge is not None:
        cut.append(badge.extrude(SMALL_DEPTH + 1.0).translate((0, 0, -1.0)))

    return lego.cut_sockets(Manifold.batch_boolean([union(add), union(cut)], OpType.Subtract), UNDER_MOUNT[0], UNDER_MOUNT[1], 0.0, UNDER_MOUNT[2])


def glyph_R1():
    """Blocky 'R1' logo as a CrossSection in (u = right, v = up), 16 mm tall."""
    def poly(*p):
        p = list(p)
        area = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1]
                   for i in range(len(p)))
        return CrossSection([p if area > 0 else p[::-1]])   # force CCW
    s = 3.0
    R = (poly((0, 0), (s, 0), (s, 16), (0, 16)) +
         poly((0, 16), (7, 16), (10, 13), (10, 10.5), (7, 7.5), (0, 7.5), (0, 10.5), (6, 10.5),
              (7, 11.5), (7, 12), (6, 13), (0, 13)) +
         poly((4.2, 7.6), (7.6, 7.6), (10.6, 0), (7.2, 0)))
    one = (poly((16.5, 0), (19.5, 0), (19.5, 16), (16.5, 16)) +
           poly((16.5, 16), (16.5, 12.4), (13.5, 10.4), (13.5, 13.8)) +
           poly((13.5, 0), (22.5, 0), (22.5, 2.6), (13.5, 2.6)))
    return R + one


# ============================ BRANDING =====================================
# All text is engraved. Each function returns a 2D CrossSection already placed in the plane of
# the face it goes on, or None if the fonts are missing (then only the old block 'R1' is used).


def _text(s, cap_h, font, tracking, place):
    """Text line -> CrossSection; place(u, v) maps text coordinates (u right, v up, mm) to 2D."""
    contours, _w = text3d.text_outline(s, cap_h, font, tracking)
    return CrossSection([[place(u, v) for u, v in c] for c in contours], FillRule.NonZero)


def roof_badge():
    """NAFSAN / ROBOTICS / - R1 - on the roof, reads correctly standing behind the robot.
    (u, v) -> (x = v, y = -u): letters point forward."""
    try:
        def at(base):
            return lambda u, v: (base + v, -u)
        cs = (_text(BRAND_TOP, 8.0, BLACK, 0.06, at(-1.0)) +
              _text(BRAND_SUB, 5.0, BOLD, 0.46, at(-9.0)) +
              _text(MODEL, 12.0, BLACK, 0.05, at(-25.5)))
    except (FileNotFoundError, ValueError, KeyError):
        return None
    for sy in (1, -1):                       # short bars either side of the R1
        cs = cs + rrect(-20.1, -18.9, min(sy * 14.5, sy * 27.0), max(sy * 14.5, sy * 27.0), 0.55)
    return cs


def plate_badge():
    """Underside of the chassis plate, in front of the battery (the brick sockets are behind it); reads when the robot is turned over
    (front pointing away from you). (u, v) -> (x = v, y = u)."""
    try:
        return (_text(BRAND_TOP, 6.0, BLACK, 0.06, lambda u, v: (46.5 + v, u)) +
                _text(f"{BRAND_SUB} {MODEL}", 4.0, BOLD, 0.10, lambda u, v: (41.0 + v, u)))
    except (FileNotFoundError, ValueError, KeyError):
        return None


def bumper_badge():
    """Front face of the bumper, in (y, z): reads from the front."""
    try:
        return _text(f"{BRAND_TOP} {BRAND_SUB}", 4.4, BOLD, 0.06, lambda u, v: (u, -10.2 + v))
    except (FileNotFoundError, ValueError, KeyError):
        return None


def lsb_badge():
    """Rear face of the line-sensor bracket (x = 71), in (y, z): reads from behind."""
    try:
        return _text(f"{BRAND_TOP} {MODEL}", 4.0, BOLD, 0.10, lambda u, v: (-u, -29.6 + v))
    except (FileNotFoundError, ValueError, KeyError):
        return None


def bumper_skin(inner, outer, z0=-16.0, z1=0.0):
    """Thin layer that follows the curved bumper face, from 'inner' mm inside to 'outer' mm outside."""
    ys = np.linspace(-42, 42, 85)
    pts = [(bumper_curve(y) + outer, y) for y in ys] + [(bumper_curve(y) - inner, y) for y in ys[::-1]]
    return CrossSection([pts]).extrude(z1 - z0).translate((0, 0, z0))


@lru_cache(maxsize=None)
def brand_inlays():
    """The engraved letters as solids, in assembly coordinates (for the pictures: 'painted' letters)."""
    out = {}
    roof = roof_badge()
    if roof is not None:
        out["shell"] = roof.extrude(ROOF_DEPTH - 0.05).translate((0, 0, PLATE_T + SHELL_H - ROOF_DEPTH))
    pb = plate_badge()
    if pb is not None:
        out["plate"] = pb.extrude(SMALL_DEPTH - 0.05).translate((0, 0, 0.05))
    bb = bumper_badge()
    if bb is not None:
        out["bumper"] = along_x(bb.extrude(40), 70) ^ bumper_skin(SMALL_DEPTH - 0.05, -0.05)
    lb = lsb_badge()
    if lb is not None:
        out["lsb"] = along_x(lb.extrude(SMALL_DEPTH - 0.05), 71.05)
    return out


def body_shell(stripes=True):
    """stripes=False leaves out the side racing stripes (the v2 shell perforates the sides instead)."""
    H, t = SHELL_H, SHELL_WALL
    outer = shell_hull(0.0, 0.0, H)
    inner = shell_hull(t, -1.0, H - t)
    # hollow it FIRST, then add the inside features (columns, rails); otherwise the hollow
    # would cut them away again
    add = [outer - inner]
    cut = []

    # ---- HC-SR04 holder -------------------------------------------------------
    # The board goes in from BEHIND: lower it in behind the front posts, then push it straight
    # forward so the transducers go through the eye holes. 4 pads stop it at the right depth and
    # 2 flexible fingers with hooks click in behind it. (Sliding it up from below can't work: the
    # transducers stick out through the front wall.)
    xw = PLATE_X - t                       # inside of the front wall
    eye_z = H - t - SR04_BOARD[1] / 2
    pf = SR04_PCB_FRONT                    # PCB front face
    pb = pf - SR04_BOARD[2]                # PCB back face
    hw = SR04_BOARD[0] / 2
    bz0 = eye_z - SR04_BOARD[1] / 2        # bottom edge of the board
    for sy in (1, -1):
        def yb(a, b):
            return (min(sy * a, sy * b), max(sy * a, sy * b))
        ya0, ya1 = yb(17.0, hw + 0.4)
        # stops for the front face of the board, all clear of the transducers and all printable
        # roof-down: pads at the top corners (on the roof), a thin rib at each end of the board
        # (roof to bottom edge) and a bottom-corner pad that grows off that rib at 45 degrees
        add.append(box(pf, xw + 0.5, ya0, ya1, eye_z + 8.5, H - t + 0.5))
        lo = bz0 - 0.5
        r0, r1 = yb(21.5, hw + 0.4)
        add.append(box(pf, xw + 0.5, r0, r1, lo, H - t + 0.5))
        add.append(Manifold.hull_points(np.array(
            [(x, sy * y, z) for x in (pf, xw + 0.5) for y, z in
             ((17.0, lo), (17.0, eye_z - 8.5), (21.5, lo), (21.5, eye_z - 4.0))], float)))
        # flexible finger at each end of the board (hangs from the roof only) with a hook.
        # Shallow ramp at the back: the board pushes in easily. 45 degree slope on the front: it
        # holds the board while driving, but pressing both eyes from the front pops it out again.
        f0, f1 = yb(hw + 0.5, hw + 2.7)
        add.append(box(pb - 5.0, pf, f0, f1, bz0 - 1.0, H - t + 0.5))
        zt = bz0 + 6.0
        face, tip = sy * (hw + 0.5), sy * (hw - 0.5)
        pts = []
        for z in (bz0 - 1.0, zt):
            pts += [(pb - 3.6, face, z), (pb - 0.8, tip, z), (pb - 0.6, tip, z), (pb + 0.4, face, z)]
        pts += [(pb - 3.6, face, zt + 1.0), (pb + 0.4, face, zt + 1.0)]    # chamfered top
        add.append(Manifold.hull_points(np.array(pts, float)))

    # ---- columns for the 4 fixing screws ------------------------------------
    for cx, cy in COLUMNS:
        if cx > 0:
            # front posts: short, held by a 45 degree rib from the front wall (prints roof-down)
            add.append(cyl_z(cx, cy, 0, FRONT_POST_H, 3.5, seg=40))
            add.append(Manifold.hull_points(np.array(
                # outer side trimmed (|y| <= 26.3) so it clears the corners of the bumper nuts at y = +-30
                [(x, y, z) for y in ((cy - 2.5, cy + 1.8) if cy > 0 else (cy - 1.8, cy + 2.5)) for x, z in
                 ((cx - 3.5, 0.0), (cx - 3.5, FRONT_POST_H), (xw + 0.5, 0.0),
                  (xw + 0.5, FRONT_POST_H + xw + 0.5 - cx + 3.5))], float)))
        else:
            add.append(cyl_z(cx, cy, 0, H - 0.5, 3.5, seg=40) ^ outer)   # rear ones merge into the sloped wall
        cut.append(cyl_z(cx, cy, -1, 12, M3_TAP / 2, seg=24))

    # ---- face: eye bezels, eyes, grin, headlights ------------------------------
    eye_z = H - t - SR04_BOARD[1] / 2
    for sy in (1, -1):
        add.append(cyl_x(PLATE_X - 0.3, PLATE_X + 2.0, sy * EYE_DY, eye_z, 11.8, 9.6))
        cut.append(cyl_x(PLATE_X - 8, PLATE_X + 5, sy * EYE_DY, eye_z, EYE_HOLE_R))
        # headlights
        add.append(cyl_x(PLATE_X - 0.3, PLATE_X + 1.5, sy * 31.0, 15.0, 4.6, 3.3, 40))
        cut.append(cyl_x(PLATE_X - 6, PLATE_X + 4, sy * 31.0, 15.0, 2.6, seg=32))
    # grille mouth: 3 rows of short slots split by 1.6 mm "teeth". The shell prints roof-down, so the
    # edge of every slot is a bridge; short segments (< 5 mm) keep it from sagging and stop the
    # slicer's "floating cantilever" warning.
    for z, w, n in ((20.5, 30.0, 5), (15.0, 24.0, 4), (9.5, 16.0, 3)):
        seg = (w - (n - 1) * 1.6) / n
        for k in range(n):
            y0 = -w / 2 + k * (seg + 1.6)
            slot = rrect(y0, y0 + seg, z - 1.6, z + 1.6, 1.0)        # (u=y, v=z)
            cut.append(along_x(slot.extrude(10), PLATE_X - 5))

    # ---- rear: USB-B + DC jack notches and two tail lights -------------------
    usb_y = 38.1 - UNO_W / 2
    dc_y = 7.62 - UNO_W / 2
    # windows are open at the bottom edge (notches): nothing to bridge when the shell prints
    # roof-down, and the shell goes on with the USB cable plugged in
    for yc, w, z1 in ((usb_y, USB_NOTCH_W, 21.5), (dc_y, 12.5, 21.0)):
        win = rrect(yc - w / 2, yc + w / 2, -5.0, z1, 2.0)
        cut.append(along_x(win.extrude(26), -PLATE_X - 12))
    for sy in (1, -1):
        cut.append(cyl_x(-PLATE_X - 5, -PLATE_X + 20, sy * 27.0, 31.0, 2.6, seg=32))

    # ---- roof: rocker switch, hex vents, NAFSAN ROBOTICS R1 badge ------------------------------
    sx_, sy_ = SWITCH_XY
    cut.append(rrect(sx_ - 9.6, sx_ + 9.6, sy_ - 6.5, sy_ + 6.5, 0.8)
               .extrude(10).translate((0, 0, H - 6)))
    for i in range(6):
        for j in range(-3, 4):
            x = 24 + i * 6.6
            y = j * 7.6 + (3.8 if i % 2 else 0)
            if abs(y) > 20.5:
                continue
            cut.append(hex_cs(2.6, vertex_up=False).extrude(10).translate((x, y, H - 6)))
    badge = roof_badge()
    if badge is not None:              # NAFSAN / ROBOTICS / R1, engraved 0.8 mm
        cut.append(badge.extrude(ROOF_DEPTH + 1.0).translate((0, 0, H - ROOF_DEPTH)))
    else:                              # fonts missing: the old block R1
        g = glyph_R1()
        # letters read correctly when looking at the roof from behind the robot
        cut.append(g.extrude(1.0).transform(np.array([[0, 1, 0, -28.0], [-1, 0, 0, 11.5],
                                                      [0, 0, 1, H - 0.8]], float)))

    # ---- racing stripes: shallow grooves along both sides ---------------------
    skin = shell_hull(0.0, 0.0, H) - shell_hull(0.8, -1.0, H + 1.0)
    for z0 in ((24.0, 29.0) if stripes else ()):
        for sy in (1, -1):
            band = box(-48, 52, min(sy * 30, sy * 60), max(sy * 30, sy * 60), z0, z0 + 1.6)
            cut.append(skin ^ band)

    shell = union(add) - union(cut)
    return lego.add_sunk_studs(shell.translate((0, 0, PLATE_T)), ROOF_MOUNT[0], ROOF_MOUNT[1], PLATE_T + SHELL_H, ROOF_MOUNT[2])


def bumper_curve(y):
    return 97.0 - 0.0059 * y * y


def front_bumper():
    ys = np.linspace(-40, 40, 41)
    front = [(bumper_curve(y), y) for y in ys]                 # going +y
    back = [(bumper_curve(y) - 4.5, y) for y in ys[::-1]]      # coming back
    band = CrossSection([front + back])
    parts = [band.extrude(16).translate((0, 0, -16))]
    # round ends
    for y in (-40, 40):
        parts.append(cyl_z(bumper_curve(y) - 2.25, y, -16, 0, 2.25, seg=32))
    cut = []
    for sy in (1, -1):
        y = sy * 30
        xb = bumper_curve(y) - 2
        parts.append(rrect(75, xb, y - 6, y + 6, 3).extrude(4).translate((0, 0, -4)))
        # gusset
        pts = [(84, y - 2, -4), (84, y + 2, -4), (xb, y - 2, -4), (xb, y + 2, -4),
               (xb, y - 2, -15), (xb, y + 2, -15)]
        parts.append(Manifold.hull_points(np.array(pts, float)))
        cut.append(cyl_z(FRONT_HOLES_X, y, -10, 1, M3 / 2, seg=32))
        cut.append(cyl_z(FRONT_HOLES_X, y, -10, -2.2, 3.2, seg=32))    # screw-head recess
    # NAFSAN ROBOTICS engraved along the curved face (constant depth)
    badge = bumper_badge()
    if badge is not None:
        cut.append(along_x(badge.extrude(40), 70) ^ bumper_skin(SMALL_DEPTH, 1.5, -17, 1))
    return union(parts) - union(cut)


def line_sensor_bracket():
    # wall at x 71..75 so the screw heads under the flange (holes at x 81) have room
    prof = (rrect(71, 87, -4, 0, 0.5) + rrect(71, 75, -31, 0, 0.5) + rrect(71, 100, -31, -28, 1.0))
    # fillets in the inside corners
    prof = prof + CrossSection([[(75, -4), (77, -4), (75, -6)]]) + \
        CrossSection([[(75, -28), (75, -24), (79, -28)]])
    w = 40.0                     # narrow enough to clear the front shell-screw heads
    # profile is in (x, z); extrude along y
    m = along_y(prof.extrude(w), w / 2)
    cut = []
    for y in (-15.0, 0.0, 15.0):
        cut.append(cyl_z(FRONT_HOLES_X, y, -6, 1, M3 / 2, seg=32))
        slot = rrect(82, 97, y - M3 / 2, y + M3 / 2, M3 / 2 - 0.01).extrude(6).translate((0, 0, -33))
        cut.append(slot)
    # wire window in the vertical wall
    cut.append(along_x(rrect(-12, 12, -22, -9, 3).extrude(10), 68))
    # NAFSAN R1 on the rear face, under the wire window
    badge = lsb_badge()
    if badge is not None:
        cut.append(along_x(badge.extrude(SMALL_DEPTH + 1.0), 70.0))
    return m - union(cut)


def wheel_profile(style=None):
    """(r, z) outline of the wheel rim, revolved around the axle."""
    W = RIM_W
    style = style or WHEEL_STYLE
    if style == "stock":   # look-alike of the yellow stock rim (preview only)
        return CrossSection([[(19.0, 0), (25.5, 0), (25.5, W), (19.0, W)]])
    if style == "tpu":   # narrow rim with a seat for the printed TPU tyre
        return CrossSection([[(26.5, 0), (31.5, 0), (31.5, 1.5), (RIM_SEAT_R, 1.5), (RIM_SEAT_R, 22.6),
                              (31.5, 25.1), (31.5, W), (26.5, W)]])
    # one-piece PLA wheel: full 68 mm diameter with 2 grooves for O-rings / rubber bands.
    # Groove walls are 45 deg so they print cleanly face-down.
    R, d, wb = TYRE_R, BAND_GROOVE_DEPTH, BAND_GROOVE_W
    pts = [(26.5, 0), (R - 0.8, 0), (R, 0.8)]
    for gc in BAND_Z:
        pts += [(R, gc - wb / 2 - d), (R - d, gc - wb / 2), (R - d, gc + wb / 2), (R, gc + wb / 2 + d)]
    pts += [(R, W - 0.8), (R - 0.8, W), (26.5, W)]
    return CrossSection([pts])


def wheel_rim(style=None):
    """Wheel in its own frame: axis = z, decorative face on the bed at z = 0."""
    W = RIM_W
    style = style or WHEEL_STYLE
    if style == "stock":   # simple stand-in for the stock wheel, preview only
        rim = wheel_profile("stock").revolve(SEG)
        web = Manifold.cylinder(3.0, 19.5, 19.5, SEG).translate((0, 0, W / 2 - 1.5))
        hub = Manifold.cylinder(W - 1.0, 5.5, 5.5, 32)
        spokes = [Manifold.cube((14.0, 3.0, W - 4)).translate((5.0, -1.5, 2.0)).rotate((0, 0, k * 60.0))
                  for k in range(6)]
        return union([rim, web, hub] + spokes)
    prof = wheel_profile(style)
    rim = prof.revolve(SEG * 2)
    face = Manifold.cylinder(3.0, 26.8, 26.8, SEG * 2)
    hub = Manifold.cylinder(25.5, 7.0, 7.0, SEG)
    # 6 swirl spokes: cut windows into the face
    wins = []
    for k in range(6):
        a0 = k * 60.0
        pts = []
        for i in range(13):
            a = math.radians(a0 + 14 - 20 + 40 * i / 12)
            pts.append((24.0 * math.cos(a), 24.0 * math.sin(a)))
        for i in range(13):
            a = math.radians(a0 + 17 - 34 * i / 12)
            pts.append((9.8 * math.cos(a), 9.8 * math.sin(a)))
        wins.append(CrossSection([pts]).offset(-1.4, JoinType.Round).offset(1.4, JoinType.Round))
    win = wins[0]
    for w in wins[1:]:
        win = win + w
    face = face - win.extrude(5).translate((0, 0, -1))
    # stiffening ribs behind each spoke
    ribs = []
    for k in range(6):
        a = math.radians(k * 60.0 + 30 + 7)
        rib = Manifold.cube((19.5, 2.4, 6.0)).translate((7.0, -1.2, 2.0)).rotate((0, 0, math.degrees(a)))
        ribs.append(rib)
    wheel = union([rim, face, hub] + ribs)
    # TT double-D shaft hole from the motor side + screw from the face side
    dshape = (Manifold.cylinder(9.0, SHAFT_D / 2, SHAFT_D / 2, 48) ^
              Manifold.cube((SHAFT_FLAT, 10, 10), True).translate((0, 0, 4.5)))
    wheel = wheel - dshape.translate((0, 0, W - 8.5)) \
        - Manifold.cylinder(13.0, 3.2, 3.2, 32).translate((0, 0, -1)) \
        - Manifold.cylinder(8.0, 1.2, 1.2, 16).translate((0, 0, 11.5))
    return wheel


def tyre():
    """TPU tyre (WHEEL_STYLE 'tpu'), or the O-rings for the PLA wheel (preview only)."""
    if WHEEL_STYLE == "stock":   # black rubber tyre of the stock wheel (preview only)
        return CrossSection([[(25.4, 0.0), (STOCK_R - 1.5, 0.0), (STOCK_R, 1.5), (STOCK_R, RIM_W - 1.5),
                              (STOCK_R - 1.5, RIM_W), (25.4, RIM_W)]]).revolve(SEG * 2)
    if WHEEL_STYLE != "tpu":
        r_c = TYRE_R - BAND_GROOVE_DEPTH + BAND_CORD / 2
        rings = [CrossSection.circle(BAND_CORD / 2, 24).translate((r_c, gc)).revolve(SEG * 2) for gc in BAND_Z]
        return union(rings)
    h = 21.0
    ring = CrossSection([[(28.6, 0), (TYRE_R - 0.6, 0), (TYRE_R, 0.6), (TYRE_R, h - 0.6),
                          (TYRE_R - 0.6, h), (28.6, h)]]).revolve(SEG * 2)
    cuts = []
    n = 30
    for k in range(n):
        ang = 360.0 * k / n
        for zc, tilt in ((h * 0.27, 28.0), (h * 0.73, -28.0)):
            g = Manifold.cube((2.6, 2.2, 10.5), True).rotate((tilt, 0, 0))
            cuts.append(g.translate((TYRE_R, 0, zc)).rotate((0, 0, ang)))
    return (ring - union(cuts)).translate((0, 0, 1.6))     # sits on the rim seat


def spacer_badge(r=3.25, depth=0.4):
    """NAFSAN wrapped around the side of a spacer (engraved), or None without the fonts."""
    try:
        c = _text(BRAND_TOP, 2.6, BLACK, 0.04, lambda u, v: (u, v + (STANDOFF_H - 2.6) / 2))
    except (FileNotFoundError, ValueError, KeyError):
        return None
    slab = c.extrude(depth + 0.6).translate((0, 0, -depth)).refine_to_length(0.25)

    def wrap(p):              # (u along the side, v up, w outwards) -> on the cylinder
        a = p[0] / r
        rr = r + p[2]
        return (rr * math.cos(a), rr * math.sin(a), p[1])
    return slab.warp(wrap)


def spacers():
    badge = spacer_badge()
    parts = []
    for i in range(8):
        x, y = (i % 4) * 10.0, (i // 4) * 10.0
        sp = cyl_z(x, y, 0, STANDOFF_H, 3.25, seg=64) - cyl_z(x, y, -1, STANDOFF_H + 1, M3 / 2, seg=24)
        if badge is not None:
            sp = sp - badge.rotate((0, 0, -90)).translate((x, y, 0))     # text faces -y
        parts.append(sp)
    return union(parts)


# ============================ DUMMY HARDWARE (preview only) ================


def dummy_motor(sx, sy):
    """TT motor, shaft at (sx*AXLE_X, sy*..., SHAFT_Z)."""
    xs = sx * AXLE_X
    y0, y1 = sorted((sy * (MOTOR_FACE_Y - MOTOR_THICK), sy * MOTOR_FACE_Y))
    xa, xb = sorted((xs + sx * MOTOR_FRONT, xs - sx * (MOTOR_LEN - MOTOR_FRONT - 20)))
    gear = box(xa, xb, y0, y1, SHAFT_Z - MOTOR_HEIGHT / 2, SHAFT_Z + MOTOR_HEIGHT / 2)
    can_x0 = xs - sx * (MOTOR_LEN - MOTOR_FRONT - 20)
    can_x1 = xs - sx * (MOTOR_LEN - MOTOR_FRONT)
    can = cyl_x(min(can_x0, can_x1), max(can_x0, can_x1), (y0 + y1) / 2, SHAFT_Z, 9.5, seg=32)
    shaft = cyl_y(y0 - 9, y1 + 9, xs, SHAFT_Z, 2.7, 24)
    return gear + can + shaft


def place_wheel(m, sx, sy):
    yi = MOTOR_FACE_Y + WHEEL_GAP + RIM_W           # outer face y
    if sy > 0:   # local z=0 -> y = yi (outer), local z=W -> y = inner
        mat = [[1, 0, 0, sx * AXLE_X], [0, 0, -1, yi], [0, 1, 0, SHAFT_Z]]
    else:
        mat = [[-1, 0, 0, sx * AXLE_X], [0, 0, 1, -yi], [0, 1, 0, SHAFT_Z]]
    return m.transform(np.array(mat, float))


def dummy_electronics():
    out = {}
    out["uno"] = box(UNO_X0, UNO_X0 + 68.6, -UNO_W / 2, UNO_W / 2, PLATE_T + STANDOFF_H,
                     PLATE_T + STANDOFF_H + 1.6) + \
        box(UNO_X0 - 6.2, UNO_X0 + 10.1, 38.1 - UNO_W / 2 - 6, 38.1 - UNO_W / 2 + 6,
            PLATE_T + STANDOFF_H + 1.6, PLATE_T + STANDOFF_H + 12.5) + \
        box(UNO_X0 - 1.8, UNO_X0 + 12.4, 7.62 - UNO_W / 2 - 4.5, 7.62 - UNO_W / 2 + 4.5,
            PLATE_T + STANDOFF_H + 1.6, PLATE_T + STANDOFF_H + 12.5)
    cx, cy = L298_C
    out["l298"] = box(cx - 21.5, cx + 21.5, cy - 21.5, cy + 21.5, PLATE_T + STANDOFF_H,
                      PLATE_T + STANDOFF_H + 1.6) + \
        box(cx - 8, cx + 8, cy - 12, cy + 12, PLATE_T + STANDOFF_H + 1.6, PLATE_T + STANDOFF_H + 26)
    out["hc05"] = box(HC05_C[0] - 8, HC05_C[0] + 8, -22, 22, PLATE_T - 1.5, PLATE_T + 2.5)
    xw = PLATE_X - SHELL_WALL
    eye_z = PLATE_T + SHELL_H - SHELL_WALL - 10
    sr = box(xw - 6.1, xw - 4.5, -22.5, 22.5, eye_z - 10, eye_z + 10)
    for sy in (1, -1):
        sr = sr + cyl_x(xw - 4.5, xw + 7.5, sy * EYE_DY, eye_z, 8.0, seg=40)
    out["sr04"] = sr
    out["battery"] = box(-38.5, 38.5, -20.5, 20.5, -21, 0)
    return out


# ============================ RENDERER (no external deps) ==================


def mesh_arrays(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3].astype(np.float64), np.asarray(mesh.tri_verts)


LAST_VIEW = {}


def project(pts):
    """3D points -> pixel coordinates in the image written by the last render()."""
    v = LAST_VIEW
    p = np.atleast_2d(np.asarray(pts, float))
    x = (p @ v["r"]) * v["scale"] + v["off"][0]
    y = v["H"] - ((p @ v["u"]) * v["scale"] + v["off"][1])
    return np.stack([x, y], axis=1)


def render(items, path, az=-35, el=28, W=1400, Hh=1000, bg=(244, 246, 250), px_per_mm=None, margin=20):
    """items: list of (Manifold, rgb). Simple z-buffer rasteriser -> PNG.
    With px_per_mm the view is drawn to an exact scale and the image is sized to fit
    (used for the 2D drawing sheet). Returns (width, height, px_per_mm)."""
    V, C, Nn = [], [], []
    for m, col in items:
        v, t = mesh_arrays(m)
        tri = v[t]
        V.append(tri)
        C.append(np.tile(np.array(col, float), (len(t), 1)))
    tri = np.concatenate(V)
    col = np.concatenate(C)
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])  # to camera
    up = np.array([0, 0, 1.0])
    r = np.cross(up, d); r /= np.linalg.norm(r)
    u = np.cross(d, r)
    P = np.stack([tri @ r, tri @ u, tri @ d], axis=-1)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    light = np.array([0.35, -0.45, 0.82]) + d * 0.6
    light /= np.linalg.norm(light)
    lam = np.abs(n @ light)
    rim = np.abs(n @ d)
    shade = 0.35 + 0.55 * lam + 0.10 * rim
    mn = P[..., :2].reshape(-1, 2).min(0)
    mx = P[..., :2].reshape(-1, 2).max(0)
    if px_per_mm:
        scale = px_per_mm
        W = int(round((mx[0] - mn[0]) * scale)) + 2 * margin
        Hh = int(round((mx[1] - mn[1]) * scale)) + 2 * margin
    else:
        scale = 0.9 * min(W / (mx[0] - mn[0]), Hh / (mx[1] - mn[1]))
    off = np.array([W, Hh]) / 2 - (mn + mx) / 2 * scale
    # remember the view so callers can project 3D points (labels / callouts)
    LAST_VIEW.update(r=r, u=u, d=d, scale=scale, off=off, W=W, H=Hh)
    S = P.copy()
    S[..., 0] = P[..., 0] * scale + off[0]
    S[..., 1] = Hh - (P[..., 1] * scale + off[1])
    zbuf = np.full((Hh, W), -1e9)
    img = np.zeros((Hh, W, 3))
    img[:] = bg
    order = np.argsort(-S[..., 2].mean(1))  # front first -> fewer overwrites
    for i in order:
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = S[i]
        xmin, xmax = int(max(0, math.floor(min(x0, x1, x2)))), int(min(W - 1, math.ceil(max(x0, x1, x2))))
        ymin, ymax = int(max(0, math.floor(min(y0, y1, y2)))), int(min(Hh - 1, math.ceil(max(y0, y1, y2))))
        if xmax < xmin or ymax < ymin:
            continue
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            continue
        xs = np.arange(xmin, xmax + 1) + 0.5
        ys = np.arange(ymin, ymax + 1) + 0.5
        X, Y = np.meshgrid(xs, ys)
        w0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
        w1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any():
            continue
        z = w0 * z0 + w1 * z1 + w2 * z2
        sub = zbuf[ymin:ymax + 1, xmin:xmax + 1]
        upd = inside & (z > sub)
        if upd.any():
            sub[upd] = z[upd]
            img[ymin:ymax + 1, xmin:xmax + 1][upd] = col[i] * shade[i]
    # outline where depth jumps
    zb = zbuf.copy()
    edge = np.zeros_like(zb, bool)
    for dy, dx in ((0, 1), (1, 0)):
        diff = np.abs(zb - np.roll(np.roll(zb, dy, 0), dx, 1))
        edge |= diff > 2.5
    img[edge] *= 0.35
    img = np.clip(img, 0, 255).astype(np.uint8)
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(Hh))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, Hh, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    print("  image", os.path.basename(path))
    return W, Hh, scale


def build_assembly(plate, shell, wheel, tire, bumper, lsb):
    """All parts placed as on the finished robot, ground at z = 0. Returns (parts, colours)."""
    lift = -(SHAFT_Z - ROLL_R)
    wheels, tyres, motors = [], [], []
    for sx in (1, -1):
        for sy in (1, -1):
            wheels.append(place_wheel(wheel, sx, sy))
            tyres.append(place_wheel(tire, sx, sy))
            motors.append(dummy_motor(sx, sy))
    el = dummy_electronics()
    spacer_parts = [cyl_z(x, y, PLATE_T, PLATE_T + STANDOFF_H, 3.25, seg=24)
                    for x, y in uno_holes() + l298_holes()]
    parts = {
        "plate": plate, "shell": shell, "bumper": bumper, "lsb": lsb,
        "wheels": union(wheels), "tyres": union(tyres), "motors": union(motors),
        "spacers": union(spacer_parts), **el,
    }
    parts = {k: v.translate((0, 0, lift)) for k, v in parts.items()}
    ORANGE, DARK, GREY, BLACK = (255, 120, 20), (60, 66, 78), (205, 210, 218), (38, 40, 44)
    YELLOW, BLUE, RED, GREEN, CYAN = (245, 200, 40), (40, 110, 200), (200, 40, 40), (40, 150, 90), (60, 200, 230)
    colours = {"plate": DARK, "shell": ORANGE, "bumper": DARK, "lsb": DARK,
               "wheels": YELLOW if WHEEL_STYLE == "stock" else GREY,
               "tyres": BLACK, "motors": YELLOW, "spacers": GREY, "uno": BLUE, "l298": RED,
               "hc05": GREEN, "sr04": CYAN, "battery": (90, 90, 95)}
    return parts, colours


# ============================ MAIN =========================================


def main():
    os.makedirs(STL_DIR, exist_ok=True)
    os.makedirs(IMG_DIR, exist_ok=True)
    print("Building parts ...")
    plate = chassis_plate()
    shell = body_shell()
    wheel = wheel_rim()
    tire = tyre()
    bumper = front_bumper()
    lsb = line_sensor_bracket()
    spc = spacers()

    print("Writing STL files (already in print orientation) ...")
    save_stl(on_bed(flip_z(plate)), "01_chassis_plate.stl")
    save_stl(on_bed(flip_z(shell)), "02_body_shell.stl")
    if WHEEL_STYLE == "tpu":
        save_stl(on_bed(wheel), "03_wheel_rim_print_x4.stl")
        save_stl(on_bed(tire), "04_tyre_TPU_print_x4.stl")
    elif WHEEL_STYLE == "pla":
        save_stl(on_bed(wheel), "03_wheel_PLA_print_x4.stl")
    else:   # stock wheels are used; the PLA wheel stays available as a spare
        save_stl(on_bed(wheel_rim("pla")), "optional_wheel_PLA_x4_if_no_stock_wheels.stl")
    save_stl(on_bed(flip_z(bumper)), "05_front_bumper.stl")
    save_stl(on_bed(lsb.rotate((90, 0, 0))), "06_line_sensor_bracket_optional.stl")
    save_stl(on_bed(spc), "07_board_spacers_x8.stl")

    asm_parts, colours = build_assembly(plate, shell, wheel, tire, bumper, lsb)
    save_stl(union(list(asm_parts.values())), "00_ASSEMBLY_PREVIEW_do_not_print.stl")
    ORANGE, DARK, GREY, BLACK = (255, 120, 20), (60, 66, 78), (205, 210, 218), (38, 40, 44)
    print("Rendering previews (takes a minute) ...")
    import hardware_models as hm          # realistic Uno, L298N, motors ... (pictures only)
    full = hm.full_robot(plate, shell, bumper, lsb, wheel, tire)
    render(full, os.path.join(IMG_DIR, "robot1_front_view.png"), az=-30, el=22)
    render(full, os.path.join(IMG_DIR, "robot1_rear_view.png"), az=150, el=25)
    inside = hm.full_robot(plate, shell, bumper, lsb, wheel, tire, shell_on=False)
    render(inside, os.path.join(IMG_DIR, "robot1_inside_layout.png"), az=-55, el=50)
    render(inside, os.path.join(IMG_DIR, "robot1_underside.png"), az=-40, el=-40)
    render([(on_bed(wheel_rim("pla")), GREY)], os.path.join(IMG_DIR, "part_wheel.png"), az=-60, el=55, W=800, Hh=700)
    render([(on_bed(plate), DARK)], os.path.join(IMG_DIR, "part_chassis_plate.png"), az=-60, el=40, W=1000, Hh=700)
    print("Done.")


if __name__ == "__main__":
    main()
