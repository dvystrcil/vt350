# (lite-88, vt350#330) EXPLODE=0|1 SLOT=1 VT350_MODEL=<lite-88 FCStd> VT350_RENDER_OUT=<dir> $APP freecadcmd <this>; then
# platform/render/render.py. A single dock in one piece (keyslot plate + holder) on the bar (cropped): exploded, the
# part slides off the bar's end along X (its leg rings the bar, so that is how it goes on), the front M5 pulls out
# forward, the top M5 up, the T-nuts back out of the bar's slots. Read-only.
import FreeCAD, Part, Mesh, MeshPart, os, sys, json, time, traceback
_R = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(_R, "platform/render"), os.path.join(_R, "platform/freecad")]
import colours
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
MODEL = os.environ["VT350_MODEL"]; OUT = os.environ["VT350_RENDER_OUT"]; K = float(os.environ.get("EXPLODE", "1"))
SLOT = int(os.environ.get("SLOT", "1"))
os.makedirs(OUT, exist_ok=True)
logf = open(os.path.join(OUT, "export.log"), "w"); t0 = time.time()
def log(*a): logf.write(f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a) + "\n"); logf.flush()
GREEN, WHITE, STEEL, BLACK = (0.30, 0.45, 0.24), (0.90, 0.89, 0.87), (0.62, 0.63, 0.66), (0.08, 0.08, 0.09)
OFF = -1 if SLOT != 5 else 1            # the side the part slides off: toward its own bar end
PARTS = {
    "bar": (["2020 dock bar"], V(0, 0, 0), GREEN, "Aluminum", "frame"),
    "dock": ([f"Dock Asembly, one piece with holder, slot {SLOT} "], V(OFF * 70, 0, 0), WHITE, "PET-GF", None),
    "m5_front": ([f"M5x10 SHCS (ISO 4762), dock slot {SLOT} front"], V(OFF * 70, -45, 0), STEEL, "Steel-Generic", None),
    "m5_top": ([f"M5x10 SHCS (ISO 4762), dock slot {SLOT} top"], V(OFF * 70, 0, 45), STEEL, "Steel-Generic", None),
    "nut_front": ([f"M5 drop-in T-nut, dock slot {SLOT} front"], V(0, 22, 0), BLACK, "Steel-Generic", None),
    "nut_top": ([f"M5 drop-in T-nut, dock slot {SLOT} top"], V(0, 0, -22), BLACK, "Steel-Generic", None),
}
try:
    d = FreeCAD.openDocument(MODEL); log("opened", MODEL)
    cmap = colours.load(os.path.join(_R, "cad/render/colours.json"))
    scene = {"model": os.path.basename(MODEL) + f" (single dock slot {SLOT})", "buckets": {}, "lights": [], "camera": None, "roles": cmap["roles"]}
    dk = [o for o in d.Objects if is_leaf(o) and o.Label.startswith(PARTS["dock"][0][0])]
    if not dk: raise RuntimeError(f"no {PARTS['dock'][0][0]!r}")
    db = gshape(dk[0]).BoundBox
    for k, (labs, mv, col, mat, role) in PARTS.items():
        objs = [o for o in d.Objects if is_leaf(o) and any(o.Label.startswith(l) for l in labs)]
        if not objs: raise RuntimeError(f"{k}: nothing labelled {labs}")
        m = Mesh.Mesh()
        for o in objs:
            s = gshape(o)
            if k == "bar": s = s.common(Part.makeBox(db.XLength + 110, 60, 60, V(db.XMin - 55 + (0 if K else 30), db.YMin - 10, db.ZMax - 50)))
            s = s.copy(); s.translate(mv * K)
            m.addMesh(MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False))
        m.write(os.path.join(OUT, k + ".stl"))
        scene["buckets"][k] = {"color": col, "material": mat, "transparency": 0.0, "n": len(objs), "role": role, "facets": m.CountFacets, "labels": labs}
        log(f"{k}: {len(objs)} objects, moved {tuple(mv * K)}")
    c = db.Center + V(OFF * 35 * K, 0, 0)
    f = 1.0 if K else 0.8
    inner = -OFF                         # the pad side looks away from the part's own bar end
    scene["views"] = [
        {"name": "front", "pos": [c.x + inner * 120 * f, c.y - 420 * f, c.z + 140 * f], "look": [c.x, c.y, c.z], "lens_mm": 50},
        {"name": "pad_side", "pos": [c.x + inner * 420 * f, c.y + 90 * f, c.z + 120 * f], "look": [c.x, c.y, c.z], "lens_mm": 50},
        {"name": "rear", "pos": [c.x - inner * 200 * f, c.y + 400 * f, c.z + 200 * f], "look": [c.x, c.y, c.z], "lens_mm": 50, "light_turn_deg": 180 if SLOT != 5 else 0},   # the key light behind for the left docks; slot 5's mirror is lit as it is (its rear came out dark, 2026-12-02)
        {"name": "top", "pos": [c.x + inner * 100 * f, c.y - 200 * f, c.z + 480 * f], "look": [c.x, c.y, c.z], "lens_mm": 50},
    ]
    json.dump(scene, open(os.path.join(OUT, "scene.json"), "w"), indent=1)
    log("done")
except Exception: log("FAILED\n" + traceback.format_exc())
finally: logf.close(); os._exit(0)
