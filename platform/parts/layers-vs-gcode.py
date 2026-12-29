#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""How well the print chain's layers.py foretells a slicer: its wall lines and hanging strands against a real slice's.

  python3 platform/parts/layers-vs-gcode.py <part.stl> <part.gcode> [--profile print-profile.json]

Slice the STL first with slice-check.py; it leaves the G-code in its --out folder. Run this when you make a print profile for
another printer or slicer. Needs numpy, scipy and shapely. Exit 1 when under 95 % of the wall length agrees within 0.1 mm."""
import argparse, importlib.util, json, math, os, sys
import numpy as np, shapely, shapely.affinity
from scipy.spatial import cKDTree
from shapely.geometry import LineString, MultiLineString
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../freecad"))
import preflight
from print_preflight.chain import layers
sp = importlib.util.spec_from_file_location("slice_check", os.path.join(HERE, "slice-check.py")); sc = importlib.util.module_from_spec(sp); sp.loader.exec_module(sc)
WALLS = ("Outer wall", "Inner wall", "Overhang wall", "External perimeter", "Perimeter", "Overhang perimeter")


def fit(pairs, rounds=60):
    """the small turn and shift that lay the slice's walls on the foretold ones (Orca's Arrange turns a part a few degrees as well as
    by 90): each point of the outer walls to the nearest foretold one, layer by layer, the worst fifth left out: the inner
    walls would let it settle one line over. -> (shapely's [a, b, d, e, dx, dy], degrees)"""
    def dots(ls):
        p, n = [], []
        for l in ls:
            c = np.array(l.coords)[:, :2]
            for u, v in zip(c, c[1:]):
                L = math.dist(u, v)
                if L < 1e-9: continue
                for w in np.arange(min(0.25, L / 2), L, 0.5): p.append(u + (v - u) * w / L); n.append(((u - v)[1] / L, (v - u)[0] / L))
        return np.array(p), np.array(n)
    T = []
    for a, b in pairs: p, n = dots(a); T.append((cKDTree(p), n, dots(b)[0]))
    w, t = 0.0, np.zeros(2); mid = np.vstack([b for _, _, b in T]).mean(0)
    for _ in range(rounds):
        c, s = math.cos(w), math.sin(w); R = np.array([[c, -s], [s, c]]); J, r = [], []
        for tree, n, b in T:
            q = (b - mid) @ R.T; _, i = tree.query(q + mid + t); N = n[i]; J.append(np.c_[N[:, 1] * q[:, 0] - N[:, 0] * q[:, 1], N]); r.append((N * (tree.data[i] - q - mid - t)).sum(1))
        J, r = np.vstack(J), np.concatenate(r); m = abs(r) <= np.quantile(abs(r), 0.8) + 1e-9; d = np.linalg.lstsq(J[m], r[m], rcond=None)[0]; w += d[0]; t = t + d[1:]
        if abs(d).max() < 1e-7: break
    c, s = math.cos(w), math.sin(w); R = np.array([[c, -s], [s, c]]); o = mid + t - R @ mid
    return [c, -s, s, c, *o], math.degrees(w)


def compare(stl, gcode, profile):
    P = sc.stl_points(stl); tri = [(i, i + 1, i + 2) for i in range(0, len(P), 3)]; s = layers.Sliced((P, tri), (0, 0, 1), profile)
    G = sc.parse_gcode(open(gcode, encoding="utf-8", errors="replace").read())["segments"]; f, _ = sc.to_stl_map(P, G); by, skin, fill = {}, {}, {}
    for t, x0, y0, x1, y1, z in G:
        if (x0, y0) == (x1, y1): continue
        k = round(z / s.h) - 1; l = LineString([f(x0, y0, z)[:2], f(x1, y1, z)[:2]])
        if t in WALLS: by.setdefault(k, []).append(l)
        if t in ("Outer wall", "External perimeter"): skin.setdefault(k, []).append(l)
        if t in ("Gap infill", "Gap fill"): fill.setdefault(k, []).append(l)
    M, turn = fit([(layers._rings(s.cut(k).buffer(-s.o / 2)), skin[k]) for k in range(1, s.count, max(1, s.count // 12)) if skin.get(k)]); put = lambda ls: shapely.affinity.affine_transform(MultiLineString(ls), M)
    print(f"Orca had turned the part {turn:.2f} deg more on the bed; undone"); tot = [0.0] * 6
    for k in range(1, s.count):                                   # the first layer is drawn in for elephant's foot
        w, gaps = s.lay(k); a, b = MultiLineString(w), put(by.get(k, [])); A, B = a.buffer(0.1), b.buffer(0.1)
        g = shapely.union_all([q.buffer(0.15) for q, _ in gaps]); r = put(fill.get(k, []))
        for i, v in enumerate((a.length, a.intersection(B).length, b.length, b.intersection(A).length, r.length, r.intersection(g).length)): tot[i] += v
    return s, tot, sc.air_spans(G, f)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("stl"); ap.add_argument("gcode")
    ap.add_argument("--profile", default=os.path.join(HERE, "../../cad/data/print-profile.json")); a = ap.parse_args()
    s, t, air = compare(a.stl, a.gcode, json.load(open(a.profile))); pct = lambda x, y: 100 * x / y if y else 100.0
    p, q = pct(t[1], t[0]), pct(t[3], t[2]); print(f"walls: {p:.1f} % of the foretold length is in the slice, {q:.1f} % of the slice's was foretold ({t[2] / 1000:.1f} m)")
    print(f"filler: {pct(t[5], t[4]):.0f} % of the slice's {t[4]:.0f} mm was foretold"); real = {round(z / s.h) - 1: n for z, _, _, n, _ in air}
    mine = {k: x[0].length for k in range(1, s.count) for x in [s.air(k)] if x and x[0].length >= 1}; ks = [k for k in sorted(set(real) | set(mine)) if max(real.get(k, 0), mine.get(k, 0)) >= 3]
    print("longest strand in air, slice / foretold: " + (", ".join(f"Z {(k + 1) * s.h:.1f}: {real.get(k, 0):.1f} / {mine.get(k, 0):.1f}" for k in ks) or "none over 3 mm"))
    good = min(p, q) >= 95; print("layers-vs-gcode: " + ("OK" if good else "FAILED")); sys.exit(0 if good else 1)
