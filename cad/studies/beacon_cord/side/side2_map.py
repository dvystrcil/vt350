# vt350#54: voxelize side2_fc.py's meshes (0.5 mm in X/Y, 1 mm in Z) and sweep each slot's toolchange: detach
# 0..5 mm, the Y approach at the park X (42 mm) and the Y leave at the detach X (117 mm) -> side2_sweep.npz.
import os, glob, numpy as np, trimesh
from matplotlib.path import Path
O = os.path.expanduser("~/.cache/vt350/beacon_cord")
h = 0.5
xs = np.arange(-335 + h / 2, -262, h); ys = np.arange(205 + h / 2, 395, h); zs = np.arange(394.0, 482.0, 1.0)
X, Y = np.meshgrid(xs, ys, indexing="ij"); P2 = np.c_[X.ravel(), Y.ravel()]
def vox(dd):
    A = np.zeros((len(xs), len(ys), len(zs)), bool)
    for f in sorted(glob.glob(dd + "/*.stl")):
        m = trimesh.load(f, force="mesh")
        if m.is_empty: continue
        ks = [k for k, z in enumerate(zs) if m.bounds[0][2] < z < m.bounds[1][2]]
        if not ks: continue
        for k, sec in zip(ks, m.section_multiplane([0, 0, 0], [0, 0, 1], [zs[k] for k in ks])):
            if sec is None: continue
            for poly in sec.polygons_full:
                ext = np.array(poly.exterior.coords)
                bb = (P2[:, 0] >= ext[:, 0].min()) & (P2[:, 0] <= ext[:, 0].max()) & (P2[:, 1] >= ext[:, 1].min()) & (P2[:, 1] <= ext[:, 1].max())
                if not bb.any(): continue
                ins = Path(ext).contains_points(P2[bb])
                for hole in poly.interiors: ins &= ~Path(np.array(hole.coords)).contains_points(P2[bb])
                flat = A[:, :, k].reshape(-1); flat[np.where(bb)[0][ins]] = True; A[:, :, k] = flat.reshape(len(xs), len(ys))
    return A
def shiftY(A, s):          # obstacles move -s in Y (the carriage s mm further back)
    n = int(round(s / h)); B = np.zeros_like(A)
    if n == 0: return A.copy()
    B[:, :-n, :] = A[:, n:, :]; return B
sweep = {}
for k in range(1, 6):
    sgn = 1 if k in (1, 2, 4) else -1
    V = {d: vox(f"{O}/side2/pick{k}_d{d * sgn:+d}") for d in range(6)}
    U = np.zeros_like(V[0])
    for d in range(6): U |= V[d]                                   # the detach, at attach Y
    for s in np.arange(0.5, 42.01, 0.5): U |= shiftY(V[0], s)      # approach / leave at park X
    for s in np.arange(0.5, 117.01, 0.5): U |= shiftY(V[5], s)     # back to safe_toolhead_y at detach X
    sweep[k] = U; print("slot", k, "swept cells", U.sum(), flush=True)
np.savez_compressed(O + "/side2_sweep.npz", xs=xs, ys=ys, zs=zs, **{f"s{k}": v for k, v in sweep.items()})
