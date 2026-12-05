# vt350#54: one occupancy of everything that moves past the carriage's left side (side2_all.npy), and the free
# centres of a vertical cord column per Z band and cord radius.
import os, numpy as np, sys
from scipy.ndimage import binary_dilation
O = os.path.expanduser("~/.cache/vt350/beacon_cord")
S = np.load(O + "/side2_sweep.npz"); xs, ys, zs = S["xs"], S["ys"], S["zs"]
A = np.load(O + "/side_occ.npz")                 # carried + xend on the smaller grid
occ = np.zeros((len(xs), len(ys), len(zs)), bool)
for k in range(1, 6): occ |= S[f"s{k}"]
ia = [np.argmin(abs(xs - x)) for x in A["xs"]]; ja = [np.argmin(abs(ys - y)) for y in A["ys"]]; ka = [np.argmin(abs(zs - z)) for z in A["zs"]]
for nm in ("carried", "xend"):
    B = A[nm]; occ[np.ix_(ia, ja, ka)] |= B
np.save(O + "/side2_all.npy", occ)
X, Y = np.meshgrid(xs, ys, indexing="ij")
def free(zlo, zhi, r):
    n = int(np.ceil(r / 0.5)); g = np.arange(-n, n + 1) * 0.5; K = (g[:, None] ** 2 + g[None, :] ** 2) <= r * r
    zb = (zs >= zlo) & (zs <= zhi)
    blk = binary_dilation(occ[:, :, zb].any(axis=2), K) | (X > -273.93 - r) | ((Y > 257.5 - r) & (Y < 259.64 + r) & (zhi > 428.75) & (zlo < 451.25))
    return ~blk
for zlo, zhi in ((418, 468), (418, 461), (420, 460)):
    for r in (2.55, 3.05, 3.55):
        f = free(zlo, zhi, r) & (Y < 266)
        print(f"Z {zlo}..{zhi} r {r}: " + (f"free centres X {X[f].min():.1f}..{X[f].max():.1f} Y {Y[f].min():.1f}..{Y[f].max():.1f} ({f.sum()*0.25:.1f} mm2)" if f.any() else "NONE"))
# who blocks at the old pocket
for k in range(1, 6):
    zb = (zs >= 418) & (zs <= 468); b = S[f"s{k}"][:, :, zb].any(axis=2)
    i = np.argmin(abs(xs + 283)); j = np.argmin(abs(ys - 239.3))
    print(f"slot {k} sweep occupies (-283, 239.3) within 3.55: ", binary_dilation(b, np.ones((15, 15), bool))[i, j])
