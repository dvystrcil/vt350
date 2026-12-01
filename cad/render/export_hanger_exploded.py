# (lite-86, vt350#330) run: EXPLODE=0|1 VT350_MODEL=<lite-86 FCStd> VT350_RENDER_OUT=<dir> $APP freecadcmd cad/render/export_hanger_exploded.py; then platform/render/render.py
# Exploded view of the slots 3+4 hanger assembly (vt350#330, owner 2026-11-30): the dock bar (cropped), the cast hanger
# (pulled up), the printed keyslot pair (both MadMax plates + the 2 mm filler, one print; pulled down). Read-only.
import FreeCAD, Part, Mesh, MeshPart, os, sys, json, time, traceback
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), d) for d in ("platform/render", "platform/freecad")]
import colours
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
MODEL = os.environ["VT350_MODEL"]; OUT = os.environ["VT350_RENDER_OUT"]; EXPLODE = float(os.environ.get("EXPLODE", "1"))
os.makedirs(OUT, exist_ok=True)
logf = open(os.path.join(OUT, "export.log"), "w"); t0 = time.time()
def log(*a): logf.write(f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a) + "\n"); logf.flush()
GREEN, WHITE, PALE = (0.30, 0.45, 0.24), (0.90, 0.89, 0.87), (0.78, 0.84, 0.90)
# key: (labels, dz, colour, material, role)
PARTS = {
    "bar": (["2020 dock bar"], 0, GREEN, "Aluminum", "frame"),
    "hanger": (["Dock pair hanger slots 3+4"], 70, WHITE, "PET-GF", None),
    "pair": (["Dock pair filler slots 3+4", "Dock Asembly(Mirror)001", "Dock Asembly, standoff pads left Dock slot 4 (L)"], -70, PALE, "PET-GF", None),
}
try:
    d = FreeCAD.openDocument(MODEL); log("opened", MODEL)
    cmap = colours.load()
    scene = {"model": os.path.basename(MODEL) + " (hanger assembly)", "buckets": {}, "lights": [], "camera": None, "roles": cmap["roles"]}
    for k, (labs, dz, col, mat, role) in PARTS.items():
        shs = []
        for lab in labs:
            objs = [o for o in d.Objects if is_leaf(o) and o.Label.startswith(lab)]
            if len(objs) != 1: raise RuntimeError(f"{lab!r}: {len(objs)} objects")
            s = gshape(objs[0])
            if k == "bar": s = s.common(Part.makeBox(150, 60, 60, V(-280, -120, 460)))
            shs.append(s); log(f"{k}: {objs[0].Label} {s.BoundBox}")
        m = Mesh.Mesh()
        for s in shs:
            s = s.copy(); s.translate(V(0, 0, dz * EXPLODE))
            m.addMesh(MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False))
        m.write(os.path.join(OUT, k + ".stl"))
        scene["buckets"][k] = {"color": col, "material": mat, "transparency": 0.0, "n": len(shs), "role": role, "facets": m.CountFacets, "labels": labs}
    c = V(-202.4, -78, 445 if EXPLODE else 455); k = 1.55 if EXPLODE else 1.05       # the stack is ~265 mm tall exploded
    scene["views"] = [
        {"name": "front", "pos": [c.x - 330 * k, c.y - 430 * k, c.z + 180 * k], "look": [c.x, c.y, c.z], "lens_mm": 50},
        {"name": "rear", "pos": [c.x + 330 * k, c.y + 430 * k, c.z + 180 * k], "look": [c.x, c.y, c.z], "lens_mm": 50, "light_turn_deg": 180},
        {"name": "side", "pos": [c.x - 560 * k, c.y, c.z + 60 * k], "look": [c.x, c.y, c.z], "lens_mm": 50, "light_turn_deg": 270},
    ]
    json.dump(scene, open(os.path.join(OUT, "scene.json"), "w"), indent=1)
    log("done")
except Exception: log("FAILED\n" + traceback.format_exc())
finally: logf.close(); os._exit(0)
