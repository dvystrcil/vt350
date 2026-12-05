# vt350#54: ASCII occupancy map of side_occ.npz in a Z band, e.g. side_low.py 396:404 (a quick look, no output file).
import os, numpy as np, sys
from scipy.ndimage import binary_dilation
O = os.path.expanduser("~/.cache/vt350/beacon_cord")
D = np.load(O + "/side_occ.npz"); xs, ys, zs = D["xs"], D["ys"], D["zs"]
DET = {1: "+5", 2: "+5", 3: "-5", 4: "+5", 5: "-5"}
use = ["carried", "xend"] + [f"pick{k}_d+0" for k in DET] + [f"pick{k}_d{v}" for k, v in DET.items()]
for zlo, zhi in [tuple(map(float, a.split(":"))) for a in sys.argv[1:]]:
    zb = (zs >= zlo) & (zs <= zhi); occ = np.zeros((len(xs), len(ys)), bool); src = {}
    for k in use:
        b = D[k][:, :, zb].any(axis=2); occ |= b
    K = np.ones((3, 3), bool)
    print(f"\nZ {zlo}..{zhi}: occupied (any pose) '#', within 1 mm '+', free '.'; carriage edge X -273.9 at the right; X from -300")
    dil = binary_dilation(occ, K, iterations=2)
    i0 = np.argmin(abs(xs + 300))
    for j in range(len(ys) - 1, -1, -2):
        if ys[j] < 228: break
        print(f"{ys[j]:6.1f} " + "".join("#" if occ[i, j] else ("+" if dil[i, j] else ".") for i in range(i0, len(xs))))
    print("       " + "".join(("|" if abs((xs[i] - 0.25) % 5) < 0.3 else " ") for i in range(i0, len(xs))), "(| every 5 mm from -300; 2 chars per mm)")
