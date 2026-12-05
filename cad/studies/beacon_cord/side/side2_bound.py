# vt350#54: what bounds the cord column at (-283, 239.5) per Z band, and how close each mover gets.
import os, numpy as np
O = os.path.expanduser("~/.cache/vt350/beacon_cord")
S = np.load(O + "/side2_sweep.npz"); xs, ys, zs = S["xs"], S["ys"], S["zs"]
A = np.load(O + "/side_occ.npz")
src = {f"slot {k} moves": (S[f"s{k}"], xs, ys, zs) for k in range(1, 6)}
src["carried head"] = (A["carried"], A["xs"], A["ys"], A["zs"]); src["gantry end (far left)"] = (A["xend"], A["xs"], A["ys"], A["zs"])
c = np.array([-283.0, 239.5])
for zlo, zhi in ((396, 417), (418, 468), (462, 470)):
    print(f"Z {zlo}..{zhi}: nearest to the column centre (-283, 239.5), surface gap for a Ø5.1 cord")
    for nm, (B, x, y, z) in src.items():
        zb = (z >= zlo) & (z <= zhi)
        if not zb.any(): continue
        b = B[:, :, zb].any(axis=2); ii, jj = np.nonzero(b)
        if not len(ii): continue
        d = np.hypot(x[ii] - c[0], y[jj] - c[1]); m = d.argmin()
        print(f"   {nm:24s} {d[m] - 2.55 - 0.25:5.1f} mm at ({x[ii][m]:.1f}, {y[jj][m]:.1f})")
