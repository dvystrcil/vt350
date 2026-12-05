"""the owner's standoff route: one combined clearance field (swept dock row, carried head, gantry end at the far-left
stop, carriage, rail block, beam, belts, magnets, Beacon), then the cord's clearance along a designed centre line."""
import os, json, numpy as np, sys
from matplotlib.path import Path
from scipy.ndimage import distance_transform_edt, map_coordinates
O = os.path.expanduser("~/.cache/vt350/beacon_cord"); h = 0.5
xs = np.arange(-335 + h / 2, -213, h); ys = np.arange(205 + h / 2, 282, h); zs = np.arange(394.0 + h / 2, 482, h)
occ = np.zeros((len(xs), len(ys), len(zs)), bool)
S = np.load(O + "/side2_all.npy"); Sx, Sy, Sz = [np.load(O + "/side2_sweep.npz")[k] for k in ("xs", "ys", "zs")]
# side grid: 1 mm in Z -> fill both 0.5 slabs
ii = np.searchsorted(xs, Sx - 1e-6); jj = np.searchsorted(ys, Sy - 1e-6)
okj = jj < len(ys)
for kz, z in enumerate(Sz):
    for dz in (-0.25, 0.25):
        k = np.argmin(abs(zs - (z + dz)))
        sub = S[:, okj, kz]
        occ[np.ix_(ii, jj[okj], [k])] |= sub[:, :, None]
V = json.load(open(O + "/vox.json"))
P2x, P2y = np.meshgrid(xs, ys, indexing="ij"); P2 = np.c_[P2x.ravel(), P2y.ravel()]
for g in ("hard", "carriage"):
    for z, polys in V[g].items():
        k = np.argmin(abs(zs - float(z))); m = np.zeros(len(P2), bool)
        for poly in polys:
            pp = np.array(poly); bb = (P2[:, 0] >= pp[:, 0].min()) & (P2[:, 0] <= pp[:, 0].max()) & (P2[:, 1] >= pp[:, 1].min()) & (P2[:, 1] <= pp[:, 1].max())
            if bb.any(): m[bb] |= Path(pp).contains_points(P2[bb])
        occ[:, :, k] |= m.reshape(len(xs), len(ys))
# below the vox slices (Z < 403): the carriage wing and the Beacon as boxes (conservative)
Z = zs[None, None, :]; Xg = xs[:, None, None]; Yg = ys[None, :, None]
occ |= (Xg >= -273.93) & (Xg <= -216.08) & (Yg >= 251.22) & (Yg <= 263.83) & (Z >= 393.49) & (Z < 403.3)
occ |= (Xg >= -264.0) & (Xg <= -226.0) & (Yg >= 244.16) & (Yg <= 271.66) & (Z >= 393.38) & (Z < 406.1)
clear = distance_transform_edt(~occ, sampling=h)
np.savez_compressed(O + "/side_clear.npz", xs=xs, ys=ys, zs=zs, clear=clear.astype(np.float32))
print("clearance field", clear.shape)
