# SPDX-License-Identifier: GPL-3.0-or-later
# Concept for vt350#333 AC3, option 7 (owner 2026-12-21): a silicone brush strip on a printed holder under each parked
# nozzle, as MadMax builds do. It seals the parked nozzle and wipes it on the way out. A study: no lite-N model changes.
#   python3 cad/studies/dock_wiper_concept.py     needs numpy trimesh shapely scipy manifold3d networkx mapbox_earcut matplotlib
# Reads the meshes and index of cad/studies/dock_extract_fc.py. Writes STLs, a render folder and the slice reports to
# ~/Documents/VT350/prints/dock-wiper-concept/ and pictures to cad/renders/dock-wiper/. Exits 1 on any failed check.
#
# Every part of a head is at or above its nozzle's tip, Z 390.90, and the gantry never moves in Z. So a holder that stays below
# that can't touch any head on any path; only the bristles reach up, BITE past the tip.
# The dock moves (cad/klipper/madmax/toolchanger.cfg): the parked nozzle goes 6 toward the door, 5 away from its dock,
# then straight back to the bed. The strip lies along that last move.
# Frame: h = out from the dock plate's back toward its head (the nozzle parks at h 45), Y and Z the model's.
import json, math, os, subprocess, sys
import manifold3d, numpy as np, trimesh
from shapely.geometry import LineString, Polygon, box
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.environ.get("DOCK_EXTRACT_OUT", os.path.expanduser("~/Documents/VT350/cache/dock-review"))
OUT = os.environ.get("WIPER_OUT", os.path.expanduser("~/Documents/VT350/prints/dock-wiper-concept")); PIC = os.path.join(REPO, "cad/renders/dock-wiper")
BACK = {1: (-454.7, 1), 2: (-369.54, 1), 3: (-203.42, -1), 4: (-201.42, 1), 5: (-35.3, -1)}       # the plate's back X, and which way h runs
MESH = {1: "Part__Feature658", 2: "Part__Feature3192", 3: "DockPlatePair3", 4: "Part__Feature3302", 5: "Part__Feature1511"}
NOZZLE = {1: "MZE001", 2: "MZE007", 3: "MZE010", 4: "MZE013", 5: "MZE004"}
TIP, COWL = 390.90, 392.8                       # nozzle tip; the next lowest part of a head (its two ducts)
BITE = 1.5                                      # bristles reach this far above the tip
ADJ = 1.0                                       # height adjustment, up and down
PLATE, FL = 6.0, 4.0                            # dock plate thickness; the holder's flange
SCR_Y, SCR_Z = (-65.26, -74.26), 385.3          # MadMax's own lower M3 pair (slots 3+4 have it; the one-piece docks lost it)
STRIP = (41.0, 54.0, -66.0, -36.0)              # the brush: h0 h1 y0 y1
Z0, FLOOR, WALLZ, FTOP = 372.0, 2.5, 382.0, 389.0
CUP = 2.0
LOG, ERR, NUM = [], [], {}
def say(s): LOG.append(s); print(s)
def check(ok, m):
    say(("ok   " if ok else "FAIL ") + m)
    if not ok: ERR.append(m)
B = trimesh.boolean
join = lambda l: B.union(l, engine="manifold")
cut = lambda a, l: B.difference([a] + l, engine="manifold")
def bx(h0, h1, y0, y1, z0, z1): return trimesh.creation.box(bounds=[[h0, y0, z0], [h1, y1, z1]])
def slab(poly, z0, z1): m = trimesh.creation.extrude_polygon(poly, z1 - z0); m.apply_translation((0, 0, z0)); return m
def mani(m): return manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
def place(m, slot):
    b, s = BACK[slot]; m = m.copy(); m.apply_transform(np.array([[s, 0, 0, b], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])); return m if s > 0 else (m.fix_normals() or m)
def slot_h(y, h0, h1, d=3.4):
    """an M3 clearance slot through the flange along h, ADJ up and down"""
    p = LineString([(y, SCR_Z - ADJ), (y, SCR_Z + ADJ)]).buffer(d / 2, 32); r, t = d / 2, math.radians(55)
    p = p.union(Polygon([(y - r * math.sin(t), SCR_Z + ADJ + r * math.cos(t)), (y + r * math.sin(t), SCR_Z + ADJ + r * math.cos(t)), (y, SCR_Z + ADJ + r / math.cos(t))])).buffer(1e-4)      # a 55 deg point: no support
    m = trimesh.creation.extrude_polygon(p, h1 - h0)
    m.apply_transform(np.array([[0, 0, 1, h0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])); m.fix_normals(); return m


def holder(under=0.0):
    """one side: the flange on the dock's head side, a floor arm, the brush's cup. `under`: floor carried back under the plate"""
    h0, h1, y0, y1 = STRIP; f = PLATE
    rnd = lambda p, r: p.buffer(-r).buffer(r, 16)
    cup = rnd(box(h0 - CUP, y0 - CUP, h1 + CUP, y1 + CUP), 3)
    arm = Polygon([(f - under, -80), (f + 14, -80), (h0 + 4, y0 - CUP), (h0 + 4, y1 + CUP - 4), (f + 14, -56), (f - under, -56)])
    parts = [slab(arm, Z0, Z0 + 4.0), slab(cup, Z0, WALLZ), bx(f, f + FL, -80, -56, Z0, FTOP)]
    g = trimesh.creation.extrude_polygon(Polygon([(f + 0.5, Z0 + 0.5), (f + 24, Z0 + 0.5), (f + 24, Z0 + 4), (f + FL, FTOP - 2), (f + 0.5, FTOP - 2)]), 3.0)      # the gusset, beside the screws
    g.apply_transform(np.array([[1, 0, 0, 0], [0, 0, 1, -59.5], [0, 1, 0, 0], [0, 0, 0, 1.0]])); g.fix_normals(); parts.append(g)
    m = join(parts); return cut(m, [bx(h0, h1, y0, y1, Z0 + FLOOR, WALLZ + 1)] + [slot_h(y, f - 1, f + FL + 1) for y in SCR_Y])


def brush():
    h0, h1, y0, y1 = STRIP; e = 0.15; m = [bx(h0 + e, h1 - e, y0 + e, y1 - e, Z0 + FLOOR, Z0 + FLOOR + 5)]
    for i, h in enumerate(np.arange(h0 + 1.4, h1 - 1, 2.0)):
        for y in np.arange(y0 + 1.4 + (i % 2), y1 - 1, 2.0): c = trimesh.creation.cylinder(0.75, TIP + BITE - Z0 - FLOOR - 4, sections=10); c.apply_translation((h, y, (TIP + BITE + Z0 + FLOOR + 4) / 2)); m.append(c)
    return join(m)


def fig(H, HB, docks, nozzle):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    f, a = plt.subplots(1, 2, figsize=(15, 6.6)); h0, h1, y0, y1 = STRIP
    def draw(ax, m, n, o, c, z=2):
        s = m.section(n, o)
        if s is None: return
        i = 1 if n[0] else 0; T = np.eye(4)[[0, 2, 1, 3]] if n[1] else np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1.0]]); k = [q for q in range(3) if n[q]][0]; T[2, 3] = -o[k]
        from shapely.ops import unary_union
        p = unary_union(s.to_2D(T)[0].polygons_full)
        for g in getattr(p, "geoms", [p]): ax.fill(*g.exterior.xy, fc=c, ec="#222", lw=0.8, zorder=z); [ax.fill(*q.xy, fc="white", ec="#222", lw=0.8, zorder=z) for q in g.interiors]
    for m, c, z in ((docks, "#c9ccd1", 2), (H, "#e2662a", 3), (HB, "#7fb3d5", 4), (nozzle, "#d8a93a", 5)): draw(a[0], m, [0, 1, 0], [0, -52.6, 0], c, z)
    draw(a[0], docks, [0, 1, 0], [0, -65.26, 0], "#c9ccd1", 1); draw(a[0], H, [0, 1, 0], [0, -61.5, 0], "#f0a884", 2)
    a[0].axhline(TIP, color="#2e7d32", ls="--", lw=1.2, zorder=1); a[0].text(57, TIP + 0.4, "nozzle tip 390.9:\nlowest point of every head", color="#2e7d32", fontsize=9)
    a[0].set_xlim(-4, 76); a[0].set_ylim(368, 408); a[0].set_title("From the door: slot 1, head parked"); a[0].annotate("holder", (30, 374), (24, 369.3), arrowprops=dict(arrowstyle="->")); a[0].annotate("silicone brush", (52, 387), (60, 384), arrowprops=dict(arrowstyle="->")); a[0].text(-2, 405, "dock plate")
    from shapely.ops import unary_union
    for m, c, z in ((H, "#e2662a", 3), (HB, "#7fb3d5", 4)): draw_top(a[1], m, 376.2 if m is H else 390, c, z)
    draw_top(a[1], docks, 386.5, "#c9ccd1", 2); x = [45, 45, 50, 50]; y = [-52.45, -58.45, -58.45, -20]; a[1].plot(x, y, "-", color="#c62828", lw=2.5, zorder=8); a[1].annotate("", (50, -18), (50, -24), arrowprops=dict(arrowstyle="-|>", color="#c62828", lw=2.5), zorder=8); a[1].plot([45], [-52.45], "o", color="#c62828", ms=10, zorder=9)
    a[1].text(52, -20, "to the bed", color="#c62828"); a[1].annotate("nozzle parks here", (45, -52.45), (14, -40), color="#c62828", arrowprops=dict(arrowstyle="->", color="#c62828")); a[1].set_title("From above: the nozzle's way out"); a[1].set_xlim(-4, 76); a[1].set_ylim(-92, -14)
    for q in a: q.set_aspect("equal"); q.set_xlabel("mm out from the dock's back"); [q.spines[s].set_visible(False) for s in ("top", "right")]
    f.tight_layout(); f.savefig(os.path.join(PIC, "how-it-works.png"), dpi=90)


def draw_top(ax, m, z, c, zo):
    from shapely.ops import unary_union
    s = m.section([0, 0, 1], [0, 0, z]); T = np.eye(4); T[2, 3] = -z; p = unary_union(s.to_2D(T)[0].polygons_full)
    for g in getattr(p, "geoms", [p]): ax.fill(*g.exterior.xy, fc=c, ec="#222", lw=0.6, zorder=zo); [ax.fill(*q.xy, fc="white", ec="#222", lw=0.6, zorder=zo) for q in g.interiors]


def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(PIC, exist_ok=True); idx = json.load(open(os.path.join(SRC, "index.json")))["parts"]
    stl = lambda n: trimesh.load(os.path.join(SRC, "stl", n + ".stl"))
    one, br = holder(), brush(); a, c = place(holder(PLATE + 1), 4), place(holder(PLATE + 1), 3); pair = join([a, c])
    for n, m in (("single", one), ("pair", pair)): check(m.is_volume and len(m.split()) == 1, f"holder, {n}: one closed body, {m.volume / 1000:.1f} cm3, {np.round(m.extents, 1).tolist()} mm")
    H = {1: place(one, 1), 2: place(one, 2), 5: place(one, 5), "3+4": pair}; BR = {k: place(br, k) for k in BACK}
    check(max(m.bounds[1][2] for m in H.values()) + ADJ < TIP - 0.5, f"every holder stays under every head on any path: top {FTOP + ADJ:.1f} at its highest setting, nozzle tips at {TIP}")
    low = [(p["label"][:50], p["bbox"][4]) for p in idx if "oolhead" in " ".join(map(str, p["path"])) and p["bbox"][4] < TIP - 0.01 and "Bowden" not in p["label"]]
    check(not low, f"no head part is lower than the tips ({low[:3]})")
    for k in BACK:
        v = stl(NOZZLE[k]).bounds; b, s = BACK[k]; h = s * ((v[0][0] + v[1][0]) / 2 - b); y = (v[0][1] + v[1][1]) / 2
        check(abs(h - 45) < 0.05 and abs(v[0][2] - TIP) < 0.01, f"slot {k}: the nozzle parks at h {h:.2f}, Y {y:.2f}, tip Z {v[0][2]:.2f}")
    path = LineString([(45, -52.45), (45, -58.45), (50, -58.45), (50, STRIP[3])]); st = box(*[STRIP[i] for i in (0, 2, 1, 3)])
    check(st.contains(path.buffer(1.5).intersection(box(0, -99, 99, STRIP[3]))) , f"parked, sliding and leaving, the tip stays over the brush, 1.5 mm in from its sides; it brushes {path.length:.0f} mm of bristles")
    check(TIP + BITE < COWL - 0.3, f"the bristles end {COWL - TIP - BITE:.1f} below the ducts: they touch the nozzle only")
    # everything that is not a head: how near
    worst = (99, "", "")
    for k, m in H.items():
        own = {1: MESH[1], 2: MESH[2], 5: MESH[5]}.get(k, ""); mm = mani(m)
        for p in idx:
            if p["name"] == own or (k == "3+4" and (p["name"] in (MESH[3], MESH[4], "DockBracket004") or p["name"].startswith("DockPairFix"))): continue
            q = p["bbox"]; lo, hi = m.bounds
            if q[0] > hi[0] + 15 or q[1] < lo[0] - 15 or q[2] > hi[1] + 15 or q[3] < lo[1] - 15 or q[4] > hi[2] + 1.0 or q[5] < lo[2] - 15: continue
            t = stl(p["name"]); d = mm.min_gap(mani(t), 15.0) if t.is_volume else float(trimesh.proximity.closest_point(t, m.vertices[::4])[1].min())
            if d < worst[0]: worst = (d, str(k), p["label"][:60])
    say(f"     nearest other part to a holder, heads apart: {'none within 15 mm' if worst[0] > 14.9 else '%.1f mm, slot %s, %s' % worst}")
    check(worst[0] >= 2, "nothing else within 2 mm of a holder"); check(min(m.bounds[0][1] for m in H.values()) > -110 and max(m.bounds[1][1] for m in H.values()) < 6.4 - 10, f"holders end at Y {max(m.bounds[1][1] for m in H.values()):.0f}; the bed's nearest part is at Y 6.4 (the offset probe)")
    # how it is held
    for k in (3, 4):
        p = stl(MESH[k]); f = [y for y in SCR_Y if not p.contains([[BACK[k][0] + BACK[k][1] * 3, y, SCR_Z]])[0]]; check(len(f) == 2, f"slot {k}: the plate has its two M3 holes at Z {SCR_Z}")
        v = B.intersection([pair, p], engine="manifold").volume; check(v < 0.01, f"slot {k}: the shared holder lies on the plate without cutting it ({v:.2f} mm3)")
    say("     slots 3+4: the pair's two lower M3x10 become M3x16: 4 flange + 6 plate + 2 tongue, then 4 in the insert")
    for k in (1, 2, 5):
        p = stl(MESH[k]); b, s = BACK[k]; NUM[f"slot{k}_plate_bottom"] = round(float(p.bounds[0][2]), 2); solid = [bool(p.contains([[b + s * 3, y, z]])[0]) for y in SCR_Y for z in (SCR_Z + 2, SCR_Z + 6)]
        say(f"     slot {k}: the plate ends at Z {p.bounds[0][2]:.1f} and has no M3 holes; material at Y -65/-74, Z 387/391: {solid}")
    # the change the one-piece docks need: 4.4 more at the bottom and the two holes
    b, s = BACK[1]; d1 = stl(MESH[1]); L = d1.copy(); L.apply_transform(np.linalg.inv(np.array([[s, 0, 0, b], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])))
    foot = bx(0, PLATE, -79.5, -57.5, 381.3, 392); hole = [slot_like(y) for y in SCR_Y]; D = cut(join([L, foot]), hole); D.merge_vertices()
    check(D.is_volume and len(D.split()) == 1, f"slot 1's dock with a foot and two heat-set holes: one closed body (+{(D.volume - L.volume) / 1000:.2f} cm3)")
    v = B.intersection([one, D], engine="manifold").volume; check(v < 0.01, f"the single holder lies on it ({v:.2f} mm3)")
    fig(one, br, D, place_inv(stl(NOZZLE[1]), 1))
    # files: printed as they stand, floor on the bed
    for n, m in (("wiper-holder-single", one), ("wiper-holder-slots-3-4", pair)): q = m.copy(); q.apply_translation(-q.bounds[0]); q.export(os.path.join(OUT, n + ".stl"))
    pr = {n: subprocess.Popen(["python3", os.path.join(REPO, "platform/parts/slice-check.py"), os.path.join(OUT, n + ".stl"), "--out", os.path.join(OUT, "slice-" + n), "--max-bridge", "5"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n in ("wiper-holder-single", "wiper-holder-slots-3-4")}
    for n, q in pr.items(): o = q.communicate()[0]; l = next((x for x in o.splitlines() if "support " in x), o[-200:]); check(q.returncode == 0 and "support no" in l, "slice: " + l.strip()[:160])
    # the scene for platform/render/render_parts.py: slots 3 and 4 with their heads
    R = os.path.join(OUT, "scene"); os.makedirs(R, exist_ok=True); P = []
    def put(m, lab, role): f = f"{len(P)}.stl"; m.export(os.path.join(R, f)); P.append(dict(file=f, label=lab, role=role))
    put(pair, "holder", "after"); [put(BR[k], f"brush {k}", "brush") for k in (3, 4)]
    for n in (MESH[3], MESH[4], "DockBracket004", "DockBar"):
        m = stl(n); m = cut(m, [bx(-600, -290, -200, 0, 300, 600), bx(-115, 0, -200, 0, 300, 600)]) if n == "DockBar" else m; put(m, n, "dock")
    for p in idx:
        t = " ".join(map(str, p["path"]))
        if ("Toolhead slot 4" in t or "Toolhead slot 3" in t) and "Bowden" not in p["label"] and "Sweep" not in p["label"] and p["bbox"][5] < 480: m = stl(p["name"]); put(m, p["label"], "nozzle" if "nozzle" in p["label"] else "head")
    json.dump(P, open(os.path.join(R, "parts.json"), "w"))
    json.dump({"roles": {k: dict(hex=h, kind="plastic", roughness=0.55) for k, h in (("dock", "#9aa0a6"), ("head", "#4a4f57"), ("nozzle", "#d8a93a"), ("brush", "#5aa9d6"))}}, open(os.path.join(R, "colours.json"), "w"))
    D.export(os.path.join(OUT, "dock-slot-1-with-foot.stl"))


def slot_like(y): m = trimesh.creation.cylinder(2.35, PLATE + 2, sections=64); m.apply_transform(np.array([[0, 0, 1, PLATE / 2], [0, 1, 0, y], [-1, 0, 0, SCR_Z], [0, 0, 0, 1.0]])); return m
def place_inv(m, slot): b, s = BACK[slot]; m = m.copy(); m.apply_transform(np.linalg.inv(np.array([[s, 0, 0, b], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]]))); return m


main(); say("dock wiper concept: " + ("OK" if not ERR else f"FAILED: {len(ERR)} problems"))
open(os.path.join(REPO, "cad/data/logs/dock_wiper_concept.log"), "w").write("\n".join(LOG) + "\n"); sys.exit(bool(ERR))
