# vt350#330: FEM of the single dock, one piece (onepiece_fc.py) against lite-86's screwed dock (the bracket plus the
# keyslot plate), so the one piece can be cut to the least plastic at the same stiffness (owner 2026-12-01).
# Each part is meshed by gmsh (second-order tetrahedra) and solved by CalculiX through platform/fem/solid.py.
#   Supports: the faces that bear on the 2020 dock bar (the front plate's back on the bar's front face, the cap's
#     underside on its top), bonded. lite-86's bracket and plate are fused into one solid: its 8 M3 screws taken as
#     perfectly stiff, which flatters it, so the one piece must at least match it.
#   Loads: the head hangs on three screw heads, one in each keyslot, at the magnet holes. Each load case puts 10 N
#     (a 0.40 kg head at about 2.5 g) on the skin within HOOK_R of the three hooks' axes, shared equally: down (Z-),
#     out toward the head (pulling it off the magnets, along the bar), and Y- (toward the printer's front).
#   Result: each hook's mean displacement along the load, the peak von Mises stress, and the strain energy per zone
#     (where the material works), to <out>/fem/onepiece_fem.json.
#   VT350_MODEL=<lite-N FCStd> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_half_holder_concept/onepiece_fem_fc.py
#   FEM_CLMAX (mm, default 1.5) sets the mesh size; FEM_VARIANTS=screwed,onepiece picks the parts.
import os, sys, json, math, subprocess, time
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.environ.get("VT350_REPO", "/home/dan/Code/vt350"), "cad/studies/dock_half_holder_concept")
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))), "platform/fem"))
os.environ["ONEPIECE_AS_LIB"] = "1"
import FreeCAD, Part, MeshPart
import onepiece_fc as op
import solid
hh = op.hh
V = FreeCAD.Vector
OUT = os.path.join(hh.S, "fem"); os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "onepiece_fem.log"), "w")
def log(*a):
    LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()

CLMAX = float(os.environ.get("FEM_CLMAX", "1.5"))
GMSH_TIMEOUT = 300
HOOK_R = 6.0                    # the load patch's radius around each hook's axis (the keyslot's head channel and lip),
                                # behind the keel's back face only (the upper hook is 4.3 from it), the same for every part
F = 10.0                        # N per load case, all three hooks together
MAT = {"E": 4000.0, "nu": 0.38}     # PET-GF (owner: everything in the chamber), about 4 GPa; ratios don't depend on it
s, B, xo = op.s, op.B, op.xo
TOL = 0.02

# the three hooks: the magnet holes (R 3.65, along X) in the keyslot plate, where the parked screw heads sit
hooks = []
for f in op.plate.Faces:
    sf = f.Surface
    if isinstance(sf, Part.Cylinder) and abs(abs(sf.Axis.x) - 1) < 1e-6 and abs(sf.Radius - 3.65) < 0.01:
        c = (round(sf.Center.y, 2), round(sf.Center.z, 2))
        if c not in hooks: hooks.append(c)
hooks.sort(key=lambda c: (-c[1], c[0]))
log("hooks (y, z):", hooks)

# the reference: the screwed dock as the model has it since lite-86, its cast bracket fused to the keyslot plate with
# the plate's 8 M3 heat-set holes filled (op.plate_f: the heat-sets and screws fill them, and the fuse takes the screws
# as perfectly stiff anyway; left open, the tongue covers the holes' chamfer cones and the fuse cuts one into a sliver
# gmsh can't mesh).
# The model's own cast bracket can't be meshed: lite-86's cast routine left a 0.32 mm2 face that folds over itself
# (vt350#357) and a 0.04 mm edge beside it, and gmsh fails there at any element size; healing, defeaturing, patching the
# face, mesh repair and box patches all failed too (LESSONS.md). So the bracket is rebuilt here with lite-86's own
# routine (cad/passes/lite86_dock_cast.py, cast()) from its lite-85 source and the same neighbours. That reproduces the
# model's bracket to the mm3. Where a face comes out folded, it is rebuilt once more, skipping the edge treatments within
# FOLD_SKIP of that face: one corner stays square (slot 1: 8 mm3 less, 0.08 %).
FOLD_SKIP = 2.0
REF_SRC = os.environ.get("FEM_REF_SRC", os.path.expanduser("~/Documents/VT350/vt350-lite-85.FCStd"))
def cast_bracket():
    os.environ["LITE86_AS_LIB"] = "1"
    _r = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
    sys.path[:0] = [os.path.join(_r, "cad/passes"), os.path.join(_r, "platform/freecad")]
    import lite86_dock_cast as L, meshcheck
    lab = L.SIDE[{1: 0, 2: 1, 5: 2}[op.SLOT]]
    d_ = FreeCAD.openDocument(REF_SRC)
    lv = [o for o in d_.Objects if hh.is_leaf(o)]
    src = next(o for o in lv if o.Label == lab); sh = hh.gshape(src).copy()
    g = FreeCAD.BoundBox(sh.BoundBox); g.enlarge(L.NEAR); nb = []
    for o in lv:
        if o is src: continue
        try:
            s_ = hh.gshape(o)
            if not s_.isNull() and s_.BoundBox.intersect(g): nb.append(s_.copy())
        except Exception: pass
    FreeCAD.closeDocument(d_.Name)
    out, info = L.cast(sh, L.UP[lab], nb)
    fold = meshcheck.folded_faces(out)
    note = f"cast from {os.path.basename(REF_SRC)} with {len(nb)} neighbours: {out.Volume:.1f} mm3, folded faces {len(fold)}"
    if fold:
        Pm = L.to_print(L.UP[lab])
        pts = [L.rigid(Part.Vertex(out.Faces[i].BoundBox.Center), Pm).Point for i, *_ in fold]
        near = lambda e: any(e.distToShape(Part.Vertex(p_))[0] < FOLD_SKIP for p_ in pts)
        of, oc, opc = L.fillet_each, L.chamfer_each, L.pc.chamfer
        L.fillet_each = lambda cur, items, info, kind: of(cur, [(e, r) for e, r in items if not near(e)], info, kind)
        L.chamfer_each = lambda cur, edges, dd, info: oc(cur, [e for e in edges if not near(e)], dd, info)
        L.pc.chamfer = lambda shape, up, bottom, top, step, force=None, leave=None: opc(
            shape, up, bottom, top, step, force=force, leave=lambda e: (leave(e) if leave else False) or near(e))
        try: out2, info = L.cast(sh, L.UP[lab], nb)
        finally: L.fillet_each, L.chamfer_each, L.pc.chamfer = of, oc, opc
        fold2 = meshcheck.folded_faces(out2)
        note += f"; rebuilt skipping edges within {FOLD_SKIP} of them: {out2.Volume:.1f} mm3, folded {len(fold2)}, failed {info['failed']}"
        if fold2 or not out2.isValid(): raise RuntimeError("the reference bracket still folds: " + note)
        out = out2
    return out, note
old, ref_note = cast_bracket()
REF_FROM = "lite-86 cast routine on " + os.path.basename(REF_SRC)
log("reference bracket:", ref_note)
screwed = old.fuse(op.plate_f).removeSplitter()
log(f"screwed (bracket + plate, holes filled) fused: solids", len(screwed.Solids), "volume", round(screwed.Volume, 1),
    "(bracket", round(old.Volume, 1), "+ plate", round(op.plate.Volume, 1), ")")
# FEM_CUTS='[[u0, u1, y0, y1, z0, z1], ...]': boxes in the part's frame (u from the outer face, y' back from the front
# face, z' up from the plate's foot) taken out of the one piece: a quick look at what a pocket would cost in stiffness
# before anyone draws it properly
onepiece = op.part
for c in json.loads(os.environ.get("FEM_CUTS", "[]")):
    u0, u1, y0, y1, z0, z1 = c
    onepiece = onepiece.cut(hh.box(op.X(u0), op.X(u1), op.YF + y0, op.YF + y1, op.Z0 + z0, op.Z0 + z1))
# FEM_ADDS: boxes the same way, fused on: a quick look at what a rib would buy. Each is clipped to the part's two
# outlines (op.PF, op.PS: the front and side views), so a box never pokes past the part's silhouette
# (a 7th value of 1 skips the side outline: for material past it, such as a leg behind the bar)
for c in json.loads(os.environ.get("FEM_ADDS", "[]")):
    u0, u1, y0, y1, z0, z1 = c[:6]
    b_ = hh.box(op.X(u0), op.X(u1), op.YF + y0, op.YF + y1, op.Z0 + z0, op.Z0 + z1).common(op.PF)
    onepiece = onepiece.fuse(b_ if len(c) > 6 and c[6] else b_.common(op.PS))
onepiece = onepiece.removeSplitter()
VARIANTS = {"screwed": screwed, "onepiece": onepiece}
ZONES = {   # where the strain energy is: by the element's centroid, in the part's own frame (u from the outer face,
            # y' back from the front face, z' up from the foot)
    "front plate + cap (on the bar)": lambda u, y, z: z > op.FRONT_Z0 - op.Z0,
    "keel (in front of the plate)": lambda u, y, z: y < op.KEEL_BACK - op.YF,
    "plate": lambda u, y, z: True,
}


def frame_uyz(x, y, z):
    return (s * (x - xo), y - op.YF, z - op.Z0)


def gmsh(name, src, args, route):
    inp = os.path.join(OUT, name + ".inp")
    if os.path.isfile(inp): os.remove(inp)
    # SecondOrderLinear: mid-side nodes halfway along straight edges, not snapped onto curved faces (snapped, elements
    # at small fillets turned inside out)
    try:    # gmsh can hang on a B-rep (one cut variant: 18 min at 100 % CPU, no output); the skin route follows
        r = subprocess.run(["gmsh", src, "-3", "-order", "2", "-setnumber", "Mesh.SecondOrderLinear", "1"] + args +
                           ["-format", "inp", "-o", inp], capture_output=True, text=True, timeout=GMSH_TIMEOUT)
    except subprocess.TimeoutExpired:
        return None, f"gmsh still running after {GMSH_TIMEOUT} s"
    open(os.path.join(OUT, f"{name}.{route}.gmsh.log"), "w").write(r.stdout + r.stderr)
    if r.returncode or not os.path.isfile(inp): return None, f"gmsh rc {r.returncode}"
    try: m = solid.read_inp(open(inp).read())
    except solid.SolidError as e: return None, str(e)[:40]
    ns, sv = m.drop_slivers(1e-9)       # flat tets at tiny CAD faces (1e-14 mm3 seen): ccx rejects them
    mv = m.volume()
    if abs(mv - VOL[name]) > 0.01 * VOL[name]: return None, f"mesh volume {mv:.0f} vs CAD {VOL[name]:.0f}"
    return m, f"{len(m.nodes)} nodes, {len(m.elems)} {m.etype}, volume {mv:.0f} vs CAD {VOL[name]:.0f}, {ns} slivers dropped ({sv:.1e} mm3)"


VOL = {}
def mesh(name, sh):
    """gmsh from the B-rep, or, where that fails, FreeCAD's skin mesh (Mefisto, triangles about CLMAX long) filled by
    gmsh. Neither works on both parts: the B-rep left zero-volume slivers on the one piece's small fillets, and
    Mefisto's skin of the screwed dock doesn't close. Each mesh must match the CAD's volume within 1 %."""
    VOL[name] = sh.Volume
    brep = os.path.join(OUT, name + ".brep"); sh.exportBrep(brep)
    t = time.time()
    # clmin 0.02: the cast rounds have edges down to 0.04 mm, and gmsh can't close a face's 1D mesh around an edge much
    # shorter than its smallest element (it only refines where the geometry needs it)
    m, why = gmsh(name, brep, ["-clmax", str(CLMAX), "-clmin", "0.02"], "brep")
    route = "B-rep"
    if m is None:
        log(f"{name}: B-rep mesh refused ({why}); skin route")
        stl = os.path.join(OUT, name + ".stl"); geo = os.path.join(OUT, name + ".geo")
        MeshPart.meshFromShape(Shape=sh, MaxLength=CLMAX).write(stl)
        # Coherence merges the skin's duplicate points along face seams, so its triangles close into one surface loop
        open(geo, "w").write(f'Merge "{stl}";\nCoherence Mesh;\nSurface Loop(1) = {{1}};\nVolume(1) = {{1}};\n')
        m, why = gmsh(name, geo, [], "skin"); route = "skin"
        if m is None: raise RuntimeError(f"{name}: no usable mesh ({why})")
    log(f"{name}: mesh ({route}) {why}, {time.time() - t:.0f} s; skin {len(m.skin)}")
    MESHED[name] = route
    return m


MESHED = {}
R = {"reference_bracket_from": REF_FROM, "reference_bracket_note": ref_note, "params": json.loads(os.environ.get("ONEPIECE_PARAMS", "{}")), "cuts": json.loads(os.environ.get("FEM_CUTS", "[]")), "adds": json.loads(os.environ.get("FEM_ADDS", "[]")), "slot": op.SLOT, "clmax": CLMAX, "load_N": F, "material": MAT, "hook_r": HOOK_R, "hooks_yz": hooks, "variants": {}}
CASES = [("down (Z-)", (0, 0, -F)), ("X, off the magnets toward the head (along the bar)", (s * F, 0, 0)), ("Y-, toward the printer's front", (0, -F, 0))]
def solve(name):
    sh = VARIANTS[name]
    m = mesh(name, sh)
    fixed = m.select(lambda x, y, z: (abs(y - B.YMin) < TOL and B.ZMin - TOL < z < B.ZMax + TOL)
                     or (abs(z - B.ZMax) < TOL and B.YMin - TOL < y < B.YMax + TOL))
    pads = [m.select(lambda x, y, z, c=c: math.hypot(y - c[0], z - c[1]) < HOOK_R and y > op.KEEL_BACK + 0.1) for c in hooks]
    log(f"{name}: fixed nodes {len(fixed)}; hook patches {[len(p) for p in pads]}")
    allpad = sorted(set(n for p in pads for n in p))
    cases = [{"name": cn, "loads": solid.spread(allpad, vec)} for cn, vec in CASES]
    t = time.time()
    steps = solid.run(solid.deck(m, MAT, fixed, cases, allpad), os.path.join(OUT, name), os.environ.get("CCX", "ccx"), name)
    log(f"{name}: solved in {time.time() - t:.0f} s")
    cent = {e: frame_uyz(*[sum(m.nodes[n][i] for n in ns[:4]) / 4 for i in range(3)]) for e, ns in m.elems}
    res = {"volume_cm3": round(sh.Volume / 1000, 2), "mesh_route": MESHED[name], "nodes": len(m.nodes), "elements": len(m.elems), "fixed_nodes": len(fixed), "cases": {}}
    for (cn, vec), st in zip(CASES, steps):
        per = [round(1000 * solid.mean_disp(st, p, vec), 2) for p in pads]
        etot = sum(st["energy"].values()); zones = {}
        for e, en in st["energy"].items():
            for zn, fn in ZONES.items():
                if fn(*cent[e]): zones[zn] = zones.get(zn, 0.0) + en; break
        # the peak von Mises sits at a sharp re-entrant corner and grows as the mesh is refined (a singularity: 45 then
        # 280 MPa on the screwed dock at 1.0 mm): report the 99.9th percentile of the elements' peaks, and where the top
        # one is
        vs = sorted(st["vm"].values()); p999 = vs[int(0.999 * (len(vs) - 1))]
        top = sorted(st["vm"].items(), key=lambda kv: -kv[1])[:1]
        res["cases"][cn] = {"hook_um": per, "mean_um": round(1000 * solid.mean_disp(st, allpad, vec), 2),
                            "k_N_per_mm": round(F / solid.mean_disp(st, allpad, vec), 1),
                            "vm_p999_MPa": round(p999, 2), "vm_max_MPa": round(top[0][1], 2), "vm_max_at_uyz": [round(c, 1) for c in cent[top[0][0]]],
                            "energy_Nmm": round(etot, 5), "energy_share": {k: round(v / etot, 3) for k, v in zones.items()}}
        log(f"  {cn}: hooks {per} um, k {res['cases'][cn]['k_N_per_mm']} N/mm, vm 99.9 % {p999:.2f} MPa, max {top[0][1]:.2f} at {res['cases'][cn]['vm_max_at_uyz']}")
    # each element's centroid and energy density under the down case, for the energy maps
    st = steps[0]; vol = {}
    for e, ns in m.elems:
        a, b, c, d = (m.nodes[n] for n in ns[:4])
        u_ = [b[i] - a[i] for i in range(3)]; w_ = [c[i] - a[i] for i in range(3)]; t_ = [d[i] - a[i] for i in range(3)]
        vol[e] = abs(u_[0] * (w_[1] * t_[2] - w_[2] * t_[1]) - u_[1] * (w_[0] * t_[2] - w_[2] * t_[0]) + u_[2] * (w_[0] * t_[1] - w_[1] * t_[0])) / 6
    json.dump({"elems": [[round(c, 2) for c in cent[e]] + [round(vol[e], 4)] + [steps[k]["energy"].get(e, 0.0) for k in range(len(CASES))]
                         for e, _ in m.elems], "cases": [cn for cn, _ in CASES]}, open(os.path.join(OUT, name + ".energy.json"), "w"))
    R["variants"][name] = res


import traceback
ok = True
for name in os.environ.get("FEM_VARIANTS", "screwed,onepiece").split(","):
    try:
        solve(name)
    except Exception:
        log(f"{name}: FAILED\n" + traceback.format_exc()); ok = False
json.dump(R, open(os.path.join(OUT, "onepiece_fem.json"), "w"), indent=1)
log("onepiece_fem: OK" if ok else "onepiece_fem: FAILED")
LOG.close()
