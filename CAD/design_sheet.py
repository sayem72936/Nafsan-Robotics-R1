#!/usr/bin/env python3
"""NAFSAN ROBOTICS R1 - 2D design sheet: top / side / front / rear views to scale with dimensions,
plus an inside view (shell removed) and the underside, with every part numbered.

Run:  python design_sheet.py      (needs manifold3d, numpy and Google Chrome or Edge for PNG export)
Writes Images/robot1_2D_design_sheet.svg and .png, plus each view as its own PNG.
"""
import base64
import os
import struct
import subprocess
import zlib

import robot1_generator as g

IMG = g.IMG_DIR
S = 3.2            # pixels per mm in the 2D views
M = 20             # margin around each view (px)
SHEET_W, SHEET_H = 2660, 1420
BG = (255, 255, 255)
CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def crop_png(src, dst, w, h):
    d = open(src, "rb").read()
    pos, idat = 8, b""
    while pos < len(d):
        ln, = struct.unpack(">I", d[pos:pos + 4])
        tag, body = d[pos + 4:pos + 8], d[pos + 8:pos + 8 + ln]
        if tag == b"IHDR":
            W, H, _bd, ct = struct.unpack(">IIBB", body[:10])
        elif tag == b"IDAT":
            idat += body
        pos += 12 + ln
    raw, bpp = zlib.decompress(idat), {2: 3, 6: 4}[ct]
    stride, rows, prev, i = W * bpp, [], bytearray(W * bpp), 0
    for _ in range(min(H, h)):
        f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    w = min(w, W)
    out = b"".join(b"\x00" + r[:w * bpp] for r in rows)

    def ch(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    open(dst, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, len(rows), 8, ct, 0, 0, 0))
                          + ch(b"IDAT", zlib.compress(out, 9)) + ch(b"IEND", b""))


def main():
    print("Building assembly ...")
    import hardware_models as hm
    parts = (g.chassis_plate(), g.body_shell(), g.front_bumper(), g.line_sensor_bracket(), g.wheel_rim(), g.tyre())
    full = hm.full_robot(*parts)
    inside = hm.full_robot(*parts, shell_on=False)
    bb = g.union([m for m, _ in full]).bounding_box()      # xmin ymin zmin xmax ymax zmax
    x0, y0, z0, x1, y1, z1 = bb
    L, Wd, Ht = x1 - x0, y1 - y0, z1 - z0
    lift = -(g.SHAFT_Z - g.ROLL_R)                        # assembly z -> height above the ground
    plate_bottom = lift
    print(f"Overall {L:.0f} x {Wd:.0f} x {Ht:.0f} mm")

    print("Rendering 2D views ...")
    views = {
        "top":    (full, dict(az=-90, el=89.95)),     # front to the right, left side up
        "side":   (full, dict(az=-90, el=0)),         # right-hand side, front to the right
        "front":  (full, dict(az=0, el=0)),
        "rear":   (full, dict(az=180, el=0)),
        "inside": (inside, dict(az=-90, el=89.95)),   # shell removed
        "under":  (full, dict(az=-90, el=-89.95)),    # from below, front to the right
    }
    size, cam = {}, {}
    for name, (items, v) in views.items():
        size[name] = g.render(items, os.path.join(IMG, f"robot1_2D_{name}.png"), bg=BG,
                              px_per_mm=S, margin=M, **v)[:2]
        cam[name] = dict(g.LAST_VIEW)
    iso_w, iso_h = 1080, 470
    g.render(full, os.path.join(IMG, "robot1_2D_iso.png"), az=-32, el=24, W=iso_w, Hh=iso_h, bg=BG)

    # ---------------------------------------------------------------- SVG sheet
    pos = {"top": (70, 130), "inside": (800, 130), "side": (70, 770), "under": (800, 770),
           "front": (1530, 770), "rear": (2085, 770)}
    ISO = (1530, 110)
    out = []
    e = out.append

    def t(x, y, s, size=16, anchor="middle", weight="normal", fill="#263238"):
        e(f'<text x="{x:.1f}" y="{y:.1f}" font-family="Segoe UI, Arial" font-size="{size}" '
          f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" dominant-baseline="middle">{s}</text>')

    def dim_h(xa, xb, y, label, ext_from=None):
        """Horizontal dimension between screen x positions xa, xb at height y."""
        if ext_from is not None:
            for x in (xa, xb):
                e(f'<line x1="{x:.1f}" y1="{ext_from:.1f}" x2="{x:.1f}" y2="{y + (6 if y > ext_from else -6):.1f}" '
                  f'stroke="#90a4ae" stroke-width="1" stroke-dasharray="4 3"/>')
        e(f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="#e65100" stroke-width="1.8" '
          f'marker-start="url(#a)" marker-end="url(#a)"/>')
        e(f'<rect x="{(xa + xb) / 2 - 46:.1f}" y="{y - 12:.1f}" width="92" height="24" fill="#fff"/>')
        t((xa + xb) / 2, y, label, 17, weight="bold", fill="#e65100")

    def dim_v(ya, yb, x, label, ext_from=None):
        if ext_from is not None:
            for y in (ya, yb):
                e(f'<line x1="{ext_from:.1f}" y1="{y:.1f}" x2="{x + (6 if x > ext_from else -6):.1f}" y2="{y:.1f}" '
                  f'stroke="#90a4ae" stroke-width="1" stroke-dasharray="4 3"/>')
        e(f'<line x1="{x:.1f}" y1="{ya:.1f}" x2="{x:.1f}" y2="{yb:.1f}" stroke="#e65100" stroke-width="1.8" '
          f'marker-start="url(#a)" marker-end="url(#a)"/>')
        e(f'<rect x="{x - 14:.1f}" y="{(ya + yb) / 2 - 44:.1f}" width="28" height="88" fill="#fff"/>')
        e(f'<text x="{x:.1f}" y="{(ya + yb) / 2:.1f}" font-family="Segoe UI, Arial" font-size="17" font-weight="bold" '
          f'fill="#e65100" text-anchor="middle" dominant-baseline="middle" '
          f'transform="rotate(-90 {x:.1f} {(ya + yb) / 2:.1f})">{label}</text>')

    def P(view, x, y, z):
        """Assembly point (mm, z before the ground lift) -> sheet pixel, exact for every view."""
        c = cam[view]
        p = g.np.array([x, y, z + lift])
        px, py = pos[view]
        return px + float(p @ c["r"]) * c["scale"] + c["off"][0], py + c["H"] - (float(p @ c["u"]) * c["scale"] + c["off"][1])

    # world -> screen helpers used by the dimensions (ground frame)
    def top_xy(wx, wy):
        return P("top", wx, wy, z1 - lift)

    def side_xz(wx, wz):
        return P("side", wx, 0, wz - lift)

    def front_yz(wy, wz):
        return P("front", 0, wy, wz - lift)

    e(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET_W}" height="{SHEET_H}" viewBox="0 0 {SHEET_W} {SHEET_H}">')
    e('<defs><marker id="a" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="9" markerHeight="9" '
      'orient="auto-start-reverse"><path d="M0,1 L10,5 L0,9 z" fill="#e65100"/></marker></defs>')
    e(f'<rect width="{SHEET_W}" height="{SHEET_H}" fill="#fff"/>')
    e(f'<rect x="12" y="12" width="{SHEET_W - 24}" height="{SHEET_H - 24}" fill="none" stroke="#37474f" stroke-width="2"/>')
    t(40, 54, "NAFSAN ROBOTICS  R1 — 2D Design Sheet", 36, "start", "bold", "#e65100")
    t(40, 92, "4WD Bluetooth robot · Arduino Uno · HC-05 · L298N · 4× TT motors · HC-SR04 eyes   —   "
              f"views drawn to scale (1 mm = {S} px), all dimensions in mm, numbers = parts list", 18, "start",
      "normal", "#546e7a")

    def b64(name):
        with open(os.path.join(IMG, f"robot1_2D_{name}.png"), "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode()

    # images
    for name, (px, py) in pos.items():
        w, h = size[name]
        e(f'<image href="{b64(name)}" x="{px}" y="{py}" width="{w}" height="{h}"/>')
    e(f'<image href="{b64("iso")}" x="{ISO[0]}" y="{ISO[1]}" width="{iso_w}" height="{iso_h}"/>')

    # captions
    cap = {"top": "TOP VIEW   (front ▶)", "inside": "INSIDE — BODY SHELL REMOVED   (front ▶)",
           "side": "RIGHT SIDE VIEW   (front ▶)", "under": "UNDERSIDE   (front ▶)",
           "front": "FRONT VIEW", "rear": "REAR VIEW"}
    for name, (px, py) in pos.items():
        w, h = size[name]
        gap = 22 if name in ("top", "inside", "under") else 40
        t(px + w / 2, py + h + gap, cap[name], 19, weight="bold")
    t(ISO[0] + iso_w / 2, ISO[1] + iso_h + 10, "3D VIEW", 19, weight="bold")

    # ---- TOP view dimensions
    ax, ay = top_xy(x0, y1)
    bx, by = top_xy(x1, y0)
    dim_h(ax, bx, ay - 2, f"{L:.0f}")                               # overall length (just above)
    dim_v(ay, by, ax - 30, f"{Wd:.0f}", ext_from=ax)                 # overall width
    xa, _ = top_xy(-g.AXLE_X, 0)
    xb, _ = top_xy(g.AXLE_X, 0)
    for xx in (xa, xb):
        e(f'<line x1="{xx:.1f}" y1="{ay + M:.1f}" x2="{xx:.1f}" y2="{by - M:.1f}" stroke="#1e88e5" stroke-width="1" stroke-dasharray="10 4 2 4"/>')
    _, cy = top_xy(0, 0)
    e(f'<line x1="{ax:.1f}" y1="{cy:.1f}" x2="{bx:.1f}" y2="{cy:.1f}" stroke="#1e88e5" stroke-width="1" stroke-dasharray="10 4 2 4"/>')
    t((xa + xb) / 2, ay + M + 40, f"wheelbase {2 * g.AXLE_X:.0f}", 15, weight="bold", fill="#1e88e5")
    track = 2 * (g.MOTOR_FACE_Y + g.WHEEL_GAP + g.RIM_W / 2)
    _, ty1 = top_xy(0, track / 2)
    _, ty2 = top_xy(0, -track / 2)
    dim_v(ty1, ty2, bx + 32, f"track {track:.0f}", ext_from=bx - 30)

    # ---- SIDE view dimensions
    sx0, sz1 = side_xz(x0, z1)
    sx1, sz0 = side_xz(x1, z0)
    dim_v(sz1, sz0, sx0 - 30, f"{Ht:.0f}", ext_from=sx0)             # overall height
    axf, azc = side_xz(g.AXLE_X, g.ROLL_R)
    axr, _ = side_xz(-g.AXLE_X, g.ROLL_R)
    dim_h(axr, axf, sz0 + 26, f"{2 * g.AXLE_X:.0f}", ext_from=azc)
    _, pz = side_xz(0, plate_bottom)
    dim_v(pz, sz0, sx1 + 30, f"{plate_bottom:.0f}", ext_from=sx1 - 60)
    t(sx1 + 50, (pz + sz0) / 2 - 8, "plate", 13, "start", fill="#78909c")
    t(sx1 + 50, (pz + sz0) / 2 + 9, "height", 13, "start", fill="#78909c")
    t(axf, sz1 - 14, f"wheel Ø{2 * g.ROLL_R:.0f}", 15, weight="bold", fill="#1e88e5")

    # ---- FRONT view dimensions
    fx0, fz1 = front_yz(y1, z1)
    fx1, fz0 = front_yz(y0, z0)
    dim_h(fx0, fx1, fz0 + 26, f"{Wd:.0f}", ext_from=fz0 - 10)
    shell_w = 2 * g.PLATE_Y
    sa, _ = front_yz(shell_w / 2, 0)
    sb, _ = front_yz(-shell_w / 2, 0)
    _, stop = front_yz(0, plate_bottom + g.PLATE_T + g.SHELL_H)
    dim_h(sa, sb, stop - 24, f"body {shell_w:.0f}", ext_from=stop + 30)

    # ---- numbered balloons (parts list below)
    def balloon(n, view, pt, dx, dy):
        tx, ty = P(view, *pt)
        bxx, byy = tx + dx, ty + dy
        e(f'<line x1="{tx:.1f}" y1="{ty:.1f}" x2="{bxx:.1f}" y2="{byy:.1f}" stroke="#fff" stroke-width="5"/>')
        e(f'<line x1="{tx:.1f}" y1="{ty:.1f}" x2="{bxx:.1f}" y2="{byy:.1f}" stroke="#37474f" stroke-width="1.8"/>')
        e(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="4.5" fill="#37474f" stroke="#fff" stroke-width="1.5"/>')
        e(f'<circle cx="{bxx:.1f}" cy="{byy:.1f}" r="16" fill="#fff" stroke="#e65100" stroke-width="2.6"/>')
        t(bxx, byy + 1, str(n), 17, weight="bold", fill="#e65100")

    zt = g.PLATE_T + g.SHELL_H                 # roof
    zp = hm.Z_PCB + 1.6                        # top of the boards
    ez = g.PLATE_T + g.SHELL_H - g.SHELL_WALL - 10
    yw = g.MOTOR_FACE_Y + g.WHEEL_GAP + g.RIM_W / 2
    PARTS = [
        (1, "Body shell (printed, orange)", [("top", (40, 30, zt), 40, -48)]),
        (2, "Rocker switch (roof)", [("top", (*g.SWITCH_XY, zt + 2), -62, 40)]),
        (3, "Arduino Uno R3 (USB to the rear)", [("inside", (-50, -6, zp + 1), -40, -60)]),
        (4, "L298N motor driver", [("inside", (40, 12, zp + 20), -48, -62)]),
        (5, "HC-05 Bluetooth (plate pocket)", [("inside", (6.2, -14, 4), 18, 70)]),
        (6, "HC-SR04 ultrasonic eyes", [("inside", (g.PLATE_X + 4, -g.EYE_DY, ez), 52, 62),
                                         ("top", (g.PLATE_X + 4, -g.EYE_DY, ez), 52, 62)]),
        (7, "Chassis plate (printed)", [("inside", (-78, 36, g.PLATE_T), -20, -64),
                                        ("under", (-62, 36, 0), -46, 56)]),
        (8, "Front bumper (printed)", [("inside", (95, 34, 0), 50, -40), ("under", (95, 34, -8), 50, 40)]),
        (9, "TT motor + Ø65 stock wheel ×4", [("inside", (-g.AXLE_X - 16, yw, g.SHAFT_Z + 32), 0, -64),
                                               ("under", (-35, -38.6, g.SHAFT_Z - 11), 0, -64)]),
        (10, "2 × 18650 battery holder", [("under", (-12, 6, -21), 60, -60)]),
        (11, "Velcro strap ×2", [("under", (g.STRAP_X, 18, -22.5), 60, 60)]),
        (12, "Motor bracket (part of the plate)", [("under", (g.AXLE_X - g.MOTOR_HOLE_DX + 8, -26.7, -16), 55, -66)]),
        (13, "Line-sensor bracket + 3 × TCRT5000", [("under", (98, -15, -40), 46, 62)]),
        (14, "Engraved NAFSAN ROBOTICS R1", [("top", (-19.5, 22, zt), -50, -60), ("under", (-70, 0, 0), -50, -66)]),
    ]
    for n, _name, spots in PARTS:
        for view, pt, dx, dy in spots:
            balloon(n, view, pt, dx, dy)

    # ---- parts list (under the side view)
    lx, ly = 70, 1222
    e(f'<rect x="{lx}" y="{ly - 30}" width="667" height="205" rx="8" fill="#f5f7f9" stroke="#cfd8dc" stroke-width="1.5"/>')
    t(lx + 18, ly - 10, "PARTS LIST", 16, "start", "bold", "#37474f")
    for i, (n, name, _s) in enumerate(PARTS):
        col, row = divmod(i, 7)
        cx, cyy = lx + 30 + col * 330, ly + 20 + row * 23
        e(f'<circle cx="{cx:.1f}" cy="{cyy:.1f}" r="9.5" fill="#fff" stroke="#e65100" stroke-width="1.8"/>')
        t(cx, cyy + 1, str(n), 11.5, weight="bold", fill="#e65100")
        t(cx + 18, cyy, name, 14.5, "start", "normal", "#37474f")

    # ---- notes / title block (under the 3D view)
    nx, ny = ISO[0], ISO[1] + iso_h + 40
    rows = [("Overall size", f"{L:.0f} × {Wd:.0f} × {Ht:.0f} mm (L × W × H)"),
            ("Wheelbase / track", f"{2 * g.AXLE_X:.0f} mm / {track:.0f} mm"),
            ("Wheels", g.WHEEL_DESC),
            ("Body shell", f"{2 * g.PLATE_X:.0f} × {shell_w:.0f} × {g.SHELL_H:.0f} mm, prints roof-down"),
            ("Ground clearance", f"{plate_bottom - 21:.0f} mm under battery"),
            ("Material", "PLA only")]
    e(f'<rect x="{nx}" y="{ny - 14}" width="{iso_w}" height="116" rx="8" fill="#fff8f2" '
      f'stroke="#ffcc80" stroke-width="1.5"/>')
    for i, (k, v) in enumerate(rows):
        col = 0 if i < 3 else 1
        rx = nx + 20 + col * 540
        ry = ny + 10 + (i % 3) * 31
        t(rx, ry, k, 15, "start", "bold", "#5d4037")
        t(rx + 165, ry, v, 15, "start", "normal", "#37474f")

    # ---- branding note (under the front / rear views)
    bx0, by0 = 1530, 1222
    e(f'<rect x="{bx0}" y="{by0 - 30}" width="1094" height="205" rx="8" fill="#fff8f2" stroke="#ffcc80" stroke-width="1.5"/>')
    t(bx0 + 18, by0 - 10, "BRANDING  (14)", 16, "start", "bold", "#e65100")
    notes = ["NAFSAN / ROBOTICS / — R1 — engraved 0.8 mm into the roof (reads from behind the robot).",
             "NAFSAN ROBOTICS engraved 0.6 mm along the curved bumper face.",
             "NAFSAN / ROBOTICS R1 engraved 0.6 mm under the chassis plate, behind the battery.",
             "NAFSAN R1 engraved 0.6 mm on the back of the line-sensor bracket.",
             "Shown filled with white paint: rub acrylic paint or a paint marker in, wipe the surface clean."]
    for i, s in enumerate(notes):
        t(bx0 + 22, by0 + 22 + i * 30, "•  " + s, 15.5, "start", "normal", "#37474f")
    e("</svg>")

    svg_path = os.path.join(IMG, "robot1_2D_design_sheet.svg")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("  wrote", os.path.basename(svg_path))

    # ---------------------------------------------------------------- PNG via headless browser
    exe = next((c for c in CHROME if os.path.exists(c)), None)
    if not exe:
        print("  (no Chrome/Edge found - open the SVG in a browser instead)")
        return
    html = os.path.join(IMG, "_sheet.html")
    with open(html, "w", encoding="utf-8") as f:
        f.write(f"<html><body style='margin:0'><img src='robot1_2D_design_sheet.svg' "
                f"width='{SHEET_W}' height='{SHEET_H}'></body></html>")
    tmp = os.path.join(IMG, "_sheet_full.png")
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--allow-file-access-from-files", f"--window-size={SHEET_W + 40},{SHEET_H + 200}",
                    f"--screenshot={tmp}", "file:///" + html.replace("\\", "/")],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    crop_png(tmp, os.path.join(IMG, "robot1_2D_design_sheet.png"), SHEET_W, SHEET_H)
    os.remove(tmp)
    os.remove(html)
    print("  wrote robot1_2D_design_sheet.png")


if __name__ == "__main__":
    main()
