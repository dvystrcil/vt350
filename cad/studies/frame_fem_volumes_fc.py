# SPDX-License-Identifier: GPL-3.0-or-later
"""vt350#322: each part's volume and centroid, for the frame FEM's masses. Headless, read-only, never saves the model.

The part index (<model>.parts.json) has boxes but no volumes; the FEM study (cad/studies/frame_fem.py, plain python)
needs masses. This writes a sidecar beside the model, keyed like the index (one entry per litelib leaf, by Name):

    VT350_MODEL=~/Documents/VT350/vt350-lite-81.FCStd \\
      $APP freecadcmd $PWD/cad/studies/frame_fem_volumes_fc.py      # -> <model>.volumes.json

Format "vt350-part-volumes/1": {"model", "source": the index's fingerprint (size, sha256), "parts": {name: {"v":
volume mm^3, "c": [x, y, z] centroid mm}}}. A part whose shape has no solid volume (a mesh stand-in, a face) gets
v 0 and its box centre. Densities are the FEM study's job, so changing them needs no FreeCAD run.
"""
import json, os, sys, time
REPO = os.environ.get("VT350_REPO") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO + "/platform/freecad")
MODEL = os.environ.get("VT350_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-81.FCStd"))
OUT = os.path.splitext(MODEL)[0] + ".volumes.json"
LOG = REPO + "/cad/data/logs/frame_fem_volumes.log"


def main():
    import FreeCAD, litelib, linkgeo, part_index
    t0 = time.time()
    lines = []
    def log(s):
        lines.append(f"[{time.time() - t0:7.1f}s] {s}")
        with open(LOG, "w") as f: f.write("\n".join(lines) + "\n")
    log(f"model {MODEL}")
    doc = FreeCAD.openDocument(MODEL)
    m = litelib.Model(doc, None)
    parts, empty = {}, 0
    for o in m.leaves:
        try:
            s = linkgeo.gshape(o)
            v = float(s.Volume) if s.Solids else 0.0
            c = s.CenterOfMass if v > 1e-6 else s.BoundBox.Center
        except Exception:
            v, c = 0.0, None
        if v <= 1e-6: empty += 1
        parts[o.Name] = {"v": round(v, 1), "c": [round(float(x), 2) for x in c] if c is not None else None}
    out = {"format": "vt350-part-volumes/1", "model": os.path.basename(MODEL),
           "source": part_index.fingerprint(MODEL), "parts": parts}
    with open(OUT, "w") as f: json.dump(out, f)
    log(f"{len(parts)} parts, {empty} without a solid volume; total {sum(p['v'] for p in parts.values()) / 1e6:.2f} L")
    log(f"wrote {OUT}")
    log("frame_fem_volumes: OK")


try:
    main()
except Exception as e:
    import traceback
    with open(LOG, "a") as f: f.write(traceback.format_exc() + "frame_fem_volumes: FAILED\n")
os._exit(0)
