"""
NAFSAN ROBOTICS R1 add-on packs - shared CAD helpers
=====================================================
Every add-on generator imports this module. It reuses the R1 generator (../CAD) so the add-ons
always match the robot: same coordinates, same roof honeycomb, same front screw holes.

Coordinates are the R1 ones: x = forward, y = left, z = up, z = 0 is the UNDERSIDE of the chassis
plate (the ground is at z = GROUND_Z).

Mounting points every add-on uses
  roof    - M3 screws through the hex holes of the v2 honeycomb roof (a washer and nut go
            underneath: lift the shell off to fit them). ROOF_HOLES lists the hole centres.
  front   - the 2 bumper holes (x = 81, y = +-30): an add-on replaces the front bumper and uses
            the same 2 x M3 screws, heads underneath, nuts on top of the plate.
  wheels  - the TT motor shafts (double-D, 5.45 / 3.75 mm).

Servos: SG90 or MG90S (same size). Their screws (2 per servo) cut their own thread in 1.8 mm
pilot holes. The single-arm horn that comes with the servo sits in a slot in the printed part and
an M2 x 8 screw goes through the part and the horn into the servo shaft.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R1_CAD = os.path.join(os.path.dirname(HERE), "CAD")
sys.path.insert(0, R1_CAD)

import robot1_generator as g          # noqa: E402
import hardware_models as h           # noqa: E402
import shell_v2                       # noqa: E402
from manifold3d import CrossSection, Manifold, OpType   # noqa: E402,F401

box, cyl_x, cyl_y, cyl_z, union = g.box, g.cyl_x, g.cyl_y, g.cyl_z, g.union
rrect = g.rrect

M3, M3_TAP = g.M3, g.M3_TAP
M2_TAP = 1.8                  # servo screws / M2 self-tapping screws
M2_CLEAR = 2.4

ROOF_Z = g.PLATE_T + g.SHELL_H                     # top of the roof (55.5)
ROOF_T = g.SHELL_WALL
GROUND_Z = g.SHAFT_Z - g.ROLL_R                    # the floor, with the stock wheels (-43.75)

# colours for the pictures
ADDON = (40, 150, 230)        # the add-on parts (NAFSAN blue)
ADDON2 = (250, 250, 246)
SERVO_BLUE = (40, 70, 160)
DARK = h.PLATE_GREY


# ============================ ROOF HONEYCOMB =================================
def roof_hole_centres():
    """Centres of the hex holes in the v2 roof (same rules as shell_v2.roof_holes)."""
    out = []
    for i in range(-14, 9):
        x = 24 + i * shell_v2.PITCH_A
        for j in range(-5, 6):
            y = j * shell_v2.PITCH_B + (shell_v2.PITCH_B / 2 if i % 2 else 0)
            if not (-60 <= x <= 70 and abs(y) <= 37.5 - shell_v2.BORDER - shell_v2.RC):
                continue
            if -31 <= x <= 12.5 and abs(y) <= 32:
                continue
            if abs(x - g.SWITCH_XY[0]) <= 15.6 and abs(y - g.SWITCH_XY[1]) <= 12.5:
                continue
            if g.lego.near(x, y, g.ROOF_MOUNT, g.lego.PAD_GROW + shell_v2.RC + 1.0):
                continue
            if any(math.hypot(x - cx, y - cy) < 3.5 + 2.0 + shell_v2.RC for cx, cy in g.COLUMNS):
                continue
            out.append((round(x, 2), round(y, 2)))
    return out


ROOF_HOLES = roof_hole_centres()


def check_roof_holes(points):
    for x, y in points:
        assert any(abs(x - a) < 0.05 and abs(y - b) < 0.05 for a, b in ROOF_HOLES), \
            f"({x}, {y}) is not a roof honeycomb hole"


def roof_screw_cuts(points, z_top, head_d=0.0):
    """M3 clearance holes from the roof up through an add-on base (top face at z_top)."""
    cuts = [cyl_z(x, y, ROOF_Z - 1, z_top + 1, M3 / 2, seg=32) for x, y in points]
    return union(cuts)


def roof_hardware(points, base_t):
    """M3 x 12 screws down through the base and roof, washer + nut under the roof (pictures/checks)."""
    s, n = [], []
    for x, y in points:
        s.append(h.screw(12, "pan").rotate((180, 0, 0)).translate((x, y, ROOF_Z + base_t)))
        w = cyl_z(x, y, ROOF_Z - ROOF_T - 0.6, ROOF_Z - ROOF_T, 3.5, seg=32) - cyl_z(x, y, -100, 100, 1.6)
        n.append(w)
        n.append(h.nut().translate((x, y, ROOF_Z - ROOF_T - 0.6 - 2.4)))
    return [(union(s), h.STEEL), (union(n), h.SILVER)]


# ============================ FRONT (BUMPER) HOLES ===========================
FRONT_X = g.FRONT_HOLES_X
FRONT_Y = 30.0


def front_flanges(x0=75.0, x1=93.0, t=4.0):
    """The 2 flanges that take the bumper screws, under the plate at y = +-30 (like the bumper)."""
    add, cut = [], []
    for sy in (1, -1):
        y = sy * FRONT_Y
        add.append(rrect(x0, x1, y - 6, y + 6, 3).extrude(t).translate((0, 0, -t)))
        cut.append(cyl_z(FRONT_X, y, -t - 10, 1, M3 / 2, seg=32))
        cut.append(cyl_z(FRONT_X, y, -t - 10, -2.2, 3.2, seg=32))      # screw-head recess
    return union(add), union(cut)


def front_hardware():
    """The 2 bumper screws (M3 x 10, heads in the recesses) and their nuts on top of the plate."""
    s = [h.screw(10).translate((FRONT_X, sy * FRONT_Y, -2.2)) for sy in (1, -1)]
    n = [h.nut().translate((FRONT_X, sy * FRONT_Y, g.PLATE_T)) for sy in (1, -1)]
    return [(union(s), h.STEEL), (union(n), h.SILVER)]


# ============================ SG90 / MG90S SERVO =============================
# Local frame of a servo: origin on the output-shaft axis, in the plane of the body's BOTTOM;
# +z points along the shaft (out of the top); the body runs towards -x.
SV_L, SV_W, SV_H = 22.5, 12.2, 22.7
SV_SHAFT = 5.9                       # shaft axis -> the near end of the body
SV_X0, SV_X1 = -(SV_L - SV_SHAFT), SV_SHAFT
SV_XC = (SV_X0 + SV_X1) / 2          # middle of the body
SV_TAB_Z = 15.9                      # underside of the mounting tabs (above the body bottom)
SV_TAB_T = 2.5
SV_TAB_LEN = 32.3
SV_HOLE_DX = 27.7 / 2                # tab holes: SV_XC +- this
SV_BOSS_Z = SV_H + 4.0               # top of the round gear boss
SV_SPLINE_Z = SV_BOSS_Z + 3.1        # top of the output spline
HORN_TOP = 30.9                      # top face of the horn arm
HORN_T = 1.6                         # horn arm thickness
HORN_HUB_R = 3.6
HORN_LEN = 19.0                      # single-arm horn: shaft -> tip
POCKET = 0.25                        # clearance round the body


def sg90_model(horn_deg=0.0):
    """Picture of an SG90 in its local frame: [(manifold, colour), ...] (horn included, arm turned by horn_deg)."""
    body = box(SV_X0, SV_X1, -SV_W / 2, SV_W / 2, 0, SV_H)
    tabs = box(SV_XC - SV_TAB_LEN / 2, SV_XC + SV_TAB_LEN / 2, -SV_W / 2, SV_W / 2, SV_TAB_Z, SV_TAB_Z + SV_TAB_T)
    for sx in (1, -1):
        tabs = tabs - cyl_z(SV_XC + sx * SV_HOLE_DX, 0, 0, 40, 1.0, seg=16)
    boss = cyl_z(0, 0, SV_H, SV_BOSS_Z, 5.9, seg=40) + cyl_z(-6.6, 0, SV_H, SV_BOSS_Z - 1.0, 3.0, seg=24)
    spline = cyl_z(0, 0, SV_BOSS_Z, SV_SPLINE_Z, 2.4, seg=24)
    horn = horn_shape(0.0).extrude(HORN_T).translate((0, 0, HORN_TOP - HORN_T)) + \
        cyl_z(0, 0, SV_BOSS_Z + 0.3, HORN_TOP, HORN_HUB_R, seg=32)
    horn = horn.rotate((0, 0, horn_deg))
    cable = box(SV_X0 - 6, SV_X0, -1.6, 1.6, 1.5, 3.0)
    return [(union([body, tabs, boss]), SERVO_BLUE), (spline, h.GOLD), (horn, ADDON2), (cable, (160, 90, 40))]


def sg90_solid():
    """Envelope of the servo for collision checks (body, tabs, boss, spline; no horn, no cable)."""
    return union([m for m, c in sg90_model()[:2]])


def horn_shape(grow=0.0):
    """Single-arm horn outline (in the local x-y plane, arm along +x)."""
    hub = CrossSection.circle(HORN_HUB_R + grow, 40)
    arm = CrossSection([[(0, -3.0 - grow), (HORN_LEN, -1.9 - grow), (HORN_LEN + 1.9 + grow, 0),
                         (HORN_LEN, 1.9 + grow), (0, 3.0 + grow)]])
    return hub + arm


def horn_socket(plate_z0, plate_t):
    """Cuts for a printed plate that sits ON the horn, in the servo's local frame.
    plate_z0 = underside of the plate (local z). Returns the cut solid: the horn slot (arm along +x),
    the M2 screw hole into the shaft and a small pilot row along the slot (optional tiny screws)."""
    slot = horn_shape(0.3).extrude(HORN_T + 0.4 + 1).translate((0, 0, plate_z0 - 1))
    hub = cyl_z(0, 0, plate_z0 - 1, plate_z0 + 0.6, HORN_HUB_R + 0.4, seg=40)
    screw = cyl_z(0, 0, plate_z0 - 1, plate_z0 + plate_t + 1, M2_CLEAR / 2, seg=24)
    return union([slot, hub, screw])


def servo_tab_mount(t=3.0, wall=2.0, end_wall=4.8, cage=False, floor=None, slots=True):
    """Servo holder in the servo's local frame. The servo goes in body first and its tabs rest on
    the TAB PLATE (face at local z = SV_TAB_Z); 2 pilot holes for the servo screws.
    cage=True adds walls round the body from local z = 0 (or -floor: a floor under the servo) up to
    the tab plate. Without a floor the pocket stays open at the bottom.
    Returns (add, cut)."""
    px0, px1 = SV_X0 - POCKET, SV_X1 + POCKET
    py = SV_W / 2 + POCKET
    x0, x1 = px0 - end_wall, px1 + end_wall
    y0 = py + wall
    add = [box(x0, x1, -y0, y0, SV_TAB_Z - t, SV_TAB_Z)]
    cut = [box(px0, px1, -py, py, 0.0 if floor is not None else -50, SV_TAB_Z + 1)]
    if cage:
        add.append(box(x0, x1, -y0, y0, -(floor or 0.0), SV_TAB_Z))
        if slots:      # the cable leaves at one end, low down (servos differ, so both ends are open)
            for xe in (x0 - 1, x1 - end_wall - 0.1):
                cut.append(box(xe, xe + end_wall + 1.2, -2.2, 2.2, -0.6, 4.0))
    for sx in (1, -1):
        cut.append(cyl_z(SV_XC + sx * SV_HOLE_DX, 0, SV_TAB_Z - 9, SV_TAB_Z + 1, M2_TAP / 2, seg=20))
    return union(add), union(cut)


def frame_matrix(origin, ex, ez):
    """4x3 affine matrix mapping a local frame (x along ex, z along ez) to the world at origin."""
    ex = np.array(ex, float); ez = np.array(ez, float)
    ex /= np.linalg.norm(ex); ez /= np.linalg.norm(ez)
    ey = np.cross(ez, ex)
    R = np.stack([ex, ey, ez], axis=1)
    return np.hstack([R, np.array(origin, float).reshape(3, 1)])


def place(m, M):
    return m.transform(M)


def place_items(items, M):
    return [(m.transform(M), c) for m, c in items]


def rot_about_axis(m, axis_pt, axis_dir, deg):
    """Rotate a manifold by deg about an axis through axis_pt."""
    d = np.array(axis_dir, float); d /= np.linalg.norm(d)
    a = math.radians(deg)
    K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]])
    R = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    p = np.array(axis_pt, float)
    t = p - R @ p
    return m.transform(np.hstack([R, t.reshape(3, 1)]))


# ============================ THE ROBOT ======================================
_ROBOT = {}


def robot_parts():
    """R1 printed parts (plate coordinates), built once."""
    if not _ROBOT:
        _ROBOT["plate"] = g.chassis_plate()
        _ROBOT["shell"] = shell_v2.shell_v2()
        _ROBOT["bumper"] = g.front_bumper()
        _ROBOT["lsb"] = g.line_sensor_bracket()
        _ROBOT["wheel"] = g.wheel_rim()
        _ROBOT["tyre"] = g.tyre()
    return _ROBOT


def robot_items(bumper=True, sr04=True, wheels=True, line=True, shell=True):
    """Picture items of the finished R1 with shell v2, in plate coordinates."""
    p = robot_parts()
    it = h.painted(p["plate"], "plate", h.PLATE_GREY)
    if bumper:
        it += h.painted(p["bumper"], "bumper", h.PLATE_GREY)
    for sx in (1, -1):
        for sy in (1, -1):
            it += h.tt_motor(sx, sy) + h.motor_screws(sx, sy)
            if wheels:
                it += h.wheel_items(p["wheel"], p["tyre"], sx, sy)
    it += h.battery_pack() + h.straps() + h.board_spacers() + h.arduino_uno() + h.l298n() + h.hc05()
    it += h.board_screws() + h.wires_up()
    if line:
        it += h.painted(p["lsb"], "lsb", h.PLATE_GREY) + h.line_sensors()
    it += h.front_screws()
    if shell:
        it += h.painted(p["shell"], "shell", h.ORANGE) + h.switch_and_leds()
    if sr04:
        it += h.sr04()
    return it


def obstacles(include=("plate", "shell", "lsb", "line", "motors", "wheels", "electronics")):
    """Named solids of the robot for collision checks (plate coordinates)."""
    p = robot_parts()
    out = {}
    if "plate" in include:
        out["chassis plate"] = p["plate"]
    if "shell" in include:
        out["body shell"] = p["shell"]
    if "lsb" in include:
        out["line-sensor bracket"] = p["lsb"]
    if "line" in include:
        out["line sensors"] = union([m for m, c in h.line_sensors()])
    if "motors" in include:
        out["motors"] = union([m for sx in (1, -1) for sy in (1, -1) for m, c in h.tt_motor(sx, sy, False)])
    if "wheels" in include:
        out["wheels"] = union([g.place_wheel(p["wheel"], sx, sy) + g.place_wheel(p["tyre"], sx, sy)
                               for sx in (1, -1) for sy in (1, -1)])
    if "electronics" in include:
        out["electronics"] = union([m for m, c in h.arduino_uno() + h.l298n() + h.battery_pack()])
    return out


def collide(name, part, obs, tol=0.5, quiet=False):
    """Print and return the overlap volume of part with every obstacle."""
    ok = True
    for on, o in obs.items():
        v = (part ^ o).volume()
        if v > tol:
            ok = False
            print(f"    COLLISION  {name} x {on}: {v:.1f} mm3")
    if ok and not quiet:
        print(f"    {name}: clear of {', '.join(obs)}")
    return ok


def pieces(name, m, n=1):
    k = len(m.decompose())
    flag = "OK" if k == n else "PROBLEM"
    print(f"    {name}: {m.volume() / 1000:.1f} cm3, {k} piece(s)  {flag}")
    return k == n


# ============================ OUTPUT =========================================
def save(m, folder, name):
    """Write an STL into <add-on>/STL/ (already in print orientation)."""
    d = os.path.join(folder, "STL")
    os.makedirs(d, exist_ok=True)
    keep = g.STL_DIR
    g.STL_DIR = d
    try:
        g.save_stl(m, name)
    finally:
        g.STL_DIR = keep


def image(items, folder, name, **kw):
    d = os.path.join(folder, "Images")
    os.makedirs(d, exist_ok=True)
    return g.render(items, os.path.join(d, name), **kw)


def ground(items):
    return h.shift(items, dz=-GROUND_Z)


def bed_layout(parts, gap=8.0, bed=200.0, margin=5.0):
    """Arrange [(name, manifold), ...] (already in print orientation) in rows on the bed.
    Returns the placed parts; fails if they do not fit."""
    placed, x, y, row_h = [], 0.0, 0.0, 0.0
    limit = bed - 2 * margin
    for name, m in parts:
        bb = m.bounding_box()
        w, d = bb[3] - bb[0], bb[4] - bb[1]
        if x > 0 and x + w > limit:
            x, y, row_h = 0.0, y + row_h + gap, 0.0
        placed.append((name, m.translate((x - bb[0], y - bb[1], -bb[2]))))
        x += w + gap
        row_h = max(row_h, d)
    allb = union([p for _, p in placed]).bounding_box()
    w, d = allb[3] - allb[0], allb[4] - allb[1]
    assert w <= limit + 0.01 and d <= limit + 0.01, f"layout {w:.0f} x {d:.0f} mm does not fit the bed"
    dx, dy = -(allb[0] + allb[3]) / 2, -(allb[1] + allb[4]) / 2
    print(f"    bed layout {w:.0f} x {d:.0f} mm (fits {bed:.0f} x {bed:.0f})")
    return [(n, p.translate((dx, dy, 0))) for n, p in placed]


def render_bed(placed, colour, folder, name, bed=200.0):
    plate = box(-bed / 2, bed / 2, -bed / 2, bed / 2, -1.2, -0.2)
    items = [(plate, (95, 130, 175))] + [(p, colour) for _, p in placed]
    image(items, folder, name, az=-35, el=50, W=1100, Hh=850)
