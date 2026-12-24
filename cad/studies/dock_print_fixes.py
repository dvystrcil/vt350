# SPDX-License-Identifier: GPL-3.0-or-later
# The tests of the proposed docks (cad/parts/dock_plates_fc.py builds them as editable histories), run the same way on MadMax's
# own plate, today's lite-91 parts and the proposal.
#   python3 cad/studies/dock_print_fixes.py [slot1 ...]     needs numpy trimesh shapely scipy manifold3d networkx mapbox_earcut
# Reads the meshes and index of cad/studies/dock_extract_fc.py and <slot>-fixed.stl; opens no lite-N model. Writes <slot>-now.stl
# beside them and cad/data/dock_print_fixes.json. Exits 1 on any failed check.
#
# "As printed" (owner 2026-12-22: the fixes didn't apply "the understanding of how the 3d printer will work with them"): the
# slicer cuts a part at the middle of each 0.2 layer and can't lay anything narrower than a line, so the pull-out test runs a
# second time on that stack of layers, and every wall on every layer is measured against whole lines.
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import manifold3d, numpy as np, trimesh
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.environ.get("DOCK_EXTRACT_OUT", os.path.expanduser("~/Documents/VT350/cache/dock-review"))
OUT = os.environ.get("DOCK_FIX_OUT", os.path.expanduser("~/Documents/VT350/prints/dock-print-fixes"))
LAYER, LINE, WALL3, WALL4 = 0.2, 0.42, 1.204, 1.611               # parts/slice/orca: classic walls 0.42 / 0.45; 4 lines side by side
ENTRY, HEX_AF, GRIP, RING_GAP, RELIEF_CUT = 6.0, 5.82, 3.1, 0.25, 0.5
SCREWS = [(y, z) for z in (469.3, 391.3) for y in (-72.936, -64.586)]      # the four pair screws left (model Y, Z)
PARTS = {"slot1": ("Part__Feature658", "L", -454.7), "slot2": ("Part__Feature3192", "L", -369.54), "slot3": ("DockPlatePair3", "R", -203.42),
         "slot4": ("Part__Feature3302", "L", -201.42), "slot5": ("Part__Feature1511", "R", -35.3)}       # mesh, side, the back's X
HOOKS = {"front-top": (-81.261, 452.3, (13.69, 13.69), (11.70, 11.70)), "rear-top": (-61.261, 452.3, (6.0, 10.16), (4.0, 8.16)),
         "rear-bottom": (-79.761, 404.55, (13.42, 13.42), (11.43, 11.43))}      # axis Y, Z; pad face above the back (L, R); the hex's lip
NEW_H = {"front-top": (13.6, 13.6), "rear-top": (6.0, 10.2), "rear-bottom": (13.4, 13.4)}      # the proposal's pads, whole layers (L, R)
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


def as_printed(m, x, y, h, z0):
    """the part round one hook as layers: each 0.2 thick, cut at its middle, less anything narrower than a line"""
    L = []
    for k in range(int(round(z0 / LAYER)), int(h / LAYER) + 2):
        p = section(m, (k + 0.5) * LAYER).intersection(box(x - 9, y - 12.5, x + 9, y + 6)).buffer(-LINE / 2.02).buffer(LINE / 2.02).simplify(0.004)
        L += [prism(g, k * LAYER, (k + 1) * LAYER + 1e-4) for g in polys(p) if g.area > 0.05]
    return join(L)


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


def walls(m, spots):
    """the thinnest wall on any layer: beside the magnets and keyslots, and anywhere in the part -> (hooks, part, where, tip).
    tip: the plate's top layer (Z 5.8 to 6.0) on its own: there the 1.0 edge chamfer has taken 0.9 off the wall beside a counterbore"""
    near, part, where, tip = 9.0, 9.0, None, 9.0
    for k in range(int(m.bounds[1][2] / LAYER)):
        z = (k + 0.5) * LAYER
        for g in polys(section(m, z)):
            hs = [i for i in g.interiors if Polygon(i).area > 0.5]
            for i in hs:
                w = min([g.exterior.distance(i)] + [i.distance(o) for o in hs if o is not i]); c = Polygon(i).centroid
                if abs(z - 5.9) < 0.05: tip = min(tip, w)
                elif w < part: part, where = w, (round(c.x, 1), round(c.y, 1), round(z, 1))
                if any(abs(c.x - x) < 1 and -7 < c.y - y < 1 for x, y, *_ in spots.values()): near = min(near, w)
    return round(near, 2), round(part, 2), where, round(tip, 2)


def grip_layers(m, x, y, lip):
    """how many printed layers press on a 6 mm magnet, and the first layer above the bed that does"""
    ks = [k for k in range(int(lip / LAYER) + 1) for g in polys(section(m, (k + 0.5) * LAYER)) for i in g.interiors
          if Polygon(i).contains(Point(x, y)) and Point(x, y).distance(i) < 2.99 and Polygon(i).area < 40]
    return len(ks)


def one(slot):
    log, err, num = [], [], {}
    say = log.append
    def check(ok, m):
        say(("ok   " if ok else "FAIL ") + m)
        if not ok: err.append(m)
    mesh, side, back = PARTS[slot]; k = 0 if side == "L" else 1; M = lambda n: local(trimesh.load(os.path.join(SRC, "stl", n + ".stl")), side, back)
    S = M(mesh); check(S.is_watertight and abs(S.bounds[0][2]) < 0.02, f"{slot}: today's part, watertight, its back on the bed ({S.volume:.0f} mm3)")
    spots = {n: (*spot(y, z, side), h[k], 1) for n, (y, z, h, _) in HOOKS.items()}; lips = {n: v[3][k] for n, v in HOOKS.items()}
    was, was_lips = spots, lips; spots = {n: (v[0], v[1], NEW_H[n][k], 1) for n, v in was.items()}; lips = {n: v[2] - 2.0 for n, v in spots.items()}
    N = trimesh.load(os.path.join(OUT, f"{slot}-fixed.stl")); N.merge_vertices(); body = N.split(only_watertight=False)
    num["volume"] = [round(S.volume), round(N.volume)]; check(N.is_watertight and len(body) == 1, f"proposal: one closed body, {S.volume:.0f} -> {N.volume:.0f} mm3")
    good = lambda r: all(v["bite_5_5_mm3"] > 1 and v["jam_mm3"] < 0.05 and v["enter_mm3"] < 0.05 and 0 <= v["stops_short_mm"] < 1.7 for v in r.values())
    say("  today:"); now = hooks(S, was, say); check(all(v["bite_5_5_mm3"] < 0.05 for v in now.values()), "today no hook holds its head: every one pulls straight out")
    say("  proposal, as drawn:"); fx = hooks(N, spots, say); check(good(fx), "as drawn: every head goes in, slides home with 0.1 to spare all round, and can't be pulled out")
    say("  proposal, as printed in 0.2 layers:"); pr = {}
    for n, v in spots.items():
        top = round(v[2] / LAYER) * LAYER; pr.update(hooks(as_printed(N, v[0], v[1], v[2], v[2] - 3.4), {n: (v[0], v[1], top, 1)}, say))
    check(good(pr), "as printed: the same, on the stack of layers")
    gl = {n: grip_layers(N, v[0], v[1], lips[n]) for n, v in spots.items()}; g0 = {n: grip_layers(S, v[0], v[1], was_lips[n]) for n, v in was.items()}
    check(all(14 <= q <= 17 for q in gl.values()), f"layers that press on the magnet: {gl} (today {g0})")
    w0, w1 = walls(S, was), walls(N, spots); check(min(w1[:2]) >= WALL4 - 0.02 and w1[3] >= WALL3, f"thinnest wall on any layer, 4 lines = {WALL4}: beside the hooks {w1[0]}, whole part {w1[1]} at {w1[2]}, the plate's chamfered top layer {w1[3]} (3 lines = {WALL3}); today {w0[0]} and {w0[1]} at {w0[2]}")
    if slot in ("slot1", "slot2", "slot5"):
        x0, x1 = sorted(spot(0, z, side)[0] for z in BAR[2:]); H = S.bounds[1][2] + 1; far = x0 if side == "L" else x1; s_ = 1 if side == "L" else -1
        fat = trimesh.creation.box(bounds=[[x0 + 0.01, BAR[0] + 0.01, -1], [x1 - 0.01, BAR[1] + RING_GAP - 0.01, H]])
        check(both(N, fat) < 0.05 < both(S, fat), f"ring: a bar {RING_GAP} thicker fits ({both(N, fat):.2f} mm3 in the way; {both(S, fat):.0f} today)")
        q = [section(m, z).buffer(0) for m in (S, N) for z in (3.0,)]; pts = [Point(far - s_ * 0.3, y) for y in (BAR[0] + 0.3, BAR[1] + RING_GAP - 0.3)]
        check(all(q[0].contains(p) for p in pts) and not any(q[1].contains(p) for p in pts), "both of the ring's inside corners are relieved past the bar's faces (solid today)")
    if slot in ("slot3", "slot4"):
        for y, z in SCREWS:
            x, y_ = spot(y, z, side); r = 1.6 if slot == "slot3" else 2.3; pin = at(trimesh.creation.cylinder(r, 30, sections=48), x, y_)
            hd = at(trimesh.creation.cylinder(2.8, 20, sections=48), x, y_, 2.85 + 10); ok = both(N, pin) < 0.01 and (slot == "slot4" or both(N, hd) < 0.01)
            check(ok, f"pair screw at Y{y:.1f} Z{z:.1f}: {'clears the plate, its head sinks flush' if slot == 'slot3' else 'on its insert hole'}")
        n = sum(1 for g in polys(section(N, 1.0)) for i in g.interiors if 8 < Polygon(i).area < 19); check(n == 4, f"pair screw holes: {n} (8 today)")
    # against everything round it: no new overlap, and the added material stays clear of the parked head
    idx = json.load(open(os.path.join(SRC, "index.json")))["parts"]; new = B.difference([N, S], engine="manifold"); worst, seen, opens, slide, heads = (99, ""), 0, 0, (99, "", 0), 0
    top = B.intersection([new, trimesh.creation.box(bounds=[[-999, -999, 6.5], [999, 999, 99]])], engine="manifold")
    for q in idx:
        f = os.path.join(SRC, "stl", q["name"] + ".stl")
        if q["name"] == mesh or "magnet" in q["label"].lower() or "slot 3+4 pair" in q["label"] or not os.path.exists(f): continue
        m = local(trimesh.load(f), side, back)
        mate = any(t in q["label"] for t in ("2020 dock bar", "Dock pair hanger", "T-nut", "M5x10 SHCS"))      # what the dock is bolted to: overlap only, and 0.3 mm3 is < 0.001 mm on its contact faces
        if (m.bounds[0] > N.bounds[1] + 3).any() or (m.bounds[1] < N.bounds[0] - 3).any() : continue
        if "Toolhead" in " ".join(map(str, q["path"])) and len(top.vertices) and m.bounds[1][2] > 6.5:      # the head leaves 6 mm toward -Y, then lifts off
            v = top.vertices[::max(1, len(top.vertices) // 120)]
            for k in range(7): d = float(trimesh.proximity.closest_point(m, v + [0, k, 0])[1].min()); slide = min(slide, (d, q["label"][:60], k))
            heads += 1
        if not m.is_volume:            # an open mesh (the right cowl, vendor parts): how near its surface comes to the new material
            opens += 1
            if len(top.vertices) and m.bounds[1][2] > 6.5: d = float(trimesh.proximity.closest_point(m, top.vertices[::max(1, len(top.vertices) // 150)])[1].min()); worst = min(worst, (d, q["label"][:60]))
            continue
        seen += 1; v = both(N, m) - both(S, m); check(v < (0.3 if mate else 0.05), f"no new overlap with {q['label'][:60]} ({v:.2f} mm3)")
        if len(top.vertices) and m.bounds[1][2] > 6.5 and not mate:
            d = mani(top).min_gap(mani(m), 5.0); worst = min(worst, (d, q["label"][:60]))
    say(f"     {seen} closed neighbours tested for overlap, {opens} open meshes for distance; the new material above the plate comes no nearer than {worst[0]:.2f} mm ({worst[1]})")
    check(worst[0] >= 1.0, f"the new material stays >= 1.0 mm from the parked head ({worst[0]:.2f})")
    check(heads > 0 and slide[0] >= 1.0, f"and as the head slides 6 mm out ({heads} head parts): {slide[0]:.2f} mm at {slide[2]} mm ({slide[1]})")
    S.export(os.path.join(OUT, f"{slot}-now.stl"))
    num.update(today=now, fixed=fx, as_printed=pr, walls_today=w0, walls_fixed=w1, grip_layers=gl, nearest_mm=round(worst[0], 2)); return slot, log, err, num


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); want = sys.argv[1:] or list(PARTS); bad = 0; data = {}
    log = open(os.path.join(REPO, "cad/data/logs/dock_print_fixes.log"), "w"); w = lambda s: (log.write(s + "\n"), print(s))
    w("MadMax's own plate (the control):"); up = upstream(w); data["upstream"] = up
    if min(v["bite_5_5_mm3"] for v in up.values()) < 0.5: bad += 1; w("FAIL the control: MadMax's keyslot holds the head")
    T = trimesh.load(os.path.join(OUT, "keyslot-test-fixed.stl")); w("the keyslot test piece:"); tp = hooks(T, {f"{i + 1} dots": (18 * i, 0, 8, 1) for i in range(4)}, w);
    if not (T.is_volume and min(v["bite_5_5_mm3"] for v in tp.values()) > 1 and max(v["jam_mm3"] for v in tp.values()) < 0.05): bad += 1; w("FAIL the test piece holds and slides")
    with ProcessPoolExecutor(5) as ex:
        for slot, lg, er, num in ex.map(one, want): w(f"== {slot}"); [w(x) for x in lg]; bad += len(er); data[slot] = num
    json.dump(data, open(os.path.join(REPO, "cad/data/dock_print_fixes.json"), "w"), indent=1)
    w("dock print fixes: " + ("OK" if not bad else f"FAILED: {bad} problems")); sys.exit(bool(bad))
