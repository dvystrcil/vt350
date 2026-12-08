# vt350#312: the ramp swing arm, second concept: the LOOP ARM (owner 2026-12-07: "a loop on the end like we had on the
# original arms", keeping the drop when it swings; "I would rather see a design"). One tool's arm (slot 3 by default) as
# plain solids, with the bundle's own solved shapes drawn through it, to show the owner in fc-viewer.
#   VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/loop_arm_concept_fc.py
# Out ($LOOP_ARM_OUT, default ~/Documents/VT350/parts/loop-arm-concept): loop_arm_concept.FCStd, a STEP per part.
# Log: cad/data/logs/loop_arm_concept.log.
#
# What changes from the first concept (ramp_arm_concept_fc.py, #425, not buildable: its bar sat in the bundle's path):
#   - the BAR runs beside the bundle, as on the first arms (bowden_arms.py): 8 x 6, 13-21 mm to +X, Z 662-668
#     (ramp_arm_envelope.py "side_bar": no solved position touches it with a free mouth at the roof exit);
#   - the LOOP at the tip, 112 from the axis: a ring round the bundle, bore 11, 2 mm wall (its top Z 677.5, under the
#     felt; the first arms' R 14 ring would reach Z 684), joined to the bar by a web;
#   - the HORN under the loop: a grooved quadrant the bundle wraps when it turns down to the head, its centre line at
#     R 30 (the bend limit), up to 135 deg (the study's largest turn at the tip is 127 deg);
#   - the BELL at the roof exit (the free mouth): a trumpet in the roof, turning the bundle from straight down to
#     near-horizontal at R 30 in any forward heading; it replaces the 45 deg clamp.
#   - the RAMP is smooth (a ruled loft through 0.5 deg sections, shaped to the roller's envelope; the first concept's
#     2 deg flat facets made stairs, owner 2026-12-07), and the arm ROLLS on it: an MR63ZZ (3 x 6 x 2.5) on a 3 x 8 dowel
#     pin along the arm, in a pocket under the root, in place of the first concept's rib (owner: "a small bearing so it
#     can roll up and down").
# The bracket, yoke and root (trunnions) are the first concept's.
#
# Checked: every solved position of this tool (bowden_swing_arm.py "ramp 112 20 10 25", roofmouth feed): the bundle
# (9.2 mm) against the arm's frame (root, connector, bar, web) must be clear; against the loop and horn it is counted
# (the bundle rides them on purpose). The parts against each other and the felt, as the first concept.
# NOT checked: the bundle's shape with the horn in place (the study pins it at a point at the tip), the neighbours' arms
# and bundles, the horn against the docked heads and the gantry.
import json, math, os, sys, traceback

REPO = os.environ.get("VT350_REPO", os.getcwd())
OUT = os.environ.get("LOOP_ARM_OUT", os.path.expanduser("~/Documents/VT350/parts/loop-arm-concept"))
LOG = os.path.join(REPO, "cad/data/logs/loop_arm_concept.log")
SHAPES = os.path.join(REPO, "cad/data/bowden_swing_arm_wire0.8128_feed_roofmouth_spine160_shapes.json")
CONFIG = "ramp 112 20 10 25"
_log = open(LOG, "w")
def log(*a): _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()

SLOT_X = {1: -409.7, 2: -324.54, 3: -248.42, 4: -156.42, 5: -80.3}       # lrod.EXIT_X
SLOT = int(os.environ.get("LOOP_ARM_SLOT", "3"))
SIDE = -1 if SLOT in (1, 2) else 1      # the bar on the side away from the tool's big swing (slots 1-2 swing to +81 deg,
                                        # 4-5 to -81; 3 +-73): swung that way, a bar on that side meets the bracket's foot
AXIS_Y, FACE_Y, FELT_Z, EXIT_Y = 468.0, 480.0, 679.0, 449.0
RB = 4.6                                                                   # the bundle's radius
D = dict(
    ARM_Z=670.0, ARM_T=8.0, ARM_L=112.0,
    ROOT_W=16.4, ROOT_R0=-5.0, ROOT_R1=16.0, TAIL_R=8.9,
    CHEEK_GAP=10.4, RELIEF=2.8,
    BRG_R=3.0, BRG_W=2.5, BRG_BORE=1.5, BRG_AT=10.5, BRG_Z=669.0,   # the roller: an MR63ZZ (3 x 6 x 2.5) on a 3 mm
    PIN_L=8.0,                                                  #   dowel pin along the arm, centre r 10.5, Z 669, so its
                                                                #   underside is the ramp's top (Z 666) when docked
    YOKE_R=5.0, YOKE_Z0=662.5, YOKE_Z1=675.0, PIN_R=2.5,
    RING_R0=8.0, RING_R1=13.0, RING_ZB=662.2, RING_TOP=666.0,
    RAMP_A0=10.0, RAMP_A1=25.0, RAMP_SPAN=95.0, TIP_DROP=20.0,
    FOOT_X=26.0, FOOT_Y0=474.0, FOOT_Z0=650.0, FOOT_YM=477.5, FOOT_ZM0=662.8,
    PLATE_X=14.0, PLATE_Y0=455.0, PLATE_Z0=675.5, PLATE_Z1=678.8,
    LINK_X0=8.0, LINK_X1=13.0, LINK_Y0=468.5, LINK_Z0=655.0, LINK_Z1=662.5,
    M5_X=20.0, M5_Z=660.0, M5_D=5.5,
    # the loop arm
    BAR_L0=13.0, BAR_L1=21.0, BAR_Z0=662.0, BAR_Z1=668.0,     # the side bar: lateral (+X when straight), heights
    CONN_R0=14.5, CONN_R1=50.0,                                 # the connector root -> bar: starts clear of the ramp
                                                                #   ring, reaches the bar at r 50
    LOOP_IN=5.5, LOOP_OUT=7.5, LOOP_LEN=10.0,                   # the loop: bore 11, wall 2, along the arm
    HORN_R=30.0, HORN_WRAP=135.0, GROOVE=5.0, CHEEK=2.0, LIP=5.0,   # bundle centre-line radius, wrap, groove half
                                                                #   width, cheek thickness, cheek height over the floor
    BELL_THROAT=5.5, BELL_TOP=30.0, BELL_HEAD=95.0,             # the bell: throat radius, height above the felt,
)                                                               #   headings it turns to (deg either side of forward)
STEPS = 0.5                     # the ramp's sections, deg: a ruled loft through them, so its top is a smooth slope


def tilt_of(a):
    """the arm's tilt (deg, tip down) at swing a: the study's ramp (bowden_swing_arm.ramp_drop: the tip down
    TIP_DROP x 0..1, linear from RAMP_A0 to RAMP_A1)"""
    a = abs(a); f = 0.0 if a <= D["RAMP_A0"] else 1.0 if a >= D["RAMP_A1"] else (a - D["RAMP_A0"]) / (D["RAMP_A1"] - D["RAMP_A0"])
    return math.degrees(math.asin(D["TIP_DROP"] * f / D["ARM_L"]))


def ramp_top(r, a):
    """the ramp's top at radius r, swing a: where the roller's underside is with the arm at tilt_of(a) (the roller's
    axle along the arm, so its contact line tilts with it)"""
    t = math.radians(tilt_of(a)); dz = D["BRG_Z"] - D["ARM_Z"]
    return D["ARM_Z"] + (dz - D["BRG_R"]) / math.cos(t) - r * math.tan(t)      # the roller's lowest line, tilted


def ramp_env(r, a, n=24):
    """the ramp's top as the roller's envelope: the roller rolls round the ring, so at swing a' it covers the arc
    +-BRG_R either side; the top is the lowest of its circles over every a' near a (a roller can't sit in a sharp
    valley, so the bottom of each slope is rounded to the roller)"""
    R = D["BRG_R"]; da = math.degrees(R / r); out = ramp_top(r, a)
    for k in range(-n, n + 1):
        a2 = a + da * k / n; d = r * math.radians(a - a2)
        if abs(d) >= R: continue
        t = math.radians(tilt_of(a2))
        out = min(out, ramp_top(r, a2) + R / math.cos(t) - math.sqrt(R * R - d * d))
    return out


def main():
    import FreeCAD, Part
    V = FreeCAD.Vector; X0 = SLOT_X[SLOT]
    box = lambda x0, x1, y0, y1, z0, z1: Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    Y = lambda r: AXIS_Y - r                                       # along the arm (forward) -> Y, built straight
    errs = []
    def check(ok, msg):
        log(("ok   " if ok else "FAIL ") + msg)
        if not ok: errs.append(msg)

    # ---- the bracket and yoke (the first concept's) ----
    foot = box(-D["FOOT_X"], D["FOOT_X"], D["FOOT_Y0"], FACE_Y, D["FOOT_Z0"], D["PLATE_Z1"]).cut(
        box(-D["FOOT_X"] - 1, D["FOOT_X"] + 1, D["FOOT_Y0"] - 1, D["FOOT_YM"], D["FOOT_ZM0"], D["PLATE_Z0"]))
    plate = box(-D["PLATE_X"], D["PLATE_X"], D["PLATE_Y0"], FACE_Y, D["PLATE_Z0"], D["PLATE_Z1"])
    secs = []; n = int(round(2 * D["RAMP_SPAN"] / STEPS))
    for k in range(n + 1):
        a = -D["RAMP_SPAN"] + k * STEPS; th = math.radians(a)
        P = lambda r, z: V(r * math.sin(th), AXIS_Y - r * math.cos(th), z)
        r0, r1 = D["RING_R0"], D["RING_R1"]
        secs.append(Part.makePolygon([P(r0, D["RING_ZB"]), P(r1, D["RING_ZB"]), P(r1, ramp_env(r1, a)),
                                      P(r0, ramp_env(r0, a)), P(r0, D["RING_ZB"])]))
    ring = Part.makeLoft(secs, True, True)
    links = [box(s * D["LINK_X1"] if s < 0 else s * D["LINK_X0"], s * D["LINK_X0"] if s < 0 else s * D["LINK_X1"],
                 D["LINK_Y0"], D["FOOT_Y0"] + 0.01, D["LINK_Z0"], D["LINK_Z1"]) for s in (-1, 1)]
    bracket = foot.fuse([plate, ring] + links).removeSplitter()
    holes = [Part.makeCylinder(D["M5_D"] / 2, 20, V(s * D["M5_X"], D["FOOT_Y0"] - 5, D["M5_Z"]), V(0, 1, 0)) for s in (-1, 1)]
    holes.append(Part.makeCylinder(1.7, 30, V(0, AXIS_Y, D["YOKE_Z0"] - 1), V(0, 0, 1)))
    holes.append(Part.makeCone(1.7, 3.3, 1.7, V(0, AXIS_Y, D["PLATE_Z1"] - 1.7), V(0, 0, 1)))
    bracket = bracket.cut(holes)
    yoke = Part.makeCylinder(D["YOKE_R"], D["YOKE_Z1"] - D["YOKE_Z0"], V(0, AXIS_Y, D["YOKE_Z0"]))
    pins = [Part.makeCylinder(D["PIN_R"], D["ROOT_W"] / 2 - 0.2 - D["YOKE_R"] + 1, V(s * (D["YOKE_R"] - 1), AXIS_Y, D["ARM_Z"]),
                              V(s, 0, 0)) for s in (-1, 1)]
    yoke = yoke.fuse(pins).cut(Part.makeCylinder(1.7, 30, V(0, AXIS_Y, D["YOKE_Z0"] - 1))).removeSplitter()

    # ---- the arm, built level and pointing forward ----
    z0, z1 = D["ARM_Z"] - D["ARM_T"] / 2, D["ARM_Z"] + D["ARM_T"] / 2
    root = box(-D["ROOT_W"] / 2, D["ROOT_W"] / 2, Y(D["ROOT_R1"]), Y(D["ROOT_R0"]), z0, z1)
    root = root.common(Part.makeCylinder(D["TAIL_R"], 50, V(0, AXIS_Y, 640)).fuse(box(-50, 50, AXIS_Y - 50, AXIS_Y, 640, 700)))
    gap = box(-D["CHEEK_GAP"] / 2, D["CHEEK_GAP"] / 2, AXIS_Y - D["YOKE_R"] - 1.5, Y(D["ROOT_R0"]) + 1, z0 - 1, z1 + 1)
    slot = box(-D["ROOT_W"], D["ROOT_W"], AXIS_Y - D["PIN_R"] - 0.1, AXIS_Y + D["PIN_R"] + 0.1, D["ARM_Z"] - 0.1, z1 + 1)
    slot = slot.fuse(Part.makeCylinder(D["PIN_R"] + 0.1, 2 * D["ROOT_W"], V(-D["ROOT_W"], AXIS_Y, D["ARM_Z"]), V(1, 0, 0)))
    ann = Part.makeCylinder(D["RING_R1"] + 1.5, D["RELIEF"] + 1, V(0, AXIS_Y, z0 - 1)).cut(
        Part.makeCylinder(D["RING_R0"] - 0.5, D["RELIEF"] + 3, V(0, AXIS_Y, z0 - 2)))
    relief = ann.common(box(-50, 50, AXIS_Y - 50, AXIS_Y + 50, 600, 700))
    # the roller's pocket (open below) and its pin's hole, blind from the root's front face
    bc = D["BRG_AT"]
    pocket = box(-D["BRG_R"] - 0.5, D["BRG_R"] + 0.5, Y(bc + D["BRG_W"] / 2 + 0.4), Y(bc - D["BRG_W"] / 2 - 0.4),
                 z0 - 1, D["BRG_Z"] + D["BRG_R"] + 0.5)
    pinhole = Part.makeCylinder(D["BRG_BORE"], D["PIN_L"] + 0.5, V(0, Y(D["ROOT_R1"]) - 0.01, D["BRG_Z"]), V(0, 1, 0))
    relief = relief.fuse([pocket, pinhole])
    L, tip_r = D["ARM_L"], D["ARM_L"]
    lr0, lr1 = tip_r - D["LOOP_LEN"] / 2, tip_r + D["LOOP_LEN"] / 2
    # the connector: a diagonal strut from the root out to the bar, narrow near the axis so the arm swung to +-81 deg
    # (the study's largest swing) clears the bracket's foot
    pl = [(-2.0, D["CONN_R0"]), (D["ROOT_W"] / 2, D["CONN_R0"]), (D["BAR_L1"], D["CONN_R1"]),
          (D["BAR_L1"], D["CONN_R1"] + 6), (D["BAR_L0"], D["CONN_R1"] + 6), (-2.0, D["CONN_R0"] + 6)]
    conn = Part.Face(Part.makePolygon([V(l, Y(r), D["BAR_Z0"]) for l, r in pl + pl[:1]])).extrude(
        V(0, 0, D["BAR_Z1"] - D["BAR_Z0"]))
    bar = box(D["BAR_L0"], D["BAR_L1"], Y(lr0), Y(D["CONN_R1"] + 3), D["BAR_Z0"], D["BAR_Z1"])
    web = box(D["LOOP_OUT"] - 0.5, D["BAR_L1"], Y(lr1), Y(lr0) + 0.01, D["BAR_Z0"], D["BAR_Z1"])
    frame = root.fuse([conn, bar, web]).cut([gap, slot, relief]).removeSplitter()
    roller = Part.makeCylinder(D["BRG_R"], D["BRG_W"], V(0, Y(bc - D["BRG_W"] / 2), D["BRG_Z"]), V(0, -1, 0)).cut(
        Part.makeCylinder(D["BRG_BORE"], D["BRG_W"] + 2, V(0, Y(bc - D["BRG_W"] / 2) + 1, D["BRG_Z"]), V(0, -1, 0)))
    pin = Part.makeCylinder(D["BRG_BORE"], D["PIN_L"], V(0, Y(D["ROOT_R1"]), D["BRG_Z"]), V(0, 1, 0))
    check(D["ROOT_R1"] - D["PIN_L"] > D["YOKE_R"] + 1.5, f"the pin's hole ends at r {D['ROOT_R1'] - D['PIN_L']:.1f}, "
          f"in front of the yoke's gap (r {D['YOKE_R'] + 1.5:.1f})")
    c = V(0, Y(lr0), D["ARM_Z"])
    loop = Part.makeCylinder(D["LOOP_OUT"], D["LOOP_LEN"], c, V(0, -1, 0)).cut(
        Part.makeCylinder(D["LOOP_IN"], D["LOOP_LEN"] + 2, c + V(0, 1, 0), V(0, -1, 0)))
    # the horn: a grooved sector about a lateral axis at the loop's front face, HORN_R below the arm line; the bundle's
    # centre line wraps it at HORN_R, so its floor is HORN_R - RB from the axis, its cheeks LIP higher
    hc = V(0, Y(lr1), D["ARM_Z"] - D["HORN_R"])
    floor_r, cheek_r = D["HORN_R"] - RB - 0.3, D["HORN_R"] - RB + D["LIP"]
    def sector(rad, x0, x1):
        disc = Part.makeCylinder(rad, x1 - x0, hc + V(x0, 0, 0), V(1, 0, 0))
        # keep the wedge from straight up (the loop's exit) forward and down through HORN_WRAP
        w = math.radians(D["HORN_WRAP"]); far = 3 * rad
        pts = [hc + V(x0 - 1, 0, 0), hc + V(x0 - 1, 0, far)]
        for k in range(0, 7):
            t = w * k / 6; pts.append(hc + V(x0 - 1, -far * math.sin(t), far * math.cos(t)))
        pts.append(hc + V(x0 - 1, 0, 0))
        wedge = Part.Face(Part.makePolygon(pts)).extrude(V(x1 - x0 + 2, 0, 0))
        return disc.common(wedge)
    g, ch = D["GROOVE"], D["CHEEK"]
    horn = sector(floor_r, -g, g).fuse([sector(cheek_r, -g - ch, -g), sector(cheek_r, g, g + ch)])
    back = box(-g - ch, g + ch, Y(lr1), Y(lr0), hc.z, D["ARM_Z"] - D["LOOP_IN"] - 0.01)    # loop -> horn
    back = back.cut(Part.makeCylinder(D["LOOP_IN"] + 0.5, D["LOOP_LEN"] + 2, c + V(0, 1, 0), V(0, -1, 0)))
    tipset = loop.fuse([horn, back]).removeSplitter()
    if SIDE < 0:
        frame, tipset = (x.mirror(V(0, 0, 0), V(1, 0, 0)) for x in (frame, tipset))
    arm = frame.fuse(tipset).removeSplitter()
    for n, s in (("bracket", bracket), ("yoke", yoke), ("arm", arm)):
        check(s.isValid() and len(s.Solids) == 1, f"{n}: one valid solid, {s.Volume:.0f} mm3")

    # ---- the bell at the roof exit: a trumpet above the felt, open forward ----
    ex = V(0, EXIT_Y, FELT_Z); zc = FELT_Z + D["BELL_TOP"]
    big = D["BELL_THROAT"] + D["HORN_R"] - RB                       # the lip torus' major radius
    tor = Part.makeTorus(big, D["HORN_R"] - RB, V(0, EXIT_Y, zc - (D["HORN_R"] - RB) * 0 ), V(0, 0, 1))
    void = Part.makeCylinder(big, D["HORN_R"] - RB, V(0, EXIT_Y, zc - (D["HORN_R"] - RB))).cut(tor)
    void = void.fuse([Part.makeCylinder(big, zc - (D["HORN_R"] - RB) - FELT_Z + 0.5, V(0, EXIT_Y, FELT_Z - 0.5)),
                      Part.makeCylinder(D["BELL_THROAT"], 30, V(0, EXIT_Y, zc - 1))])
    hw = math.radians(D["BELL_HEAD"]); far = 200
    fan = [V(0, EXIT_Y, 600)] + [V(far * math.sin(t), EXIT_Y - far * math.cos(t), 600)
                                for t in (-hw + 2 * hw * k / 12 for k in range(13))] + [V(0, EXIT_Y, 600)]
    fan = Part.Face(Part.makePolygon(fan)).extrude(V(0, 0, 200))
    void = void.common(fan).fuse(Part.makeCylinder(D["BELL_THROAT"], 40, V(0, EXIT_Y, FELT_Z - 1)))
    body = Part.makeCylinder(big + 3, zc + 4 - FELT_Z, V(0, EXIT_Y, FELT_Z)).common(fan).fuse(
        Part.makeCylinder(D["BELL_THROAT"] + 4, zc + 4 - FELT_Z, V(0, EXIT_Y, FELT_Z)))
    bell = body.cut(void).removeSplitter()
    check(bell.isValid() and len(bell.Solids) == 1, f"bell: one valid solid, {bell.Volume:.0f} mm3, "
          f"{2 * (big + 3):.0f} mm across, Z {bell.BoundBox.ZMin:.1f}-{bell.BoundBox.ZMax:.1f}")

    def pose(shape, swing, tilt):
        s = shape.copy()
        s.rotate(V(0, AXIS_Y, D["ARM_Z"]), V(1, 0, 0), tilt)
        s.rotate(V(0, AXIS_Y, 0), V(0, 0, 1), swing)
        return s

    # ---- the bundle's solved shapes (this tool), each with the arm posed as the study has it ----
    sh = json.load(open(SHAPES))["shapes"][CONFIG][str(SLOT - 1)]
    O = sh["anchor"]
    def walk():
        for i, w in enumerate([sh["parked"]] + [w for w in sh["walk"] if w.get("X")]):
            P = [V(p[0] - X0, p[1], p[2]) for p in (w["X"] if isinstance(w["X"][0], list) else
                                                   [w["X"][j:j + 3] for j in range(0, len(w["X"]), 3)])]
            t = w["tip"]; dt = V(t[0] - O[0], t[1] - O[1], t[2] - O[2])
            sw = math.degrees(math.atan2(dt.x, -dt.y)); ti = math.degrees(math.asin(-dt.z / dt.Length))
            k = min(range(len(P)), key=lambda j: (P[j] - V(t[0] - X0, t[1], t[2])).Length)
            a = P[k] - P[max(k - 2, 0)]; b = P[min(k + 2, len(P) - 1)] - P[k]
            turn = math.degrees(a.getAngle(b)) if a.Length and b.Length else 0.0
            yield i, sw, ti, turn, P             # the study's tilt and pose() both take + as tip down

    frame_hits, tip_contacts, worst, picks, swings = 0, 0, 1e9, {}, []
    for i, sw, ti, turn, P in walk():
        swings.append((sw, ti))
        wire = Part.makePolygon(P)
        F = pose(frame, sw, ti)
        d = F.distToShape(wire)[0] - RB
        worst = min(worst, d); frame_hits += d < 0
        tip_contacts += (pose(tipset, sw, ti).distToShape(wire)[0] - RB) < -0.05
        if i == 0: picks["parked"] = (sw, ti, turn, P)
        if i and abs(sw) < 6 and ("straight" not in picks or turn < picks["straight"][2]): picks["straight"] = (sw, ti, turn, P)
        if i and ("swung" not in picks or abs(sw) > abs(picks["swung"][0])): picks["swung"] = (sw, ti, turn, P)
        if i and ("turn" not in picks or turn > picks["turn"][2]): picks["turn"] = (sw, ti, turn, P)
        n = i + 1
    check(frame_hits == 0, f"the bundle clears the arm's frame (root, connector, side bar, web) in every position: "
          f"{frame_hits} of {n} touch, closest {worst:.2f} mm")
    log(f"info the bundle rides the loop or horn in {tip_contacts} of {n} positions (on purpose)")
    for k, (sw, ti, turn, P) in picks.items():
        log(f"info pose {k}: swing {sw:+.1f} deg, tip down {ti:.1f} deg, turn at the tip {turn:.0f} deg")

    # ---- the parts against each other, the felt ----
    tilt_at = tilt_of
    # the roller sits on the ramp at every swing: its lowest point on the ramp's top (within 0.05), never in it
    worst_in, worst_off = 0.0, 0.0
    for k in range(0, 2 * int(D["RAMP_SPAN"]) - 3):
        sw = -D["RAMP_SPAN"] + 2 + k; R = pose(roller, sw, tilt_at(sw))
        dv = R.distToShape(ring)[0]; vol = R.common(ring).Volume
        worst_in = max(worst_in, vol); worst_off = max(worst_off, dv)
    # the roller can't follow the ramp's two bends exactly (10 and 25 deg): there it rides up to TOL off the study's
    # ideal, which moves the tip by TOL x ARM_L / BRG_AT
    TOL = 0.25
    check(worst_in < 0.5 and worst_off < TOL, f"the roller rides the ramp at every swing to +-{D['RAMP_SPAN'] - 2:.0f}: "
          f"largest gap {worst_off:.3f} mm, largest overlap {worst_in:.3f} mm3 (at the bends; the tip within "
          f"{max(worst_off, 0.2) * D['ARM_L'] / D['BRG_AT']:.1f} mm of the study's)")
    slope = max(math.degrees(math.atan2(ramp_top(D["BRG_AT"], a) - ramp_top(D["BRG_AT"], a + 0.5),
                                        D["BRG_AT"] * math.radians(0.5))) for a in [x * 0.5 for x in range(0, 180)])
    log(f"info the ramp's steepest slope under the roller: {slope:.0f} deg (the climb back to the dock; the test print)")
    lo, hi = min(p[0] for p in swings), max(p[0] for p in swings)
    log(f"info this tool swings {lo:+.1f} to {hi:+.1f} deg; checked to 3 deg past each end")
    for sw in sorted({0, 10, 17.5, 25, round(lo - 3, 1), round(hi + 3, 1)} | {a for a in (45, 60, -45, -60) if lo - 3 <= a <= hi + 3}):
        t = tilt_at(sw); A = pose(arm, sw, t); Yk = pose(yoke, sw, 0)
        hits = {"bracket": A.common(bracket).Volume, "yoke": A.common(Yk).Volume, "yoke/bracket": Yk.common(bracket).Volume,
                "bell": A.common(bell).Volume}
        check(all(h < 0.5 for h in hits.values()), f"swing {sw:+5.1f}: tilt {t:4.1f}; overlaps "
              + ", ".join(f"{k} {v:.2f}" for k, v in hits.items()) + " mm3")
    zmax = max(s.BoundBox.ZMax for s in (bracket, yoke, pose(arm, 0, 0)))
    check(zmax <= FELT_Z, f"bracket, yoke and arm under the roof felt (top Z {zmax:.2f} <= {FELT_Z})")
    A0 = pose(arm, 0, 0)
    log(f"info the arm docked: Z {A0.BoundBox.ZMin:.1f}-{A0.BoundBox.ZMax:.1f}, Y {A0.BoundBox.YMin:.1f}-{A0.BoundBox.YMax:.1f}"
        f" (the horn reaches {AXIS_Y - A0.BoundBox.YMin:.0f} from the axis and {D['ARM_Z'] - A0.BoundBox.ZMin:.0f} under the arm line)")

    # ---- save: the parts in the printer's frame, the poses with their bundles ----
    doc = FreeCAD.newDocument("LoopArm")
    doc.License, doc.LicenseURL = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html"
    doc.CreatedBy = "dvystrcil"
    top = doc.addObject("App::DocumentObjectGroup", "Group"); top.Label = f"Loop arm, slot {SLOT} (concept 2, #312)"
    os.makedirs(OUT, exist_ok=True)
    def add(grp, label, s, colour=None):
        s = s.copy(); s.translate(V(X0, 0, 0))
        f = doc.addObject("Part::Feature", "Part"); f.Shape = s; f.Label = label; grp.addObject(f)
        if colour and FreeCAD.GuiUp: f.ViewObject.ShapeColor = colour
        return f
    fixed = doc.addObject("App::DocumentObjectGroup", "Fixed"); fixed.Label = "Fixed: bracket and bell"; top.addObject(fixed)
    add(fixed, "Bracket (bolts to the rear top 4040)", bracket)
    add(fixed, "Bell (the roof exit's free mouth, in the roof)", bell)
    def tube(P):
        segs = []
        for a, b in zip(P[:-1], P[1:]):
            if (b - a).Length > 1e-3: segs.append(Part.makeCylinder(RB, (b - a).Length, a, b - a))
        return Part.makeCompound(segs + [Part.makeSphere(RB, p) for p in P[1:-1]])
    names = {"parked": "docked (head parked)", "straight": "active, arm straight", "swung": "active, swung and dropped",
             "turn": "active, the sharpest turn at the loop"}
    for k in ("parked", "straight", "swung", "turn"):
        sw, ti, turn, P = picks[k]
        g = doc.addObject("App::DocumentObjectGroup", "Pose"); g.Label = f"Pose: {names[k]} (swing {sw:+.0f}, turn {turn:.0f})"
        top.addObject(g)
        add(g, f"Arm, {names[k]}", pose(arm, sw, ti)); add(g, f"Yoke, {names[k]}", pose(yoke, sw, 0))
        add(g, f"MR63ZZ roller (3 x 6 x 2.5), {names[k]}", pose(roller, sw, ti))
        add(g, f"Dowel pin 3 x 8, {names[k]}", pose(pin, sw, ti))
        add(g, f"Bundle, {names[k]} (solved shape, 9.2 mm)", tube(P))
    for n, s in (("bracket", bracket), ("yoke", yoke), ("arm", arm), ("bell", bell)):
        s = s.copy(); s.translate(V(X0, 0, 0)); s.exportStep(os.path.join(OUT, f"loop_arm_{n}.step"))
    doc.recompute(); fn = os.path.join(OUT, "loop_arm_concept.FCStd"); doc.saveAs(fn)
    log(f"saved {fn}")
    log("loop_arm_concept: " + ("OK" if not errs else f"FAILED ({len(errs)})"))


try: main()
except Exception: log("FAILED\n" + traceback.format_exc())
finally:
    _log.flush(); os._exit(0)
