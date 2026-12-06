"""Swing arms for the bundles (vt350#312): the TeamFDM "Bowden tube guide + CANBUS wire support PTFE arm" (GalvanicGlaze,
v2, GPLv3 per its TeamFDM page; github.com/GalvanicGlaze/Voron_Mods, "Trident Bowden tube PTFE guide") applied to the
VT350's five heads. Plain python3 + numpy + scipy; read-only, opens no model.

    python3 cad/studies/bowden_swing_arm.py          # ~10 min on 10 workers (ARMS_WORKERS)

The published part: an arm that swings FLAT under the roof on a vertical M5 pivot (two F695 bearings optional) in a
small bracket on the top rear extrusion; the tube slides through a bore at its tip, the CAN cable is zip-tied along it.
Short arm 77.5 mm, long 127.5 mm overall (its STLs), 8 mm thick. A user on the Discord runs it on a four-head machine.
It has no motor: the bundle's own pull swings the arm. With the pivot free, the pull at the tip has no moment about the
pivot only when the arm points at the head (seen from above), and that pose is stable whether the head is beyond the
tip or inside the arm's reach, so here each arm points at its head's lock (XY).

Two variants, both with the pivots over their roof exits (lrod.EXIT_X, owner 2026-11-25) at PIVOT_Y, in front of the
rear top 4040's front face (Y 480):
  A, as published: the bundle runs roof exit (clamped, its 45 deg bore) -> the tip (slides through it) -> the head. The
    lines from the EMU are static (owner 2026-11-25), so the length from the exit to the lock is fixed: the position
    that needs the most sets it, and everywhere else the difference is SLACK with nowhere to go. Reported per tool: the
    slack range (both spans at the dancer's pull T, a frictionless tip, so one pull through both).
  B, swing arms on lite-81's dancers: the bundle comes up the pivot's axis from the dancer's return channel, turns
    into the arm over a horn and is tied along it, and leaves the tip over a second horn. The arm's own length is then
    fixed, and the dancer takes up only the head span's change: travel = (most - least head span) / 2. Each arm swings
    at its own height (the five levels LEVELS, 10 mm apart: 8 mm arms, 2 mm between), so a swinging arm passes over or
    under the parked ones. All 120 orders of the levels are scored for clashes at EI 2000; the best is then run at
    every EI.

Per tool, arm length (ARMS: published short ~62 pivot-to-tip, long ~112, and longer) and EI, the head is walked over
the lite-80 printable area (bowden_arms_reach.path, the locks +10 with the gantry) and parked in its dock (its arm
pointing at the dock). Reported: every position solved; the bends away from the lock and at the lock (LOCK_ZONE) with
the head span pinned at the tip (the horn there takes the turn, reported in degrees; it needs R >= 51 over it); the
lowest point against the lock; the dancer travel (B); the swing (degrees from straight forward); and, with the other four
parked, the closest the active arm and span come to the parked arms and spans, and to the other pivots' brackets.
EI not measured yet (#3). Writes cad/data/logs/bowden_swing_arm.log and cad/data/bowden_swing_arm.json."""
import itertools, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import bowden_arms_reach as ba
lrod = ba.lrod
seg_dist = ba.seg_dist

CAD = os.path.dirname(HERE)
LOG = os.path.join(CAD, "data", "logs", "bowden_swing_arm.log")
OUT = os.path.join(CAD, "data", "bowden_swing_arm.json")

PIVOT_Y = 468.0                 # the pivot axis: bracket (mount_bearing, 18 x 29 x 20) on the rear top 4040's front face
LEVELS = [670.0, 660.0, 650.0, 640.0, 630.0]   # arm centre heights: top arm's top 674, 5 under the felt (Z 679)
ARMS = [62.0, 112.0, 160.0, 220.0]             # pivot to tip; 62 / 112 = the published short / long arm
ARM_T = 8.0                     # arm thickness (published 8); the bundle tied along it stays within it (5.1 tall)
ARM_W = 10.0                    # arm + bundle width seen from above, for the clash checks
HUB_R = 15.0                    # a pivot's bracket, seen from above (mount 18 x 29): what another arm must clear
T_PULL = 0.42                   # N at the tip: lite-81's dancer, W 0.4 (pull at the loop 0.37..0.47)
LOCK_DZ = ba.GANTRY_RAISE["lite-80"]
STEP = 34.0
SLOTS = range(1, 6)


def pivot(slot):
    return np.array([lrod.EXIT_X[slot], PIVOT_Y])


def arm_dir(slot, head):
    v = head[:2] - pivot(slot); return v / np.linalg.norm(v)


def tip(slot, head, La, z):
    return np.array([*(pivot(slot) + La * arm_dir(slot, head)), z])


def inside(P):
    """The tip (with the arm's half width) inside the frame's inner faces (lrod's walls)."""
    m = ARM_W / 2
    return (lrod.X_WALL[0] + m <= P[0] <= lrod.X_WALL[1] - m) and (lrod.Y_WALL[0] + m <= P[1] <= lrod.Y_WALL[1] - m)


def swing_deg(slot, head):
    """The arm's angle from straight forward (-Y), + towards +X."""
    u = arm_dir(slot, head); return math.degrees(math.atan2(u[0], -u[1]))


def sane(R, a, b, prev, ta=None, tb=None):
    """solve_span warm-started along the walk. A warm start, or the Bezier leaving along the arm, can land in a long
    looping shape (seen at arm 220, T1/T3 at the rear corners: a 1 m span dipping 300 below the lock). One far longer
    than its chord is solved again from the Bezier along the arm and from the straight chord; the least energy wins."""
    s = ba.solve_span(R, a, b, None, T_PULL, prev, ta=ta, tb=tb)
    if s is not None and s[0][-1] <= 1.6 * np.linalg.norm(b - a) + 150.0: return s
    c = [s, ba.solve_span(R, a, b, None, T_PULL, None, ta=ta, tb=tb),
         ba.solve_span(R, a, b, None, T_PULL, None)]
    c = [x for x in c if x is not None]
    return min(c, key=lambda x: x[2].fun) if c else None


def head_walk(args):
    """One tool, one arm length, one level, one EI: the head span from the tip (pinned) to the lock (clamped down) at
    the dancer's pull, over the walk, then parked. Variant A also solves the roof span (exit -> tip) at the same pull."""
    slot, La, z, EI, roof = args
    pts = ba.path(slot, STEP, dz=LOCK_DZ)
    R = ba.Span(EI, ba.N_HEAD, g1=ba.DOWN)
    RR = ba.Span(EI, ba.N_ROOF, g0=-lrod.EXIT_DIR)
    a = lrod.exit_point(slot)
    out, prev, prev_r = [], None, None
    for b in pts:
        P = tip(slot, b, La, z); u = np.array([*arm_dir(slot, b), 0.0])
        if not inside(P):                        # the arm meets the frame before it points at the head
            out.append(dict(ok=False, wall=True)); prev = prev_r = None; continue
        s = sane(R, P, b, prev, ta=u)
        if s is None: out.append(dict(ok=False)); prev = None; continue
        prev = s[0]
        X, L = R.unpack(s[0], P, b, None); m = ba.shape(R, X, ba.LOCK_ZONE)
        r = dict(ok=True, L=float(L), body=m["minR_body"], lock=m["minR_zone"], low=m["lowest"] - b[2],
                 turn=ba.turn_deg(u, m["t0"]), swing=swing_deg(slot, b), X=X.round(2).tolist(), tip=P.tolist())
        if roof:
            sr = sane(RR, a, P, prev_r, tb=-u)
            if sr is None: r["L_roof"] = None; prev_r = None
            else:
                prev_r = sr[0]; Xr, Lr = RR.unpack(sr[0], a, P, None)
                r["L_roof"] = float(Lr); r["roof_R"] = ba.shape(RR, Xr)["minR"]
        out.append(r)
    return (slot, La, z, EI), out


_W = {}


def pair_gaps(args):
    """Tool s active at level zs (its walk, after the dock), tool o parked at level zo (its docked pose): per position,
    the gaps surface to surface (mm): arm/arm (vertical where they cross seen from above, else horizontal), active
    arm/parked span, active span/parked arm, span/span, and the active arm/the parked tool's pivot bracket (from above).
    The walks come from _W, filled before the pool forks."""
    s, zs, o, zo, La = args
    w, p = _W[(s, La, zs)], _W[(o, La, zo)][0]
    if not p["ok"]: return args, None
    parm = np.vstack([[*pivot(o), zo], p["tip"]]); pspan = np.array(p["X"])
    hub = np.array([[*pivot(o), 0.0], [*pivot(o), 1.0]])
    rows = []
    for r in w[1:]:
        if not r["ok"]: rows.append([math.inf] * 5); continue
        arm = np.vstack([[*pivot(s), zs], r["tip"]]); span = np.array(r["X"])
        flat = np.c_[arm[:, :2], [0, 0]]
        d2 = seg_dist(flat, np.c_[parm[:, :2], [0, 0]])
        aa = (abs(zs - zo) - ARM_T) if d2 < ARM_W else d2 - ARM_W
        rows.append([aa, seg_dist(arm, pspan) - ARM_T / 2 - ba.BUNDLE_W / 2,
                     seg_dist(span[1:], parm) - ARM_T / 2 - ba.BUNDLE_W / 2,
                     seg_dist(span[1:], pspan[1:]) - ba.BUNDLE_W,
                     seg_dist(flat, hub) - HUB_R - ARM_W / 2])
    return args, np.array(rows)


KEYS = ["arm_arm", "arm_span", "span_arm", "span_span", "hub"]


def clashes(G, order, La):
    """order[slot] = level. Per tool active with the other four parked: the smallest of each gap and the share of
    positions where the arm or span touches a parked arm or span (any of the first four gaps < 0). The brackets are
    reported apart: an arm crossing one is a layout fix (pivot further forward, a stop), not an order question."""
    res = {}
    for s in SLOTS:
        A = [G[(s, order[s], o, order[o], La)] for o in SLOTS if o != s]
        if any(a is None for a in A): return None
        A = np.stack(A)                                   # (4 parked, positions, 5 gaps)
        m = A.min(axis=0)                                 # per position, per gap
        res[s] = {k: float(m[:, i].min()) for i, k in enumerate(KEYS)}
        res[s]["touch_pct"] = 100.0 * float(np.mean(m[:, :4].min(axis=1) < 0))
    return res


def main():
    import multiprocessing as mp, pickle
    Pool = mp.get_context("fork").Pool          # the pair-gap workers read _W, filled before they fork (3.14: forkserver)
    cache = os.environ.get("SWING_CACHE")       # a pickle of the EI 2000 walks: set it to re-score without re-solving
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    f = open(LOG, "w"); t0 = time.time()
    def log(*a):
        s = f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a); print(s, flush=True); f.write(s + "\n"); f.flush()
    log("vt350#312 swing arms (GalvanicGlaze's PTFE arm) on five heads (read-only; bowden_swing_arm.py)")
    log(f"pivots over the roof exits at Y {PIVOT_Y}; levels {LEVELS}; arms {ARMS}; pull at the tip {T_PULL} N; "
        f"locks +{LOCK_DZ} (lite-80); walk step {STEP}")
    workers = int(os.environ.get("ARMS_WORKERS", "10"))
    with Pool(workers) as pool:
        jobs = [(s, La, z, 2000.0, z == 650.0) for s in SLOTS for La in ARMS for z in LEVELS]
        if cache and os.path.exists(cache): walks = pickle.load(open(cache, "rb"))
        else: walks = {(k[0], k[1], k[2]): v for k, v in pool.imap_unordered(head_walk, jobs)}
        if cache: pickle.dump(walks, open(cache, "wb"))
        log(f"EI 2000: {sum(r['ok'] for v in walks.values() for r in v)} of {sum(len(v) for v in walks.values())} "
            f"positions solved")

        # --- A: as published, static lines -> slack -----------------------------------------------------------------
        log("A, as published (exit -> slides through the tip -> head; static lines, so the exit-to-lock length is "
            "fixed): the slack left at each position, EI 2000, arms at Z 650")
        rowsA = []
        for La in ARMS:
            for s in SLOTS:
                w = walks[(s, La, 650.0)]
                tot = [r["L"] + r["L_roof"] for r in w if r["ok"] and r.get("L_roof")]
                nw = sum(1 for r in w if r.get("wall"))
                if nw: log(f"   arm {La:.0f} T{s - 1}: the arm meets the frame at {nw} of {len(w)} positions")
                if len(tot) + nw < len(w): log(f"   arm {La:.0f} T{s - 1}: {len(w) - len(tot) - nw} unsolved")
                slack = max(tot) - min(tot)
                rowsA.append(dict(arm=La, tool=s - 1, L_max=round(max(tot)), slack=round(slack)))
                log(f"   arm {La:3.0f} T{s - 1}: exit-to-lock {min(tot):.0f}..{max(tot):.0f}, slack to hold up to "
                    f"{slack:.0f} mm (lite-81's dancer holds it behind the gantry; without one it hangs in the chamber)")

        # --- B: the clash scores over every order of the levels --------------------------------------------------
        _W.update(walks)
    with Pool(workers) as pool:
        pj = [(s, zs, o, zo, La) for La in ARMS for s in SLOTS for o in SLOTS if o != s
              for zs in LEVELS for zo in LEVELS if zo != zs]
        G = dict(pool.imap_unordered(pair_gaps, pj, chunksize=8))
        log(f"pair gaps: {len(G)} (active, parked) level pairs")
        best = {}
        for La in ARMS:
            scored = []
            for perm in itertools.permutations(LEVELS):
                order = dict(zip(SLOTS, perm))
                c = clashes(G, order, La)
                if c is None: continue
                touch = sum(v["touch_pct"] for v in c.values())
                gap = min(min(v["arm_arm"], v["arm_span"], v["span_arm"], v["span_span"]) for v in c.values())
                scored.append((touch, -gap, perm, c))
            scored.sort(key=lambda x: (x[0], x[1]))
            best[La] = scored[0]
            log(f"B, arm {La:.0f}: best of {len(scored)} level orders: T0..T4 at Z {list(scored[0][2])}, positions "
                f"touching (sum over tools) {scored[0][0]:.1f} %, worst gap {-scored[0][1]:.1f}; worst order "
                f"{scored[-1][0]:.1f} %")

        # --- B: the best order at every EI --------------------------------------------------------------------------
        jobs = [(s, La, dict(zip(SLOTS, best[La][2]))[s], EI, False) for La in ARMS for s in SLOTS
                for EI in ba.EIS if EI != 2000.0]
        more = {k: v for k, v in pool.imap_unordered(head_walk, jobs)}
    rowsB = []
    for La in ARMS:
        order = dict(zip(SLOTS, best[La][2])); c = best[La][3]
        for s in SLOTS:
            for EI in ba.EIS:
                w = walks[(s, La, order[s])] if EI == 2000.0 else more[(s, La, order[s], EI)]
                ok = [r for r in w if r["ok"]]
                L = [r["L"] for r in ok]
                row = dict(arm=La, tool=s - 1, EI=EI, z=order[s], solved=len(ok) == len(w), wall=sum(1 for r in w if r.get("wall")),
                           unsolved=len(w) - len(ok) - sum(1 for r in w if r.get("wall")),
                           travel=round((max(L) - min(L)) / 2, 1), body_R=round(min(r["body"] for r in ok), 1),
                           lock_R=round(min(r["lock"] for r in ok), 1), turn=round(max(r["turn"] for r in ok)),
                           low=round(min(r["low"] for r in ok), 1),
                           swing=[round(min(r["swing"] for r in ok)), round(max(r["swing"] for r in ok))])
                if EI == 2000.0: row.update({k: round(v, 1) for k, v in c[s].items()})
                rowsB.append(row)
    log("B, swing arms on lite-81's dancers, best level order per arm length:")
    for r in rowsB:
        s = (f"   arm {r['arm']:3.0f} T{r['tool']} EI {r['EI']:5.0f} Z {r['z']:.0f}: travel {r['travel']:.0f}; bends: "
             f"span {r['body_R']:.0f}, lock {r['lock_R']:.1f}; tip turn up to {r['turn']} deg; lowest {r['low']:+.1f}; "
             f"swing {r['swing'][0]}..{r['swing'][1]} deg; {r['unsolved']} unsolved"
             + (f"; THE ARM MEETS THE FRAME at {r['wall']} positions" if r["wall"] else ""))
        if r["EI"] == 2000.0:
            s += (f"; vs parked: arm/arm {r['arm_arm']:.1f}, arm/span {r['arm_span']:.1f}, span/arm {r['span_arm']:.1f}, "
                  f"span/span {r['span_span']:.1f}, brackets {r['hub']:.1f}; touching {r['touch_pct']:.0f} %")
        log(s)
    log("summary per arm length (all tools):")
    for La in ARMS:
        rr = [r for r in rowsB if r["arm"] == La]; r2 = [r for r in rr if r["EI"] == 2000.0]
        log(f"   arm {La:3.0f}: travel up to {max(r['travel'] for r in rr):.0f} (lite-81: 161); span R >= "
            f"{min(r['body_R'] for r in rr):.0f}; lock R " + " / ".join(
                f"{min(r['lock_R'] for r in rr if r['EI'] == e):.1f}" for e in ba.EIS)
            + f" at EI 700/2000/7000 (lite-81: 38.1 at 2000); tip turn up to {max(r['turn'] for r in rr)}; "
            f"touching {max(r['touch_pct'] for r in r2):.0f} % (worst tool); brackets {min(r['hub'] for r in r2):.1f}; "
            f"slack as published up to {max(a['slack'] for a in rowsA if a['arm'] == La)}; the arm meets the frame at "
            f"{sum(r['wall'] for r in r2)} positions")
    json.dump(dict(pivot_y=PIVOT_Y, levels=LEVELS, arms=ARMS, T=T_PULL, A=rowsA, B=rowsB,
                   orders={str(La): list(best[La][2]) for La in ARMS}), open(OUT, "w"), indent=1)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
