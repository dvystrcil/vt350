#!/usr/bin/env python3
"""STUDY: ways to drop the bowden arms with TODAY'S gantry and front docks, without making the printer bigger.

    python3 cad/studies/no_arm_ideas.py [name ...]     # ~1-2 min with 6 workers; read-only, opens no model

Each Idea is where the bundle enters the free space (y, z), what it is (EI, w, width) and what pulls it:
  runway, drawer  a fixed channel under the ceiling takes the bundle forward to a rounded mouth above its own dock
  hook            today's rear exits; a parked bundle's collar rides up two fixed rails and hangs at the ceiling
  loop            exit just behind the EMU; one turn of bundle on the roof breathes (big when parked, small when far)
  hookloop        hook and loop together: no arms, no wheels, no weights
  rub             today's rear exits and nothing else; how do the bundles meet?
  tube            as rub, but PTFE only (power and data by contacts)
Same rod model and limits as rear_dock_ways.py: static, frictionless shapes, mouths are points. Findings: no-arm-ideas.md.
Writes cad/data/no_arm_ideas.json (merging the names run)."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rear_dock_bundles as rb
import numpy as np
from collections import namedtuple
FINE = int(os.environ.get("FINE", "1"))                     # 2: twice the points along every bundle (slower; the shapes move a few mm)
rb.N, HOOK_N = rb.N * FINE, 24 * FINE
STEP = 85                                                   # mm between head positions
ba, OUT = rb.ba, os.path.join(rb.DATA, "no_arm_ideas.json" if os.environ.get("FINE", "1") == "1" else "no_arm_ideas_fine.json")
W_TUBE = math.pi / 4 * (4.0**2 - 2.5**2) * 2.2e-6 * 9.81     # PTFE 4 x 2.5 with no filament in it (N/mm)
LOOP_RMIN = 32.0                                            # the breathing loop's radius with the head farthest away


class Idea(namedtuple("Idea", "y z EI w width loop pull tilt", defaults=(2000.0, ba.lrod.W_LIN, 9.2, False, rb.PULL, None))):
    def exit(s, slot): return np.array([ba.dock_lock(slot)[0], s.y, s.z])
    def g0(s):                                           # tilt: the mouth holds the bundle that many degrees below level
        return None if s.tilt is None else np.array([0, -math.cos(math.radians(s.tilt)), -math.sin(math.radians(s.tilt))])
    def rod(s): return ba.Span(s.EI, rb.N, g0=s.g0(), g1=ba.DOWN, w=s.w, z_ceil=679.0)


IDEAS = {"runway": Idea(90, 635), "hook": Idea(449, 678), "loop": Idea(230, 678, loop=True), "rub": Idea(449, 678),
         "tube": Idea(449, 678, EI=5000.0, w=W_TUBE, width=4.0)}
for y in (60, 120, 160): IDEAS[f"runway_y{y}"] = Idea(y, 635)
for y in (50, 90):
    for z in (655, 668): IDEAS[f"runway_y{y}_z{z}"] = Idea(y, z)
for e in (700, 6000): IDEAS[f"runway_ei{e}"] = Idea(90, 635, EI=float(e)); IDEAS[f"loop_ei{e}"] = Idea(230, 678, EI=float(e), loop=True)
IDEAS["loop_z650"] = Idea(230, 650, loop=True)
for e in (700, 6000): IDEAS[f"rub_ei{e}"] = Idea(449, 678, EI=float(e))
for z in (620, 640):                                        # the bundle enters lower than the hook holds the parked ones
    for e in (2000, 6000): IDEAS[f"rub_z{z}_ei{e}"] = Idea(449, z, EI=float(e))
for z in (655, 668): IDEAS[f"runway_y50_z{z}_ei6000"] = Idea(50, z, EI=6000.0)
IDEAS |= {"rub_ei4000": Idea(449, 678, EI=4000.0), "rub_ei4000_pull0.84": Idea(449, 678, EI=4000.0, pull=0.84), "rub_ei6000_pull1.26": Idea(449, 678, EI=6000.0, pull=1.26),
          "rub_ei6000_tilt45": Idea(449, 678, EI=6000.0, tilt=45), "rub_ei2000_tilt45": Idea(449, 678, tilt=45)}
IDEAS["hookloop"] = Idea(449, 678, loop=True)
HOOKS = [       # the rails start where the collar is 60 mm before the head is docked
         (70, 670.0), (100, 670.0), (100, 662.0)]


def loop_r(R0, out): return R0 - out / (2 * math.pi)        # one turn, `out` mm paid out
def loop_pull(EI, R): return EI / (2 * R * R)


def solve(R, a, b, T, prev=None, **k):
    s = ba.solve_span(R, a, b, None, T - R.w * a[2], prev=prev, **k); return None if s is None else s[0]


def walk(job):
    name, slot = job; i = IDEAS[name]; R, a = i.rod(), i.exit(slot); prev, out, P = None, [], ba.path(slot, STEP, dz=10.0)
    if i.loop:                                           # the farthest reach sets how much the loop must hold
        x = solve(R, a, max(P, key=lambda b: np.linalg.norm(b - a)), loop_pull(i.EI, LOOP_RMIN)); Lfar = x[-1]
    T = loop_pull(i.EI, 60.0) if i.loop else i.pull
    for b in P:
        for _ in range(4 if i.loop else 1):              # the loop's pull depends on how much it has paid out
            x = solve(R, a, b, T, prev)
            if x is None: break
            if i.loop: T = loop_pull(i.EI, max(loop_r(LOOP_RMIN, x[-1] - Lfar), 25.0))
        if x is None: out.append(None); prev = None; continue
        prev = x; X, L = R.unpack(x, a, b, None)
        t = (X[1] - X[0]) / np.linalg.norm(X[1] - X[0])
        out.append(dict(X=X, L=float(L), T=T, R=rb.bend_r(R, X), turn=math.degrees(math.acos(np.clip(-t[2], -1, 1))),
                        F=float(np.linalg.norm(rb.head_force(R, x[:3 * (rb.N - 1)], a, b, L)))))
    return name, slot, out


def crossing(A, B):
    """z of A minus z of B at every place the two cross seen from above."""
    p, d, r, e = A[:-1, None], np.diff(A, axis=0)[:, None], B[None, :-1], np.diff(B, axis=0)[None]; f = r - p
    D = d[..., 0] * e[..., 1] - d[..., 1] * e[..., 0]; ok = np.abs(D) > 1e-9; D = np.where(ok, D, 1.0)
    u, v = (f[..., 0] * e[..., 1] - f[..., 1] * e[..., 0]) / D, (f[..., 0] * d[..., 1] - f[..., 1] * d[..., 0]) / D
    m = ok & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
    return ((p + u[..., None] * d)[..., 2] - (r + v[..., None] * e)[..., 2])[m].tolist()


def parked_on_hook(i, slot, hy, hz):
    """Exit -> collar held level at (hy, hz) over its own lane -> lock, at the dancer's pull."""
    a, b = i.exit(slot), ba.path(slot, 85, dz=10.0)[0]; c = np.array([a[0], hy, hz]); f = np.array([0, -1.0, 0])
    A = ba.Span(i.EI, HOOK_N, g0=i.g0(), g1=f, w=i.w, z_ceil=679.0); B = ba.Span(i.EI, HOOK_N, g0=f, g1=ba.DOWN, w=i.w, z_ceil=679.0)
    x, y = solve(A, a, c, i.pull), solve(B, c, b, i.pull)
    return np.vstack([A.unpack(x, a, c, None)[0], B.unpack(y, c, b, None)[0][1:]])


def climb(i, slot, hy, hz):
    """Docking: where the loose bundle's collar point is as the head comes in, and the work to lift it onto the hook.
    The collar sits on the bundle where the hook holds it: the length of the hook -> lock span above the lock."""
    a, lock = i.exit(slot), ba.path(slot, 85, dz=10.0)[0]; R = i.rod(); c = np.array([a[0], hy, hz]); f = np.array([0, -1.0, 0])
    A = ba.Span(i.EI, HOOK_N, g0=i.g0(), g1=f, w=i.w, z_ceil=679.0); B = ba.Span(i.EI, HOOK_N, g0=f, g1=ba.DOWN, w=i.w, z_ceil=679.0)
    x, y = solve(A, a, c, i.pull), solve(B, c, lock, i.pull); arc = float(y[-1]); free, xs, v = [], [], None
    for dy in (120, 100, 80, 60, 40, 20, 0):
        b = lock + [0, dy, 0]; v = solve(R, a, b, i.pull, v); X, L = R.unpack(v, a, b, None)
        k = (1 - arc / L) * R.n; n = int(k); q = X[n] + (k - n) * (X[n + 1] - X[n]); free.append([float(q[1]), float(q[2])]); xs.append(float(q[0] - a[0]))
    E = lambda S, u, p, q: float(S.energy(u, p, q, None, i.pull - S.w * a[2])[0])
    return dict(slot=slot, arc=arc, free=free, xs=xs, lift_J=(E(A, x, a, c) + E(B, y, c, lock) - E(R, v, a, lock)) / 1000)


def in_entry(W, arc):
    """The collar is fixed on the bundle: % of positions where it is drawn into the entry, and how far past it goes."""
    L = np.array([p["L"] for o in W.values() for p in o[1:] if p]); d = arc + 10 - L
    return float(100 * np.mean(d > 0)), float(max(d.max(), 0))


def rail_gaps(job):
    """Closest an active bundle, and its own collar, come to the rails and parked bundles of the OTHER lanes (centres)."""
    s, o, parked, rails, arc = job; g = dict(bundle_rail=1e9, collar_rail=1e9, collar_bundle=1e9)
    for p in o[1:]:
        if p is None: continue
        X = p["X"]; D = np.cumsum(np.linalg.norm(np.diff(X[::-1], axis=0), axis=1)); c = X[::-1][1 + min(int(np.searchsorted(D, arc)), len(D) - 1)]
        C = np.array([c - [10, 0, 0], c + [10, 0, 0]])
        for q in parked:
            if q == s: continue
            for r in rails[q]: g["bundle_rail"] = min(g["bundle_rail"], float(rb.seg_dist(X, r))); g["collar_rail"] = min(g["collar_rail"], float(rb.seg_dist(C, r)))
            g["collar_bundle"] = min(g["collar_bundle"], float(rb.seg_dist(C, parked[q])))
    return g


def score_slot(job):
    s, o, parked, width = job; n = hit = flips = over = under = 0; worst, side = 1e9, {}
    for p in o[1:]:
        if p is None: continue
        g = {q: rb.seg_dist(p["X"], P) for q, P in parked.items() if q != s}; m = min(g.values()); n += 1; worst = min(worst, m); hit += m < width
        for q in g:
            for dz in crossing(p["X"], parked[q]):
                over += dz > 0; under += dz <= 0; flips += side.get(q, dz) * dz < 0; side[q] = dz
    return s, n, hit, float(worst), over, under, flips


def score(pool, W, parked, width):
    """Touching, and how: over or under, and how often an active bundle changes sides of a parked one on its way."""
    r = sorted(pool.map(score_slot, [(s, o, parked, width) for s, o in W.items()])); c = lambda k: sum(x[k] for x in r)
    return dict(n=c(1), touch_pct=100 * c(2) / c(1), closest=min(x[3] for x in r), per_slot={x[0]: round(100 * x[2] / x[1]) for x in r}, over=c(4), under=c(5), flips=c(6))


def main():
    from multiprocessing import Pool
    names = sys.argv[1:] or [k for k in IDEAS if k != "hook"]; data = json.load(open(OUT)) if os.path.exists(OUT) else {}; shapes = {}
    with Pool(int(os.environ.get("ARMS_WORKERS", "6"))) as p:
        runs = {n: [p.apply_async(walk, ((n, s),)) for s in range(1, 6)] for n in names}
        for n in names:
            W, i = {r.get()[1]: r.get()[2] for r in runs[n]}, IDEAS[n]; ok = [q for o in W.values() for q in o if q]
            r = dict(i._asdict(), unsolved=sum(q is None for o in W.values() for q in o), R=min(q["R"] for q in ok), F=max(q["F"] for q in ok),
                     travel=max(max(q["L"] for q in o if q) - min(q["L"] for q in o if q) for o in W.values()), turn=max(q["turn"] for q in ok),
                     T=[min(q["T"] for q in ok), max(q["T"] for q in ok)], **score(p, W, {s: o[0]["X"] for s, o in W.items()}, i.width))
            data[n] = r; print(n, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k not in ("EI", "w", "width", "y", "z", "loop")}, flush=True)
            shapes[n] = {s: [q and q["X"].round(1).tolist() for q in o] for s, o in W.items()}
            for hy, hz in HOOKS if n.startswith(("rub", "hookloop")) else ():
                P = dict(zip(range(1, 6), p.starmap(parked_on_hook, [(i, s, hy, hz) for s in range(1, 6)])))
                h = score(p, W, P, i.width); K = {c["slot"]: c for c in p.starmap(climb, [(i, s, hy, hz) for s in range(1, 6)])}
                rails = {s: [np.array([[i.exit(s)[0] + dx, hy, hz], [i.exit(s)[0] + dx, *K[s]["free"][3]]]) for dx in (-10, 10)] for s in K}
                G = p.map(rail_gaps, [(s, W[s], P, rails, K[s]["arc"]) for s in W]); h.update({k: min(g[k] for g in G) for k in G[0]})
                h["collar_in_entry_pct"], h["collar_past_entry"] = in_entry(W, K[3]["arc"]); h.update(arc=K[3]["arc"], free=K[3]["free"], lift_J=max(c["lift_J"] for c in K.values()), travel=r["travel"])
                data[f"{n} + hook {hy} {hz:.0f}"] = h; print(n, "+ hook at", hy, hz, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in h.items()}, flush=True)
                shapes[f"{n} + hook {hy} {hz:.0f}"] = {s: [X.round(1).tolist()] for s, X in P.items()}
            json.dump(data, open(OUT, "w"), indent=1)
            if os.environ.get("SHAPES"): json.dump(shapes, open(os.environ["SHAPES"], "w"))
    print("no-arm-ideas: OK")


if __name__ == "__main__": main()
