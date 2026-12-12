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
#   - the CHAIN at the loop (owner 2026-12-07, in place of r2's fixed HORN, which hung 51 mm under the arm, where the
#     neighbours' dropped arms and bundles pass): 10 links, pitch 10, pinned to two ears on the loop's front face, the
#     bundle through them. Each joint stops at 14.4 deg (R 40), and bends one way only (down), so the chain lies
#     straight in line with the arm when docked and curls round the bundle when it turns down (up to 130 deg; the
#     study's largest turn at the tip is 127). R 40, not the bundle's R 30: two 0.4 mm music wires along the chain's
#     sides, anchored in the arm and pre-bent up, hold it straight on its stops when docked (owner 2026-12-08), and at
#     R 40 they stay near 55 % of their strength (R 30: 67 %). The links here are plain boxes: the printed link is next;
#   - the RAMP is smooth (a ruled loft through 0.5 deg sections, shaped to the roller's envelope; the first concept's
#     2 deg flat facets made stairs, owner 2026-12-07), and the arm ROLLS on it: an MR63ZZ (3 x 6 x 2.5) on a 3 x 8 dowel
#     pin along the arm, in a pocket under the root, in place of the first concept's rib (owner: "a small bearing so it
#     can roll up and down").
# The bracket, yoke and root (trunnions) are the first concept's.
#
# r5 (owner 2026-12-09, the U row, #312 comment-7575992918): the bundle comes up a plumb leg from its clock U (no guides:
# the weighted legs hang free, the wheel keeps their shape) and turns forward over the pivot onto a SADDLE, a 3 mm
# shell of the bracket (an open saddle: the bundle rests on it under its pull, so it costs capstan friction only). The
# pivot moves 20 forward to Y 448 (the arm's tail out from under the hump) and the arm 20 down to Z 650. The roof
# BELL is gone (the static legs drop from plain roof clamps). The foot is 10 thick on the 4040's face, Z 630-678.5, with
# open slots where this tool's leg and the next tool's static leg pass (never touching); its M5s sit 10+ from them.
#
# r6 (2026-12-10, toward printable parts; step 2 of the U-row plan): the ARM prints flat on its bottom (Z BAR_Z0 639):
# the root, connector and ears come down to the bar's bottom, and a pad fills under the loop. Over the ramp ring the root has
# a groove with a 45 deg roof, its walls splayed 2.3 at the bottom (tipped 10.3 deg, the root's lower part swings about
# 2 mm about the pivot). So the arm clears it swung and dropped, the ring's LEGS go under it (Z 626-634, were
# 635-642.5) and the ring runs solid down to them; the foot goes down to 626 with them; the two legs became one web the ring's width, solid behind the ring to the foot, and below Z 637.5 the bore is only the yoke screw's key way (3.2). The BRACKET stays one piece and
# prints on its back face (the face on the 4040): what overhangs there are its holes and slots (points and teardrops
# next). The overlaps are checked every 3 deg of swing. 'info print' scores each part's overhang (area facing down more
# than 45 deg, off the bed) for each of the six bed faces, on the mesh's facet normals (LESSONS.md, 2026-12-11).
#
#   - the drop comes SOONER, between 6 and 18 deg of swing (r2: 10 to 25): with the drop at 25 the chain of a tool
#     swinging past 19-24 deg met its docked neighbour's chain; the cost is a steeper ramp (44 deg, r2 37).
# The bundle has no music wire of its own (owner 2026-12-08: the wire was for a machine without dancers; the dancers
# stay), so the shapes are the study's without SWING_WIRE_D.
# Checked: every solved position of this tool (bowden_swing_arm.py "ramp 112 20 6 18", roofmouth feed): the bundle
# (9.2 mm) against the arm's frame (root, connector, bar, web) must be clear; against the loop and chain it is counted
# (the bundle rides them on purpose). The parts against each other and the felt, as the first concept.
# The chain in every position: no joint past its stop, and the turn at the tip all taken up inside the chain.
# NOT checked here: the bundle's shape with the chain in place (the study pins it at a point at the tip; past the chain
# it is drawn back to the solved path), the neighbours' arms and bundles (a scratch check, in #428), the sag of a docked
# chain.
import json, math, os, sys, traceback

REPO = os.environ.get("VT350_REPO", os.getcwd())
OUT = os.environ.get("LOOP_ARM_OUT", os.path.expanduser("~/Documents/VT350/parts/loop-arm-concept"))
LOG = os.path.join(REPO, "cad/data/logs/loop_arm_concept.log")
SHAPES = os.path.join(REPO, "cad/data/bowden_swing_arm_feed_urow_p448_shapes.json")
CONFIG = "ramp 112 20 6 18"
_log = open(LOG, "w")
def log(*a): _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()

SLOT_X = {1: -409.7, 2: -324.54, 3: -248.42, 4: -156.42, 5: -80.3}       # lrod.EXIT_X
SLOT = int(os.environ.get("LOOP_ARM_SLOT", "3"))
SIDE = int(os.environ.get("LOOP_ARM_SIDE", "0")) or (-1 if SLOT in (1, 2) else 1)  # LOOP_ARM_SIDE=+-1: the other side
                                        # 4-5 to -81; 3 +-73): swung that way, a bar on that side meets the bracket's foot
AXIS_Y, FACE_Y, FELT_Z = 448.0, 480.0, 679.0       # r5: the pivot 20 forward of r4 (owner 2026-12-09)
# r5, the U row (owner 2026-12-09): each tool's clock U hangs in the plane LEG_Y; its sliding leg comes up plumb at
# DX[slot] from the pivot and turns forward over the HUMP (bundle centre R HUMP_R about (HUMP_Y, HUMP_Z), 0 to
# HUMP_END deg) onto the SADDLE, a 3 mm shell of this bracket under it; the next tool's static leg passes the foot at
# NEXT_DX[slot] (the clock U row, #312 comment-7543378872). The bundle: PTFE 4 + cable 5.1 side by side, 9.1 across
# (X) and 5.1 deep (in the hump's plane).
LEG_Y, HUMP_Y, HUMP_Z, HUMP_R, HUMP_END, SADDLE_T = 474.0, 434.0, 633.0, 40.0, 106.7, 3.0
BW, BD = 9.1, 5.1
DX = {1: 2.9, 2: -3.1, 3: 0.0, 4: -5.8, 5: -2.7}
NEXT_DX = {1: 16.1, 2: 10.1, 3: 20.2, 4: 7.4, 5: None}
M5_AT = {1: (-20.0, 27.0), 2: (-20.0, 21.0), 3: (-20.0, 31.0), 4: (-20.0, 20.0), 5: (-20.0, 20.0)}   # 10+ from the slots
RB = 4.6                                                                   # the bundle's radius
D = dict(
    ARM_Z=650.0, ARM_T=8.0, ARM_L=112.0,
    ROOT_W=16.4, ROOT_R0=-5.0, ROOT_R1=16.0, TAIL_R=8.9,
    CHEEK_GAP=10.4, RELIEF=2.8,
    BRG_R=3.0, BRG_W=2.5, BRG_BORE=1.5, BRG_AT=10.5, BRG_Z=649.0,   # the roller: an MR63ZZ (3 x 6 x 2.5) on a 3 mm
    PIN_L=8.0,                                                  #   dowel pin along the arm, centre r 10.5, Z 669, so its
                                                                #   underside is the ramp's top (Z 666) when docked
    YOKE_R=5.0, YOKE_Z0=642.5, YOKE_Z1=655.0, PIN_R=2.5,
    RING_R0=8.0, RING_R1=13.0, RING_ZB=642.2, RING_TOP=646.0,
    RAMP_A0=8.0, RAMP_A1=20.0, RAMP_SPAN=95.0, TIP_DROP=20.0,
    # owner 2026-12-11: the docked top was "too pointed, it will never balance": the flat widened (A0 6 -> 8, A1 18 -> 20,
    # the same slope) and a shallow dimple at 0 for the roller to rest in, so other heads' vibration can't walk
    # it off to the side: DIMPLE_D deep at the roller, +-DIMPLE_W along the track (mm at r BRG_AT), cos^2 sides
    DIMPLE_D=0.2, DIMPLE_W=3.0,        # +-3: a narrower one met the drop's first bend (roller off the ramp 0.27, limit 0.3)
    FOOT_Y0=470.0, FOOT_Z0=626.0, FOOT_Z1=678.5, M5_CB=9.5, M5_CBD=5.0,
    PLATE_X=18.0, PLATE_Y0=435.0, PLATE_Z0=655.5, PLATE_Z1=658.8,
    LINK_X0=8.0, LINK_X1=13.0, LINK_Y0=448.5, LINK_Z0=626.0, LINK_Z1=634.0,     # r6: the legs under the arm's flat bottom
    M5_X=20.0, M5_Z=660.0, M5_D=5.5,
    # r6: the arm prints flat on the bar's bottom (Z BAR_Z0): root, connector, ears and a pad under the loop come down
    # to it; over the ramp ring the root has a groove with a 45 deg roof (walls to GROOVE_Z, peak over the ring), its
    # walls splayed 2.3 at the bottom: tipped 10.3 deg, the root's lower part swings ~2 mm about the pivot
    GROOVE_Z=646.6,
    # the loop arm
    BAR_L0=13.0, BAR_L1=21.0, BAR_Z0=639.0, BAR_Z1=645.0,     # the side bar: lateral (+X when straight), heights (r5: 3 under r4's, so the bundle coming down from the saddle passes over it)
    CONN_R0=14.5, CONN_R1=50.0, CONN_Z0=643.0, CONN_Z1=652.0,                                 # the connector root -> bar: starts clear of the ramp
                                                                #   ring, reaches the bar at r 50
    LOOP_IN=5.5, LOOP_OUT=7.5, LOOP_LEN=10.0,                   # the loop: bore 11, wall 2, along the arm
    CHAIN_R=40.0, PITCH=10.0, NLINK=int(os.environ.get("LOOP_ARM_NLINK", "11")), LINK_W=14.0, LINK_H=14.0, EAR=2.0,   # the chain: the bend limit its joints
                                                                #   stop at, link pitch, links, outside size, the ears
                                                                #   width, cheek thickness, cheek height over the floor
)
STEPS = 0.5                     # the ramp's sections, deg: a ruled loft through them, so its top is a smooth slope


def tilt_of(a):
    """the arm's tilt (deg, tip down) at swing a: the study's ramp (bowden_swing_arm.ramp_drop: the tip down
    TIP_DROP x 0..1, linear from RAMP_A0 to RAMP_A1)"""
    a = abs(a); f = 0.0 if a <= D["RAMP_A0"] else 1.0 if a >= D["RAMP_A1"] else (a - D["RAMP_A0"]) / (D["RAMP_A1"] - D["RAMP_A0"])
    t = math.degrees(math.asin(D["TIP_DROP"] * f / D["ARM_L"]))
    s_ = D["BRG_AT"] * math.radians(a)                               # along the track at the roller, mm
    if s_ < D["DIMPLE_W"]:                                           # the rest dimple: the roller sits lower, the tip a little down
        t += math.degrees(math.atan(D["DIMPLE_D"] * math.cos(math.pi / 2 * s_ / D["DIMPLE_W"]) ** 2 / D["BRG_AT"]))
    return t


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
    # r5 foot: on the 4040's face, 10 thick, Z FOOT_Z0..FOOT_Z1 (under the felt), wide enough for its two M5
    m5 = M5_AT[SLOT]; fx0, fx1 = min(m5) - 8.0, max(m5) + 8.0
    foot = box(fx0, fx1, D["FOOT_Y0"], FACE_Y, D["FOOT_Z0"], D["FOOT_Z1"])
    plate = box(-D["PLATE_X"], D["PLATE_X"], D["PLATE_Y0"], FACE_Y, D["PLATE_Z0"], D["PLATE_Z1"])
    # print fix (2026-12-11): the loft's flat ends at +-RAMP_SPAN faced the bed in the print pose (Orca supported them).
    # Past RAMP_A1 the tilt is constant, so is the ramp's top: the loft goes on round behind (every 5 deg) and closes
    secs = []; n = int(round(2 * D["RAMP_SPAN"] / STEPS))
    angs = [-D["RAMP_SPAN"] + k * STEPS for k in range(n + 1)] + [D["RAMP_SPAN"] + 5.0 * k for k in range(1, int((360 - 2 * D["RAMP_SPAN"]) / 5.0))]
    for a in angs:
        th = math.radians(a)
        P = lambda r, z: V(r * math.sin(th), AXIS_Y - r * math.cos(th), z)
        r0, r1 = D["RING_R0"], D["RING_R1"]
        secs.append(Part.makePolygon([P(r0, D["RING_ZB"]), P(r1, D["RING_ZB"]), P(r1, ramp_env(r1, a)),
                                      P(r0, ramp_env(r0, a)), P(r0, D["RING_ZB"])]))
    ring = Part.makeLoft(secs, True, True, True)
    # r6: the ring solid from the web's bottom up (the web runs under the arm's flat bottom); under the yoke its bore is
    # only the yoke screw's head and key (M3 SHCS head 5.5): a 16 mm bore lies flat in the print pose and overhangs
    LOW_BORE = 3.2
    ring = ring.fuse(Part.makeCylinder(D["RING_R1"], D["RING_ZB"] - D["LINK_Z0"] + 0.01, V(0, AXIS_Y, D["LINK_Z0"])).cut(
        [Part.makeCylinder(LOW_BORE, 50, V(0, AXIS_Y, D["LINK_Z0"] - 1)),
         Part.makeCylinder(D["RING_R0"], 50, V(0, AXIS_Y, D["BAR_Z0"] - 1.5))]))   # the full bore where the arm's cheeks swing
    ring = ring.removeSplitter()
    # r6: one web from the ring to the foot, the ring's full width (two legs left the ring's back hanging in its print pose)
    links = [box(-D["LINK_X1"], D["LINK_X1"], D["LINK_Y0"], D["FOOT_Y0"] + 0.01, D["LINK_Z0"], D["LINK_Z1"])]
    # and solid behind the ring up to its base (|X| <= 9, from behind the full bore to the foot): its back faces the bed's
    # way in the print pose; nothing of the arm reaches there (inside r 16.8 the arm is grooved, its connector starts at
    # r 14.5 and swung reaches |X| > 9 behind the axis)
    # owner 2026-12-11: no reason for a step at the sides: the ring's full width (was |X| <= 9; the swing checks judge it)
    links.append(box(-D["LINK_X1"], D["LINK_X1"], AXIS_Y + D["RING_R0"], D["FOOT_Y0"] + 0.01, D["LINK_Z1"] - 0.01, D["RING_ZB"]))
    # the saddle: a SADDLE_T shell under the hump, and solid from its surface down to the plate where it is over it
    dx = DX[SLOT]
    def yz_ring(r0, r1, a0, a1, x0, x1, nn=60):
        po = [V(0, HUMP_Y + r1 * math.cos(math.radians(a0 + (a1 - a0) * i / nn)), HUMP_Z + r1 * math.sin(math.radians(a0 + (a1 - a0) * i / nn))) for i in range(nn + 1)]
        pi = [V(0, HUMP_Y + r0 * math.cos(math.radians(a1 - (a1 - a0) * i / nn)), HUMP_Z + r0 * math.sin(math.radians(a1 - (a1 - a0) * i / nn))) for i in range(nn + 1)]
        f = Part.Face(Part.makePolygon(po + pi + [po[0]])); f.translate(V(x0, 0, 0)); return f.extrude(V(x1 - x0, 0, 0))
    rs = HUMP_R - BD / 2                                           # the saddle's surface: the bundle's inner face
    lip = 1.5                                                      # low lips either side keep the bundle on it
    shell = yz_ring(rs - SADDLE_T, rs, 0.0, HUMP_END, dx - BW / 2 - 0.5 - lip, dx + BW / 2 + 0.5 + lip)
    fill = yz_ring(0.0, rs, 0.0, HUMP_END, dx - BW / 2 - 0.5 - lip, dx + BW / 2 + 0.5 + lip).common(
        box(-60, 60, 380, FACE_Y, D["PLATE_Z0"], 700))
    lips = yz_ring(rs, rs + 2.0, 0.0, HUMP_END, dx - BW / 2 - 0.5 - lip, dx - BW / 2 - 0.5).fuse(
        yz_ring(rs, rs + 2.0, 0.0, HUMP_END, dx + BW / 2 + 0.5, dx + BW / 2 + 0.5 + lip))
    saddle = shell.fuse([fill, lips])
    bracket = foot.fuse([plate, ring, saddle] + links).removeSplitter()
    # keep-outs: the hump's bundle (+0.5) and the legs through the foot (open to the front: the legs hang plumb,
    # they never bear on it); the next tool's static leg runs the foot's full height
    bundle_ko = yz_ring(rs, HUMP_R + BD / 2 + 0.5, -5.0, HUMP_END + 3, dx - BW / 2 - 0.5, dx + BW / 2 + 0.5)
    slots = [box(dx - BW / 2 - 0.5, dx + BW / 2 + 0.5, D["FOOT_Y0"] - 0.01, LEG_Y + BD / 2 + 0.5, 600, HUMP_Z)]
    # print fix (2026-12-11): the pocket's front (the web's back face) is its ceiling when the bracket prints on its back
    # face, 10 mm across: a 45 deg gable into the web instead
    hw = BW / 2 + 0.5
    slots.append(Part.Face(Part.makePolygon([V(dx - hw, D["FOOT_Y0"], 600), V(dx + hw, D["FOOT_Y0"], 600), V(dx, D["FOOT_Y0"] - hw, 600),
                                              V(dx - hw, D["FOOT_Y0"], 600)])).extrude(V(0, 0, HUMP_Z - 600)))
    if NEXT_DX[SLOT] is not None:
        nx = NEXT_DX[SLOT]
        slots.append(box(nx - BW / 2 - 0.5, nx + BW / 2 + 0.5, D["FOOT_Y0"] - 0.01, LEG_Y + BD / 2 + 0.5, 600, 700))
    # M5 to the 4040's lower front slot (Z 660), counterbored from the front; the yoke's M3 from below into a
    # heat-set insert (M3 x 5.7, bore 4.0) in the saddle's fill, so no screw head is under the bundle
    holes = []
    for x in m5:
        holes.append(Part.makeCylinder(D["M5_D"] / 2, 20, V(x, D["FOOT_Y0"] - 5, D["M5_Z"]), V(0, 1, 0)))
        holes.append(Part.makeCylinder(D["M5_CB"] / 2, D["M5_CBD"] + 5, V(x, D["FOOT_Y0"] - 5, D["M5_Z"]), V(0, 1, 0)))
    holes.append(Part.makeCylinder(1.7, D["PLATE_Z0"] - D["YOKE_Z0"] + 2, V(0, AXIS_Y, D["YOKE_Z0"] - 1), V(0, 0, 1)))
    holes.append(Part.makeCylinder(LOW_BORE, D["RING_ZB"] - D["LINK_Z0"] + 2, V(0, AXIS_Y, D["LINK_Z0"] - 1), V(0, 0, 1)))   # the key's way in
    holes.append(Part.makeCylinder(2.0, 6.5, V(0, AXIS_Y, D["PLATE_Z0"] - 0.5), V(0, 0, 1)))
    # print fix (2026-12-11): the ring's 16 mm bore lies flat when the bracket prints on its back face (up = -Y). The
    # print profile's shallow point (owner #364/#367: tip APEX over the circle, flanks tangent, no flat), up the whole bore
    # (its loft part too, which the print script's bore finder can't see) and out through the ramp's top, so no layer of
    # it starts in mid-air (owner 2026-12-11: r6's 50 deg point stopped 1 mm short; "too pointed", "starts in mid air").
    # The notch it leaves in the ramp's top is inside r RING_R0 + APEX, the roller rides from r BRG_AT - BRG_W / 2
    APEX = json.load(open(os.path.join(REPO, "cad/data/print-profile.json")))["teardrop"]["apex"]
    r8 = D["RING_R0"]; h_ = r8 + APEX; t_ = math.acos(r8 / h_); xt_, zt_ = r8 * math.sin(t_), r8 * math.cos(t_)
    ztop = max(ramp_env(r8, a_) for a_ in range(0, int(D["RAMP_SPAN"]) + 1, 3)) + 2.0
    wedge = Part.Face(Part.makePolygon([V(x_, AXIS_Y - y_, D["BAR_Z0"] - 1.5) for x_, y_ in
        ((-xt_, zt_ - 0.3), (xt_, zt_ - 0.3), (xt_, zt_), (0.0, h_), (-xt_, zt_), (-xt_, zt_ - 0.3))]))
    holes.append(wedge.extrude(V(0, 0, ztop - (D["BAR_Z0"] - 1.5))))
    check(h_ < D["BRG_AT"] - D["BRG_W"] / 2, f"the ring bore's print point: tip {APEX} over the bore (r {h_:.1f}), out through "
          f"the ramp's top (to Z {ztop:.1f}); the roller rides from r {D['BRG_AT'] - D['BRG_W'] / 2:.2f}")
    bracket = bracket.cut(slots + [bundle_ko] + holes).removeSplitter()
    # print support, designed in (owner 2026-12-11: "add your own support ... a one layer gap between the support part ...
    # and the actual part"): printed on its back face, the saddle's lower arc (theta 0-48 deg, where the bundle bends off
    # its plumb leg) faces the bed over the bundle's channel. Three ribs, 1.2 thick, stand on the bed, pass through slits in
    # the foot (0.2 clear all round) and stop one layer (0.2) under the arc; they slide out of the back face after printing
    SUP_GAP, RIB_T, RIB_DX, SUP_A1 = 0.2, 1.2, (-3.0, 0.0, 3.0), 48.0
    arc = [(HUMP_Y + rs * math.cos(math.radians(a_)) + SUP_GAP, HUMP_Z + rs * math.sin(math.radians(a_)))
           for a_ in [SUP_A1 * i / 48 for i in range(49)]]
    rib_yz = arc + [(FACE_Y, arc[-1][1]), (FACE_Y, arc[0][1]), arc[0]]
    sup, slits = [], []
    for rx in RIB_DX:
        f = Part.Face(Part.makePolygon([V(dx + rx - RIB_T / 2, y_, z_) for y_, z_ in rib_yz])); sup.append(f.extrude(V(RIB_T, 0, 0)))
        slits.append(box(dx + rx - RIB_T / 2 - SUP_GAP, dx + rx + RIB_T / 2 + SUP_GAP, 400.0, FACE_Y + 1,
                         arc[0][1] - SUP_GAP, arc[-1][1] + SUP_GAP).cut(
            Part.Face(Part.makePolygon([V(dx + rx - 2, y_ - SUP_GAP, z_) for y_, z_ in arc] + [V(dx + rx - 2, 400, arc[-1][1] + 1), V(dx + rx - 2, 400, arc[0][1] - 1), V(dx + rx - 2, arc[0][0] - SUP_GAP, arc[0][1])])).extrude(V(4, 0, 0))))
    bracket = bracket.cut(slits).removeSplitter()
    bracket_sup = Part.makeCompound(sup)
    # the gap that counts is along the print's up (-Y here): lifted 0.19 toward the arc, the ribs still don't touch it
    lifted = [r_.translated(V(0, -(SUP_GAP - 0.01), 0)) for r_ in sup]
    gs = min(bracket.distToShape(r_)[0] for r_ in sup); gl = min(bracket.distToShape(r_)[0] for r_ in lifted)
    check(gl > 1e-4, f"the bracket's print support: {len(sup)} ribs, one layer ({SUP_GAP}) under the arc along the print's up "
          f"({gs:.2f} square to it)")
    sad_top = rs * math.sin(math.radians(90)) + HUMP_Z
    check(bracket.BoundBox.ZMax <= FELT_Z, f"bracket under the felt: top Z {bracket.BoundBox.ZMax:.2f} (saddle surface top "
          f"{sad_top:.2f}, the bundle's top {HUMP_Z + HUMP_R + BD / 2:.2f})")
    ins = 6.5 - 0.5 + D["PLATE_Z0"]
    surf_at_axis = HUMP_Z + math.sqrt(rs * rs - (AXIS_Y - HUMP_Y) ** 2)
    check(surf_at_axis - ins >= 2.0, f"the M3 insert ends {surf_at_axis - ins:.1f} under the saddle's surface over the axis")
    bundle_shape = yz_ring(HUMP_R - BD / 2, HUMP_R + BD / 2, 0.0, HUMP_END, dx - BW / 2, dx + BW / 2).fuse(
        box(dx - BW / 2, dx + BW / 2, LEG_Y - BD / 2, LEG_Y + BD / 2, 560, HUMP_Z + 0.01))
    legs = [bundle_shape]                                          # drawn: the hump and its leg; [1] the next static leg
    if NEXT_DX[SLOT] is not None:
        nx = NEXT_DX[SLOT]; legs.append(box(nx - BW / 2, nx + BW / 2, LEG_Y - BD / 2, LEG_Y + BD / 2, 560, FELT_Z))
    own_leg = box(dx - BW / 2, dx + BW / 2, LEG_Y - BD / 2, LEG_Y + BD / 2, 560, HUMP_Z - 3.0)
    gl = min(bracket.distToShape(l)[0] for l in [own_leg] + legs[1:])
    check(gl >= 0.4, f"the legs (this tool's below the hump, the next tool's static) clear the bracket by {gl:.2f}")
    inside = bracket.common(bundle_shape).Volume
    check(inside < 0.5, f"the hump rests on the saddle, not in it: overlap {inside:.2f} mm3")
    yoke = Part.makeCylinder(D["YOKE_R"], D["YOKE_Z1"] - D["YOKE_Z0"], V(0, AXIS_Y, D["YOKE_Z0"]))
    pins = [Part.makeCylinder(D["PIN_R"], D["ROOT_W"] / 2 - 0.2 - D["YOKE_R"] + 1, V(s * (D["YOKE_R"] - 1), AXIS_Y, D["ARM_Z"]),
                              V(s, 0, 0)) for s in (-1, 1)]
    yoke = yoke.fuse(pins).cut(Part.makeCylinder(1.7, 30, V(0, AXIS_Y, D["YOKE_Z0"] - 1))).removeSplitter()
    # print fix (2026-12-11): the pins stood out sideways at mid-height (supported in print); the yoke prints as two halves
    # split at the pins' axis, each on its cut face, the M3 axle through both (the arm's cheeks turn them together)
    yoke_lo = yoke.common(box(-20, 20, AXIS_Y - 20, AXIS_Y + 20, 600, D["ARM_Z"])).removeSplitter()
    yoke_hi = yoke.common(box(-20, 20, AXIS_Y - 20, AXIS_Y + 20, D["ARM_Z"], 700)).removeSplitter()

    # ---- the arm, built level and pointing forward ----
    z0, z1 = D["ARM_Z"] - D["ARM_T"] / 2, D["ARM_Z"] + D["ARM_T"] / 2
    zb = D["BAR_Z0"]                                               # r6: the print bed
    root = box(-D["ROOT_W"] / 2, D["ROOT_W"] / 2, Y(D["ROOT_R1"]), Y(D["ROOT_R0"]), zb, z1)
    root = root.common(Part.makeCylinder(D["TAIL_R"], 80, V(0, AXIS_Y, zb - 1)).fuse(box(-50, 50, AXIS_Y - 50, AXIS_Y, zb - 1, 700)))
    # print fix (2026-12-11, owner: "too thin"): the gap ended at r YOKE_R + 1.5 = 6.5, short of the groove's inner wall
    # (r RING_R0 - 0.5 = 7.5 at its top): a curved plate up to 1 mm thick, pointed at its foot, hung between the cheeks.
    # The gap now runs to the groove's inner wall at its top, so the cheeks' bridge starts on the groove's 55 deg roof
    GAP_R = max(D["YOKE_R"] + 1.5, D["RING_R0"] - 0.5)
    gap = box(-D["CHEEK_GAP"] / 2, D["CHEEK_GAP"] / 2, Y(GAP_R), Y(D["ROOT_R0"]) + 1, zb - 1, z1 + 1)
    slot = box(-D["ROOT_W"], D["ROOT_W"], AXIS_Y - D["PIN_R"] - 0.1, AXIS_Y + D["PIN_R"] + 0.1, D["ARM_Z"] - 0.1, z1 + 1)
    slot = slot.fuse(Part.makeCylinder(D["PIN_R"] + 0.1, 2 * D["ROOT_W"], V(-D["ROOT_W"], AXIS_Y, D["ARM_Z"]), V(1, 0, 0)))
    # print fix (2026-12-11): r5's relief ring (r 7.5-14.5, up to Z z0 + RELIEF) left a flat ceiling over the groove: gone;
    # the roof is 55 deg (Orca's check supports a 45 deg slope: its threshold is 45, inclusive)
    gi, go = D["RING_R0"] - 0.5, D["RING_R1"] + 1.5; gm = (gi + go) / 2; gz = D["GROOVE_Z"]; ROOF = math.tan(math.radians(55))
    gprof = Part.Face(Part.makePolygon([V(r_, AXIS_Y, z_) for r_, z_ in ((gi - 2.3, zb - 1), (go + 2.3, zb - 1), (go, gz), (gm, gz + ROOF * (go - gi) / 2),
                                                                  (gi, gz), (gi - 2.3, zb - 1))]))
    relief = gprof.revolve(V(0, AXIS_Y, 0), V(0, 0, 1), 360)
    # the roller's pocket (open below) and its pin's hole, blind from the root's front face
    bc = D["BRG_AT"]
    pocket = box(-D["BRG_R"] - 0.5, D["BRG_R"] + 0.5, Y(bc + D["BRG_W"] / 2 + 0.4), Y(bc - D["BRG_W"] / 2 - 0.4),
                 zb - 1, z1 + 1)          # print fix (2026-12-11): open through the top (its flat roof was a 7 mm bridge)
    pinhole = Part.makeCylinder(D["BRG_BORE"], D["PIN_L"] + 0.5, V(0, Y(D["ROOT_R1"]) - 0.01, D["BRG_Z"]), V(0, 1, 0))
    relief = relief.fuse([pocket, pinhole])
    L, tip_r = D["ARM_L"], D["ARM_L"]
    lr0, lr1 = tip_r - D["LOOP_LEN"] / 2, tip_r + D["LOOP_LEN"] / 2
    # the connector: a diagonal strut from the root out to the bar, narrow near the axis so the arm swung to +-81 deg
    # (the study's largest swing) clears the bracket's foot
    pl = [(-2.0, D["CONN_R0"]), (D["ROOT_W"] / 2, D["CONN_R0"]), (D["BAR_L1"], D["CONN_R1"]),
          (D["BAR_L1"], D["CONN_R1"] + 6), (D["BAR_L0"], D["CONN_R1"] + 6), (-2.0, D["CONN_R0"] + 6)]
    # r5: the connector runs higher than the (lowered) bar, over the bracket's links, so it joins the root and the bar
    conn = Part.Face(Part.makePolygon([V(l, Y(r), zb) for l, r in pl + pl[:1]])).extrude(
        V(0, 0, D["CONN_Z1"] - zb))
    bar = box(D["BAR_L0"], D["BAR_L1"], Y(lr0), Y(D["CONN_R1"] + 3), D["BAR_Z0"], D["BAR_Z1"])
    web = box(D["LOOP_OUT"] - 0.5, D["BAR_L1"], Y(lr1), Y(lr0) + 0.01, D["BAR_Z0"], D["BAR_Z1"])
    frame = root.fuse([conn, bar, web]).cut([gap, slot, relief]).removeSplitter()
    roller = Part.makeCylinder(D["BRG_R"], D["BRG_W"], V(0, Y(bc - D["BRG_W"] / 2), D["BRG_Z"]), V(0, -1, 0)).cut(
        Part.makeCylinder(D["BRG_BORE"], D["BRG_W"] + 2, V(0, Y(bc - D["BRG_W"] / 2) + 1, D["BRG_Z"]), V(0, -1, 0)))
    pin = Part.makeCylinder(D["BRG_BORE"], D["PIN_L"], V(0, Y(D["ROOT_R1"]), D["BRG_Z"]), V(0, 1, 0))
    check(D["ROOT_R1"] - D["PIN_L"] > GAP_R, f"the pin's hole ends at r {D['ROOT_R1'] - D['PIN_L']:.1f}, "
          f"in front of the yoke's gap (r {GAP_R:.1f})")
    c = V(0, Y(lr0), D["ARM_Z"])
    loop = Part.makeCylinder(D["LOOP_OUT"], D["LOOP_LEN"], c, V(0, -1, 0)).cut(
        Part.makeCylinder(D["LOOP_IN"], D["LOOP_LEN"] + 2, c + V(0, 1, 0), V(0, -1, 0)))
    # the ears the chain's first link pins to: either side of the loop, at its front face
    ew = D["LINK_W"] / 2
    ears = [box(sx * ew if sx > 0 else -ew - D["EAR"], ew + D["EAR"] if sx > 0 else -ew, Y(lr1 + 6), Y(lr1 - 3),
                zb, D["ARM_Z"] + 6) for sx in (1, -1)]
    # print fix (2026-12-11, owner: "why can't you fill this part in"): the loop's round top filled square, out to the
    # ears' outer faces and up to the loop's top, so the loop, ears and floor are one block
    pad = box(-ew - D["EAR"], ew + D["EAR"], Y(lr1), Y(lr0), zb, D["ARM_Z"] + D["LOOP_OUT"]).cut(
        Part.makeCylinder(D["LOOP_IN"], D["LOOP_LEN"] + 2, c + V(0, 1, 0), V(0, -1, 0)))
    # print fix (2026-12-11, owner: the two ears "could be made one piece so they are less fragile"): a floor joins them
    # under the first link, which is pinned in line with the arm and never swings (the chain bends from its 2nd joint)
    EAR_FLOOR_Z1 = D["ARM_Z"] - D["LINK_H"] / 2 - 0.5
    floor_ = box(-ew - D["EAR"], ew + D["EAR"], Y(lr1 + 6), Y(lr1) + 0.5, zb, EAR_FLOOR_Z1)
    tipset = loop.fuse(ears + [pad, floor_]).removeSplitter()
    # the loop bore's print point: the print script's teardrop.py (the profile's shallow point; r6's 55 deg point and
    # its ridge over the loop were "too pointed", owner 2026-12-11)
    if SIDE < 0:
        frame, tipset = (x.mirror(V(0, 0, 0), V(1, 0, 0)) for x in (frame, tipset))
    arm = frame.fuse(tipset).removeSplitter()
    for n, s in (("bracket", bracket), ("yoke", yoke), ("arm", arm)):
        check(s.isValid() and len(s.Solids) == 1, f"{n}: one valid solid, {s.Volume:.0f} mm3"
              + ("" if len(s.Solids) == 1 else " (solids: " + ", ".join(f"{x.Volume:.1f} at {x.BoundBox.Center}" for x in s.Solids) + ")"))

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
        if d < 0:
            pt = F.distToShape(wire)[1][0][0]
            log(f"info   the bundle meets the frame at swing {sw:+.1f}, tilt {ti:.1f}: {d:.2f} at X {pt.x + X0:.1f} Y {pt.y:.1f} Z {pt.z:.1f}")
        tip_contacts += (pose(tipset, sw, ti).distToShape(wire)[0] - RB) < -0.05
        if i == 0: picks["parked"] = (sw, ti, turn, P)
        if i and abs(sw) < 6 and ("straight" not in picks or turn < picks["straight"][2]): picks["straight"] = (sw, ti, turn, P)
        if i and ("swung" not in picks or abs(sw) > abs(picks["swung"][0])): picks["swung"] = (sw, ti, turn, P)
        if i and ("turn" not in picks or turn > picks["turn"][2]): picks["turn"] = (sw, ti, turn, P)
        n = i + 1
    check(frame_hits == 0, f"the bundle clears the arm's frame (root, connector, side bar, web) in every position: "
          f"{frame_hits} of {n} touch, closest {worst:.2f} mm")
    log(f"info the bundle rides the loop in {tip_contacts} of {n} positions (on purpose)")
    for k, (sw, ti, turn, P) in picks.items():
        log(f"info pose {k}: swing {sw:+.1f} deg, tip down {ti:.1f} deg, turn at the tip {turn:.0f} deg")

    # ---- the chain: in line with the arm at the loop's front face, turning (down, in the arm's vertical plane) at most
    # STOP a joint toward where the bundle heads 80 mm past the loop; the bundle runs through it, then back to its path
    STOP = math.degrees(2 * math.asin(D["PITCH"] / (2 * D["CHAIN_R"])))
    def link_shape(a, b, lat):
        d = b - a; d.normalize(); l = lat - d * lat.dot(d); l.normalize(); u = d.cross(l)
        W, H, PT = D["LINK_W"], D["LINK_H"], D["PITCH"]
        s_ = Part.makeBox(PT + 3, W, H).cut(Part.makeBox(PT + 5, W - 3, H - 3, V(-1, 1.5, 1.5)))
        for px in (1.5, PT + 1.5):
            s_ = s_.fuse(Part.makeCylinder(1.5, W + 2, V(px, -1, H / 2), V(0, 1, 0)))
        m = FreeCAD.Matrix(d.x, l.x, u.x, 0, d.y, l.y, u.y, 0, d.z, l.z, u.z, 0, 0, 0, 0, 1)
        s_ = s_.transformGeometry(m); s_.translate(a - d * 1.5 - l * (W / 2) - u * (H / 2)); return s_
    def chain(P, sw, ti):
        F = pose(Part.Vertex(V(0, Y(lr1), D["ARM_Z"])), sw, ti).Point
        d0 = pose(Part.Vertex(V(0, Y(lr1 + 1), D["ARM_Z"])), sw, ti).Point - F; d0.normalize()
        lat = V(math.cos(math.radians(sw)), math.sin(math.radians(sw)), 0)
        k = min(range(len(P) - 1), key=lambda j: (P[j] - F).Length)
        acc, j = 0.0, k
        while j < len(P) - 1 and acc < 80: acc += (P[j + 1] - P[j]).Length; j += 1
        tgt = P[j] - F; tgt.normalize(); ax = d0.cross(tgt)
        pts, d, bends, left = [F], V(d0), [], math.degrees(d0.getAngle(tgt))
        for i in range(D["NLINK"]):
            if i:
                st = min(STOP, left) if left > 0.5 and ax.Length > 1e-9 else 0.0
                if st: d = FreeCAD.Rotation(ax, st).multVec(d); left -= st
                bends.append(st)
            pts.append(pts[-1] + d * D["PITCH"])
        m = min(range(j, len(P)), key=lambda q: (P[q] - pts[-1]).Length); m = min(len(P) - 1, m + 3)
        return pts, bends, max(left, 0.0), P[:k + 1] + pts + P[m:], lat
    # the ears' floor stays clear of the first link (fixed in line) and the second at its stop
    F0 = V(0, Y(lr1), D["ARM_Z"]); F1 = V(0, Y(lr1 + D["PITCH"]), D["ARM_Z"]); sr = math.radians(STOP)
    L0 = link_shape(F0, F1, V(1, 0, 0)); L1 = link_shape(F1, F1 + V(0, -math.cos(sr), -math.sin(sr)) * D["PITCH"], V(1, 0, 0))
    fl_gap = min(floor_.distToShape(L_)[0] for L_ in (L0, L1))
    check(fl_gap >= 0.3, f"the ears' floor (to Z {EAR_FLOOR_Z1:.1f}) clears the first two links by {fl_gap:.2f}")
    most, unfit = 0.0, 0
    for i, sw, ti, turn, P in walk():
        pts, bends, left, _, _ = chain(P, sw, ti)
        most = max(most, max(bends)); unfit += left > 0.5
    check(most <= STOP + 1e-6 and unfit == 0, f"the chain in every position: no joint past its stop ({most:.1f} of "
          f"{STOP:.1f} deg, R {D['CHAIN_R']:.0f}), the turn at the tip inside the chain in all but {unfit}")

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
    TOL = 0.3                       # r3: 0.255 at the 6/18 ramp's sharper bends (r2, 10/25: 0.18)
    check(worst_in < 0.5 and worst_off < TOL, f"the roller rides the ramp at every swing to +-{D['RAMP_SPAN'] - 2:.0f}: "
          f"largest gap {worst_off:.3f} mm, largest overlap {worst_in:.3f} mm3 (at the bends; the tip within "
          f"{max(worst_off, 0.2) * D['ARM_L'] / D['BRG_AT']:.1f} mm of the study's)")
    slope = max(math.degrees(math.atan2(ramp_top(D["BRG_AT"], a) - ramp_top(D["BRG_AT"], a + 0.5),
                                        D["BRG_AT"] * math.radians(0.5))) for a in [x * 0.5 for x in range(0, 180)])
    log(f"info the ramp's steepest slope under the roller: {slope:.0f} deg (the climb back to the dock; the test print)")
    lo, hi = min(p[0] for p in swings), max(p[0] for p in swings)
    log(f"info this tool swings {lo:+.1f} to {hi:+.1f} deg; checked to 3 deg past each end")
    # r6: every 3 deg (the arm now reaches down to the bar's bottom over the ramp's legs and tab)
    sws = sorted({0, 10, 17.5, 25, round(lo - 3, 1), round(hi + 3, 1)} | {float(a) for a in range(int(lo) - 3, int(hi) + 4, 3)})
    for sw in sws:
        t = tilt_at(sw); A = pose(arm, sw, t); Yk = pose(yoke, sw, 0)
        hits = {"bracket": A.common(bracket).Volume, "yoke": A.common(Yk).Volume, "yoke/bracket": Yk.common(bracket).Volume}
        check(all(h < 0.5 for h in hits.values()), f"swing {sw:+5.1f}: tilt {t:4.1f}; overlaps "
              + ", ".join(f"{k} {v:.2f}" for k, v in hits.items()) + " mm3")
    # r6: the overhang each part leaves in its print pose (faces steeper than 45 deg down, off the bed)
    def overhang(sh_, up):
        import MeshPart       # the mesh's facets point outward on every part (a face's triangles don't after a mirror)
        m_ = MeshPart.meshFromShape(Shape=sh_, LinearDeflection=0.1, AngularDeflection=0.3)
        bed = min(V(p_.x, p_.y, p_.z).dot(up) for p_ in m_.Points); A = 0.0
        for f_ in m_.Facets:
            if V(*f_.Normal).dot(up) < -0.72 and min(V(*p_).dot(up) for p_ in f_.Points) - bed > 0.05: A += f_.Area
        return A
    UPS = {"+X": V(1, 0, 0), "-X": V(-1, 0, 0), "+Y": V(0, 1, 0), "-Y": V(0, -1, 0), "+Z": V(0, 0, 1), "-Z": V(0, 0, -1)}
    for n_, s_, want in (("bracket", bracket, "-Y"), ("yoke", yoke, "+Z"), ("arm", arm, "+Z")):
        log(f"info print {n_}: overhang by bed face (up): " + ", ".join(f"{k} {overhang(s_, u):.0f}" for k, u in UPS.items())
            + (f"; chosen up {want}" if want else ""))
    zmax = max(s.BoundBox.ZMax for s in (bracket, yoke, pose(arm, 0, 0)))
    check(zmax <= FELT_Z, f"bracket, yoke and arm under the roof felt (top Z {zmax:.2f} <= {FELT_Z})")
    A0 = pose(arm, 0, 0)
    pts0, _, _, _, lat0 = chain(picks["parked"][3], 0, 0)
    CH0 = Part.makeCompound([link_shape(a, b, lat0) for a, b in zip(pts0[:-1], pts0[1:])])
    log(f"info the arm docked: Z {A0.BoundBox.ZMin:.1f}-{A0.BoundBox.ZMax:.1f}, Y {A0.BoundBox.YMin:.1f}-{A0.BoundBox.YMax:.1f}"
        f" (the loop reaches {AXIS_Y - A0.BoundBox.YMin:.0f} from the axis; the docked chain to {CH0.BoundBox.YMin:.0f}, "
        f"Z {CH0.BoundBox.ZMin:.1f}-{CH0.BoundBox.ZMax:.1f}, nothing under Z {min(A0.BoundBox.ZMin, CH0.BoundBox.ZMin):.1f})")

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
    fixed = doc.addObject("App::DocumentObjectGroup", "Fixed"); fixed.Label = "Fixed: bracket (with the saddle)"; top.addObject(fixed)
    add(fixed, "Bracket (bolts to the rear top 4040; prints on its back face)", bracket)
    add(fixed, "Bundle: the hump on the saddle and its sliding leg (9.1 x 5.1)", bundle_shape)
    if len(legs) > 1: add(fixed, "Bundle: the next tool's static leg, passing the foot", legs[1])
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
        pts, bends, left, Pn, lat = chain(P, sw, ti)
        for n_, (a, b) in enumerate(zip(pts[:-1], pts[1:]), 1):
            add(g, f"Chain link {n_}, {names[k]}", link_shape(a, b, lat))
        add(g, f"Bundle, {names[k]} (solved shape, 9.2 mm; through the chain)", tube(Pn))
    for n, s in (("bracket", bracket), ("bracket_support", bracket_sup), ("yoke", yoke), ("yoke_lo", yoke_lo), ("yoke_hi", yoke_hi), ("arm", arm)):
        s = s.copy(); s.translate(V(X0, 0, 0)); s.exportStep(os.path.join(OUT, f"loop_arm_{n}.step"))
    doc.recompute(); fn = os.path.join(OUT, "loop_arm_concept.FCStd"); doc.saveAs(fn)
    log(f"saved {fn}")
    log("loop_arm_concept: " + ("OK" if not errs else f"FAILED ({len(errs)})"))


try: main()
except Exception: log("FAILED\n" + traceback.format_exc())
finally:
    _log.flush(); os._exit(0)
