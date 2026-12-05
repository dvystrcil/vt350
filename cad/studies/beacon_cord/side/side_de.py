# vt350#54: the cord's route from the plug to the column as a cubic B-spline; differential evolution over its free
# control points for the widest bend with >= 1.2 mm gap in side_clear.npz -> side_route.json.
import os, sys, json, numpy as np
from scipy.optimize import differential_evolution
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from side_eval import clr
from scipy.interpolate import BSpline
def curve(Pc, n=1400):
    k = 3; m = len(Pc); t = np.r_[[0] * k, np.linspace(0, 1, m - k + 1), [1] * k]
    B = BSpline(t, np.array(Pc), k); u = np.linspace(0, 1, n); P = B(u); d1 = B.derivative(1)(u); d2 = B.derivative(2)(u)
    return P, np.linalg.norm(d1, axis=1) ** 3 / np.maximum(np.linalg.norm(np.cross(d1, d2), axis=1), 1e-9)
def ctrl(v):
    zb, yb, x3, y4, x4, y5, z5, z6 = v
    return [(-245, 268.8, 406.5), (-245, 268.8, 410.0), (-245, 271, zb), (-256, yb, zb), (x3, yb, zb), (x4, y4, zb - 3),
            (-283, y5, z5), (-283, 242, 400.5), (-283, 239.5, z6), (-283, 239.5, 436), (-283, 239.5, 470)]
def score(v):
    P, R = curve(ctrl(v)); g = clr(P) - 2.55
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; a = L > 7
    pen = np.clip(1.2 - g[a], 0, None).max() * 100 + 100 * max(0, 397.5 - P[:, 2].min())
    return -min(R[a].min(), 60) + pen
B = [(410, 416), (270, 286), (-283, -266), (252, 276), (-290, -280), (244, 262), (398, 406), (406, 420)]
if __name__ == '__main__':
  r = differential_evolution(score, B, maxiter=60, popsize=20, seed=3, tol=1e-3, polish=False, workers=8, updating="deferred")
  P, R = curve(ctrl(r.x)); g = clr(P) - 2.55; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; a = L > 7
  print("control", np.round(r.x, 1).tolist())
  print(f"length {L[-1]:.0f}; min gap after 7 mm {g[a].min():.2f} at {P[a][g[a].argmin()].round(1)}; min bend R after 7 mm {R[a].min():.1f} at {P[a][R[a].argmin()].round(1)}; in the first 7 mm R {R[~a].min():.1f}; lowest Z {P[:,2].min():.1f}")
  json.dump({"ctrl": ctrl(r.x), "path": P.round(3).tolist(), "gap": g.round(2).tolist(), "R": R.round(1).tolist()}, open(os.path.expanduser("~/.cache/vt350/beacon_cord/side_route.json"), "w"))
