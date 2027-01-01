#!/usr/bin/env python3
"""STUDY: rear docks, three more ways to hold the bundle than a tube gland with a loop outside (rear_dock_outside.py).

    python3 cad/studies/rear_dock_ways.py scan         # ~2 min;  verify: WAYS='[["F",270,0.5,0,"none"]]'

  D  slides through a rounded MOUTH (a bell, R 35 or more) at the rear (Y 470, Z 660); a weighted wheel outside takes the slack.
     A bell, unlike a tube, holds no moment: nothing levers on its walls. It is modelled as a point, not as a surface.
  E  FIXED length from a clamp in the middle of the roof, pointing down. Nothing slides.
  F  slides through such a mouth in the middle of the roof; the wheel is above the roof.
  G  as F, but with today's gantry and today's FRONT docks: the exits move to the docks, not the docks to the exits.
Way(kind, exit_y, k, L, wire): the exit's X is k x the slot's distance from the middle (1 = over the slot, 0 = all in the
middle). Limits as rear_dock_bundles.py: static, EI 2000 unless said. Writes cad/data/rear_dock_ways_<mode>.json."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rear_dock_bundles as rb
import numpy as np
from collections import namedtuple
MID_X, ROOF_Z = -245.0, 678.0


class Way(namedtuple("Way", "kind exit_y k L wire")):
    def exit(s, slot):
        x = rb.ba.dock_lock(slot)[0] if s.kind == "G" else rb.X_SLOT[slot] - rb.rd.LOCK_DX
        return np.array([MID_X + s.k * (x - MID_X), s.exit_y, 660.0 if s.kind == "D" else ROOF_Z])
    def path(s, slot, step):
        return rb.ba.path(slot, step, dz=10.0) if s.kind == "G" else rb.path(slot, step)
    def rod(s, EI):
        ei, w, _ = rb.WIRES[s.wire]
        return rb.ba.Span(EI + ei, rb.N, g0=rb.ba.DOWN if s.kind == "E" else None, g1=rb.ba.DOWN, w=rb.ba.lrod.W_LIN + w, z_ceil=679.0)


def mouth_turn(kind, X):
    """Degrees the bundle turns in the mouth: from its inside direction to straight back (D) or straight up (F)."""
    t = np.asarray(X[1], float) - X[0]; u = np.array([0, -1.0, 0]) if kind == "D" else np.array([0, 0, -1.0])
    return math.degrees(math.acos(np.clip(t @ u / np.linalg.norm(t), -1, 1)))


def ends_pull(T, turns, mu):
    """Capstan: pull at the head's side (drawing out, going back) for a source pull T and turns in degrees."""
    f = math.exp(mu * math.radians(sum(turns))); return T * f, T / f


def report(way, W, EI):
    r = dict(way=way._asdict(), EI=EI, slots=sorted(W), **rb.summary(list(W.values())))
    if r["parked"]:
        if len(W) > 1: r.update(rb.neighbours(W))
        if way.kind != "E":
            r["turn"] = max(mouth_turn(way.kind, np.array(p["X"])) for o in W.values() for p in o if p["ok"])
            rest = [90, 180] if way.kind == "D" else [180, 180]        # rollers after the ring, up to the wheel
            for n, mu in (("rolling", 0.03), ("plain", 0.2)): r[n] = ends_pull(rb.PULL, [r["turn"]] + rest, mu)
    return r


def main():
    from multiprocessing import Pool
    mode = sys.argv[1]
    if mode == "scan":
        ways = [Way("D", 470, 1, 0, "none")] + [Way("F", y, k, 0, "none") for y in (240, 290, 340) for k in (1, 0.6, 0.3)]
        ways += [Way("E", y, k, L, w) for y in (240, 310) for k in (1, 0.4) for L in (340, 400, 460, 520) for w in ("none", "0.8")]
        step, job = 170, lambda w: [(w, s, 2000.0, 170) for s in ((1,) if w.kind == "E" else range(1, 6))]
    else:
        ways = [Way(*w) for w in json.loads(os.environ["WAYS"])]; step = 85
        job = lambda w: [(w, s, 2000.0, 85) for s in range(1, 6)] + [(w, 1, e, 85) for e in (700.0, 7000.0)]
    jobs = [j for w in ways for j in job(w)]; res, rows = {}, []
    with Pool(int(os.environ.get("ARMS_WORKERS", "5"))) as p:
        for (w, s, e, _), o in p.imap_unordered(rb.walk, jobs): res.setdefault((tuple(w), e), {})[s] = o
    for (w, e), W in sorted(res.items(), key=str):
        r = report(Way(*w), W, e); rows.append(r)
        keep = ("unsolved", "n", "minR", "parkR", "mpa", "sag", "F", "travel", "closest", "touch_pct", "turn", "rolling", "plain")
        print(*w, "EI", int(e), {k: (np.round(r[k], 2).tolist() if r[k] is not None else None) for k in keep if k in r}, flush=True)
    json.dump(rows, open(os.path.join(rb.DATA, f"rear_dock_ways_{mode}.json"), "w"), indent=1)
    if os.environ.get("WAYS_SHAPES"): json.dump([[list(k[0]), k[1], W] for k, W in res.items()], open(os.environ["WAYS_SHAPES"], "w"))
    print("rear-dock-ways: OK")


if __name__ == "__main__": main()
