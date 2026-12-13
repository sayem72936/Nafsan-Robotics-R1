#!/usr/bin/env python3
"""ROBOT 1 - design checks. Run after changing any parameter:  python check_fit.py

1. Every printed part is one solid piece and no feature was accidentally cut away
   (the shell bug: posts and sensor holder removed by the hollowing cut), the HC-SR04 can
   actually be put in, and the plate's screw holes line up with the shell posts.
2. Nothing collides in the assembled robot: printed parts, electronics, motors, wheels,
   screws, battery. Known, harmless contacts are listed in EXPECTED.
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hardware_models as h          # noqa: E402
import robot1_generator as g         # noqa: E402
import lego                          # noqa: E402

# contacts that are fine in real life
EXPECTED = {
    ("shell", "sscrews"): "the screws cut their thread in the 2.9 mm pilot holes",
    ("plate", "bscrews"): "the board screws cut their thread in the 2.9 mm plate holes",
    ("wheels", "motors"): "the motor shaft goes into the wheel hub",
    ("motors", "motors"): "the wires of the front and rear motor meet at the same hole",
    ("battery", "straps"): "the battery lead runs under the strap",
    ("hc05", "battery"): "the thin zip tie lies between the plate and the battery holder",
    ("l298", "wires"): "the wires go into the screw terminals",
    ("motors", "battery"): "wires touching wires",
    ("plate", "straps"): "the straps go through the plate slots",
}
TOL = 0.5      # mm3


def solid_check():
    ok = True
    for name, fn, pieces in (("chassis plate", g.chassis_plate, 1), ("body shell", g.body_shell, 1),
                             ("front bumper", g.front_bumper, 1), ("line-sensor bracket", g.line_sensor_bracket, 1),
                             ("spacers", g.spacers, 8)):
        m = fn()
        n = len(m.decompose())
        flag = "OK" if n == pieces else "PROBLEM"
        ok &= n == pieces
        print(f"  {name:22s} {m.volume() / 1000:6.1f} cm3  {n} piece(s)  {flag}")
    # shell inside features must exist
    s = g.body_shell()
    for cx, cy in g.COLUMNS:
        probe = g.cyl_z(cx + 2.4 * (1 if cx > 0 else 1), cy, g.PLATE_T + 2, g.PLATE_T + 8, 0.5)
        filled = (s ^ probe).volume() / probe.volume()
        ok &= filled > 0.95
        print(f"  shell post at ({cx:5.1f}, {cy:5.1f})  {'present' if filled > 0.95 else 'MISSING'}")
    # HC-SR04 holder: the 2 hook fingers must exist
    pb = g.SR04_PCB_FRONT - g.SR04_BOARD[2]
    ez = g.PLATE_T + g.SHELL_H - g.SHELL_WALL - g.SR04_BOARD[1] / 2
    for sy in (1, -1):
        y = sy * (g.SR04_BOARD[0] / 2 + 1.6)
        probe = g.box(pb - 3, pb - 1, y - 0.5, y + 0.5, ez, ez + 6)
        filled = (s ^ probe).volume() / probe.volume()
        ok &= filled > 0.95
        print(f"  HC-SR04 finger ({'left ' if sy > 0 else 'right'})  {'present' if filled > 0.95 else 'MISSING'}")
    ok &= sr04_insertion(s)
    ok &= screw_holes_match()
    return ok


def sr04_insertion(shell):
    """The sensor goes in from behind: raise it 16 mm behind its place, then push it forward.
    Only the 2 hooks may touch it on the way (they flex 0.5 mm and click in behind the board)."""
    def sensor(dx=0.0, dz=0.0):
        return g.union([m for m, _ in h.sr04(x_shift=dx, z_shift=dz)])
    ok = True
    raise_hit = max((shell ^ sensor(-16, dz)).volume() for dz in range(-45, 1, 3))
    hook_zone = g.SR04_BOARD[0] / 2 - 0.55                  # anything touching inside |y| < this is a real clash
    clash = 0.0
    for k in range(33):
        o = shell ^ sensor(-16 + k * 0.5)
        clash += (o ^ g.box(-200, 200, -hook_zone, hook_zone, -50, 200)).volume()
    final = (shell ^ sensor()).volume()
    for label, v in (("raise behind the posts", raise_hit), ("push forward (hooks excluded)", clash),
                     ("final position", final)):
        good = v < TOL
        ok &= good
        print(f"  HC-SR04 {label:30s} {'clear' if good else f'BLOCKED ({v:.1f} mm3)'}")
    return ok


def screw_holes_match():
    """Plate clearance holes and shell pilot holes must line up (measured on the meshes)."""
    import math

    def centres(cs, d_lo, d_hi):
        out = []
        for poly in cs.to_polygons():
            x = [p[0] for p in poly]
            y = [p[1] for p in poly]
            n = len(x)
            a = 0.5 * sum(x[i] * y[(i + 1) % n] - x[(i + 1) % n] * y[i] for i in range(n))
            d = 2 * math.sqrt(abs(a) / math.pi)
            if d_lo <= d <= d_hi:
                cx = sum((x[i] + x[(i + 1) % n]) * (x[i] * y[(i + 1) % n] - x[(i + 1) % n] * y[i]) for i in range(n))
                cy = sum((y[i] + y[(i + 1) % n]) * (x[i] * y[(i + 1) % n] - x[(i + 1) % n] * y[i]) for i in range(n))
                out.append((cx / (6 * a), cy / (6 * a)))
        return out
    ph = centres(g.chassis_plate().slice(g.PLATE_T / 2), 3.0, 3.6)
    sh = centres(g.body_shell().slice(g.PLATE_T + 3.0), 2.3, 2.9)
    ok = True
    for cx, cy in g.COLUMNS:
        dp = min(math.hypot(px - cx, py - cy) for px, py in ph)
        ds = min(math.hypot(px - cx, py - cy) for px, py in sh)
        good = dp < 0.05 and ds < 0.05
        ok &= good
        print(f"  shell screw ({cx:5.1f}, {cy:5.1f})  plate hole {dp:.2f} mm off, shell hole {ds:.2f} mm off  "
              f"{'OK' if good else 'MISMATCH'}")
    return ok


def clearance_check():
    """Things that do not collide in the model but would in real life (measured gaps, mm)."""
    shell = g.body_shell()
    sw = h.switch_and_leds()[0][0]
    X0, Y0, top = g.UNO_X0, -g.UNO_W / 2, h.Z_PCB + 10.1
    # male Dupont plugs (14 mm) + 6 mm of wire bend on the Uno 5V, GND, GND, VIN sockets
    plugs = g.union([g.box(X0 + 26.7 + 1.27 + i * 2.54 - 1.27, X0 + 26.7 + 1.27 + i * 2.54 + 1.27,
                           Y0 + 2.54 - 1.27, Y0 + 2.54 + 1.27, top, top + 20.0) for i in (4, 5, 6, 7)])
    nuts = g.union([h.nut().translate((g.FRONT_HOLES_X, y, g.PLATE_T)) for y in g.FRONT_HOLES_Y])
    rows = [("bumper/bracket nuts to shell", nuts.min_gap(shell, 10), 0.3),
            ("Uno 5V/GND/VIN plugs to roof switch", plugs.min_gap(sw, 30), 8.0),
            ("USB-B grip (16.5 mm) in the rear notch", (g.USB_NOTCH_W - 16.5) / 2, 0.5)]
    ok = True
    for label, gap, need in rows:
        good = gap >= need
        ok &= good
        print(f"  {label:40s} {gap:5.2f} mm (need {need})  {'OK' if good else 'TOO TIGHT'}")
    return ok


def assembly_groups():
    G = {}

    def add(k, items):
        m = g.union([x for x, _ in items])
        G[k] = m if k not in G else G[k] + m
    add("uno", h.arduino_uno())
    add("l298", h.l298n())
    add("hc05", h.hc05())
    add("sr04", h.sr04())
    add("battery", h.battery_pack())
    add("straps", h.straps())
    add("lines", h.line_sensors())
    add("switch_leds", h.switch_and_leds())
    add("spacers", h.board_spacers())
    add("bscrews", h.board_screws())
    add("fscrews", h.front_screws())
    add("sscrews", h.shell_screws())
    add("wires", h.wires_up())
    motors = []
    for sx in (1, -1):
        for sy in (1, -1):
            motors.append((f"motor{sx:+d}{sy:+d}", h.tt_motor(sx, sy)))
            add("mscrews", h.motor_screws(sx, sy))
    for k, it in motors:
        add(k, it)
    G["plate"] = g.chassis_plate()
    G["shell"] = g.body_shell()
    G["bumper"] = g.front_bumper()
    G["lsb"] = g.line_sensor_bracket()
    w, t = g.wheel_rim(), g.tyre()
    G["wheels"] = g.union([g.place_wheel(w, sx, sy) for sx in (1, -1) for sy in (1, -1)] +
                          [g.place_wheel(t, sx, sy) for sx in (1, -1) for sy in (1, -1)])
    return G


def kind(k):
    return "motors" if k.startswith("motor") else k


def collision_check():
    G = assembly_groups()
    ok = True
    notes = []
    for a, b in itertools.combinations(G, 2):
        v = (G[a] ^ G[b]).volume()
        if v <= TOL:
            continue
        key = tuple(sorted((kind(a), kind(b))))
        why = EXPECTED.get(key) or EXPECTED.get(key[::-1])
        if why:
            notes.append(f"  (ok) {a} / {b}: {why}")
        else:
            ok = False
            print(f"  CLASH  {a:10s} x {b:10s}  {v:7.1f} mm3")
    for n in notes:
        print(n)
    return ok


def lego_check():
    """2 x 4 brick on the sunk roof studs (v1 and v2 shell) and in the under sockets."""
    import shell_v2
    fails = []

    def report(name, ok, detail=""):
        print(f"  {'OK  ' if ok else 'FAIL'} {name}  {detail}")
        if not ok:
            fails.append(name)
    G = assembly_groups()
    others = [(k, m) for k, m in G.items() if k not in ("plate", "shell")]
    z = g.PLATE_T + g.SHELL_H
    for label, shell in (("v1 shell", g.body_shell()), ("v2 honeycomb shell", shell_v2.shell_v2())):
        print(f"  -- {label}")
        lego.mount_checks(report, shell, g.ROOF_MOUNT, z, g.chassis_plate(), g.UNDER_MOUNT, 0.0, sunk=True,
                          others=others)
    ground = g.SHAFT_Z - g.ROLL_R
    report("a 2 x 4 brick in the under sockets stays clear of the ground", -lego.BRICK_H > ground + 5,
           f"{-ground:.0f} mm under the plate")
    return not fails


if __name__ == "__main__":
    print("Printed parts:")
    a = solid_check()
    print("Assembled robot:")
    b = collision_check()
    print("Clearances:")
    c = clearance_check()
    print("Brick mounts (fit LEGO(R) bricks):")
    c = lego_check() and c
    print("\nALL CHECKS PASSED" if a and b and c else "\nSOME CHECKS FAILED")
