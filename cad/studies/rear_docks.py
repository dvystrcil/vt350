#!/usr/bin/env python3
"""STUDY: the Monolith gantry turned 180 deg, tools docked on a rear bar: what fits, what clashes, what it reaches.

    python3 cad/studies/rear_docks.py [parts.json]     # default ~/Documents/VT350/vt350-lite-92.parts.json; seconds

Read-only and plain python3: part BOXES from the model's part index, not solids. A box overlap is a question, not a
clash. Writes cad/data/rear_docks.json. "rear-docks: OK" last. Findings: cad/studies/rear-docks.md.

Turned together, rigidly, about a vertical axis: the gantry (stations, motors, belts, Y rails, X beam, carriage), the
five docked heads, their docks and the dock bar. The frame, bed, Z and panels stay. The axis is the middle of the OPEN
space between the posts (Y 195), not of the frame (Y 205): the front posts are 2040 and the rear ones 4040, and the
stations wrap the posts' inner faces. About Y 205 the idler stations run 39 mm into the rear posts."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(os.path.dirname(HERE), "data")
POST_FRONT, POST_REAR = -90.0, 480.0                   # inner faces of the front 2040 and rear 4040 uprights
PIVOT_Y, PIVOT_X = (POST_FRONT + POST_REAR) / 2, -245.0
NOZZLE_Y, DOCK_Y = (-71.93, 370.69), -52.46            # cad/data/toolhead_reach.json: hard stops; docked nozzle
SQUARE_Y = (30.5, 380.5)                               # the print square
HEAD_GAP = 68.3      # carried nozzle to parked nozzle row, closest clear, worst X: front_reach.log 35.54 - -32.46 =
                     # 68.0 (lite-76) and front_reach_front17.log 18.83 - -49.46 = 68.3; Mellow rows left out
BEACON_DY = 15.0     # coil - nozzle (#291); turned it is -15
LOCK_DY, LOCK_DX = 43.38, 0.28                         # O2S lock - nozzle (bowden_arms_reach.py)


def turn_y(y): return 2 * PIVOT_Y - y
def turn_x(x): return 2 * PIVOT_X - x


def turn_box(b):
    return dict(xmin=turn_x(b["xmax"]), xmax=turn_x(b["xmin"]), ymin=turn_y(b["ymax"]), ymax=turn_y(b["ymin"]),
                zmin=b["zmin"], zmax=b["zmax"])


def overlap(a, b, tol=0.3):
    o = tuple(min(a[k + "max"], b[k + "max"]) - max(a[k + "min"], b[k + "min"]) for k in "xyz")
    return o if min(o) > tol else None


def reach(dock_shift=0.0):
    """dock_shift: the docks further back (+) than the plain turn puts them."""
    y = (turn_y(NOZZLE_Y[1]), turn_y(NOZZLE_Y[0])); dock = turn_y(DOCK_Y) + dock_shift
    top = dock - HEAD_GAP
    lo, hi = max(y[0], SQUARE_Y[0]), min(top, y[1], SQUARE_Y[1])
    return dict(y=y, dock_y=dock, y_heads=top, depth=hi - lo, window=min(top, y[1]) - y[0],
                coil_y=(y[0] - BEACON_DY, top - BEACON_DY), lock_dock_y=dock - LOCK_DY,
                shift_for_350=SQUARE_Y[1] - top)


def _where(p): return " / ".join(p["path"][1:])
def is_head(p): return any("Toolhead" in q or "Dock" in q for q in p["path"][1:]) or "dock bar" in p["label"].lower()
def is_gantry(p):
    w = _where(p)
    return any(k in w for k in ("Monolith gantry", "Gantry assembly", "MadMaxCarriage")) or \
        any(k in p["label"] for k in ("MGN9 Y rail", "MGN_12"))
SKIP = ("Bowden", "bowden", "O2S cable", "O2S USB cable", "paint", "Roof exit", "felt", "Sweep stand-in")
def skipped(p): return any(k in _where(p) + p["label"] for k in SKIP) and "Dancer" not in p["label"]


def clashes(parts):
    """[(moving group, fixed part, worst overlap, moving part, count, already there before the turn)]"""
    P = [p for p in parts if not p["consumed"]]
    mov = [p for p in P if (is_head(p) or is_gantry(p)) and not skipped(p)]
    fix = [p for p in P if not is_head(p) and not is_gantry(p) and not skipped(p) and "belt" not in _where(p).lower()]
    out = {}
    for m in mov:
        t = turn_box(m["bbox"]); g = m["path"][1] if len(m["path"]) > 1 else m["label"]
        for f in fix:
            o = overlap(t, f["bbox"])
            if o:
                k = (g, f["label"]); c = out.get(k, (0, None, None))
                out[k] = (c[0] + 1, *((o, m["label"]) if c[1] is None or min(o) > min(c[1]) else c[1:]))
    return [dict(group=k[0], fixed=k[1], n=v[0], overlap=[round(x, 1) for x in v[1]], part=v[2])
            for k, v in sorted(out.items(), key=lambda kv: -min(kv[1][1]))]


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Documents/VT350/vt350-lite-92.parts.json")
    d = json.load(open(src)); r = reach(); c = clashes(d["parts"])
    for k, v in r.items(): print(f"  {k}: {v}")
    for x in c: print(f"  {x['group'][:42]:42s} x {x['fixed'][:52]:52s} {x['overlap']} n{x['n']} ({x['part'][:40]})")
    json.dump(dict(model=os.path.basename(src), pivot=[PIVOT_X, PIVOT_Y], reach=r, clashes=c),
              open(os.path.join(DATA, "rear_docks.json"), "w"), indent=1)
    print("rear-docks: OK")


if __name__ == "__main__": main()
