#!/usr/bin/env python3
"""STUDY: rear docks, no arms, no dancers: each tool's bundle is a FIXED length, kept in shape by piano wire tied along
all of it. Does it reach, how high does the parked loop stand, how tight does it bend, and how hard does it push?

    python3 cad/studies/rear_dock_bundles.py scan      # slot 1 (a corner, the longest reach), every design, coarse; ~1 min
    python3 cad/studies/rear_dock_bundles.py verify    # REAR_CFGS: chosen designs, all five slots, parked neighbours checked

Read-only, opens no model. The rod is bowden_arms_reach.Span (the discrete elastic rod of #244/#312), clamped at both
ends: in a gland at the rear (tilt: degrees above level, pointing at the front; 90 = straight up) and straight up out
of the O2S lock. The walk follows each shape from the one before, starting parked, as the real bundle would.
Static only: no inertia, no friction, round wire (equal stiffness both ways), no natural curl.
Writes cad/data/rear_dock_bundles_<mode>.json. Findings: cad/studies/rear-docks.md."""
import json, math, os, pickle, sys
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
from collections import namedtuple
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bowden_arms_reach as ba, rear_docks as rd
from rod import seg_dist
DATA = os.path.join(os.path.dirname(HERE), "data")
E_STEEL, RHO_G = 200000.0, 7.85e-6 * 9.81               # MPa; N/mm^3
def _wire(d, n=1): return (n * E_STEEL * math.pi * d**4 / 64, n * RHO_G * math.pi * d * d / 4, d)
WIRES = {"none": (0.0, 0.0, 0.0), "0.8": _wire(0.8128), "1.0": _wire(1.0), "2x1.0": _wire(1.0, 2)}  # EI, weight, d
LOCK_Z = ba.HEAD_Z + 10.0                               # lite-80 raised the gantry 10
STATION_TOP = 505.5                                     # the motors, now at the front
HEAD_TOP = LOCK_Z + 0.3
X_SLOT = {s: rd.turn_x(ba.NOZZLE_DOCK[6 - s]) for s in range(1, 6)}   # slot 1 stays the left one
NOZ_X, N = (-416.0, -74.0), 36
BUNDLE_W = ba.BUNDLE_W
PULL = 0.42      # N: L = 0 means the bundle SLIDES through the gland under this pull (lite-81's dancer), for comparison


class Cfg(namedtuple("Cfg", "exit_y exit_z tilt L wire ceil")):
    def exit(s, slot): return np.array([X_SLOT[slot] - rd.LOCK_DX, s.exit_y, s.exit_z])
    def rod(s, EI_bundle):
        ei, w, _ = WIRES[s.wire]; t = math.radians(s.tilt)
        return ba.Span(EI_bundle + ei, N, g0=[0, -math.cos(t), math.sin(t)], g1=ba.DOWN, w=ba.lrod.W_LIN + w, z_ceil=s.ceil)


def path(slot, step):
    """Lock positions: parked, straight out to the front, then a serpentine over what the nozzle can print."""
    r = rd.reach(); y_lo, y_hi = max(r["y"][0], rd.SQUARE_Y[0]), min(r["y_heads"], rd.SQUARE_Y[1])
    ys = ba._grid(y_lo, y_hi, step)[::-1]; xs = ba._grid(*NOZ_X, step); x0 = X_SLOT[slot]
    P = [(x0, y) for y in np.linspace(r["dock_y"], ys[0], 4)]
    xo = xs if abs(xs[0] - x0) < abs(xs[-1] - x0) else xs[::-1]
    P += [(x, ys[0]) for x in np.linspace(x0, xo[0], 1 + math.ceil(abs(x0 - xo[0]) / step))[1:-1]]
    for j, y in enumerate(ys): P += [(x, y) for x in (xo if j % 2 == 0 else xo[::-1])]
    return [np.array([x - rd.LOCK_DX, y - rd.LOCK_DY, LOCK_Z]) for x, y in P]


def settle(R, a, b, L, prev=None):
    """L = 0: slides. Span counts weight from Z 0, so its T is the pull at the gland less the weight x the gland's height."""
    s = ba.solve_span(R, a, b, L or None, 0.0 if L else PULL - R.w * a[2], prev=prev)
    return None if s is None else s[0]


def head_force(R, v, a, b, L):
    """Force of the bundle ON the head (N), from the length constraints' multipliers (as lrod.Rod.head_force)."""
    ceq, jeq, cin, Jin = R.cons(a, b, L); g = R.energy(v, a, b, L, 0.0)[1]
    act = np.where(cin(v) < 1e-3)[0]; A = np.hstack([jeq(v).T, Jin[act].T])
    lam = np.linalg.lstsq(A, -g, rcond=None)[0][:R.n]
    X = R.unpack(v, a, b, L)[0]; D = np.diff(X, axis=0); ds = L / R.n
    dE = -R.EI / ds**3 * D[-2] - R.EI / ds**2 * R.g1 + lam[-1] * 2 * D[-1] / ds
    dE[2] += 0.5 * R.w * ds
    return -dE


def bend_r(R, X):
    D = np.diff(X, axis=0); ds = np.linalg.norm(D, axis=1).mean(); t = D / np.linalg.norm(D, axis=1)[:, None]
    t = np.vstack(([] if R.g0 is None else [R.g0]) + [t, R.g1]); return float((ds / np.maximum(np.arccos(np.clip((t[1:] * t[:-1]).sum(1), -1, 1)), 1e-9)).min())


def walk(job):
    c, slot, EI, step = job; R = c.rod(EI); a = c.exit(slot); d = WIRES[c.wire][2]
    prev, out = None, []
    for b in getattr(c, "path", path)(slot, step):      # a design may bring its own docks (rear_dock_ways G)
        x = settle(R, a, b, c.L, prev)
        if x is None: out.append(dict(b=b.tolist(), ok=False)); prev = None; continue
        prev = x; X, L = R.unpack(x, a, b, c.L or None); F = head_force(R, x[:3 * (N - 1)], a, b, L)
        r = bend_r(R, X)
        out.append(dict(b=b.tolist(), ok=True, X=X.round(1).tolist(), F=F.round(3).tolist(), R=r, L=float(L), top=float(X[:, 2].max()),
                        sag=float(X[1:-1, 2].min() - HEAD_TOP), mpa=E_STEEL * d / 2 / r))
    return job, out


def summary(walks):
    w = [p for o in walks for p in o]; ok = [p for p in w if p["ok"]]; pk = [o[0] for o in walks if o[0]["ok"]]
    if not ok or len(pk) < len(walks): return dict(unsolved=len(w) - len(ok), parked=False)
    F = np.array([p["F"] for p in ok]); Fp = np.array([p["F"] for p in pk])
    return dict(parked=True, unsolved=len(w) - len(ok), n=len(w), minR=min(p["R"] for p in ok), parkR=min(p["R"] for p in pk),
                top=max(p["top"] for p in ok), park_top=max(p["top"] for p in pk), sag=min(p["sag"] for p in ok),
                mpa=max(p["mpa"] for p in ok), travel=max(p["L"] for p in ok) - min(p["L"] for p in ok), F=float(np.linalg.norm(F, axis=1).max()), Fxy=float(np.linalg.norm(F[:, :2], axis=1).max()),
                hat_y=[min((q[1] for p in ok for q in p["X"] if q[2] > 675), default=None), max((q[1] for p in ok for q in p["X"] if q[2] > 675), default=None)],
                park_F=[float(Fp[:, 1].min()), float(Fp[:, 1].max()), float(Fp[:, 2].min()), float(Fp[:, 2].max())])


def neighbours(walks):
    """Closest the active bundle's centreline comes to any parked one, and the share of positions that touch."""
    worst, hit, n = 1e9, 0, 0
    for s, o in walks.items():
        for p in o[1:]:
            if not p["ok"]: continue
            X = np.array(p["X"]); m = min(seg_dist(X, np.array(walks[q][0]["X"])) for q in walks if q != s)
            n += 1; hit += m < BUNDLE_W; worst = min(worst, m)
    return dict(closest=float(worst), touch_pct=100.0 * hit / max(n, 1))


def run(cfgs, slots, EIs, step):
    from multiprocessing import Pool
    jobs = [(c, s, e, step) for c in cfgs for s in slots for e in EIs]; res = {}
    cache = os.environ.get("REAR_CACHE")          # a pickle: re-run the analysis without solving again
    if cache and os.path.exists(cache): res = pickle.load(open(cache, "rb"))
    todo = [j for j in jobs if j[:3] not in res]
    with Pool(int(os.environ.get("ARMS_WORKERS", "10"))) as p:
        for (c, s, e, _), o in p.imap_unordered(walk, todo): res[(c, s, e)] = o
    if cache: pickle.dump(res, open(cache, "wb"))
    return {j[:3]: res[j[:3]] for j in jobs}


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "scan"; rows = []
    if mode == "scan":
        cfgs = [Cfg(470.0, z, t, L, w, ce) for z in (600.0, 670.0) for t in (45, 90) for L in (560, 620, 680, 740)
                for w in ("0.8", "1.0") for ce in (679.0, 850.0, 1200.0) if z < ce - 5]
        slots, EIs, step = (1,), (2000.0,), 115
    else:
        cfgs = [Cfg(*c) for c in json.loads(os.environ["REAR_CFGS"])]; slots, EIs, step = range(1, 6), (2000.0,), 85
    res = run(cfgs, slots, EIs, step)
    if mode != "scan":               # the bundle's own stiffness isn't measured: the corner slot, soft and stiff
        for (c, s, e), o in run(cfgs, (1,), (700.0, 7000.0), step).items():
            rows.append(dict(cfg=c._asdict(), EI=e, slots=[s], **summary([o])))
    for c in cfgs:
        for e in EIs:
            w = {s: res[(c, s, e)] for s in slots}; r = dict(cfg=c._asdict(), EI=e, **summary(list(w.values())))
            if mode != "scan" and r["parked"]: r.update(neighbours(w))
            rows.append(r)
            print({k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
    json.dump(rows, open(os.path.join(DATA, f"rear_dock_bundles_{mode}.json"), "w"), indent=1)
    print("rear-dock-bundles: OK")


if __name__ == "__main__": main()
