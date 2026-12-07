#!/usr/bin/env python3
"""Draws Images/robot1_wiring_diagram.svg and .png: wiring diagram for Robot 1 with realistic-looking parts.

Every board is drawn to scale from its real layout (pins in their real places), and the wires are
drawn like jumper wires: a black Dupont plug on header pins, a bare end in screw terminals.

Run:  python wiring_diagram.py
"""
import math
import os
import subprocess
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_SVG = os.path.join(ROOT, "Images", "robot1_wiring_diagram.svg")
OUT_PNG = os.path.join(ROOT, "Images", "robot1_wiring_diagram.png")
CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]

W, H = 2100, 1610
DY = 60                       # the drawing sits below the page title
BG = "#f7f9fc"
FONT = "Segoe UI, Arial, sans-serif"
svg = []

# wire colours
BAT, V5, GND = "#d32f2f", "#fb8c00", "#263238"
COL = dict(ENA="#fdd835", ENB="#c0ca33", IN1="#43a047", IN2="#1e88e5", IN3="#8e24aa", IN4="#00acc1",
           TX="#00897b", RX="#d81b60", HEAD="#fafafa", BUZ="#6d4c41", TRIG="#3949ab", ECHO="#26a69a",
           A2="#7cb342", A3="#29b6f6", A4="#ab47bc", TAIL="#ad1457", IR="#78909c")


def e(s):
    svg.append(s)


def text(x, y, s, size=15, anchor="start", weight="normal", fill="#263238", rot=0, italic=False):
    tr = f' transform="rotate({rot:.1f} {x:.1f} {y:.1f})"' if rot else ""
    st = ' font-style="italic"' if italic else ""
    e(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size:.1f}" font-weight="{weight}"{st} '
      f'fill="{fill}" text-anchor="{anchor}" dominant-baseline="central"{tr}>{escape(s)}</text>')


def darker(c, f=0.62):
    c = c.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


# ====================================================================== parts drawn in mm
class Part:
    """A part drawn in its own mm coordinates, placed at (x, y), k px per mm, rotated rot degrees."""

    def __init__(self, x, y, k, rot=0, flip=False):
        self.x, self.y, self.k, self.rot, self.flip = x, y + DY, k, rot, flip

    def pt(self, u, v):
        if self.flip:
            u = -u
        a = math.radians(self.rot)
        u, v = u * self.k, v * self.k
        return (self.x + u * math.cos(a) - v * math.sin(a), self.y - DY + u * math.sin(a) + v * math.cos(a))

    def open(self):
        sx = -self.k if self.flip else self.k
        e(f'<g transform="translate({self.x:.2f},{self.y:.2f}) rotate({self.rot}) scale({sx},{self.k})">')

    def close(self):
        e("</g>")

    def silk(self, u, v, s, size, fill="#ffffff", anchor="middle", weight="bold", rot=0):
        """Text printed on the board (turns with the board, but never upside down)."""
        x, y = self.pt(u, v)
        r = (self.rot + rot) % 360
        if 90 < r < 270:
            r -= 180
            anchor = {"start": "end", "end": "start"}.get(anchor, anchor)
        text(x, y + DY, s, size * self.k, anchor, weight, fill, r if r <= 180 else r - 360)


def R(u, v, w, h, fill, rx=0, stroke=None, sw=0.2, extra=""):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    e(f'<rect x="{u:.3f}" y="{v:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{rx}" fill="{fill}"{s}{extra}/>')


def C(u, v, r, fill, stroke=None, sw=0.2):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    e(f'<circle cx="{u:.3f}" cy="{v:.3f}" r="{r:.3f}" fill="{fill}"{s}/>')


def Ln(u0, v0, u1, v1, col, sw=0.2, extra=""):
    e(f'<line x1="{u0:.3f}" y1="{v0:.3f}" x2="{u1:.3f}" y2="{v1:.3f}" stroke="{col}" stroke-width="{sw}"{extra}/>')


def hole(u, v, r=1.6):
    C(u, v, r + 0.7, "#cfd8dc", "#90a4ae", 0.15)
    C(u, v, r, BG)


def female_header(u0, v, n, pitch=2.54):
    R(u0 - 1.27, v - 1.27, n * pitch, 2.54, "#1b1b1b", 0.2)
    for i in range(n):
        R(u0 + i * pitch - 0.45, v - 0.45, 0.9, 0.9, "#4a4a4a")


def male_pins(points, base=True):
    for u, v in points:
        if base:
            R(u - 1.27, v - 1.27, 2.54, 2.54, "#1b1b1b", 0.2)
        R(u - 0.33, v - 0.33, 0.66, 0.66, "#ffca28", 0.05, "#b8860b", 0.08)


def screw(u, v, r=1.55):
    C(u, v, r, "url(#gSilverR)", "#616161", 0.15)
    Ln(u - r * 0.75, v - r * 0.35, u + r * 0.75, v + r * 0.35, "#424242", 0.35)


# ---------------------------------------------------------------------- Arduino Uno (top view)
UNO_TOP = dict(zip(["SCL", "SDA", "AREF", "GNDt", "D13", "D12", "D11", "D10", "D9", "D8"],
                   [18.796 + 2.54 * i for i in range(10)][::1]))
# 10-pin header: x from SCL (18.796) to D8 (41.656)
UNO_TOP = {n: 18.796 + 2.54 * i for i, n in enumerate(["SCL", "SDA", "AREF", "GNDt", "D13", "D12",
                                                         "D11", "D10", "D9", "D8"])}
UNO_TOP.update({f"D{7 - i}": 45.72 + 2.54 * i for i in range(8)})
UNO_BOT = {n: 27.94 + 2.54 * i for i, n in enumerate(["NC", "IOREF", "RESET", "3V3", "5V", "GND", "GND2", "VIN"])}
UNO_BOT.update({f"A{i}": 50.8 + 2.54 * i for i in range(6)})
UNO_USED = {"GNDt", "D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3", "D2",
            "5V", "GND", "GND2", "VIN", "A0", "A1", "A2", "A3", "A4", "A5"}


def uno(P):
    """Arduino Uno R3, USB on the left, digital header on top. Pins: P.pin[name]."""
    P.open()
    e('<path d="M0,0 H64.52 L66.04,1.52 V12.7 L68.58,15.24 V49.53 L66.04,52.07 V53.34 H0 Z" '
      'fill="url(#gUno)" stroke="#0a5c62" stroke-width="0.3"/>')
    for u, v in ((14.0, 50.8), (15.3, 2.6), (66.1, 45.7), (66.1, 17.8)):
        hole(u, v, 1.6)
    # USB-B and DC jack
    R(-6.35, 9.4, 16.25, 12.2, "url(#gSilverV)", 0.5, "#757575", 0.25)
    R(-6.35, 11.4, 2.2, 8.2, "#5f6368", 0.3)
    for i in range(4):
        Ln(0 + i * 2.2, 10.2, 0 + i * 2.2, 20.8, "#bdbdbd", 0.25)
    R(-1.9, 41.1, 14.0, 8.9, "#1f1f1f", 0.8, "#000", 0.2)
    R(-1.9, 42.6, 3.0, 5.9, "#0d0d0d", 0.3)
    C(5.0, 45.5, 1.6, "#2b2b2b")
    # reset button, regulator, caps, crystal
    R(2.4, 1.0, 6.0, 6.0, "#d6d6d6", 0.5, "#9e9e9e", 0.2)
    C(5.4, 4.0, 1.8, "#9e9e9e", "#757575", 0.2)
    R(9.0, 33.0, 5.2, 4.2, "#212121", 0.3)
    R(9.6, 31.8, 4.0, 1.4, "#9e9e9e", 0.1)
    for cu in (17.2, 23.6):
        C(cu, 45.4, 3.0, "url(#gSilverR)", "#8d8d8d", 0.2)
        Ln(cu - 1.8, 45.4, cu + 1.8, 45.4, "#8d8d8d", 0.25)
        Ln(cu, 43.6, cu, 47.2, "#8d8d8d", 0.25)
    R(26.5, 41.0, 6.0, 2.4, "url(#gSilverV)", 1.2, "#8d8d8d", 0.15)
    # USB chip, ATmega328P (DIP-28) and ICSP header
    e('<rect x="12" y="22" width="5.5" height="5.5" fill="#1d1d1d" transform="rotate(45 14.75 24.75)"/>')
    R(27.0, 30.3, 35.6, 7.2, "url(#gBlack)", 0.4)
    e('<path d="M27,32.6 A1.2,1.2 0 0 1 27,35.0" fill="#555"/>')
    for i in range(14):
        R(28.55 + i * 2.54, 29.3, 0.8, 1.0, "#cfd8dc")
        R(28.55 + i * 2.54, 37.5, 0.8, 1.0, "#cfd8dc")
    text_local(44.8, 33.9, "ATMEGA328P", 1.5, "#8a8a8a")
    R(62.3, 21.6, 5.2, 7.7, "#1b1b1b", 0.3)
    male_pins([(63.6 + c * 2.54, 22.9 + r * 2.54) for r in range(3) for c in range(2)], base=False)
    # status LEDs
    for v, c in ((12.0, "#ffb300"), (14.6, "#ffb300"), (17.2, "#ffb300")):
        R(20.0, v, 1.8, 1.0, c, 0.2)
    R(63.2, 39.0, 1.8, 1.0, "#66bb6a", 0.2)
    # headers
    female_header(18.796, 2.54, 10)
    female_header(45.72, 2.54, 8)
    female_header(27.94, 50.8, 8)
    female_header(50.8, 50.8, 6)
    P.close()
    # silk text
    P.silk(43.0, 21.0, "UNO", 6.0, "#ffffff", "middle", "bold")
    P.silk(43.0, 25.4, "ARDUINO", 2.0, "#d9f2f3", "middle", "bold")
    P.silk(22.4, 12.5, "L", 1.2, "#ffffff", "start")
    P.silk(22.4, 15.1, "TX", 1.2, "#ffffff", "start")
    P.silk(22.4, 17.7, "RX", 1.2, "#ffffff", "start")
    P.silk(65.4, 39.5, "ON", 1.2, "#ffffff", "start")
    P.silk(56.0, 11.6, "DIGITAL (PWM ~)", 1.4, "#d9f2f3")
    P.silk(37.0, 41.6, "POWER", 1.4, "#d9f2f3")
    P.silk(57.2, 41.6, "ANALOG IN", 1.4, "#d9f2f3")
    names = {"GNDt": "GND", "D11": "~11", "D10": "~10", "D9": "~9", "D6": "~6", "D5": "~5", "D3": "~3",
             "D1": "TX 1", "D0": "RX 0"}
    for n, u in UNO_TOP.items():
        lab = names.get(n, n[1:] if n.startswith("D") else n)
        P.silk(u, 4.4, lab, 1.55, "#ffeb3b" if n in UNO_USED else "#ffffff", "end",
               "bold" if n in UNO_USED else "normal", -90)
    for n, u in UNO_BOT.items():
        lab = {"NC": "", "GND2": "GND", "3V3": "3.3V"}.get(n, n)
        P.silk(u, 49.0, lab, 1.55, "#ffeb3b" if n in UNO_USED else "#ffffff", "start",
               "bold" if n in UNO_USED else "normal", -90)
    P.pin = {n: P.pt(u, 2.54) for n, u in UNO_TOP.items()}
    P.pin.update({n: P.pt(u, 50.8) for n, u in UNO_BOT.items()})


def text_local(u, v, s, size, fill, anchor="middle", weight="bold"):
    e(f'<text x="{u}" y="{v}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
      f'text-anchor="{anchor}" dominant-baseline="central">{escape(s)}</text>')


# ---------------------------------------------------------------------- L298N motor driver module
def l298n(P):
    P.open()
    R(0, 0, 43, 43, "url(#gRed)", 1.5, "#7f0000", 0.3)
    for u, v in ((3, 3), (40, 3), (3, 40), (40, 40)):
        hole(u, v, 1.5)
    # heatsink + L298N chip
    R(10, -3, 23, 15.5, "url(#gBlack)", 0.4, "#000", 0.2)
    for i in range(13):
        Ln(10.9 + i * 1.77, -3, 10.9 + i * 1.77, 9.3, "#000", 0.5, ' stroke-opacity="0.7"')
    R(10, 9.3, 23, 3.2, "#2e2e2e", 0.3)
    C(21.5, 10.9, 1.0, "url(#gSilverR)")
    R(11, 12.5, 21, 3.6, "#151515", 0.3)
    for i in range(15):
        Ln(12.1 + i * 1.34, 16.1, 12.1 + i * 1.34, 18.2 + (i % 2) * 1.2, "#cfd8dc", 0.45)
    # diodes, regulator, capacitors, LED
    for i in range(4):
        R(12.5 + i * 4.6, 21.6, 3.2, 1.5, "#1a1a1a", 0.2)
        R(14.9 + i * 4.6, 21.6, 0.4, 1.5, "#bdbdbd")
        R(12.5 + i * 4.6, 24.0, 3.2, 1.5, "#1a1a1a", 0.2)
        R(14.9 + i * 4.6, 24.0, 0.4, 1.5, "#bdbdbd")
    R(12.8, 27.0, 5.4, 4.0, "#1d1d1d", 0.3)
    R(13.4, 26.0, 4.2, 1.2, "#9e9e9e", 0.2)
    for cu in (25.2, 32.4):
        C(cu, 29.6, 3.1, "#1f3a5f", "#0d1b2a", 0.2)
        C(cu, 29.6, 2.3, "#2f4f7f")
        Ln(cu - 1.5, 29.6, cu + 1.5, 29.6, "#9fb3c8", 0.25)
        Ln(cu, 28.1, cu, 31.1, "#9fb3c8", 0.25)
    C(38.8, 23.0, 0.8, "#ff5252", "#b71c1c", 0.15)
    # motor screw terminals (OUT1/OUT2 left, OUT3/OUT4 right)
    for u0 in (-1, 36):
        R(u0, 12.6, 8, 10.6, "url(#gTerm)", 0.6, "#0d47a1", 0.25)
        uc = u0 + 4.2
        screw(uc, 15.4)
        screw(uc, 20.4)
        we = u0 if u0 < 0 else u0 + 8 - 1.2
        R(we, 14.3, 1.2, 2.2, "#0b2f6b")
        R(we, 19.3, 1.2, 2.2, "#0b2f6b")
    # power terminal 12V / GND / 5V
    R(2.2, 34.4, 15.8, 10.1, "url(#gTerm)", 0.6, "#0d47a1", 0.25)
    for i in range(3):
        screw(5.5 + i * 5, 38.4)
        R(5.5 + i * 5 - 1.1, 43.3, 2.2, 1.2, "#0b2f6b")
    # 5V-EN jumper (ON)
    male_pins([(5.2, 29.2), (7.74, 29.2)])
    R(3.7, 28.0, 5.6, 2.4, "#111", 0.4)
    # logic header: ENA IN1 IN2 IN3 IN4 ENB, with the ENA/ENB jumper pins above (jumpers removed)
    R(20.23, 38.23, 15.24, 2.54, "#1b1b1b", 0.2)
    male_pins([(21.5 + 2.54 * i, 39.5) for i in range(6)], base=False)
    male_pins([(21.5, 36.96), (34.2, 36.96)])
    P.close()
    P.silk(8.2, 15.4, "OUT1", 1.25, anchor="start")
    P.silk(8.2, 20.4, "OUT2", 1.25, anchor="start")
    P.silk(34.8, 15.4, "OUT3", 1.25, anchor="end")
    P.silk(34.8, 20.4, "OUT4", 1.25, anchor="end")
    P.silk(5.5, 33.3, "12V", 1.15)
    P.silk(10.5, 33.3, "GND", 1.15)
    P.silk(15.5, 33.3, "5V", 1.15)
    P.silk(6.5, 26.5, "5V-EN", 1.0)
    for i, n in enumerate(["ENA", "IN1", "IN2", "IN3", "IN4", "ENB"]):
        P.silk(21.5 + 2.54 * i, 34.9, n, 1.05)
    P.silk(21.5, 14.3, "L298N", 1.5, "#bdbdbd")
    P.pin = {"OUT1": P.pt(-1, 15.4), "OUT2": P.pt(-1, 20.4), "OUT3": P.pt(44, 15.4), "OUT4": P.pt(44, 20.4),
             "12V": P.pt(5.5, 44.5), "GND": P.pt(10.5, 44.5), "5V": P.pt(15.5, 44.5)}
    P.pin.update({n: P.pt(21.5 + 2.54 * i, 39.5) for i, n in enumerate(["ENA", "IN1", "IN2", "IN3", "IN4", "ENB"])})


# ---------------------------------------------------------------------- TT gear motor (side view)
def tt_motor(P):
    P.open()
    R(0, 0, 37, 22.5, "url(#gYellow)", 2.2, "#b8860b", 0.3)
    R(0, 10.6, 37, 1.3, "#e0a800", 0, None)
    C(11.3, 11.25, 4.2, "#ffd54f", "#c49000", 0.25)
    C(11.3, 11.25, 2.8, "#fafafa", "#9e9e9e", 0.2)
    R(9.9, 9.0, 2.8, 4.5, "#e0e0e0")
    for u, v in ((29.5, 3.6), (29.5, 18.9), (3.0, 3.0)):
        C(u, v, 1.6, "#5d4a00")
    R(37, 2.25, 22, 18, "url(#gSilverV)", 1.0, "#757575", 0.25)
    for i in range(3):
        Ln(40 + i * 6, 2.4, 40 + i * 6, 20.1, "#9e9e9e", 0.2)
    R(59, 3.3, 3.2, 15.9, "#2b2b2b", 0.8)
    R(62, 4.0, 2.6, 2.4, "#c77d3a", 0.3)
    R(62, 16.1, 2.6, 2.4, "#c77d3a", 0.3)
    P.close()
    P.pin = {"+": P.pt(64.6, 5.2), "-": P.pt(64.6, 17.3)}


# ---------------------------------------------------------------------- HC-05 on its breakout board
HC05_PINS = ["STATE", "RXD", "TXD", "GND", "VCC", "EN"]


def hc05(P):
    P.open()
    R(0, 0, 37, 16, "url(#gPcbBlue)", 0.6, "#0d3c78", 0.25)
    R(-2.6, 0.4, 2.6, 15.2, "#1b1b1b", 0.3)
    for i in range(6):
        v = 1.65 + 2.54 * i
        R(-6.2, v - 0.33, 3.6, 0.66, "#ffca28", 0.1, "#b8860b", 0.08)
    R(9.2, 1.4, 27.4, 13.2, "#0f4c81", 0.3, "#0a3358", 0.2)
    for i in range(16):
        R(10.0 + i * 1.6, 1.4, 0.8, 0.9, "#d4a017")
        R(10.0 + i * 1.6, 13.7, 0.8, 0.9, "#d4a017")
    e('<path d="M30.5,4 h5 v1.3 h-5 v1.3 h5 v1.3 h-5 v1.3 h5 v1.3 h-5 v1.3 h5" fill="none" '
      'stroke="#d4a017" stroke-width="0.45"/>')
    R(13.5, 4.8, 6.4, 6.4, "#1d1d1d", 0.3)
    R(22.0, 5.8, 4.4, 4.4, "#1d1d1d", 0.3)
    R(4.5, 6.4, 2.6, 3.2, "#1d1d1d", 0.2)
    C(5.6, 2.8, 0.75, "#ff5252", "#b71c1c", 0.12)
    R(4.0, 11.8, 3.2, 3.2, "#cfd8dc", 0.3)
    C(5.6, 13.4, 0.9, "#757575")
    P.close()
    for i, n in enumerate(HC05_PINS):
        P.silk(0.8, 1.65 + 2.54 * i, n, 1.25, anchor="start")
    P.silk(23.5, 12.4, "HC-05", 1.6)
    P.pin = {n: P.pt(-6.2, 1.65 + 2.54 * i) for i, n in enumerate(HC05_PINS)}


# ---------------------------------------------------------------------- HC-SR04 ultrasonic sensor
def sr04(P):
    P.open()
    R(0, 0, 45, 20, "url(#gPcbBlue)", 0.6, "#0d3c78", 0.25)
    for u in (10.5, 34.5):
        C(u, 10, 8.0, "url(#gSilverR)", "#6d6d6d", 0.3)
        C(u, 10, 6.4, "#2f2f2f")
        C(u, 10, 6.4, "url(#mesh)")
    R(19.0, 1.0, 7.0, 2.8, "url(#gSilverV)", 1.4, "#8d8d8d", 0.15)
    R(17.42, 18.73, 10.16, 2.54, "#1b1b1b", 0.2)
    for i in range(4):
        R(18.69 + 2.54 * i - 0.33, 20.5, 0.66, 4.0, "#ffca28", 0.1, "#b8860b", 0.08)
    P.close()
    for i, n in enumerate(["VCC", "TRIG", "ECHO", "GND"]):
        P.silk(18.69 + 2.54 * i, 18.0, n, 1.45, anchor="start", rot=-90)
    P.silk(22.5, 7.4, "HC-SR04", 1.6)
    P.silk(2.4, 18.2, "T", 1.3)
    P.silk(42.6, 18.2, "R", 1.3)
    P.pin = {n: P.pt(18.69 + 2.54 * i, 24.5) for i, n in enumerate(["VCC", "TRIG", "ECHO", "GND"])}


# ---------------------------------------------------------------------- TCRT5000 line sensor module
def tcrt(P):
    P.open()
    R(0, 0, 32, 14, "url(#gPcbBlue)", 0.6, "#0d3c78", 0.25)
    R(0.6, 2.0, 6.4, 10.0, "#151515", 0.6)
    C(3.8, 4.6, 1.9, "#4fc3f7", "#0277bd", 0.2)
    C(3.8, 9.4, 1.9, "#1a1a1a", "#555", 0.2)
    R(9.0, 3.6, 5.2, 5.2, "#1e88e5", 0.4, "#0d47a1", 0.2)
    C(11.6, 6.2, 1.6, "#d4a017", "#8d6e00", 0.15)
    Ln(10.6, 6.2, 12.6, 6.2, "#6d5400", 0.3)
    Ln(11.6, 5.2, 11.6, 7.2, "#6d5400", 0.3)
    R(16.2, 3.4, 5.0, 6.0, "#1d1d1d", 0.2)
    for i in range(4):
        R(16.6 + i * 1.2, 2.6, 0.5, 0.8, "#bdbdbd")
        R(16.6 + i * 1.2, 9.4, 0.5, 0.8, "#bdbdbd")
    R(23.4, 2.4, 1.6, 1.0, "#ff5252", 0.2)
    R(23.4, 10.6, 1.6, 1.0, "#69f0ae", 0.2)
    R(29.8, 3.2, 2.5, 7.6, "#1b1b1b", 0.2)
    for v in (4.46, 7.0, 9.54):
        R(32.3, v - 0.33, 3.7, 0.66, "#ffca28", 0.1, "#b8860b", 0.08)
    P.close()
    for v, n in ((4.46, "VCC"), (7.0, "GND"), (9.54, "OUT")):
        P.silk(29.2, v, n, 1.5, anchor="end")
    P.pin = {"VCC": P.pt(36, 4.46), "GND": P.pt(36, 7.0), "OUT": P.pt(36, 9.54)}


# ---------------------------------------------------------------------- IR receiver module (KY-022 / VS1838B)
IR_PINS = ["GND", "VCC", "OUT"]


def ir_rx(P):
    """Small IR receiver board seen from above, 3 pins pointing up (-v)."""
    P.open()
    R(0, 0, 15, 16, "url(#gPcbBlue)", 0.6, "#0d3c78", 0.25)
    R(2.46, 0, 10.16, 2.54, "#1b1b1b", 0.2)
    for i in range(3):
        R(5.0 + 2.54 * i - 0.33, -3.6, 0.66, 3.8, "#ffca28", 0.1, "#b8860b", 0.08)
    R(4.3, 9.0, 6.4, 6.2, "#1d1d1d", 0.6)                  # receiver body
    C(7.5, 12.1, 2.3, "#3a3a3a", "#111", 0.2)              # its dome
    C(12.8, 9.6, 0.7, "#ff5252", "#b71c1c", 0.12)          # LED
    R(1.0, 9.2, 2.0, 1.0, "#263238")                       # resistor
    P.close()
    for i, n in enumerate(IR_PINS):
        P.silk(5.0 + 2.54 * i, 3.2, n, 1.25, anchor="start", rot=90)
    P.pin = {n: P.pt(5.0 + 2.54 * i, -3.6) for i, n in enumerate(IR_PINS)}


# ---------------------------------------------------------------------- 2x 18650 holder
def battery(P):
    P.open()
    R(0, 0, 77, 41, "url(#gHolder)", 2.0, "#000", 0.3)
    for v0, grad, plus_left in ((2.2, "url(#gCellA)", False), (21.2, "url(#gCellB)", True)):
        R(3, v0, 71, 17.6, "#101010", 1.5)
        R(5.5, v0 + 0.9, 65, 15.8, grad, 2.0)
        pu = 5.5 if plus_left else 70.5
        R(pu - (1.6 if not plus_left else 0) - (0 if not plus_left else 1.6), v0 + 5.3, 1.6, 7.0, "#d6d6d6", 0.5)
        sp = 72 if plus_left else 4.4
        for k in range(5):
            Ln(sp - 1, v0 + 3 + k * 2.6, sp + 1, v0 + 4.3 + k * 2.6, "#bdbdbd", 0.5)
    P.close()
    P.silk(38, 10.6, "18650  3.7 V   +", 2.4, "#e3f2fd")
    P.silk(38, 29.6, "+   18650  3.7 V", 2.4, "#e8f5e9")


def rocker(xc, yc):
    """Rocker switch seen from above, tabs at top and bottom. Returns (top tab, bottom tab)."""
    yc += DY
    e(f'<rect x="{xc - 26}" y="{yc - 37}" width="52" height="74" rx="6" fill="url(#gBlack)" stroke="#000"/>')
    e(f'<rect x="{xc - 19}" y="{yc - 30}" width="38" height="60" rx="4" fill="#2a2a2a"/>')
    e(f'<rect x="{xc - 16}" y="{yc - 27}" width="32" height="28" rx="3" fill="#3d3d3d"/>')
    e(f'<rect x="{xc - 16}" y="{yc + 1}" width="32" height="26" rx="3" fill="#1c1c1c"/>')
    e(f'<line x1="{xc}" y1="{yc - 20}" x2="{xc}" y2="{yc - 8}" stroke="#eee" stroke-width="3"/>')
    e(f'<circle cx="{xc}" cy="{yc + 14}" r="6" fill="none" stroke="#bbb" stroke-width="2.5"/>')
    for s in (-1, 1):
        e(f'<rect x="{xc - 4}" y="{yc + s * 37 - (12 if s < 0 else 0)}" width="8" height="12" fill="url(#gSilverV)" '
          f'stroke="#777" stroke-width="0.8"/>')
    return (xc, yc - 49 - DY), (xc, yc + 49 - DY)


def led(x, y, color, mirror=False):
    """5 mm LED, dome up, legs down. Anode leg bends outwards. Returns (anode end, cathode end)."""
    y += DY
    glow = "url(#gLedW)" if color == "white" else "url(#gLedR)"
    s = -1 if mirror else 1
    a_x, c_x = x - 6 * s, x + 6 * s
    e(f'<path d="M{a_x},{y + 40} V{y + 62} L{a_x - 14 * s},{y + 74} V{y + 84}" fill="none" stroke="#9e9e9e" '
      f'stroke-width="2.6" stroke-linejoin="round"/>')
    e(f'<path d="M{c_x},{y + 40} V{y + 78}" fill="none" stroke="#9e9e9e" stroke-width="2.6"/>')
    e(f'<path d="M{x - 15},{y + 40} V{y + 15} A15,15 0 0 1 {x + 15},{y + 15} V{y + 40} Z" fill="{glow}" '
      f'stroke="{"#b0bec5" if color == "white" else "#8e0000"}" stroke-width="1.2"/>')
    e(f'<rect x="{x - 18}" y="{y + 36}" width="36" height="6" rx="2" fill="{glow}" '
      f'stroke="{"#b0bec5" if color == "white" else "#8e0000"}" stroke-width="1.2"/>')
    e(f'<path d="M{x - 7},{y + 8} A9,9 0 0 1 {x + 3},{y + 4}" fill="none" stroke="#fff" stroke-opacity=".8" '
      f'stroke-width="2.4" stroke-linecap="round"/>')
    return (a_x - 14 * s, y + 84 - DY), (c_x, y + 78 - DY)


def resistor(x, y, horizontal, bands):
    """Resistor body drawn on top of a wire. bands: list of colours."""
    y += DY
    L, T = 34, 12
    if horizontal:
        e(f'<rect x="{x - L / 2}" y="{y - T / 2}" width="{L}" height="{T}" rx="5" fill="url(#gRes)" stroke="#a1887f"/>')
        for i, c in enumerate(bands):
            bx = x - 10 + i * 6 + (4 if i == len(bands) - 1 else 0)
            e(f'<rect x="{bx}" y="{y - T / 2}" width="3" height="{T}" fill="{c}"/>')
    else:
        e(f'<rect x="{x - T / 2}" y="{y - L / 2}" width="{T}" height="{L}" rx="5" fill="url(#gRes)" stroke="#a1887f"/>')
        for i, c in enumerate(bands):
            by = y - 10 + i * 6 + (4 if i == len(bands) - 1 else 0)
            e(f'<rect x="{x - T / 2}" y="{by}" width="{T}" height="3" fill="{c}"/>')


BR, BK, RD, GD = "#6d4c41", "#212121", "#e53935", "#c9a227"
R1K, R2K, R220 = [BR, BK, RD, GD], [RD, BK, RD, GD], [RD, RD, BR, GD]


def buzzer(x, y):
    """Passive buzzer from above, legs out to the right. Returns (+ end, - end)."""
    y += DY
    e(f'<path d="M{x + 18},{y - 8} H{x + 36}" stroke="#9e9e9e" stroke-width="2.6"/>')
    e(f'<path d="M{x + 18},{y + 8} H{x + 36}" stroke="#9e9e9e" stroke-width="2.6"/>')
    e(f'<circle cx="{x}" cy="{y}" r="25" fill="url(#gBlack)" stroke="#000"/>')
    e(f'<circle cx="{x}" cy="{y}" r="17" fill="none" stroke="#3a3a3a" stroke-width="2"/>')
    e(f'<circle cx="{x}" cy="{y}" r="4" fill="#0a0a0a"/>')
    text(x + 10, y - 13, "+", 13, "middle", "bold", "#ddd")
    return (x + 36, y - 8 - DY), (x + 36, y + 8 - DY)


# ====================================================================== wires
def rounded(pts, r=10):
    d = f"M{pts[0][0]:.1f},{pts[0][1] + DY:.1f}"
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        l1 = math.hypot(x1 - x0, y1 - y0)
        l2 = math.hypot(x2 - x1, y2 - y1)
        rr = min(r, l1 / 2, l2 / 2)
        if rr < 0.5:
            d += f" L{x1:.1f},{y1 + DY:.1f}"
            continue
        ax, ay = x1 - (x1 - x0) / l1 * rr, y1 - (y1 - y0) / l1 * rr
        bx, by = x1 + (x2 - x1) / l2 * rr, y1 + (y2 - y1) / l2 * rr
        d += f" L{ax:.1f},{ay + DY:.1f} Q{x1:.1f},{y1 + DY:.1f} {bx:.1f},{by + DY:.1f}"
    d += f" L{pts[-1][0]:.1f},{pts[-1][1] + DY:.1f}"
    return d


def end_cap(p, q, kind):
    """Plug on the wire end p (q = next point along the wire)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy) or 1
    ang = math.degrees(math.atan2(dy, dx))
    x, y = p[0], p[1] + DY
    if kind == "dup":            # black Dupont housing sitting on the pin
        e(f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f})">'
          f'<rect x="-3" y="-5.5" width="22" height="11" rx="1.5" fill="#1c1c1c" stroke="#000" stroke-width="0.8"/>'
          f'<rect x="1" y="-3.5" width="14" height="2" fill="#3c3c3c"/></g>')
    elif kind == "bare":         # stripped end into a screw terminal
        e(f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f})">'
          f'<rect x="-4" y="-2" width="11" height="4" rx="1" fill="#d7a86e" stroke="#8d6e63" stroke-width="0.5"/></g>')
    elif kind == "solder":
        e(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="#cfd8dc" stroke="#78909c" stroke-width="1"/>')


def wire(pts, col, a=None, b=None, w=4.6, r=10):
    d = rounded(pts, r)
    edge = "#9e9e9e" if col.lower() in ("#fafafa", "#ffffff") else darker(col)
    e(f'<path d="{d}" fill="none" stroke="{BG}" stroke-width="{w + 6}" stroke-linecap="round" stroke-linejoin="round"/>')
    e(f'<path d="{d}" fill="none" stroke="{edge}" stroke-width="{w + 1.4}" stroke-linecap="round" stroke-linejoin="round"/>')
    e(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w - 0.6}" stroke-linecap="round" stroke-linejoin="round"/>')
    e(f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity="0.35" stroke-width="1.1" '
      f'transform="translate(-0.7,-0.9)" stroke-linecap="round" stroke-linejoin="round"/>')
    if a:
        end_cap(pts[0], pts[1], a)
    if b:
        end_cap(pts[-1], pts[-2], b)


def joint(x, y):
    """Wires soldered together here (cover with heat-shrink)."""
    e(f'<circle cx="{x:.1f}" cy="{y + DY:.1f}" r="6" fill="#cfd8dc" stroke="#546e7a" stroke-width="1.6"/>')


def tag(x, y, s, col, fg="#fff"):
    """Small rounded label sitting on a wire."""
    y += DY
    wd = 8 + 7.2 * len(s)
    e(f'<rect x="{x - wd / 2:.1f}" y="{y - 9}" width="{wd:.1f}" height="18" rx="9" fill="{col}" stroke="#fff" stroke-width="1.5"/>')
    text(x, y + 0.5, s, 11.5, "middle", "bold", fg)


def label(x, y, title, sub=None, anchor="middle", col="#263238"):
    text(x, y + DY, title, 17, anchor, "bold", col)
    if sub:
        text(x, y + DY + 20, sub, 13, anchor, "normal", "#546e7a")


# ====================================================================== page
DEFS = f"""<defs>
<linearGradient id="gUno" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#12a0a8"/><stop offset="1" stop-color="#007780"/></linearGradient>
<linearGradient id="gRed" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e53935"/><stop offset="1" stop-color="#b71c1c"/></linearGradient>
<linearGradient id="gPcbBlue" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1e88e5"/><stop offset="1" stop-color="#0d47a1"/></linearGradient>
<linearGradient id="gTerm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4fa3f0"/><stop offset="1" stop-color="#1565c0"/></linearGradient>
<linearGradient id="gSilverV" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fafafa"/><stop offset=".5" stop-color="#a7a7a7"/><stop offset="1" stop-color="#e2e2e2"/></linearGradient>
<radialGradient id="gSilverR" cx=".35" cy=".35" r=".8"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#8f8f8f"/></radialGradient>
<linearGradient id="gBlack" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a4a4a"/><stop offset="1" stop-color="#121212"/></linearGradient>
<linearGradient id="gHolder" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3a3a"/><stop offset="1" stop-color="#141414"/></linearGradient>
<linearGradient id="gYellow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe082"/><stop offset="1" stop-color="#f9a825"/></linearGradient>
<linearGradient id="gCellA" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#64b5f6"/><stop offset=".5" stop-color="#1976d2"/><stop offset="1" stop-color="#0d47a1"/></linearGradient>
<linearGradient id="gCellB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#81c784"/><stop offset=".5" stop-color="#388e3c"/><stop offset="1" stop-color="#1b5e20"/></linearGradient>
<linearGradient id="gRes" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3e2c0"/><stop offset="1" stop-color="#d4b483"/></linearGradient>
<radialGradient id="gLedW" cx=".4" cy=".3" r=".9"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cfe3f5"/></radialGradient>
<radialGradient id="gLedR" cx=".4" cy=".3" r=".9"><stop offset="0" stop-color="#ff8a80"/><stop offset="1" stop-color="#c62828"/></radialGradient>
<pattern id="mesh" width="1.1" height="1.1" patternUnits="userSpaceOnUse"><circle cx=".55" cy=".55" r=".32" fill="#5a5a5a"/></pattern>
</defs>"""

e(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
e(DEFS)
e(f'<rect width="{W}" height="{H}" fill="{BG}"/>')
text(40, 38, "ROBOT 1 — Wiring Diagram", 30, "start", "bold", "#e65100")
text(40, 72, "Parts drawn as they look from above, pins in their real places. Black plugs = Dupont jumper "
     "on a header pin · copper ends = bare wire in a screw terminal · grey dots = wires soldered together",
     15, "start", "normal", "#546e7a")

# ---------------------------------------------------------------------- place the parts
U = Part(700, 600, 9)
uno(U)
P = U.pin

L = Part(360, 110, 8)
l298n(L)
label(532, 52, "L298N motor driver", "ENA + ENB jumpers OFF · 5V-EN jumper ON")

motors = {}
for name, x, y, flip in (("LF", 20, 100, False), ("LR", 20, 270, False),
                         ("RF", 1044, 100, True), ("RR", 1044, 270, True)):
    m = Part(x, y, 4, flip=flip)
    tt_motor(m)
    motors[name] = m.pin
nice = {"LF": "LEFT FRONT motor", "LR": "LEFT REAR motor", "RF": "RIGHT FRONT motor", "RR": "RIGHT REAR motor"}
for name, (x, y) in (("LF", (148, 210)), ("LR", (148, 380)), ("RF", (916, 210)), ("RR", (916, 380))):
    text(x, y + DY, nice[name], 14, "middle", "bold", "#5d4037")
for k, (xm, ym) in (("LF", (0, 100)), ("LR", (0, 270)), ("RF", (0, 100)), ("RR", (0, 270))):
    pass

HC = Part(1520, 490, 8, rot=-90)
hc05(HC)
label(1665, 300, "HC-05 Bluetooth", "pair with PIN 1234", "start")

SR = Part(1470, 1382, 6, rot=180)
sr04(SR)
label(1335, 1402, "HC-SR04 (eyes)")

lines = []
for i, x in enumerate((1530, 1640, 1750)):
    s = Part(x, 1451, 6, rot=-90)
    tcrt(s)
    lines.append(s.pin)
    text(x + 42, 1468 + DY, ("LEFT", "CENTRE", "RIGHT")[i], 13, "middle", "bold", "#283593")
label(1677, 1496, "3× IR line sensors TCRT5000 (optional)")

B = Part(84, 720, 5)
battery(B)
label(276, 945, "Battery holder 2× 18650 (7.4 V)")
sw_top, sw_bot = rocker(404, 620)
text(370, 620 + DY, "roof switch", 14, "end", "bold", "#37474f")
text(370, 640 + DY, "(centre of the roof)", 12, "end", "normal", "#78909c")

bz_plus, bz_minus = buzzer(860, 572)
text(828, 572 + DY, "buzzer", 13, "end", "bold", "#37474f")

IR = Part(525, 585, 6)
ir_rx(IR)
label(545, 712, "IR receiver", "(optional)")
text(545, 752 + DY, "KY-022 / VS1838B", 13, "middle", "normal", "#546e7a")

# headlights (top right) and tail lights (bottom right)
h1a, h1c = led(1770, 100, "white")
h2a, h2c = led(1850, 100, "white", mirror=True)
label(1810, 240, "Headlights (optional)", "2 white LEDs + 220 Ω")
t1a, t1c = led(1935, 1290, "red")
t2a, t2c = led(2005, 1290, "red", mirror=True)
label(1970, 1436, "Tail lights (optional)", "2 red LEDs + 220 Ω")

# ---------------------------------------------------------------------- wires: motors -> L298N
for side, outs, xo, sgn in (("L", ("OUT1", "OUT2"), L.pin["OUT1"][0], -1), ("R", ("OUT3", "OUT4"), L.pin["OUT3"][0], 1)):
    f, r = ("LF", "LR") if side == "L" else ("RF", "RR")
    o1, o2 = L.pin[outs[0]], L.pin[outs[1]]

    def lx(d):
        return xo + sgn * d
    wire([motors[f]["+"], (lx(22), motors[f]["+"][1]), (lx(22), o1[1] - 4), (o1[0], o1[1] - 4)], BAT, "solder", "bare", 4)
    wire([motors[f]["-"], (lx(52), motors[f]["-"][1]), (lx(52), o2[1] - 4), (o2[0], o2[1] - 4)], GND, "solder", "bare", 4)
    wire([motors[r]["+"], (lx(37), motors[r]["+"][1]), (lx(37), o1[1] + 4), (o1[0], o1[1] + 4)], BAT, "solder", "bare", 4)
    wire([motors[r]["-"], (lx(12), motors[r]["-"][1]), (lx(12), o2[1] + 4), (o2[0], o2[1] + 4)], GND, "solder", "bare", 4)

# ---------------------------------------------------------------------- wires: L298N -> Uno (control)
ctrl = [("ENB", "D6", 460), ("IN4", "D10", 470), ("IN3", "D9", 480), ("IN2", "D8", 490), ("IN1", "D7", 500),
        ("ENA", "D5", 510)]
for lp, up, y in ctrl:
    a, b = L.pin[lp], P[up]
    wire([a, (a[0], y), (b[0], y), b], COL[lp], "dup", "dup")
for lp, up, y in ctrl:
    tag(P[up][0], 578, up, COL[lp], "#263238" if lp in ("ENA", "ENB", "IN4") else "#fff")

# ---------------------------------------------------------------------- battery, switch, power
wire([(404, 720), sw_bot], BAT, "solder", "solder", 5)
wire([sw_top, L.pin["12V"]], BAT, "solder", "bare", 5)
wire([(444, 720), L.pin["GND"]], GND, "solder", "bare", 5)
wire([sw_top, (30, sw_top[1]), (30, 1102), (P["VIN"][0], 1102), P["VIN"]], BAT, "solder", "dup", 5)
wire([(444, 690), (620, 690), (620, 1090), (P["GND2"][0], 1090), P["GND2"]], GND, None, "dup", 5)
joint(444, 690)
tag(214, sw_top[1], "7.4 V switched", BAT)
tag(520, 1102, "7.4 V → VIN", BAT)
tag(780, 1090, "GND", GND)

# buzzer
wire([bz_plus, (P["D12"][0], bz_plus[1]), P["D12"]], COL["BUZ"], "solder", "dup")
wire([bz_minus, (P["GNDt"][0], bz_minus[1]), P["GNDt"]], GND, "solder", "dup")

# IR receiver: 5 V from the L298N's 5V terminal, GND onto the L298N ground wire, OUT to D11
ip = IR.pin
wire([ip["VCC"], (ip["VCC"][0], 534), (L.pin["5V"][0], 534), L.pin["5V"]], V5, "dup", "bare")
tag(527, 534, "5 V", V5)
wire([ip["GND"], (ip["GND"][0], 550), (444, 550)], GND, "dup", None)
joint(444, 550)
wire([ip["OUT"], (ip["OUT"][0], 522), (P["D11"][0], 522), P["D11"]], COL["IR"], "dup", "dup")
tag(700, 522, "OUT → D11", COL["IR"])

# ---------------------------------------------------------------------- 5V / GND rails (bottom, then up the right edge)
Y5, YG = 1174, 1160
XR5, XRG = 2060, 2078
wire([P["5V"], (P["5V"][0], Y5), (XR5, Y5), (XR5, 565)], V5, "dup", None, 5)
wire([P["GND"], (P["GND"][0], YG), (XRG, YG)], GND, "dup", None, 5)
wire([(XRG, 1390), (XRG, 190)], GND, None, None, 5)
joint(XRG, YG)
for x in (1494,):
    tag(x, Y5, "5 V", V5)
    tag(x, YG, "GND", GND)
tag(XR5, 900, "5 V", V5)
tag(XRG, 760, "GND", GND)

# HC-05
hp = HC.pin
wire([(XR5, 565), (hp["VCC"][0], 565), hp["VCC"]], V5, None, "dup")
joint(XR5, 565)
wire([(XRG, 576), (hp["GND"][0], 576), hp["GND"]], GND, None, "dup")
joint(XRG, 576)
wire([P["D2"], (P["D2"][0], 586), (hp["TXD"][0], 586), hp["TXD"]], COL["TX"], "dup", "dup")
wire([P["D3"], (P["D3"][0], 572), (hp["RXD"][0], 572), hp["RXD"]], COL["RX"], "dup", "dup")
resistor(1330, 572, True, R1K)
text(1330, 552 + DY, "1 kΩ", 13, "middle", "bold", "#5d4037")
wire([(1470, 572), (1470, 640), (1690, 640), (1690, 576)], GND, None, None, 4)
joint(1470, 572)
joint(1690, 576)
resistor(1470, 612, False, R2K)
text(1484, 612 + DY, "2 kΩ", 13, "start", "bold", "#5d4037")
tag(1580, 640, "RXD divider: 5 V → 3.3 V", "#5d4037")

# headlights: D4 -> 220R -> both anodes, cathodes -> GND rail
wire([P["D4"], (P["D4"][0], 80), (1880, 80), (1880, h2a[1]), h2a], COL["HEAD"], "dup", "solder")
wire([(1740, 80), (1740, h1a[1]), h1a], COL["HEAD"], None, "solder")
joint(1740, 80)
resistor(1600, 80, True, R220)
text(1600, 60 + DY, "220 Ω", 13, "middle", "bold", "#5d4037")
wire([h1c, (h1c[0], 200), (h2c[0], 200), h2c], GND, "solder", "solder", 3.6)
wire([(1810, 200), (1810, 190), (XRG, 190)], GND, None, None, 4)
joint(1810, 200)
joint(XRG, 190 + 0)

# ---------------------------------------------------------------------- analog side: SR04, line sensors, tail lights
sp = SR.pin
lanes = {"A5": 1090, "A4": 1101, "A3": 1112, "A2": 1123, "A1": 1134, "A0": 1145}
wire([P["A0"], (P["A0"][0], lanes["A0"]), (sp["TRIG"][0], lanes["A0"]), sp["TRIG"]], COL["TRIG"], "dup", "dup")
wire([P["A1"], (P["A1"][0], lanes["A1"]), (sp["ECHO"][0], lanes["A1"]), sp["ECHO"]], COL["ECHO"], "dup", "dup")
wire([(sp["VCC"][0], Y5), sp["VCC"]], V5, None, "dup")
joint(sp["VCC"][0], Y5)
wire([(sp["GND"][0], YG), sp["GND"]], GND, None, "dup")
joint(sp["GND"][0], YG)
for pin, s in zip(("A2", "A3", "A4"), lines):
    wire([P[pin], (P[pin][0], lanes[pin]), (s["OUT"][0], lanes[pin]), s["OUT"]], COL[pin], "dup", "dup")
    wire([(s["VCC"][0], Y5), s["VCC"]], V5, None, "dup")
    joint(s["VCC"][0], Y5)
    wire([(s["GND"][0], YG), s["GND"]], GND, None, "dup")
    joint(s["GND"][0], YG)
# tail lights: A5 -> 220R -> anodes, cathodes -> GND rail
wire([P["A5"], (P["A5"][0], lanes["A5"]), (1893, lanes["A5"]), (1893, 1268), (2031, 1268), (2031, t2a[1]), t2a],
     COL["TAIL"], "dup", "solder")
wire([(1893, 1268), (1893, t1a[1]), t1a], COL["TAIL"], None, "solder")
joint(1893, 1268)
resistor(1893, 1226, False, R220)
text(1907, 1226 + DY, "220 Ω", 13, "start", "bold", "#5d4037")
wire([t1c, (t1c[0], 1390), (t2c[0], 1390), t2c], GND, "solder", "solder", 3.6)
wire([(1970, 1390), (XRG, 1390)], GND, None, None, 4)
joint(1970, 1390)
joint(XRG, 1390)

# ---------------------------------------------------------------------- notes
nx, ny = 30, 1200
e(f'<rect x="{nx}" y="{ny + DY}" width="990" height="330" rx="12" fill="#fff" stroke="#cfd8dc" stroke-width="2"/>')
text(nx + 22, ny + DY + 28, "IMPORTANT", 17, "start", "bold", "#e65100")
notes = [
    "1.  On the L298N, pull off the ENA and ENB jumpers (D5/D6 set the speed). Leave the 5V-EN jumper ON.",
    "2.  All grounds are joined: battery −, L298N GND, Arduino GND and every module GND.",
    "3.  HC-05 RXD takes only 3.3 V: always use the 1 kΩ / 2 kΩ divider from D3. TXD goes straight to D2.",
    "4.  Both motors on one side share one screw terminal pair, same way round (red to OUT1/OUT3).",
    "     A side runs backwards? Swap its two wires at the terminal, or set INVERT_LEFT / INVERT_RIGHT.",
    "5.  Grey dots: wires soldered together, covered with heat-shrink. Where wires only cross, they are",
    "     NOT connected. Orange 5 V and black GND lines are the Uno's 5V and GND pins, shared out.",
    "6.  Uno pins in yellow are the ones used. Pin labels are the ones printed on each board.",
    "7.  IR receiver: VCC to the L298N 5V terminal, GND to GND, OUT to D11. The pin order differs",
    "     between boards (S / + / −, OUT / GND / VCC ...): go by the labels on yours.",
]
for i, n in enumerate(notes):
    ind = 26 if n.startswith(" ") else 0
    text(nx + 22 + ind, ny + DY + 62 + i * 28, n.strip(), 15, "start", "normal", "#37474f")

# legend
lx, ly = 1350, 700
e(f'<rect x="{lx}" y="{ly + DY}" width="560" height="350" rx="12" fill="#fff" stroke="#cfd8dc" stroke-width="2"/>')
text(lx + 20, ly + DY + 26, "WIRE COLOURS", 16, "start", "bold", "#e65100")
leg = [(BAT, "7.4 V battery + (after the switch)"), (V5, "5 V (Uno 5V; IR: L298N 5V)"), (GND, "GND / motor −"),
       (COL["ENA"], "ENA → D5"), (COL["ENB"], "ENB → D6"), (COL["IN1"], "IN1 → D7"), (COL["IN2"], "IN2 → D8"),
       (COL["IN3"], "IN3 → D9"), (COL["IN4"], "IN4 → D10"), (COL["TX"], "HC-05 TXD → D2"),
       (COL["RX"], "HC-05 RXD ← D3 (divider)"), (COL["HEAD"], "Headlights ← D4"), (COL["BUZ"], "Buzzer ← D12"),
       (COL["TRIG"], "Trig ← A0"), (COL["ECHO"], "Echo → A1"), (COL["A2"], "Line left → A2"),
       (COL["A3"], "Line centre → A3"), (COL["A4"], "Line right → A4"), (COL["TAIL"], "Tail lights ← A5"),
       (COL["IR"], "IR receiver OUT → D11")]
for i, (c, s) in enumerate(leg):
    cx = lx + 20 + (i // 10) * 280
    cy = ly + 58 + (i % 10) * 28
    wire([(cx, cy), (cx + 36, cy)], c, None, None, 5)
    text(cx + 48, cy + DY, s, 13.5, "start", "normal", "#37474f")

# ---------------------------------------------------------------------- inset: where the switch sits on the roof
def switch_inset(bx, by, bw, bh):
    """Small top view (front up): shell outline, the Uno under the roof and the roof switch, all to scale."""
    import robot1_generator as G
    e(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="12" fill="#fff" stroke="#cfd8dc" stroke-width="2"/>')
    text(bx + 16, by + 24, "SWITCH POSITION", 16, "start", "bold", "#e65100")
    text(bx + 16, by + 44, "roof seen from above, to scale", 12.5, "start", "normal", "#78909c")
    k = 1.5
    cx, cy = bx + 100, by + 228                     # robot (0, 0) on the page; front is up

    def P(x, y):                                     # robot mm (x fwd, y left) -> page px
        return cx - y * k, cy - x * k

    def R(x0, x1, y0, y1, **a):
        (px0, py0), (px1, py1) = P(x1, y0), P(x0, y1)
        attrs = " ".join(f'{key.replace("_", "-")}="{v}"' for key, v in a.items())
        e(f'<rect x="{min(px0, px1):.1f}" y="{min(py0, py1):.1f}" width="{abs(px1 - px0):.1f}" '
          f'height="{abs(py1 - py0):.1f}" {attrs}/>')
    # shell outline at the plate, and the flat roof
    R(-G.PLATE_X, G.PLATE_X, -G.PLATE_Y, G.PLATE_Y, rx=G.PLATE_R * k, fill="#ffe0c2", stroke="#ef6c00", stroke_width=2)
    T = G.SHELL_TOP
    R(T["x0"], T["x1"], -T["y"], T["y"], rx=T["r"] * k, fill="#ffcc99", stroke="#ef6c00", stroke_width=1)
    # Uno under the roof (dashed) with its two header rows; the power pins in use in yellow
    X0, Y0 = G.UNO_X0, -G.UNO_W / 2
    R(X0, X0 + 68.6, Y0, Y0 + G.UNO_W, rx=3, fill="none", stroke="#00838f", stroke_width=1.6, stroke_dasharray="5 3")
    for bx0, bx1, byh in ((18.3, 43.7, 50.8), (44.5, 64.9, 50.8), (26.7, 47.1, 2.54), (49.5, 64.8, 2.54)):
        R(X0 + bx0, X0 + bx1, Y0 + byh - 1.27, Y0 + byh + 1.27, fill="#37474f")
    for i in (4, 5, 6, 7):                          # 5V GND GND VIN
        xp = X0 + 26.7 + 1.27 + i * 2.54
        R(xp - 1.1, xp + 1.1, Y0 + 2.54 - 1.1, Y0 + 2.54 + 1.1, fill="#fdd835")
    # the NAFSAN ROBOTICS R1 badge (reads normally from behind)
    for xb, s_, size, wt in ((3.0, "NAFSAN", 12, "900"), (-6.5, "ROBOTICS", 7.5, "bold"), (-19.5, "— R1 —", 17, "900")):
        bxp, byp = P(xb, 0)
        text(bxp, byp, s_, size, "middle", wt, "#fff8f0")
    # the switch (cut-out 19.2 x 13, long side along the robot)
    sx, sy = G.SWITCH_XY
    R(sx - 10.6, sx + 10.6, sy - 7.5, sy + 7.5, rx=2, fill="#212121", stroke="#000", stroke_width=1)
    R(sx - 8.5, sx + 8.5, sy - 5.5, sy + 5.5, rx=1.5, fill="#424242")
    # front arrow and labels on the right
    fx, fy = P(G.PLATE_X, 0)
    e(f'<path d="M{fx:.1f},{fy - 22:.1f} l-7,10 h14 z" fill="#ef6c00"/>')
    text(fx, fy - 30, "FRONT", 12, "middle", "bold", "#ef6c00")
    lx = cx + G.PLATE_Y * k + 12
    for (x, y), dy, s_, col in ((P(X0 + 40, Y0 + 2.54), -16, "Uno 5V/GND/VIN", "#8d6e00"),
                                (P(sx, sy - 7.5), 10, "roof switch", "#212121"),
                                (P(X0 + 10, Y0), 0, "Uno (under)", "#00838f")):
        e(f'<path d="M{x:.1f},{y:.1f} H{lx - 16:.1f} L{lx - 4:.1f},{y + dy:.1f}" stroke="{col}" stroke-width="1.2" '
          f'fill="none"/>')
        text(lx, y + dy, s_, 12.5, "start", "bold", col)
    notes = [f"On the centre line, {abs(sx):.0f} mm behind the",
             "middle, just behind the R1 badge.",
             "It sits between the Uno's two header",
             "rows, so its wires never press on the",
             "5V / GND / VIN plugs."]
    for i, n in enumerate(notes):
        text(bx + 16, by + bh - 92 + i * 17, n, 12.5, "start", "normal", "#37474f")


switch_inset(1192, 150, 318, 470)

e("</svg>")


def main():
    with open(OUT_SVG, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print("wrote", OUT_SVG)
    exe = next((c for c in CHROME if os.path.exists(c)), None)
    if not exe:
        print("(no Chrome/Edge found - PNG not updated)")
        return
    html = os.path.join(ROOT, "Images", "_wiring.html")
    with open(html, "w", encoding="utf-8") as f:
        f.write(f"<html><body style='margin:0'><img src='robot1_wiring_diagram.svg' width='{W}' height='{H}'></body></html>")
    tmp = os.path.join(ROOT, "Images", "_wiring_full.png")
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--allow-file-access-from-files", f"--window-size={W + 40},{H + 200}",
                    f"--screenshot={tmp}", "file:///" + html.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    from PIL import Image
    Image.open(tmp).crop((0, 0, W, H)).convert("RGB").save(OUT_PNG, optimize=True)
    os.remove(tmp)
    os.remove(html)
    print("wrote", OUT_PNG)


if __name__ == "__main__":
    main()
