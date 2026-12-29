# The tree holder ("the leg") on its sloped top: our break-off support under the two places where Orca puts one? (vt350#453) A study: no workbench code.
#
# Draws, in the print frame (Z up, bed at 0), and writes to OUT: drawn.stl (bed chamfers only, as the owner prints it), ours.stl (the same with our supports),
# slopes.stl (what Print Preflight adds today), and the same as .brep for the picture. slice.py slices them, picture_fc.py draws them.
# Both faces slope in the print, and builtin_support.py makes flat tops. So its shapes are drawn too high here and cut parallel to the face, one empty layer
# below it. Everything else comes from the print profile. The holder: https://github.com/dvystrcil/3d-models, CC BY-NC 4.0. No geometry of it goes into git.
#   TREE_HOLDER=<christmas_tree_holder.FCStd> OUT=<dir> freecadcmd $PWD/cad/studies/leg_supports/leg_supports_fc.py
import json, math, os, sys, traceback

import FreeCAD as App, Part
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../../.."); sys.path[:0] = [os.path.join(ROOT, "platform/freecad")]
import preflight
import builtin_support as bs, paramdoc as pd
from print_preflight.chain import meshcheck, partchain as ch, prepare as pr, receipt as rc
V = App.Vector; OUT = os.environ["OUT"]; PROFILE = os.path.join(ROOT, "cad/data/print-profile.json"); P = rc.load(PROFILE); prof = bs.profile(PROFILE); H = prof["layer"]; LOG = open(os.path.join(OUT, "leg.txt"), "w")


def say(*a): t = " ".join(map(str, a)); LOG.write(t + "\n"); LOG.flush(); print(t, flush=True)


def under(face, x):
    """the height of a face that slopes along X only"""
    n, c = face.normalAt(0, 0), face.CenterOfMass; return c.z - (x - c.x) * n.x / n.z


def cut(sup, face):
    """the support without everything above one empty layer (gap_layers) under the face"""
    drop = H * prof["gap_layers"]; b = sup.BoundBox; x0, x1 = b.XMin - 1, b.XMax + 1; z = lambda x: under(face, x) - drop
    w = Part.Face(Part.makePolygon([V(x0, b.YMin - 1, z(x0)), V(x1, b.YMin - 1, z(x1)), V(x1, b.YMin - 1, 60), V(x0, b.YMin - 1, 60), V(x0, b.YMin - 1, z(x0))])).extrude(V(0, b.YLength + 2, 0)); return sup.cut(w).removeSplitter()


def gaps(part, sup):
    """how many layers stay empty between the support and the part, over the whole support. The slicer cuts a layer at its middle"""
    b = sup.BoundBox; got = {}; first = lambda z: math.ceil(z / H - 0.5 - 1e-6)
    for i in range(1, 40):
        for j in range(1, 40):
            x, y = b.XMin + b.XLength * i / 40, b.YMin + b.YLength * j / 40; s = sup.common(Part.makeLine(V(x, y, -1), V(x, y, 60)))
            if not s.Vertexes or max(v.Z for v in s.Vertexes) < 2 * H: continue        # nothing here, or only the foot
            q = part.common(Part.makeLine(V(x, y, max(v.Z for v in s.Vertexes) + 0.01), V(x, y, 60)))
            if q.Vertexes: n = first(min(v.Z for v in q.Vertexes)) - first(max(v.Z for v in s.Vertexes)); got[n] = got.get(n, 0) + 1
    return got


def run():
    d = App.openDocument(os.environ["TREE_HOLDER"], True); h = next(o for o in d.Objects if o.isDerivedFrom("PartDesign::Body")).Shape.copy().Solids[0]
    top = max((f for f in h.Faces if isinstance(f.Surface, Part.Plane) and f.normalAt(0, 0).z > 0.9), key=lambda f: f.Area); up = top.normalAt(0, 0) * -1; note = dict(up=list(up), why_up="as the owner prints it", loads="none: a study", fits="none: a study", top_chamfer="printer")
    lay = ch.as_printed(h, up); put = lambda s: (lambda c: (setattr(c, "Placement", lay.multiply(c.Placement)), c)[1])(s.copy())
    slopes, did, work = pr.plan(h, up, note, P, None); say("Print Preflight today:", {k: did.get(k, 0) for k in ("slopes", "bed_chamfers", "top_chamfers")}); before = put(h)
    drawn, did, _ = pr.plan(h, up, dict(note, exceptions=[dict(rule="slope", at=[0, 0, 0], within=1e4, why="as drawn")]), P, None); say("as drawn:", did); drawn, slopes = put(drawn), put(slopes)
    say(f"volume as drawn {drawn.Volume:.0f} mm3, with today's slopes {slopes.Volume:.0f}, so {slopes.Volume - drawn.Volume:.0f} more")
    flat = [f for f in before.Faces if isinstance(f.Surface, Part.Plane) and f.normalAt(0, 0).z < -0.9 and f.BoundBox.ZMin > 1 and abs(f.CenterOfMass.x) > 95]; foot, tongue = sorted(flat, key=lambda f: f.CenterOfMass.x)
    for n, f in (("foot", foot), ("tongue", tongue)):
        b = f.optimalBoundingBox(); say(f"{n}: {f.Area:.0f} mm2, {math.degrees(math.acos(-f.normalAt(0, 0).z)):.1f} deg from flat, X {b.XMin:.1f} to {b.XMax:.1f}, Y {b.YMin:.1f} to {b.YMax:.1f}, Z {under(f, b.XMin):.2f} to {under(f, b.XMax):.2f}")
        w = [q for q in slopes.Faces if q.isInside(f.CenterOfMass, 0.05, True)]; say(f"  this face with today's slopes: {'still there' if w else 'gone: the slope fills the space under it down to the bed'}")
    t = App.newDocument("ours"); S = pd.params(t, bs.rows(prof)); fb, tb = foot.optimalBoundingBox(), tongue.optimalBoundingBox(); side = prof["side_clear"]
    # the foot: two U's side by side, so that no strand runs over 5 mm free; open to the outside
    x1 = fb.XMax - side - 0.2; x0 = fb.XMin; w = 6.0; o = [bs.support(t, S, f"Foot{k}", "fins", (x0 + x1) / 2, y, under=fb.ZMax, w=w, d=x1 - x0, turn=270, closed=False) for k, y in ((1, -3.4), (2, 3.4))]
    x1b = tb.XMax; x0b = drawn.common(Part.makeBox(40, 20, 0.2, V(80, -10, 0.6))).BoundBox.XMax + side + S.SUP_FOOT_W.value;      # the beam's end leans out towards the bed
    o.append(bs.support(t, S, "Tongue", "fins", (x0b + x1b) / 2, 0.0, under=tb.ZMax, w=2.6, d=x1b - x0b, turn=90, closed=False)); t.recompute()
    sup = [cut(o[0].Shape, foot), cut(o[1].Shape, foot), cut(o[2].Shape, tongue)]; names = ["foot 1", "foot 2", "tongue"]; outs = [V(-1, 0, 0), V(-1, 0, 0), V(1, 0, 0)]
    say("builtin_support.check() on them:", bs.check(drawn, sup, prof, out=[tuple(v) for v in outs], names=names, closed=False) or "no problems"); ok = True
    for n, s, v in zip(names, sup, outs):
        g = gaps(drawn, s); hit = 0.0
        for k in range(1, 25): m = s.copy(); m.translate(v * k); hit = max(hit, m.common(drawn).Volume)
        b = s.BoundBox; say(f"{n}: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} mm, {s.Volume:.0f} mm3, valid {s.isValid()}, {len(s.Solids)} solid, empty layers {g}, nearest to the part {s.distToShape(drawn)[0]:.2f} mm, comes straight out along X {v.x:+.0f}: {'free' if hit < 1e-3 else f'hits {hit:.2f} mm3'}")
        ok &= s.isValid() and len(s.Solids) == 1 and min(g) == prof["gap_layers"] and g[min(g)] > 0.8 * sum(g.values()) and s.distToShape(drawn)[0] > 0.15 and hit < 1e-3
    both = sup[0].fuse(sup[1]).removeSplitter(); say(f"the two under the foot share one foot plate: {len(both.Solids)} piece"); all_ = Part.makeCompound([drawn, both, sup[2]])
    for n, s in (("drawn", drawn), ("slopes", slopes), ("supports", Part.makeCompound([both, sup[2]])), ("ours", all_)): s.exportBrep(os.path.join(OUT, n + ".brep"))
    for n, s in (("drawn", [drawn]), ("slopes", [slopes]), ("ours", [drawn, both, sup[2]])):
        import Mesh
        m = Mesh.Mesh()
        for k, q in enumerate(s): a, _, r, _ = meshcheck.clean_mesh(q, os.path.join(OUT, "piece.stl")); ok &= r["ok"]; m.addMesh(a)
        m.write(os.path.join(OUT, n + ".stl"))
    return ok


try: ok = run()
except Exception: say(traceback.format_exc()); ok = False
say("leg_supports:", "OK" if ok else "FAILED"); os._exit(0 if ok else 1)
