# vt350#312: the ramp swing arm, first concept (owner 2026-12-06: "start with B", then R 30 makes the roof-exit feed
# work). One tool's arm (slot 3, T2 by default) as plain solids, every size in the table below, to show the owner in
# fc-viewer before it is rebuilt as an editable history (paramdoc) with its print preparation and real fasteners.
#   VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/ramp_arm_concept_fc.py
# Out ($RAMP_ARM_OUT, default ~/Documents/VT350/parts/ramp-arm-concept): ramp_arm_concept.FCStd (bracket, yoke, the arm
# in two poses, the screws as plain stand-ins), and a STEP per part. Log: cad/data/logs/ramp_arm_concept.log.
#
# How it works (bowden_swing_arm.py "ramp 112 20 10 25", SWING_FEED from the roof exit):
#   - the BRACKET bolts to the rear top 4040's front face (Y 480) through its lower slot (Z 660, two M5 + T-nuts). Its top
#     plate runs under the roof felt (Z <= 679) and holds the swivel axis over the roof exit (X of the slot, Y 468). A
#     half RAMP RING round the axis, in front of it, carries the arm: flat at Z 666 within 10 deg of straight forward,
#     sloping down beyond, 2.3 lower past 25 deg (at its outer radius 13: the arm's tip then 20 lower);
#   - the YOKE turns on an M3 (countersunk from the top plate, nyloc under the yoke) and carries two trunnions at Z 670,
#     square to the arm;
#   - the ARM drops onto the trunnions from above through two open slots in its root (the plate above keeps it there), so
#     it swivels with the yoke and tilts on the trunnions; its root rests on the ramp, so its swivel sets its height. At
#     its end, 112 from the axis, an oval RING the bundle slides through (no tie along the arm: the bundle runs free
#     from the roof exit, whose clamp is the feed).
# NOT BUILDABLE AS IS (2026-12-06, cad/studies/ramp_arm_envelope.py): the bar sits in the bundle's feed span in every
# position, and its end blocks the tip ring's bore. Kept as the record of the first concept.
# Keep-out (bowden_swing_arm walks, ramp 10/25): another tool's active arm passes 7.1 mm from this axis at Z <= 660.7,
# never behind it: in front of the axis, nothing of this arm's fixed parts goes below Z 662 outside r 4.
import math, os, sys, traceback

REPO = os.environ.get("VT350_REPO", os.getcwd())
OUT = os.environ.get("RAMP_ARM_OUT", os.path.expanduser("~/Documents/VT350/parts/ramp-arm-concept"))
LOG = os.path.join(REPO, "cad/data/logs/ramp_arm_concept.log")
_log = open(LOG, "w")
def log(*a): _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()

SLOT_X = {1: -409.7, 2: -324.54, 3: -248.42, 4: -156.42, 5: -80.3}       # lrod.EXIT_X
SLOT = int(os.environ.get("RAMP_ARM_SLOT", "3"))
AXIS_Y, FACE_Y, FELT_Z = 468.0, 480.0, 679.0
D = dict(
    ARM_Z=670.0, ARM_W=10.0, ARM_T=8.0, ARM_L=112.0,          # arm mid-plane, bar width / thickness, axis to tip
    ROOT_W=16.4, ROOT_R0=-5.0, ROOT_R1=16.0,                   # the root: width over the cheeks, from behind the axis to
    TAIL_R=8.9,                                                #   the root's tail rounded to r 9.2 (the foot is at 9.5)
    CHEEK_GAP=10.4, RIB_W=2.0, RIB_R0=6.5, RELIEF=2.8,         #   the rib on the centreline rides the ramp; the root's
                                                               #   underside beside it, over the ring, is RELIEF higher                                            #   r 16; the gap between the cheeks (yoke 10 + 0.4)
    YOKE_R=5.0, YOKE_Z0=662.5, YOKE_Z1=675.0, PIN_R=2.5,       # yoke; trunnion radius; its slot in the cheeks 5.2 wide
    RING_R0=8.0, RING_R1=13.0, RING_ZB=662.2, RING_TOP=666.0,  # the ramp ring: radii, bottom, top where flat
    RAMP_A0=10.0, RAMP_A1=25.0, RAMP_SPAN=95.0, TIP_DROP=20.0, # flat within A0, down beyond A1 (deg); ring to +-SPAN
    FOOT_X=26.0, FOOT_Y0=474.0, FOOT_Z0=650.0,                 # foot: half width, front face, bottom (top = plate top)
    FOOT_YM=477.5, FOOT_ZM0=662.8,                             #   thinner where the arm root and trunnions swing past
    PLATE_X=14.0, PLATE_Y0=455.0, PLATE_Z0=675.5, PLATE_Z1=678.8,
    LINK_X0=8.0, LINK_X1=13.0, LINK_Y0=468.5, LINK_Z0=655.0, LINK_Z1=662.5,   # the ring's two links back to the foot (behind the axis)
    M5_X=20.0, M5_Z=660.0, M5_D=5.5,                           # foot screws into the 4040's lower slot
    TIPRING_W=15.0, TIPRING_H=11.0, BORE_W=11.0, BORE_H=7.0, TIPRING_L=12.0,   # the oval tip ring and its bore
)
STEPS = 2.0                     # the ramp's facets, deg (concept; the real part gets a smooth ruled surface)


def ring_drop(a):
    """how far (mm) the ring's top is below RING_TOP at swing a (deg from straight forward), at its outer radius"""
    a = abs(a); full = D["RING_R1"] * D["TIP_DROP"] / D["ARM_L"]
    return 0.0 if a <= D["RAMP_A0"] else full if a >= D["RAMP_A1"] else full * (a - D["RAMP_A0"]) / (D["RAMP_A1"] - D["RAMP_A0"])


def main():
    import FreeCAD, Part
    V = FreeCAD.Vector; X0 = SLOT_X[SLOT]; O = V(X0, AXIS_Y, 0)
    box = lambda x0, x1, y0, y1, z0, z1: Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    errs = []
    def check(ok, msg):
        log(("ok   " if ok else "FAIL ") + msg)
        if not ok: errs.append(msg)

    # ---- the bracket (local: axis at X 0, Y = AXIS_Y; forward is -Y) ----
    foot = box(-D["FOOT_X"], D["FOOT_X"], D["FOOT_Y0"], FACE_Y, D["FOOT_Z0"], D["PLATE_Z1"]).cut(
        box(-D["FOOT_X"] - 1, D["FOOT_X"] + 1, D["FOOT_Y0"] - 1, D["FOOT_YM"], D["FOOT_ZM0"], D["PLATE_Z0"]))
    plate = box(-D["PLATE_X"], D["PLATE_X"], D["PLATE_Y0"], FACE_Y, D["PLATE_Z0"], D["PLATE_Z1"])
    secs = []
    a = -D["RAMP_SPAN"]
    while a < D["RAMP_SPAN"] - 1e-9:
        b = min(a + STEPS, D["RAMP_SPAN"]); top = D["RING_TOP"] - ring_drop((a + b) / 2)
        r0, r1 = D["RING_R0"], D["RING_R1"]
        pts = []
        for r, t in ((r0, a), (r1, a), (r1, b), (r0, b)):
            th = math.radians(t); pts.append(V(r * math.sin(th), AXIS_Y - r * math.cos(th), D["RING_ZB"]))
        w = Part.makePolygon(pts + [pts[0]])
        secs.append(Part.Face(w).extrude(V(0, 0, top - D["RING_ZB"])))
        a = b
    ring = secs[0].fuse(secs[1:]).removeSplitter()
    links = [box(s * D["LINK_X1"] if s < 0 else s * D["LINK_X0"], s * D["LINK_X0"] if s < 0 else s * D["LINK_X1"],
                 D["LINK_Y0"], D["FOOT_Y0"] + 0.01, D["LINK_Z0"], D["LINK_Z1"]) for s in (-1, 1)]
    bracket = foot.fuse([plate, ring] + links).removeSplitter()
    holes = [Part.makeCylinder(D["M5_D"] / 2, 20, V(s * D["M5_X"], D["FOOT_Y0"] - 5, D["M5_Z"]), V(0, 1, 0)) for s in (-1, 1)]
    holes.append(Part.makeCylinder(1.7, 30, V(0, AXIS_Y, D["YOKE_Z0"] - 1), V(0, 0, 1)))
    holes.append(Part.makeCone(1.7, 3.3, 1.7, V(0, AXIS_Y, D["PLATE_Z1"] - 1.7), V(0, 0, 1)))   # M3 countersink
    bracket = bracket.cut(holes)

    # ---- the yoke (turns with the arm; built pointing forward) ----
    yoke = Part.makeCylinder(D["YOKE_R"], D["YOKE_Z1"] - D["YOKE_Z0"], V(0, AXIS_Y, D["YOKE_Z0"]))
    pins = [Part.makeCylinder(D["PIN_R"], D["ROOT_W"] / 2 - 0.2 - D["YOKE_R"] + 1, V(s * (D["YOKE_R"] - 1), AXIS_Y, D["ARM_Z"]),
                              V(s, 0, 0)) for s in (-1, 1)]
    yoke = yoke.fuse(pins).cut(Part.makeCylinder(1.7, 30, V(0, AXIS_Y, D["YOKE_Z0"] - 1))).removeSplitter()

    # ---- the arm (built level, pointing forward) ----
    z0, z1 = D["ARM_Z"] - D["ARM_T"] / 2, D["ARM_Z"] + D["ARM_T"] / 2
    root = box(-D["ROOT_W"] / 2, D["ROOT_W"] / 2, AXIS_Y - D["ROOT_R1"], AXIS_Y - D["ROOT_R0"], z0, z1)
    root = root.common(Part.makeCylinder(D["TAIL_R"], 50, V(0, AXIS_Y, 640)).fuse(       # the tail rounded about the axis
        box(-50, 50, AXIS_Y - 50, AXIS_Y, 640, 700)))
    gap = box(-D["CHEEK_GAP"] / 2, D["CHEEK_GAP"] / 2, AXIS_Y - D["YOKE_R"] - 1.5, AXIS_Y - D["ROOT_R0"] + 1, z0 - 1, z1 + 1)
    slot = box(-D["ROOT_W"], D["ROOT_W"], AXIS_Y - D["PIN_R"] - 0.1, AXIS_Y + D["PIN_R"] + 0.1, D["ARM_Z"] - 0.1, z1 + 1)
    slot = slot.fuse(Part.makeCylinder(D["PIN_R"] + 0.1, 2 * D["ROOT_W"], V(-D["ROOT_W"], AXIS_Y, D["ARM_Z"]), V(1, 0, 0)))
    tip_y = AXIS_Y - D["ARM_L"]
    bar = box(-D["ARM_W"] / 2, D["ARM_W"] / 2, tip_y + D["TIPRING_L"] / 2 - 0.5, AXIS_Y - D["ROOT_R1"] + 0.5, z0, z1)
    def oval(w, h, y, L):
        c = V(0, y, D["ARM_Z"]); e = Part.Ellipse(c + V(w / 2, 0, 0), c + V(0, 0, h / 2), c)   # in the X-Z plane
        f = Part.Face(Part.Wire(e.toShape()))
        return f.extrude(V(0, -L, 0))
    tipring = oval(D["TIPRING_W"], D["TIPRING_H"], tip_y + D["TIPRING_L"] / 2, D["TIPRING_L"])
    tipring = tipring.cut(oval(D["BORE_W"], D["BORE_H"], tip_y + D["TIPRING_L"] / 2 + 1, D["TIPRING_L"] + 2))
    ann = Part.makeCylinder(D["RING_R1"] + 1.5, D["RELIEF"] + 1, V(0, AXIS_Y, z0 - 1)).cut(
        Part.makeCylinder(D["RING_R0"] - 0.5, D["RELIEF"] + 3, V(0, AXIS_Y, z0 - 2)))      # over the ring, all round
    relief = [ann.common(box(-50, 50, AXIS_Y - 50, AXIS_Y + 50, 600, 700)).cut(
        box(-D["RIB_W"] / 2, D["RIB_W"] / 2, AXIS_Y - 50, AXIS_Y - D["RING_R0"] + 0.5, 600, 700))]   # but the rib
    arm = root.fuse([bar, tipring]).cut([gap, slot] + relief).removeSplitter()

    for n, s in (("bracket", bracket), ("yoke", yoke), ("arm", arm)):
        check(s.isValid() and len(s.Solids) == 1, f"{n}: one valid solid, {s.Volume:.0f} mm3")

    def pose(shape, swing, tilt):
        s = shape.copy()
        s.rotate(V(0, AXIS_Y, D["ARM_Z"]), V(1, 0, 0), tilt)            # tip down: about the trunnion axis (X), + = tip down
        s.rotate(V(0, AXIS_Y, 0), V(0, 0, 1), swing)                     # swivel, + towards +X
        return s

    def tilt_at(swing):
        """the arm rests where the ring is highest under its rib (half width RIB_W/2) at the ring's outer radius"""
        half = math.degrees(math.asin(D["RIB_W"] / 2 / D["RING_R1"])) + STEPS
        a = max(0.0, abs(swing) - half)
        return math.degrees(math.atan2(ring_drop(a), D["RING_R1"]))

    # ---- checks: the arm rides the ramp, nothing collides, the keep-out holds ----
    for sw in (0, 10, 17.5, 25, 45, 90, -60, -90):
        t = tilt_at(sw); A = pose(arm, sw, t); Y = pose(yoke, sw, 0)
        tip = pose(Part.Vertex(V(0, tip_y, D["ARM_Z"])), sw, t).Point
        hits = {n: A.common(o).Volume for n, o in (("bracket", bracket), ("yoke", Y))}
        hits["yoke/bracket"] = Y.common(bracket).Volume
        lowest = min(v.Point.z for v in A.Vertexes if (V(v.Point.x, v.Point.y, 0) - V(0, AXIS_Y, 0)).Length < D["RING_R1"] + 0.5)
        gap_ring = A.distToShape(bracket)[0]
        cm = A.common(bracket)
        if cm.Volume > 0.5: log(f"      overlap box X {cm.BoundBox.XMin:.1f}..{cm.BoundBox.XMax:.1f} Y {cm.BoundBox.YMin:.1f}..{cm.BoundBox.YMax:.1f} Z {cm.BoundBox.ZMin:.2f}..{cm.BoundBox.ZMax:.2f}")
        check(all(h < 0.5 for h in hits.values()),
              f"swing {sw:+5.1f}: tilt {t:4.1f} deg, tip Z {tip.z:.1f} ({D['ARM_Z'] - tip.z:4.1f} down); overlaps "
              + ", ".join(f"{k} {v:.2f}" for k, v in hits.items()) + f" mm3; arm to bracket {gap_ring:.2f}")
    check(abs(ring_drop(30) * D["ARM_L"] / D["RING_R1"] - D["TIP_DROP"]) < 0.01, "the ring's drop gives the study's 20 at the tip")
    keep = box(-40, 40, AXIS_Y - 40, AXIS_Y, 600, 662).cut(Part.makeCylinder(4, 100, V(0, AXIS_Y, 590)))
    inn = bracket.common(keep).Volume + yoke.common(keep).Volume
    check(inn < 0.01, f"in front of the axis, nothing fixed below Z 662 outside r 4 ({inn:.3f} mm3)")
    zmax = max(s.BoundBox.ZMax for s in (bracket, yoke, pose(arm, 0, 0)))
    check(zmax <= FELT_Z, f"everything under the roof felt (top Z {zmax:.2f} <= {FELT_Z})")
    check(bracket.BoundBox.YMax <= FACE_Y + 1e-6, f"the bracket stops at the 4040's front face (Y {bracket.BoundBox.YMax:.2f})")

    # ---- save: the parts in the printer's frame, the arm up (forward) and down (swung 60) ----
    doc = FreeCAD.newDocument("RampArm")
    doc.License, doc.LicenseURL = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html"
    grp = doc.addObject("App::DocumentObjectGroup", "Group"); grp.Label = f"Ramp arm, slot {SLOT} (concept, #312)"
    os.makedirs(OUT, exist_ok=True)
    shown = [("Bracket (bolts to the rear top 4040)", bracket), ("Yoke, arm up (docked, straight forward)", pose(yoke, 0, 0)),
             ("Arm up (docked, straight forward)", pose(arm, 0, 0)),
             ("Yoke, arm down (swung 60 deg)", pose(yoke, 60, 0)), ("Arm down (swung 60 deg, on the ramp's low part)",
                                                                    pose(arm, 60, tilt_at(60))),
             ("M3 axis screw (stand-in)", Part.makeCylinder(1.5, 20, V(0, AXIS_Y, D["YOKE_Z0"] - 4))),
             ] + [(f"M5 foot screw {i} (stand-in)", Part.makeCylinder(2.5, 16, V(s * D["M5_X"], D["FOOT_Y0"] - 5, D["M5_Z"]), V(0, 1, 0)))
                  for i, s in enumerate((-1, 1), 1)]
    for label, s in shown:
        s = s.copy(); s.translate(V(X0, 0, 0))
        f = doc.addObject("Part::Feature", "Part"); f.Shape = s; f.Label = label; grp.addObject(f)
    for n, s in (("bracket", bracket), ("yoke", yoke), ("arm", arm)):
        s = s.copy(); s.translate(V(X0, 0, 0)); s.exportStep(os.path.join(OUT, f"ramp_arm_{n}.step"))
    doc.recompute(); fn = os.path.join(OUT, "ramp_arm_concept.FCStd"); doc.saveAs(fn)
    log(f"saved {fn}")
    log("ramp_arm_concept: " + ("OK" if not errs else f"FAILED ({len(errs)})"))


try: main()
except Exception: log("FAILED\n" + traceback.format_exc())
finally:
    _log.flush(); os._exit(0)
