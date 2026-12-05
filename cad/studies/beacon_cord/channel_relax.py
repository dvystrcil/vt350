"""elastic band: start from the voxel path, smooth it while keeping centre clearance >= need (EDT gradient push)."""
import sys, json, numpy as np
sys.argv, args = [sys.argv[0], sys.argv[1], "0", "0", "x"], sys.argv
exec(open(args[0].replace("channel_relax.py", "channel_search.py")).read().split("need = R_CORD")[0])
from scipy.ndimage import map_coordinates
R_CORD, MARGIN, TAG = float(args[2]), float(args[3]), args[4]; need = R_CORD + MARGIN
P = np.array(json.load(open(f"{S}/path_{args[5]}.json"))["path"])
gx, gy, gz = np.gradient(clear, h)
def at(F, Q): return map_coordinates(F, np.array([(Q[:, 0] + 298) / h - 0.5, (Q[:, 1] - 240) / h - 0.5, (Q[:, 2] - 403.0) / h - 0.5]), order=1)
def resample(Q, n=160):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.linspace(0, s[-1], n)
    return np.array([np.interp(t, s, Q[:, i]) for i in range(3)]).T
Q = resample(P)
for it in range(int(__import__("os").environ.get("IT", "4000"))):
    lap = np.zeros_like(Q); lap[1:-1] = 0.5 * (Q[:-2] + Q[2:]) - Q[1:-1]
    bih = np.zeros_like(Q); bih[2:-2] = -(Q[:-4] - 4 * Q[1:-3] + 6 * Q[2:-2] - 4 * Q[3:-1] + Q[4:]) / 6
    c = at(clear, Q); g = np.c_[at(gx, Q), at(gy, Q), at(gz, Q)]
    push = np.clip(need + 0.25 - c, 0, None)[:, None] * g
    WB = float(__import__("os").environ.get("WB", "0.3")); step = 0.3 * lap + WB * bih + 0.8 * push
    step[0] = step[-1] = 0
    # the first 3 mm leave the plug straight up
    Q += step
    Q[1, :2] = Q[0, :2]
    if it % 200 == 0: Q = resample(Q)
d1 = np.gradient(Q, axis=0); d2 = np.gradient(d1, axis=0)
curv = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
c = at(clear, Q); inc = at(car.astype(float), Q) > 0.5; L = np.sum(np.linalg.norm(np.diff(Q, axis=0), axis=1))
Rm = 1 / curv[3:-3].max(); iz = 3 + curv[3:-3].argmax()
print(TAG, f"length {L:.1f}, centre clearance min {c.min():.2f} -> gap {c.min() - R_CORD:.2f} mm at {Q[c.argmin()].round(1)}; "
      f"tightest bend R {Rm:.1f} at {Q[iz].round(1)}; in the carriage {inc.sum() * L / len(Q):.1f} mm")
json.dump({"tag": TAG, "r": R_CORD, "path": Q.round(2).tolist(), "clear": c.round(2).tolist(), "inside": inc.tolist(),
           "R": (1 / np.maximum(curv, 1e-9)).round(1).tolist()}, open(f"{S}/band_{TAG}.json", "w"))
