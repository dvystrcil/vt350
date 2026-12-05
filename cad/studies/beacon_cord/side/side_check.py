"""vt350#54: gap from each standoff body to everything that moves past it (side2_all.npy: the five slots' swept
pickups, detaches and Y moves, the carried head, the gantry end at the far-left stop). Surface points of each STL from
standoffs_fc.py, sampled every ~0.3 mm, against a 0.5 mm voxel distance field; the result is good to about +-0.35 mm.
    python3 cad/studies/beacon_cord/side/side_check.py      (numpy, scipy, trimesh)"""
import os, numpy as np, trimesh
from scipy.ndimage import distance_transform_edt, map_coordinates
O = os.path.expanduser("~/.cache/vt350/beacon_cord")
S = np.load(O + "/side2_sweep.npz"); xs, ys, zs = S["xs"], S["ys"], S["zs"]
occ = np.load(O + "/side2_all.npy")
D = distance_transform_edt(~occ, sampling=(0.5, 0.5, 1.0))
def gap(P):
    return map_coordinates(D, [(P[:, 0] - xs[0]) / 0.5, (P[:, 1] - ys[0]) / 0.5, (P[:, 2] - zs[0]) / 1.0], order=1, mode="nearest")
lines = []
for nm in ("lower", "upper", "block", "cord"):
    m = trimesh.load(f"{O}/standoffs/{nm}.stl")
    P, _ = trimesh.sample.sample_surface_even(m, int(m.area / 0.09) + 1000, seed=1)
    if nm == "cord": P = P[P[:, 0] < -273.9]        # the part outside the carriage
    g = gap(P); i = g.argmin()
    lines.append(f"{nm:6s} min gap {g[i] - 0.25:5.2f} mm at {P[i].round(1).tolist()} (points {len(P)})")
open(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "logs", "beacon_cord_standoffs.log"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
