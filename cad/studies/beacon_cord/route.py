"""Beacon USB cord route (vt350#54): an arm of its own for the cord, plus a third dancer. Plain python3 + numpy + scipy;
read-only, opens no model.

The idea (owner, 2026-12-04): the Beacon cord gets its own arm, hinged like the bowden arms (#312) but resting lower,
with no cam, and its slack goes to a third, single-sheave dancer on the left. The cord is an LDO one, like the Nitehawk
O2S cable (5.1 OD, rated bend R 28). The rule: the arm must never bring the cord round the front of the head, where it
could twist round the active bowden bundle. The owner's route on the carriage: in front of the X beam, beside the
carriage (2026-12-05).

On the carriage (lite-89, sections in beacon_cord/sections2_fc.py): the Beacon's CLIK-Mate header (Molex 0355070400
housing) is at X -250..-240, Y 266..271.5, under the MGN12H block (bottom Z 426.15), with 20 mm free above it. The
cord leaves the plug along -X under the block, comes out past the carriage's left wing (X -273.9), turns forward under
the belts (bottom Z 428.75), and rises in front of them (belt front Y 257.5) at X -282, Y 252, clear of the carried
head (its back plate reaches X -273.5 at Z 455..505, nothing further left behind Y 240). A clip there holds it; above
the clip it is free. CLIP is that point from the carried O2S lock, so the clip moves with the head.

From the clip the cord is a discrete elastic rod (bowden_arms_reach.Span: bending, weight, inextensible, the ceiling
and the frame's inner faces as contact). It leaves the clip straight up and runs to the Beacon arm's loop, through
which it slides; behind the loop it runs along the arm to the hinge and on to the dancer, whose weight keeps a light
pull TAKEUP on it (the sliding mode the bowden study verified). The active bowden bundle and the four parked ones are
solved with bowden_arms_reach's own walk (its chosen design, EI 2000), at the same head positions, and the cord's gap
to them is measured. A cord that never touches the active bundle along a continuous walk can't wrap round it: that
gap is the twist rule, in numbers.

    python3 cad/studies/beacon_cord/route.py            # search the designs, verify the best (ARMS_WORKERS, default 10)
Writes cad/data/logs/beacon_cord_route.log and cad/data/beacon_cord_design.json."""
import json, math, os, sys, time, itertools
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIES = os.path.dirname(HERE)
sys.path.insert(0, STUDIES)
import bowden_arms_reach as bar  # noqa: E402
lrod = bar.lrod

CAD = os.path.dirname(STUDIES)
LOG = os.path.join(CAD, "data", "logs", f"beacon_cord_route_{os.environ.get('BEACON_WHERE', 'outboard')}.log")
OUTJ = os.path.join(CAD, "data", f"beacon_cord_design_{os.environ.get('BEACON_WHERE', 'outboard')}.json")

# --- the cord and its clip ------------------------------------------------------------------------------------------
LOCK0 = np.array([-244.72, 268.64, bar.HEAD_Z + 10.0])  # carried O2S lock at lite-89's gantry pose (nozzle + LOCK_FROM)
CLIP_XY = np.array([-282.0, 252.0])                    # the cord rises here, in front of the belts (sections2)
MIN_R = 28.0                                           # LDO / Nitehawk O2S cable, rated bend radius
OD = 5.1
W_C = 3.5e-4                                           # N/mm: about 35 g/m for a 5.1 mm USB cable (estimate)
EI_C = [300.0, 1000.0]                                 # N mm^2, the cable alone (estimate, softer than the bundle)
TAKEUP = 0.2                                           # N, the dancer's pull (as the bowden dancers, #244)
CLIP_ZONE = 40.0                                       # mm of cord above the clip whose bends are reported apart
BUNDLE_R = bar.BUNDLE_W / 2                            # the bowden bundle's half width (PTFE + cable side by side)
GAP_ACTIVE, GAP_PARKED = 10.0, 5.0                     # what the cord keeps from the active / parked bundles
ARMS = {1: (-422.1, -397.3), 2: (-337.0, -312.1), 3: (-260.9, -236.0), 4: (-168.9, -144.0), 5: (-92.7, -67.9)}
HINGE = (490.0, 640.0)
EI_B = 2000.0                                          # the bowden bundle (#312: lock bend R 38.1 at EI 2000)


def gaps_between_arms():
    """Free X spans on the hinge shaft between the bowden arms (and the end brackets at -424 / -66)."""
    edges = [(-424.0, -424.0)] + [ARMS[s] for s in range(1, 6)] + [(-66.0, -66.0)]
    return [(a[1], b[0]) for a, b in zip(edges[:-1], edges[1:]) if b[0] - a[1] > 30.0]


def clip_point(lock, clip_z, clip_x=CLIP_XY[0]):
    return np.array([lock[0] + (clip_x - LOCK0[0]), lock[1] + (CLIP_XY[1] - LOCK0[1]), clip_z])


# Outboard of every bowden arm, on the clip's own side: past the shaft's left bracket (X -432..-424; the LED channel
# is at X -480..-464) or past the right one (X -66..-58; frame inner face -10). Its own bracket and pin, on the axis.
OUTBOARD = {"left": (-450.0, -282.0), "right": (-38.0, -208.0)}     # side: (loop X, clip X; the clip mirrored about
                                                                     # the carriage's middle, X -245)


def designs(where=None):
    """where: 'between' (the loop in a gap between bowden arms, the clip on the left: run 1, nothing passed) or
    'outboard' (the loop past the last arm on the clip's side)."""
    where = where or os.environ.get("BEACON_WHERE", "outboard")
    xs = [(0.5 * (a + b), CLIP_XY[0], "") for a, b in gaps_between_arms()] if where == "between" else \
         [(lx, cx, f" {side}") for side, (lx, cx) in OUTBOARD.items()]
    out = []
    for (lx, cx, side), clip_z, loop_z, arm in itertools.product(xs, (470.0, 520.0, 560.0), (590.0, 610.0, 630.0),
                                                                (150.0, 240.0, 330.0)):
        lp = bar.loop_at(HINGE, arm, loop_z)
        if lp is None: continue
        if bar.arm_clear_of_moving(HINGE, lp, 10.0) < bar.MARGIN: continue
        out.append(dict(name=f"loop X {lx:.1f}{side}, Z {loop_z:.0f}, arm {arm:.0f}, clip Z {clip_z:.0f}",
                        x=round(lx, 1), clip_x=cx, loop=[round(lp[0], 2), loop_z], arm=arm, clip_z=clip_z,
                        clear_moving=round(bar.arm_clear_of_moving(HINGE, lp, 10.0), 1)))
    return out


# --- the bowden bundles, once ---------------------------------------------------------------------------------------
def bundle_walk(args):
    slot, step = args
    design = json.load(open(bar.DESIGN))["design"]
    key, r = bar.walk((slot, design, EI_B, "lite-80", step, "slide", None, False))
    return slot, r


def cord_walk(args):
    """One Beacon arm design, one slot's path (the cord rides the carriage, so only the dock leg depends on the slot)."""
    d, slot, step, EI = args
    P = np.array([d["x"], *d["loop"]])
    R = bar.Span(EI, bar.N_HEAD, g1=bar.DOWN, w=W_C)
    out, prev = [], None
    for b in bar.path(slot, step, 10.0):
        c = clip_point(b, d["clip_z"], d.get("clip_x", CLIP_XY[0]))
        s = bar.solve_span(R, P, c, None, TAKEUP, prev)
        if s is None:
            out.append(dict(ok=False, lock=b.round(2).tolist())); prev = None; continue
        prev = s[0]
        X, L = R.unpack(s[0], P, c, None)
        m = bar.shape(R, X, CLIP_ZONE)
        out.append(dict(ok=True, lock=b.round(2).tolist(), L=float(L), minR_body=m["minR_body"],
                        minR_clip=m["minR_zone"], lowest=m["lowest"], X=X.round(2)))
    return (d["name"], slot, EI), out


def dense(X, k=4):
    X = np.asarray(X, float)
    t = np.linspace(0, 1, k, endpoint=False)[:, None, None]
    return np.vstack([(X[:-1] + t * (X[1:] - X[:-1])).reshape(-1, 3), X[-1:]])


def poly_gap(A, B):
    """Smallest centre-line distance between two polylines (sampled)."""
    a, b = dense(A), dense(B)
    return float(np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)).min())


def score(d, cords, bundles):
    """Pair every cord pose with the active bundle at the same head position, and with the parked bundles."""
    parked = {s: np.array(bundles[s]["parked"]["X"]) for s in bundles if bundles[s]["parked"].get("ok")}
    worst = dict(solved=True, minR_body=math.inf, minR_clip=math.inf, gap_active=math.inf, gap_parked=math.inf,
                 L=[math.inf, -math.inf], at={})
    for slot, walk in cords.items():
        bw = bundles[slot]["walk"]
        for i, c in enumerate(walk):
            if not c["ok"]:
                worst["solved"] = False; continue
            worst["L"] = [min(worst["L"][0], c["L"]), max(worst["L"][1], c["L"])]
            for k in ("minR_body", "minR_clip"):
                if c[k] < worst[k]: worst[k] = c[k]; worst["at"][k] = (slot, c["lock"][:2])
            if i < len(bw) and bw[i].get("ok"):
                g = poly_gap(c["X"], bw[i]["X"]) - OD / 2 - BUNDLE_R
                if g < worst["gap_active"]: worst["gap_active"] = g; worst["at"]["gap_active"] = (slot, c["lock"][:2])
            for s2, PX in parked.items():
                if s2 == slot: continue
                g = poly_gap(c["X"], PX) - OD / 2 - BUNDLE_R
                if g < worst["gap_parked"]: worst["gap_parked"] = g; worst["at"]["gap_parked"] = (slot, s2, c["lock"][:2])
    worst["passes"] = bool(worst["solved"] and worst["minR_body"] >= MIN_R and worst["gap_active"] >= GAP_ACTIVE
                           and worst["gap_parked"] >= GAP_PARKED)
    return worst


def main():
    from multiprocessing import Pool
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    f = open(LOG, "w"); t0 = time.time()
    def log(*a):
        s = f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a)
        print(s, flush=True); f.write(s + "\n"); f.flush()
    step = float(os.environ.get("BEACON_STEP", "48"))
    ds = designs()
    log(f"beacon cord route (vt350#54): {len(ds)} arm designs clear the moving parts; gaps on the shaft {gaps_between_arms()}")
    log(f"cord: OD {OD}, rated R {MIN_R}, w {W_C} N/mm, take-up {TAKEUP} N, EI {EI_C}; clip at {CLIP_XY.tolist()} "
        f"(from the carried lock {(CLIP_XY - LOCK0[:2]).round(2).tolist()}); bundles EI {EI_B}; step {step}")
    with Pool(int(os.environ.get("ARMS_WORKERS", "10"))) as pool:
        bundles = dict(pool.map(bundle_walk, [(s, step) for s in range(1, 6)]))
        for s, r in bundles.items():
            for w in r["walk"]:
                if w.get("ok"): w["X"] = np.array(w["X"])
            log(f"bowden slot {s}: {sum(w['ok'] for w in r['walk'])}/{len(r['walk'])} solved, parked "
                f"{'ok' if r['parked'].get('ok') else 'FAILED'}")
        res = {}
        for (name, slot, EI), walk in pool.imap_unordered(cord_walk, [(d, s, step, EI_C[0]) for d in ds for s in range(1, 6)]):
            res.setdefault(name, {})[slot] = walk
        table = []
        for d in ds:
            w = score(d, res[d["name"]], bundles)
            table.append((d, w))
            log(f"{'PASS' if w['passes'] else 'fail'} {d['name']:<44} R body {w['minR_body']:6.1f} clip "
                f"{w['minR_clip']:6.1f}  gap active {w['gap_active']:6.1f} parked {w['gap_parked']:6.1f}  "
                f"L {w['L'][0]:6.0f}..{w['L'][1]:6.0f}  {'' if w['solved'] else 'UNSOLVED'}")
        ok = [t for t in table if t[1]["passes"]] or table
        best = max(ok, key=lambda t: (t[1]["passes"], min(t[1]["gap_active"], 40.0), t[1]["minR_body"] >= MIN_R,
                                      -(t[1]["L"][1] - t[1]["L"][0])))
        d = best[0]
        log(f"best: {d['name']} ({'passes' if best[1]['passes'] else 'NOTHING passes; closest'})")
        ver = {}
        for EI in EI_C:
            r = dict(((s), w) for (_, s, _), w in pool.map(cord_walk, [(d, s, 34.0, EI) for s in range(1, 6)]))
            b34 = dict(pool.map(bundle_walk, [(s, 34.0) for s in range(1, 6)]))
            for s in b34:
                for w in b34[s]["walk"]:
                    if w.get("ok"): w["X"] = np.array(w["X"])
            v = score(d, r, b34); ver[EI] = v
            log(f"verify EI {EI:.0f}, step 34: {'PASS' if v['passes'] else 'fail'}  R body {v['minR_body']:.1f} clip "
                f"{v['minR_clip']:.1f}  gap active {v['gap_active']:.1f} parked {v['gap_parked']:.1f}  "
                f"L {v['L'][0]:.0f}..{v['L'][1]:.0f}  worst at {v['at']}")
    js = lambda o: o.tolist() if isinstance(o, np.ndarray) else str(o)
    json.dump(dict(design=d, verify={str(k): {kk: vv for kk, vv in v.items()} for k, v in ver.items()},
                   search=[dict(design=dd, **{k: v for k, v in w.items() if k != "at"}) for dd, w in table]),
              open(OUTJ, "w"), indent=1, default=js)
    log("done")


if __name__ == "__main__":
    main()
