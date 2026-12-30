# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: the loop arm r7: a new ARM and a real, printable CHAIN on r7's bracket (loop_arm_r7_bracket_fc.py) and r6's yoke (loop_arm_concept_fc.py, PR
# #430), which stay exactly as they are, so r6 test prints of those two still fit.
#
#   ARM=~/Documents/VT350/parts/loop-arm-concept
#   VT350_REPO=$PWD LOOP_ARM_SLOT=3 ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/loop_arm_r7_fc.py
# Reads $ARM/r6/slot<N>/ (r6's STEPs: run loop_arm_concept_fc.py for the slot first). Out: $LOOP_ARM_R7_OUT, default
# $ARM/r7/slot<N>: loop_arm_r7_history.FCStd (sheet, sketches, features: edit it, then LOOP_ARM_FROM=<file> rebuilds and
# re-checks), loop_arm_r7.FCStd (in place, three poses), a STEP and a print-ready STL per part.
# Log: cad/data/logs/loop_arm_r7_slot<N>.log, ending OK or FAILED.
#
# Why (what r6's checks could not see; each is a check here):
#   - the root was thin round the roller (owner 2026-12-21, on r7's first version): the lip behind the roller, which
#     carries the pin's back end, was 1.35 thick and ran out to 0.2 under the pin; the ramp groove broke out through the
#     front wall's bottom edge. Here the lip is about twice that, squared off under the pin, and the front wall is
#     solid past the groove, in one block with the bar.
#   - the pin goes in from the YOKE's side, through the gap between the cheeks, before the yoke is fitted (as r6's did);
#     its bore is blind in front, and the yoke then keeps it in.
#   - r6's loop is a closed 11 mm ring, and the O2S cable's plug (Micro-Fit 2x3, lite-82's stand-in: 12.6 x 10) doesn't
#     pass it. Here the arm's loop and every link are open on top: cable and tube press in one at a time through a
#     SLIT narrower than either (the bundle pulls UP on the loop, to 0.15 N, in over half the solved positions,
#     so an open slot would let it out).
#   - r6's ears had no pin holes and its links were stand-in boxes, 72 % of the arm's gravity moment, which is what the
#     roller has to climb. Here the arm's tip IS the first link (r6 pinned that one in line, so it never moved): no thin ears,
#     one joint fewer; the links are real, snap together on 45 deg cones, and weigh less than half.
#   - the arm necked from 13 to 6 tall in one step at r 56. Here it tapers, and its plan is blended rounds.
# Same as r6: the root (cheeks, trunnion slots, groove, roller pocket), pivot, reach, chain pitch, joints, R 40 stop.
#
# A link, seen from the side (pitch 10): REAR half: floor + outer walls (lanes 6.6-8 across), ears back over the joint
# with cone dimples. FRONT half: the slit tube, its walls (5-6.4) going on as ears with cone nubs. Below the joint both end faces
# lean back STOP/2, so the floors meet at STOP (bends down). Above it the rear ears' tails meet the shoulder of the
# link before when straight (doesn't bend up). Two 0.4 music wires (owner 2026-12-08) run in the bottom corners from
# hooks in the end link and slide in the arm, so nothing pokes out when the chain bends.
import json, math, os, sys, time, traceback

REPO = os.environ.get("VT350_REPO", os.getcwd())
sys.path[:0] = [os.path.join(REPO, "platform/freecad")]
import preflight  # noqa: E402,F401  finds Print Preflight: paramdoc, printchamfer, teardrop, floating
SLOT = int(os.environ.get("LOOP_ARM_SLOT", "3"))
BASE = os.path.expanduser(os.environ.get("LOOP_ARM_BASE", "~/Documents/VT350/parts/loop-arm-concept"))
R6 = os.path.join(BASE, f"r6/slot{SLOT}")
OUT = os.path.expanduser(os.environ.get("LOOP_ARM_R7_OUT", os.path.join(BASE, f"r7/slot{SLOT}")))
SHAPES = os.path.join(REPO, "cad/data/bowden_swing_arm_feed_urow_p448_shapes.json")
CONFIG = "ramp 112 20 6 18"
# the checks in stages that don't need each other, so loop_arm_r7_run.sh can run them side by side; default: all in turn
STAGES = os.environ.get("LOOP_ARM_STAGE", "parts swing- swing+ bundle near1 near2").split()
_log = open(os.environ.get("LOOP_ARM_LOG", os.path.join(REPO, f"cad/data/logs/loop_arm_r7_slot{SLOT}.log")), "w")
MUTE = "parts" not in STAGES                                     # what every stage builds first is logged once, by "parts"
def log(*a):
    if not MUTE or str(a[0]).startswith(("FAIL", "loop_arm_r7:")): _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()
_t0 = time.time()
def lap(what): sys.stderr.write(f"[{time.time() - _t0:6.1f}s] {what}\n"); sys.stderr.flush()     # not in the log: it is committed

SLOT_X = {1: -409.7, 2: -324.54, 3: -248.42, 4: -156.42, 5: -80.3}
side_of = lambda s: -1 if s in (1, 2) else 1
AXIS_Y, ARM_Z, BED_Z, FELT_Z = 448.0, 650.0, 639.0, 679.0        # r6's pivot, arm height, the arm's flat bottom, the felt
RB = 4.6                                                         # the bundle's radius in the study
NLINK = 10                                                       # moving links, the end link included (r6: 11 with the fixed one)
PLUG = (12.6, 10.0)                                              # the cable's plug, across the cable (lite82_hexa_rear.py)
RHO, G = 1.27e-3, 9.81e-3                                        # PETG g/mm3; N/g
PARAMS = {       # own frame: X across (+ the bar's side), r forward from the pivot, Z up from the print bed
    "AXIS_H": (11.0, "arm: pivot and bore axis over the bed"), "ROOT_HW": (8.2, "root half width (r6)"),
    "ROOT_R1": (19.5, "root front: solid past the groove (r6: 16)"), "ROOT_H": (15.0, "root top (r6)"),
    "GAP_HW": (5.2, "half the gap between the cheeks (r6)"), "GAP_R": (6.2, "gap front = back of the lip that holds the pin (r6: 7.5; the yoke is 5)"), "LIP_Z": (7.4, "that lip's flat underside"),
    "PIV_R": (2.6, "trunnion slot radius (r6)"),
    "GRV_IN": (7.5, "ramp groove inner radius (r6)"), "GRV_OUT": (14.5, "ramp groove outer radius (r6)"),
    "GRV_Z": (7.6, "ramp groove wall height (r6)"), "GRV_TOP": (12.6, "ramp groove roof peak, 55 deg (r6)"),
    "GRV_SPLAY": (2.3, "ramp groove splay at the bottom, outer wall (r6)"), "LEG_R": (4.0, "legs under the pivot slots: this far forward and back of the pivot"),
    "BRG_AT": (10.5, "roller centre radius (r6)"), "BRG_HL": (1.65, "roller pocket half length"),
    "BRG_HW": (3.5, "roller pocket half width"), "PIN_R": (1.5, "roller pin radius"), "PIN_Z": (10.0, "roller pin height (r6)"),
    "PIN_R1": (14.4, "pin bore's blind front end, radius (3 x 8 pin: r 6.3 to 14.3)"),
    "BAR_X0": (13.2, "bar inner face"), "BAR_X1": (20.2, "bar outer face"),
    "BAR_H0": (15.0, "bar height at the root: flush with it"), "BAR_H1": (6.0, "bar height at the tip"),
    "TAPER_R0": (26.0, "taper starts"), "TAPER_R1": (82.0, "taper ends"), "RAD_BAR": (25.0, "plan rounds, root side"),
    "RAD_TIP": (12.0, "plan rounds, tip side"),
    "JOINT_R": (127.0, "first joint's radius (r6's first moving joint)"), "MOUTH_R": (110.0, "loop's rear mouth"),
    "TAIL_R": (106.0, "neck under the loop's mouth starts"),
    "BORE_HW": (5.0, "bore half width = floor under the axis"), "WALL_X": (6.4, "front (inner) lane's outer face"),
    "SLIT_HW": (1.85, "half the slit: PTFE 4.12 and cable 5.1 press through"),
    "ROOF_Z0": (1.6, "roof starts, over the axis"), "ROOF_Z1": (5.35, "roof ends at the slit, over the axis (50 deg)"),
    "SHOULD_Z": (2.2, "outside slope starts, over the axis"), "TOP_Z": (6.4, "top, over the axis"),
    "LANE_X0": (6.6, "rear (outer) lane's inner face"), "LANE_X1": (8.0, "rear lane's outer face"),
    "FLOOR_T": (1.2, "link floor (deeper, or a taller roof: swinging arms touch the parked ones, 0.24 to spare)"), "BEVEL": (2.8, "bore's bottom corners filled at 45 deg: the wires' cover"), "PITCH": (10.0, "joint to joint"), "END_CLR": (0.05, "each end face short of the joint"),
    "STOP_DX": (0.78, "lean of each end face over the floor's depth: tan(STOP/2) x (BORE_HW + FLOOR_T)"),
    "EAR_R": (2.9, "front ear round"), "WALL_R1": (6.25, "rear lane ends, from the link's rear joint"),
    "BLOCK_R0": (4.6, "slit tube starts, from the rear joint"), "TAIL_BACK": (3.68, "rear ears' tails behind the joint"),
    "TAIL_H": (4.0, "tails' top over the axis"),
    "EAR_LOW": (1.04, "ears' underside meets the floor's bottom this far behind the joint (52 deg)"),
    "EAR_NOSE": (1.03, "ears' underside meets the ear's front this far under the axis (52 deg)"),
    "NOTCH": (1.8, "floor cut back under the ears of the link before"),
    "NUB_R": (1.8, "cone nub base radius"), "NUB_H": (0.9, "cone nub height"), "NUB_DR": (1.15, "cone nub radius lost over its height (52 deg)"), "NUB_CLR": (0.15, "dimple over the nub"),
    "WIRE_X": (4.1, "wire from the centre plane"), "WIRE_DZ": (5.05, "wire under the axis"), "WIRE_R": (0.4, "wire bore radius (0.4 wire); this small, the print profile's 0.2 point closes it without a bridge"),
    "BOSS_R": (2.9, "pad outside each snap socket, radius at the ear"), "BOSS_H": (0.5, "its height over the ear"), "BOSS_DR": (0.77, "its cone: radius lost over height + 0.1 (52 deg, prints without support)"),
}
D = {k: v for k, (v, _) in PARAMS.items()}
TILT = 10.3                                                      # the arm's largest tilt (tilt_of past the ramp's drop)
STOP = math.degrees(2 * math.asin(D["PITCH"] / 80.0))            # R 40 (r6)


def tilt_of(a):
    """the arm's tilt at swing a: r6's ramp (loop_arm_concept_fc.py tilt_of; checked here against r6's log)"""
    a = abs(a); f = min(max((a - 8.0) / 12.0, 0.0), 1.0)
    t = math.degrees(math.asin(20.0 * f / 112.0)); s = 10.5 * math.radians(a)
    return t + (math.degrees(math.atan(0.2 * math.cos(math.pi / 2 * s / 3.0) ** 2 / 10.5)) if s < 3.0 else 0.0)


def history(doc):
    import FreeCAD, paramdoc as pd
    V = FreeCAD.Vector; P = pd.params(doc, PARAMS); val = pd._v
    def at(sk, **k):                                              # a sketch's (or cone's) origin, bound to the sheet
        b = sk.Placement.Base
        for ax, ref in k.items(): setattr(b, ax, val(ref))
        sk.Placement.Base = b
        for ax, ref in k.items():
            if isinstance(ref, pd.Ref): sk.setExpression(f".Placement.Base.{ax}", ref.expr)
        return sk
    xy = lambda: pd.frame(V(), V(1, 0, 0), V(0, 1, 0))
    xz = lambda: pd.frame(V(), V(1, 0, 0), V(0, 0, 1))            # normal: forward
    rz = lambda: pd.frame(V(), V(0, -1, 0), V(0, 0, 1))           # x = r (forward), y = z; normal -X
    s = lambda *pts: [(p, None) for p in pts]
    def slab(b, name, x0, x1, corners):                           # a side profile between x0 < x1
        return pd.pad(b, at(pd.polygon(b, name, rz(), corners), x=x1), x1 - x0, name=name + "_pad")
    def cone(b, name, kind, sx, x, r1, r2, h, r, z):
        c = b.newObject(f"PartDesign::{kind}Cone", name)
        c.Placement = FreeCAD.Placement(V(), FreeCAD.Rotation(V(0, 0, 1), V(sx, 0, 0)))
        at(c, x=x * sx, y=-r if not isinstance(r, float) or r else 0.0, z=z)
        for prop, ref in (("Radius1", r1), ("Radius2", r2), ("Height", h)):
            setattr(c, prop, val(ref)); c.setExpression(prop, ref.expr)
    def tube(b, name, zb, ax, r0, r1):                            # the slit tube from r0 to r1, floor from zb, axis at ax
        pts = [(-P.WALL_X, zb), (P.WALL_X, zb), (P.WALL_X, ax + P.SHOULD_Z), (P.SLIT_HW + 1.05, ax + P.TOP_Z), (P.SLIT_HW, ax + P.TOP_Z),
               (P.SLIT_HW, ax + P.ROOF_Z1), (P.BORE_HW, ax + P.ROOF_Z0), (P.BORE_HW, ax - P.BORE_HW + P.BEVEL), (P.BORE_HW - P.BEVEL, ax - P.BORE_HW)]
        pts += [(-x, z) for x, z in reversed(pts[2:])]
        pd.pad(b, at(pd.polygon(b, name, xz(), s(*pts)), y=-r0), r1 - r0, name=name + "_pad")
    def fill(b, ax, r0, r1):
        # the V between the sloped roof and the ears (the arm: its shoulders), filled to the ears' top (owner 2026-12-21:
        # nothing moves through it; the ears of the link before turn within 4.3 of the joint, a link's fill starts at BLOCK_R0)
        for n, m in (("R", 1), ("L", -1)):
            v = pd.polygon(b, f"Fill_{n}", xz(), s(*[(x * m, z) for x, z in ((P.WALL_X, ax + 1.9), (P.WALL_X, ax + P.TAIL_H), (P.SLIT_HW + 2.65, ax + P.TAIL_H), (P.WALL_X - 0.8, ax + 1.9))[::m]]))
            pd.pad(b, at(v, y=-r0), r1 - r0, name=f"Fill_{n}_pad")
    def front(b, j, ax, low):                                     # the front end at joint radius j: lean, ears, nubs
        e = j - P.END_CLR; k = P.STOP_DX / (P.BORE_HW + P.FLOOR_T)
        cut = pd.polygon(b, "Front_lean", rz(), s((e, ax), (e - k * (ax + 1.0), -1.0), (j + 6.0, -1.0), (j + 6.0, ax)))
        pd.pocket(b, cut, name="Front_lean_cut")
        for n, x0, x1 in (("R", P.BORE_HW, P.WALL_X), ("L", -P.WALL_X, -P.BORE_HW)):
            slab(b, f"Front_ear_{n}", x0, x1, [((j - 3.0, low), None), ((j - P.EAR_LOW, low), None), ((j + 3.0, ax - P.EAR_NOSE), P.EAR_R),
                                               ((j + 3.0, ax + 3.0), P.EAR_R), ((j - 3.0, ax + 3.0), None)])
        for n, sx in (("R", 1), ("L", -1)): cone(b, f"Nub_{n}", "Additive", sx, P.WALL_X - 0.1, P.NUB_R, P.NUB_R - P.NUB_DR, P.NUB_H, j, ax)
    def wires(b, ax, r0=None):                                    # the two wire bores: right through a link; in the arm from r0 forward
        sk = pd.circles(b, "Wire_bores", xz(), [(-P.WIRE_X, ax - P.WIRE_DZ), (P.WIRE_X, ax - P.WIRE_DZ)], P.WIRE_R)
        if r0 is None: pd.pocket(b, sk, name="Wire_bores_cut")
        else: pd.pocket(b, at(sk, y=-r0), depth=40.0, reversed=True, name="Wire_bores_cut")

    # ---- the arm ----
    arm = doc.addObject("PartDesign::Body", "Arm"); arm.Label = "Arm r7 (bar on +X: slots 3-5; mirrored for 1-2)"; ax = P.AXIS_H
    plan = pd.polygon(arm, "Plan", xy(), [((-P.ROOT_HW, -14.5), None), ((-P.ROOT_HW, -P.ROOT_R1), None), ((-1.0, -28.0), 12.0), ((P.BAR_X0, -58.0), P.RAD_BAR),
        ((P.BAR_X0, -90.0), P.RAD_TIP), ((2.0, -107.0), None), ((2.0, -118.0), None), ((P.WALL_X - 0.1, -118.0), None), ((P.BAR_X1, -98.0), P.RAD_TIP),
        ((P.BAR_X1, -50.0), P.RAD_BAR), ((P.ROOT_HW, -14.5), None)])
    pd.pad(arm, plan, P.BAR_H0, name="Plan_pad")
    pd.pocket(arm, pd.polygon(arm, "Taper", rz(), [((P.TAPER_R0, P.BAR_H0), 15.0), ((P.TAPER_R1, P.BAR_H1), 60.0), ((130.0, P.BAR_H1), None),
                                                   ((130.0, 20.0), None), ((10.0, 20.0), None), ((10.0, P.BAR_H0), None)]), name="Taper_cut")
    root = pd.polygon(arm, "Root", xy(), s((-P.ROOT_HW, -P.ROOT_R1), (P.ROOT_HW, -P.ROOT_R1), (P.ROOT_HW, 3.4), (7.36, 5.0), (-7.36, 5.0), (-P.ROOT_HW, 3.4)))
    pd.pad(arm, root, P.ROOT_H, name="Root_pad")
    g = pd.polygon(arm, "Neck", xz(), s((-P.WALL_X, 0.0), (P.WALL_X, 0.0), (P.WALL_X, P.BAR_H1), (-P.WALL_X, P.BAR_H1)))      # level with the bar and the loop's floor (was 4.6, a step for nothing: owner 2026-12-21)
    pd.pad(arm, at(g, y=-P.TAIL_R), P.MOUTH_R - P.TAIL_R + 0.5, name="Neck_pad")
    tube(arm, "Loop", 0.0, ax, P.MOUTH_R, P.JOINT_R - P.END_CLR)
    for n, x0, x1 in (("R", P.WALL_X - 0.1, P.LANE_X1), ("L", -P.LANE_X1, -P.WALL_X + 0.1)):           # what the first link's tails stop on
        r1 = P.JOINT_R - (P.PITCH - P.WALL_R1)
        slab(arm, f"Shoulder_{n}", x0, x1, [((P.MOUTH_R, 0.0), None), ((r1, 0.0), None), ((r1, ax + P.TAIL_H), None), ((P.MOUTH_R, ax + P.TAIL_H), None)])
    fill(arm, ax, P.MOUTH_R, P.JOINT_R - P.END_CLR)
    front(arm, P.JOINT_R, ax, ax - P.BORE_HW - P.FLOOR_T)
    # the gap's front follows the yoke's round barrel, so the lip that carries the pin is thick all the way across
    pd.pocket(arm, pd.polygon(arm, "Cheek_gap", xy(), s((-P.GAP_HW, -P.GAP_R * 0.576), (-P.GAP_R * 0.581, -P.GAP_R * 0.839), (-P.GAP_R * 0.21, -P.GAP_R),
        (P.GAP_R * 0.21, -P.GAP_R), (P.GAP_R * 0.581, -P.GAP_R * 0.839), (P.GAP_HW, -P.GAP_R * 0.576), (P.GAP_HW, 6.0), (-P.GAP_HW, 6.0))), name="Cheek_gap_cut")
    pd.pocket(arm, pd.polygon(arm, "Lip_under", xy(), s((-P.GAP_HW, -8.0), (P.GAP_HW, -8.0), (P.GAP_HW, -3.4), (-P.GAP_HW, -3.4))), depth=P.LIP_Z, reversed=True, name="Lip_under_cut")
    pd.pocket(arm, pd.circles(arm, "Trunnion", rz(), [(0.0, ax)], P.PIV_R), name="Trunnion_cut")
    pd.pocket(arm, pd.polygon(arm, "Trunnion_way", rz(), s((-P.PIV_R, ax - 0.1), (P.PIV_R, ax - 0.1), (P.PIV_R, 20.0), (-P.PIV_R, 20.0))), name="Trunnion_way_cut")
    gm = (P.GRV_IN + P.GRV_OUT) / 2
    pd.groove(arm, pd.polygon(arm, "Ramp_groove", rz(), s((P.GRV_IN, -1.0), (P.GRV_OUT + P.GRV_SPLAY, -1.0), (P.GRV_OUT, P.GRV_Z),
                                                          (gm, P.GRV_TOP), (P.GRV_IN, P.GRV_Z))), name="Ramp_groove_cut")
    # the ring again, as the arm sees it when it tilts (it tilts only front to back, so only the legs' rear edges give way:
    # r6 splayed the groove's inner wall all round for this, which left the legs 0.4 thick at the bottom)
    # One roof: the tilted ring only shapes the legs' walls, and stops at the groove's own roof (carried on inward), which
    # clears the tilted ring too. Two roofs crossing at a few degrees left slivers no tool path follows (owner 2026-12-21)
    c, s_ = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    ring = doc.addObject("PartDesign::Body", "Ring_clear"); ring.Label = "The bracket's ring, tilted (cut from the arm)"
    tl = at(pd.polygon(ring, "Ring_tilted", pd.frame(V(), V(0, c, -s_), V(0, s_, c)), s((P.GRV_IN, -13.5), (10.0, -13.5), (10.0, 2.0), (P.GRV_IN, 2.0))), z=P.AXIS_H)
    pd.revolve(ring, tl, name="Ring_tilted_turn", angle=180.0)
    k = (P.GRV_TOP - P.GRV_Z) / (gm - P.GRV_IN); far = 14.0
    pd.groove(ring, pd.polygon(ring, "Roof", rz(), s((0.0, P.GRV_Z - P.GRV_IN * k), (far, P.GRV_Z + (far - P.GRV_IN) * k), (far, 30.0), (0.0, 30.0))), name="Roof_cut")
    pd.boolean(arm, [ring], "Cut", name="Ring_tilted_cut")
    # the legs' ends, blunt instead of running out to an edge: rear sloped (prints without support), front square
    pd.pocket(arm, pd.polygon(arm, "Leg_rear", rz(), s((-2.0, -1.0), (-2.0, 0.0), (-P.LEG_R, P.LIP_Z), (-P.LEG_R - 2.0, P.LIP_Z + 2.4), (-P.LEG_R - 2.0, -1.0))), name="Leg_rear_cut")
    lf = pd.polygon(arm, "Leg_front", xy(), s((-P.GRV_IN, -8.0), (P.GRV_IN, -8.0), (P.GRV_IN, -P.LEG_R), (-P.GRV_IN, -P.LEG_R)))
    pd.pocket(arm, lf, depth=P.LIP_Z, reversed=True, name="Leg_front_cut")
    a, b_ = P.BRG_AT - P.BRG_HL, P.BRG_AT + P.BRG_HL
    pd.pocket(arm, pd.polygon(arm, "Roller_pocket", xy(), s((-P.BRG_HW, -b_), (P.BRG_HW, -b_), (P.BRG_HW, -a), (-P.BRG_HW, -a))), name="Roller_pocket_cut")
    # the pin's bore, from the gap between the cheeks forward to its blind end at PIN_R1 (round here: teardrop.py
    # adds the print profile's shallow point, the owner's spec, as on every bore)
    y0 = P.GAP_R - 1.0; deep = P.PIN_R1 - P.GAP_R + 1.0
    pd.pocket(arm, at(pd.circles(arm, "Pin_bore", xz(), [(0.0, P.PIN_Z)], P.PIN_R), y=-y0), depth=deep, reversed=True, name="Pin_bore_cut")
    wires(arm, ax, P.MOUTH_R - 1.0)

    # ---- the links ----
    def link(name, label, end):
        b = doc.addObject("PartDesign::Body", name); b.Label = label
        ax = P.BORE_HW + P.FLOOR_T; e = P.PITCH - P.END_CLR
        fl = pd.polygon(b, "Floor", rz(), s((P.END_CLR + P.STOP_DX, 0.0), (P.WALL_R1, 0.0), (P.WALL_R1, P.FLOOR_T), (P.END_CLR + P.STOP_DX * (P.BORE_HW / ax), P.FLOOR_T)))
        pd.pad(b, at(fl, x=P.LANE_X1), P.LANE_X1 * 2, name="Floor_pad")
        for n, x0, x1 in (("R", P.BORE_HW - 0.1, P.LANE_X0), ("L", -P.LANE_X0, -P.BORE_HW + 0.1)):       # room for the ears of the link before
            k = pd.polygon(b, f"Notch_{n}", xy(), s((x0, -P.NOTCH), (x1, -P.NOTCH), (x1, 2.0), (x0, 2.0))); pd.pocket(b, k, name=f"Notch_{n}_cut")
        tube(b, "Tube", 0.0, ax, P.BLOCK_R0, e)
        for n, x0, x1, c0, c1 in (("R", P.LANE_X0, P.LANE_X1, P.BORE_HW + 0.5, P.LANE_X0 + 0.1), ("L", -P.LANE_X1, -P.LANE_X0, -P.LANE_X0 - 0.1, -P.BORE_HW - 0.5)):
            back = P.TAIL_BACK
            slab(b, f"Rear_ear_{n}", x0, x1, s((P.END_CLR + P.STOP_DX, 0.0), (P.WALL_R1, 0.0), (P.WALL_R1, ax + P.TAIL_H),
                                               (-back, ax + P.TAIL_H), (-back, ax - 0.31), (P.END_CLR + P.STOP_DX, 0.12)))
            slab(b, f"Cross_{n}", c0, c1, s((P.BLOCK_R0, 0.0), (P.WALL_R1, 0.0), (P.WALL_R1, ax + P.TAIL_H), (P.BLOCK_R0, ax + P.TAIL_H)))
        fill(b, ax, P.BLOCK_R0, e)
        if not end: front(b, P.PITCH, ax, 0.0)
        for n, sx in (("R", 1), ("L", -1)): cone(b, f"Boss_{n}", "Additive", sx, P.LANE_X1 - 0.1, P.BOSS_R, P.BOSS_R - P.BOSS_DR, P.BOSS_H + 0.1, 0.0, ax)
        for n, sx in (("R", 1), ("L", -1)): cone(b, f"Dimple_{n}", "Subtractive", sx, P.LANE_X0 - 0.1, P.NUB_R - 0.1 + P.NUB_CLR, P.NUB_R - 0.1 + P.NUB_CLR - P.NUB_DR, P.NUB_H, 0.0, ax)
        wires(b, ax)
        if end:                                                   # the wires' hooks: slots from each bore up into the bore's corner
            for n, x in (("R", P.WIRE_X), ("L", -P.WIRE_X)):
                k = pd.polygon(b, f"Hook_{n}", xy(), s((x - P.WIRE_R, -P.PITCH - 1.0), (x + P.WIRE_R, -P.PITCH - 1.0), (x + P.WIRE_R, -P.PITCH + 1.0), (x - P.WIRE_R, -P.PITCH + 1.0)))
                pd.pocket(b, at(k, z=ax - P.WIRE_DZ), depth=3.0, reversed=True, name=f"Hook_{n}_cut")
        return b
    ln = link("Link", "Chain link (print 9 per arm)", False); en = link("EndLink", "End link (print 1 per arm)", True)
    doc.recompute()
    return arm, ln, en


def main():
    global MUTE
    import FreeCAD, Part, MeshPart, printchamfer, teardrop as td, floating
    V = FreeCAD.Vector; X0 = SLOT_X[SLOT]; SIDE = side_of(SLOT); fails = []
    def check(ok, msg):
        log(("ok    " if ok else "FAIL  ") + msg)
        if not ok: fails.append(msg)
    os.makedirs(OUT, exist_ok=True)
    src = os.environ.get("LOOP_ARM_FROM")
    if src:
        h = FreeCAD.openDocument(os.path.expanduser(src)); h.recompute(); sheet = h.getObject("Params"); ch = []
        for k in PARAMS:
            v = float(sheet.get(k))
            if abs(v - D[k]) > 1e-9: ch.append(f"{k} {D[k]:g} -> {v:g}"); D[k] = v
        bodies = [h.getObject(n) for n in ("Arm", "Link", "EndLink")]; log(f"history from {src}; sheet changes: {ch or 'none'}")
    else:
        h = FreeCAD.newDocument("loop_arm_r7_history")
        h.License, h.LicenseURL, h.CreatedBy = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html", "dvystrcil"
        bodies = history(h)
    bad = [f"{o.Name}: {o.State}" for o in h.Objects if any(x in o.State for x in ("Invalid", "Error"))]
    loose = [o.Label for o in h.Objects if o.TypeId == "Sketcher::SketchObject" and not o.FullyConstrained]
    check(not bad and not loose, f"history: every feature recomputes, every sketch fully constrained (bad {bad}, loose {loose})")
    parts, ready = {}, {}
    for n, b in zip(("arm", "link", "end"), bodies):
        s = b.Shape; ok = s.isValid() and len(s.Solids) == 1
        check(ok, f"{n}: one valid solid, {s.Volume:.0f} mm3, {s.BoundBox.XLength:.1f} x {s.BoundBox.YLength:.1f} x {s.BoundBox.ZLength:.1f}"
              + ("" if ok else f" ({len(s.Solids)} solids)"))
        zlo = s.optimalBoundingBox(False, False).ZMin; check(abs(zlo) < 1e-4, f"{n}: flat on the bed ({zlo:.5f})")
        parts[n] = Part.Solid(s.Solids[0]) if ok else s.copy()
    if fails: raise RuntimeError("the parts failed; nothing else to check")
    LH = D["BORE_HW"] + D["FLOOR_T"]
    r6 = {n: Part.read(os.path.join(R6, f"loop_arm_{n}.step")) for n in ("yoke", "arm")}
    r6["bracket"] = Part.read(os.path.join(OUT, "loop_arm_r7_bracket.step"))      # r7's own (loop_arm_r7_bracket_fc.py), as printed
    for s in r6.values(): s.translate(V(-X0, 0, 0))

    # ---- it goes together ----
    A = parts["arm"]; zp = D["PIN_Z"]
    way = Part.makeCylinder(D["PIN_R"] - 0.02, D["PIN_R1"] - 0.1 + 14, V(0, 14, zp), V(0, -1, 0))
    check(A.common(way).Volume < 0.01, "the roller's 3 x 8 pin goes in from the yoke's side, between the cheeks, before the yoke")
    front = Part.makeCylinder(D["PIN_R"], 30, V(0, -D["PIN_R1"] - 0.01, zp), V(0, -1, 0))
    check(A.common(front).Volume > math.pi * D["PIN_R"] ** 2 * (D["ROOT_R1"] - D["PIN_R1"] - 0.1), "and its bore is blind in front: nothing shows on the bar")
    def run(x, z, r0, r1):                                        # how much of the line from r0 to r1 at (x, z) is solid
        return sum(e.Length for e in A.common(Part.makeLine(V(x, -r0, z), V(x, -r1, z))).Edges)
    wall = min((run(x, z, 11.0, D["ROOT_R1"] + 0.5), x, z) for x in (-7.5, -5, -2.5, 0, 2.5, 5, 7.5) for z in (0.6, 2, 4, 6))
    lip = min((run(x, z, 4.0, 8.9), x, z) for x in (-3, -1, 0, 1, 3) for z in (D["LIP_Z"] + 0.1, 8.0, zp - D["PIN_R"] - 0.05))
    side = lambda x0, y0, z: sum(e.Length for e in A.common(Part.makeLine(V(x0, -y0, z), V(x0 + math.copysign(4, x0), -y0, z))).Edges)
    leg = min((side(sx * 4.5, y0, z), y0, z) for sx in (1, -1) for y0 in (-1.5, 0.0, 2.0, 3.5) for z in (0.7, 2, 4, 6, 7.2))
    mid = min(side(sx * 4.5, 0.0, z) for sx in (1, -1) for z in (0.7, 2, 4, 6, 7.2))
    check(leg[0] >= 1.2 and mid >= 2.0, f"the legs under the pivot slots: {mid:.2f} thick under the pivot, thinnest anywhere {leg[0]:.2f} at r {leg[1]}, Z {leg[2]} (r7's first version: 0.4, and 0)")
    over = lambda s, r0, x, z0, z1: sum(e.Length for e in s.common(Part.makeLine(V(x, -r0, z0), V(x, -r0, z1))).Edges)
    wz = LH - D["WIRE_DZ"]; under = min(over(parts[n], 5.0, sx * D["WIRE_X"], -1, wz) for n in ("link", "end") for sx in (1, -1))
    top_ = min(over(parts[n], q, sx * D["WIRE_X"], z_, z_ + 3.0) for n, q, z_ in (("link", 5.0, wz), ("end", 5.0, wz), ("arm", 118.0, D["AXIS_H"] - D["WIRE_DZ"])) for sx in (1, -1))
    vee = [parts[n].common(Part.makeBox(x1 - x0, r1 - r0, 1.5, V(x0 if sx > 0 else -x1, -r1, zax + 2.4))).Volume / ((x1 - x0) * (r1 - r0) * 1.5)
           for n, zax, spots in (("link", LH, ((5.8, 6.35, 4.7, 9.5), (5.8, 7.9, 4.7, 6.1))), ("end", LH, ((5.8, 6.35, 4.7, 9.5), (5.8, 7.9, 4.7, 6.1))),
                                 ("arm", D["AXIS_H"], ((5.8, 6.35, D["MOUTH_R"] + 0.1, D["JOINT_R"] - 0.5), (5.8, 7.9, D["MOUTH_R"] + 0.1, D["JOINT_R"] - 3.9))))
           for sx in (1, -1) for x0, x1, r0, r1 in spots]
    check(min(vee) > 0.999, f"no groove left between the roof and ears of the links, or the roof and shoulders of the arm's loop (filled {min(vee):.1%})")
    sock = min(sum(e.Length for e in parts[n].common(Part.makeLine(V(sx * 5.5, -r_, LH + z_), V(sx * 9.5, -r_, LH + z_))).Edges) for n in ("link", "end") for sx in (1, -1)
               for r_ in (-0.6, 0.0, 0.6) for z_ in (-0.6, 0.0, 0.6))
    check(sock >= 1.05, f"behind each snap socket: {sock:.2f} thick at its deepest (r7's first version: 0.6)")
    check(under >= 0.6 and top_ >= 1.1, f"round the wires: {under:.2f} under them in the links, {top_:.2f} over them in the links and the arm (r7's first version: 0.5 and 0.8)")
    check(wall[0] >= 2.4, f"the wall in front of the ramp groove is closed and at least 2.4 thick: thinnest {wall[0]:.2f} at X {wall[1]}, Z {wall[2]} (r7's first version: 0)")
    check(lip[0] >= 1.15, f"the lip under the pin's back end is at least 1.15 thick: thinnest {lip[0]:.2f} at X {lip[1]}, Z {lip[2]:.1f} (r7's first version: 0.2)")
    wb = lambda x, r0, r1: parts["arm"].common(Part.makeCylinder(0.35, r1 - r0, V(x, -r0, D["AXIS_H"] - D["WIRE_DZ"]), V(0, -1, 0))).Volume
    check(max(wb(x, D["MOUTH_R"] - 1, D["JOINT_R"] - 1) for x in (-D["WIRE_X"], D["WIRE_X"])) < 0.01 and wb(D["WIRE_X"], 18, 30) > 0.99 * math.pi * 0.35 ** 2 * 12,
          "the wire bores are open from the loop's mouth to the first joint, and don't run on through the connector")
    slit = 2 * D["SLIT_HW"]
    for n, zax, r0, r1 in (("arm", D["AXIS_H"], D["MOUTH_R"] + 0.5, D["JOINT_R"] - 1), ("link", LH, D["BLOCK_R0"] + 0.2, 9.5), ("end", LH, D["BLOCK_R0"] + 0.2, 9.5)):
        way = Part.makeBox(slit - 0.02, r1 - r0, 40, V(-slit / 2 + 0.01, -r1, zax))
        check(parts[n].common(way).Volume < 0.01, f"{n}: open on top, slit {slit:.1f}: the O2S cable goes in sideways (its plug, "
              f"{PLUG[0]} x {PLUG[1]}, never passes the bore)")
    check(4.12 - slit > 0.3, f"the slit holds both lines in: {4.12 - slit:.2f} under the PTFE's 4.12, {5.1 - slit:.2f} under the cable's 5.1")

    lap("goes together")
    # ---- two links at a joint, the arm and its first link ----
    def bent(s, j, zax, deg):                                     # s (a link in its own frame) on the joint at radius j, deg down
        s = s.copy(); s.translate(V(0, 0, -LH)); s.rotate(V(), V(1, 0, 0), deg); s.translate(V(0, -j, zax)); return s
    play = 9.0                                                    # deg every joint is still free past STOP, as measured here
    for n, A, j, zax in (("link on link", parts["link"], D["PITCH"], LH), ("end on link", parts["link"], D["PITCH"], LH), ("link on arm", parts["arm"], D["JOINT_R"], D["AXIS_H"])):
        B = parts["end" if n.startswith("end") else "link"]; vol = lambda a: A.common(bent(B, j, zax, a)).Volume
        free = [round(vol(a), 3) for a in (0.0, STOP / 4, STOP / 2, 3 * STOP / 4, STOP)]
        up = next((a / 4 for a in range(1, 40) if vol(-a / 4) > 0.02), None); dn = next((a / 4 for a in range(1, 40) if vol(STOP + a / 4) > 0.02), None)
        play = min(play, (dn or 0.25) - 0.25)
        check(max(free) < 0.02 and up is not None and up <= 2.0 and dn is not None and dn <= 2.0, f"{n}: free from straight to {STOP:.1f} deg down (overlaps {free} mm3); stops "
              f"{up} deg past straight and {dn} past {STOP:.1f}")

    lap("joints")
    # ---- in place, against r7's bracket and r6's yoke ----
    arm = parts["arm"].copy()
    if SIDE < 0: arm = arm.mirror(V(), V(1, 0, 0))
    arm.translate(V(0, AXIS_Y, BED_Z))
    def pose(s, sw, ti, x=0.0):
        s = s.copy(); s.rotate(V(0, AXIS_Y, ARM_Z), V(1, 0, 0), ti); s.rotate(V(0, AXIS_Y, 0), V(0, 0, 1), sw)
        if x: s.translate(V(x, 0, 0))
        return s
    def solved(slot):
        sh = json.load(open(SHAPES))["shapes"][CONFIG][str(slot - 1)]; O = sh["anchor"]
        for w in [sh["parked"]] + [w for w in sh["walk"] if w.get("X")]:
            X = w["X"]; X = X if isinstance(X[0], list) else [X[j:j + 3] for j in range(0, len(X), 3)]
            P = [V(p[0] - X0, p[1], p[2]) for p in X]; t = V(*w["tip"]) - V(*O)
            sw, ti = math.degrees(math.atan2(t.x, -t.y)), math.degrees(math.asin(-t.z / t.Length))
            yield sw, ti, P
    def chain(P, sw, ti, x=0.0):
        """the joints and each link's placement; the pins are square to the arm, so the chain bends only in its vertical plane"""
        lat = V(math.cos(math.radians(sw)), math.sin(math.radians(sw)), 0)
        F = pose(Part.Vertex(V(0, AXIS_Y - D["JOINT_R"], ARM_Z)), sw, ti, x).Point
        d = V(F.x - x, F.y - AXIS_Y, F.z - ARM_Z).normalize()
        left = 0.0
        if P:
            k = min(range(len(P) - 1), key=lambda j: (P[j] - F).Length); acc, j = 0.0, k
            while j < len(P) - 1 and acc < 80: acc += (P[j + 1] - P[j]).Length; j += 1
            t = (P[j] - F).normalize(); up = d.cross(lat); left = max(0.0, math.degrees(math.atan2(-t.dot(up), t.dot(d))))
        need, pls, ends = left, [], [V(F)]
        for i in range(NLINK):
            st = min(STOP + play, left); left -= st; d = FreeCAD.Rotation(lat, st).multVec(d); u = d.cross(lat)
            m = FreeCAD.Matrix(lat.x, -d.x, u.x, 0, lat.y, -d.y, u.y, 0, lat.z, -d.z, u.z, 0, 0, 0, 0, 1)
            pl = FreeCAD.Placement(m); pl.Base = ends[-1] - pl.Rotation.multVec(V(0, 0, LH)); pls.append(pl); ends.append(ends[-1] + d * D["PITCH"])
        return pls, ends, need, left
    def links(pls):
        out = []
        for i, pl in enumerate(pls):
            s = parts["end" if i == NLINK - 1 else "link"].copy(); s.Placement = pl; out.append(s)
        return out
    MUTE = False
    walk = list(solved(SLOT)); swings = [w[0] for w in walk]; lo, hi = min(swings), max(swings)
    cuts = (-20.0, 30.0, 60.0, 95.0, 140.0)
    split = lambda a: [q for q in (a.common(Part.makeBox(200, r1 - r0, 200, V(-100, AXIS_Y - r1, 560))) for r0, r1 in zip(cuts, cuts[1:]))]
    pieces = split(arm); check(abs(sum(q.Volume for q in pieces) - arm.Volume) < 0.1, "the arm's four pieces add up to the arm")
    # the bundle against the arm: its solved path up to the loop, then led round by the chain (the study pins it at a
    # point at the tip, so its raw path doubles back through the arm there), then its solved path again. The approach is
    # judged up to the loop's mouth (inside the loop it rides on purpose), what follows the chain against the whole arm
    def near_part(P, s, m=8.0):                                   # only the pieces of a path that can come within m of s
        bb = s.BoundBox; bb.enlarge(RB + m)
        es = [Part.LineSegment(a, b).toShape() for a, b in zip(P, P[1:]) if (b - a).Length > 1e-3]
        return [e for e in es if bb.intersect(e.BoundBox)]
    def gap(P, s, m=8.0):
        es = near_part(P, s, m); return min((s.distToShape(Part.makeCompound(es))[0] - RB) if es else m, m)
    def led(P, sw, ti):
        _, ends, _, _ = chain(P, sw, ti)
        r = lambda p: math.hypot(p.x, p.y - AXIS_Y); k = next((i for i, p in enumerate(P) if p.y < AXIS_Y - 5 and r(p) >= D["MOUTH_R"] - 1), len(P) - 1)
        k0 = min(range(len(P)), key=lambda i: (P[i] - ends[0]).Length); m = min(range(k0, len(P)), key=lambda i: (P[i] - ends[-1]).Length)
        return P[:k], ends, [ends[-1]] + P[min(m + 3, len(P) - 1):]
    def behind(s, r): return s.common(Part.makeBox(200, 300, 200, V(-100, AXIS_Y - r, 560)))
    for half in [h_ for h_ in ("swing-", "swing+") if h_ in STAGES]:
        r6log = os.path.join(REPO, "cad/data/logs/loop_arm_concept.log"); rows = [l.split() for l in open(r6log) if l.startswith("ok   swing")]
        off = max(abs(tilt_of(float(r[2].rstrip(":"))) - float(r[4].rstrip(";"))) for r in rows)
        check(rows and off < 0.06, f"the ramp's tilt matches r6's log at its {len(rows)} swings (largest difference {off:.3f} deg)")
        worst, where = 0.0, None
        for sw in sorted({0.0, 8.0, 10.0, 17.5, 20.0, round(lo - 3, 1), round(hi + 3, 1)} | {float(a) for a in range(int(lo) - 3, int(hi) + 4, 3)}):
            if (sw < 0) != (half == "swing-"): continue
            hit = 0.0
            for pc in pieces:                                         # the arm in four lengths: a piece whose box misses can't overlap
                A = pose(pc, sw, tilt_of(sw))
                for o in (r6["bracket"], pose(r6["yoke"], sw, 0)):
                    if A.BoundBox.intersect(o.BoundBox): hit += A.common(o).Volume
            if hit > worst: worst, where = hit, sw
        check(worst < 0.5, f"arm against r7's bracket and r6's yoke, every 3 deg from {lo - 3 if half == 'swing-' else 0:.0f} to {0 if half == 'swing-' else hi + 3:.0f}: largest overlap {worst:.3f} mm3" + (f" at {where}" if where is not None else ""))
        # the lip stands close in front of the yoke's barrel, which doesn't tilt with the arm. Only the lip: the cheeks
        # beside the barrel run 0.2 off it by design (r6: 5.2 against 5.0)
        lip_ = arm.common(Part.makeBox(9.8, 6.0, 30, V(-4.9, AXIS_Y - 9.0, BED_Z - 1)))
        near = min((pose(lip_, sw, tilt_of(sw)).distToShape(pose(r6["yoke"], sw, 0).common(Part.makeCylinder(4.99 + 0.02, 40, V(0, AXIS_Y, 630))))[0], sw)
                   for sw in ((-60.0, -20.0, -14.0, 0.0) if half == "swing-" else (8.0, 14.0, 20.0, 60.0)))
        log(f"info  the arm's lip to the yoke's barrel: closest {near[0]:.2f} at swing {near[1]:+.0f}")
        check(lip_.Volume > 50 and near[0] >= 0.3, "the lip clears the yoke's barrel at every tilt")
        legs = arm.common(Part.makeBox(20, 11, 7.0, V(-10, AXIS_Y - 5.5, BED_Z - 0.1)))
        g_ = min((pose(legs, sw, tilt_of(sw)).distToShape(r6["bracket"])[0], sw) for sw in ((-60.0, -20.0, -14.0, 0.0) if half == "swing-" else (8.0, 14.0, 20.0, 60.0)))
        check(legs.Volume > 100 and g_[0] >= 0.3, f"the legs clear the bracket's ring at every tilt: closest {g_[0]:.2f} at swing {g_[1]:+.0f}")
        check(abs(max(tilt_of(float(q)) for q in range(0, 90)) - TILT) < 0.1, f"the tilted ring is cut at the arm's largest tilt, {TILT}")
    lap("swings")
    if "bundle" in STAGES:
        fr7 = behind(arm, D["MOUTH_R"] - 0.5); g_in, g_out = [], []
        for sw, ti, P in walk:
            a_, _, c_ = led(P, sw, ti); F7 = pose(fr7, sw, ti); g_in.append((gap(a_, F7), sw, ti))
            if g_in[-1] == min(g_in): spot = (F7, a_, sw, ti)
            g_out.append((gap(c_, pose(arm, sw, ti)), sw))
        for nm, g in (("coming to the loop", g_in), ("leaving the chain", g_out)):
            check(min(g)[0] >= 0.4, f"the bundle {nm} clears the arm in all {len(walk)} positions: closest " + (f"{min(g)[0]:.2f} mm at swing {min(g)[1]:+.1f}" if min(g)[0] < 8 else "over 8 mm"))
        q = spot[0].distToShape(Part.makeCompound(near_part(spot[1], spot[0])))[1][0][0]; q = V(q)      # the closest point, in the arm's own frame
        for s_, ax_, a_ in ((V(0, AXIS_Y, 0), V(0, 0, 1), -spot[2]), (V(0, AXIS_Y, ARM_Z), V(1, 0, 0), -spot[3])): q = s_ + FreeCAD.Rotation(ax_, a_).multVec(q - s_)
        log(f"info  closest at X {q.x * SIDE:.1f}, r {AXIS_Y - q.y:.1f}, Z {q.z - BED_Z:.1f} over the arm's bottom")
    lap("bundle vs arm")
    if "bundle" in STAGES:
        most = max(chain(P, sw, ti)[2] for sw, ti, P in walk); rest = max(chain(P, sw, ti)[3] for sw, ti, P in walk)
        check(rest < 0.5, f"the chain takes every turn at the tip: needs up to {most:.0f} deg, has {NLINK * (STOP + play):.0f} "
              f"({NLINK} joints x {STOP + play:.1f}: the stop's {STOP:.1f} and the {play:.2f} play measured above; R {D['PITCH'] / 2 / math.sin(math.radians((STOP + play) / 2)):.0f} at the tightest, the bundle's limit is 30)")
        D0 = pose(arm, 0, tilt_of(0)); zt = max([D0.BoundBox.ZMax] + [l.BoundBox.ZMax for l in links(chain(None, 0, tilt_of(0))[0])])
        check(zt <= FELT_Z, f"docked, under the roof felt: top Z {zt:.1f} <= {FELT_Z}")

    lap("chain")
    # ---- the neighbours: this tool active, theirs docked, r7's arms and chains both ----
    # exact distances, but only where they can matter: every part has its bounding box in its own frame, posed with it; the
    # distance between two such boxes is never more than the parts', so a pair whose boxes are further apart than the
    # smallest gap found so far is skipped
    hull = lambda s: Part.makeBox(s.BoundBox.XLength, s.BoundBox.YLength, s.BoundBox.ZLength, V(s.BoundBox.XMin, s.BoundBox.YMin, s.BoundBox.ZMin))
    def posed(ps, bs, P, sw, ti, x=0.0):
        pls = chain(P, sw, ti, x)[0]; hb = []
        for i, pl in enumerate(pls): b = LHULL["end" if i == NLINK - 1 else "link"].copy(); b.Placement = pl; hb.append(b)
        return [pose(q, sw, ti, x) for q in ps] + links(pls), [pose(q, sw, ti, x) for q in bs] + hb
    def box_gap(a, b): return math.sqrt(sum(max(0.0, l1 - h0, l0 - h1) ** 2 for l0, h0, l1, h1 in
                                            ((a.XMin, a.XMax, b.XMin, b.XMax), (a.YMin, a.YMax, b.YMin, b.YMax), (a.ZMin, a.ZMax, b.ZMin, b.ZMax))))
    LHULL = {n: hull(parts[n]) for n in ("link", "end")}
    for stage, nb in (("near1", SLOT - 1), ("near2", SLOT + 1)):
        if stage not in STAGES or nb not in SLOT_X: continue
        an = parts["arm"].copy()
        if side_of(nb) < 0: an = an.mirror(V(), V(1, 0, 0))
        an.translate(V(0, AXIS_Y, BED_Z)); ps = split(an)
        T, TB = posed(ps, [hull(q) for q in ps], None, 0, tilt_of(0), SLOT_X[nb] - X0)
        TALL = Part.makeCompound(TB); near, hits, bun, near_b, best = 6.0, 0, 0, 1e9, (6.0, 0.0); mb = [hull(q) for q in pieces]
        for sw, ti, P in walk[1:]:
            M, MB = posed(pieces, mb, P, sw, ti); touch = False
            cand = sorted((lb, i, j) for i, a in enumerate(TB) for j, b in enumerate(MB) if box_gap(a.BoundBox, b.BoundBox) < near
                          for lb in (a.distToShape(b)[0],) if lb < max(near, 0.01))
            for lb, i, j in cand:
                if lb >= max(near, 0.01): break
                d = T[i].distToShape(M[j])[0]; near = min(near, d); touch |= d < 0.01
            hits += touch
            if near < best[0]: best = (near, sw)
            q = led(P, sw, ti); es = [e for path in q for e in near_part(path, TALL, 1.0)]
            db = 1.0
            for t_, b_ in zip(T, TB):
                e_ = [e for e in es if e.distToShape(b_)[0] < RB + 1.0]
                if e_: db = min(db, t_.distToShape(Part.makeCompound(e_))[0] - RB)
            near_b = min(near_b, db); bun += db < 0
        check(hits == 0, f"slot {SLOT} active, slot {nb} docked: arms and chains in {len(walk) - 1} positions: {hits} touch, closest " + (f"{near:.2f} mm at swing {best[1]:+.1f}" if near < 6 else "over 6 mm"))
        log(f"info  slot {SLOT}'s bundle rests on slot {nb}'s docked arm or chain in {bun} of {len(walk) - 1} (open since r4, #428)")
    lap("neighbours")
    if "parts" in STAGES:
        # ---- what the ramp has to lift ----
        def moment(vol, y): return vol * RHO * G * (AXIS_Y - y)
        L7 = links(chain(None, 0, 0)[0]); m7a = moment(arm.Volume, arm.CenterOfMass.y); m7c = sum(moment(l.Volume, l.CenterOfMass.y) for l in L7)
        a6 = r6["arm"].Solids[0]; m6a = moment(a6.Volume, a6.CenterOfMass.y); m6c = sum(moment(1160.0, AXIS_Y - r) for r in [122.0 + 9.88 * i for i in range(11)])
        log(f"info  gravity moment about the pivot, solid PETG: r7 arm {m7a:.1f} + chain {m7c:.1f} = {m7a + m7c:.1f} N mm; r6 {m6a:.1f} + {m6c:.1f} = {m6a + m6c:.1f} "
            f"({100 * (1 - (m7a + m7c) / (m6a + m6c)):.0f} % less); arm {arm.Volume * RHO:.1f} g (r6 {a6.Volume * RHO:.1f}), chain {sum(l.Volume for l in L7) * RHO:.1f} g (r6 {11 * 1.16 * 1.27:.1f})")
        check(m7a + m7c < 0.7 * (m6a + m6c), "the moment is at least 30 % under r6's")
        slope = math.radians(10.3) / math.radians(12.0)
        log(f"info  side force at the tip to climb the ramp, frictionless, the bundle's weight not counted: {(m7a + m7c) * slope / 112:.2f} N (r6 {(m6a + m6c) * slope / 112:.2f}); the bundle pulls 0.42 N in all")
        EI = 200e3 * math.pi * 0.4 ** 4 / 64; hold = 2 * EI / 83; sag = sum(l.Volume * RHO * G * (AXIS_Y - D["JOINT_R"] - l.CenterOfMass.y) for l in L7); sag6 = sum(1160 * RHO * G * (4.9 + 9.88 * i) for i in range(10))
        log(f"info  the two 0.4 wires, pre-bent to R 83, hold {hold:.1f} N mm; the chain's own weight at its first joint: r7 {sag:.1f}, r6 {sag6:.1f}; they slide {math.radians(130) * D['WIRE_DZ']:.0f} mm "
            f"in the arm at 130 deg, their bore there is {D['JOINT_R'] - D['MOUTH_R']:.0f} long")
        check(D["JOINT_R"] - D["MOUTH_R"] >= math.radians(130) * D["WIRE_DZ"] + 3, "the wires' ends stay inside the arm's bores: slide + 3 fits")

    lap("moment")
    if "parts" in STAGES:
        # ---- print preparation (outside the history), STL and STEP ----
        prof = os.path.join(REPO, "cad/data/print-profile.json"); CH, TD = printchamfer.profile(prof), td.profile(prof); UP = V(0, 0, 1)
        for n, s in parts.items():
            try: sc, info = printchamfer.chamfer(s, UP, CH["bottom"], CH["top"], CH["step"])
            except Exception as ex: sc, info = s, None; check(False, f"{n}: print chamfers refused ({ex})")
            st, tds = td.teardrop(sc, UP, **TD); acted = [r["action"] for r in tds if r["action"] != "none"]
            if info: log(f"info  {n}: chamfers {info['bottom']} bottom, {info['top']} top ({len(info['reduced'])} reduced, {len(info['failed'])} refused); points {len(acted)}")
            check(st.isValid() and len(st.Solids) == 1 and abs(st.optimalBoundingBox(False, False).ZMin) < 1e-4 and st.Volume > 0.9 * s.Volume, f"{n}: print-ready, one valid solid on the bed ({s.Volume:.0f} -> {st.Volume:.0f} mm3)")
            ready[n] = st.copy()
            if n == "arm" and SIDE < 0: st = st.mirror(V(), V(1, 0, 0))
            c = st.optimalBoundingBox(False, False).Center; st.translate(V(-c.x, -c.y, 0))       # centred, so slice-check's coordinates are the STL's
            m = MeshPart.meshFromShape(Shape=st, LinearDeflection=0.02, AngularDeflection=0.1)
            check(m.isSolid() and not m.hasNonManifolds(), f"{n}: its STL is closed and manifold ({m.CountFacets} facets)")
            fl = floating.floating_starts([V(p.x, p.y, p.z) for p in m.Points], [f.PointIndices for f in m.Facets], 0.0)
            # r6's accepted spot: the bridge joining the cheeks over the groove (owner 2026-12-11)
            free = [x for x in fl if not (n == "arm" and -8 < x[1][2] + c.y and x[1][3] + c.y < -4 and 6 < x[0] < 10)]
            check(not free, f"{n}: nothing starts in mid-air ({[(round(x[0], 1), [round(q, 1) for q in x[1]]) for x in free[:5]]}; accepted {len(fl) - len(free)})")
            m.write(os.path.join(OUT, f"loop_arm_r7_{n}.stl")); st.exportStep(os.path.join(OUT, f"loop_arm_r7_{n}.step"))
            f = h.getObject(f"Baked_{n}") or h.addObject("Part::Feature", f"Baked_{n}"); f.Shape = st; f.Label = f"{n}, as printed (from the script; don't edit)"
        for n, A, B, j, zax in (("link on link", "link", "link", D["PITCH"], LH), ("end on link", "link", "end", D["PITCH"], LH), ("link on arm", "arm", "link", D["JOINT_R"], D["AXIS_H"])):
            vol = lambda a: ready[A].common(bent(ready[B], j, zax, a)).Volume
            v_ = [round(vol(a), 3) for a in (0.0, STOP / 2, STOP)]; up, dn = vol(-3.0), vol(STOP + 2.0)
            check(max(v_) < 0.02 and up > 0.02 and dn > 0.02, f"print-ready {n}: still free from straight to {STOP:.1f} deg ({v_} mm3), still stopped 3 past straight and 2 past {STOP:.1f}")
        h.recompute(); h.saveAs(os.path.join(OUT, "loop_arm_r7_history.FCStd"))

    lap("print prep")
    if "parts" in STAGES:
        # ---- in place: three poses, one tree ----
        # the parts as printed, teardrops and chamfers and all: the owner looked for the teardrops here and found none
        checked = arm; parts.update(ready); arm = ready["arm"].copy()
        if SIDE < 0: arm = arm.mirror(V(), V(1, 0, 0))
        arm.translate(V(0, AXIS_Y, BED_Z))
        for n in ready:
            no = td.missing(ready[n], V(0, 0, 1), **TD)
            check(not no, f"in place: the {n} shown is the printed one, a point on every bore that needs one" + "".join(f"\n      none on {q}" for q in no))
        doc = FreeCAD.newDocument("LoopArmR7"); doc.License, doc.LicenseURL, doc.CreatedBy = h.License, h.LicenseURL, "dvystrcil"
        def add(g, label, s):
            s = s.copy(); s.translate(V(X0, 0, 0)); f = doc.addObject("Part::Feature", "Part"); f.Shape = s; f.Label = label; g.addObject(f)
        fx = doc.addObject("App::DocumentObjectGroup", "Fixed"); fx.Label = "Fixed"; add(fx, "Bracket r7", r6["bracket"])
        turn = max(walk[1:], key=lambda w: chain(w[2], w[0], w[1])[2]); swung = max(walk[1:], key=lambda w: abs(w[0]))
        for nm, (sw, ti, P) in (("docked", walk[0]), ("sharpest turn", turn), ("furthest swing", swung)):
            if nm == "docked": ti = tilt_of(0)
            g = doc.addObject("App::DocumentObjectGroup", "Pose"); g.Label = f"{nm} (swing {sw:+.0f})"
            add(g, f"Arm r7, {nm}", pose(arm, sw, ti)); add(g, f"Yoke (r6), {nm}", pose(r6["yoke"], sw, 0))
            pls, ends, _, _ = chain(P, sw, ti)
            for i, l in enumerate(links(pls)): add(g, f"{'End link' if i == NLINK - 1 else f'Link {i + 1}'}, {nm}", l)
            F = ends[0]; k = min(range(len(P)), key=lambda j: (P[j] - F).Length); m_ = min(range(k, len(P)), key=lambda j: (P[j] - ends[-1]).Length)
            Q = P[:max(k - 1, 1)] + ends + P[min(m_ + 3, len(P) - 1):]
            add(g, f"Bundle, {nm} (solved shape, through the chain)", Part.makeCompound([Part.makeCylinder(RB, (b - a).Length, a, b - a) for a, b in zip(Q, Q[1:]) if (b - a).Length > 1e-3] + [Part.makeSphere(RB, q) for q in Q[1:-1]]))
        doc.recompute()
        # the model itself, read back: r5 in the viewer had its arm lying 450 mm from the pivot, and no check looked
        for nm, (sw, ti, _) in (("docked", walk[0]), ("sharpest turn", turn), ("furthest swing", swung)):
            if nm == "docked": ti = tilt_of(0)
            o = {f.Label.rsplit(",", 1)[0]: f.Shape for f in doc.Objects if f.TypeId == "Part::Feature" and f.Label.endswith(", " + nm)}
            A, want = o["Arm r7"], pose(checked, sw, ti); off = (A.Solids[0].CenterOfMass - want.Solids[0].CenterOfMass - V(X0, 0, 0)).Length
            gaps = [A.distToShape(o["Yoke (r6)"])[0], A.distToShape(o["Link 1"])[0]] + [o[f"Link {i}"].distToShape(o["End link" if i + 1 == NLINK else f"Link {i + 1}"])[0] for i in range(1, NLINK)]
            check(off < 0.3 and max(gaps) < 0.6, f"in place, {nm}: assembled: the arm is where the checks had it ({off:.2f} off, from its chamfers), and yoke, arm and {NLINK} links each sit within {max(gaps):.2f} of the next")
        one = Part.makeCompound([f.Shape for f in doc.Objects if f.TypeId == "Part::Feature" and (f.Label.endswith(", docked") or f.Label.startswith("Bracket")) and not f.Label.startswith("Bundle")])
        MeshPart.meshFromShape(Shape=one, LinearDeflection=0.1, AngularDeflection=0.3).write(os.path.join(OUT, "loop_arm_r7_inplace.stl"))       # to look at
        doc.saveAs(os.path.join(OUT, "loop_arm_r7.FCStd")); log(f"saved in {OUT}")
    log(f"loop_arm_r7: {' '.join(STAGES)}: " + ("OK" if not fails else f"FAILED ({len(fails)})"))


try: main()
except Exception: log("FAILED\n" + traceback.format_exc())
finally: _log.flush(); os._exit(0)
