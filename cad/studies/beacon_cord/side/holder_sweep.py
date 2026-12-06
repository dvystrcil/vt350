"""vt350#357: gap from holder_angle_fc.py's meshes to the docked heads' swept volume (side_check.py's field).
  $S2 cad/studies/beacon_cord/side/holder_sweep.py 35 40 45      (S2: uv run --with numpy --with scipy --with trimesh)"""
import os, sys
import numpy as np, trimesh
from scipy.ndimage import distance_transform_edt, map_coordinates
S = os.path.expanduser("~/.cache/vt350/beacon_cord")
F = np.load(S + "/side2_sweep.npz"); xs, ys, zs = F["xs"], F["ys"], F["zs"]
D = distance_transform_edt(~np.load(S + "/side2_all.npy"), sampling=(0.5, 0.5, 1.0))
for a in sys.argv[1:]:
    for nm in ("holder", "cord"):
        m = trimesh.load(f"{S}/holder/{nm}_{a}.stl")
        P = np.vstack([m.vertices, m.triangles_center])
        g = map_coordinates(D, [(P[:, 0] - xs[0]) / 0.5, (P[:, 1] - ys[0]) / 0.5, (P[:, 2] - zs[0]) / 1.0], order=1, mode="nearest") - 0.25
        i = int(np.argmin(g))
        print(f"angle {a}: {nm} gap to the docked heads' sweep {g[i]:.2f} mm at {tuple(np.round(P[i], 1))}")
# how deep a mesh goes INTO the swept volume (the gap above stops at -0.25 = touching)
Din = distance_transform_edt(np.load(S + "/side2_all.npy"), sampling=(0.5, 0.5, 1.0))
for a in sys.argv[1:]:
    for nm in ("holder", "cord"):
        m = trimesh.load(f"{S}/holder/{nm}_{a}.stl"); P = np.vstack([m.vertices, m.triangles_center])
        g = map_coordinates(Din, [(P[:, 0] - xs[0]) / 0.5, (P[:, 1] - ys[0]) / 0.5, (P[:, 2] - zs[0]) / 1.0], order=1, mode="nearest")
        i = int(np.argmax(g))
        print(f"angle {a}: {nm} deepest point inside the docked heads' sweep {g[i]:.2f} mm at {tuple(np.round(P[i], 1))}")
