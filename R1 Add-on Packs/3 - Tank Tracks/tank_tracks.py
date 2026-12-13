#!/usr/bin/env python3
"""
NAFSAN ROBOTICS R1 add-on 3 - TANK TRACKS
=========================================
Printed tracks instead of the 4 wheels. Every TT motor gets a sprocket, so all 4 motors still
drive. The links hinge on 1.75 mm filament (cut from the spool you print with): no other parts.

Printed parts (STL/):
  sprocket          x4   fits the TT motor shaft like the stock wheel (same wheel screw)
  track_link        x70  (35 per side); BED_track_links_x35 = one side on one bed

Tension: the motor mounting holes in the R1 chassis are slots. Loosen the 2 motor screws, slide
the front and rear motor apart until the track is snug (not tight), tighten.

Run:  python tank_tracks.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import addon_common as a                      # noqa: E402
from addon_common import box, cyl_z, union, g, h, np, CrossSection, Manifold   # noqa: E402

# ---------------- parameters ----------------
P = 12.0                       # link pitch
N = 14                         # sprocket teeth
LINKS = 35                     # per side
R = P / (2 * math.sin(math.pi / N))          # pitch radius (26.97)
D = (LINKS - N) * P / 2        # axle distance the track needs (126; the slots allow 118..130)
W = 26.0                       # link width
BARREL_R = 2.7
PLATE_TOP, PLATE_BOT = -4.2, -7.4            # link plate (below the pin axis = outside of the track)
CHAMFER = 2.0
KNUCKLE_GAP = 0.4
CENTRE_HALF = 6.8              # centre knuckle |y| <= 6.8 at the rear pin; outer knuckles at the front pin
PIN_TIGHT, PIN_FREE = 1.9, 2.25   # 1.75 mm filament: tight in the outer knuckles, free in the centre one
HORN = dict(x0=3.6, x1=8.4, half=1.5, top=3.0)    # guide horn, rides in the sprocket groove
R_TIP = 29.6
CLEAR = 0.3

TRACK_Y = 67.0                 # track centre line (y)
SPROCKET_OUT = TRACK_Y + 9.0   # outer face of the sprocket (y = 76)
SPROCKET_W = 18.0              # toothed part (y 58..76)
HUB_IN = 50.0                  # hub reaches to y = 50 (motor face at 48, screw heads clear)
GROOVE = (7.0, 11.0, 22.8)     # local z of the groove walls at its bottom radius, bottom radius
SCREW_SEAT = 62.5              # y of the wheel-screw head seat (M2 x 10 reaches 5 mm into the shaft)
AXLE_X = D / 2                 # each motor slides out by (D - 124) / 2 = 1 mm


# ============================ LINK ===========================================
def link_side_profile():
    """Side outline of a link (x along the track, z: + = inside), everything except the horn."""
    plate = CrossSection([[(0.3, PLATE_TOP), (P - 0.3, PLATE_TOP), (P - 0.3, PLATE_BOT + CHAMFER),
                           (P - 0.3 - CHAMFER, PLATE_BOT), (0.3 + CHAMFER, PLATE_BOT), (0.3, PLATE_BOT + CHAMFER)][::-1]])
    c_k = (CrossSection.circle(BARREL_R, 48) + CrossSection.square((2.7, 0.01)).translate((0.3, PLATE_TOP))).hull()
    o_k = (CrossSection.circle(BARREL_R, 48).translate((P, 0)) +
           CrossSection.square((2.7, 0.01)).translate((P - 3.0, PLATE_TOP))).hull()
    return plate, c_k, o_k


def track_link():
    """One link: pins at x = 0 (centre knuckle) and x = P (2 outer knuckles), plate outside (z < 0)."""
    plate, c_k, o_k = link_side_profile()

    def slab(cs, y0, y1):           # (x, z) profile extruded across y0..y1
        return g.along_y(cs.extrude(y1 - y0), y1)
    parts = [slab(plate, -W / 2, W / 2), slab(c_k, -CENTRE_HALF, CENTRE_HALF)]
    for sy in (1, -1):
        y0, y1 = sorted((sy * (CENTRE_HALF + KNUCKLE_GAP), sy * W / 2))
        parts.append(slab(o_k, y0, y1))
    horn = CrossSection([[(HORN["x0"], PLATE_TOP - 0.1), (HORN["x1"], PLATE_TOP - 0.1),
                          (HORN["x1"] - 1.0, HORN["top"]), (HORN["x0"] + 1.0, HORN["top"])]])
    parts.append(slab(horn, -HORN["half"], HORN["half"]))
    link = union(parts)
    cut = [g.cyl_y(-CENTRE_HALF - 0.1, CENTRE_HALF + 0.1, 0, 0, PIN_FREE / 2, seg=24),
           g.cyl_y(-W / 2 - 1, W / 2 + 1, P, 0, PIN_TIGHT / 2, seg=24)]
    # grip grooves across the outside
    for x in (P / 2 - 1.6, P / 2 + 1.6):
        cut.append(g.along_y(CrossSection([[(x - 0.6, PLATE_BOT - 1), (x + 0.6, PLATE_BOT - 1),
                                            (x + 0.6, PLATE_BOT + 0.8), (x - 0.6, PLATE_BOT + 0.8)]]).extrude(W + 2), W / 2 + 1))
    return link - union(cut)


# ============================ SPROCKET =======================================
def sprocket_profile():
    """2D tooth profile: the tip circle minus every link (with clearance) as it wraps the sprocket,
    including the links swinging on and off."""
    plate, c_k, o_k = link_side_profile()
    from manifold3d import JoinType
    sil = (plate + c_k + o_k).offset(CLEAR, JoinType.Round, circular_segments=32)
    cuts = []
    step = 2 * math.pi / N
    for k in range(N):
        t0, t1 = k * step, (k + 1) * step
        p0 = np.array([R * math.cos(t0), R * math.sin(t0)])
        p1 = np.array([R * math.cos(t1), R * math.sin(t1)])
        ex = (p1 - p0) / P
        ez = -(p0 + p1) / 2
        ez /= np.linalg.norm(ez)               # towards the centre = link +z

        def put(cs, piv, ang):
            # map link (x, z) to sprocket (u, v), then swing by ang about pivot piv
            m = cs.transform(np.array([[ex[0], ez[0], p0[0]], [ex[1], ez[1], p0[1]]], float))
            return m.rotate(ang).translate((0, 0)) if piv is None else \
                m.translate((-piv[0], -piv[1])).rotate(ang).translate((piv[0], piv[1]))
        for ang in (0.0, 4.0, 8.0, 12.0, 16.0, 20.0, 24.0):
            # swinging on/off: the link turns about the pin that stays engaged
            cuts.append(put(sil, p0, -ang))
            cuts.append(put(sil, p1, ang))
    cut = cuts[0]
    for c in cuts[1:]:
        cut = cut + c
    # drop the tiny edges the many swept cuts leave (keeps the STL small; 0.01 mm is far below print size)
    return (CrossSection.circle(R_TIP, 192) - cut).simplify(0.01)


def sprocket_local():
    """Sprocket, axis = z. z = 0 is the OUTER face (prints on the bed); +z goes towards the motor."""
    teeth = sprocket_profile().extrude(SPROCKET_W)
    g0, g1, gr = GROOVE
    groove = CrossSection([[(gr, g0), (45.0, g0), (45.0, g1 + 45.0 - gr), (gr, g1)]]).revolve(192)
    hub = cyl_z(0, 0, SPROCKET_W - 0.5, SPROCKET_OUT - HUB_IN, 7.5, seg=64)
    s = teeth - groove + hub
    zin = SPROCKET_OUT - HUB_IN                       # 26: inner end of the hub
    dshape = (Manifold.cylinder(8.5 + 1, g.SHAFT_D / 2, g.SHAFT_D / 2, 48) ^
              Manifold.cube((g.SHAFT_FLAT, 10, 30), True)).translate((0, 0, zin - 8.5))
    seat = SPROCKET_OUT - SCREW_SEAT                  # 13.5
    cut = [dshape, cyl_z(0, 0, -1, seat, 3.2, seg=40), cyl_z(0, 0, seat - 1, zin - 8, 1.2, seg=24)]
    for k in range(6):
        ang = math.radians(k * 60 + 30)
        cut.append(cyl_z(15.0 * math.cos(ang), 15.0 * math.sin(ang), -1, SPROCKET_W + 1, 4.0, seg=40))
    return s - union(cut)


# ============================ PLACEMENT ======================================
def place_sprocket(s, sx, sy, phase_deg=0.0):
    """Local (z = 0 outer face, z+ towards the motor) -> world, on motor (sx, sy)."""
    m = s.rotate((0, 0, phase_deg))
    # local z -> world -sy*y ; local x -> world x ; local y -> world sy*z ... keep it right-handed
    M = a.frame_matrix((sx * AXLE_X, sy * SPROCKET_OUT, g.SHAFT_Z), (1, 0, 0), (0, -sy, 0))
    return m.transform(M)


def track_path():
    """Pin positions (x, z) round one side, 12 mm apart, starting at the rear-bottom tangent."""
    zc = g.SHAFT_Z
    rear, front = np.array([-AXLE_X, zc]), np.array([AXLE_X, zc])

    def on_loop(p):        # nearest point on the stadium curve (pitch line)
        x, z = p
        if -AXLE_X <= x <= AXLE_X:
            return np.array([x, zc - R if z < zc else zc + R])
        c = front if x > 0 else rear
        d = p - c
        return c + d / np.linalg.norm(d) * R
    pts = [np.array([-AXLE_X, zc - R])]
    s = 0.0
    # walk the curve in small steps and drop a pin every P of straight-line distance
    L = 2 * (2 * AXLE_X) + 2 * math.pi * R
    t, dt = 0.0, 0.02
    def curve(t):
        t = t % L
        if t < 2 * AXLE_X:
            return np.array([-AXLE_X + t, zc - R])
        t -= 2 * AXLE_X
        if t < math.pi * R:
            ang = -math.pi / 2 + t / R
            return front + R * np.array([math.cos(ang), math.sin(ang)])
        t -= math.pi * R
        if t < 2 * AXLE_X:
            return np.array([AXLE_X - t, zc + R])
        t -= 2 * AXLE_X
        ang = math.pi / 2 + t / R
        return rear + R * np.array([math.cos(ang), math.sin(ang)])
    while len(pts) < LINKS:
        t += dt
        q = curve(t)
        if np.linalg.norm(q - pts[-1]) >= P:
            pts.append(q)
    return pts, front, rear


def track_links_world(link, sy):
    """All links of one side in their places (picture / checks)."""
    pts, front, rear = track_path()
    out = []
    for i in range(LINKS):
        p0, p1 = pts[i], pts[(i + 1) % LINKS]
        ex2 = (p1 - p0) / np.linalg.norm(p1 - p0)
        mid = (p0 + p1) / 2
        cz = g.SHAFT_Z
        cx = min(max(mid[0], -AXLE_X), AXLE_X)
        inward = np.array([cx, cz]) - mid
        ex = (ex2[0], 0.0, ex2[1])
        ez = (inward[0], 0.0, inward[1])
        # make ez exactly perpendicular to ex
        e = np.array(ez) - np.dot(ez, ex) * np.array(ex)
        M = a.frame_matrix((p0[0], sy * TRACK_Y, p0[1]), ex, e)
        out.append(link.transform(M))
    return out, pts


def sprocket_phase(pts, sx):
    """Turn a sprocket so its tooth gaps line up with the pins that sit on it."""
    c = np.array([sx * AXLE_X, g.SHAFT_Z])
    best = None
    for p in pts:
        d = p - c
        if abs(np.linalg.norm(d) - R) < 0.05:
            best = math.degrees(math.atan2(d[1], d[0]))
            break
    return best or 0.0


# ============================ CHECKS / OUTPUT ================================
def main():
    print("Tank tracks")
    print(f"  pitch radius {R:.2f} mm, axle distance {D:.0f} mm (motors slide out {(D - 124) / 2:.1f} mm each),"
          f" track {LINKS} links per side")
    link = track_link()
    spr = sprocket_local()
    ok = a.pieces("track link", link) & a.pieces("sprocket", spr)

    # links on the sprocket: no link may cut into the sprocket teeth
    print("  Checks")
    left_links, pts = track_links_world(link, 1)
    sprs = {}
    for sx in (1, -1):
        sprs[sx] = place_sprocket(spr, sx, 1, 0.0)
    # the sprocket's local x-y plane is the world x-z plane mirrored; find the phase numerically
    worst = 0.0
    for sx in (1, -1):
        best_v, best_ph = None, 0.0
        for ph in np.arange(0, 360.0 / N, 360.0 / N / 48):
            s = place_sprocket(spr, sx, 1, ph)
            sb = s.bounding_box()
            v = sum((s ^ l).volume() for l in left_links
                    if l.bounding_box()[0] < sb[3] and l.bounding_box()[3] > sb[0])
            if best_v is None or v < best_v:
                best_v, best_ph = v, ph
        sprs[sx] = (best_ph, best_v)
        worst = max(worst, best_v)
        print(f"    {'front' if sx > 0 else 'rear '} sprocket: links engage the teeth, overlap {best_v:.2f} mm3")
    ok &= worst < 1.0
    obs = a.obstacles(("plate", "shell", "lsb", "line", "motors", "electronics"))
    scr = union([m for sx in (1, -1) for sy in (1, -1) for m, c in h.motor_screws(sx, sy)])
    # the motors (and their screws) slide out in their slots to tension the tracks: move them too
    slide = AXLE_X - abs(g.AXLE_X) if hasattr(g, "AXLE_X") else AXLE_X - 62.0

    def slid(m):
        front = m ^ box(0, 500, -500, 500, -500, 500)
        return front.translate((slide, 0, 0)) + (m - box(0, 500, -500, 500, -500, 500)).translate((-slide, 0, 0))
    obs["motors"] = slid(obs["motors"])
    obs["motor screws"] = slid(scr)
    obs["front bumper"] = a.robot_parts()["bumper"]
    for sy in (1, -1):
        links_s, _ = track_links_world(link, sy)
        ok &= a.collide(f"{'left' if sy > 0 else 'right'} track", union(links_s), obs)
        for sx in (1, -1):
            ok &= a.collide(f"sprocket {'front' if sx > 0 else 'rear'} {'left' if sy > 0 else 'right'}",
                            place_sprocket(spr, sx, sy, 0.0), obs, quiet=True)   # D-hole on the shaft's flat
    gz = min(l.bounding_box()[2] for l in left_links)
    print(f"    ground {gz:.1f} (stock wheels {a.GROUND_Z:.1f}): the robot sits {a.GROUND_Z - gz:.1f} mm higher;"
          f" line sensors {(-31.0 - 9.6) - gz:.1f} mm above the floor")
    print("  ALL CHECKS PASSED" if ok else "  SOME CHECKS FAILED")

    print("  STL files")
    a.save(g.on_bed(spr), HERE, "sprocket_print_x4.stl")
    link_p = g.on_bed(link)
    a.save(link_p, HERE, "track_link_print_x70.stl")
    cols, rows = 5, 7
    bb = link_p.bounding_box()
    lw, ld = bb[3] - bb[0], bb[4] - bb[1]
    many = [link_p.translate((i * (lw + 4.0), j * (ld + 3.0), 0)) for i in range(rows) for j in range(cols)]
    bed = union(many)
    b2 = bed.bounding_box()
    bed = bed.translate((-(b2[0] + b2[3]) / 2, -(b2[1] + b2[4]) / 2, 0))
    print(f"    links bed {b2[3] - b2[0]:.0f} x {b2[4] - b2[1]:.0f} mm")
    a.save(bed, HERE, "BED_track_links_x35_print_twice.stl")
    sp4 = union([g.on_bed(spr).translate((i * 66.0, j * 66.0, 0)) for i in range(2) for j in range(2)])
    b3 = sp4.bounding_box()
    a.save(sp4.translate((-(b3[0] + b3[3]) / 2, -(b3[1] + b3[4]) / 2, 0)), HERE, "BED_sprockets_x4.stl")

    print("  Pictures")
    it = a.robot_items(wheels=False)
    for sy in (1, -1):
        links_s, _ = track_links_world(link, sy)
        it.append((union(links_s), (48, 50, 56)))
        for sx in (1, -1):
            it.append((place_sprocket(spr, sx, sy, sprs[sx][0]), a.ADDON))
    gshift = [(m.translate((0, 0, -gz)), c) for m, c in it]
    a.image(gshift, HERE, "R1_with_tank_tracks.png", az=-32, el=20)
    a.image(gshift, HERE, "R1_tracks_side.png", az=-90, el=8, W=1400, Hh=700)
    close = [(spr, a.ADDON), (link.translate((-6, 45, -1)).rotate((0, 0, 0)), (48, 50, 56))]
    a.image(close, HERE, "sprocket_and_link.png", az=-40, el=40, W=900, Hh=700)
    a.render_bed([("bed", bed)], (48, 50, 56), HERE, "bed_links.png")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
