# vt350#330 (owner 2026-12-02: "yes FEM check"): which way should the tall, hooked dock bar end bracket print?
# A solid FEM treats the plastic as isotropic, but a print is weakest ACROSS its layers: the layer bond lets go long
# before the filament does. So this solves the bracket once and reads, per element, the normal stress across the layers
# for each print orientation:
#   "standing" (lite-86): floor on the bed, +Z up, layers split by szz;
#   "wall" (owner's line): the face on the upright on the bed, +X up for the left bracket, layers split by sxx.
# Supports: the face on the upright, bonded (the two M5s + T-nuts clamp it; the convention of onepiece_fem_fc.py).
# Loads (each 10 N; linear, so every stress scales with the load):
#   down: the bar's weight, half on the bar-top M5's head seat, half on the lip M5's bore (its shank in the lip);
#   forward (Y-): the bar pushed toward the printer's front, bearing on the lip's back face;
#   twist: forward at the docks' magnets, 60 mm below the bar's middle: the forward case plus its moment about X,
#     carried as a couple: the lip's lower half pushed forward (Y-), the bar-top M5's seat pushed back (Y+). A rough
#     stand-in for how the bar hands a twist over (no contact model), the same for both orientations.
# Result: per case and orientation, the 99.9th percentile of the elements' tensile stress across the layers (MPa per
# 10 N), where the top one is, and von Mises for reference -> <DWG_OUT>/fem/endbracket_fem.json.
#   ENDBRACKET_BREP=<endbracket-tall-left.brep> DWG_OUT=<dir> $APP freecadcmd $PWD/cad/studies/dock_end_bracket/endbracket_fem_fc.py
import os, sys, json, math, subprocess, time, traceback
R = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path.insert(0, os.path.join(R, "platform/fem"))
import FreeCAD, Part
import solid
V = FreeCAD.Vector
OUT = os.path.join(os.environ["DWG_OUT"], "fem"); os.makedirs(OUT, exist_ok=True)
CLMAX = float(os.environ.get("FEM_CLMAX", "1.0"))
MAT = {"E": 4000.0, "nu": 0.38}     # PET-GF, as onepiece_fem_fc.py; stresses don't depend on E
F = 10.0
TOL = 0.05
# lite-88 preview's dock bar (hook_space.txt): Y -95.53..-75.53, Z 479.30..499.30; the upright's face Y -110..-90
BAR_Y0, BAR_Y1, BAR_Z0, BAR_Z1 = -95.53, -75.53, 479.30, 499.30
UPR_Y0, UPR_Y1 = -110.0, -90.0
DOCK_DZ = 60.0                      # the docks' magnets below the bar's middle (the one pieces' plate, Z ~430)
log_f = open(os.path.join(OUT, "endbracket_fem.log"), "w")
def log(*a):
    s = " ".join(str(x) for x in a); log_f.write(s + "\n"); log_f.flush(); print(s, flush=True)

try:
    sh = Part.Shape(); sh.read(os.environ["ENDBRACKET_BREP"])
    ob = sh.optimalBoundingBox(); xf = ob.XMin             # the left bracket: the face on the upright at XMin
    log("bracket", round(sh.Volume, 1), "mm3, box", [round(v, 2) for v in (ob.XMin, ob.XMax, ob.YMin, ob.YMax, ob.ZMin, ob.ZMax)])
    brep = os.path.join(OUT, "endbracket.brep"); sh.exportBrep(brep)
    inp = os.path.join(OUT, "endbracket.inp")
    t = time.time()
    r = subprocess.run(["gmsh", brep, "-3", "-order", "2", "-setnumber", "Mesh.SecondOrderLinear", "1", "-clmax", str(CLMAX),
                        "-clmin", "0.02", "-format", "inp", "-o", inp], capture_output=True, text=True, timeout=600)
    open(os.path.join(OUT, "gmsh.log"), "w").write(r.stdout + r.stderr)
    m = solid.read_inp(open(inp).read())
    ns, sv = m.drop_slivers(1e-9)
    log(f"mesh: {len(m.nodes)} nodes, {len(m.elems)} {m.etype}, volume {m.volume():.0f} vs CAD {sh.Volume:.0f}, {ns} slivers, {time.time() - t:.0f} s")
    if abs(m.volume() - sh.Volume) > 0.01 * sh.Volume: raise RuntimeError("mesh volume off by more than 1 %")

    fixed = m.select(lambda x, y, z: abs(x - xf) < TOL and UPR_Y0 - TOL < y < UPR_Y1 + TOL)
    # the bar-top M5's head seat: the floor's top face, R 2.75..4.6 around its bore (centre from the bore's own face)
    zb = [f for f in sh.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 2.75) < 0.05 and abs(abs(f.Surface.Axis.z) - 1) < 1e-6]
    yb = [f for f in sh.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 2.75) < 0.05 and abs(abs(f.Surface.Axis.y) - 1) < 1e-6]
    if not zb or not yb: raise RuntimeError(f"bores not found: Z {len(zb)}, Y {len(yb)}")
    cz = zb[0].Surface.Center; cy = yb[0].Surface.Center
    ztop = max(v.Point.z for f in zb for v in f.Vertexes)
    seat = m.select(lambda x, y, z: abs(z - ztop) < TOL and 2.75 < math.hypot(x - cz.x, y - cz.y) < 4.6)
    lipb = m.select(lambda x, y, z: abs(math.hypot(x - cy.x, z - cy.z) - 2.75) < TOL and BAR_Y0 - 10.5 < y < BAR_Y0 + TOL)
    lipf = m.select(lambda x, y, z: abs(y - BAR_Y0) < TOL and BAR_Z0 - TOL < z < BAR_Z1 + TOL)          # the lip's back face, on the bar
    liplo = [n for n in lipf if m.nodes[n][2] < (BAR_Z0 + BAR_Z1) / 2]
    # the lip M5's head seat: the counterbore's floor (R 2.75..4.75, facing the front), where the screw pulls the lip
    # back when the bar is pushed rearward, away from the lip
    ycb = BAR_Y0 - 10.0 + 5.2          # the lip (10 thick) less the counterbore (5.2 deep): endbracket_tall_fc.LIP_T, CB_D
    cbs = m.select(lambda x, y, z: abs(y - ycb) < TOL and 2.9 < math.hypot(x - cy.x, z - cy.z) < 4.6)
    zbw = m.select(lambda x, y, z: abs(math.hypot(x - cz.x, y - cz.y) - 2.75) < TOL and BAR_Z1 - TOL < z < ztop + TOL)
    log(f"lip counterbore floor Y {ycb}, {len(cbs)} nodes; bar-top bore wall {len(zbw)}")
    log(f"fixed {len(fixed)}, seat {len(seat)}, lip bore {len(lipb)}, lip face {len(lipf)} (lower half {len(liplo)})")
    for nm, ids in (("fixed", fixed), ("seat", seat), ("lip bore", lipb), ("lip face", lipf), ("counterbore floor", cbs), ("bar-top bore", zbw)):
        if not ids: raise RuntimeError(f"no nodes for {nm}")
    zm = (BAR_Z0 + BAR_Z1) / 2
    # twist: F forward at DOCK_DZ below the bar's middle = F forward at the bar + a moment F * DOCK_DZ about X (the bar's
    # bottom swings forward), as a couple +-F*DOCK_DZ/arm on the lip's lower half (Y-) and the seat (Y+), arm = the Z
    # distance between them
    arm = ztop - (BAR_Z0 + zm) / 2
    fc = F * DOCK_DZ / arm
    cases = [{"name": "down", "loads": solid.spread(seat, (0, 0, -F / 2)) + solid.spread(lipb, (0, 0, -F / 2))},
             {"name": "forward", "loads": solid.spread(lipf, (0, -F, 0))},
             {"name": f"twist (forward {F:g} N at the docks, {DOCK_DZ:g} below the bar)",
              "loads": solid.spread(lipf, (0, -F, 0)) + solid.spread(liplo, (0, -fc, 0)) + solid.spread(seat, (0, fc, 0))},
             # rearward: the bar pulled back, away from the lip: the lip's M5 (its T-nut in the bar) pulls on the
             # counterbore's floor, and the bar-top M5's shank bears on its bore
             {"name": "rearward", "loads": solid.spread(cbs, (0, F / 2, 0)) + solid.spread(zbw, (0, F / 2, 0))},
             {"name": f"twist rearward ({F:g} N back at the docks, {DOCK_DZ:g} below the bar)",
              "loads": solid.spread(cbs, (0, F / 2 + fc, 0)) + solid.spread(zbw, (0, F / 2 - fc, 0))},
             # along the bar, away from the upright: both bar screws' shanks bear on their bores
             {"name": "along the bar (away from the upright)", "loads": solid.spread(lipb, (F / 2, 0, 0)) + solid.spread(zbw, (F / 2, 0, 0))}]
    log(f"twist couple: {fc:.1f} N over an arm of {arm:.1f} mm")
    t = time.time()
    steps = solid.run(solid.deck(m, MAT, fixed, cases, sorted(set(seat + lipf))), os.path.join(OUT, "ccx"), "ccx", "endbracket")
    log(f"solved in {time.time() - t:.0f} s")
    cent = {e: tuple(sum(m.nodes[n][i] for n in ns_[:4]) / 4 - (xf, 0, 0)[i] for i in range(3)) for e, ns_ in m.elems}
    ORI = {"standing (floor on the bed, lite-86)": 2, "wall (the face on the upright on the bed, owner's line)": 0}
    res = {"brep": os.path.basename(os.environ["ENDBRACKET_BREP"]), "volume_mm3": round(sh.Volume, 1), "clmax": CLMAX,
           "nodes": len(m.nodes), "elements": len(m.elems), "load_N": F, "dock_dz": DOCK_DZ, "cases": {}}
    def p999(vals):
        vs = sorted(vals); return vs[int(0.999 * (len(vs) - 1))]
    for c, st in zip(cases, steps):
        cr = {"vm_p999_MPa": round(p999(st["vm"].values()), 2), "orientations": {}}
        for on, k in ORI.items():
            sn = {e: v[k] for e, v in st["sn"].items()}
            top = max(sn.items(), key=lambda kv: kv[1])
            cr["orientations"][on] = {"across_layers_p999_MPa": round(p999(sn.values()), 2), "across_layers_max_MPa": round(top[1], 2),
                                      "max_at_from_upright_face": [round(v, 1) for v in cent[top[0]]]}
        res["cases"][c["name"]] = cr
        log(c["name"], json.dumps(cr))
    json.dump(res, open(os.path.join(OUT, "endbracket_fem.json"), "w"), indent=1)
    log("written", OUT)
except Exception:
    log(traceback.format_exc())
finally:
    os._exit(0)
