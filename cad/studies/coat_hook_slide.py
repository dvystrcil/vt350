#!/usr/bin/env python3
"""STUDY (coat-hook-bench.md): where does the collar of the coat hook REALLY settle on its rail?   python3 cad/studies/coat_hook_slide.py

no_arm_ideas.py put the collar at the rail's top and asked only whether the bundles then miss each other. Here the collar is
fixed on the bundle, `arc` mm above the lock, and is free to slide along the rail and to turn on its pins: the shape of least energy.
Planar (the collar docks straight along its own lane), static, frictionless. Y, Z as in the model; EI N mm2, pull N."""
import json, math, os
import numpy as np
from scipy.optimize import minimize
LOCK, EXIT, W = (-9.08, 560.11), (449.0, 678.0), 5.8e-4       # docked lock; rear entry; bundle weight N/mm
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "coat_hook_slide.json")
NB, NA = 20, 34                                               # chords lock -> collar, collar -> entry


def line(top, low): return lambda y: top[1] + (y - top[0]) * (low[1] - top[1]) / (low[0] - top[0])


def solve(EI, T, arc, dy, rail=None, at=None, prev=None, entry=EXIT):
    """Head `dy` mm short of docked. rail: the collar's z is rail(y). at: the collar is held there. Neither: free.
    Returns q (collar y, z), E (N mm), L (collar -> entry), x (the unknowns, for prev), tilt (collar, deg over level)."""
    a, e = np.array([LOCK[0] + dy, LOCK[1]]), np.array(entry); db = arc / NB
    def parts(x):
        th, da = x[:-1], x[-1] / NA; ds = np.r_[np.full(NB, db), np.full(NA, da)]
        return th, da, ds, ds * np.cos(th), ds * np.sin(th)
    def E(x):
        th, da, ds, cy, sz = parts(x); d = np.diff(np.r_[math.pi / 2, th]); j = np.r_[db / 2, np.full(NB - 1, db), (db + da) / 2, np.full(NA - 1, da)]
        z = a[1] + np.cumsum(sz) - sz / 2                    # paid-out bundle hangs from the entry, so its weight counts from there
        return float(EI / 2 * np.sum(d * d / j) + W * np.sum(ds * (z - e[1])) + T * x[-1])
    def jac(x):
        g = np.empty_like(x); th, da, ds, cy, sz = parts(x); d = np.diff(np.r_[math.pi / 2, th])
        j = np.r_[db / 2, np.full(NB - 1, db), (db + da) / 2, np.full(NA - 1, da)]; k = EI * d / j
        up = np.r_[np.cumsum((ds)[::-1])[::-1][1:], 0] + ds / 2  # bundle length lifted by turning chord i
        g[:-1] = k - np.r_[k[1:], 0] + W * cy * up
        z = a[1] + np.cumsum(sz) - sz / 2; s = np.sin(th[NB:]) / NA; zi = np.cumsum(s) - s / 2
        dj = np.r_[np.zeros(NB), .5, np.ones(NA - 1)] / NA
        g[-1] = -EI / 2 * np.sum(d * d / j**2 * dj) + W * (np.sum(z[NB:] - e[1]) / NA + da * np.sum(zi)) + T
        return g
    def q(x): _, _, _, cy, sz = parts(x); return a + [cy[:NB].sum(), sz[:NB].sum()]
    def end(x): _, _, _, cy, sz = parts(x); return (a + [cy.sum(), sz.sum()] - e)
    def dend(x): th, _, ds, cy, sz = parts(x); return np.c_[np.array([-sz, cy]), [np.cos(th[NB:]).sum() / NA, np.sin(th[NB:]).sum() / NA]]
    def dq(x): J = dend(x); J[:, NB:] = 0; return J
    cons = [{"type": "eq", "fun": end, "jac": dend}]
    if rail:
        def drail(x): J, y = dq(x), q(x)[0]; return J[1] - (rail(y + .01) - rail(y - .01)) / .02 * J[0]
        cons.append({"type": "eq", "fun": lambda x: q(x)[1] - rail(q(x)[0]), "jac": drail})
    if at is not None: cons.append({"type": "eq", "fun": lambda x: q(x) - np.array(at, float), "jac": dq})
    far = np.linalg.norm(e - a); fresh = [np.r_[np.linspace(math.pi / 2, t, NB), np.full(NA, t), max(far - d, 60)] for t, d in ((.05, 110), (.2, 90), (-.05, 130))]
    k = np.r_[np.ones(NB + NA), arc]; e0 = EI / arc           # all unknowns and the energy near 1: stiff bundles then converge too
    c2 = [dict(c, fun=lambda u, f=c["fun"]: f(u * k) / arc, jac=lambda u, f=c["jac"]: f(u * k) * k / arc) for c in cons]
    def off(u):                                              # how far from balanced: the energy's slope no constraint carries, and the constraints' own error
        g = jac(u * k) * k / e0; J = np.vstack([np.atleast_2d(c["jac"](u)) for c in c2])
        return np.abs(g - J.T @ np.linalg.lstsq(J.T, g, rcond=None)[0]).max() + 1e3 * max(np.abs(c["fun"](u)).max() for c in c2)
    bounds = [(-4, 4)] * (NB + NA) + [(.2, far / arc + 2)]
    for u in [x / k for x in ([] if prev is None else [prev]) + fresh]:
        for _ in range(4):                                   # the solver may stop early and say so, or not: only the balance counts
            r = minimize(lambda u: E(u * k) / e0, u, jac=lambda u: jac(u * k) * k / e0, method="SLSQP", bounds=bounds, constraints=c2, options={"maxiter": 600, "ftol": 1e-10})
            u = r.x; ok = np.isfinite(u).all() and off(u) < 2e-3
            if ok or not np.isfinite(u).all(): break
        if ok: break
    else: return None
    r.x, r.fun = u * k, E(u * k)
    return dict(q=q(r.x), E=r.fun, L=float(r.x[-1]), x=r.x, tilt=math.degrees((r.x[NB - 1] + r.x[NB]) / 2))


CASES = [(700.0, .42, 163.9), (2000.0, .42, 167.5), (4000.0, .84, 167.6), (6000.0, 1.26, 167.7)]


TOP, LOW, LIP = (100.0, 670.0), (187.5, 636.0), (225.0, 606.0)   # the rail, then its flared low end (collar centre)
def RAIL(y): return line(TOP, LOW)(y) if y <= LOW[0] else line(LOW, LIP)(y)
DOCK = (120, 100, 90, 80, 70, 60, 50, 40, 30, 20, 10, 0)


def dock(EI, T, arc):
    """The head coming in by hand: the collar flies free until it would sink under the rail, then rides on it."""
    out, v = [], None
    for dy in DOCK:
        r = solve(EI, T, arc, dy); on = bool(r and r["q"][0] <= LIP[0] and r["q"][1] < RAIL(r["q"][0]))
        if on:
            s = [solve(EI, T, arc, dy, rail=RAIL, prev=p) for p in (v, r["x"]) if p is not None]; r = min((q for q in s if q), key=lambda q: q["E"], default=None); v = r and r["x"]
        if r is None: raise RuntimeError(f"no shape: EI {EI} pull {T} head {dy} short")
        out.append(dict(r, dy=dy, on=on))
    return out


def shape(r, arc, dy):
    """The bundle's centre line, lock to entry."""
    ds = np.r_[np.full(NB, arc / NB), np.full(NA, r["x"][-1] / NA)]; th = r["x"][:-1]
    return np.array([LOCK[0] + dy, LOCK[1]]) + np.r_[[[0, 0]], np.cumsum(np.c_[ds * np.cos(th), ds * np.sin(th)], axis=0)]


def main():
    data = []
    for EI, T, arc in CASES:
        P = dock(EI, T, arc); push = [(P[i]["E"] - P[i + 1]["E"]) / (P[i + 1]["dy"] - P[i]["dy"]) for i in range(len(P) - 1)]
        print(f"EI {EI:.0f} pull {T}:", *["%d:(%.0f,%.0f)%s" % (p["dy"], *p["q"], "*" if p["on"] else "") for p in P], f"| push at most {max(push):.2f} N, tilt {min(p['tilt'] for p in P):.0f}..{max(p['tilt'] for p in P):.0f}")
        data.append(dict(EI=EI, pull=T, arc=arc, push=max(push), steps=[dict(dy=p["dy"], on=p["on"], q=np.round(p["q"], 2).tolist(), tilt=round(p["tilt"], 1), L=round(p["L"], 1), X=np.round(shape(p, arc, p["dy"]), 1).tolist()) for p in P]))
    json.dump(dict(rail=[TOP, LOW, LIP], cases=data), open(OUT, "w")); print("coat-hook-slide: OK   (* = on the rail)")


if __name__ == "__main__": main()
