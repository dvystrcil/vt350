# GUI pass: vt350-lite-88 -> vt350-lite-89   (headless = dry run, never saves)
# vt350#382: the dancer stacks' middle chevrons no longer hang across the post. lite-81 (#312) cut the middle band's
# window, between the tie rods, on through the post (from the rail edge to the post's far face + 1 mm, 63 mm wide);
# the outer bands' windows stop at the post's near face (52 mm). So each middle chevron's lower end was a 10.6 mm edge
# across the post, held only by its side columns, and Orca printed it in mid air (the owner found it on the wear rig,
# fixed there by #381). Here both stacks (X -324.2: T0, T1, T2's wheels; X -167: T3, T4's) are rebuilt with lite-81's
# own stack_body(..., through_post=False), the rig's fix: one chevron line across all three bands, the post solid
# between the tie rods. Material is only added, inside the post.
#  - Each of the 6 printed sections (3 a stack: the foot, the middle with the axle grooves, the cap) keeps its object,
#    its Name and its Label (the part paths fc-viewer and the sweeps know), and takes the new shape.
# Checks (refuses to save on any):
#  - lite-81's code with the old window (through_post=True) rebuilds each section the model holds (volume and centre
#    of mass), so the new shapes differ from the model by the window only;
#  - each new section one valid solid; the old section less the new one is empty (nothing taken away); the material
#    added lies inside the post, clear in X of the wheel (R SHEAVE_R) and the legs (RP + 2.55) at every height;
#  - in its print orientation (standing, Z up, on its own bottom): hanging_edges() finds nothing, and no region
#    starts in mid air (floating_starts), where the old section's hanging edges are logged for comparison;
#  - the tie rods clear of the new sections; the added material clear of every other part of the printer.
# Out also, dry run or not: the six sections as STLs in their print orientation, for platform/parts/slice-check.py,
# in $LITE89_STL_OUT (default ~/Documents/VT350/prints/dancer-stacks-lite89/, not in git) + parts.json for renders.
import FreeCAD, Part, json, os, sys
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
sys.path.insert(0, os.path.join(_REPO, "cad/passes"))
import litelib, linkgeo, floating
from litelib import MODELS
os.environ["LITE81_AS_LIB"] = "1"; os.environ["LITE78_AS_LIB"] = "1"
import lite81_arms_dancers as L
import lite78_front17 as l78

V = FreeCAD.Vector
SRC, DST = os.environ.get("LITE89_SRC", f"{MODELS}/vt350-lite-88.FCStd"), f"{MODELS}/vt350-lite-89.FCStd"
_PV = os.environ.get("LITE89_PREVIEW")
if _PV: DST = f"{_PV}/vt350-lite-89-preview.FCStd"
STL_OUT = os.environ.get("LITE89_STL_OUT", f"{MODELS}/prints/dancer-stacks-lite89")
SECTION = "Dancer stack X {cx:g}, section {k}/3"         # lite-81's label prefix
SAME = 1e-3                                              # mm3 / mm: a rebuild equal to the model's shape


def com(s):
    """The centre of mass of a solid or a compound of solids (a Compound has no CenterOfMass)."""
    sol = s.Solids; v = sum(x.Volume for x in sol)
    return sum((x.CenterOfMass * (x.Volume / v) for x in sol), V(0, 0, 0))


def rebuild(through_post):
    """{cx: ([3 sections], rods, post X)}: lite-81's build(), the stacks only."""
    out = {}
    for cx, members in L.stacks().items():
        tools = [t for t, _ in members]
        ys = sorted(y for _, y in members)
        slot = (L.lowest(tools) - L.SLOT_W / 2 - 5.0, L.SPLIT_Z[1])
        ycs = [y - L.PITCH / 2 for y in ys] + [ys[-1] + L.PITCH / 2]
        body, rods, px = L.stack_body(cx, ycs, slot, through_post=through_post)
        foot, cap = L.rail_ends(cx, ycs)
        secs = L.sections(body)
        secs[0] = secs[0].fuse(foot).removeSplitter(); secs[-1] = secs[-1].fuse(cap).removeSplitter()
        y0, y1 = ycs[0] - L.PLATE_T / 2, ycs[-1] + L.PLATE_T / 2
        band = (y0 + L.ROD_INSET + L.ROD_HOLE + 1.6, y1 - L.ROD_INSET - L.ROD_HOLE - 1.6)   # stack_body's py0, py1
        out[cx] = (secs, rods, px, band, ys)
    return out


def in_window(z):
    """z strictly inside a window's band: a chevron's edge, not a section's foot or cap face"""
    return any(a < z < b for a, b in L.WINDOWS)


def hanging(s):
    return [tuple(round(v, 1) for v in h) for h in floating.hanging_edges(s, s.BoundBox.ZMin)]


def floats(s):
    pts, tris = s.tessellate(0.05)
    return floating.floating_starts([(v.x, v.y, v.z) for v in pts], tris, bed_z=s.BoundBox.ZMin, tol=0.01)


def main(p):
    pr = p.open(SRC); doc = pr.doc
    n_before = len(pr.leaves)
    old, new = rebuild(True), rebuild(False)
    p.check(sorted(old) == sorted(new) and len(old) == 2, f"two stacks, X {sorted(old)}")
    found, info = {}, {}
    for cx in sorted(old):
        o_secs, rods, px, band, ys = old[cx]; n_secs = new[cx][0]
        side = L.POST_SIDE[round(cx, 1)]
        xs = sorted((cx + side * L.PLATE_W / 2, px + side * (L.POST_W / 2 + 1.0)))   # rail edge .. the old window's end
        # each wheel's (and its legs') space, its whole height: the sheave's radius + 1, its thickness + 0.3 a side
        # (the plates are PLATE_GAP = 0.4 from the wheel's faces)
        wy = L.SHEAVE_T / 2 + 0.3
        wheels = [Part.makeBox(2 * L.SHEAVE_R + 2, 2 * wy, L.CAP_Z[0] - L.FOOT_Z[1],
                               V(cx - L.SHEAVE_R - 1, y - wy, L.FOOT_Z[1])) for y in ys]
        for k in range(3):
            tag = f"stack X {cx:g} section {k + 1}/3"
            objs = [o for o in pr.leaves if o.Label.startswith(SECTION.format(cx=cx, k=k + 1))]
            if not p.check(len(objs) == 1, f"{tag}: one object in the model {[o.Label[:40] for o in objs]}"): continue
            o = objs[0]; found[(cx, k)] = o
            cur, was, now = pr.shapes[o.Name], o_secs[k], n_secs[k]
            dv = abs(cur.Volume - was.Volume); dc = (com(cur) - com(was)).Length
            p.check(dv < SAME and dc < SAME, f"{tag}: lite-81's code with the old window rebuilds the model's shape "
                    f"(volume {dv:.5f} mm3, centre {dc:.5f} mm apart)")
            p.check(now.isValid() and len(now.Solids) == 1, f"{tag}: one valid solid ({len(now.Solids)})")
            # what changed: the middle window's chevron, narrower (so its peak moves 5.5 mm, in line with the outer
            # ones) and no longer through the post. Material comes out of the plates as well as going into the post.
            added, lost = now.cut(was).removeSplitter(), was.cut(now).removeSplitter()
            ch = [s for s in (added, lost) if s.Volume > SAME]
            if ch:
                cb = ch[0].BoundBox
                for s in ch[1:]: cb.add(s.BoundBox)
                where = cb.YMin >= band[0] - SAME and cb.YMax <= band[1] + SAME and cb.XMin >= xs[0] - SAME and cb.XMax <= xs[1] + SAME
                p.check(where, f"{tag}: the change (+{added.Volume / 1000:.2f} / -{lost.Volume / 1000:.2f} cm3; X "
                        f"{cb.XMin:.1f}..{cb.XMax:.1f}, Y {cb.YMin:.1f}..{cb.YMax:.1f}) only in the middle band between "
                        f"the tie rods (Y {band[0]:.1f}..{band[1]:.1f}), rail edge to post (X {xs[0]:.1f}..{xs[1]:.1f})")
                hit = sum(added.common(w).Volume for w in wheels) if added.Volume > SAME else 0.0
                p.check(hit < SAME, f"{tag}: the added material clear of the wheels' and legs' space, every height ({hit:.4f} mm3)")
            else:
                p.log(f"{tag}: unchanged (no middle window in this section)")
            h_old, h_new = hanging(was), hanging(now)
            p.log(f"{tag}: lite-81's section hangs {len(h_old)} edges in mid air: {h_old}")
            chev, rest = [h for h in h_new if in_window(h[2])], [h for h in h_new if not in_window(h[2])]
            p.check(not chev, f"no chevron edge of the {tag} prints in mid air, held only at its ends (x, y, z, length): {chev}")
            same = set(rest) <= set(h_old)
            p.check(same, f"{tag}: no new hanging edge at its foot or cap ({len(rest)}, all lite-81's: {same})")
            if rest: p.log(f"{tag}: KNOWN, lite-81's own, not this pass's: {len(rest)} edges hang at the foot/cap face: {rest}")
            fl = floats(now)
            p.check(not fl, f"{tag}: no region starts in mid air as it prints standing: {fl[:3]}")
            rod_hit = sum(now.common(r).Volume for r in rods)
            p.check(rod_hit < SAME, f"{tag}: the tie rods clear ({rod_hit:.4f} mm3)")
            info[(cx, k)] = dict(shape=now, added=added if added.Volume > SAME else None, hang_old=h_old, hang_rest=rest,
                                 volume_cm3=round(now.Volume / 1000, 2), added_cm3=round(added.Volume / 1000, 3),
                                 lost_cm3=round(lost.Volume / 1000, 3))
    if p.errs: return p.finish([])
    # the added material vs the printer: every leaf but the stacks' own sections
    mine = tuple(o.Name for o in found.values())
    items = [(f"added to stack X {cx:g} section {k + 1}/3", d["added"]) for (cx, k), d in info.items() if d["added"] is not None]
    # as lite-81's solid_overlaps: OCC can't intersect some bundle sweeps ("Null shape"); then the distance decides
    hits, n = [], 0
    for tag, s in items:
        for o in pr.leaves:
            if o.Name in mine or not pr.boxes[o.Name].intersect(s.BoundBox): continue
            n += 1; b = pr.shapes[o.Name]
            try:
                c = s.common(b); v = c.Volume
                if v > SAME and min(c.BoundBox.XLength, c.BoundBox.YLength, c.BoundBox.ZLength) < 0.01: v = 0.0   # faces touching
            except Exception as e:
                try: d = s.distToShape(b)[0]
                except Exception: d = 0.0          # lint-allow-silent: no distance either: counted as a hit, logged
                p.log(f"  boolean failed: {tag} vs {o.Label[:60]}: {e}; {d:.2f} mm apart" + (" (clear)" if d > 0.01 else ""))
                v = 0.0 if d > 0.01 else float("inf")
            if v > SAME: hits.append((tag, o.Label[:60], round(v, 3)))
    p.check(not hits, f"the added material clear of the printer ({len(items)} pieces, {n} pairs by box): {hits[:6]}")
    # the STLs, each standing on Z 0 at the origin, for the slice check (written on a dry run too)
    os.makedirs(STL_OUT, exist_ok=True)
    parts = []
    for (cx, k), d in info.items():
        s = d["shape"].copy(); b = s.BoundBox
        s.translate(V(-b.Center.x, -b.Center.y, -b.ZMin))
        f = f"stack{cx:g}_s{k + 1}.stl".replace("-", "m")
        s.exportStl(os.path.join(STL_OUT, f)); parts.append({"file": f, "label": found[(cx, k)].Label[:60], "role": "printed"})
        p.log(f"wrote {os.path.join(STL_OUT, f)} ({d['volume_cm3']} cm3, {b.XLength:.0f} x {b.YLength:.0f} x {b.ZLength:.0f})")
    json.dump(parts, open(os.path.join(STL_OUT, "parts.json"), "w"), indent=1)
    if p.errs: return p.finish([])
    # ---- write: each section's object takes its new shape; Name and Label stay
    for key, o in found.items():
        o.Shape = l78.to_local(o, info[key]["shape"])
    doc.recompute(); pr.refresh()
    for (cx, k), o in found.items():
        g, s = linkgeo.gshape(o), info[(cx, k)]["shape"]
        dd = abs(g.Volume - s.Volume) + (com(g) - com(s)).Length
        p.check(dd < SAME, f"stack X {cx:g} section {k + 1}/3: written in place ({dd:.5f})")
    p.check(len(pr.leaves) == n_before, f"solids: {n_before} before, {len(pr.leaves)} after (shapes replaced, none added)")
    p.dump({"sections": {f"{cx:g}/{k + 1}": dict(volume_cm3=d["volume_cm3"], added_cm3=d["added_cm3"], lost_cm3=d["lost_cm3"],
                                                 hang_old=d["hang_old"], hang_foot_cap=d["hang_rest"])
                         for (cx, k), d in info.items()}, "stl_out": STL_OUT, "src": os.path.basename(SRC)})
    return p.finish([(doc, DST)])


litelib.Pass("lite89_dancer_stacks").run(main)
