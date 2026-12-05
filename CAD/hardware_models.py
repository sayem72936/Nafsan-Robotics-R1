#!/usr/bin/env python3
"""ROBOT 1 - realistic-looking models of the bought parts, for pictures only (never printed).

Arduino Uno, L298N, HC-05 on its breakout, HC-SR04, TT gear motors, 2 x 18650 holder with cells,
velcro straps, TCRT5000 line sensors, rocker switch, LEDs, M3 screws and nuts, motor wires.

Everything is in the assembly frame of robot1_generator.py:
  x = forward, y = left, z = up, z = 0 is the underside of the chassis plate (no ground lift).
Each function returns a list of (Manifold, (r, g, b)).
"""
import math

import numpy as np
from manifold3d import Manifold

import robot1_generator as g
from robot1_generator import box, cyl_x, cyl_z, union

# ---- colours ---------------------------------------------------------------------------------
UNO_PCB = (0, 128, 138)
RED_PCB = (190, 32, 38)
BLUE_PCB = (32, 88, 175)
BLACK = (30, 31, 34)
DGREY = (62, 64, 70)
SILVER = (196, 200, 206)
STEEL = (165, 170, 178)
GOLD = (222, 182, 70)
TERMINAL = (35, 100, 210)
YELLOW = (246, 196, 36)
WHITE = (238, 238, 232)
CELL = (40, 150, 95)
WIRE_RED = (205, 35, 35)
WIRE_BLACK = (36, 36, 38)
LED_WHITE = (250, 250, 240)
LED_RED = (230, 30, 30)
HC05_MOD = (25, 110, 150)
PAINT = (250, 250, 246)        # engraved NAFSAN ROBOTICS letters, shown filled with white paint

Z_PCB = g.PLATE_T + g.STANDOFF_H          # underside of the Uno / L298N boards (9.5)


# ---- small helpers ---------------------------------------------------------------------------
_AX = {"+z": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "-z": [[1, 0, 0], [0, -1, 0], [0, 0, -1]],
       "+x": [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], "-x": [[0, 0, -1], [0, 1, 0], [1, 0, 0]],
       "+y": [[1, 0, 0], [0, 0, 1], [0, -1, 0]], "-y": [[1, 0, 0], [0, 0, -1], [0, 1, 0]]}


def orient(m, p, axis):
    """Move a part built along local +z so that local +z points along `axis`, origin at p."""
    R = np.array(_AX[axis], float)
    return m.transform(np.hstack([R, np.array(p, float).reshape(3, 1)]))


def screw(length, head="socket"):
    """M3 screw: head below z = 0, shank from z = 0 to z = length. head: 'socket' or 'pan' (2.4 mm tall)."""
    if head == "pan":
        h = Manifold.cylinder(2.4, 2.75, 2.2, 32).translate((0, 0, -2.4))
        h = h - box(-0.4, 0.4, -1.8, 1.8, -2.6, -1.4) - box(-1.8, 1.8, -0.4, 0.4, -2.6, -1.4)
    else:
        h = Manifold.cylinder(3.0, 2.75, 2.75, 32).translate((0, 0, -3.0))
        h = h - g.hex_cs(1.25).extrude(2.0).translate((0, 0, -3.1))
    return union([h, Manifold.cylinder(length, 1.45, 1.45, 20)])


def nut():
    """M3 nut, 2.4 thick, from z = 0 to 2.4."""
    return g.hex_cs(2.75).extrude(2.4) - Manifold.cylinder(5, 1.5, 1.5, 20).translate((0, 0, -1))


def tube(points, r, seg=10):
    """A bendy wire through a list of 3D points."""
    s = [Manifold.sphere(r, seg).translate(tuple(p)) for p in points]
    return union([Manifold.hull(s[i] + s[i + 1]) for i in range(len(s) - 1)])


def pins(xs, ys, z0, z1, w=0.64):
    return union([box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1) for x in xs for y in ys])


# ---- Arduino Uno -----------------------------------------------------------------------------
def arduino_uno():
    X0, Y0, z = g.UNO_X0, -g.UNO_W / 2, Z_PCB

    def B(bx0, bx1, by0, by1, z0, z1):                    # board coords -> assembly
        return box(X0 + bx0, X0 + bx1, Y0 + by0, Y0 + by1, z + z0, z + z1)

    pcb = g.rrect(X0, X0 + 68.6, Y0, Y0 + g.UNO_W, 1.2).extrude(1.6).translate((0, 0, z))
    for hx, hy in g.UNO_HOLES:
        pcb = pcb - cyl_z(X0 + hx, Y0 + hy, z - 1, z + 3, 1.6, seg=24)
    out = [(pcb, UNO_PCB)]
    hdr = []
    for bx0, bx1, by in ((18.3, 43.7, 50.8), (44.5, 64.9, 50.8), (26.7, 47.1, 2.54), (49.5, 64.8, 2.54)):
        h = B(bx0, bx1, by - 1.27, by + 1.27, 1.6, 10.1)
        n = int(round((bx1 - bx0) / 2.54))
        for i in range(n):                                  # the square sockets
            cx = bx0 + 1.27 + i * 2.54
            h = h - B(cx - 0.5, cx + 0.5, by - 0.5, by + 0.5, 6.0, 11.0)
        hdr.append(h)
    hdr.append(B(62.6, 67.6, 24.0, 31.6, 1.6, 10.1))         # ICSP
    out.append((union(hdr), BLACK))
    out.append((pins([X0 + 63.83, X0 + 66.37], [Y0 + 25.3, Y0 + 27.8, Y0 + 30.3], z + 10.1, z + 11.6), GOLD))
    usb = B(-6.2, 10.1, 32.1, 44.1, 1.6, 12.5) - B(-7.0, -4.0, 34.6, 41.6, 4.0, 10.0)
    out.append((usb, SILVER))
    jack = B(-1.8, 11.0, 3.1, 12.1, 1.6, 12.6) - cyl_x(X0 - 3, X0 + 3, Y0 + 7.6, z + 7.6, 2.8, seg=24)
    out.append((jack, BLACK))
    out.append((B(29.0, 65.6, 12.6, 22.4, 1.6, 3.2), DGREY))          # IC socket
    out.append((B(30.0, 64.6, 13.5, 21.5, 3.2, 6.6), BLACK))           # ATmega328P
    out.append((pins([X0 + 31.3 + i * 2.54 for i in range(14)], [Y0 + 13.0, Y0 + 22.0], z + 1.6, z + 4.4, 0.9), SILVER))
    out.append((B(17.0, 28.0, 23.0, 27.5, 1.6, 5.1), SILVER))          # 16 MHz crystal
    caps = union([cyl_z(X0 + 19.0, Y0 + by, z + 1.6, z + 8.6, 3.1, seg=28) for by in (8.5, 16.0)])
    out.append((caps, SILVER))
    out.append((B(5.0, 11.5, 17.0, 23.5, 1.6, 3.9), BLACK))            # regulator
    out.append((B(4.0, 10.0, 46.0, 52.0, 1.6, 5.1), SILVER))           # reset button
    out.append((cyl_z(X0 + 7.0, Y0 + 49.0, z + 5.1, z + 6.2, 1.7, seg=20), BLACK))
    out.append((B(15.0, 21.0, 30.0, 36.0, 1.6, 2.6), BLACK))           # 16U2
    return out


# ---- L298N -----------------------------------------------------------------------------------
def l298n():
    cx, cy, z = g.L298_C[0], g.L298_C[1], Z_PCB

    def B(u0, u1, v0, v1, z0, z1):
        return box(cx + u0, cx + u1, cy + v0, cy + v1, z + z0, z + z1)

    pcb = B(-21.5, 21.5, -21.5, 21.5, 0, 1.6)
    for hx, hy in g.l298_holes():
        pcb = pcb - cyl_z(hx, hy, z - 1, z + 3, 1.6, seg=24)
    out = [(pcb, RED_PCB)]
    # heatsink at the front edge, with fins
    hs = B(5.0, 7.5, -11.5, 11.5, 1.6, 26.6)
    for k in range(6):
        v = -11.5 + 0.2 + k * 4.5
        hs = hs + B(7.5, 20.5, v, v + 1.6, 1.6, 26.6)
    hs = hs + B(7.5, 20.5, -11.5, 11.5, 1.6, 4.0)
    out.append((hs, BLACK))
    out.append((B(2.0, 5.0, -10.0, 10.0, 4.5, 21.0), (45, 45, 48)))    # L298 chip
    out.append((pins([cx + 3.0], [cy - 9 + i * 1.27 for i in range(15)], z + 1.6, z + 4.5, 0.5), SILVER))
    # motor terminals (blue 2-way) on both sides, power terminal (3-way) at the back
    term, screws_ = [], []
    for sv in (1, -1):
        v0, v1 = (13.5, 21.5) if sv > 0 else (-21.5, -13.5)
        t = B(-6.0, 4.2, v0, v1, 1.6, 11.6)
        for u in (-3.5, 1.6):
            t = t - B(u - 1.4, u + 1.4, (v1 - 1.2) if sv > 0 else (v0 - 0.1), (v1 + 0.1) if sv > 0 else (v0 + 1.2), 3.0, 7.0)
            screws_.append(cyl_z(cx + u, cy + (v0 + v1) / 2, z + 11.6, z + 12.0, 1.4, seg=16))
        term.append(t)
    t = B(-21.5, -13.5, 0.0, 15.2, 1.6, 11.6)
    for v in (2.5, 7.6, 12.7):
        t = t - B(-21.6, -20.3, v - 1.4, v + 1.4, 3.0, 7.0)
        screws_.append(cyl_z(cx - 17.5, cy + v, z + 11.6, z + 12.0, 1.4, seg=16))
    term.append(t)
    out.append((union(term), TERMINAL))
    out.append((union(screws_), SILVER))
    # control header ENA IN1 IN2 IN3 IN4 ENB (jumpers removed: the Arduino drives ENA/ENB)
    out.append((B(-20.5, -18.0, -14.6, 0.6, 1.6, 4.1), BLACK))
    out.append((pins([cx - 19.25], [cy - 13.33 + i * 2.54 for i in range(6)], z + 4.1, z + 10.1), GOLD))
    out.append((B(-12.5, -9.5, 9.0, 14.0, 1.6, 7.6), BLACK))          # 5 V jumper (keep on)
    caps = union([cyl_z(cx - 8.0, cy + v, z + 1.6, z + 11.6, 3.9, seg=28) for v in (-8.5, 3.5)])
    out.append((caps, (40, 40, 60)))
    out.append((union([cyl_z(cx - 8.0, cy + v, z + 11.6, z + 11.9, 3.0, seg=28) for v in (-8.5, 3.5)]), SILVER))
    out.append((B(-12.0, -6.0, -19.0, -14.5, 1.6, 4.0), BLACK))        # 78M05
    return out


# ---- HC-05 on its breakout, in the plate pocket, with zip tie -------------------------------
def hc05():
    x, z0 = g.HC05_C[0], g.PLATE_T - 1.5
    hw, hl = 8.0, 22.0
    out = [(box(x - hw, x + hw, -hl, hl, z0, z0 + 1.6), BLUE_PCB)]
    zt = z0 + 1.6
    out.append((box(x - 6.6, x + 6.6, -6.0, 21.0, zt, zt + 2.0), HC05_MOD))
    out.append((pins([x - 6.6, x + 6.6], [-4.5 + i * 1.5 for i in range(17)], zt, zt + 1.6, 0.8), GOLD))
    out.append((box(x - 7.6, x + 7.6, -hl, -hl + 2.5, zt, zt + 2.5), BLACK))           # header
    out.append((union([box(x - 6.35 + i * 2.54 - 0.32, x - 6.35 + i * 2.54 + 0.32, -hl - 6.0, -hl + 2.0,
                           zt + 0.95, zt + 1.6) for i in range(6)]), GOLD))
    out.append((box(x - 2.5, x + 2.5, -16.0, -12.0, zt, zt + 1.5), BLACK))            # button
    out.append((box(x + 3.5, x + 5.0, -12.0, -10.5, zt, zt + 0.8), LED_RED))
    # zip tie: down through the 2 slots, over the module
    zx = 8.0 + 2.1
    top = zt + 2.0
    tie = union([box(x - zx - 0.5, x + zx + 0.5, -1.6, 1.6, top, top + 0.9),
                 box(x - zx - 0.5, x - zx + 0.5, -1.6, 1.6, -1.2, top + 0.9),
                 box(x + zx - 0.5, x + zx + 0.5, -1.6, 1.6, -1.2, top + 0.9),
                 box(x - zx - 0.5, x + zx + 0.5, -1.6, 1.6, -0.9, -0.1),
                 box(x + zx - 0.5, x + zx + 3.5, -2.5, 2.5, g.PLATE_T, g.PLATE_T + 4.0)])   # lock head on top
    out.append((tie, BLACK))
    return out


# ---- HC-SR04 (pushed in from behind, clicks behind 2 hooks) -------------------------------------
def sr04(z_shift=0.0, x_shift=0.0):
    ez = g.PLATE_T + g.SHELL_H - g.SHELL_WALL - g.SR04_BOARD[1] / 2 + z_shift
    xb1 = g.SR04_PCB_FRONT + x_shift
    xb0 = xb1 - g.SR04_BOARD[2]
    out = [(box(xb0, xb1, -22.5, 22.5, ez - 10, ez + 10), BLUE_PCB)]
    cans, mesh = [], []
    for sy in (1, -1):
        c = cyl_x(xb1, xb1 + g.SR04_CAN, sy * g.EYE_DY, ez, 8.0, seg=48) - \
            cyl_x(xb1 + 11.4, xb1 + 13.0, sy * g.EYE_DY, ez, 7.0, seg=48)
        cans.append(c)
        mesh.append(cyl_x(xb1 + 11.0, xb1 + 11.5, sy * g.EYE_DY, ez, 7.1, seg=48))
    out.append((union(cans), SILVER))
    out.append((union(mesh), (80, 82, 88)))
    out.append((box(xb1, xb1 + 3.5, -4.5, 4.5, ez + 4.5, ez + 8.0), SILVER))          # crystal
    out.append((box(xb0 - 1.5, xb0, -8, 8, ez - 4, ez + 4), BLACK))                  # chips at the back
    out.append((box(xb0 - 1.0, xb1 + 1.0, -5.2, 5.2, ez - 12.5, ez - 10), BLACK))
    out.append((pins([(xb0 + xb1) / 2], [-3.81, -1.27, 1.27, 3.81], ez - 18.5, ez - 12.5), GOLD))
    return out


# ---- TT gear motor --------------------------------------------------------------------------
def tt_motor(sx, sy, with_wires=True):
    xs = sx * g.AXLE_X
    y0, y1 = sorted((sy * (g.MOTOR_FACE_Y - g.MOTOR_THICK), sy * g.MOTOR_FACE_Y))
    ym = (y0 + y1) / 2
    zc = g.SHAFT_Z
    xa, xb = sorted((xs + sx * g.MOTOR_FRONT, xs - sx * (g.MOTOR_LEN - g.MOTOR_FRONT - 20)))
    gear = box(xa, xb, y0, y1, zc - g.MOTOR_HEIGHT / 2, zc + g.MOTOR_HEIGHT / 2)
    # rounded nose around the shaft
    nose = g.cyl_y(y0, y1, xs + sx * (g.MOTOR_FRONT - 11.25), zc, 11.25, 48)
    gear = (gear ^ box(min(xs, xs - sx * 60), max(xs, xs - sx * 60), y0, y1, -50, 50)) + nose
    hx = sx * (g.AXLE_X - g.MOTOR_HOLE_DX)
    for hz in (zc + g.MOTOR_HOLE_DZ, zc - g.MOTOR_HOLE_DZ):
        gear = gear - g.cyl_y(y0 - 1, y1 + 1, hx, hz, 1.6, 24)
    boss = union([g.cyl_y(y1, y1 + 1.2, xs, zc, 4.2, 32), g.cyl_y(y0 - 1.2, y0, xs, zc, 4.2, 32)])
    out = [(gear + boss, YELLOW)]
    can_x0 = xs - sx * (g.MOTOR_LEN - g.MOTOR_FRONT - 20)
    can_x1 = xs - sx * (g.MOTOR_LEN - g.MOTOR_FRONT - 1.5)
    can = cyl_x(min(can_x0, can_x1), max(can_x0, can_x1), ym, zc, 10.0, seg=40) ^ \
        box(-200, 200, ym - 9.4, ym + 9.4, zc - 7.6, zc + 7.6)
    out.append((can, SILVER))
    ce = xs - sx * (g.MOTOR_LEN - g.MOTOR_FRONT)
    cap = cyl_x(min(ce, can_x1), max(ce, can_x1), ym, zc, 9.0, seg=40) ^ \
        box(-200, 200, ym - 8.6, ym + 8.6, zc - 7.0, zc + 7.0)
    out.append((cap, BLACK))
    tabs = union([box(min(ce, ce - sx * 2.5), max(ce, ce - sx * 2.5), ym + dy - 1.2, ym + dy + 1.2, zc - 0.3, zc + 0.3)
                  for dy in (-4.5, 4.5)])
    out.append((tabs, GOLD))
    shaft = g.cyl_y(y0 - 9, y1 + 9, xs, zc, 2.7, 24) ^ box(xs - 1.875, xs + 1.875, -200, 200, -200, 200)
    out.append((shaft, WHITE))
    if with_wires:
        tip = ce - sx * 2.5
        for dy, col in ((-4.5, WIRE_BLACK), (4.5, WIRE_RED)):
            pts = [(tip, ym + dy, zc), (tip - sx * 3, ym + dy, zc + 2),
                   (sx * 1.0, sy * 36 + dy * 0.4, -3.0), (sx * 1.0, sy * 36 + dy * 0.4, 8.0)]
            out.append((tube(pts, 0.8), col))
    return out


# ---- 2 x 18650 holder + cells, and the velcro straps --------------------------------------------
def battery_pack():
    holder = box(-38.5, 38.5, -20.5, 20.5, -21, 0)
    for sy in (1, -1):
        holder = holder - cyl_x(-36.5, 36.5, sy * 10.0, -10.5, 9.6, seg=48) \
                        - box(-36.5, 36.5, sy * 10.0 - 7.0, sy * 10.0 + 7.0, -22, -10.5)
    out = [(holder, BLACK)]
    cells = union([cyl_x(-32.5, 32.5, sy * 10.0, -10.5, 9.1, seg=48) for sy in (1, -1)])
    out.append((cells, CELL))
    out.append((union([cyl_x(32.5, 33.5, sy * 10.0, -10.5, 3.0, seg=24) for sy in (1, -1)]), SILVER))
    out.append((union([cyl_x(-36.5, -32.5, sy * 10.0, -10.5, 4.0, seg=24) for sy in (1, -1)]), SILVER))
    # leads: up next to the motor wires
    for dy, col in ((-1.5, WIRE_BLACK), (1.5, WIRE_RED)):
        pts = [(-38.5, 15.0 + dy, -12.0), (-40.5, 15.0 + dy, -12.0), (-40.5, 22.0, -5.0),
               (-1.5, 22.0 + dy, -4.0), (-1.5, 36.0 + dy * 0.4, -3.0), (-1.5, 36.0 + dy * 0.4, 8.0)]
        out.append((tube(pts, 0.9), col))
    return out


def straps():
    loops = []
    for sx in (1, -1):
        x0, x1 = sx * g.STRAP_X - 8.0, sx * g.STRAP_X + 8.0
        outer = box(x0, x1, -23.6, 23.6, -22.4, g.PLATE_T + 1.2)
        inner = box(x0 - 1, x1 + 1, -21.3, 21.3, -21.0, g.PLATE_T)
        loops.append(outer - inner)
    return [(union(loops), (24, 24, 26))]


# ---- TCRT5000 line sensors, under the line-sensor bracket ----------------------------------
def line_sensors():
    pcb, blk, blue, gold = [], [], [], []
    zb = -31.0
    for y in (-15.0, 0.0, 15.0):
        pcb.append(box(72.0, 101.0, y - 6.9, y + 6.9, zb - 1.6, zb))
        blk.append(box(94.5, 100.5, y - 5.0, y + 5.0, zb - 8.6, zb - 1.6))
        blue.append(cyl_z(97.5, y + 2.5, zb - 9.6, zb - 8.6, 2.2, seg=20))
        blk.append(cyl_z(97.5, y - 2.5, zb - 9.6, zb - 8.6, 2.2, seg=20))
        blue.append(box(78.0, 84.5, y - 3.3, y + 3.3, zb - 7.0, zb - 1.6))     # trimmer
        blk.append(box(86.0, 91.0, y - 2.5, y + 2.5, zb - 3.2, zb - 1.6))      # LM393
        gold.append(union([box(72.0 - 6.0, 74.0, y + dy - 0.32, y + dy + 0.32, zb - 1.0, zb - 0.36)
                           for dy in (-2.54, 0.0, 2.54)]))
    return [(union(pcb), BLUE_PCB), (union(blk), BLACK), (union(blue), (40, 90, 200)), (union(gold), GOLD)]


# ---- roof switch and LEDs (sit in the shell holes) -------------------------------------------
def switch_and_leds():
    top = g.PLATE_T + g.SHELL_H
    x, y = g.SWITCH_XY
    sw = union([box(x - 9.4, x + 9.4, y - 6.3, y + 6.3, top - 18, top),
                box(x - 10.6, x + 10.6, y - 7.5, y + 7.5, top, top + 1.8)])
    rocker = Manifold.hull_points(np.array([(x - 8.5, y - 5.5, top + 1.8), (x + 8.5, y - 5.5, top + 1.8),
                                            (x - 8.5, y + 5.5, top + 1.8), (x + 8.5, y + 5.5, top + 1.8),
                                            (x - 8.5, y - 5.5, top + 5.0), (x - 8.5, y + 5.5, top + 5.0),
                                            (x + 8.5, y - 5.5, top + 2.6), (x + 8.5, y + 5.5, top + 2.6)], float))
    out = [(sw, BLACK), (rocker, (50, 50, 54))]
    head = []
    for sy in (1, -1):
        zc = 15.0 + g.PLATE_T
        head.append(cyl_x(g.PLATE_X - 6.0, g.PLATE_X + 0.8, sy * 31.0, zc, 2.5, seg=24))
        head.append(Manifold.sphere(2.5, 24).translate((g.PLATE_X + 0.8, sy * 31.0, zc)))
    out.append((union(head), LED_WHITE))
    tail = []
    zt = 31.0 + g.PLATE_T
    xr = -g.PLATE_X + (g.PLATE_X + g.SHELL_TOP["x0"]) * 31.0 / g.SHELL_H        # rear wall at that height
    for sy in (1, -1):
        tail.append(cyl_x(xr - 0.8, xr + 6.0, sy * 27.0, zt, 2.5, seg=24))
        tail.append(Manifold.sphere(2.5, 24).translate((xr - 0.8, sy * 27.0, zt)))
    out.append((union(tail), LED_RED))
    return out


# ---- the screws / nuts of each assembly step ----------------------------------------------------
def motor_screws(sx, sy, out_y=0.0, nut_y=0.0):
    hx = sx * (g.AXLE_X - g.MOTOR_HOLE_DX)
    s, n = [], []
    for hz in (g.SHAFT_Z + g.MOTOR_HOLE_DZ, g.SHAFT_Z - g.MOTOR_HOLE_DZ):
        s.append(orient(screw(25, "pan"), (hx, sy * (g.MOTOR_FACE_Y + out_y), hz), "-y" if sy > 0 else "+y"))
        face = sy * (g.MOTOR_FACE_Y - g.MOTOR_THICK - g.BRACKET_T - nut_y)
        n.append(orient(nut(), (hx, face, hz), "+y" if sy > 0 else "-y"))
    return [(union(s), STEEL), (union(n), SILVER)]


def board_screws(lift=0.0):
    """8 x M3x10 from the top, through board + spacer, cutting a thread in the plate."""
    s = [orient(screw(10), (x, y, Z_PCB + 1.6 + lift), "-z") for x, y in g.uno_holes() + g.l298_holes()]
    return [(union(s), STEEL)]


def board_spacers(lift=0.0):
    return [(union([cyl_z(x, y, g.PLATE_T + lift, g.PLATE_T + g.STANDOFF_H + lift, 3.25, seg=32) -
                    cyl_z(x, y, g.PLATE_T - 1 + lift, g.PLATE_T + g.STANDOFF_H + 1 + lift, g.M3 / 2, seg=20)
                    for x, y in g.uno_holes() + g.l298_holes()]), (210, 214, 222))]


def front_screws(drop=0.0, nut_lift=0.0):
    """Bumper: 2 x M3x10 (heads in the recesses); line-sensor bracket: 3 x M3x12."""
    s, n = [], []
    for y in (-30.0, 30.0):
        s.append(screw(10).translate((g.FRONT_HOLES_X, y, -2.2 - drop)))
    for y in (-15.0, 0.0, 15.0):
        s.append(screw(12).translate((g.FRONT_HOLES_X, y, -4.0 - drop)))
    for y in g.FRONT_HOLES_Y:
        n.append(nut().translate((g.FRONT_HOLES_X, y, g.PLATE_T + nut_lift)))
    return [(union(s), STEEL), (union(n), SILVER)]


def shell_screws(drop=0.0):
    return [(union([screw(10).translate((x, y, -drop)) for x, y in g.COLUMNS]), STEEL)]


def wires_up():
    """Motor + battery wires above the plate running to the L298N terminals (simplified)."""
    out = []
    cx = g.L298_C[0]
    for sy in (1, -1):
        for dy, col in ((-1.5, WIRE_BLACK), (1.5, WIRE_RED)):
            pts = [(0.0, sy * 36 + dy * 0.4, 8.0), (8.0, sy * 33 + dy * 0.4, 14.0),
                   (cx - 2.0, sy * 26.0 + dy, 17.0), (cx - 1.0 + dy, sy * 18.5, Z_PCB + 6.0)]
            out.append((tube(pts, 0.8), col))
    return out


# ---- the whole robot ---------------------------------------------------------------------------
ORANGE = (255, 120, 20)
PLATE_GREY = (60, 66, 78)
TYRE = (38, 40, 44)
RIM_YELLOW = (245, 200, 40)


def painted(part, kind, colour):
    """A printed part plus its engraved branding shown as white paint (kind: plate/shell/bumper/lsb)."""
    ink = g.brand_inlays().get(kind)
    return [(part, colour)] + ([(ink, PAINT)] if ink is not None else [])


def shift(items, dx=0.0, dy=0.0, dz=0.0):
    return [(m.translate((dx, dy, dz)), c) for m, c in items]


def wheel_items(wheel, tire, sx, sy, out=0.0):
    return [(g.place_wheel(wheel, sx, sy).translate((0, sy * out, 0)),
             RIM_YELLOW if g.WHEEL_STYLE == "stock" else SILVER),
            (g.place_wheel(tire, sx, sy).translate((0, sy * out, 0)), TYRE)]


def chassis_items(plate, bumper, lsb, line=True):
    """Plate with motors, battery, boards, HC-05, bumper and line sensors (no shell, no wheels)."""
    it = painted(plate, "plate", PLATE_GREY) + painted(bumper, "bumper", PLATE_GREY)
    for sx in (1, -1):
        for sy in (1, -1):
            it += tt_motor(sx, sy) + motor_screws(sx, sy)
    it += battery_pack() + straps() + board_spacers() + arduino_uno() + l298n() + hc05()
    it += board_screws() + wires_up()
    if line:
        it += painted(lsb, "lsb", PLATE_GREY) + line_sensors()
    it += front_screws()
    return it


def shell_items(shell):
    return painted(shell, "shell", ORANGE) + sr04() + switch_and_leds()


def full_robot(plate, shell, bumper, lsb, wheel, tire, shell_on=True, ground=True):
    it = chassis_items(plate, bumper, lsb)
    if shell_on:
        it += shell_items(shell)
    else:
        it += sr04()
    for sx in (1, -1):
        for sy in (1, -1):
            it += wheel_items(wheel, tire, sx, sy)
    if ground:
        it = shift(it, dz=-(g.SHAFT_Z - g.ROLL_R))
    return it
