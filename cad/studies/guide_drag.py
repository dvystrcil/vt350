#!/usr/bin/env python3
"""How hard does the bundle press on the guides it slides through, and what does that cost at the head?

A limp cord presses with pull x angle (the capstan rule), and every drag table in rear-docks.md and no-arm-ideas.md used that.
The bundle is stiff. An open saddle doesn't care: nothing outside the bend pushes back. A tunnel does: a bend tighter than the
pull alone would make has to be forced, and the bundle then presses on both walls. This is that pinch.
Flat model: the bundle lies off the guide's centre line by u (outwards +), within the spare room c each side in a tunnel,
only u >= 0 on an open saddle. The shape with the least bending + pull energy; the walls' pushes are what holds it there.

    python3 cad/studies/guide_drag.py        # numpy + scipy; seconds; writes cad/data/guide_drag.json
Springy bundle, no curl, no filament sliding inside the tube, friction assumed. Small offsets only, which
is right inside a tunnel; an open saddle gets the capstan load instead, the most it can have. Opens no model."""
import json, math, os
import numpy as np
from scipy.optimize import lsq_linear
SPARE = 0.3                                # runway channel: 9.8 inside for a 9.2 bundle (no_arm_solids.CH_R)
LEAD = 150.0                               # straight before the first bend and after the last
PULL = 0.42
GUIDES = {                                 # (radius, degrees, walls on both sides?) from the wheel to the head; None = separate guides
    "hump (arms, runway)": [(33, 107, False)],
    "arm tip, sharpest": [(40, 150, False)],                  # the chain turns with the bundle, so it is counted as open
    "runway elbow R25 + bell": [(25, 90, True), (25, 20, False)],
    "roof elbow R35 + bell": [(35, 90, True), (35, 19, False)]}
ROUTES = {"arms": ["hump (arms, runway)", "arm tip, sharpest"], "runway": ["hump (arms, runway)", "runway elbow R25 + bell"], "roof mouths": ["roof elbow R35 + bell"]}


def load(EI, T, bends, c=SPARE, ds=1.0):
    """Sum of the walls' pushes (N) along bends in a row, with straight, tangent ends. A straight before a tunnel is a tunnel too."""
    if not any(b[2] for b in bends): return T * math.radians(sum(b[1] for b in bends))
    k0, lo, hi = [np.zeros(int(LEAD / ds))], [np.full(int(LEAD / ds), -c if bends[0][2] else -np.inf)], [np.full(int(LEAD / ds), c if bends[0][2] else np.inf)]
    for R, deg, both in bends:
        n = round(R * math.radians(deg) / ds); k0.append(np.full(n, math.radians(deg) / (n * ds))); lo.append(np.full(n, -c if both else 0.0)); hi.append(np.full(n, c if both else np.inf))
    n = int(LEAD / ds); k0.append(np.zeros(n)); lo.append(np.full(n, -np.inf)); hi.append(np.full(n, np.inf))
    k, lo, hi = map(np.concatenate, (k0, lo, hi)); n = len(k); I = np.eye(n)
    D1, D2 = np.diff(I, axis=0) / ds, np.diff(I, 2, axis=0) / ds**2
    B = -(D2 + (k[1:-1]**2)[:, None] * I[1:-1]); H = ds * (EI * B.T @ B + T * D1.T @ D1); g = ds * (EI * B.T @ k[1:-1] + T * k)     # curvature = k0 - u'' - k0^2 u
    H += 1e-9 * np.trace(H) / n * I; L = np.linalg.cholesky(H)
    r = lsq_linear(L.T, -np.linalg.solve(L, g), (lo, hi), method="bvls", max_iter=5000, tol=1e-12)
    if not r.success: raise RuntimeError(r.message)
    return float(np.abs(H @ r.x + g).sum())


def through(EI, T, bends, mu, c=SPARE):
    """Pull at the head while it draws the bundle out: the pull at the wheel plus friction. The load is taken at the mean pull."""
    out = T
    for _ in range(6): out = T + mu * load(EI, (T + out) / 2, bends, c)
    return out


def job(j):
    """one number: ("load", EI, bends, spare) or ("head", EI, route, mu)"""
    kind, EI, what, x = j
    if kind == "load": return load(EI, PULL, what, x)
    T = PULL
    for name in ROUTES[what]: T = through(EI, T, GUIDES[name], x)
    return T


def main():
    from multiprocessing import Pool
    elbow = GUIDES["runway elbow R25 + bell"]
    J = {f"load, {name}, EI {EI}": ("load", EI, b, SPARE) for EI in (700, 2000, 2800, 6000) for name, b in GUIDES.items()}
    J |= {f"head, {r}, EI {EI}, mu {mu}": ("head", EI, r, mu) for EI in (1, 700, 2000, 2800, 6000) for r in ROUTES for mu in (0.1, 0.2)}
    J |= {f"load, runway elbow, EI 2000, spare {c}": ("load", 2000, elbow, c) for c in (1.0, 2.0)}
    J |= {f"load, tunnel R{R} 90 deg, EI 2000": ("load", 2000, [(R, 90, True)], SPARE) for R in (25, 35, 50, 70, 100)}
    with Pool(int(os.environ.get("ARMS_WORKERS", "6"))) as p: data = {k: round(v, 2) for k, v in zip(J, p.map(job, J.values(), 1))}
    for k, v in data.items(): print(f"{k}: {v} N")
    json.dump(data, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "guide_drag.json"), "w"), indent=1)


if __name__ == "__main__": main()
