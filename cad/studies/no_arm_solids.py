#!/usr/bin/env python3
"""Ideas 1, 2 and 6 of no-arm-ideas.md again, with real parts in the way instead of lines and points.

no_arm_ideas.py compares bundles with bundles. Here the active bundle is also measured against the other tools' hardware:
  hook     the hanger of the bench kit (two plates, solid across their width), and two trimmed ones
  runway   a channel under the ceiling (centre Z 668) from the rear entry, an elbow down, and a trumpet bell at Y 50
  roof     idea 6: the same bell, its throat level with the ceiling (Z 679); channel and elbow are above the roof, out of the way
The bell matters: every printing head is BEHIND a mouth at Y 50, so the bundle turns back under it. The shape
is the one with the least energy (bending, pull, weight) that stays out of the bell, as on a frictionless one. It lies in one
upright plane through the mouth and the head, so it is solved flat (checked against the 3D rod in the tests).

    python3 cad/studies/no_arm_solids.py [names in CASES]     # numpy + scipy; about a minute; writes cad/data/no_arm_solids.json
    STEP=50 OUT=x.json ...                                    # a finer grid of head positions (default 85 mm)
No friction, no curl, no contact between bundles. Opens no model."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import no_arm_ideas as na
import numpy as np
from scipy.optimize import minimize
ba, rb = na.ba, na.rb
BR = 4.6                                   # half a bundle: closer than this to a part's surface, it touches
HALF = 13.2                                # half a hanger: 16.4 between the plates, 5 each
CH_Y, CH_Z, CH_R = 449.0, 668.0, 6.8       # the channel: rear entry, centre height, outside half size (bundle 9.2, 0.6 spare, 1.9 wall)
MOUTH_Y, WALL, CEIL = 50.0, 1.6, 679.0   # CEIL: as high as a bundle's centre can go
LOCK_Z, DD = ba.HEAD_Z + 10, 10.0                     # a head's lock; step of the solved level distances
HANGERS = {                                # side view (Y, Z); "kit" is coat_hook_bench_fc.py's outline, corners not rounded
    "kit": [(82, 654), (181, 615), (199, 582), (225, 582), (225, 601), (187.5, 631), (93.5, 667), (93.5, 677), (225, 666), (225, 700), (82, 700)],
    "no flare": [(82, 654), (187.5, 617), (187.5, 631), (93.5, 667), (93.5, 677), (187.5, 669), (187.5, 700), (82, 700)],
    "slim rail": [(82, 664), (187.5, 626), (187.5, 631), (93.5, 667), (93.5, 677), (82, 677)]}
CASES = {f"{k} {e}": (k, R, zt, float(e)) for k, R, zt in (("runway R35", 35.0, CH_Z - 35), ("runway R30", 30.0, CH_Z - 30), ("runway R25", 25.0, CH_Z - 25), ("roof R35", 35.0, 679.0)) for e in (2000, 2800, 6000)}


def dense(X, k=8):
    return np.concatenate([np.linspace(a, b, k, endpoint=False) for a, b in zip(X[:-1], X[1:])] + [X[-1:]])


def plate_gap(X, x0, poly):
    """A bundle's centre line to a hanger on lane x0; below 0 the centre line runs inside it."""
    P, Q = dense(np.asarray(X, float)), np.array(poly, float); d = np.full(len(P), 1e9); inside = np.zeros(len(P), bool)
    for a, b in zip(Q, np.roll(Q, -1, 0)):
        t = np.clip((P[:, 1:] - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.linalg.norm(P[:, 1:] - a - t[:, None] * (b - a), axis=1))
        if a[1] != b[1]: inside ^= ((a[1] > P[:, 2]) != (b[1] > P[:, 2])) & (P[:, 1] < a[0] + (b[0] - a[0]) * (P[:, 2] - a[1]) / (b[1] - a[1]))
    d = np.where(inside, -d, d); w = np.abs(P[:, 0] - x0) - HALF
    return float(np.where((d < 0) & (w < 0), np.maximum(d, w), np.hypot(np.maximum(d, 0), np.maximum(w, 0))).min())


def bell_gap(X, t, R):
    """A bundle's centre line to another lane's bell: a quarter-round lip (radius R - BR about the ring of radius R at the throat)."""
    P = dense(np.asarray(X, float)); u, v = np.hypot(P[:, 0] - t[0], P[:, 1] - t[1]) - R, P[:, 2] - t[2]; r = R - BR
    d = np.where((u <= 0) & (v <= 0), np.abs(np.hypot(u, v) - r), np.minimum(np.hypot(u + r, v), np.hypot(u, v + r)))
    return float(d.min())


def channel(x, R):
    """Centre line of a tool's channel and the elbow down into its bell."""
    a = np.linspace(0, math.pi / 2, 9); return np.array([[x, CH_Y, CH_Z]] + [[x, MOUTH_Y + R - R * math.sin(q), CH_Z - R + R * math.cos(q)] for q in a])


def leave(t, b, R, EI, T, N=None):
    """The bundle from a bell's throat t, straight down, to a lock b. It can't enter the bell's lip (a circle of radius R for the
    centre line) or go above the ceiling. Unknowns: each segment's direction in the upright plane (0 down, 90 level), the length.
    th = direction where it last touches the bell; R None = no bell."""
    N = N or rb.N; h = np.array([b[0] - t[0], b[1] - t[1], 0.0]); D = float(np.linalg.norm(h)); h = h / D if D > 1e-6 else np.array([0, 1.0, 0]); H = b[2] - t[2]; w = ba.lrod.W_LIN
    pts = lambda v: (v[-1] / N * np.cumsum(np.sin(v[:-1])), -v[-1] / N * np.cumsum(np.cos(v[:-1])))
    low = np.tril(np.ones((N, N))); m = N - np.arange(N) - 0.5
    def jac(v): a, ds = v[:-1], v[-1] / N; return np.hstack([low * ds * np.cos(a), np.cumsum(np.sin(a))[:, None] / N]), np.hstack([low * ds * np.sin(a), -np.cumsum(np.cos(a))[:, None] / N])
    def E(v):                                             # heights from the throat, where the pull is T
        a, L = v[:-1], v[-1]; ds = L / N; z = pts(v)[1]; d = np.diff(np.concatenate([[0.0], a, [0.0]])); k = EI / ds * np.sin(d); B = EI * np.sum(1 - np.cos(d)) / ds; W = w * ds * (z.sum() - z[-1] / 2)
        return B + T * L + W, np.append(k[:-1] - k[1:] + w * ds * ds * np.sin(a) * m, -B / L + T + 2 * W / L)
    ends = lambda v: np.array([pts(v)[0][-1] - D, pts(v)[1][-1] - H]) / 10
    def jends(v): U, Z = jac(v); return np.array([U[-1], Z[-1]]) / 10
    def keep(v): u, z = pts(v); c = [(CEIL - t[2] - z) / 10]; return np.concatenate(c + ([((u - R)**2 + z**2 - R * R) / (20 * R)] if R else []))
    def jkeep(v): u, z = pts(v); U, Z = jac(v); return np.vstack([-Z / 10] + ([((u - R)[:, None] * U + z[:, None] * Z) / (10 * R)] if R else []))
    best, far, s = None, math.hypot(D, H), (np.arange(N) + .5) / N
    for a0, k in ((2.0, 1.25), (1.5, 1.1), (2.6, 1.6)):   # starts: bulging out past level, level, far out
        v = np.append(a0 * np.sin(math.pi * s**0.6) * min(1, D / 60), k * far)
        r = minimize(E, v, jac=True, method="SLSQP", bounds=[(-3.1, 3.1)] * N + [(far, 4 * far)], options=dict(maxiter=300, ftol=1e-9),
                     constraints=[dict(type="eq", fun=ends, jac=jends), dict(type="ineq", fun=keep, jac=jkeep)])
        if np.abs(ends(r.x)).max() < 1e-3 and keep(r.x).min() > -5e-3 and (best is None or r.fun < best.fun - 1e-6): best = r
    if best is None: return None
    v = best.x; u, z = pts(v); d = np.abs(np.diff(np.concatenate([[0.0], v])[:-1])); on = [k for k in range(N) if R and math.hypot(u[k] - R, z[k]) < R + 0.15]; k = on[-1] if on else 0
    u, z = np.append(0, u), np.append(0, z); return dict(X=t + u[:, None] * h + z[:, None] * np.array([0, 0, 1.0]), n_arc=k, th=math.degrees((v[k] + v[min(k + 1, N - 1)]) / 2) if on else 0.0, R=float(v[-1] / N / max(d[1:].max(), 1e-9)), L=float(v[-1]), E=float(best.fun))


def span(j):                               # a head's height never changes, so a shape depends only on its level distance D
    name, D = j; _, R, zt, EI = CASES[name]; return name, D, leave(np.array([0, 0, zt]), np.array([0, D, LOCK_Z]), R, EI, 0.42)


def at(table, t, b):
    """The shape for a head at b, between the two nearest solved distances (they are 10 mm apart)."""
    h = np.array([b[0] - t[0], b[1] - t[1]]); D = float(np.hypot(*h)); h = h / max(D, 1e-9); k = min(int(D // DD), len(table) - 2); A, B = table[k], table[k + 1]
    if A is None or B is None: return None
    f = D / DD - k; P = A["X"] * (1 - f) + B["X"] * f; near = A if f < .5 else B
    return dict(near, X=np.column_stack([t[0] + P[:, 1] * h[0], t[1] + P[:, 1] * h[1], P[:, 2]]))


def walk(name, table, step):
    _, R, zt, _ = CASES[name]; return {s: [at(table, np.array([ba.dock_lock(s)[0], MOUTH_Y, zt]), b) for b in ba.path(s, step, dz=10.0)] for s in range(1, 6)}


def score(j):
    """Every active position: touches a parked bundle, another lane's bell, or any channel (its own too)."""
    name, W = j; kind, R, zt, _ = CASES[name]; x = {s: ba.dock_lock(s)[0] for s in W}; n = 0; c = dict(bundle=0, bell=0, channel=0, any=0); worst = dict(bundle=1e9, bell=1e9, channel=1e9); th = []; bad = 0
    for s, o in W.items():
        for q in o[1:]:
            if q is None: bad += 1; continue
            X = q["X"]; n += 1; th.append(q["th"])
            g = dict(bundle=min(rb.seg_dist(X, W[r][0]["X"]) for r in W if r != s) - 2 * BR, bell=min(bell_gap(X, np.array([x[r], MOUTH_Y, zt]), R) for r in W if r != s) - BR - WALL / 2,
                     channel=1e9 if kind.startswith("roof") else min(min(rb.seg_dist(X, channel(x[r], R)) for r in W if r != s), rb.seg_dist(X[q["n_arc"] + 3:], channel(x[s], R)[:2])) - BR - CH_R)
            for m, v in g.items(): c[m] += v < 0; worst[m] = min(worst[m], float(v))
            c["any"] += min(g.values()) < 0
    return dict(n=n, unsolved=bad, touch_pct={m: round(100 * v / n, 1) for m, v in c.items()}, clear_mm={m: round(v, 1) for m, v in worst.items() if v < 1e8},
                th_max=round(max(th)), lowest=round(min(float(q["X"][:, 2].min()) for o in W.values() for q in o if q), 1), R=round(min(q["R"] for o in W.values() for q in o if q), 1))


def rub(j): s, na.STEP = j; return s, na.walk(("rub", s))[2]      # set here: a worker process doesn't see main's value


def hangers(j):
    h, W = j; poly = HANGERS[h]
    x = {s: ba.dock_lock(s)[0] for s in W}
    g = [min(plate_gap(q["X"], x[r], poly) for r in W if r != s) - BR for s, o in W.items() for q in o[1:] if q]
    return dict(n=len(g), touch_pct=round(100 * float(np.mean(np.array(g) < 0)), 1), clear_mm=round(min(g), 1))


def main():
    from multiprocessing import Pool
    step = int(os.environ.get("STEP", "85")); names = sys.argv[1:] or ["hook"] + list(CASES); data = {}
    solid = [n for n in names if n != "hook"]; Ds = np.arange(0, 560, DD)
    with Pool(int(os.environ.get("ARMS_WORKERS", "6"))) as p:
        T = p.map_async(span, [(n, D) for D in Ds[::-1] for n in solid], 2)
        if "hook" in names:
            W = dict(p.map(rub, [(s, step) for s in range(1, 6)], 1)); data |= dict(zip(["hook " + h for h in HANGERS], p.map(hangers, [(h, W) for h in HANGERS])))
        R = {(n, D): r for n, D, r in T.get()}
        data |= dict(zip(solid, p.map(score, [(n, walk(n, [R[n, D] for D in Ds], step)) for n in solid], 1)))
    for k, v in data.items(): print(k, v)
    json.dump(data, open(os.environ.get("OUT", os.path.join(rb.DATA, "no_arm_solids.json")), "w"), indent=1)


if __name__ == "__main__": main()
