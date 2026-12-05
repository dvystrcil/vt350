# vt350#54: voxelize side_fc.py's meshes per pose (trimesh sections; FreeCAD slice() crashes here) -> side_occ.npz.
import os, glob, json, numpy as np, trimesh
from matplotlib.path import Path
O = os.path.expanduser("~/.cache/vt350/beacon_cord")
h = 0.5
xs = np.arange(-330 + h / 2, -262, h); ys = np.arange(205 + h / 2, 266, h); zs = np.arange(396.0, 482.0, 1.0)
X, Y = np.meshgrid(xs, ys, indexing="ij"); P2 = np.c_[X.ravel(), Y.ravel()]
occ = {}
for dd in sorted(glob.glob(O + "/side/*")):
    name = os.path.basename(dd); A = np.zeros((len(xs), len(ys), len(zs)), bool)
    for f in sorted(glob.glob(dd + "/*.stl")):
        m = trimesh.load(f, force="mesh")
        if m.is_empty: continue
        zlo, zhi = m.bounds[0][2], m.bounds[1][2]
        ks = [k for k, z in enumerate(zs) if zlo < z < zhi]
        if not ks: continue
        secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=[zs[k] for k in ks])
        for k, sec in zip(ks, secs):
            if sec is None: continue
            for poly in sec.polygons_full:
                ext = np.array(poly.exterior.coords)
                bb = (P2[:, 0] >= ext[:, 0].min()) & (P2[:, 0] <= ext[:, 0].max()) & (P2[:, 1] >= ext[:, 1].min()) & (P2[:, 1] <= ext[:, 1].max())
                if not bb.any(): continue
                ins = Path(ext).contains_points(P2[bb])
                for hole in poly.interiors:
                    ins &= ~Path(np.array(hole.coords)).contains_points(P2[bb])
                flat = A[:, :, k].reshape(-1); flat[np.where(bb)[0][ins]] = True; A[:, :, k] = flat.reshape(len(xs), len(ys))
    occ[name] = A; print("pose", name, A.sum())
np.savez_compressed(O + "/side_occ.npz", xs=xs, ys=ys, zs=zs, **occ)
