"""Swing arms for the bundles (vt350#312): the TeamFDM "Bowden tube guide + CANBUS wire support PTFE arm" (GalvanicGlaze,
v2, GPLv3 per its TeamFDM page; github.com/GalvanicGlaze/Voron_Mods, "Trident Bowden tube PTFE guide") applied to the
VT350's five heads. Plain python3 + numpy + scipy; read-only, opens no model.

    python3 cad/studies/bowden_swing_arm.py                       # ~10 min on 10 workers (ARMS_WORKERS)
    SWING_WIRE_D=0.8128 python3 cad/studies/bowden_swing_arm.py   # with 0.032 in music wire tied along the bundle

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

Configurations (CONFIGS): "swing L", the arm above at pivot-to-tip length L; and "fixed F", the simplest holder, no
moving part: a rigid bracket from the pivot point F mm straight forward along the ceiling at its level, the bundle tied
along it and leaving its end over a horn (F 0: a horn at the rear bar itself).

The wire (SWING_WIRE_D, mm; owner 2026-12-06, from the Discord user's "0.81 piano wire", 0.032 in): a music wire
(ASTM A228, E_WIRE) tied along the bundle from the tip down to the O2S lock, so the head span's EI is the bundle's plus
the wire's (pi d^4 / 64 E). Upstream's slot for 1 mm wire runs along the ARM, which the model already takes as rigid;
only a wire along the bundle changes the shapes. Reported with it: the wire's surface stress at the tightest bends
(E (d/2) / R), against its strength (~2,300-2,500 MPa for this size) and its fatigue.

Per tool, configuration (ARMS: published short ~62 pivot-to-tip, long ~112, and longer) and EI, the head is walked over
the lite-80 printable area (bowden_arms_reach.path, the locks +10 with the gantry) and parked in its dock (its arm
pointing at the dock). Reported: every position solved; the bends away from the lock and at the lock (LOCK_ZONE) with
the head span pinned at the tip (the horn there takes the turn, reported in degrees; it needs R >= 51 over it); the
lowest point against the lock; the dancer travel (B); the swing (degrees from straight forward); and, with the other four
parked, the closest the active arm and span come to the parked arms and spans, and to the other pivots' brackets.
EI not measured yet (#3). Writes cad/data/logs/bowden_swing_arm[_wire<d>].log and cad/data/bowden_swing_arm[_wire<d>].json."""
import itertools, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import bowden_arms_reach as ba
lrod = ba.lrod
seg_dist = ba.seg_dist

CAD = os.path.dirname(HERE)
WIRE_D = float(os.environ.get("SWING_WIRE_D", "0") or 0)    # mm; 0 = no wire
E_WIRE = 200000.0               # MPa, music wire (A228 is ~207 GPa; the lower value keeps the stiffening on the safe side)
EI_W = E_WIRE * math.pi * WIRE_D ** 4 / 64                   # N mm^2
SUFFIX = (f"_wire{WIRE_D:.4g}" if WIRE_D else "") + os.environ.get("SWING_TAG", "")   # SWING_TAG: e.g. _fixed670
LOG = os.path.join(CAD, "data", "logs", f"bowden_swing_arm{SUFFIX}.log")
OUT = os.path.join(CAD, "data", f"bowden_swing_arm{SUFFIX}.json")

PIVOT_Y = float(os.environ.get("SWING_PIVOT_Y", "468"))   # SWING_PIVOT_Y (owner 2026-12-08, option C / the U row: 458); the pivot axis: bracket (mount_bearing, 18 x 29 x 20) on the rear top 4040's front face
LEVELS = [float(v) for v in os.environ.get("SWING_LEVELS", "670,660,650,640,630").split(",")]
# arm centre heights: top arm's top 674, 5 under the felt (Z 679). One level = every tool there (fixed brackets never
# cross, so they need no stagger, and a lower tip tightens the lock bend: T0 at EI 6285 R 55.1 at Z 650, 45.8 at 630)
ORDER = [float(v) for v in os.environ["SWING_ORDER"].split(",")] if os.environ.get("SWING_ORDER") else None
if ORDER: LEVELS = sorted(set(ORDER), reverse=True)  # SWING_ORDER: T0..T4's heights, given (not searched)
CONFIGS = os.environ.get("SWING_CONFIGS", "swing 62,swing 112,swing 160,swing 220,fixed 0,fixed 112,fixed 228").split(",")
ARM_T = 8.0                     # arm thickness (published 8); the bundle tied along it stays within it (5.1 tall)
ARM_W = 10.0                    # arm + bundle width seen from above, for the clash checks
HUB_R = 15.0                    # a pivot's bracket, seen from above (mount 18 x 29): what another arm must clear
T_PULL = 0.42                   # N at the tip: lite-81's dancer, W 0.4 (pull at the loop 0.37..0.47)
LOCK_DZ = ba.GANTRY_RAISE["lite-80"]
STEP = 34.0
SLOTS = range(1, 6)
SPINE = float(os.environ.get("SWING_SPINE_L", "0") or 0)    # mm: the wire only over the last SPINE mm above the lock
if SPINE: SUFFIX += f"_spine{SPINE:.0f}"; LOG = LOG.replace(".log", f"_spine{SPINE:.0f}.log"); OUT = OUT.replace(".json", f"_spine{SPINE:.0f}.json")
EIS = list(ba.EIS) if SPINE else [e + EI_W for e in ba.EIS]  # the bundle's three guesses (#3), plus a full-length wire
EI_MAIN = EIS[int(os.environ.get("SWING_EI_INDEX", "1"))]     # the stiffness the clashes are scored at: 0, 1, 2 = 700, 2000, 7000


class SpineSpan(ba.Span):
    """ba.Span with the wire's EI added at the joints within the last `k` segments above end b (the lock), the clamp's
    ghost joint there included: a short spine. Pinned at a (g0 None), clamped at b. k is fixed per solve (from the
    warm start's length), so the spine's real length is k * ds; reported."""

    def __init__(s, EI, n, k, g1, EIw):
        super().__init__(EI, n, g1=g1)
        s.k = k
        s.EIj = np.full(n - 1, float(EI)); s.EIj[max(0, n - 1 - (k - 1)):] += EIw   # joint j sits between seg j, j+1
        s.EIg = EI + (EIw if k > 0 else 0.0)

    def energy(s, v, a, b, L, T):
        free = L is None
        X, L = s.unpack(v, a, b, L)
        n, w = s.n, s.w
        ds = L / n
        D = np.diff(X, axis=0)
        dots = np.sum(D[1:] * D[:-1], axis=1)
        c1 = float(s.g1 @ D[-1])
        E = s.EIj.sum() / ds - float(s.EIj @ dots) / ds**3 + s.EIg / ds - s.EIg * c1 / ds**2
        zs = X[1:-1, 2].sum() + 0.5 * (X[0, 2] + X[-1, 2])
        E += w * ds * zs + T * L
        gD = np.zeros_like(D)
        gD[1:] += -(s.EIj / ds**3)[:, None] * D[:-1]; gD[:-1] += -(s.EIj / ds**3)[:, None] * D[1:]
        gD[-1] += -s.EIg / ds**2 * s.g1
        gX = np.zeros_like(X)
        gX[1:] += gD; gX[:-1] -= gD
        gX[1:-1, 2] += w * ds
        g = gX[1:-1].ravel()
        if free:
            dEds = (-(s.EIj.sum() + s.EIg) / ds**2 + 3 * float(s.EIj @ dots) / ds**4 + 2 * s.EIg * c1 / ds**3
                    + w * zs)
            g = np.append(g, dEds / n + T)
        return E, g


def head_span(EI, P, b, prev):
    """The head span's rod: uniform (a full-length wire is in EI already), or with the spine over its last SPINE mm."""
    if not SPINE: return ba.Span(EI, ba.N_HEAD, g1=ba.DOWN)
    L0 = prev[-1] if prev is not None else 1.15 * np.linalg.norm(b - P) + 20
    k = max(1, int(round(SPINE / (L0 / ba.N_HEAD))))
    return SpineSpan(EI, ba.N_HEAD, min(k, ba.N_HEAD), ba.DOWN, EI_W)


def parse(cfg):
    """"swing L", "fixed F", "cam L", or "dock L D": a swing arm L long that also hinges at its pivot, held up at its
    level by the dock lever while its head is docked (vt350#338's plunger + cable), dropping D onto a stop when the head
    leaves (owner 2026-12-06). "ramp L D A0 A1": the same arm with no lever (owner's option B, 2026-12-06): it rides a
    ramp round its pivot, up at its level while it points within A0 deg of straight forward (its dock), down D on the
    stop beyond A1 deg, sloping between; so the arm's own swivel lifts it, docked or not."""
    w = cfg.split(); return w[0], float(w[1])


def dip(cfg):
    w = cfg.split(); return float(w[2]) if w[0] in ("dock", "ramp") else 0.0


def ramp_drop(cfg, deg):
    """ramp: how far (0..1 of D) the arm is down at swivel deg off straight forward."""
    w = cfg.split(); a0, a1 = float(w[3]), float(w[4]); a = abs(deg)
    return 0.0 if a <= a0 else 1.0 if a >= a1 else (a - a0) / (a1 - a0)


CAM = json.load(open(ba.DESIGN))["design"]    # lite-81's cam arms: hinge (Y, Z), loop raised / lowered (Y, Z)


def anchor(slot, cfg, z):
    """The arm's root, 3D: the pivot at its level, or (cam) the hinge under the rear top 4040."""
    if parse(cfg)[0] == "cam": return np.array([lrod.EXIT_X[slot], *CAM["hinge"]])
    return np.array([*pivot(slot), z])


def pivot(slot):
    return np.array([lrod.EXIT_X[slot], PIVOT_Y])


def arm_dir(slot, head, cfg="swing 1"):
    """Seen from above: a swing arm points at its head; a fixed bracket points straight forward (-Y)."""
    if parse(cfg)[0] == "fixed": return np.array([0.0, -1.0])      # swing, dock: point at the head
    v = head[:2] - pivot(slot); return v / np.linalg.norm(v)


def tip(slot, head, cfg, z, parked=False):
    """The point the head span leaves from. cam: the arm's loop, raised for a parked head, lowered for the active one
    (the cam in lite-81; "cam 240" = its arm), whatever z."""
    if parse(cfg)[0] == "cam": return np.array([lrod.EXIT_X[slot], *CAM["loop_up" if parked else "loop_down"]])
    xy = pivot(slot) + parse(cfg)[1] * arm_dir(slot, head, cfg)
    if parse(cfg)[0] == "dock" and not parked: z = z - dip(cfg)     # released: the arm hangs on its stop
    if parse(cfg)[0] == "ramp":                                     # on its ramp, docked or not
        z = z - dip(cfg) * ramp_drop(cfg, swing_deg(slot, head, cfg))
    return np.array([*xy, z])


def arm_u3(slot, head, cfg, z, parked=False):
    """The bundle's direction arriving at the tip, along the arm (3D; the cam arm tilts in Y-Z)."""
    if parse(cfg)[0] in ("cam", "dock", "ramp"):
        d = tip(slot, head, cfg, z, parked) - anchor(slot, cfg, z); return d / np.linalg.norm(d)
    return np.array([*arm_dir(slot, head, cfg), 0.0])


def inside(P):
    """The tip (with the arm's half width) inside the frame's inner faces (lrod's walls)."""
    m = ARM_W / 2
    return (lrod.X_WALL[0] + m <= P[0] <= lrod.X_WALL[1] - m) and (lrod.Y_WALL[0] + m <= P[1] <= lrod.Y_WALL[1] - m)


def swing_deg(slot, head, cfg="swing 1"):
    """The arm's angle from straight forward (-Y), + towards +X."""
    u = arm_dir(slot, head, cfg); return math.degrees(math.atan2(u[0], -u[1]))


def spine_top(R, X):
    """The tightest bend over the 3 joints round the spine's top end (where the EI steps down): a kink there would
    show here first."""
    D = np.diff(X, axis=0); ds = np.linalg.norm(D, axis=1).mean(); t = D / np.linalg.norm(D, axis=1)[:, None]
    ang = np.arccos(np.clip(np.sum(t[1:] * t[:-1], axis=1), -1, 1))
    j = R.n - 1 - (R.k - 1)                              # the first stiff joint
    sel = ang[max(0, j - 2):min(len(ang), j + 1)]
    return float(ds / max(sel.max(), 1e-9))


def stress(R):
    """The wire's surface bending stress (MPa) at bend radius R (mm)."""
    return E_WIRE * WIRE_D / 2 / R if WIRE_D else 0.0


def sane(R, a, b, prev, ta=None, tb=None):
    """solve_span warm-started along the walk. A warm start, or the Bezier leaving along the arm, can land in a long
    looping shape (seen at arm 220, T1/T3 at the rear corners, where the tip is past the side frame). One far longer
    than its chord is solved again from the Bezier along the arm and from the straight chord; the least energy wins."""
    T = T_PULL - R.w * a[2]      # Span counts weight from Z 0: without this the bundle is pulled w x Z (0.38 N at Z 650) too hard
    s = ba.solve_span(R, a, b, None, T, prev, ta=ta, tb=tb)
    if s is not None and s[0][-1] <= 1.6 * np.linalg.norm(b - a) + 150.0: return s
    c = [s, ba.solve_span(R, a, b, None, T, None, ta=ta, tb=tb),
         ba.solve_span(R, a, b, None, T, None)]
    c = [x for x in c if x is not None]
    return min(c, key=lambda x: x[2].fun) if c else None


FEED = [float(v) for v in os.environ["SWING_FEED"].split(",")] if os.environ.get("SWING_FEED") else None
# SWING_FEED="Y,Z,dY,dZ" (owner 2026-12-06, after the pivot horn proved to hang where the other arms pass): the bundle is
# NOT tied along the arm. The dancer's return channel ends at a fixed point (the pivot's X, Y, Z) pointing (0, dY, dZ);
# the bundle runs free from there to a ring at the arm's tip and slides through it (as the published part's bore). The
# feed span is solved at every position and scored for clashes with the head span; the dancer takes up both.
# SWING_FEED_DX="dx1,...,dx5" (the U row, owner 2026-12-08): the feed point's X offset from each pivot, where the
# tool's plumb sliding leg comes up (default 0).
FEED_DX = [float(v) for v in os.environ.get("SWING_FEED_DX", "0,0,0,0,0").split(",")]


def head_walk(args):
    """One tool, one configuration, one level, one EI: the head span from the tip (pinned) to the lock (clamped down)
    at the dancer's pull, over the walk (the first position is the dock: parked). Variant A also solves the roof span
    (exit -> tip, the bundle alone: the wire runs only from the tip down) at the same pull."""
    slot, cfg, z, EI, roof = args
    pts = ba.path(slot, STEP, dz=LOCK_DZ)
    if FEED:
        g = np.array([0.0, FEED[2], FEED[3]]); g = g / np.linalg.norm(g) if g.any() else None   # 0,0: a free mouth
        RR = ba.Span(EI - (0 if SPINE else EI_W), ba.N_ROOF, g0=g); a = np.array([lrod.EXIT_X[slot] + FEED_DX[slot - 1], FEED[0], FEED[1]])
        roof = True
    else:
        RR = ba.Span(EI - (0 if SPINE else EI_W), ba.N_ROOF, g0=-lrod.EXIT_DIR)
        a = lrod.exit_point(slot)
    out, prev, prev_r = [], None, None
    for i, b in enumerate(pts):
        P = tip(slot, b, cfg, z, parked=i == 0); u = arm_u3(slot, b, cfg, z, parked=i == 0)
        if not inside(P):                        # the arm meets the frame before it points at the head
            out.append(dict(ok=False, wall=True)); prev = prev_r = None; continue
        R = head_span(EI, P, b, prev)
        s = sane(R, P, b, prev, ta=u)
        if s is None: out.append(dict(ok=False)); prev = None; continue
        prev = s[0]
        X, L = R.unpack(s[0], P, b, None); m = ba.shape(R, X, ba.LOCK_ZONE)
        r = dict(ok=True, L=float(L), body=m["minR_body"], lock=m["minR_zone"], low=m["lowest"] - b[2],
                 turn=ba.turn_deg(u, m["t0"]), swing=swing_deg(slot, b, cfg), pull_up=T_PULL * float(m["t0"][2]), X=X.round(2).tolist(), tip=P.tolist(),
                 spine=(R.k * L / ba.N_HEAD) if SPINE else None, spine_top_R=spine_top(R, X) if SPINE else None)
        if roof:
            sr = sane(RR, a, P, prev_r, tb=-u)
            if sr is None: r["L_roof"] = None; prev_r = None
            else:
                prev_r = sr[0]; Xr, Lr = RR.unpack(sr[0], a, P, None)
                r["L_roof"] = float(Lr); r["roof_R"] = ba.shape(RR, Xr)["minR"]
                if FEED: r["X"] = Xr[:-1].round(2).tolist() + r["X"]; r["n_feed"] = len(Xr) - 1
            if FEED and sr is None: r["ok"] = False          # no feed span, no position
        out.append(r)
    return (slot, cfg, z, EI), out


_W = {}


def pair_gaps(args):
    """Tool s active at level zs (its walk, after the dock), tool o parked at level zo (its docked pose): per position,
    the gaps surface to surface (mm): arm/arm (vertical where they cross seen from above, else horizontal), active
    arm/parked span, active span/parked arm, span/span, and the active arm/the parked tool's pivot bracket (from above;
    swing arms only: a fixed bracket doesn't move). A 0-long bracket has no arm terms. The walks come from _W, filled
    before the pool forks."""
    s, zs, o, zo, cfg = args
    w, p = _W[(s, cfg, zs)], _W[(o, cfg, zo)][0]
    if not p["ok"]: return args, None
    kind, La = parse(cfg)
    parm = np.vstack([anchor(o, cfg, zo), p["tip"]]); pspan = np.array(p["X"])
    hub = np.array([[*pivot(o), 0.0], [*pivot(o), 1.0]])
    rows = []
    for r in w[1:]:
        if not r["ok"]: rows.append([math.inf] * 5); continue
        span = np.array(r["X"])
        ss = seg_dist(span[1:], pspan[1:]) - ba.BUNDLE_W
        if La == 0: rows.append([math.inf, math.inf, math.inf, ss, math.inf]); continue
        arm = np.vstack([anchor(s, cfg, zs), r["tip"]])
        flat = np.c_[arm[:, :2], [0, 0]]
        d2 = seg_dist(flat, np.c_[parm[:, :2], [0, 0]])
        if kind in ("cam", "dock", "ramp"): aa = seg_dist(arm, parm) - ARM_T   # tilted arms: their 3D gap
        else: aa = (abs(zs - zo) - ARM_T) if d2 < ARM_W else d2 - ARM_W
        hb = seg_dist(flat, hub) - HUB_R - ARM_W / 2 if kind in ("swing", "dock", "ramp") else math.inf
        rows.append([aa, seg_dist(arm, pspan) - ARM_T / 2 - ba.BUNDLE_W / 2,
                     seg_dist(span[1:], parm) - ARM_T / 2 - ba.BUNDLE_W / 2, ss, hb])
    return args, np.array(rows)


KEYS = ["arm_arm", "arm_span", "span_arm", "span_span", "hub"]


def clashes(G, order, cfg):
    """order[slot] = level. Per tool active with the other four parked: the smallest of each gap and the share of
    positions where the arm or span touches a parked arm or span (any of the first four gaps < 0). The brackets are
    reported apart: an arm crossing one is a layout fix (pivot further forward, a stop), not an order question."""
    res = {}
    for s in SLOTS:
        A = [G[(s, order[s], o, order[o], cfg)] for o in SLOTS if o != s]
        if any(a is None for a in A): return None
        A = np.stack(A)                                   # (4 parked, positions, 5 gaps)
        m = A.min(axis=0)                                 # per position, per gap
        res[s] = {k: float(m[:, i].min()) for i, k in enumerate(KEYS)}
        res[s]["touch_pct"] = 100.0 * float(np.mean(m[:, :4].min(axis=1) < 0))
    return res


def fin(v):
    return None if v is None or not math.isfinite(v) else round(v, 1)


def main():
    import multiprocessing as mp, pickle
    Pool = mp.get_context("fork").Pool          # the pair-gap workers read _W, filled before they fork (3.14: forkserver)
    cache = os.environ.get("SWING_CACHE")       # a pickle of the main-EI walks: set it to re-score without re-solving
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    f = open(LOG, "w"); t0 = time.time()
    def log(*a):
        s = f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a); print(s, flush=True); f.write(s + "\n"); f.flush()
    log("vt350#312 swing arms (GalvanicGlaze's PTFE arm) and fixed brackets on five heads (read-only; bowden_swing_arm.py)")
    log(f"pivots over the roof exits at Y {PIVOT_Y}; levels {LEVELS}; configurations {CONFIGS}; pull at the tip "
        f"{T_PULL} N; locks +{LOCK_DZ} (lite-80); walk step {STEP}")
    if SPINE: log(f"the wire is a SPINE over the last ~{SPINE:.0f} mm above the lock only; EI below = the bundle's")
    log(f"wire along the bundle: " + (f"{WIRE_D} mm music wire, EI {EI_W:.0f} N mm^2 (E {E_WIRE:.0f} MPa); head-span EI "
        + " / ".join(f"{e:.0f}" for e in EIS) + f" = bundle {' / '.join(f'{e:.0f}' for e in ba.EIS)} + wire"
        if WIRE_D else "none"))
    workers = int(os.environ.get("ARMS_WORKERS", "10"))
    with Pool(workers) as pool:
        z_roof = 650.0 if 650.0 in LEVELS else LEVELS[0]
        need = [(s, ORDER[s - 1]) for s in SLOTS] if ORDER else [(s, z) for s in SLOTS for z in LEVELS]
        z_roof = z_roof if not ORDER else None
        jobs = [(s, c, z, EI_MAIN, ORDER is None and z == z_roof) for c in CONFIGS for s, z in need]
        if cache and os.path.exists(cache): walks = pickle.load(open(cache, "rb"))
        else: walks = {(k[0], k[1], k[2]): v for k, v in pool.imap_unordered(head_walk, jobs)}
        if cache: pickle.dump(walks, open(cache, "wb"))
        log(f"EI {EI_MAIN:.0f}: {sum(r['ok'] for v in walks.values() for r in v)} of "
            f"{sum(len(v) for v in walks.values())} positions solved")

        # --- A: as published, static lines -> slack -----------------------------------------------------------------
        if not ORDER: log(f"A, as published (exit -> slides through the tip -> head; static lines, so the exit-to-lock length is "
            f"fixed): the slack left at each position, EI {EI_MAIN:.0f}, at Z {z_roof:.0f}")
        rowsA = []
        for c in (CONFIGS if not ORDER else []):
            for s in SLOTS:
                w = walks[(s, c, z_roof)]
                tot = [r["L"] + r["L_roof"] for r in w if r["ok"] and r.get("L_roof")]
                nw = sum(1 for r in w if r.get("wall"))
                if nw: log(f"   {c} T{s - 1}: the arm meets the frame at {nw} of {len(w)} positions")
                if len(tot) + nw < len(w): log(f"   {c} T{s - 1}: {len(w) - len(tot) - nw} unsolved")
                slack = max(tot) - min(tot)
                rowsA.append(dict(config=c, tool=s - 1, L_max=round(max(tot)), slack=round(slack)))
                log(f"   {c:9s} T{s - 1}: exit-to-lock {min(tot):.0f}..{max(tot):.0f}, slack to hold up to "
                    f"{slack:.0f} mm (lite-81's dancer holds it behind the gantry; without one it hangs in the chamber)")

        # --- B: the clash scores over every order of the levels --------------------------------------------------
        _W.update(walks)
    with Pool(workers) as pool:
        if ORDER: pj = [(s, ORDER[s - 1], o, ORDER[o - 1], c) for c in CONFIGS for s in SLOTS for o in SLOTS if o != s]
        else: pj = [(s, zs, o, zo, c) for c in CONFIGS for s in SLOTS for o in SLOTS if o != s
                    for zs in LEVELS for zo in LEVELS if zo != zs or len(LEVELS) == 1]
        G = dict(pool.imap_unordered(pair_gaps, pj, chunksize=8))
        log(f"pair gaps: {len(G)} (active, parked) level pairs")
        best = {}
        for c in CONFIGS:
            scored = []
            perms = ([tuple(ORDER)] if ORDER else itertools.permutations(LEVELS) if len(LEVELS) > 1
                     else [tuple(LEVELS) * len(SLOTS)])
            for perm in perms:
                order = dict(zip(SLOTS, perm))
                cl = clashes(G, order, c)
                if cl is None: continue
                touch = sum(v["touch_pct"] for v in cl.values())
                gap = min(min(v["arm_arm"], v["arm_span"], v["span_arm"], v["span_span"]) for v in cl.values())
                scored.append((touch, -gap, perm, cl))
            scored.sort(key=lambda x: (x[0], x[1]))
            best[c] = scored[0]
            log(f"B, {c}: best of {len(scored)} level orders: T0..T4 at Z {list(scored[0][2])}, positions "
                f"touching (sum over tools) {scored[0][0]:.1f} %, worst gap {-scored[0][1]:.1f}; worst order "
                f"{scored[-1][0]:.1f} %")

        # --- B: the best order at every EI --------------------------------------------------------------------------
        jobs = [(s, c, dict(zip(SLOTS, best[c][2]))[s], EI, False) for c in CONFIGS for s in SLOTS
                for EI in EIS if EI != EI_MAIN]
        more = {k: v for k, v in pool.imap_unordered(head_walk, jobs)}
    rowsB = []
    for c in CONFIGS:
        order = dict(zip(SLOTS, best[c][2])); cl = best[c][3]
        for s in SLOTS:
            for EI in EIS:
                w = walks[(s, c, order[s])] if EI == EI_MAIN else more[(s, c, order[s], EI)]
                ok = [r for r in w if r["ok"]]
                L = [r["L"] for r in ok]
                nw = sum(1 for r in w if r.get("wall"))
                row = dict(config=c, tool=s - 1, EI=round(EI), z=order[s], solved=len(ok) == len(w), wall=nw,
                           unsolved=len(w) - len(ok) - nw,
                           travel=round((max(L) - min(L)) / 2, 1), body_R=round(min(r["body"] for r in ok), 1),
                           lock_R=round(min(r["lock"] for r in ok), 1), turn=round(max(r["turn"] for r in ok)),
                           low=round(min(r["low"] for r in ok), 1),
                           pull_up=round(max(r["pull_up"] for r in ok[1:] or ok), 3),
                           swing=[round(min(r["swing"] for r in ok)), round(max(r["swing"] for r in ok))])
                row["stress_lock"] = round(stress(row["lock_R"]))
                if SPINE:
                    row["spine_len"] = [round(min(r["spine"] for r in ok)), round(max(r["spine"] for r in ok))]
                    row["spine_top_R"] = round(min(r["spine_top_R"] for r in ok), 1)
                    row["stress_span"] = round(stress(row["spine_top_R"]))
                else: row["stress_span"] = round(stress(row["body_R"]))
                if EI == EI_MAIN: row.update({k: fin(v) for k, v in cl[s].items()})
                rowsB.append(row)
    log(f"B, on lite-81's dancers, best level order per configuration:")
    g = lambda v: "-" if v is None else f"{v:.1f}"
    for r in rowsB:
        s = (f"   {r['config']:9s} T{r['tool']} EI {r['EI']:5.0f} Z {r['z']:.0f}: travel {r['travel']:.0f}; bends: "
             f"span {r['body_R']:.0f}, lock {r['lock_R']:.1f}; tip turn up to {r['turn']} deg; lowest {r['low']:+.1f}; "
             f"swing {r['swing'][0]}..{r['swing'][1]} deg; {r['unsolved']} unsolved"
             + (f"; THE ARM MEETS THE FRAME at {r['wall']} positions" if r["wall"] else "")
             + (f"; wire stress {r['stress_lock']} MPa at the lock, {r['stress_span']} in the span" if WIRE_D else "")
             + (f"; spine {r['spine_len'][0]}..{r['spine_len'][1]} mm, R {r['spine_top_R']} at its top" if SPINE else "")
             + (f"; the bundle lifts the released arm's tip by up to {r['pull_up']:.3f} N (tension along its first "
                f"segment; the down-spring must beat it)" if r["config"].startswith("dock") else ""))
        if r["EI"] == round(EI_MAIN):
            s += (f"; vs parked: arm/arm {g(r['arm_arm'])}, arm/span {g(r['arm_span'])}, span/arm {g(r['span_arm'])}, "
                  f"span/span {g(r['span_span'])}, brackets {g(r['hub'])}; touching {r['touch_pct']:.0f} %")
        log(s)
    log("summary per configuration (all tools):")
    for c in CONFIGS:
        rr = [r for r in rowsB if r["config"] == c]; r2 = [r for r in rr if r["EI"] == round(EI_MAIN)]
        hubs = [r["hub"] for r in r2 if r["hub"] is not None]
        log(f"   {c:9s}: travel up to {max(r['travel'] for r in rr):.0f} (lite-81: 161); span R >= "
            f"{min(r['body_R'] for r in rr):.0f}; lock R " + " / ".join(
                f"{min(r['lock_R'] for r in rr if r['EI'] == round(e)):.1f}" for e in EIS)
            + f" at EI {' / '.join(f'{e:.0f}' for e in EIS)} (lite-81: 38.1 at 2000, no wire); tip turn up to "
            f"{max(r['turn'] for r in rr)}; touching {max(r['touch_pct'] for r in r2):.0f} % (worst tool); brackets "
            + (f"{min(hubs):.1f}" if hubs else "-") + f"; slack as published up to "
            f"{max([a['slack'] for a in rowsA if a['config'] == c] or ['-'])}; the arm meets the frame at "
            f"{sum(r['wall'] for r in r2)} positions"
            + (f"; wire stress up to {max(r['stress_lock'] for r in rr)} MPa (lock), {max(r['stress_span'] for r in rr)}"
               f" (span)" if WIRE_D else ""))
    if os.environ.get("SWING_SHAPES"):                  # the solved shapes at the main EI, for the layouts page
        shp = {}
        for c in CONFIGS:
            order = dict(zip(SLOTS, best[c][2])); tools = {}
            for s_ in SLOTS:
                w = walks[(s_, c, order[s_])]
                A = np.stack([G[(s_, order[s_], o, order[o], c)][:, :4].min(axis=1) for o in SLOTS if o != s_])
                others = [o for o in SLOTS if o != s_]
                walk = []
                for i, r in enumerate(w[1:]):
                    if not r["ok"]: walk.append(None); continue
                    gap = float(A[:, i].min()); who = others[int(A[:, i].argmin())] - 1
                    walk.append(dict(X=np.round(np.array(r["X"]), 1).ravel().tolist(), tip=np.round(r["tip"], 1).tolist(),
                                     lock=round(r["lock"], 1), L=round(r["L"], 1), gap=round(gap, 1),
                                     L_feed=None if r.get("L_roof") is None else round(r["L_roof"], 1),
                                     feed_R=None if r.get("roof_R") is None else round(r["roof_R"], 1),
                                     who=who if gap < 0 else None,
                                     spine=None if r.get("spine") is None else round(r["spine"], 1)))
                p0 = w[0]
                tools[s_ - 1] = dict(z=order[s_], anchor=np.round(anchor(s_, c, order[s_]), 1).tolist(),
                                     parked=dict(X=np.round(np.array(p0["X"]), 1).ravel().tolist(),
                                                 L=round(p0["L"], 1), L_feed=None if p0.get("L_roof") is None
                                                 else round(p0["L_roof"], 1),
                                                 tip=np.round(p0["tip"], 1).tolist(),
                                                 spine=None if p0.get("spine") is None else round(p0["spine"], 1)),
                                     walk=walk)
            shp[c] = tools
        SH = OUT.replace(".json", "_shapes.json")
        json.dump(dict(EI=round(EI_MAIN), wire_d=WIRE_D, spine=SPINE, T=T_PULL, shapes=shp), open(SH, "w"),
                  separators=(",", ":"))
        log(f"wrote {SH}")
    json.dump(dict(pivot_y=PIVOT_Y, levels=LEVELS, configs=CONFIGS, T=T_PULL, wire_d=WIRE_D, wire_EI=round(EI_W),
                   EIs=[round(e) for e in EIS], A=rowsA, B=rowsB,
                   orders={c: list(best[c][2]) for c in CONFIGS}), open(OUT, "w"), indent=1)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
