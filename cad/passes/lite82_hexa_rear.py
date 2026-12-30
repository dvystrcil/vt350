# lite-81 + vt350-ebox-4 -> lite-82 + vt350-ebox-5 (vt350#336): the Nitehawk Hexa moves from the e-box to the back of
# the printer, high up behind the roof exit clamps; lite-40's cable channel goes.
#
#   VT350_REPO=$PWD $APP freecadcmd $PWD/cad/passes/lite82_hexa_rear.py     dry run (never saves)
#   PASS_GUI_NOTICE=none xvfb-run -a $APP $PWD/cad/passes/lite82_hexa_rear.py   GUI run: saves both if every check passes
#
# Why (owner 2026-11-27, #336): the O2S cables don't reach the e-box (the O2S's own cable is 1.52 m, the spare
# Nitehawk-36 cable 2.13 m; lite-81's routes to the channel's end were 2.09-2.49 m), and a USB hub can't help: the
# cables carry the toolboards' 24 V too, so they have to end at the Hexa. "The answer is to move the nitehexa. and perhaps
# mount it to the rear so it cleans up the roof a bit." Choices: the Hexa HIGH, BEHIND the clamps, hanging from the rear
# top 4040; the cables keep the roof clamps (lite-70) and drop a short way to it. LDO also advise against putting the
# Hexa in a heated chamber (docs.ldomotors.com/en/Toolboard/Nitehawk-Hexa, max 55 C ambient): behind the frame it isn't.
#
# The Hexa (an OUTSIDE-SIZE STAND-IN: LDO's STEP has no licence in MotorDynamicsLab/Nitehawk-Hexa, so it was only
# measured, never imported): the PCB 135 x 41.9 x 1.6, M3 holes 129 x 28 (3 mm in from the ends), six Microfit 3.0 2x3
# umbilical ports on the top edge at an 18.9 pitch, mating up the board (in its plane); the 24 V screw terminal, the
# upstream USB-C and the aux USB-A on the bottom edge. It stands upright in the plane X-Z, ports UP, components facing
# BACK (+Y: the terminal's screws face the person working behind the printer), ports 1..5 centred on the five clamps
# (port 6 and the USB-A spare, at the left). Port 1 is at the right seen from the front, so slot n plugs into port 6 - n.
# A Microfit plug (12.6 x 10 x 10, a stand-in) on ports 1..5; each cable leaves its plug straight up.
#
# Each O2S cable: lite-81's run is kept up to the clamp's end (Ctop, on the clamp's cable axis, lite-70); from there a
# new TAIL, a cubic Bezier that leaves along the clamp axis (45 deg up and back) and arrives straight down into its
# plug. The handles are searched per cable (shortest tail with bend R >= MIN_R (51), clear of the roof and the 4040's
# corner, of the EMU's tubes (emu-4) and of the tails already placed, centre slot first). The Hexa's height and depth
# come from the same search over the board's position (LITE82_POSITION_SEARCH=1 re-runs it and logs the table; the
# pick is the shortest total that every tail reaches; the height is set by the holder (below): cable axis Y 592,
# plug tops Z 687, 2026-11-29).
#
# The HOLDER (printed, ONE part, no supports; owner 2026-11-29: raise the plate until its bottom is flush with the
# arms', so the bottom is the print bed side):
#  - the PLATE: 4 thick, the board's outline + 10 at each end, its bottom at Z 632 (the arms' bottom), with 4 bosses
#    to the board's back (6.15 tall: the ports' through-hole pins reach 4.7 behind the board, 1.5 clear of the plate),
#    diamond-shaped (45 degree faces, so they print standing) with an M3 heat-set insert in each.
#  - 2 ARMS, one at each end: a foot on the rear top 4040's back face with 2 x M5 into drop-in T-nuts in its slots at
#    Z 660 and 680, and a beam back to the plate, 12 wide in X, its bottom on the same plane as the plate's.
#  Hardware (listed, not modelled): 4 M3x6 + 4 M3 inserts (board), 4 M5x10 + 4 M5 drop-in T-nuts (to the 4040).
#
# REMOVED: lite-40/71's channel (5 body + 5 cover segments, 4 posts, 2 arms). The e-box rear panel's notches round
# lite-40's first arms (lite-59, at Z 460 / 620) are filled. ebox-5 = ebox-4 without the Hexa's block; F7 (24 V) stays
# and now feeds the Hexa outside (its feed: AC3, logged as a follow-up with its length).
#
# Checks (refuses to save on any): the parts found (16 channel parts, nothing else uses them; 5 cables and their sweep
# stand-ins; the Hexa block in ebox-4); every tail: R >= MIN_R, one valid pipe of pi r^2 L (+-1 %), its centre line >=
# RC + CLR off every part near it (the clamp it leaves exempt for its first 8 mm), the EMU tubes, the other tails; each
# kept run ends on the clamp axis at Ctop; the new rigid parts overlap nothing (and not each other, but the designed
# contacts, none); the holder clear of the ports' pins; chamfers none missed; the sweep stand-ins hold the new tails;
# roles; solids -16 + new.
import FreeCAD, Part, os, sys, math, json
_REPO = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(_REPO, "platform/freecad"), os.path.join(_REPO, "platform/render"),
                os.path.join(_REPO, "cad/passes"), os.path.join(_REPO, "cad/scripts")]
os.environ["LITE78_AS_LIB"] = "1"; os.environ["LITE81_AS_LIB"] = "1"
import preflight
import litelib, linkgeo, bezier, colours, printchamfer
import lite78_front17 as l78
import lite81_arms_dancers as l81
from litelib import MODELS
V = FreeCAD.Vector
SRC, DST = f"{MODELS}/vt350-lite-81.FCStd", f"{MODELS}/vt350-lite-82.FCStd"
EBOX4, EBOX5 = f"{MODELS}/vt350-ebox-4.FCStd", f"{MODELS}/vt350-ebox-5.FCStd"
# LITE82_PREVIEW=<dir>: a GUI run saves both models there instead (renders for the owner before the pass is final;
# the same checks must pass first), as lite-81's preview did.
_PV = os.environ.get("LITE82_PREVIEW")
if _PV: DST, EBOX5 = f"{_PV}/vt350-lite-82-preview.FCStd", f"{_PV}/vt350-ebox-5.FCStd"
EMU4 = f"{MODELS}/vt350-emu-4.FCStd"                    # read only: the EMU's tubes over the clamps
CHAMFER = printchamfer.profile(os.path.join(_REPO, "cad/data/print-profile.json"))
BED = json.load(open(os.path.join(_REPO, "cad/data/print-profile.json")))["bed_mm"]
TOL = 1e-3

# ---- the clamps' cable axis (lite-36 / lite-70)
R_T, RC = 4.12 / 2, 5.1 / 2
SEP = R_T + RC + 1.6                                     # the cable beside the tube in the clamp, centre to centre
CL_S1 = 46.0 - 11.0 / math.sin(math.radians(45))         # the clamp's top end along the axis from Z 690 (lite-70)
MIN_R = 10 * 2 * RC                                      # 51: o2s_route.MIN_R (10 x OD, assumed)
HEADS = [(1, "Bowden Left", -1), (2, "Bowden slot 2", -1), (3, "Bowden slot 3", +1), (4, "Bowden slot 4", -1),
         (5, "Bowden Right", +1)]
CABLE = "O2S USB cable slot {n} "
CLAMP = "Roof exit clamp {part} slot {n} (vt350, GPL-3.0-or-later)"
CHANNEL = ("Cable channel body segment ", "Cable channel cover segment ", "Cable channel post ", "Cable channel arm ")
N_CHANNEL = 16

# ---- the Hexa (measured from LDO's V1.3 STEP; board frame: bx along the ports' row, by up the board towards the
# ports, bz out of the component side; the M3 hole at bx 0, by 0)
PCB = (-3.0, 132.0, -10.88, 31.0, -1.6, 0.0)
HOLES = [(0.0, 0.0), (0.0, 28.0), (129.0, 0.0), (129.0, 28.0)]
HOLE_R = 1.6
PORT_BX = [9.755 + 18.9 * k for k in range(6)]          # ports 1..6, centres
HEADER = (-6.575, 6.575, 17.61, 29.85, 0.0, 7.23)        # about each port's centre in bx; its pins reach bz -4.72
PIN_BZ = -4.72
TERMINAL = (26.12, 50.12, -10.44, 6.06, 0.0, 18.3)
USB_C = (55.59, 64.53, -2.73, 5.02, 0.0, 3.26)
USB_A = (111.36, 126.04, -3.70, 10.61, 0.0, 6.80)
PLUG = (-6.3, 6.3, 31.0, 41.0, -3.75, 6.25)              # a Microfit 3.0 2x3 plug (stand-in), on the board's edge
CABLE_BZ, CABLE_BY = 1.25, 41.0                          # the cable leaves the plug here, along +by
# ---- where (the position search's pick; see the header)
Y_CABLE = 592.0                                          # the cable's axis behind the board (Z_PLUG: below)
# ---- the holder
PLATE_T, MARGIN, BOSS_GAP = 4.0, 10.0, 6.15              # plate thickness; past the board's ends; boss height
BOSS_R, INSERT_R, INSERT_D = 3.5, 2.0, 5.0               # boss radius; M3 heat-set insert hole (4.0) and depth
PLATE_Z = (-14.0, 35.0)                                  # in by: the plate's bottom / top (past the top bosses, by 28 + 3.5)
BAR_Y, BAR_Z = 520.0, (650.0, 690.0)                     # the rear top 4040's back face; its height
FOOT_T, ARM_W = 6.0, 12.0
ARM_BEAM_Z = (632.0, 652.0)                              # the beam's height (below the 4040's lower slot)
M5_Z, M5_R, M3_R = (660.0, 680.0), 2.75, 1.7
Z_PLUG = ARM_BEAM_Z[0] - PLATE_Z[0] + CABLE_BY           # 687: the plate's bottom flush with the arms' (owner
                                                         # 2026-11-29), so the board sits 13 higher than the first draft
# ---- clearances
CLR = 0.3                                                # a tail's surface to any part
CLR_SEARCH = 0.6                                         # the search's margin (sampled points)
ROOF_TOP = 698.2                                         # the roof panel's paint, top
EXEMPT_CLAMP_MM = 8.0
SLACK = 50.0                                             # mm a cable needs beyond its modelled length to plug in
CABLES_OWNED = {"O2S's own cable": 1520.0, "Nitehawk-36 spare cable": 2130.0}
HEXA_E = "Nitehawk Hexa on the owner's printed holder, upright [m 44 x 139, a 57 deep]"
ENV = "Ebox envelope (contents in vt350-ebox-4.FCStd)"
OLD_ARM_Z = ((452.0, 468.0), (612.0, 628.0))             # lite-40's arms (ARM_Z 460 / 620, 12 tall) + lite-59's 1 mm
ROLE = {"board": "black_plastic", "conn": "black_plastic", "plug": "black_plastic", "holder": "printed"}
RGB = {"black_plastic": (0.09, 0.09, 0.09), "printed": (0.9, 0.89, 0.87)}


def unit(v): return v * (1.0 / v.Length)


class Frame:
    """The board frame (bx, by, bz) -> world: X = x0 - bx, Z = zb + by, Y = yf + bz."""
    def __init__(self, x0, yf, zb): self.x0, self.yf, self.zb = x0, yf, zb

    def pt(self, bx, by, bz): return V(self.x0 - bx, self.yf + bz, self.zb + by)

    def box(self, bx0, bx1, by0, by1, bz0, bz1):
        return litelib.box(self.x0 - bx1, self.x0 - bx0, self.yf + bz0, self.yf + bz1, self.zb + by0, self.zb + by1)

    def cyl_bz(self, bx, by, r, bz0, bz1):
        return Part.makeCylinder(r, bz1 - bz0, self.pt(bx, by, bz0), V(0, 1, 0))


def bez_pts(P, n):
    return [bezier_at(P, i / n) for i in range(n + 1)]


def bezier_at(P, u):
    v = 1 - u
    return P[0] * (v ** 3) + P[1] * (3 * v * v * u) + P[2] * (3 * v * u * u) + P[3] * (u ** 3)


def polylen(pts): return sum((b - a).Length for a, b in zip(pts, pts[1:]))


def search_tails(ctops, Dv, ports, y_cab, z_plug, emu_pts, order):
    """{n: (length, a, b, poles, R min)} or (None, failing n): per cable the shortest cubic Bezier tail from Ctop (along
    Dv) to its plug's top (arriving straight down) with R >= MIN_R, clear of the roof / 4040 corner, the EMU tubes'
    surface points and the tails placed before it (`order`)."""
    import numpy as np
    E = np.array(emu_pts)
    A = list(range(5, 135, 5))
    done, out = {}, {}
    Z = V(0, 0, 1)
    for n in order:
        P3 = V(ports[n], y_cab, z_plug)
        cands = []
        for a in A:
            for b in A:
                P = [ctops[n], ctops[n] + Dv * a, P3 + Z * b, P3]
                r = bezier.min_radius([tuple(q) for q in P], 300)
                if r < MIN_R: continue
                pts = bez_pts(P, 200)
                if any(q.y > 470 and q.y < BAR_Y + RC + 1.0 and q.z < ROOF_TOP + RC + 1.0 for q in pts[5:]): continue
                cands.append((polylen(pts), a, b, P, r, pts))
        cands.sort(key=lambda c: c[0])
        pick = None
        for L, a, b, P, r, pts in cands:
            B = np.array([(q.x, q.y, q.z) for q in pts])
            lo, hi = B.min(0) - 10, B.max(0) + 10
            m = np.all((E > lo) & (E < hi), axis=1)
            if m.any() and np.min(np.linalg.norm(B[3::2, None, :] - E[m][None, :, :], axis=2)) < RC + CLR_SEARCH: continue
            if any(np.min(np.linalg.norm(B[:, None, :] - o[None, ::2, :], axis=2)) < 2 * RC + CLR_SEARCH for o in done.values()):
                continue
            pick = (L, a, b, P, r); done[n] = B; break
        if pick is None: return None, n
        out[n] = pick
    return out, None


def sweep_tail(P):
    """The tail's pipe: a circle swept along the Bezier (Frenet, then not). -> (solid, edge)"""
    c = Part.BezierCurve(); c.setPoles(P); e = c.toShape()
    prof = Part.Wire([Part.makeCircle(RC, e.valueAt(e.FirstParameter), e.tangentAt(e.FirstParameter))])
    for frenet in (True, False):
        try:
            s = Part.Wire([e]).makePipeShell([prof], True, frenet)
            s = s if s.ShapeType == "Solid" else Part.Solid(s)
            if s.Volume < 0: s.reverse()
            if s.isValid(): return s, e
        except Part.OCCError:
            continue
    return None, e


def cut_run(shape, ctop, Dv):
    """The pieces of a run on the chamber side of the plane through ctop (normal Dv), in front of the frame's back
    (Y < 500): lite-81's runs are compounds of kept pieces (some overlapping); each solid is cut on its own."""
    hs = Part.makeCylinder(3000, 6000, ctop - Dv * 6000, Dv)
    kept = []
    for s in shape.Solids:
        b = s.BoundBox
        side = [(V(x, y, z) - ctop).dot(Dv) for x in (b.XMin, b.XMax) for y in (b.YMin, b.YMax) for z in (b.ZMin, b.ZMax)]
        if max(side) < 0:
            if b.YMax < 500: kept.append(s)
        elif min(side) < 0:
            kept += [x for x in s.common(hs).Solids if x.BoundBox.YMax < 500 and x.Volume > 1e-6]
    return kept


def main(p):
    pr = p.open(SRC); doc = pr.doc
    by = {o.Label: o for o in doc.Objects}
    cmap = colours.load(f"{_REPO}/cad/render/colours.json")
    n_before = len(pr.leaves)
    # ---- what this pass replaces
    chan = [o for o in pr.leaves if o.Label.startswith(CHANNEL)]
    p.check(len(chan) == N_CHANNEL, f"lite-40/71's channel: {len(chan)} parts (body + cover segments, posts, arms; want {N_CHANNEL})")
    names = {o.Name for o in chan}
    users = sorted({u.Label for o in chan for u in o.InList if u.Name not in names
                    and u.TypeId != "App::DocumentObjectGroup" and not u.TypeId.startswith("App::Part")})
    p.check(not users, f"nothing else uses the channel's parts (links, features): {users[:6]}")
    cables = {n: [o for o in pr.leaves if o.Label.startswith(CABLE.format(n=n))] for n, _, _ in HEADS}
    p.check(all(len(v) == 1 and v[0].TypeId == "Part::Feature" for v in cables.values()), "the 5 O2S cables, one Part::Feature each")
    sweeps = {n: [o for o in doc.Objects if getattr(o, "SweepStandIn", False) and getattr(o, "StandInFor", "") == cables[n][0].Name]
              for n, _, _ in HEADS if len(cables[n]) == 1}
    p.check(all(len(v) == 1 for v in sweeps.values()), f"each cable's sweep stand-in (lite-81): {[len(v) for v in sweeps.values()]}")
    env = [o for o in pr.leaves if o.Label == ENV]
    p.check(len(env) == 1, f"the e-box envelope labelled for ebox-4 ({len(env)})")
    panel = [o for o in pr.leaves if o.Label == "E-box rear panel (3 mm)"]
    paint = [o for o in pr.leaves if o.Label == "E-box rear panel (3 mm) paint, outside"]
    p.check(len(panel) == 1 and len(paint) == 1 and panel[0].TypeId == "Part::Feature" and paint[0].TypeId == "Part::Feature",
            "the e-box rear panel and its paint, plain Part::Features")
    if p.errs: return p.finish([])
    cables = {n: v[0] for n, v in cables.items()}; sweeps = {n: v[0] for n, v in sweeps.items()}
    # ---- the clamps' cable axes, measured from the tubes as lite-36/70 did
    ctop, Dv = {}, None
    for n, tlab, sg in HEADS:
        t = by[tlab]
        cs = []
        for z in (690.0, 700.0):
            sec = pr.shapes[t.Name].slice(V(0, 0, 1), z)
            p.check(len(sec) == 1, f"slot {n}: {tlab} cut by Z {z} in one loop ({len(sec)})")
            if len(sec) != 1: return p.finish([])
            cs.append(Part.Face(sec[0]).CenterOfMass)
        d = cs[1] - cs[0]
        p.check(abs(d.x) / d.Length < 1e-3 and abs(d.y - d.z) / d.Length < 1e-3, f"slot {n}: exit axis 45 deg up and back in X = const ({d})")
        Dv = unit(V(0, d.y, d.z))
        ctop[n] = cs[0] + V(sg * SEP, 0, 0) + Dv * CL_S1
    if p.errs: return p.finish([])
    # ---- the EMU's tubes (emu-4), for the clearance of the tails
    em = p.open(EMU4)
    emu_tubes = [o for o in em.leaves if o.Label.startswith("Bowden lane ")]
    p.check(len(emu_tubes) == 5, f"emu-4: the 5 tubes from the roof exits ({len(emu_tubes)})")
    if p.errs: return p.finish([])
    emu_shapes = {o.Label: em.shapes[o.Name] for o in emu_tubes}
    emu_pts = [(q.x, q.y, q.z) for s in emu_shapes.values() for q in s.tessellate(0.1)[0][::3] if q.y > 430]
    # ---- where the Hexa goes: ports 1..5 centred on the clamps' cable axes
    cx = [ctop[n].x for n, _, _ in HEADS]
    x0 = sum(cx) / 5 + PORT_BX[2]
    port_of = {n: 6 - n for n, _, _ in HEADS}          # slot n -> port 6 - n (port 1 at the right seen from the front)

    def frame_at(y_cab, z_plug): return Frame(x0, y_cab - CABLE_BZ, z_plug - CABLE_BY)
    def ports_at(F): return {n: F.pt(PORT_BX[port_of[n] - 1], CABLE_BY, CABLE_BZ).x for n, _, _ in HEADS}
    order = [3, 2, 4, 1, 5]
    if os.environ.get("LITE82_POSITION_SEARCH"):
        table = []
        for yc in range(560, 592, 2):
            for zp in range(650, 702, 2):
                F = frame_at(float(yc), float(zp))
                res, bad = search_tails(ctop, Dv, ports_at(F), float(yc), float(zp), emu_pts, order)
                table.append((yc, zp, round(sum(r[0] for r in res.values())) if res else f"slot {bad} fails"))
        ok = sorted([t for t in table if isinstance(t[2], int)], key=lambda t: t[2])
        p.log(f"position search: {len(ok)} of {len(table)} positions work; best 10: {ok[:10]}")
    F = frame_at(Y_CABLE, Z_PLUG)
    ports = ports_at(F)
    tails, bad = search_tails(ctop, Dv, ports, Y_CABLE, Z_PLUG, emu_pts, order)
    p.check(tails is not None, f"every tail found at cable Y {Y_CABLE}, plug tops Z {Z_PLUG} (fails: slot {bad})")
    if p.errs: return p.finish([])
    for n, (L, a, b, P, r) in sorted(tails.items()):
        p.log(f"slot {n} -> port {port_of[n]} (X {ports[n]:.2f}): tail {L:.0f} mm, handles {a}/{b}, R min {r:.1f}")
    # ---- the tails as pipes; the kept runs
    new_cab, new_sw, data, tail_edge = {}, {}, {}, {}
    life = json.load(open(os.path.join(_REPO, "cad/data/logs/lite81_arms_dancers.json")))["routes"]
    for n, _, _ in HEADS:
        L, a, b, P, r = tails[n]
        tail, e = sweep_tail(P)
        want = math.pi * RC * RC * e.Length
        p.check(tail is not None and abs(tail.Volume - want) < 0.01 * want,
                f"slot {n}: the tail one valid pipe, {e.Length:.0f} mm, {tail.Volume if tail else 0:.0f} mm3 (pi r^2 L {want:.0f})")
        if tail is None: continue
        tail_edge[n] = e
        kept = cut_run(pr.shapes[cables[n].Name], ctop[n], Dv)
        ends = [f for k in kept for f in k.Faces if isinstance(f.Surface, Part.Plane)
                and abs(abs(f.normalAt(0, 0).dot(Dv)) - 1) < 1e-6 and (f.CenterOfMass - ctop[n]).Length < 0.05]
        p.check(len(ends) == 1, f"slot {n}: the kept run ends on the clamp axis at the clamp's end ({len(ends)} end face(s); "
                f"{len(kept)} kept pieces)")
        top = [k for k in kept if any(f.isSame(g) for g in ends for f in k.Faces)]        # ceiling (Z 679) -> Ctop
        kept_mm = sum(k.Volume for k in top) / (math.pi * RC * RC)
        lock = life[str(n - 1)]["cable_len"] + kept_mm + e.Length
        fits = [k for k, v in CABLES_OWNED.items() if lock + SLACK <= v]
        data[n] = dict(port=port_of[n], tail_mm=round(e.Length), r_min=round(r, 1), handles=(a, b),
                       lock_to_hexa_mm=round(lock), ceiling_to_clamp_end_mm=round(kept_mm), fits=fits)
        p.log(f"slot {n}: lock to Hexa port {port_of[n]}: {lock:.0f} mm (lite-81's lock to ceiling {life[str(n - 1)]['cable_len']} + "
              f"ceiling to the clamp's end {kept_mm:.0f} + tail {e.Length:.0f}); with {SLACK:.0f} slack it fits: {fits or 'neither owned cable'}")
        new_cab[n] = Part.makeCompound(kept + [tail])
        skept = cut_run(pr.shapes[sweeps[n].Name], ctop[n], Dv)
        envl, worst, ncyl = l81.run_envelope(tail, [tuple(q) for q in e.discretize(Distance=2.0)], RC)
        p.check(ncyl > 0 and worst <= l81.ENV_PAD - 0.05, f"slot {n}: the tail's sweep stand-in: {ncyl} cylinders, the spline within "
                f"{worst:.3f} mm of their axis")
        new_sw[n] = Part.makeCompound(skept + [envl])
    if p.errs: return p.finish([])
    # ---- the Hexa stand-in and the holder
    parts = []                                            # (key, label, shape, role)
    parts.append(("board", "Nitehawk Hexa board (LDO, V1.3; outside-size stand-in from LDO's outline) [lite-82, #336]",
                  F.box(*PCB).cut(Part.makeCompound([F.cyl_bz(x, y, HOLE_R, -3, 1) for x, y in HOLES])), "board"))
    for k, bx in enumerate(PORT_BX):
        h = HEADER
        parts.append((f"port{k + 1}", f"Nitehawk Hexa port {k + 1}, Microfit 3.0 2x3 (stand-in) [lite-82, #336]",
                      F.box(bx + h[0], bx + h[1], *h[2:]), "conn"))
    parts.append(("terminal", "Nitehawk Hexa terminal, 24 V in, M4 screws (stand-in) [lite-82, #336]", F.box(*TERMINAL), "conn"))
    parts.append(("usbc", "Nitehawk Hexa USB-C, upstream to the Pi (stand-in) [lite-82, #336]", F.box(*USB_C), "conn"))
    parts.append(("usba", "Nitehawk Hexa USB-A, aux (stand-in) [lite-82, #336]", F.box(*USB_A), "conn"))
    for n, _, _ in HEADS:
        bx = PORT_BX[port_of[n] - 1]
        parts.append((f"plug{n}", f"Nitehawk Hexa plug, port {port_of[n]} <- O2S slot {n} (Microfit 3.0 2x3, stand-in) [lite-82, #336]",
                      F.box(bx + PLUG[0], bx + PLUG[1], *PLUG[2:]), "plug"))
    # holder (owner 2026-11-29, from a side render: raise the plate until its bottom is flush with the arms'): ONE part,
    # the plate and both arms standing on one flat bottom (Z ARM_BEAM_Z[0]), printed on it (+Z up); everything rises
    # straight from the bed but the bosses, which are diamonds (45 degree faces) sticking out of the plate's front
    bz_back = PCB[4]                                      # -1.6: the board's back
    bz_plate = bz_back - BOSS_GAP                         # the plate's front face
    pbx = (PCB[0] - MARGIN, PCB[1] + MARGIN)
    holder = F.box(pbx[0], pbx[1], PLATE_Z[0], PLATE_Z[1], bz_plate - PLATE_T, bz_plate)
    h = BOSS_R * math.sqrt(2)
    for x, y in HOLES:
        c = F.pt(x, y, bz_plate - 0.01)
        sq = Part.Face(Part.makePolygon([c + V(h, 0, 0), c + V(0, 0, h), c + V(-h, 0, 0), c + V(0, 0, -h), c + V(h, 0, 0)]))
        holder = holder.fuse(sq.extrude(V(0, bz_back - bz_plate + 0.01, 0)))
    y_plate_back = F.yf + bz_plate - PLATE_T
    arm_bx = [(pbx[0], pbx[0] + ARM_W), (pbx[1] - ARM_W, pbx[1])]
    for b0, b1 in arm_bx:
        xa, xb = F.x0 - b1, F.x0 - b0
        holder = holder.fuse(litelib.box(xa, xb, BAR_Y, BAR_Y + FOOT_T, ARM_BEAM_Z[0], BAR_Z[1]))
        holder = holder.fuse(litelib.box(xa, xb, BAR_Y, y_plate_back + 0.01, ARM_BEAM_Z[0], ARM_BEAM_Z[1]))
    holder = holder.removeSplitter()
    for x, y in HOLES:
        holder = holder.cut(F.cyl_bz(x, y, INSERT_R, bz_back - INSERT_D, bz_back + 1))
    for b0, b1 in arm_bx:
        for z in M5_Z:
            holder = holder.cut(Part.makeCylinder(M5_R, FOOT_T + 2, V(F.x0 - (b0 + b1) / 2, BAR_Y - 1, z), V(0, 1, 0)))
    # the boss next to port 1 (hole bx 0, by 28, 3.18 from its header) gets a flat where the ports' pins are
    behind = [F.box(bx + HEADER[0], bx + HEADER[1], HEADER[2], HEADER[3], PIN_BZ, PCB[4]) for bx in PORT_BX]
    holder = holder.cut(Part.makeCompound([litelib.box(b.BoundBox.XMin - 0.3, b.BoundBox.XMax + 0.3, b.BoundBox.YMin - 0.3,
                                                       b.BoundBox.YMax, b.BoundBox.ZMin - 0.3, b.BoundBox.ZMax + 0.3)
                                           for b in behind])).removeSplitter()
    p.check(holder.isValid() and len(holder.Solids) == 1, f"the holder (plate + 2 arms, one part): one valid solid, {holder.Volume:.0f} mm3")
    zs = [v.Point.z for v in holder.Vertexes]
    p.check(abs(min(zs) - ARM_BEAM_Z[0]) < 1e-6, f"the holder's bottom is one plane at Z {min(zs):.2f} (the arms' and the plate's)")
    # (not p.on_face: the bottom is a U, plate + 2 beams, so its centre of mass is off the face)
    bot = [f for f in holder.Faces if abs(f.BoundBox.ZMin - ARM_BEAM_Z[0]) < 1e-6 and abs(f.BoundBox.ZMax - ARM_BEAM_Z[0]) < 1e-6]
    want_a = (pbx[1] - pbx[0]) * PLATE_T + 2 * ARM_W * (y_plate_back - BAR_Y)
    p.check(len(bot) == 1 and abs(bot[0].Area - want_a) < 1.0,
            f"the holder stands on one flat bottom face, {sum(f.Area for f in bot):.0f} mm2 (plate + 2 arms {want_a:.0f}; {len(bot)} face)")
    pv = holder.common(Part.makeCompound(behind)).Volume
    p.check(pv < TOL, f"the holder clear of the ports' pins behind the board ({pv:.3f} mm3)")
    up = V(0, 0, 1)
    c, info = printchamfer.chamfer(holder, up, **CHAMFER)
    left = printchamfer.unchamfered(holder, c, up, CHAMFER["bottom"], CHAMFER["top"], CHAMFER["step"])
    p.check(c.isValid() and len(c.Solids) == 1 and not left and not info.get("failed"),
            f"holder: chamfered (bed {info['bottom']}, top {info['top']}, reduced {len(info['reduced'])}, skipped {len(info['skipped'])}), "
            f"none missed ({len(left)}), {c.Volume:.0f} mm3")
    if left: p.log(f"  holder: edges left sharp: {left}")
    bb = litelib.obb(c)
    p.check(bb.XLength <= BED[0] - 10 and bb.YLength <= BED[1] - 10,
            f"holder: its footprint {bb.XLength:.0f} x {bb.YLength:.0f} (printed bottom down) fits the {BED[0]:.0f} x {BED[1]:.0f} bed")
    parts.append(("holder", "Nitehawk Hexa holder (plate + 2 arms in one; M5 to the rear top 4040; printed on its flat bottom; "
                  "vt350, GPL-3.0-or-later) [lite-82, #336]", c, "holder"))
    if p.errs: return p.finish([])
    # ---- the e-box rear panel: fill lite-59's notches round lite-40's first arms
    fills = {}
    for o in (panel[0], paint[0]):
        s = pr.shapes[o.Name]; bb = s.BoundBox
        add = []
        for z0, z1 in OLD_ARM_Z:
            slab = litelib.box(bb.XMin, bb.XMax, bb.YMin, bb.YMax, z0, z1)
            miss = slab.cut(s)
            add += [x for x in miss.Solids if x.Volume > 1e-3]
        new = s.fuse(add).removeSplitter() if add else s
        holes_left = sum(litelib.box(bb.XMin, bb.XMax, bb.YMin, bb.YMax, z0, z1).cut(new).Volume for z0, z1 in OLD_ARM_Z)
        p.check(new.isValid() and len(new.Solids) == 1 and holes_left < TOL and abs(new.BoundBox.XMax - bb.XMax) < 1e-6
                and abs(new.BoundBox.ZMin - bb.ZMin) < 1e-6, f"{o.Label}: lite-59's notches round lite-40's arms filled "
                f"({len(add)} pieces, +{new.Volume - s.Volume:.0f} mm3); one valid solid, box unchanged")
        fills[o.Name] = (new, add)
    if p.errs: return p.finish([])
    # ---- ebox-4 -> ebox-5: the Hexa's block goes
    eb = p.open(EBOX4); ed = eb.doc
    hx = [o for o in eb.leaves if o.Label == HEXA_E]
    p.check(len(hx) == 1 and not [u for u in hx[0].InList if u.TypeId not in ("App::DocumentObjectGroup",) and not u.TypeId.startswith("App::Part")],
            f"ebox-4: the Hexa's block ({len(hx)}), nothing uses it")
    if p.errs: return p.finish([])
    ebox_n = len(eb.leaves)
    ed.removeObject(hx[0].Name); ed.recompute(); eb.refresh()
    p.check(len(eb.leaves) == ebox_n - 1, f"ebox-5: {ebox_n} - 1 = {len(eb.leaves)} solids")
    # ---- write lite-82
    for o in chan: doc.removeObject(o.Name)
    for n, _, _ in HEADS:
        c = cables[n]
        c.Shape = l78.to_local(c, new_cab[n])
        c.Label = f"O2S USB cable slot {n} (Ø5.1; modelled lock to Hexa port {port_of[n]}, lite-82)"
        s = sweeps[n]
        s.Shape = l78.to_local(s, new_sw[n])
        s.Label = f"Sweep stand-in for {c.Label} (cylinder chain, radius + {l81.ENV_PAD}) [lite-82, #336]"
    for o in (panel[0], paint[0]):
        o.Shape = l78.to_local(o, fills[o.Name][0])
    env[0].Label = env[0].Label.replace("vt350-ebox-4.FCStd", "vt350-ebox-5.FCStd")
    root = pr.root("4040-350x350x250 Voron Trident")
    grp = doc.addObject("App::Part", "Hexa82"); grp.Label = "Nitehawk Hexa, rear (lite-82, #336)"
    root.addObject(grp)
    newo = {}
    for k, label, sh, role in parts:
        o = doc.addObject("Part::Feature", "HX82_" + k); grp.addObject(o)
        o.Placement = FreeCAD.Placement(); o.Shape = l78.to_local(o, sh); o.Label = label
        if FreeCAD.GuiUp: o.ViewObject.ShapeColor = RGB[ROLE[role]]
        newo[k] = o
    doc.recompute(); pr.refresh()
    # ---- checks on the result
    gone_ok = not [o for o in pr.leaves if o.Label.startswith(CHANNEL)]
    p.check(gone_ok, "the channel's parts are gone")
    bad = [k for k, o in newo.items() if (linkgeo.gshape(o).BoundBox.Center - dict((kk, s) for kk, _, s, _ in parts)[k].BoundBox.Center).Length > 1e-3]
    p.check(not bad, f"the new parts in place, in their container's frame ({bad})")
    bad = [n for n in new_cab if abs(pr.shapes[cables[n].Name].Volume - new_cab[n].Volume) > 1e-2
           or (pr.shapes[cables[n].Name].BoundBox.Center - new_cab[n].BoundBox.Center).Length > 1e-3]
    p.check(not bad, f"the new cables in place ({bad})")
    mine = set(newo_n.Name for newo_n in newo.values())
    cab_names = {c.Name for c in cables.values()}
    sw_names = {s.Name for s in sweeps.values()}
    standins = {o.Name for o in doc.Objects if getattr(o, "SweepStandIn", False)}
    envs = {o.Name for o in pr.leaves if "envelope" in o.Label.lower()}
    rigid = [(k, pr.shapes[o.Name]) for k, o in newo.items()]
    p.no_overlap(rigid, pr, lambda r: f"the Hexa, its plugs and holder vs the printer: {r.hits[:8]}",
                 exclude=mine | standins | envs | cab_names)
    inner = []
    ks = list(newo)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            sa, sb = pr.shapes[newo[a].Name], pr.shapes[newo[b].Name]
            if sa.BoundBox.intersect(sb.BoundBox):
                v = sa.common(sb).Volume
                if v > TOL: inner.append((a, b, round(v, 3)))
    p.check(not inner, f"the new parts don't overlap each other ({inner[:6]})")
    fill_hits = p.no_overlap([(o.Label, Part.makeCompound(fills[o.Name][1])) for o in (panel[0], paint[0]) if fills[o.Name][1]],
                             pr, lambda r: f"the panel's filled notches vs the printer: {r.hits[:6]}",
                             exclude={panel[0].Name, paint[0].Name} | envs | standins)
    # tails: centre lines vs every part near them, the EMU tubes and each other
    for n, _, _ in HEADS:
        e = tail_edge[n]
        pts = e.discretize(Distance=0.5)
        line = Part.makePolygon(pts)
        far = Part.makePolygon([q for q in pts if (q - ctop[n]).Length > EXEMPT_CLAMP_MM])
        lb = line.BoundBox; lb.enlarge(RC + 2)
        own = {cables[n].Name, sweeps[n].Name, newo[f"plug{n}"].Name}
        clamps = {by[CLAMP.format(part=pt, n=n)].Name for pt in ("base", "cap")}
        near = []
        for o in pr.leaves:
            if o.Name in own | standins | envs or not pr.boxes[o.Name].intersect(lb): continue
            if o.Name in cab_names:                           # another cable: its kept run and tail
                d = line.distToShape(pr.shapes[o.Name])[0]; need = RC
            else:
                d = (far if o.Name in clamps else line).distToShape(pr.shapes[o.Name])[0]; need = RC + CLR
            if d < need: near.append((o.Label[:40], round(d, 2)))
        for lab, s in emu_shapes.items():
            d = line.distToShape(s)[0]
            if d < RC + CLR: near.append((lab, round(d, 2)))
        p.check(not near, f"slot {n}: its tail's centre line keeps >= RC + {CLR} off every part near it, the EMU tubes and "
                f"the other cables ({near[:6]})")
        data[n]["start_on_plug"] = round((e.valueAt(e.LastParameter) - V(ports[n], Y_CABLE, Z_PLUG)).Length, 4)
        pb = pr.shapes[newo[f"plug{n}"].Name].BoundBox
        p.check(abs(pb.ZMax - Z_PLUG) < 1e-6 and data[n]["start_on_plug"] < 1e-6 and pb.XMin < ports[n] < pb.XMax,
                f"slot {n}: the tail ends on its plug's top, over port {port_of[n]}")
    # roles
    def gpath(o):
        r_, q = [], o.getParentGeoFeatureGroup()
        while q is not None: r_.append(q.Label); q = q.getParentGeoFeatureGroup()
        return " / ".join(reversed(r_))
    for k, label, _, role in parts:
        r_ = colours.role_of(cmap, newo[k].Label, gpath(newo[k]), "Default")
        p.check(r_ == ROLE[role], f"{label[:50]}: role {r_} (want {ROLE[role]})")
    for n in new_cab:
        r_ = colours.role_of(cmap, cables[n].Label, gpath(cables[n]), "Default")
        p.check(r_ == "black_plastic", f"{cables[n].Label[:40]}: role {r_}")
    want_n = n_before - N_CHANNEL + len(parts)
    p.check(len(pr.leaves) == want_n, f"solids: {n_before} - {N_CHANNEL} + {len(parts)} = {len(pr.leaves)} (want {want_n})")
    # the feed (AC3): the Hexa's 24 V and USB-C leave its bottom edge; Manhattan run behind the frame to the e-box rear panel
    term = F.pt((TERMINAL[0] + TERMINAL[1]) / 2, TERMINAL[2], 9.0)
    entry = V(60.0, 523.0, 600.0)
    feed = abs(term.x - entry.x) + abs(term.y - entry.y) + abs(term.z - entry.z)
    p.log(f"feed (AC3, a follow-up): from the terminal at ({term.x:.0f}, {term.y:.0f}, {term.z:.0f}) to the e-box rear panel at "
          f"X {entry.x:.0f} Z {entry.z:.0f}: ~{feed:.0f} mm behind the frame (Manhattan), plus the run inside the e-box to F7 "
          f"and to the Pi's USB; not modelled")
    hb = FreeCAD.BoundBox()
    for k in newo: hb.add(pr.shapes[newo[k].Name].BoundBox)
    p.dump({"hexa": {"x0": round(x0, 3), "y_cable": Y_CABLE, "z_plug": Z_PLUG, "board_face_y": round(F.yf, 3), "board_z0": round(F.zb, 3),
                     "box": [round(v, 2) for v in (hb.XMin, hb.XMax, hb.YMin, hb.YMax, hb.ZMin, hb.ZMax)]},
            "slots": {str(n): v for n, v in data.items()},
            "feed_mm_to_ebox_panel": round(feed), "removed": sorted(o for o in names),
            "fasteners": {"M3x6 + M3 insert (board)": 4, "M5x10 + M5 drop-in T-nut (holder to the 4040)": 4},
            "src": [os.path.basename(SRC), os.path.basename(EBOX4)]})
    return p.finish([(ed, EBOX5), (doc, DST)])


if not os.environ.get("LITE82_AS_LIB"): litelib.Pass("lite82_hexa_rear").run(main)
