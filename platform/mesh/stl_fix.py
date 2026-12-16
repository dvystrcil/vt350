#!/usr/bin/env python3
"""Repair an STL that FreeCAD's mesh tools can't: open shells, overlapping bodies, self-crossings, wrong units.

  stl_fix.py in.stl out.stl [--scale F] [--keep-small]       (the venv's python; stl_fix.sh makes the venv)

What it does, in order:
  1. reads the STL (binary or ASCII; stdlib only) and joins vertices that sit at the same point
  2. units: STL has none. A part whose biggest side is under 1 unit was almost surely written in metres; it is
     refused unless --scale is given (1000 for metres -> mm, 25.4 for inches -> mm)
  3. MeshFix (pymeshfix, Attene's MeshFix, GPL-3.0): joins the pieces into one shell, removes self-crossings,
     fills holes, and keeps one closed, manifold surface. By default the small loose pieces (slivers left by an
     exporter) are dropped and reported by size; --keep-small keeps every piece.
  4. refuses the result if it isn't the same part: its surface area moved more than --max-area % (default 10), a
     side of its box more than --max-size % (default 1), or (only if the input was closed) its volume more than
     --max-change % (default 5). MeshFix can "close" a part by filling space that should be
     empty, or drop a whole body: on 2026-12-15 a downloaded holder came back +603 % in volume, two blocks gone.
  5. writes a binary STL and prints one "stl-fix: OK ..." line with the before/after counts, sizes and volumes.

MeshFix rebuilds triangles where the surface was broken, so even a passed result is close to, not exactly, the
original: look at the part (fc-viewer) before trusting it for fit. Several clean bodies that only overlap need no
MeshFix: stl2solid fuses them with a CAD boolean.
Next step: platform/freecad/stl2solid.sh out.stl (stl2solid.sh --fix runs this first).
Generic (platform): no printer names. Tests: test_stl_fix.py (plain python; the MeshFix tests skip without it).
"""
import argparse, math, os, struct, sys

TINY = 1.0     # a part whose largest side is under this (in file units) is taken to be in metres


def read_stl(path):
    """-> (points [(x,y,z)], faces [(i,j,k)]): binary or ASCII, vertices at the same point joined"""
    with open(path, "rb") as f: data = f.read()
    tris = []
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if 84 + 50 * n == len(data):
            for k in range(n):
                v = struct.unpack_from("<12f", data, 84 + 50 * k)
                tris.append((v[3:6], v[6:9], v[9:12]))
    if not tris and data.lstrip()[:5].lower() == b"solid":
        pts = []
        for line in data.decode("ascii", "replace").splitlines():
            t = line.split()
            if len(t) == 4 and t[0].lower() == "vertex":
                pts.append(tuple(float(x) for x in t[1:]))
        tris = [tuple(pts[i:i + 3]) for i in range(0, len(pts) - len(pts) % 3, 3)]
    if not tris: raise ValueError(f"{path}: no triangles (not an STL?)")
    index, points, faces = {}, [], []
    for tri in tris:
        ids = []
        for p in tri:
            key = tuple(round(c, 7) for c in p)
            if key not in index: index[key] = len(points); points.append(tuple(float(c) for c in p))
            ids.append(index[key])
        if len(set(ids)) == 3: faces.append(tuple(ids))
    if not faces: raise ValueError(f"{path}: every triangle is degenerate (two corners at one point)")
    return points, faces


def write_stl(path, points, faces):
    """a binary STL (normals from the winding)"""
    with open(path, "wb") as f:
        f.write(b"stl_fix".ljust(80, b" ")); f.write(struct.pack("<I", len(faces)))
        for i, j, k in faces:
            a, b, c = points[i], points[j], points[k]
            u = [b[n] - a[n] for n in range(3)]; w = [c[n] - a[n] for n in range(3)]
            nx, ny, nz = u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            f.write(struct.pack("<12fH", nx / ln, ny / ln, nz / ln, *a, *b, *c, 0))


def size(points):
    return [max(p[n] for p in points) - min(p[n] for p in points) for n in range(3)]


def area(points, faces):
    a = 0.0
    for i, j, k in faces:
        u = [points[j][n] - points[i][n] for n in range(3)]; w = [points[k][n] - points[i][n] for n in range(3)]
        a += math.sqrt((u[1] * w[2] - u[2] * w[1]) ** 2 + (u[2] * w[0] - u[0] * w[2]) ** 2 + (u[0] * w[1] - u[1] * w[0]) ** 2) / 2
    return a


def closed(faces):
    """every edge shared by exactly two triangles: only then is a volume meaningful"""
    count = {}
    for i, j, k in faces:
        for e in ((i, j), (j, k), (k, i)):
            e = (min(e), max(e)); count[e] = count.get(e, 0) + 1
    return bool(count) and all(n == 2 for n in count.values())


def volume(points, faces):
    """signed volume (positive when the normals point out); meaningless for an open mesh"""
    v = 0.0
    for i, j, k in faces:
        a, b, c = points[i], points[j], points[k]
        v += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    return v


def components(faces):
    """the faces grouped into pieces that share vertices -> [[face index, ...], ...], biggest first"""
    parent = {}
    def find(x):
        while parent.setdefault(x, x) != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for i, j, k in faces:
        a = find(i); parent[find(j)] = a; parent[find(k)] = a
    groups = {}
    for n, (i, _, _) in enumerate(faces): groups.setdefault(find(i), []).append(n)
    return sorted(groups.values(), key=len, reverse=True)


def units_problem(points, scale):
    """a message when the part looks like it was written in metres and no scale was given; else None"""
    if scale is None and max(size(points)) < TINY:
        s = " x ".join(f"{d:.3g}" for d in size(points))
        return (f"the part is {s} units: STL has no units and this reads as under {TINY:g} mm; it was probably "
                f"written in metres. Give --scale 1000 (metres -> mm), or --scale 1 to keep it as it is")
    return None


def fix(points, faces, keep_small=False):
    """MeshFix: one closed, manifold shell -> (points, faces)"""
    import numpy as np, pymeshfix
    mf = pymeshfix.MeshFix(np.asarray(points, dtype=float), np.asarray(faces, dtype=np.int32))
    mf.repair(joincomp=True, remove_smallest_components=not keep_small)
    return [tuple(map(float, p)) for p in mf.points], [tuple(map(int, f)) for f in mf.faces]


def changed(points, faces, fp, ff, max_change=5.0, max_size=1.0, max_area=10.0):
    """why the fixed mesh isn't the same part -> [reason, ...]. Limits in %: the surface area and each side of the
    box always; the volume only when the input was closed (an open mesh's volume means nothing)"""
    errs = []
    a0, a1 = area(points, faces), area(fp, ff)
    if a0 > 0 and abs(a1 - a0) > max_area / 100 * a0:
        errs.append(f"area {a0:.1f} -> {a1:.1f} ({100 * (a1 - a0) / a0:+.1f} %, limit {max_area:g} %)")
    v0, v1 = abs(volume(points, faces)), abs(volume(fp, ff))
    if closed(faces) and v0 > 0 and abs(v1 - v0) > max_change / 100 * v0:
        errs.append(f"volume {v0:.1f} -> {v1:.1f} ({100 * (v1 - v0) / v0:+.1f} %, limit {max_change:g} %)")
    for axis, d0, d1 in zip("XYZ", size(points), size(fp)):
        if d0 > 0 and abs(d1 - d0) > max_size / 100 * d0:
            errs.append(f"{axis} size {d0:.1f} -> {d1:.1f} (limit {max_size:g} %)")
    return errs


def fmt(points, faces):
    s = " x ".join(f"{d:.1f}" for d in size(points))
    return f"{len(faces)} triangles, {len(components(faces))} pieces, {s}, volume {abs(volume(points, faces)):.1f}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--scale", type=float, help="multiply every coordinate (1000: metres -> mm; 25.4: inches -> mm)")
    ap.add_argument("--keep-small", action="store_true", help="keep small loose pieces (default: drop them)")
    ap.add_argument("--max-change", type=float, default=5.0, help="refuse a volume change over this %% (default 5)")
    ap.add_argument("--max-size", type=float, default=1.0, help="refuse a box side change over this %% (default 1)")
    ap.add_argument("--max-area", type=float, default=10.0, help="refuse a surface area change over this %% (default 10)")
    a = ap.parse_args(argv)
    try: points, faces = read_stl(a.src)
    except (OSError, ValueError) as e: print(f"stl-fix: FAILED {e}"); return 1
    msg = units_problem(points, a.scale)
    if msg: print(f"stl-fix: FAILED {a.src}: {msg}"); return 1
    if a.scale: points = [tuple(c * a.scale for c in p) for p in points]
    before = fmt(points, faces)
    print(f"  read {os.path.basename(a.src)}{f' (scaled x{a.scale:g})' if a.scale else ''}: {before}")
    pieces = components(faces)
    if len(pieces) > 1:
        print("  pieces: " + "; ".join(f"{len(p)} tri" for p in pieces[:12]) + (" ..." if len(pieces) > 12 else ""))
    try: fp, ff = fix(points, faces, a.keep_small)
    except ImportError as e: print(f"stl-fix: FAILED MeshFix is not installed ({e}); run stl_fix.sh, which makes its venv"); return 1
    if not ff: print(f"stl-fix: FAILED {a.src}: MeshFix left no surface"); return 1
    v0, v1 = abs(volume(points, faces)), abs(volume(fp, ff))
    print(f"  fixed: {fmt(fp, ff)}")
    errs = changed(points, faces, fp, ff, a.max_change, a.max_size, a.max_area)
    if errs:
        print(f"stl-fix: FAILED {a.src}: MeshFix changed the part: {'; '.join(errs)}. Nothing written. Get the "
              f"source CAD, or raise --max-change/--max-size/--max-area only after looking at the result")
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    write_stl(a.out, fp, ff)
    change = f"{100 * (v1 - v0) / v0:+.1f} %" if v0 > 0 and closed(faces) else "the input was open: no volume to compare"
    print(f"stl-fix: OK {a.src} -> {a.out} (volume {v0:.1f} -> {v1:.1f}, {change}; check the part before trusting it)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
