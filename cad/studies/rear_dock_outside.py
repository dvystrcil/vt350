#!/usr/bin/env python3
"""STUDY: rear docks, the bundle slides through a gland, and its slack is a loop OUTSIDE, behind the back panel.
Is the loop's own pull enough to draw the bundle back out against the gland's drag?

    REAR_CACHE=walks.pkl python3 cad/studies/rear_dock_outside.py     # the pickle rear_dock_bundles.py verify writes; ~1 min

Loops, seen from the side, each in its own plane:
  C  leaves the gland straight back, curves down, and is clamped to the back panel DROP below, pointing at the panel.
     The wire's springiness makes the pull.
  U  leaves straight back, hangs, and comes up to a clamp CLAMP_D behind the panel. Weight makes the pull.
pull = -dE/dL: what the loop gains by being longer. wall_load: the forces the gland's two ends must put on the bundle to
hold the bends and side pulls on both sides of it. drag = mu * wall_load. The loop retracts the bundle only where
pull > drag; going out, the head feels pull + drag.
Approximation: the inside shapes are those solved under 0.42 N, not under each loop's own pull. Static; EI 2000.
Writes cad/data/rear_dock_outside.json."""
import json, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rear_dock_bundles as rb
import numpy as np
EI_B, GLAND_L, GLAND_Z, DROP, CLAMP_D = 2000.0, 30.0, 660.0, 250.0, 130.0
W0 = rb.ba.lrod.Y_WALL[1]            # the solver keeps y <= W0: here the back panel's outer face, y = W0 - distance behind


def _rod(kind, wire):
    ei, w, _ = rb.WIRES[wire]
    g1 = [0, 1.0, 0] if kind == "C" else [0, 0, 1.0]
    return rb.ba.Span(EI_B + ei, 36, g0=[0, -1.0, 0], g1=g1, w=rb.ba.lrod.W_LIN + w, z_ceil=3000.0)


def ends(kind):
    a = np.array([-245.0, W0, GLAND_Z])
    return a, (a - [0, 0, DROP] if kind == "C" else a - [0, CLAMP_D, 0])


def pull_of(R, v, a, b, L):
    """-dE/dL from the length constraints' multipliers; weight counted from the gland, where the length comes from."""
    ceq, jeq, cin, Jin = R.cons(a, b, L); g = R.energy(v, a, b, L, 0.0)[1]; act = np.where(cin(v) < 1e-3)[0]
    lam = np.linalg.lstsq(np.hstack([jeq(v).T, Jin[act].T]), -g, rcond=None)[0][:R.n]
    dE = R.energy(np.append(v, L), a, b, None, 0.0)[1][-1]
    return float(-(dE - 2 * lam.sum() / R.n) + R.w * a[2])


def shapes(R, a, b, lengths):
    """{length: least-energy solution}. A hanging U has two stable shapes, so each length is solved from a cold start,
    along the loop as it shortens, and as it grows from 300."""
    best = {}
    def keep(L, x):
        if x is not None and L in lengths:
            e = R.energy(x, a, b, L, 0.0)[0]
            if L not in best or e < best[L][0]: best[L] = (e, x)
        return x
    for L in lengths: keep(L, rb.settle(R, a, b, L, None))
    for walk in (sorted(lengths, reverse=True), sorted({*np.arange(300.0, max(lengths), 50.0), *lengths})):
        x = None
        for L in walk: x = keep(L, rb.settle(R, a, b, L, x))
    return {L: x for L, (_, x) in best.items()}


def outside(kind, wire, lengths):
    """One dict per length: pull, and at the gland the rod's force and moment on it (+y = into the printer)."""
    R = _rod(kind, wire); a, b = ends(kind); out = {}
    for L, x in shapes(R, a, b, lengths).items():
        X = R.unpack(x, a, b, L)[0]
        F, M = gland_side(R, X, rb.head_force(R, x, a, b, L), L)
        out[L] = dict(L=L, pull=pull_of(R, x, a, b, L), F=F.tolist(), M=M.tolist(), R=rb.bend_r(R, X), X=X.round(1).tolist(),
                      back=float(W0 - X[:, 1].min()), depth=float(GLAND_Z - X[:, 2].min()), rise=float(X[:, 2].max() - GLAND_Z))
    return [out[L] for L in lengths if L in out]


def gland_side(R, X, F_far, L):
    """Force and moment of a span ON the gland at its end a: equilibrium (weight, the far end), and EI x curvature."""
    d = X[1] - X[0]; ds = np.linalg.norm(d); c = np.cross(R.g0, d / ds); s = np.linalg.norm(c)
    ang = np.arctan2(s, R.g0 @ d / ds)
    return np.array([0, 0, -R.w * L]) - F_far, (c / s if s > 1e-9 else c) * R.EI * ang / ds


def wall_load(Fi, Mi, Fo, Mo, e, l):
    """|N1| + |N2| (N): what the walls carry. i: at the mouth inside the printer, o: at the outer mouth, l away along e."""
    p = lambda v: v - (v @ e) * e
    Fi, Fo, M = p(np.asarray(Fi, float)), p(np.asarray(Fo, float)), p(np.asarray(Mi, float) + np.asarray(Mo, float))
    N2 = -Fo + np.cross(e, M) / l            # moments about the inner mouth: M + l e x (Fo + N2) = 0
    return float(np.linalg.norm(-Fi - Fo - N2) + np.linalg.norm(N2))


def inside(W, wire):
    """Every solved head position of the sliding bundle: its length, force and moment on the gland."""
    c = next(k[0] for k in W if k[0].L == 0 and k[0].wire == wire); R = c.rod(EI_B); P = []
    for s in range(1, 6):
        for i, p in enumerate(W[(c, s, EI_B)]):
            if p["ok"]:
                F, M = gland_side(R, np.array(p["X"]), np.array(p["F"]), p["L"])
                P.append(dict(slot=s, parked=i == 0, L=p["L"], F=F, M=M, b=p["b"]))
    return P


def assess(P, O, lmin):
    """O: outside() over a range; lmin: loop left when the head is farthest."""
    Ls = np.array([o["L"] for o in O]); far = max(p["L"] for p in P); e = np.array([0, 1.0, 0]); rows = []
    col = lambda k: np.array([o[k] for o in O], float)
    at = lambda v, L: np.array([np.interp(L, Ls, q) for q in np.atleast_2d(v.T)]).squeeze()
    for p in P:
        L = lmin + far - p["L"]
        rows.append((float(at(col("pull"), L)), wall_load(p["F"], p["M"], at(col("F"), L), at(col("M"), L), -e, GLAND_L), p["parked"]))
    T, N = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
    used = [o for o in O if lmin - 1 <= o["L"] <= lmin + far - min(p["L"] for p in P) + 30]
    d = dict(lmin=lmin, pull=[float(T.min()), float(T.max())], wall=[float(N.min()), float(np.median(N)), float(N.max())],
             loop_R=min(o["R"] for o in used), back=max(o["back"] for o in used), depth=max(o["depth"] for o in used), rise=max(o["rise"] for o in used))
    for mu in (0.05, 0.1, 0.2, 0.3): d[f"mu{mu}"] = dict(stuck_pct=float(100 * np.mean(T <= mu * N)), head_out=float((T + mu * N).max()))
    return d


def _job(j): return j, outside(j[0], j[1], [float(v) for v in range(300, 1001, 50)])


def main():
    import __main__; __main__.Cfg = rb.Cfg
    from multiprocessing import Pool
    W = pickle.load(open(os.environ["REAR_CACHE"], "rb")); res = {}
    jobs = [("C", "0.8"), ("C", "1.0"), ("U", "none"), ("U", "0.8"), ("C", "none")]
    P = {"none": inside(W, "none"), "0.8": inside(W, "0.8")}; P["1.0"] = P["0.8"]     # 1.0: shapes as 0.8, moments below
    for w, q in P.items(): print("inside", w, "length", round(min(p["L"] for p in q)), "..", round(max(p["L"] for p in q)))
    k = (EI_B + rb.WIRES["1.0"][0]) / (EI_B + rb.WIRES["0.8"][0]); P["1.0"] = [dict(p, F=p["F"] * k, M=p["M"] * k) for p in P["0.8"]]
    with Pool(5) as pool:
        for (kind, wire), O in pool.imap_unordered(_job, jobs):
            for lmin in (300.0, 400.0, 500.0):
                r = assess(P[wire], O, lmin); res[f"{kind} {wire} {lmin:.0f}"] = r
                print(kind, wire, {a: ([round(x, 2) for x in v] if isinstance(v, list) else {m: round(x, 2) for m, x in v.items()} if isinstance(v, dict) else round(v)) for a, v in r.items()}, flush=True)
            res[f"{kind} {wire} shapes"] = [dict(L=o["L"], pull=o["pull"], X=o["X"]) for o in O]
    # any other source of pull (a dancer, a reel): what the inside alone asks of the gland
    for w in ("none", "0.8"):
        N = [wall_load(p["F"], p["M"], np.zeros(3), np.zeros(3), np.array([0, -1.0, 0]), GLAND_L) for p in P[w]]
        res[f"inside only {w}"] = [float(np.median(N)), float(max(N))]; print("inside only", w, "wall load median, max", res[f"inside only {w}"])
    json.dump(res, open(os.path.join(rb.DATA, "rear_dock_outside.json"), "w"), indent=1); print("rear-dock-outside: OK")


if __name__ == "__main__": main()
