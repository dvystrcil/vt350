# SPDX-License-Identifier: GPL-3.0-or-later
# A proposal, not a model change: the five docks of lite-91 with the as-printed review's fixes
# (cad/studies/dock-as-printed-review.md), and the same tests run on MadMax's plate, today's part and the fixed one.
#   python3 cad/studies/dock_print_fixes.py [slot1 ...]     needs numpy trimesh shapely scipy manifold3d networkx mapbox_earcut
# Reads the meshes and index of cad/studies/dock_extract_fc.py; opens no lite-N model. Writes <slot>-now.stl and <slot>-fixed.stl, as
# printed, to ~/Documents/VT350/prints/dock-print-fixes/, and cad/data/dock_print_fixes.json. Exits 1 on any failed check.
#
# The fixes:
#  1 keyslot: the 2 mm channel is a straight-sided slot 6.04 wide (lite-68 extruded one section of MadMax's), so nothing
#    holds the hook's dia 6 head in. New: neck +-NECK for NECK_D, then LEAN deg off
#    vertical out to +-WIDE, behind the head's own cone. Same path, entry, depth and end. The pads print face up and
#    the neck closes at 40 deg, 5 under the slicer's support threshold.
#  2 slot 3: the counterbore pairs, 0.20 mm apart, become one slot each.
#  3 magnet: the hex is 5.82 across flats (press fit) from the back up to its lip, up to 11.7 deep. It is relieved to
#    RELIEF_AF from the back until GRIP below its lip, so the magnet is pressed over GRIP only.
#  4 pads: the wall beside the hex is 0.83 to 0.96 at front-top and rear-bottom; a round boss on the hex's axis makes it BOSS_WALL.
#  5 one-piece docks: the ring fits the 20.00 bar with 0.00 to spare; RING_GAP comes off its rear leg's inside.
#  6 the slit left in the filled old rear-bottom keyslot is closed.
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import manifold3d, numpy as np, trimesh
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.environ.get("DOCK_EXTRACT_OUT", os.path.expanduser("~/Documents/VT350/cache/dock-review"))
OUT = os.environ.get("DOCK_FIX_OUT", os.path.expanduser("~/Documents/VT350/prints/dock-print-fixes"))
NECK, NECK_D, WIDE, LEAN, DEPTH, ENTRY_R, ENTRY = 2.25, 0.35, 3.25, 40.0, 2.0, 3.65, 6.0
END = {"front-top": 1.65, "rear-top": 0.65, "rear-bottom": 1.65}      # the end arc's centre, short of the hex's axis: as today
HEX_AF, RELIEF_AF, GRIP, BOSS_WALL, RING_GAP = 5.82, 6.2, 3.5, 1.6, 0.25
PARTS = {"slot1": ("Part__Feature658", "L", -454.7), "slot2": ("Part__Feature3192", "L", -369.54), "slot3": ("DockPlatePair3", "R", -203.42),
         "slot4": ("Part__Feature3302", "L", -201.42), "slot5": ("Part__Feature1511", "R", -35.3)}       # mesh, side, the back's X
HOOKS = {"front-top": (-81.261, 452.3, (13.69, 13.69), (11.70, 11.70)), "rear-top": (-61.261, 452.3, (6.0, 10.16), (4.0, 8.16)),
         "rear-bottom": (-79.761, 404.55, (13.42, 13.42), (11.43, 11.43))}      # axis Y, Z; pad face above the back (L, R); the hex's lip
BAR = (-95.53, -75.53, 479.3, 499.3)
B = trimesh.boolean
cut = lambda a, b: B.difference([a, b], engine="manifold")
join = lambda l: B.union(l, engine="manifold")
def both(a, b):
    c = B.intersection([a, b], engine="manifold"); return 0.0 if c.is_empty else float(c.volume)
def mani(m): return manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
def at(m, x=0, y=0, z=0): m = m.copy(); m.apply_translation((x, y, z)); return m
def lathe(prof): return trimesh.creation.revolve(np.array(prof), sections=96)            # [(r, z) ...] from the axis back to it
def prism(p, z0, z1): return at(trimesh.creation.extrude_polygon(p, z1 - z0), z=z0)
def section(m, z):
    s = m.section([0, 0, 1], [0, 0, z]); T = np.eye(4); T[2, 3] = -z
    return unary_union(s.to_2D(T)[0].polygons_full) if s is not None else Polygon()
def polys(p): return [g for g in getattr(p, "geoms", [p]) if not g.is_empty]


def local(m, side, back):
    """the model's mesh in the dock's print frame: Z out of the back (the bed) toward the head, Y as the model's Y, X = +-model Z"""
    s = 1 if side == "L" else -1; T = np.array([[0, 0, -s, 0], [0, 1, 0, 0], [s, 0, 0, -s * back], [0, 0, 0, 1.0]]); m = m.copy(); m.apply_transform(T); return m
def spot(y, z, side): return (-(1 if side == "L" else -1) * z, y)


def channel(END):
    """the new keyslot's cavity: pad face at Z 0, the hex's axis at 0,0, the slide along -Y"""
    d1 = NECK_D + (WIDE - NECK) / math.tan(math.radians(LEAN)); prof = [(0, -DEPTH), (WIDE, -DEPTH), (WIDE, -d1), (NECK, -NECK_D), (NECK, 0.5), (0, 0.5)]
    sec = Polygon([(-r, z) for r, z in prof[1:5]] + [(r, z) for r, z in prof[4:0:-1]]); bar = trimesh.creation.extrude_polygon(sec, ENTRY - END)
    bar.apply_transform(np.array([[1, 0, 0, 0], [0, 0, 1, -ENTRY], [0, 1, 0, 0], [0, 0, 0, 1.0]])); bar.fix_normals()
    return join([bar, at(lathe(prof), y=-END), at(lathe(prof), y=-ENTRY), at(trimesh.creation.cylinder(ENTRY_R, DEPTH + 0.5, sections=96), y=-ENTRY, z=(0.5 - DEPTH) / 2)])


def head(rim, grow=0.0):
    """the hook: an M3 countersunk head, 90 deg, under its standoff, whose end is at Z = 0"""
    k = rim - 1.5; return lathe([(0, -1.86), (rim + grow, -1.86), (rim + grow, -k), (1.5 + grow, 0), (0, 0)])


def hooks(m, spots, say):
    """{hook: numbers}: where the head stops, what it bites when pulled straight out, whether a fatter one still slides"""
    res = {}
    for n, (x, y, h, sg) in spots.items():
        q = B.intersection([m, at(trimesh.creation.box((18, 18, 9)), x, y - 3, h - 1)], engine="manifold"); q = at(q, -x, -y, -h)
        if sg != 1: q.apply_transform(trimesh.transformations.rotation_matrix(sg, [0, 0, 1]))
        touch = lambda s, dy, dz: both(at(s, 0, dy, dz), q)
        H, small, fat = head(3.0), head(2.75), head(3.0, 0.1)
        stop = next((dy / 50 for dy in range(-280, 10) if touch(H, dy / 50 + 0.02, -0.02) > 0.005), 0.2)
        bite = [max(touch(s, stop - 0.02, dz / 10) for dz in range(1, 21)) for s in (H, small)]
        jam = max(touch(fat, stop - 0.15 - k * (ENTRY + stop - 0.15) / 8, -0.03) for k in range(9)); enter = max(touch(at(trimesh.creation.cylinder(3.1, 1.9, sections=96), z=-0.95), -ENTRY, k / 4) for k in range(9))
        res[n] = dict(stops_short_mm=round(-stop, 2), bite_6_0_mm3=round(bite[0], 2), bite_5_5_mm3=round(bite[1], 2), jam_mm3=round(jam, 2), enter_mm3=round(enter, 2))
        say(f"     {n}: stops {-stop:.2f} short of the magnet's axis; pulled out it bites {bite[0]:.1f} mm3 (dia 6.0 head), {bite[1]:.1f} (dia 5.5); a head 0.1 bigger all round "
            + ("slides" if jam < 0.05 else f"jams ({jam:.1f} mm3)"))
    return res


def upstream(say):
    u = trimesh.load(os.path.join(REPO, "parts/printed/madmax/andrewmcgr/Dock Asembly.stl")); u.apply_translation(-u.bounds[0])
    u.apply_transform(np.diag([1, -1, -1, 1.0]))                 # its keyslots open at Z 0 on the bed: turned over; they slide to +X
    r = math.radians(-90); return hooks(u, {"rear-top": (6, -71, 0, r), "front-top": (26, -71, 0, r), "rear-bottom": (6, -17, 0, r)}, say)


def wall(m, spots, zlo):
    """the thinnest wall between each hex and the outside, over the heights where the pad stands alone"""
    out = {}
    for n, (x, y, h, _) in spots.items():
        if n == "rear-top": continue
        w = 9
        for z in np.arange(zlo, h - 2.3, 0.5):
            for g in polys(section(m, z)):
                hs = list(g.interiors)
                for i in hs:
                    if Polygon(i).contains(Point(x, y)): w = min([w, g.exterior.distance(i)] + [i.distance(o) for o in hs if o is not i])
        out[n] = round(float(w), 2)
    return out


def one(slot):
    log, err, num = [], [], {}
    say = log.append
    def check(ok, m):
        say(("ok   " if ok else "FAIL ") + m)
        if not ok: err.append(m)
    mesh, side, back = PARTS[slot]; k = 0 if side == "L" else 1; M = lambda n: local(trimesh.load(os.path.join(SRC, "stl", n + ".stl")), side, back)
    S = M(mesh); check(S.is_watertight and abs(S.bounds[0][2]) < 0.02, f"{slot}: today's part, watertight, its back on the bed ({S.volume:.0f} mm3)")
    spots = {n: (*spot(y, z, side), h[k], 1) for n, (y, z, h, _) in HOOKS.items()}; lips = {n: v[3][k] for n, v in HOOKS.items()}
    say("  today:"); now = hooks(S, spots, say); add, sub = [], []
    for n, (x, y, h, _) in spots.items():
        lip = lips[n]; c = Point(x, y - 3); f = [Polygon(i) for g in polys(section(S, h - 1.0)) for i in g.interiors if Polygon(i).contains(c)]
        check(len(f) == 1 and 60 < f[0].area < 100, f"{n}: today's channel found ({[round(q.area, 1) for q in f]} mm2)")
        add.append(prism(f[0].buffer(0.02), lip + 0.0, h)); sub.append(at(channel(END[n]), x, y, h))
        hx = [Polygon(i) for g in polys(section(S, lip - 0.5)) for i in g.interiors if Polygon(i).centroid.distance(Point(x, y)) < 0.3 and Polygon(i).area < 40]
        check(len(hx) == 1 and abs(2 * Point(x, y).distance(hx[0].exterior) - HEX_AF) < 0.06, f"{n}: the magnet's hex found ({[round(2 * Point(x, y).distance(q.exterior), 2) for q in hx]} across flats)")
        if n != "rear-top":
            r = HEX_AF / math.sqrt(3) + BOSS_WALL; add.append(at(lathe([(0, 0), (r - 0.5, 0), (r, 0.5), (r, h - 1), (r - 1, h), (0, h)]), x, y)); sub.append(prism(hx[0], -1, lip - 0.0))
        if lip - GRIP > 0.6: sub.append(prism(hx[0].buffer((RELIEF_AF - HEX_AF) / 2, join_style=2), -1, lip - GRIP))
        lipz = [g for g in polys(section(S, lip + 0.02))]
    if slot == "slot3":
        cb = [Polygon(i).centroid for g in polys(section(S, 4.5)) for i in g.interiors if abs(Polygon(i).area - math.pi * 2.9 ** 2) < 0.4]; n = 0
        for a in range(len(cb)):
            for b in range(a):
                if abs(cb[a].distance(cb[b]) - 6.0) < 0.05: n += 1; from shapely.geometry import LineString; sub.append(prism(LineString([cb[a], cb[b]]).buffer(2.9, cap_style=2), CB_Z(S, cb[a]), 7.0))
        check(n == 4, f"counterbore pairs joined: {n} of 4")
    if slot in ("slot1", "slot2", "slot5"):
        x0, x1 = sorted(spot(0, z, side)[0] for z in BAR[2:]); H = S.bounds[1][2] + 1
        gap = trimesh.creation.box(bounds=[[x0, BAR[1] - 0.5, -1], [x1, BAR[1] + RING_GAP, H]]); sub.append(gap)
        fat = trimesh.creation.box(bounds=[[x0 + 0.01, BAR[0] + 0.01, -1], [x1 - 0.01, BAR[1] + RING_GAP - 0.01, H]])
    N = join([S] + add)
    for c in sub: N = cut(N, c)
    slits = [Polygon(i) for g in polys(section(N, 0.5)) for i in g.interiors if Polygon(i).area < 0.6]
    if slits: N = join([N] + [prism(box(*q.buffer(0.2).bounds), 0, 2.0) for q in slits])
    N.merge_vertices(); body = N.split(only_watertight=False); num["volume"] = [round(S.volume), round(N.volume)]
    check(N.is_watertight and len(body) == 1, f"fixed: one closed body, {S.volume:.0f} -> {N.volume:.0f} mm3; slits closed: {len(slits)}")
    say("  fixed:"); fx = hooks(N, spots, say)
    check(all(v["bite_5_5_mm3"] < 0.05 for v in now.values()), "today no hook holds its head: every one pulls straight out")
    check(all(v["bite_5_5_mm3"] > 1 and v["jam_mm3"] < 0.05 and v["enter_mm3"] < 0.05 and 0 <= v["stops_short_mm"] < 1.7 for v in fx.values()), "fixed: every head goes in, slides home with 0.1 to spare all round, and can't be pulled out")
    w0, w1 = wall(S, spots, 6.6), wall(N, spots, 6.6); check(min(w1.values()) >= 1.3, f"wall beside the magnets: {w0} today, {w1} fixed")
    if slot in ("slot1", "slot2", "slot5"):
        check(both(N, fat) < 0.01 < both(S, fat), f"ring: a bar {RING_GAP} thicker fits ({both(S, fat):.0f} mm3 in the way today)")
    # against everything round it: no new overlap, and the added material stays clear of the parked head
    idx = json.load(open(os.path.join(SRC, "index.json")))["parts"]; new = B.difference([N, S], engine="manifold"); worst, seen, opens, slide, heads = (99, ""), 0, 0, (99, "", 0), 0
    top = B.intersection([new, trimesh.creation.box(bounds=[[-999, -999, 6.5], [999, 999, 99]])], engine="manifold")
    for q in idx:
        f = os.path.join(SRC, "stl", q["name"] + ".stl")
        if q["name"] == mesh or "magnet" in q["label"].lower() or not os.path.exists(f): continue
        m = local(trimesh.load(f), side, back)
        if (m.bounds[0] > N.bounds[1] + 3).any() or (m.bounds[1] < N.bounds[0] - 3).any() : continue
        if "Toolhead" in " ".join(map(str, q["path"])) and len(top.vertices) and m.bounds[1][2] > 6.5:      # the head leaves 6 mm toward -Y, then lifts off
            v = top.vertices[::max(1, len(top.vertices) // 120)]
            for k in range(7): d = float(trimesh.proximity.closest_point(m, v + [0, k, 0])[1].min()); slide = min(slide, (d, q["label"][:60], k))
            heads += 1
        if not m.is_volume:            # an open mesh (the right cowl, vendor parts): how near its surface comes to the new material
            opens += 1
            if len(top.vertices) and m.bounds[1][2] > 6.5: d = float(trimesh.proximity.closest_point(m, top.vertices[::max(1, len(top.vertices) // 150)])[1].min()); worst = min(worst, (d, q["label"][:60]))
            continue
        seen += 1; v = both(N, m) - both(S, m); check(v < 0.05, f"no new overlap with {q['label'][:60]} ({v:.2f} mm3)")
        if len(top.vertices) and m.bounds[1][2] > 6.5:
            d = mani(top).min_gap(mani(m), 5.0); worst = min(worst, (d, q["label"][:60]))
    say(f"     {seen} closed neighbours tested for overlap, {opens} open meshes for distance; the new material above the plate comes no nearer than {worst[0]:.2f} mm ({worst[1]})")
    check(worst[0] >= 1.0, f"the new material stays >= 1.0 mm from the parked head ({worst[0]:.2f})")
    check(heads > 0 and slide[0] >= 1.0, f"and as the head slides 6 mm out ({heads} head parts): {slide[0]:.2f} mm at {slide[2]} mm ({slide[1]})")
    for m, t in ((S, "now"), (N, "fixed")): m.export(os.path.join(OUT, f"{slot}-{t}.stl"))
    num.update(today=now, fixed=fx, wall_today=w0, wall_fixed=w1, nearest_mm=round(worst[0], 2)); return slot, log, err, num


def CB_Z(S, c):
    """the counterbore's floor: the lowest height at which it is still full size"""
    for z in np.arange(1.0, 6.0, 0.05):
        for g in polys(section(S, z)):
            for i in g.interiors:
                if Polygon(i).contains(c) and Polygon(i).area > 24: return float(z)


def test_piece():
    """a strip to print first: three of the new keyslots with their magnet hexes, each a little bigger (one, two, three dots)"""
    from shapely.affinity import rotate
    b = [prism(box(-9, -14, 45, 9), 0, 8)]; T = b[0]
    for i, g in enumerate((0.0, 0.1, 0.2)):
        x = 18 * i; c = channel(1.65); c.apply_scale((1 + g / WIDE, 1, 1)); T = cut(T, at(c, x, 0, 8)); f = lambda af: at_poly(af, x)
        T = cut(T, prism(f(HEX_AF + g), -1, 6)); T = cut(T, prism(f(RELIEF_AF + g), -1, 6 - GRIP))
        for k in range(i + 1): T = cut(T, prism(Point(x + 2 * k - i, 6.8).buffer(0.6), 7, 9))
    T.merge_vertices(); return T


def at_poly(af, x):
    r = af / math.sqrt(3); return Polygon([(x + r * math.sin(k * math.pi / 3), r * math.cos(k * math.pi / 3)) for k in range(6)])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); want = sys.argv[1:] or list(PARTS); bad = 0; data = {}
    log = open(os.path.join(REPO, "cad/data/logs/dock_print_fixes.log"), "w"); w = lambda s: (log.write(s + "\n"), print(s))
    w("MadMax's own plate (the control):"); up = upstream(w); data["upstream"] = up
    if min(v["bite_5_5_mm3"] for v in up.values()) < 0.5: bad += 1; w("FAIL the control: MadMax's keyslot holds the head")
    T = test_piece(); w("the keyslot test piece:"); tp = hooks(T, {f"{i + 1} dots": (18 * i, 0, 8, 1) for i in range(3)}, w); T.export(os.path.join(OUT, "keyslot-test-fixed.stl"))
    if not (T.is_volume and min(v["bite_5_5_mm3"] for v in tp.values()) > 1 and max(v["jam_mm3"] for v in tp.values()) < 0.05): bad += 1; w("FAIL the test piece holds and slides")
    with ProcessPoolExecutor(5) as ex:
        for slot, lg, er, num in ex.map(one, want): w(f"== {slot}"); [w(x) for x in lg]; bad += len(er); data[slot] = num
    json.dump(data, open(os.path.join(REPO, "cad/data/dock_print_fixes.json"), "w"), indent=1)
    w("dock print fixes: " + ("OK" if not bad else f"FAILED: {bad} problems")); sys.exit(bool(bad))
