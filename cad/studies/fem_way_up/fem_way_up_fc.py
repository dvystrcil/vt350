# Would FEM choose a better way up than the workbench's suggestion? (vt350#448, #453) A study: no button, and the ranking stays as it is.
#
# Each part is solved once, with one step for each load. Then every way up that the workbench ranks (chain/orient.py) is scored by the hardest pull ACROSS
# its layers: n . S . n, with n the way up; only pulling (above 0) splits layers. The load and the part don't change with the way up, so one solve does for all.
#   score    the pull that only 0.1 % of the plastic goes over (by volume), leaving out what is within AWAY mm of where the part is held or
#            loaded: held stiffly and pushed at points, the peaks there come from the calculation. The worst load counts.
# First a bar with a known answer goes through the same code. If that is wrong, there are no results.
# It compares ways up. It doesn't say that a part holds: that needs the measured layer strength of your filament.
#
#   OUT=<dir> PARTS="hook holder" [TREE_HOLDER=<holder.FCStd>] [BREPS=<dir with bracket.brep, dock.brep>] $APP freecadcmd $PWD/cad/studies/fem_way_up/fem_way_up_fc.py
# holder: https://github.com/dvystrcil/3d-models (CC BY-NC 4.0). bracket, dock: the VT350's "Dock bar end bracket (left)" and "Dock Asembly, one piece with
# holder, slot 1 (L)", in the model's own axes. Their loads are the ones on record: dock_end_bracket/endbracket_fem_fc.py, dock_half_holder_concept/onepiece_fem_fc.py.
# SIZE_K=0.7 makes every mesh finer, to see how much the numbers depend on it. The findings are in the pull request.
import math, os, subprocess, sys, time, traceback

import FreeCAD as App, MeshPart, Part
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../../.."); sys.path[:0] = [os.path.join(ROOT, "platform/freecad-workbench"), os.path.join(ROOT, "platform/fem")]
import solid
from print_preflight.chain import orient, receipt as rc
OUT = os.environ["OUT"]; V = App.Vector; PROFILE = rc.load(os.path.join(ROOT, "cad/data/print-profile.json")); MAT = dict(E=2500.0, nu=0.35); AWAY = (3.0, 5.0); K = float(os.environ.get("SIZE_K", 1))
LOG = open(os.path.join(OUT, "fem_way_up.txt"), "a")


def say(*a): t = " ".join(map(str, a)); LOG.write(t + "\n"); LOG.flush(); print(t, flush=True)


def stresses(path, elems):
    """every step's stress at every integration point, from ccx's own file: [(element's row, 6 numbers)], as arrays"""
    row = {e: i for i, (e, _) in enumerate(elems)}; steps, on = [], False
    for line in open(path):
        f = line.split()
        if line.lstrip().startswith("stresses"): steps.append(([], [])); on = True
        elif on and len(f) == 8: steps[-1][0].append(row[int(f[0])]); steps[-1][1].append([float(x) for x in f[2:]])
        elif f and on and len(f) != 8: on = False
    return [(np.array(r), np.array(s)) for r, s in steps]


def mesh(name, sh, size, skin):
    """gmsh from the shape itself, or, where that hangs or makes elements inside out, FreeCAD's mesh of the skin, filled by gmsh (as onepiece_fem_fc.py)"""
    src, inp = os.path.join(OUT, name + (".geo" if skin else ".brep")), os.path.join(OUT, name + ".inp"); args = ["-clmax", str(size * K), "-clmin", "0.02"]
    if os.path.isfile(inp): os.remove(inp)
    if skin:
        stl = os.path.join(OUT, name + ".stl"); MeshPart.meshFromShape(Shape=sh, MaxLength=size * K).write(stl); args = []
        with open(src, "w") as f: f.write(f'Merge "{stl}";\nCoherence Mesh;\nSurface Loop(1) = {{1}};\nVolume(1) = {{1}};\n')
    else: sh.exportBrep(src)
    r = subprocess.run(["gmsh", src, "-3", "-order", "2", "-setnumber", "Mesh.SecondOrderLinear", "1", *args, "-format", "inp", "-o", inp], capture_output=True, text=True, timeout=60)
    if not os.path.isfile(inp): raise solid.SolidError("gmsh: " + (r.stdout + r.stderr)[-200:])
    with open(inp) as f: m = solid.read_inp(f.read())
    m.drop_slivers(1e-6)      # flat elements: ccx refuses them, and they carry nothing
    if abs(m.volume() - sh.Volume) > 0.01 * sh.Volume: raise solid.SolidError(f"mesh volume {m.volume():.0f}, part {sh.Volume:.0f}")
    return m


def solve(name, sh, size, held, cases):
    for skin in (False, True):
        try: return _solve(name, sh, size, held, cases, skin)
        except (solid.SolidError, subprocess.TimeoutExpired) as e: say(f"\n{name}: {'from its skin' if skin else 'from the shape'}: {str(e)[:160]}")
    raise RuntimeError(f"{name}: no mesh that solves")


def _solve(name, sh, size, held, cases, skin):
    """held: test(x, y, z) on the skin; cases: [(name, [(test, force)])]. -> (volumes, distance from what is held or loaded, stresses per case)"""
    t = time.time(); m = mesh(name, sh, size, skin); fixed = m.select(held); touched = set(fixed); steps = []
    for n, loads in cases:
        L = []
        for test, force in loads:
            ids = m.select(test)
            if not ids: raise RuntimeError(f"{n}: nothing there to load")
            touched |= set(ids); L += solid.spread(ids, force)
        steps.append(dict(name=n, loads=L))
    if not fixed: raise RuntimeError("nothing is held")
    solid.run(solid.deck(m, MAT, fixed, steps, fixed[:1]), OUT, "ccx", name); S = stresses(os.path.join(OUT, name + ".dat"), m.elems)
    mid = np.array([np.mean([m.nodes[n] for n in ns[:4]], axis=0) for _, ns in m.elems]); vol = np.array([abs(m.tet_volume(ns)) for _, ns in m.elems]); T = np.array([m.nodes[n] for n in touched]); far = np.concatenate([np.sqrt(((mid[i:i + 500, None] - T[None]) ** 2).sum(2)).min(1) for i in range(0, len(mid), 500)])
    say(f"\n{name}: {len(m.nodes)} nodes, {len(m.elems)} tetrahedra{' from its skin' if skin else ''}, held at {len(fixed)} nodes, {len(cases)} loads, {time.time() - t:.0f} s"); return vol, far, S


def pull(sol, up, away):
    """[the pull across the layers that 0.1 % of the plastic goes over, per load], N/mm2"""
    vol, far, S = sol; x, y, z = up; n = np.array([x * x, y * y, z * z, 2 * x * y, 2 * x * z, 2 * y * z]); out = []
    for row, s in S:
        v = np.maximum(s @ n, 0); ok = far[row] > away; v, w = v[ok], vol[row][ok]; o = np.argsort(-v); c = np.cumsum(w[o]); out.append(float(v[o][np.searchsorted(c, 0.001 * c[-1])]))
    return out


def bar():
    vol, far, S = sol = solve("bar", Part.makeBox(10, 10, 60), 3, lambda x, y, z: z < 1e-6, [("pulled", [(lambda x, y, z: z > 60 - 1e-6, (0, 0, 100))])]); got = [pull(sol, u, 15)[0] for u in ((0, 0, 1), (1, 0, 0))]
    say(f"known answer: standing {got[0]:.3f} (must be 1), lying {got[1]:.3f} (must be 0)")
    if abs(got[0] - 1) > 0.05 or got[1] > 0.05: raise RuntimeError("the bar with a known answer is wrong")


# ---- the parts: (shape, element size, held, loads, [stretch directions for the ranking], where those come from)
def hook():
    d = App.openDocument(os.path.join(ROOT, "platform/freecad-workbench/example/wall-hook.FCStd"), True); sh = d.getObject("Hook").Shape.copy(); thick = float(d.getObject("Params").get("THICK")); App.closeDocument(d.Name)
    ax = {(round(f.Surface.Center.x, 3), round(f.Surface.Center.z, 3), f.Surface.Radius) for f in sh.Faces if isinstance(f.Surface, Part.Cylinder) and abs(abs(f.Surface.Axis.y) - 1) < 1e-6}
    top = [f.BoundBox for f in sh.Faces if isinstance(f.Surface, Part.Plane) and f.normalAt(0, 0).z > 0.999 and abs(f.CenterOfMass.z - thick) < 1e-6][0]
    return [("hook", sh, 1.5, lambda x, y, z: any(abs(math.hypot(x - a, z - c) - r) < 0.02 for a, c, r in ax), [("a bag of 5 kg on the arm", [(lambda x, y, z: abs(z - thick) < 1e-4 and top.YMin <= y <= top.YMax, (0, 0, -50))])], [(0, 1, 0), (0, 0, 1)], "its print note")]


def holder():
    """how it is held and loaded isn't on record. Assumed: the tongue is held, and the load is at the foot under the tip"""
    d = App.openDocument(os.environ["TREE_HOLDER"], True); sh = next(o for o in d.Objects if o.isDerivedFrom("PartDesign::Body")).Shape.copy(); App.closeDocument(d.Name); b = sh.BoundBox
    foot = lambda x, y, z: z < b.ZMin + 0.02; way = lambda n, *f: (n, [(foot, f)])
    return [("holder", sh, 3.0, lambda x, y, z: x < -96.0 and abs(y) > 1.3, [way("the floor pushes the foot up, 50 N", 0, 0, 50), way("a weight pulls the tip down, 50 N", 0, 0, -50), way("the foot is pushed sideways, 50 N", 0, 50, 0), way("up 50 N and sideways 10 N", 0, 10, 50)],
             [(1, 0, 0)], "ASSUMED: an arm that bends along its length", True)]


def brep(n): s = Part.Shape(); s.read(os.path.join(os.environ["BREPS"], n + ".brep")); return max(s.Solids, key=lambda x: x.Volume)


def bracket():
    """the numbers and load cases of dock_end_bracket/endbracket_fem_fc.py, 10 N each"""
    sh = brep("bracket"); xf = sh.optimalBoundingBox().XMin; F = 10.0; y0, z0, z1 = -95.53, 479.30, 499.30; zm = (z0 + z1) / 2; bore = lambda k: [f for f in sh.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 2.75) < 0.05 and abs(abs(f.Surface.Axis[k]) - 1) < 1e-6]
    zb = bore(2); cz, cy = zb[0].Surface.Center, bore(1)[0].Surface.Center; ztop = max(v.Point.z for f in zb for v in f.Vertexes); ycb = y0 - 10 + 5.2; fc = F * 60 / (ztop - (z0 + zm) / 2)
    seat = lambda x, y, z: abs(z - ztop) < 0.05 and 2.75 < math.hypot(x - cz.x, y - cz.y) < 4.6; lipb = lambda x, y, z: abs(math.hypot(x - cy.x, z - cy.z) - 2.75) < 0.05 and y0 - 10.5 < y < y0 + 0.05; lipf = lambda x, y, z: abs(y - y0) < 0.05 and z0 - 0.05 < z < z1 + 0.05
    lo = lambda x, y, z: lipf(x, y, z) and z < zm; cbs = lambda x, y, z: abs(y - ycb) < 0.05 and 2.9 < math.hypot(x - cy.x, z - cy.z) < 4.6; zbw = lambda x, y, z: abs(math.hypot(x - cz.x, y - cz.y) - 2.75) < 0.05 and z1 - 0.05 < z < ztop + 0.05
    cases = [("the bar's weight", [(seat, (0, 0, -F / 2)), (lipb, (0, 0, -F / 2))]), ("bar pushed forward", [(lipf, (0, -F, 0))]), ("bar twisted forward", [(lipf, (0, -F, 0)), (lo, (0, -fc, 0)), (seat, (0, fc, 0))]), ("bar pulled back", [(cbs, (0, F / 2, 0)), (zbw, (0, F / 2, 0))]),
             ("bar twisted back", [(cbs, (0, F / 2 + fc, 0)), (zbw, (0, F / 2 - fc, 0))]), ("along the bar", [(lipb, (F / 2, 0, 0)), (zbw, (F / 2, 0, 0))])]
    return [("bracket", sh, 1.5, lambda x, y, z: abs(x - xf) < 0.05 and -110.05 < y < -89.95, cases, [], "loads on record, but no stretch directions")]


def dock():
    """the numbers and load cases of dock_half_holder_concept/onepiece_fem_fc.py, 10 N on the three magnet hooks together"""
    sh = brep("dock"); F = 10.0; hooks = {(round(f.Surface.Center.y, 2), round(f.Surface.Center.z, 2)) for f in sh.Faces if isinstance(f.Surface, Part.Cylinder) and abs(abs(f.Surface.Axis.x) - 1) < 1e-6 and abs(f.Surface.Radius - 3.65) < 0.01}; say("dock hooks", sorted(hooks))
    held = lambda x, y, z: (abs(y + 95.53) < 0.05 and 479.25 < z < 499.35) or (abs(z - 499.30) < 0.05 and -95.6 < y < -75.4); at = lambda x, y, z: any(math.hypot(y - a, z - c) < 6 for a, c in hooks)
    return [("dock", sh, 2.0, held, [("the head's weight", [(at, (0, 0, -F))]), ("pulled off the magnets, one way", [(at, (F, 0, 0))]), ("the other way", [(at, (-F, 0, 0))]), ("to the front", [(at, (0, -F, 0))])], [], "loads on record, but no stretch directions")]


def compare(name, sh, size, held, cases, stretch, why, apart=False):
    """apart: the loads are different guesses, so each is judged alone; else the worst one counts"""
    sol = solve(name, sh, size, held, cases); tris = orient.triangles(sh); got = orient.rank(tris, stretch, float(PROFILE["teardrop"]["overhang_deg"]), PROFILE["bed_mm"]); say(f"  stretch directions: {stretch or 'none'} ({why})")
    for w in got: w["pull"] = [pull(sol, w["up"], a) for a in AWAY]
    for label, js in [(c[0], [j]) for j, c in enumerate(cases)] if apart else [("the worst of: " + ", ".join(c[0] for c in cases), range(len(cases)))]:
        for w in got: w["worst"] = [max(p[j] for j in js) for p in w["pull"]]
        ok = [w for w in got if w["stands"] and w["fits"]]; best = min(ok, key=lambda w: round(w["worst"][0], 4)); first = got[0]; say(f"  {label}")
        for i, w in enumerate(got): say("  {:>2} up {:<22} across {}  smallest layer {:>5.0f}  overhang {:>5.0f}  {}  pull {:.3f} ({:.3f} beyond 5 mm){}{}{}".format(i + 1, str(tuple(round(x, 2) + 0.0 for x in w["up"])), w["across"], w["weakest"], w["overhang"], "stands" if w["stands"] and w["fits"] else "no    ", *w["worst"], "  " + str([round(p, 3) for p in w["pull"][0]]) if len(js) > 1 else "", "  <- suggested" if w is first else "", "  <- FEM's best" if w is best else ""))
        say(f"  suggested {first['worst'][0]:.3f}, best {best['worst'][0]:.3f} N/mm2: {first['worst'][0] / max(best['worst'][0], 1e-9):.1f} times")


ok = False
try:
    bar()
    for p in os.environ["PARTS"].split():
        for c in globals()[p](): compare(*c)
    ok = True
except Exception: say(traceback.format_exc())
say("fem_way_up:", "OK" if ok else "FAILED"); sys.stdout.flush(); os._exit(0 if ok else 1)
