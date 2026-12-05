"""vt350#54/#357: voxel path search for the Beacon cord through the carriage (carriage frame, slot-3 head carried,
gantry left end at the far-left pose). Hard obstacles from vox.json + the carriage's own keep-outs (screws, nut pocket,
belt-clip pockets). The carriage material itself is free (the channel is cut in the rebuilt part)."""
import json, sys, heapq, numpy as np
from matplotlib.path import Path
from scipy.ndimage import distance_transform_edt
S = sys.argv[1]; R_CORD = float(sys.argv[2]); MARGIN = float(sys.argv[3]); TAG = sys.argv[4]
V = json.load(open(S + "/vox.json"))
h = 0.5
xs = np.arange(-298 + h / 2, -213, h); ys = np.arange(240 + h / 2, 280, h)
zk = sorted(V["hard"], key=float); zs = np.array([float(z) for z in zk])
X, Y = np.meshgrid(xs, ys, indexing="ij"); P2 = np.c_[X.ravel(), Y.ravel()]
occ = np.zeros((len(xs), len(ys), len(zs)), bool); car = np.zeros_like(occ)
for k, z in enumerate(zk):
    for g, arr in (("hard", occ), ("carriage", car)):
        m = np.zeros(len(P2), bool)
        for poly in V[g][z]:
            pp = np.array(poly); bb = (P2[:, 0] >= pp[:, 0].min()) & (P2[:, 0] <= pp[:, 0].max()) & (P2[:, 1] >= pp[:, 1].min()) & (P2[:, 1] <= pp[:, 1].max())
            if bb.any(): m[bb] |= Path(pp).contains_points(P2[bb])
        arr[:, :, k] = m.reshape(len(xs), len(ys))
XX, YY, ZZ = np.meshgrid(xs, ys, zs, indexing="ij")
def cylY(cx, cz, r, y0, y1): return ((XX - cx) ** 2 + (ZZ - cz) ** 2 <= r * r) & (YY >= y0) & (YY <= y1)
def cylZ(cx, cy, r, z0, z1): return ((XX - cx) ** 2 + (YY - cy) ** 2 <= r * r) & (ZZ >= z0) & (ZZ <= z1)
def boxo(x0, x1, y0, y1, z0, z1): return (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1) & (ZZ >= z0) & (ZZ <= z1)
keep = np.zeros_like(occ)
for sx in (-255.29, -235.29):
    for sz in (429.68, 449.68):
        if __import__("os").environ.get("DROP_TL") and (sx, sz) == (-255.29, 449.68): continue
        keep |= cylY(sx, sz, 3.0, 251.0, 255.5) | cylY(sx, sz, 1.6, 255.5, 261.0)        # rail-block screws (head in bore, shank)
keep |= cylY(-245.0, 438.94, 3.2, 256.3, 261.0) | cylY(-245.0, 439.4, 1.6, 251.0, 256.3)   # centre M3 + nut pocket
for x0, x1 in ((-272.3, -261.0), (-229.0, -217.7)):
    keep |= boxo(x0, x1, 251.5, 261.2, 426.0, 452.0)                                        # belt clip pockets (clip + belt)
for cx in (-264.5, -226.0): keep |= cylZ(cx, 256.5, 1.6, 403, 456.5)                       # clip-pocket vertical screws
for cx in (-266.0, -224.1): keep |= cylY(cx, 420.85, 3.0, 251.0, 261.0)                    # lower wing screws
block = occ | keep
clear = distance_transform_edt(~block, sampling=h)
need = R_CORD + MARGIN
ok = clear >= need
def idx(p): return tuple(int(round((p[i] - o) / h - 0.5)) for i, o in enumerate((-298, 240, 403.0)))
start = idx((-245.0, 268.8, 413.0)); goal = idx((-282.0, 252.0, 470.0))
print(TAG, "start ok", ok[start], round(clear[start], 2), "goal ok", ok[goal], round(clear[goal], 2))
if not ok[start]:
    # walk up from the plug until the cord fits
    for dz in range(0, 30):
        s2 = (start[0], start[1], start[2] + dz)
        if ok[s2]: start = s2; break
    print(TAG, "start moved to Z", zs[start[2]])
nb = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if (i, j, k) != (0, 0, 0)]
W = 2.0   # prefer room: cost per step = length * (1 + W / clearance)
dist = {start: 0.0}; prev = {}; pq = [(0.0, 0.0, start)]
gx = np.array(goal)
while pq:
    f, d, u = heapq.heappop(pq)
    if u == goal: break
    if d > dist.get(u, 1e18): continue
    for di in nb:
        v = (u[0] + di[0], u[1] + di[1], u[2] + di[2])
        if not (0 <= v[0] < ok.shape[0] and 0 <= v[1] < ok.shape[1] and 0 <= v[2] < ok.shape[2]) or not ok[v]: continue
        L = h * np.sqrt(di[0] ** 2 + di[1] ** 2 + di[2] ** 2)
        nd = d + L * (1 + W / clear[v])
        if nd < dist.get(v, 1e18):
            dist[v] = nd; prev[v] = u
            heapq.heappush(pq, (nd + h * np.linalg.norm(np.array(v) - gx), nd, v))
if goal not in prev: print(TAG, "NO PATH"); sys.exit(1)
path = [goal]
while path[-1] != start: path.append(prev[path[-1]])
path = path[::-1]
pts = np.array([[xs[a], ys[b], zs[c]] for a, b, c in path])
# smooth: moving average, then resample
from scipy.interpolate import splprep, splev
K = int(sys.argv[5]) if len(sys.argv) > 5 else 9; SS = float(sys.argv[6]) if len(sys.argv) > 6 else 0.05
k = K; sm = np.array([pts[max(0, i - k):i + k + 1].mean(0) for i in range(len(pts))]); sm[0] = pts[0]; sm[-1] = pts[-1]
tck, u = splprep(sm.T, s=len(sm) * SS); uu = np.linspace(0, 1, 400); C = np.array(splev(uu, tck)).T
d1 = np.array(splev(uu, tck, der=1)).T; d2 = np.array(splev(uu, tck, der=2)).T
curv = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
from scipy.ndimage import map_coordinates
ci = np.array([(C[:, 0] + 298) / h - 0.5, (C[:, 1] - 240) / h - 0.5, (C[:, 2] - 403.0) / h - 0.5])
cl = map_coordinates(clear, ci, order=1)
inc = map_coordinates(car.astype(float), ci, order=0) > 0.5
L = np.sum(np.linalg.norm(np.diff(C, axis=0), axis=1))
print(TAG, f"length {L:.1f} mm, min clearance (centre to obstacle) {cl.min():.2f} (cord r {R_CORD}, so gap {cl.min()-R_CORD:.2f}), "
      f"min bend R {1/curv.max():.1f} mm at Z {C[curv.argmax(), 2]:.1f}; inside carriage material: {inc.sum() * L / len(C):.1f} mm")
json.dump({"tag": TAG, "r": R_CORD, "path": C.round(2).tolist(), "clear": cl.round(2).tolist(), "inside": inc.tolist(),
           "R": (1 / np.maximum(curv, 1e-9)).round(1).tolist()}, open(f"{S}/path_{TAG}.json", "w"))
for i in range(0, 400, 25): print(TAG, "  ", C[i].round(1), "clr", round(cl[i], 2), "R", round(1 / max(curv[i], 1e-9), 1), "in carriage" if inc[i] else "")
