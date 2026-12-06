# #357 open check: which carriage is current, upstream's 9 mm STL or the owner's v11 STEP export?
# Third anchor: the same comparison for upstream's own 6 mm STEP (v11) vs its 6 mm STL.
import FreeCAD, Part, Mesh, Import, time, traceback
V = FreeCAD.Vector
UP = "/home/dan/Documents/VT350/downloads/upstream"
OUT = "/tmp/claude-1000/s/746466419453/scratchpad"
L = open(OUT + "/stl_vs_step.log", "w"); t0 = time.time()
def say(*a): L.write(f"[{time.time()-t0:6.1f}s] " + " ".join(str(x) for x in a) + "\n"); L.flush()
def bb(b): return f"X {b.XMin:.2f}..{b.XMax:.2f} Y {b.YMin:.2f}..{b.YMax:.2f} Z {b.ZMin:.2f}..{b.ZMax:.2f}"
def dims(b): return sorted([round(b.XLength, 1), round(b.YLength, 1), round(b.ZLength, 1)])

def stl_solid(path):
    m = Mesh.Mesh(path)
    sh = Part.Shape(); sh.makeShapeFromMesh(m.Topology, 0.05)
    s = Part.Solid(Part.Shell(sh.Faces))
    if s.Volume < 0: s.reverse()
    say(f"  raw STL solid valid {s.isValid()}")
    if not s.isValid():
        s.fix(1e-4, 1e-4, 1e-4); say(f"  after fix(): valid {s.isValid()} vol {s.Volume:.1f}")
    return s

import itertools, random
def step_solid(path, want_vol, label=None):
    c = Part.read(path)
    hits = sorted(c.Solids, key=lambda s: abs(s.Volume - want_vol))
    say(f"  {path.split('/')[-1]}: {len(c.Solids)} solids; nearest volumes", [round(s.Volume, 1) for s in hits[:3]], bb(hits[0].BoundBox))
    return hits[0] if abs(hits[0].Volume - want_vol) < 0.05 * want_vol else None

def orient(a, b):
    """rotate a (axis permutations + sign flips, det +1) so it best fits b; return moved copy"""
    pts = [v.Point for v in a.Vertexes]; random.seed(1); pts = random.sample(pts, min(150, len(pts)))
    best = None
    for perm in itertools.permutations(range(3)):
        for sg in itertools.product((1, -1), repeat=3):
            M = FreeCAD.Matrix()
            rows = [[0, 0, 0] for _ in range(3)]
            for i in range(3): rows[i][perm[i]] = sg[i]
            (M.A11, M.A12, M.A13), (M.A21, M.A22, M.A23), (M.A31, M.A32, M.A33) = rows
            if abs(M.determinant() - 1) > 1e-6: continue
            t = a.copy(); t.transformShape(M, True)
            if False and [round(x, 1) for x in (t.BoundBox.XLength, t.BoundBox.YLength, t.BoundBox.ZLength)] != [round(x, 1) for x in (b.BoundBox.XLength, b.BoundBox.YLength, b.BoundBox.ZLength)]: continue
            t.translate(b.BoundBox.Center - t.BoundBox.Center)
            P = [M.multiply(p) + (b.BoundBox.Center - t.BoundBox.Center) for p in pts]
            sh = a.copy(); sh.transformShape(M, True); off = b.BoundBox.Center - sh.BoundBox.Center
            d = sorted(b.distToShape(Part.Vertex(M.multiply(p) + off))[0] for p in pts[:60])
            say(f"    orient {rows}: median vertex dist {d[len(d)//2]:.3f}, p90 {d[int(len(d)*.9)]:.3f}")
            if best is None or d[len(d)//2] < best[0]: best = (d[len(d)//2], t, rows)
    say(f"  chose {best[2]} (median {best[0]:.3f})")
    return best[1]

def _unused(path, want_dims, label=None):
    d = FreeCAD.newDocument("s%d" % int(time.time() * 1000 % 100000))
    Import.insert(path, d.Name)
    cands = []
    for o in d.Objects:
        if not o.isDerivedFrom("Part::Feature") or o.Shape.isNull(): continue
        for s in o.Shape.Solids:
            g = s.copy()
            if hasattr(o, "getGlobalPlacement"): g.Placement = o.getGlobalPlacement().multiply(s.Placement) if False else g.Placement
            cands.append((o.Label, s))
    hits = [(l, s) for l, s in cands if dims(s.BoundBox) == want_dims]
    if label: hits = [(l, s) for l, s in hits if l == label] or hits
    say(f"  {path.split('/')[-1]}: {len(cands)} solids, {len(hits)} with dims {want_dims}:",
        [(l, round(s.Volume, 1)) for l, s in hits][:6])
    return hits[0][1] if hits else None

def compare(tag, stl_path, step_path, label=None):
    say(f"== {tag}")
    a = stl_solid(stl_path)
    say(f"  STL solid: valid {a.isValid()} vol {a.Volume:.1f} faces {len(a.Faces)} dims {dims(a.BoundBox)}")
    b = step_solid(step_path, a.Volume, label)
    if b is None: say("  no STEP solid within 5 % of the STL's volume"); return
    say(f"  STEP solid: dims {dims(b.BoundBox)} valid {b.isValid()} vol {b.Volume:.1f} {bb(b.BoundBox)}")
    a = orient(a, b)
    for name, d in (("STL - STEP", a.cut(b)), ("STEP - STL", b.cut(a))):
        big = [s for s in d.Solids if s.Volume > 0.5]
        say(f"  {name}: total {d.Volume:.1f} mm3 in {len(d.Solids)} solids; {len(big)} over 0.5 mm3:")
        for s in sorted(big, key=lambda s: -s.Volume)[:14]:
            say(f"     {s.Volume:8.2f}  {bb(s.BoundBox)}  dims {dims(s.BoundBox)}")
    a.exportStep(f"{OUT}/{tag}_stl_aligned.step"); b.exportStep(f"{OUT}/{tag}_step.step")

try:
    compare("9mm", UP + "/madmax-6bf670d/Carriage_MGN12H_9mm.stl", UP + "/MadMax_Core_v11_MGN12H-DB-9mm.step", "SOLID")
    compare("6mm", UP + "/madmax-6bf670d/Carriage_MGN12H.stl", UP + "/madmax-6bf670d/MadMax_Core_MGN12H_DB_AH_v11.step")
    say("DONE")
except Exception:
    say("ERROR", traceback.format_exc())
L.close()
