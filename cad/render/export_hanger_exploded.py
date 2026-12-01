# (lite-86 / lite-87, vt350#330) EXPLODE=0|1 VT350_MODEL=<lite-87 FCStd> VT350_RENDER_OUT=<dir> $APP freecadcmd <this>; then
# platform/render/render.py. The slots 3+4 hanger assembly: the bar (cropped) and the hanger stay; slot 3's plate moves
# -X and slot 4's +X off the tongue; the 8 M3x10 pull out on slot 3's side; the front M5s forward, the top M5 up, the
# T-nuts back out of the bar's slots. Read-only.
import FreeCAD, Part, Mesh, MeshPart, os, sys, json, time, traceback
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "/home/dan/Code/vt350/cad/render"
_R = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(_R, "platform/render"), os.path.join(_R, "platform/freecad")]
import colours
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
MODEL = os.environ["VT350_MODEL"]; OUT = os.environ["VT350_RENDER_OUT"]; K = float(os.environ.get("EXPLODE", "1"))
os.makedirs(OUT, exist_ok=True)
logf = open(os.path.join(OUT, "export.log"), "w"); t0 = time.time()
def log(*a): logf.write(f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a) + "\n"); logf.flush()
GREEN, WHITE, PALE, STEEL, BLACK = (0.30, 0.45, 0.24), (0.90, 0.89, 0.87), (0.78, 0.84, 0.90), (0.62, 0.63, 0.66), (0.08, 0.08, 0.09)
# bucket: (label prefixes, move (mm), colour, material, role)
PARTS = {
    "bar": (["2020 dock bar"], V(0, 0, 0), GREEN, "Aluminum", "frame"),
    "hanger": (["Dock pair hanger slots 3+4"], V(0, 0, 0), WHITE, "PET-GF", None),
    "plate3": (["Dock Asembly, pair slot 3 (R)"], V(-45, 0, 0), PALE, "PET-GF", None),
    "plate4": (["Dock Asembly, standoff pads left Dock slot 4 (L)"], V(45, 0, 0), PALE, "PET-GF", None),
    "m3": (["M3x10 SHCS (ISO 4762), slot 3+4 pair"], V(-90, 0, 0), STEEL, "Steel-Generic", None),
    "m5_front": (["M5x10 SHCS (ISO 4762), pair hanger front"], V(0, -40, 0), STEEL, "Steel-Generic", None),
    "m5_top": (["M5x10 SHCS (ISO 4762), pair hanger top"], V(0, 0, 40), STEEL, "Steel-Generic", None),
    "nuts_front": (["M5 drop-in T-nut, pair hanger front"], V(0, 25, 0), BLACK, "Steel-Generic", None),
    "nut_top": (["M5 drop-in T-nut, pair hanger top"], V(0, 0, -25), BLACK, "Steel-Generic", None),
}
try:
    d = FreeCAD.openDocument(MODEL); log("opened", MODEL)
    cmap = colours.load(os.path.join(_R, "cad/render/colours.json"))
    scene = {"model": os.path.basename(MODEL) + " (slots 3+4 hanger)", "buckets": {}, "lights": [], "camera": None, "roles": cmap["roles"]}
    for k, (labs, mv, col, mat, role) in PARTS.items():
        objs = [o for o in d.Objects if is_leaf(o) and any(o.Label.startswith(l) for l in labs)]
        if not objs: raise RuntimeError(f"{k}: nothing labelled {labs}")
        m = Mesh.Mesh()
        for o in objs:
            s = gshape(o)
            if k == "bar": s = s.common(Part.makeBox(150, 60, 60, V(-280, -120, 460)))
            s = s.copy(); s.translate(mv * K)
            m.addMesh(MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False))
        m.write(os.path.join(OUT, k + ".stl"))
        scene["buckets"][k] = {"color": col, "material": mat, "transparency": 0.0, "n": len(objs), "role": role, "facets": m.CountFacets, "labels": labs}
        log(f"{k}: {len(objs)} objects, moved {tuple(mv * K)}")
    # front: nearly head-on (from -Y, a little left and above) so the front M5s, pulled out along -Y, stand in front
    # of the plate instead of beside it; exploded spans ~220 mm in X (the M3s at -90) and ~150 in Z
    c = V(-230 if K else -202.4, -85, 450 if K else 445); f = 1.0 if K else 1.15
    scene["views"] = [
        {"name": "front", "pos": [c.x - 170 * f, c.y - 520 * f, c.z + 150 * f], "look": [c.x, c.y, c.z], "lens_mm": 50},
        {"name": "rear", "pos": [c.x + 330 * f, c.y + 430 * f, c.z + 180 * f], "look": [c.x, c.y, c.z], "lens_mm": 50, "light_turn_deg": 180},
        {"name": "top", "pos": [c.x - 120 * f, c.y - 260 * f, c.z + 520 * f], "look": [c.x, c.y, c.z], "lens_mm": 50},
    ]
    json.dump(scene, open(os.path.join(OUT, "scene.json"), "w"), indent=1)
    log("done")
except Exception: log("FAILED\n" + traceback.format_exc())
finally: logf.close(); os._exit(0)
