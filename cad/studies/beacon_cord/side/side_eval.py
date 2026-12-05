# vt350#54: helpers for the route: clr() samples side_clear.npz; fillet_path() and report() for polyline routes.
import os, json, sys, numpy as np
from scipy.ndimage import map_coordinates
O = os.path.expanduser("~/.cache/vt350/beacon_cord")
F = np.load(O + "/side_clear.npz"); xs, ys, zs, C = F["xs"], F["ys"], F["zs"], F["clear"]
def clr(P):
    return map_coordinates(C, np.array([(P[:, 0] - xs[0]) / 0.5, (P[:, 1] - ys[0]) / 0.5, (P[:, 2] - zs[0]) / 0.5]), order=1)
def fillet_path(W, R):
    """polyline W with every inner corner rounded at radius R[i] (circular arcs), sampled every 0.25 mm"""
    W = [np.array(w, float) for w in W]; pts = [W[0]]
    for i in range(1, len(W) - 1):
        a, b, c = W[i - 1], W[i], W[i + 1]; u = (a - b) / np.linalg.norm(a - b); v = (c - b) / np.linalg.norm(c - b)
        th = np.arccos(np.clip(u @ v, -1, 1)); r = R[i - 1]
        if r <= 0 or th > np.pi - 1e-3: pts.append(b); continue
        t = r / np.tan(th / 2); p1, p2 = b + u * t, b + v * t
        bis = (u + v) / np.linalg.norm(u + v); cen = b + bis * (r / np.sin(th / 2))
        e1, e2 = (p1 - cen) / r, (p2 - cen) / r; ang = np.arccos(np.clip(e1 @ e2, -1, 1))
        n = max(2, int(ang * r / 0.25))
        for s in np.linspace(0, 1, n):
            q = np.sin((1 - s) * ang) / np.sin(ang) * e1 + np.sin(s * ang) / np.sin(ang) * e2
            pts.append(cen + r * q)
    pts.append(W[-1]); P = np.array(pts)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(0, L[-1], 0.25)
    return np.array([np.interp(t, L, P[:, k]) for k in range(3)]).T
def report(name, W, R, r=2.55, out=None):
    P = fillet_path(W, R); c = clr(P); g = c - r
    i = g.argmin(); L = np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1))
    print(f"{name}: length {L:.0f} mm, min gap {g.min():.2f} mm at {P[i].round(1)}; corners R {R}")
    bad = np.where(g < 1.0)[0]
    if len(bad):
        segs = np.split(bad, np.where(np.diff(bad) > 1)[0] + 1)
        for s in segs: print(f"   gap < 1 from {P[s[0]].round(1)} to {P[s[-1]].round(1)}, min {g[s].min():.2f}")
    if out: json.dump({"path": P.round(3).tolist(), "gap": g.round(2).tolist(), "W": W, "R": R}, open(out, "w"))
    return g.min()
if __name__ == "__main__":
    W = [(-245, 268.8, 406.5), (-245, 268.8, 412), (-283, 268.8, 412), (-283, 256, 400), (-283, 239.5, 418), (-283, 239.5, 470)]
    report("v1", W, [5, 10, 10, 10])
