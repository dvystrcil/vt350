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
# The foot (owner 2026-12-04, "full-width foot"): lite-81's widened plates and post began at Z 8, 10 mm above the foot's
# bottom (the foot was only the rail's 18 mm), so section 1 printed a 61.7 mm bridge across air (Orca, slice-check).
# Section 1's cross-section at Z 8 now runs down to the backbone's top (Z -2): the whole section stands flat on the bed,
# its tie-rod holes and nut pockets carried down with it; each nut pocket, now blind from the bed, gets #364's cone over
# its roof (teardrop.py), so nothing bridges. Checked: the fill only below Z 8 inside the section's own
# outline, clear of the printer, and the foot section with no hanging edge at all.
# Out also, dry run or not: the six sections as STLs in their print orientation, for platform/parts/slice-check.py,
# in $LITE89_STL_OUT (default ~/Documents/VT350/prints/dancer-stacks-lite89/, not in git) + parts.json for renders.
import FreeCAD, Part, json, math, os, sys
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(_REPO, "platform/freecad"))
sys.path.insert(0, os.path.join(_REPO, "cad/passes"))
sys.path.insert(0, os.path.join(_REPO, "platform/render"))
import preflight
import litelib, linkgeo, floating, colours
import teardrop as td
from litelib import MODELS
os.environ["LITE81_AS_LIB"] = "1"; os.environ["LITE78_AS_LIB"] = "1"
import lite81_arms_dancers as L
import lite78_front17 as l78

V = FreeCAD.Vector
SRC, DST = os.environ.get("LITE89_SRC", f"{MODELS}/vt350-lite-88.FCStd"), f"{MODELS}/vt350-lite-89.FCStd"
_PV = os.environ.get("LITE89_PREVIEW")
if _PV: DST = f"{_PV}/vt350-lite-89-preview.FCStd"
STL_OUT = os.environ.get("LITE89_STL_OUT", f"{MODELS}/prints/dancer-stacks-lite89")
TD = td.profile(os.path.join(_REPO, "cad/data/print-profile.json"))   # #364: a point or cone on every bridged roof
SECTION = "Dancer stack X {cx:g}, section {k}/3"         # lite-81's label prefix
SAME = 1e-3                                              # mm3 / mm: a rebuild equal to the model's shape
# the cap's M5 (owner 2026-12-04: "head pocket, cone seat"): ISO 4762 M5 SHCS, head D8.5 x 5; its pocket the head + 1.0,
# along the cap's +-ADJ slot; the pocket's roof #364's cone (flank_deg), so the head bears on the cone's ring
HEAD_R, HEAD_H, POCKET_R = 4.25, 5.0, 4.75
SCREW_L = 16.0                                           # ISO 4762 M5x16: its tip 0.5 under the T-nut's top (as the
TIP_UNDER = 0.5                                          # model's other bottom-slot M5s), so its head sits 1.2 up in the cap
NUT_LIKE = "M5 2020 drop-in T-nut002"                    # a drop-in T-nut in a 2020's bottom slot elsewhere in the model
UP = 0.5                                                 # mm: support pieces run up into the cap, out of its underside
FLAT_MAX = 1.0                                           # mm2: a flat ceiling any bigger, Orca bridges
MIN_ENGAGE = 3.0                                         # mm of the screw in the T-nut's thread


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


def full_foot(s):
    """Section 1 with its cross-section at the foot's top (Z FOOT_Z[1]) run down to the foot's bottom: -> (shape, fill)"""
    z0, z1 = L.FOOT_Z
    slab = s.common(Part.makeBox(4000, 4000, 1.0, V(-2000, -2000, z1)))
    faces = [f for f in slab.Faces if abs(f.BoundBox.ZMin - z1) < 1e-6 and abs(f.BoundBox.ZMax - z1) < 1e-6]
    prism = Part.makeCompound([f.extrude(V(0, 0, z0 - z1)) for f in faces])
    out = s.fuse(prism).removeSplitter()
    return out, out.cut(s).removeSplitter()


def horizontal_faces(s, z):
    return [f for f in s.Faces if abs(f.BoundBox.ZMin - z) < 1e-6 and abs(f.BoundBox.ZMax - z) < 1e-6]


def hull2d(pts):
    """convex hull of (x, y) tuples, counter-clockwise (monotone chain)"""
    pts = sorted(set(pts))
    if len(pts) < 3: return pts
    def half(seq):
        h = []
        for p_ in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p_[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p_[0] - h[-2][0]) <= 0: h.pop()
            h.append(p_)
        return h
    lo, hi = half(pts), half(reversed(pts))
    return lo[:-1] + hi[:-1]


def in_convex(h, x, y):
    """(x, y) strictly inside the counter-clockwise convex polygon h"""
    return all((h[(i + 1) % len(h)][0] - h[i][0]) * (y - h[i][1]) - (h[(i + 1) % len(h)][1] - h[i][1]) * (x - h[i][0]) > 1e-9
               for i in range(len(h)))


def shadow(ring, far, z0, z1):
    """the prism over the convex hull of `ring` (the pocket's outline, (x, y)) and `far` (its points pushed away from
    a source), Z z0..z1: what the pocket hides from that source"""
    h = hull2d(ring + far)
    return Part.Face(Part.makePolygon([V(x, y, z0) for x, y in h + h[:1]])).extrude(V(0, 0, z1 - z0))


def under_support(s, z, keep_out=None, ring=None):
    """A 45-degree support under every part of s's face at Z z that has nothing of s below it (owner 2026-12-04, the
    cap: "gusset + peaked channels"). Each such region gets a wedge from each edge it shares with what's below, as deep
    as the region's farthest point that is nearest to that edge: behind the plates a gusset, over a channel between two
    plates a peaked roof, beside the rail a chamfer. A wedge rests on the face below its edge only where that face is
    solid: across a window the wedge is notched by the window's own outline (its 45-degree chevron), so nothing lands
    on air. -> (support, [(region area, [depth per edge])]); an island with no shared edge raises."""
    big = 4000.0
    below = s.common(Part.makeBox(big, big, big, V(-big / 2, -big / 2, z - big)))
    above = s.common(Part.makeBox(big, big, big, V(-big / 2, -big / 2, z)))
    B = Part.makeCompound(horizontal_faces(below, z)); A = Part.makeCompound(horizontal_faces(above, z))
    O = A.cut(B)
    parts, rep = [], []
    for c in O.Faces:
        if c.Area < 0.05: continue
        shared = [e for e in c.Edges if e.Length > 1e-6 and
                  B.distToShape(Part.Vertex(e.valueAt((e.FirstParameter + e.LastParameter) / 2)))[0] < 1e-4]
        if not shared: raise RuntimeError(f"an overhang at Z {z} with nothing below any of its edges: {c.BoundBox}")
        # each edge's inward normal, and its ends
        segs = []
        for e in shared:
            a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
            u = b - a; L_ = u.Length; u.normalize(); nrm = V(-u.y, u.x, 0)
            if not c.isInside((a + b) * 0.5 + nrm * 0.05, 1e-6, True): nrm = nrm * -1
            segs.append((a, b, u, L_, nrm))
        verts = sorted({(round(v.x, 4), round(v.y, 4)) for a, b, *_ in segs for v in (a, b)})
        hull = hull2d(ring) if ring else None
        def seen(p0, p1):                            # the segment p0-p1 (x, y) clear of the pocket
            if not hull: return True
            return not any(in_convex(hull, p0[0] + (p1[0] - p0[0]) * k / 16, p0[1] + (p1[1] - p0[1]) * k / 16) for k in range(1, 16))
        # per edge, and per corner: the farthest point of c whose nearest support it is, among the supports that can
        # see it past the pocket (a wedge square from its edge, a cone from its corner)
        far = [0.0] * len(segs); vfar = {v: 0.0 for v in verts}; vpt = {}
        bb = c.BoundBox
        x = bb.XMin + 0.25
        while x < bb.XMax:
            y = bb.YMin + 0.25
            while y < bb.YMax:
                q = V(x, y, z)
                if c.isInside(q, 1e-6, True):
                    best = (float("inf"), None)
                    for i, (a, b, u, L_, nrm) in enumerate(segs):
                        s_ = (q - a).dot(u); d_ = (q - a).dot(nrm)
                        if 0 <= s_ <= L_ and d_ >= 0 and d_ < best[0]:
                            f_ = a + u * s_
                            if seen((f_.x, f_.y), (x, y)): best = (d_, ("e", i))
                    for v in verts:
                        d_ = math.hypot(x - v[0], y - v[1])
                        if d_ < best[0] and seen(v, (x, y)): best = (d_, ("v", v))
                    if best[1] is None: raise RuntimeError(f"a point under the cap no support can reach: {q}")
                    if best[1][0] == "e": far[best[1][1]] = max(far[best[1][1]], best[0])
                    elif best[0] > vfar[best[1][1]]: vfar[best[1][1]] = best[0]; vpt[best[1][1]] = (round(x, 2), round(y, 2))
                y += 0.5
            x += 0.5
        wedges, depths = [], []
        for (a, b, u, L_, nrm), D in zip(segs, far):
            if D <= 0.0: continue
            D += 0.3                                 # past the last sample (0.25 from the far edge)
            # from 0.05 behind the edge (inside what's below): a wedge face on the region's own edge made OCC drop a
            # 1.4 mm sliver along it at X -167, a flat Orca bridged with 16 mm lines
            a_ = a - nrm * 0.05
            up = V(0, 0, UP)                         # on up into the cap's solid: no wedge top on the cap's underside
            w = Part.Face(Part.makePolygon([a_ + up, a_ + V(0, 0, -D - 0.05), a + nrm * D, a + nrm * D + up, a_ + up])).extrude(u * L_)
            # the face it rests on, just inside what's below: where that is air (a window), notch the wedge
            plate = Part.Face(Part.makePolygon([a, b, b + V(0, 0, -D), a + V(0, 0, -D), a]))
            slab = plate.translated(nrm * -0.02).extrude(nrm * 0.01)
            air = slab.cut(below.common(slab))
            if air.Volume > 1e-6:
                w = w.cut(Part.makeCompound([f.extrude(nrm * (D + 0.1)) for f in air.Faces
                                             if abs(f.normalAt(0, 0).dot(nrm)) > 0.99]))
            if ring and any((x - a.x) * nrm.x + (y - a.y) * nrm.y > 0 for x, y in ring):   # nothing past the pocket, seen square from this edge
                w = w.cut(shadow(ring, [(x + nrm.x * 3 * D, y + nrm.y * 3 * D) for x, y in ring], z - D - 1, z + 1))
            wedges.append(w); depths.append(round(D, 2))
        # a wedge covers only its own edge's length: an inverted 45-degree cone at each end of a shared edge fills the
        # corner beyond it (a region's point nearest an edge's end is nearest that vertex)
        vd = {v: D + 0.3 for v, D in vfar.items() if D > 0.0}
        for (vx, vy), D in vd.items():
            cone = Part.makeCone(0.02, D + UP + 0.02, D + UP, V(vx, vy, z - D))   # no point apex: OCC's common slips on one
            if ring:                                 # nothing past the pocket, seen from this corner
                far = []
                for x, y in ring:
                    d_ = math.hypot(x - vx, y - vy)
                    if d_ > 1e-3: far.append((vx + (x - vx) / d_ * 3 * D, vy + (y - vy) / d_ * 3 * D))
                cone = cone.cut(shadow(ring, far, z - D - 1, z + 1))
            wedges.append(cone)
        # each wedge or cone cut to the region on its own, then fused: one common of a many-piece fuse came back
        # empty for the X -167 wing
        # the raw wedges and cones fused, then cut to the region once; then checked: each one's own cut to the region
        # must be all inside the result (clipping each first gave pieces sharing the region's walls, and OCC's fuse
        # dropped whole ones)
        cb = c.BoundBox
        cext = c.translated(V(0, 0, 0.1)).extrude(V(0, 0, -max(depths + list(vd.values())) - 1.0))
        bits = [b_ for b_ in (cext.copy().common(w_.copy()) for w_ in wedges) if b_.Volume > 1e-6]
        piece = cext.copy().common(safe_fuse([w_.copy() for w_ in wedges]))
        if not piece.isValid():                      # X -324.2's gusset came out invalid this way: ShapeFix it
            piece = piece.copy(); piece.fix(1e-4, 1e-4, 1e-3)
        if not (piece.isValid() and whole_in(piece, bits)):
            piece = safe_fuse(bits)                  # the other order: each cut to the region, then fused
        if not (piece.isValid() and whole_in(piece, bits)):
            raise RuntimeError(f"the support for the region {cb} lost some of its wedges cutting it to the region")
        # (the pocket itself is cut from the whole part afterwards: cut here, X -324.2's gusset came out invalid)
        pb = piece.optimalBoundingBox(False, False)    # BoundBox is loose round a cone: it can say "outside" wrongly
        if not (pb.XMin > cb.XMin - 0.01 and pb.XMax < cb.XMax + 0.01 and pb.YMin > cb.YMin - 0.01 and pb.YMax < cb.YMax + 0.01):
            raise RuntimeError(f"support for the region {cb} came out outside it: {pb}")
        parts.append(piece.copy())                   # its own copy: see whole_in
        rep.append((round(c.Area, 1), depths, {f"{vx:g},{vy:g}": (round(D, 2), vpt.get((vx, vy))) for (vx, vy), D in vd.items()}))
    return safe_fuse(parts), rep


def flat_ceilings(s):
    """faces of s that look straight down, above its lowest point: (x0, x1, y0, y1, z, area)"""
    z0 = s.BoundBox.ZMin + 0.01; out = []
    for f in s.Faces:
        if f.Surface.__class__.__name__ != "Plane" or f.BoundBox.ZLength > 1e-6 or f.BoundBox.ZMin < z0 or f.Area < 0.01: continue
        u0, u1, v0, v1 = f.ParameterRange
        if f.normalAt((u0 + u1) / 2, (v0 + v1) / 2).z > -0.999: continue
        b = f.BoundBox
        out.append((round(b.XMin, 1), round(b.XMax, 1), round(b.YMin, 1), round(b.YMax, 1), round(b.ZMin, 2), round(f.Area, 1)))
    return out


def stadium(cx, y, r, adj, z0, z1):
    s = Part.makeCylinder(r, z1 - z0, V(cx - adj, y, z0)).fuse(Part.makeCylinder(r, z1 - z0, V(cx + adj, y, z0)))
    return s.fuse(Part.makeBox(2 * adj, 2 * r, z1 - z0, V(cx - adj, y - r, z0)))


def whole_in(r, parts):
    """every part is all inside r (to 0.1 %)"""
    if r.isNull(): return False
    # on copies: OCC's booleans can change a shared sub-shape's tolerances in place, and an input that was valid
    # came out invalid afterwards (X -324.2's gusset)
    try: return all(r.copy().common(x.copy()).Volume > x.Volume * 0.999 - 1e-4 for x in parts)
    except Exception: return False           # lint-allow-silent: a failed boolean = not whole; the caller tries another way


def safe_fuse(parts):
    """fuse, and check every part came through whole: multiFuse lost a 1.4 mm strip of one channel wedge at X -167
    (a flat Orca bridged), and it changes its inputs in place (X -324.2's gusset came out of one attempt invalid), so
    every attempt works on fresh copies. Plain, then fuzzy, then one at a time; else raise."""
    def mend(x):
        if x.isValid(): return x
        y = x.copy(); y.fix(1e-4, 1e-4, 1e-3)
        return y
    keep = [mend(x).copy() for x in parts]
    if len(keep) == 1: return keep[0]
    def fresh(): return [x.copy() for x in keep]
    def ok(r): return not r.isNull() and r.isValid() and whole_in(r, fresh())
    for tol in (0.0, 1e-3):
        try:
            f = fresh(); r = f[0].multiFuse(f[1:], tol).removeSplitter()
        except Exception: continue               # lint-allow-silent: try the next way
        if ok(r): return r
    f = fresh(); r = f[0]
    for x in f[1:]:
        r2 = r.copy().fuse(x.copy())
        if not ok_pair(r2, r, x): r2 = r.copy().fuse(x.copy(), 1e-3)
        r = r2
    r = r.removeSplitter()
    if ok(r): return r
    raise RuntimeError(f"can't fuse {len(parts)} support pieces without losing some: (volume, valid) "
                       f"{[(round(x.Volume, 2), x.isValid()) for x in keep]}")


def ok_pair(r, a, b):
    return not r.isNull() and r.isValid() and whole_in(r, [a.copy(), b.copy()])


def stadium_ring(cx, y, n=24):
    """the head pocket's outline in plan, (x, y) points, 0.3 inside it: a corner on the pocket's edge must see out, and
    see along the wall (a 2 mm chord to a point in a sliver beside the arc dips 0.1 into the pocket; with only 0.05,
    a far corner took that point and its cone went 12 mm3 into a wheel's travel). What a cone puts in the pocket, the
    pocket's own cut takes away."""
    r = POCKET_R - 0.3
    pts = []
    for sx in (-1, 1):
        for i in range(n + 1):
            a_ = math.pi / 2 + (i / n) * math.pi * (1 if sx < 0 else -1)   # left arc out to -X, right to +X
            pts.append((cx + sx * L.ADJ + r * math.cos(a_), y + r * math.sin(a_)))
    return pts


def head_pocket(cx, y, z_bottom, seat):
    """The cap screw's head pocket, along the slot, from z_bottom up into the cap, its roof a cone (#364's flank_deg)
    from POCKET_R in to the slot's radius, placed so the head's rim meets the cone at Z `seat`"""
    k = math.tan(math.radians(TD["flank_deg"]))
    zc = seat - (POCKET_R - HEAD_R) * k; zt = zc + (POCKET_R - L.M5) * k
    pk = stadium(cx, y, POCKET_R, L.ADJ, z_bottom, zc)
    cone = Part.makeCone(POCKET_R, L.M5, zt - zc, V(cx - L.ADJ, y, zc)).fuse(Part.makeCone(POCKET_R, L.M5, zt - zc, V(cx + L.ADJ, y, zc)))
    prof = Part.Face(Part.makePolygon([V(cx - L.ADJ, y - POCKET_R, zc), V(cx - L.ADJ, y + POCKET_R, zc), V(cx - L.ADJ, y + L.M5, zt),
                                       V(cx - L.ADJ, y - L.M5, zt), V(cx - L.ADJ, y - POCKET_R, zc)])).extrude(V(2 * L.ADJ, 0, 0))
    return pk.fuse(cone).fuse(prof).removeSplitter()


def found_names(found):
    return {o.Name for o in found.values()}


def _clear(a, b):
    """a clear of b: a boolean, or the distance where OCC can't intersect them"""
    try: return a.common(b).Volume < SAME
    except Exception: return a.distToShape(b)[0] > 0.01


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
            fill = None
            if k == 0:                                   # the full-width foot (owner 2026-12-04)
                now, fill = full_foot(now)
                # the tie rods' bottom nut pockets are now blind from the bed: each roof gets #364's cone (owner's rule)
                now, trep = td.teardrop(now, V(0, 0, 1), **TD)
                p.log(f"{tag}: bores {[(b['kind'], b['action'], round(b['r'], 2), [round(c, 1) for c in b['centre']]) for b in trep]}")
                left = td.missing(now, V(0, 0, 1), **TD)
                p.check(not left, f"{tag}: every bore that bridges has its point or cone (teardrop.missing: {left})")
                fb = fill.BoundBox; ob = was.BoundBox
                p.check(now.isValid() and len(now.Solids) == 1, f"{tag}: with the full-width foot, one valid solid ({len(now.Solids)})")
                p.check(fb.ZMin >= L.FOOT_Z[0] - SAME and fb.ZMax <= L.FOOT_Z[1] + SAME and fb.XMin >= ob.XMin - SAME
                        and fb.XMax <= ob.XMax + SAME and fb.YMin >= ob.YMin - SAME and fb.YMax <= ob.YMax + SAME,
                        f"{tag}: the foot fill ({fill.Volume / 1000:.2f} cm3, X {fb.XMin:.1f}..{fb.XMax:.1f}, Z {fb.ZMin:g}..{fb.ZMax:g}) "
                        f"only under Z {L.FOOT_Z[1]:g}, inside the section's own outline")
                hf = hanging(now)
                p.check(not hf, f"no edge of the {tag} prints in mid air with the full-width foot: {hf}")
                rest = [h for h in hf if not in_window(h[2])]
                rod_hit = sum(now.common(r).Volume for r in rods)
                p.check(rod_hit < SAME, f"{tag}: the tie rods clear of the full-width foot ({rod_hit:.4f} mm3)")
            fx = []
            if k == 2:   # the cap (owner 2026-12-04): "gusset + peaked channels", the M5's "head pocket, cone seat"
                ycap = sum(L.GANTRY_2020["y"]) / 2
                # the M5 SHCS up through the cap into a drop-in T-nut in the gantry 2020's bottom slot (lite-81's
                # fixing, never modelled), its tip TIP_UNDER under the nut's top: that sets where the head sits
                bar = [o for o in pr.leaves if o.Label.startswith("2020") and pr.boxes[o.Name].isInside(V(cx, ycap, 440.0))]
                like = [o for o in pr.leaves if o.Label == NUT_LIKE]
                if not p.check(len(bar) == 1 and len(like) == 1, f"{tag}: the gantry 2020 over the cap {[o.Label for o in bar]} and a T-nut to copy ({len(like)})"):
                    continue
                g2020 = pr.shapes[bar[0].Name]
                nut = pr.shapes[like[0].Name].copy(); nb = nut.BoundBox
                nut.rotate(V(nb.Center.x, nb.Center.y, 0), V(0, 0, 1), 90); nb = nut.BoundBox
                nut.translate(V(cx - nb.Center.x, ycap - nb.Center.y, 0)); nb = nut.BoundBox
                seat = nb.ZMax - TIP_UNDER - SCREW_L
                # behind the pocket, a web from the cap down to the section's bed face (owner 2026-12-04, "rear leg to
                # the bed"): the gusset behind the pocket would hang from the pocket's ends, a 21.5 mm bridge
                web = Part.makeBox(2 * (L.ADJ + POCKET_R), L.GANTRY_2020["y"][1] - (ycap + POCKET_R),
                                   L.CAP_Z[0] - L.SPLIT_Z[1], V(cx - L.ADJ - POCKET_R, ycap + POCKET_R, L.SPLIT_Z[1]))
                base = now.fuse(web).removeSplitter()
                pocket = head_pocket(cx, ycap, L.SPLIT_Z[1] - 1.0, seat)
                # the support is worked out with the pocket already cut: a wedge from the web's edge must not reach
                # past the pocket to the far side, where nothing would hold it
                sup, srep = under_support(base.cut(pocket), L.CAP_Z[0], keep_out=pocket, ring=stadium_ring(cx, ycap))
                now = base.fuse(sup).cut(pocket).removeSplitter()
                if not now.isValid():
                    fixed = now.copy(); fixed.fix(1e-4, 1e-4, 1e-3)
                    p.log(f"{tag}: the supported cap shape was invalid; ShapeFix gives valid={fixed.isValid()}, "
                          f"volume {now.Volume / 1000:.3f} -> {fixed.Volume / 1000:.3f} cm3")
                    if fixed.isValid() and abs(fixed.Volume - now.Volume) < 1.0: now = fixed
                fill = now.cut(was).removeSplitter()
                p.log(f"{tag}: under the cap, {len(srep)} regions with nothing below (area mm2, [support depth per edge] mm): {srep}")
                p.check(now.isValid() and len(now.Solids) == 1, f"{tag}: with the cap supported, one valid solid ({len(now.Solids)})")
                hc = hanging(now)
                p.check(not hc, f"no edge of the {tag} prints in mid air with the cap supported (x, y, z, length): {hc}")
                rest = [h for h in hc if not in_window(h[2])]
                # a flat ceiling between two slopes hangs no edge, so the edge check can't see it: any face that looks
                # straight down above the bed is a bridge to Orca, which lays its lines the long way (a 1.4 x 12.5 mm
                # strip got 16 mm lines), so none over FLAT_MAX at all
                fl_ = flat_ceilings(now)
                p.log(f"{tag}: flat ceilings above the bed (x0, x1, y0, y1, z, area mm2): {fl_}")
                big_ = [f_ for f_ in fl_ if f_[5] > FLAT_MAX]
                p.check(not big_, f"no flat ceiling of the {tag} over {FLAT_MAX:g} mm2 (Orca bridges it): {big_}")
                travel = [Part.makeBox(2 * L.SHEAVE_R + 2, 2 * wy, L.SPLIT_Z[1] + L.SHEAVE_R + 1.0 - L.FOOT_Z[1],
                                       V(cx - L.SHEAVE_R - 1, y - wy, L.FOOT_Z[1])) for y in ys]
                hit = sum(fill.common(w).Volume for w in travel)
                p.check(hit < SAME, f"{tag}: the cap's support clear of the wheels' travel (tops up to Z "
                        f"{L.SPLIT_Z[1] + L.SHEAVE_R:.1f}, + 1) ({hit:.4f} mm3)")
                rod_hit = sum(now.common(r).Volume for r in rods)
                p.check(rod_hit < SAME, f"{tag}: the tie rods clear of the cap's support ({rod_hit:.4f} mm3)")
                head = Part.makeCylinder(HEAD_R, HEAD_H, V(cx, ycap, seat - HEAD_H))
                shank = Part.makeCylinder(2.5, SCREW_L, V(cx, ycap, seat))
                screw = head.fuse(shank).removeSplitter()
                tip = seat + SCREW_L; engage = min(tip, nb.ZMax) - nb.ZMin
                p.check(engage >= MIN_ENGAGE and shank.common(g2020).Volume < SAME,
                        f"{tag}: M5x{SCREW_L:g} SHCS, head on the cone at Z {seat:.2f} ({seat - L.CAP_Z[0]:+.2f} into the cap), "
                        f"tip Z {tip:.2f}: {engage:.1f} mm in the T-nut (Z {nb.ZMin:.1f}..{nb.ZMax:.1f}; >= {MIN_ENGAGE}), clear of the "
                        f"2020's slot floor ({shank.common(g2020).Volume:.4f} mm3); grip {L.CAP_Z[1] - seat:.1f}")
                sv = screw.common(now).Volume; nv = nut.common(g2020).Volume
                p.check(sv < SAME, f"{tag}: the screw clear of the cap section, head in its pocket, shank in the slot ({sv:.4f} mm3)")
                p.check(nv < SAME, f"{tag}: the T-nut in the 2020's slot, clear of the bar ({nv:.4f} mm3)")
                # the 4 mm hex: a ball-end driver straight up the pocket from below the section (its shank D6), or an L
                # key, a short arm 20 mm up into the head, its long arm out along -X or +X
                kz = seat - HEAD_H - 18.0
                short = Part.makeCylinder(2.4, 20.0, V(cx, ycap, seat - HEAD_H - 20.0))
                clear = []
                for wname, arm in {"driver from below": Part.makeCylinder(3.0, 120.0, V(cx, ycap, seat - HEAD_H - 120.0)),
                                   "-X": short.fuse(Part.makeCylinder(2.4, 60.0, V(cx, ycap, kz), V(-1, 0, 0))),
                                   "+X": short.fuse(Part.makeCylinder(2.4, 60.0, V(cx, ycap, kz), V(1, 0, 0)))}.items():
                    if arm.common(now).Volume > SAME: continue
                    near = [o for o in pr.leaves if o.Name not in found_names(found) and pr.boxes[o.Name].intersect(arm.BoundBox)]
                    if all(_clear(arm, pr.shapes[o.Name]) for o in near): clear.append(wname)
                p.check(bool(clear), f"{tag}: a 4 mm hex key reaches the head from below, its long arm out along {clear or 'nothing'}")
                fx = [(f"M5x{SCREW_L:g} SHCS (ISO 4762), dancer stack X {cx:g} cap, into the gantry 2020 [lite-89, #382]", screw, like[0]),
                      (f"M5 drop-in T-nut, dancer stack X {cx:g} cap [lite-89, #382]", nut, like[0])]
            info[(cx, k)] = dict(shape=now, fill=fill, was=was, fx=fx, added=added if added.Volume > SAME else None, hang_old=h_old, hang_rest=rest,
                                 volume_cm3=round(now.Volume / 1000, 2), added_cm3=round(added.Volume / 1000, 3),
                                 lost_cm3=round(lost.Volume / 1000, 3))
    if p.errs: return p.finish([])
    # the added material vs the printer: every leaf but the stacks' own sections
    mine = tuple(o.Name for o in found.values())
    items = [(f"added to stack X {cx:g} section {k + 1}/3", d["added"]) for (cx, k), d in info.items() if d["added"] is not None]
    items += [(f"{'foot fill' if k == 0 else 'cap support'} of stack X {cx:g}", d["fill"]) for (cx, k), d in info.items() if d["fill"] is not None]
    items += [(lb[:40], s_) for d in info.values() for lb, s_, _ in d["fx"]]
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
    # for the renders: each stack's foot and cap, old (before) and new (after), with what's around them, in place
    cmap = colours.load(os.path.join(_REPO, "cad/render/colours.json"))
    for (cx, k), d in info.items():
        if k == 1: continue
        dd = os.path.join(STL_OUT, f"render-{'foot' if k == 0 else 'cap'}-x{abs(cx):g}")
        os.makedirs(dd, exist_ok=True)
        rp = [{"file": "before.stl", "label": "lite-88 (lite-81's)", "role": "before"},
              {"file": "after.stl", "label": "lite-89", "role": "after"}]
        d["was"].exportStl(os.path.join(dd, "before.stl")); d["shape"].exportStl(os.path.join(dd, "after.stl"))
        for j, (lb, s_, _) in enumerate(d["fx"]):
            s_.exportStl(os.path.join(dd, f"fx{j}.stl")); rp.append({"file": f"fx{j}.stl", "label": lb[:60], "role": "hardware"})
        sb = d["shape"].BoundBox
        zone = FreeCAD.BoundBox(sb.XMin - 25, sb.YMin - 25, sb.ZMin - 15 if k == 0 else sb.ZMax - 40,
                                sb.XMax + 25, sb.YMax + 25, sb.ZMin + 30 if k == 0 else sb.ZMax + 25)
        for i, o in enumerate(o for o in pr.leaves if o.Name not in mine and pr.boxes[o.Name].intersect(zone)):
            try: g = pr.shapes[o.Name].common(Part.makeBox(zone.XLength, zone.YLength, zone.ZLength, V(zone.XMin, zone.YMin, zone.ZMin)))
            except Exception: continue
            if g.Volume < 1.0: continue
            mat = getattr(getattr(o, "ShapeMaterial", None), "Name", "") or ""
            f = f"ctx{i}.stl"; g.exportStl(os.path.join(dd, f))
            rp.append({"file": f, "label": o.Label[:60], "role": colours.role_of(cmap, o.Label, "", mat) or "frame"})
        json.dump(rp, open(os.path.join(dd, "parts.json"), "w"), indent=1)
        p.log(f"render parts: {dd} ({len(rp)} parts)")
    if p.errs: return p.finish([])
    # ---- write: each section's object takes its new shape; Name and Label stay
    for key, o in found.items():
        o.Shape = l78.to_local(o, info[key]["shape"])
    nfx = 0
    grp = next((o for o in doc.Objects if o.TypeId == "App::Part" and o.Label.startswith("Bowden arms + dancers")), None)
    fixes = [x for d in info.values() for x in d["fx"]]
    if fixes:
        fg = doc.addObject("App::Part", "DancerCapFixings"); fg.Label = "Dancer stack cap fixings (lite-89, #382)"
        grp.addObject(fg)
        for lb, s_, like in fixes:
            o = doc.addObject("Part::Feature", "DancerCapFix"); fg.addObject(o)
            par = o.getGlobalPlacement().multiply(o.Placement.inverse())
            t_ = s_.copy(); t_.Placement = par.inverse().multiply(t_.Placement); o.Placement = FreeCAD.Placement(); o.Shape = t_
            o.Label = lb; nfx += 1
            src = like.getLinkedObject(True)         # the model's T-nuts are App::Links (dupes.py): no ShapeColor of their own
            if hasattr(src, "ShapeMaterial") and hasattr(o, "ShapeMaterial"): o.ShapeMaterial = src.ShapeMaterial
            if FreeCAD.GuiUp and hasattr(src.ViewObject, "ShapeColor"): o.ViewObject.ShapeColor = src.ViewObject.ShapeColor
    doc.recompute(); pr.refresh()
    for (cx, k), o in found.items():
        g, s = linkgeo.gshape(o), info[(cx, k)]["shape"]
        dd = abs(g.Volume - s.Volume) + (com(g) - com(s)).Length
        p.check(dd < SAME, f"stack X {cx:g} section {k + 1}/3: written in place ({dd:.5f})")
    p.check(len(pr.leaves) == n_before + nfx, f"solids: {n_before} before + {nfx} cap fixings = {len(pr.leaves)} (the sections' shapes replaced)")
    p.dump({"sections": {f"{cx:g}/{k + 1}": dict(volume_cm3=d["volume_cm3"], added_cm3=d["added_cm3"], lost_cm3=d["lost_cm3"],
                                                 foot_fill_cm3=round(d["fill"].Volume / 1000, 2) if d["fill"] is not None else 0,
                                                 hang_old=d["hang_old"], hang_foot_cap=d["hang_rest"])
                         for (cx, k), d in info.items()}, "stl_out": STL_OUT, "src": os.path.basename(SRC)})
    return p.finish([(doc, DST)])


litelib.Pass("lite89_dancer_stacks").run(main)
