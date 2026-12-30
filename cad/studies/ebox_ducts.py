# vt350#5: the e-box wiring ducts, printed (owner, 2026-11-27: "model our own duct"). Headless, read-only, never saves
# a model:
#   VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/studies/ebox_ducts.py
# Reads vt350-ebox-4.FCStd (VT350_EBOX). Writes cad/data/ebox_ducts.json (pieces, hardware, checks) and
# cad/data/logs/ebox_ducts.log; meshes for the review renders to $VT350_DUCT_OUT (default
# ~/Documents/VT350/renders/ebox-ducts-<UTC>/: parts/ = one STL per piece + parts.json for render_parts.py,
# context/ = the e-box parts round them, ducts.step). Ends "ebox ducts: OK" or "ebox ducts: FAILED (n)".
#
# What it builds, in the five places lite-54 left 40 x 40 stand-ins (concept C: white bodies, orange snap-on covers):
#   - BODY: a U channel, its floor (2.4) on the DIN rails' face (X 83.5), open toward the door (+X). Side walls 2.0,
#     set in 1.4 from the stand-in's sides so the cover's lips fit outside them. Finger slots in the side walls,
#     4 wide every 10, down to 8 above the floor. A 0.6 snap groove on each wall's outer face, 5 below its top.
#     Duct 1 has an unslotted divider (mains below it, DC above) and slots in its bottom wall for the mains only.
#     Windows where one duct runs into another: duct 1 and duct 3 into both trunks, the centre duct into duct 1's top.
#   - COVER: a 2.0 plate with 1.2 lips over the walls' outer faces (0.2 clearance) and a 0.5 bead into the groove.
#   - HANGERS (separate prints: they reach behind the floor, under the bed when the body prints floor down):
#       rail hanger: a block behind the floor, under a rail's lower lip, with a tongue up into the pocket behind
#         the lip (TS35: lip X 82.5..83.5, pocket X 76..82.5, open below Z 176.5 on the PSU rail). The duct hangs on
#         the flange; the lip in front stops it pulling out. One per rail a trunk or the centre duct crosses.
#       duct 1 hanger: a plate behind duct 1's floor up to the PSU rail's lower lip, the same tongue.
#       duct 3 hanger: a plate behind duct 3's floor up to a foot on the e-box inner top 2020's front face, 1 x M5
#         into a drop-in T-nut in its front slot.
#     Each fixed to the floor by M3 x 6 countersunk (ISO 10642) from inside the duct into M3 heat-set inserts.
#   - SEGMENTS: every piece within the 220 bed (print-profile.json) with a 5 mm margin, as printed; joints between
#     the rails so each trunk segment hangs on at least one rail.
# Checks (FAILED on any): one valid solid per piece; each piece in the bed as printed; nothing overlaps an e-box part
#   (the stand-ins excepted), the e-box frame (boxes from the lite-80 part index) or another piece; bodies and covers
#   inside their stand-in's envelope; tongues in their pockets (clear of the rail, top 0.2 under the flange); every
#   segment held (a hanger, or a trunk segment on a rail); chamfers: none missed (printchamfer.unchamfered).
import FreeCAD, Part, Mesh, MeshPart, json, os, sys, time, math
_REPO = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(_REPO, "platform/freecad")]
import preflight
import printchamfer

V = FreeCAD.Vector
EBOX = os.environ.get("VT350_EBOX", "/home/dan/Documents/VT350/vt350-ebox-4.FCStd")
DATA = os.path.join(_REPO, "cad", "data")
LOG = os.path.join(DATA, "logs", "ebox_ducts.log")
OUTJ = os.path.join(DATA, "ebox_ducts.json")
OUT = os.environ.get("VT350_DUCT_OUT", os.path.expanduser(
    "~/Documents/VT350/renders/ebox-ducts-" + time.strftime("%Y%m%dt%H%M%S", time.gmtime())))
PROFILE = os.path.join(DATA, "print-profile.json")
CH = printchamfer.profile(PROFILE)
BED = json.load(open(PROFILE))["bed_mm"]
MARGIN = 5.0
TOL = 1e-3

# section (mm), in the duct's own frame: u along it, v across it (in the rails' plane), w out of it (w 0 = X 83.5)
D = 40.0                     # stand-in depth, X 83.5..123.5
FLOOR, WALL, INSET = 2.4, 2.0, 1.4
COVER_T, LIP_T, LIP_D, LIP_GAP = 2.0, 1.2, 6.0, 0.2
GROOVE_W, GROOVE_D, GROOVE_TOP = 1.0, 0.6, 5.0       # groove 1.0 tall, 0.6 deep, its top 5.0 under the wall top
BEAD = 0.5
SLOT_W, SLOT_P, SLOT_FLOOR, SLOT_END = 4.0, 10.0, 8.0, 6.0
DIV_T = 2.0
WALL_TOP = D - COVER_T       # walls up to w 38, the cover plate 38..40
X0 = 83.5

# TS35 rails in ebox-4 (lite-57): front face X 83.5, lip 1 thick (X 82.5..83.5), pocket behind the lower lip X 76..82.5
# from Z zc-17.5 (lip bottom) to zc-13.5 (the flange's underside)
RAILS = {"PSUs": 190.0, "DC fuses + buck": 300.0, "logic, lower": 400.0, "logic, upper": 490.0}
LIP_X, POCKET_X = 82.5, 76.0
HB_X0 = 78.0                 # hangers' back face (on the bed when printed)
TONGUE_X1 = 82.3             # 0.2 clear of the lip's back face
TONGUE_GAP = 0.2             # tongue top under the flange's underside (it rests there when hung)

# the e-box frame round the ducts (lite-80 part index: 2020s, boxes are exact for their outer faces)
FRAME = {
    "2020 e-box inner cross member, top": (45.0, 65.0, -90.0, 480.0, 650.0, 670.0),
    "2020 e-box inner cross member, bottom": (45.0, 65.0, -90.0, 480.0, -30.0, -10.0),
    "2020 e-box inner upright, front": (45.0, 65.0, -78.0, -58.0, -10.0, 650.0),
    "2020 e-box inner upright, rear": (45.0, 65.0, 460.0, 480.0, -10.0, 650.0),
    "E-box door window": (171.5, 174.5, -74.5, 484.5, -14.5, 654.5),
    "E-box rear panel": (30.0, 146.0, 520.0, 522.8, -50.0, 690.0),
    "E-box top panel": (30.0, 160.0, -110.0, 520.0, 690.0, 692.8),
}
TOP_MEMBER_FACE_X, TOP_MEMBER_SLOT_Z = 65.0, 660.0

lines, problems = [], []
LOG_TO = None                # a pass that imports this (EBOX_DUCTS_AS_LIB=1) sets its own log function here
T0 = time.time()
def log(s=""):
    if LOG_TO is not None: LOG_TO(s); return
    lines.append(s)
    with open(LOG, "w") as f: f.write("\n".join(lines) + "\n")
def bad(s): problems.append(s); log("PROBLEM: " + s)


def box(u0, u1, v0, v1, w0, w1):
    return Part.makeBox(u1 - u0, v1 - v0, w1 - w0, V(u0, v0, w0))


def frame(run):
    """the matrix from the duct's (u, v, w) to the world, and back. Proper rotations (no mirror)."""
    m = FreeCAD.Matrix()
    if run["axis"] == "z":           # u -> +Z, v -> -Y (from the stand-in's Y max), w -> +X
        m.A11, m.A12, m.A13, m.A14 = 0, 0, 1, X0
        m.A21, m.A22, m.A23, m.A24 = 0, -1, 0, run["y1"]
        m.A31, m.A32, m.A33, m.A34 = 1, 0, 0, run["u0"]
    else:                            # u -> +Y, v -> +Z (from the stand-in's Z min), w -> +X
        m.A11, m.A12, m.A13, m.A14 = 0, 0, 1, X0
        m.A21, m.A22, m.A23, m.A24 = 1, 0, 0, run["u0"]
        m.A31, m.A32, m.A33, m.A34 = 0, 1, 0, run["z0"]
    return m


def place(shape, m):
    s = shape.copy(); s.transformShape(m, True, False); return s


def slots(u0, u1, v0, v1, w0):
    """finger-slot cutters through a wall at v0..v1, over u0..u1 (whole slots only, SLOT_END from each end)"""
    out, u = [], u0 + SLOT_END
    while u + SLOT_W <= u1 - SLOT_END + 1e-9:
        out.append(box(u, u + SLOT_W, v0 - 0.1, v1 + 0.1, w0, WALL_TOP + 0.1)); u += SLOT_P
    return out


def body(L, W, run, seg):
    """one segment's body, u 0..L in its own frame (shifted later by the segment's start)"""
    a, b = INSET, W - INSET                      # the walls' outer faces
    s = box(0, L, a, b, 0, FLOOR)                # floor
    walls = {"v0": box(0, L, a, a + WALL, 0, WALL_TOP), "v1": box(0, L, b - WALL, b, 0, WALL_TOP)}
    for w in walls.values(): s = s.fuse(w)
    if run.get("divider") is not None:
        dv = run["divider"]; s = s.fuse(box(0, L, dv - DIV_T / 2, dv + DIV_T / 2, 0, WALL_TOP))
    cut = []
    gw0, gw1 = WALL_TOP - GROOVE_TOP - GROOVE_W, WALL_TOP - GROOVE_TOP
    cut += [box(-0.1, L + 0.1, a - 0.1, a + GROOVE_D, gw0, gw1), box(-0.1, L + 0.1, b - GROOVE_D, b + 0.1, gw0, gw1)]
    slotted = run.get("slotted", ("v0", "v1"))
    for side in slotted:
        v0, v1 = (a, a + WALL) if side == "v0" else (b - WALL, b)
        for c in slots(0, L, v0, v1, FLOOR + SLOT_FLOOR):
            cut.append(c)
    for (side, u0w, u1w) in seg.get("windows", ()):                       # a duct running in: the whole wall opened
        v0, v1 = (a - 0.1, a + WALL + 0.1) if side == "v0" else (b - WALL - 0.1, b + 0.1)
        cut.append(box(u0w, u1w, v0, v1, FLOOR, WALL_TOP + 0.1))
    for c in cut: s = s.cut(c)
    return s.removeSplitter()


def cover(L, W, seg):
    a, b = INSET, W - INSET
    s = box(0, L, 0, W, WALL_TOP, D)
    lw0 = WALL_TOP - LIP_D
    s = s.fuse(box(0, L, a - LIP_GAP - LIP_T, a - LIP_GAP, lw0, WALL_TOP))
    s = s.fuse(box(0, L, b + LIP_GAP, b + LIP_GAP + LIP_T, lw0, WALL_TOP))
    gw0, gw1 = WALL_TOP - GROOVE_TOP - GROOVE_W + 0.1, WALL_TOP - GROOVE_TOP - 0.1       # bead 0.8 tall in a 1.0 groove
    s = s.fuse(box(0, L, a - LIP_GAP, a - LIP_GAP + BEAD, gw0, gw1))
    s = s.fuse(box(0, L, b + LIP_GAP - BEAD, b + LIP_GAP, gw0, gw1))
    for (side, u0w, u1w) in seg.get("windows", ()):                       # lips notched where a duct runs in
        v0, v1 = (-0.1, a + 0.1) if side == "v0" else (b - 0.1, W + 0.1)
        s = s.cut(box(u0w, u1w, v0, v1, lw0 - 0.1, WALL_TOP))
    return s.removeSplitter()


# ---- the hangers, built in the world frame -------------------------------------------------------------------------
M3_CSK_D, M3_HOLE, M3_INSERT, M3_INSERT_DEPTH = 6.3, 3.4, 4.0, 4.0
M5_HOLE, M5_CB_D, M5_CB_DEPTH = 5.5, 9.5, 10.0


def m3_from_floor(z, y, x_floor_top):
    """a countersunk M3 hole through the floor (head flush with the floor's inside face) and the insert bore below"""
    head = Part.makeCone(M3_CSK_D / 2, M3_HOLE / 2, (M3_CSK_D - M3_HOLE) / 2, V(x_floor_top, y, z), V(-1, 0, 0))
    shank = Part.makeCylinder(M3_HOLE / 2, FLOOR + 0.2, V(x_floor_top + 0.1, y, z), V(-1, 0, 0))
    insert = Part.makeCylinder(M3_INSERT / 2, M3_INSERT_DEPTH, V(X0, y, z), V(-1, 0, 0))
    return head.fuse(shank), insert


def wbox(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rail_hanger(zc, y0, y1, z_floor_lo):
    """block X 78..83.5 under the rail's lower lip, tongue up into the pocket; z_floor_lo: where the block starts"""
    lip_bot, flange = zc - 17.5, zc - 13.5
    s = wbox(HB_X0, X0, y0, y1, z_floor_lo, lip_bot - 0.2)
    s = s.fuse(wbox(HB_X0, TONGUE_X1, y0, y1, lip_bot - 0.2, flange - TONGUE_GAP))
    return s.removeSplitter()


def duct1_hanger(zc, y0, y1, z_lo):
    return rail_hanger(zc, y0, y1, z_lo)


def duct3_hanger(y0, y1, z_lo):
    """plate X 78..83.5 from z_lo up, then a foot X 65.2..83.5 on the top member's face (Z 650.2..669.8)"""
    s = wbox(HB_X0, X0, y0, y1, z_lo, 669.8)
    s = s.fuse(wbox(TOP_MEMBER_FACE_X + 0.2, X0, y0, y1, 650.2, 669.8))
    yc = (y0 + y1) / 2
    s = s.cut(Part.makeCylinder(M5_HOLE / 2, 30, V(X0 + 1, yc, TOP_MEMBER_SLOT_Z), V(-1, 0, 0)))
    s = s.cut(Part.makeCylinder(M5_CB_D / 2, M5_CB_DEPTH, V(X0 + 0.1, yc, TOP_MEMBER_SLOT_Z), V(-1, 0, 0)))
    return s.removeSplitter()


# ---- the runs ------------------------------------------------------------------------------------------------------
def runs_from(stand):
    """the five runs from the stand-ins' boxes (u0/u1 along the run, the cross-section, which walls slot, joints)"""
    def S(key):
        k = next(L for L in stand if L.startswith(key)); return k, stand[k]
    out = []
    for key, name, axis, joints in (("Duct, front trunk", "front trunk", "z", (250.0, 445.0)),
                                    ("Duct, rear trunk", "rear trunk", "z", (250.0, 445.0)),
                                    ("Duct 1:", "duct 1", "y", (126.0, 286.0)),
                                    ("Duct, centre", "centre", "z", ()),
                                    ("Duct 3:", "duct 3", "y", (126.0, 286.0))):
        label, (x0, x1, y0, y1, z0, z1, _) = S(key)
        r = dict(name=name, label=label, axis=axis, box=(x0, x1, y0, y1, z0, z1), joints=list(joints))
        if axis == "z": r.update(u0=z0, u1=z1, W=y1 - y0, y1=y1)
        else: r.update(u0=y0, u1=y1, W=z1 - z0, z0=z0)
        out.append(r)
    R = {r["name"]: r for r in out}
    # duct 1: divider mid-height (mains below), bottom wall (v0, Z 85) slotted, top (v1) slotted; the divider unslotted
    R["duct 1"]["divider"] = R["duct 1"]["W"] / 2
    return out, R


def windows(R):
    """{run: [(u0 of the window in the run's frame, ..)]}: where one duct's interior meets another's wall"""
    win = {k: [] for k in R}
    a = INSET + WALL
    for t, side in (("front trunk", "v0"), ("rear trunk", "v1")):    # front: v0 = Y -34 (its Y max); rear: v1 = Y 446
        T = R[t]
        for h in ("duct 1", "duct 3"):
            z0 = R[h]["z0"]; win[t].append((side, z0 + a - T["u0"], z0 + R[h]["W"] - a - T["u0"]))
    d1, c = R["duct 1"], R["centre"]
    cy0, cy1 = c["box"][2], c["box"][3]
    win["duct 1"].append(("v1", cy0 + a - d1["u0"], cy1 - a - d1["u0"]))          # the centre duct into duct 1's top
    return win


def segments(r):
    cuts = [r["u0"]] + r["joints"] + [r["u1"]]
    return [(cuts[i] + (0.1 if i else 0.0), cuts[i + 1] - (0.1 if i + 1 < len(cuts) - 1 else 0.0)) for i in range(len(cuts) - 1)]


def build_pieces(stand):
    """the 41 pieces from the five stand-ins' boxes {label: (x0, x1, y0, y1, z0, z1, volume)}, chamfered as printed:
    (pieces, hardware, runs, R). Also used by cad/passes/lite84_ebox_ducts.py, so the pass puts in these shapes."""
    runs, R = runs_from(stand)
    win = windows(R)
    pieces = []          # dict(name, run, kind, shape (world), up, colour role)
    for r in runs:
        m = frame(r); W = r["W"]
        for i, (s0, s1) in enumerate(segments(r)):
            L = s1 - s0
            seg = {"windows": [(sd, max(u0 - (s0 - r["u0"]), 0.0), min(u1 - (s0 - r["u0"]), L))
                               for sd, u0, u1 in win[r["name"]] if u1 > s0 - r["u0"] and u0 < s1 - r["u0"]]}
            shift = FreeCAD.Matrix(); shift.move(V(s0 - r["u0"], 0, 0))
            mm = m.multiply(shift)
            n = f"{r['name']} {i + 1}/{len(segments(r))}"
            pieces.append(dict(name=f"Duct body, {n}", run=r["name"], seg=(s0, s1), kind="body",
                               shape=place(body(L, W, r, seg), mm), up=V(1, 0, 0), role="duct body"))
            pieces.append(dict(name=f"Duct cover, {n}", run=r["name"], seg=(s0, s1), kind="cover",
                               shape=place(cover(L, W, seg), mm), up=V(-1, 0, 0), role="duct cover"))
            log(f"built {n} ({time.time() - T0:.0f} s)")

    # hangers + their screws
    hw = {"M3x6 FHCS (ISO 10642), duct floor to hanger": 0, "M3 heat-set insert, hanger": 0,
          "M5x12 SHCS (ISO 4762), duct 3 hanger to the inner top 2020": 0, "M5 drop-in T-nut, inner top 2020": 0}
    holes = []           # (piece name, cutter for the floor, insert bore for the hanger)
    def add_hanger(name, shape, up, run, seg, screws):
        for (y, z) in screws:
            csk, ins = m3_from_floor(z, y, X0 + FLOOR)
            holes.append((run, seg, csk)); shape = shape.cut(ins)
            hw["M3x6 FHCS (ISO 10642), duct floor to hanger"] += 1; hw["M3 heat-set insert, hanger"] += 1
        pieces.append(dict(name=name, run=run, seg=seg, kind="hanger", shape=shape.removeSplitter(), up=up,
                                    role="duct hanger"))
    for t in ("front trunk", "rear trunk", "centre"):
        r = R[t]; y0, y1 = r["box"][2], r["box"][3]
        hy0, hy1 = y0 + INSET + 1.0, y1 - INSET - 1.0
        yc = (hy0 + hy1) / 2
        for (s0, s1) in segments(r):
            for k, zc in RAILS.items():
                lip_bot = zc - 17.5
                if s0 + 2 <= lip_bot - 14.0 and zc - 13.5 <= s1 - 2:
                    zlo = lip_bot - 14.0
                    sh = rail_hanger(zc, hy0, hy1, zlo)
                    add_hanger(f"Duct hanger, {t}, {k} rail", sh, V(1, 0, 0), t, (s0, s1), [(yc, zlo + 6.0)])
    d1 = R["duct 1"]
    for (s0, s1), yc in zip(segments(d1), (46.0, 150.0, 366.0)):
        sh = duct1_hanger(RAILS["PSUs"], yc - 10, yc + 10, d1["z0"] + 6.0)
        add_hanger(f"Duct hanger, duct 1 at Y {yc:.0f}", sh, V(1, 0, 0), "duct 1", (s0, s1),
                   [(yc, d1["z0"] + 14.0), (yc, d1["z0"] + 31.0)])
    d3 = R["duct 3"]
    for (s0, s1), yc in zip(segments(d3), (46.0, 206.0, 366.0)):
        sh = duct3_hanger(yc - 12, yc + 12, d3["z0"] + 4.0)
        add_hanger(f"Duct hanger, duct 3 at Y {yc:.0f}", sh, V(0, 1, 0), "duct 3", (s0, s1),
                   [(yc, d3["z0"] + 10.0), (yc, d3["z0"] + 30.0)])
        hw["M5x12 SHCS (ISO 4762), duct 3 hanger to the inner top 2020"] += 1; hw["M5 drop-in T-nut, inner top 2020"] += 1
    # the countersinks go into the bodies
    for p in pieces:
        if p["kind"] != "body": continue
        for run, seg, csk in holes:
            if run == p["run"] and seg == p["seg"] and p["shape"].common(csk).Volume > TOL:
                p["shape"] = p["shape"].cut(csk)
        p["shape"] = p["shape"].removeSplitter()

    log(f"{len(pieces)} pieces built ({time.time() - T0:.0f} s)")
    # chamfers as printed (VT350_DUCT_CHAMFER=0 skips them, for a quick look at the geometry)
    for p in pieces:
        s0 = p["shape"]
        only = os.environ.get("VT350_DUCT_ONLY")
        if os.environ.get("VT350_DUCT_CHAMFER", "1") == "0" or (only and only not in p["name"]):
            p["chamfer"] = None; continue
        t = time.time()
        new, info = printchamfer.chamfer(s0, p["up"], **CH)
        left = printchamfer.unchamfered(s0, new, p["up"], CH["bottom"], CH["top"], CH["step"])
        p["shape"] = new
        p["chamfer"] = dict(bottom=info["bottom"], top=info["top"], skipped=len(info["skipped"]),
                            failed=len(info.get("failed", [])), missed=len(left))
        if left or info.get("failed"): bad(f"{p['name']}: {len(left)} chamfers missed, {len(info.get('failed', []))} failed")
        log(f"chamfered {p['name']}: {len(s0.Edges)} edges, {time.time() - t:.0f} s")

    return pieces, hw, runs, R


def main():
    global T0
    T0 = time.time()
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    log(f"ebox ducts study, {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}; model {os.path.basename(EBOX)}")
    doc = FreeCAD.openDocument(EBOX)
    parts, stand = {}, {}
    for o in doc.Objects:
        if not o.TypeId.startswith("Part::"): continue
        try:
            s = o.Shape.copy()
            if s.isNull() or not s.Solids: continue
            s.Placement = o.getGlobalPlacement()
        except Exception: continue
        if o.Label.startswith("Duct"):
            b = s.BoundBox; stand[o.Label] = (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, s.Volume)
        else: parts[o.Label + "  [" + o.Name + "]"] = s
    log(f"{len(stand)} duct stand-ins, {len(parts)} other e-box solids")
    if len(stand) != 5: bad(f"expected 5 duct stand-ins, found {len(stand)}")
    rails = {k: next(s for L, s in parts.items() if "DIN rail TS35" in L and k in L) for k in RAILS}
    for k, zc in RAILS.items():
        b = rails[k].BoundBox
        if abs(b.ZMin - (zc - 17.5)) > 0.01 or abs(b.XMax - X0) > 0.01: bad(f"rail {k} not where assumed: {b}")

    pieces, hw, runs, R = build_pieces(stand)
    # ---- checks
    log("\n== pieces")
    for p in pieces:
        s = p["shape"]
        if len(s.Solids) != 1 or not s.isValid(): bad(f"{p['name']}: {len(s.Solids)} solids, valid {s.isValid()}")
        up = p["up"]; b = s.BoundBox
        dims = [b.XLength, b.YLength, b.ZLength]
        ax = [abs(up.x), abs(up.y), abs(up.z)].index(1.0)
        foot = sorted(d for i, d in enumerate(dims) if i != ax)
        ok = foot[0] <= BED[0] - 2 * MARGIN and foot[1] <= BED[1] - 2 * MARGIN
        if not ok: bad(f"{p['name']}: footprint {foot[0]:.1f} x {foot[1]:.1f} over the bed")
        p["footprint"] = [round(foot[0], 1), round(foot[1], 1)]; p["height"] = round(dims[ax], 1)
        log(f"{p['name']}: {s.Volume / 1000:.1f} cm3, footprint {foot[0]:.1f} x {foot[1]:.1f}, {dims[ax]:.1f} tall, "
            f"chamfers {p['chamfer']}")
    log("\n== overlaps")
    frame_s = {k: wbox(*v) for k, v in FRAME.items()}
    n_ov = 0
    for p in pieces:
        s = p["shape"]; bb = s.BoundBox
        for L, o in list(parts.items()) + list(frame_s.items()):
            if not bb.intersect(o.BoundBox): continue
            v = s.common(o).Volume
            if v > TOL: bad(f"{p['name']} overlaps {L}: {v:.3f} mm3"); n_ov += 1
    for i, p in enumerate(pieces):
        for q in pieces[i + 1:]:
            if not p["shape"].BoundBox.intersect(q["shape"].BoundBox): continue
            v = p["shape"].common(q["shape"]).Volume
            if v > TOL: bad(f"{p['name']} overlaps {q['name']}: {v:.3f} mm3"); n_ov += 1
    log(f"overlaps: {n_ov}")
    log("\n== envelopes, tongues, holds")
    for p in pieces:
        if p["kind"] in ("body", "cover"):
            r = R[p["run"]]; x0, x1, y0, y1, z0, z1 = r["box"]; b = p["shape"].BoundBox
            if b.XMin < x0 - TOL or b.XMax > x1 + TOL or b.YMin < y0 - TOL or b.YMax > y1 + TOL or b.ZMin < z0 - TOL or b.ZMax > z1 + TOL:
                bad(f"{p['name']} leaves its stand-in's envelope: {b}")
    for p in pieces:
        if p["kind"] != "hanger" or "duct 3" in p["name"]: continue
        k = "PSUs" if "duct 1" in p["name"] or "centre" in p["name"] else next(k for k in RAILS if k in p["name"])
        top = p["shape"].BoundBox.ZMax; want = RAILS[k] - 13.5 - TONGUE_GAP
        if abs(top - want) > 0.05: bad(f"{p['name']}: tongue top {top:.2f}, want {want:.2f}")
    for r in runs:
        for seg in segments(r):
            if not any(p["kind"] == "hanger" and p["run"] == r["name"] and p["seg"] == seg for p in pieces):
                held = r["name"] == "centre"
                if not held: bad(f"{r['name']} segment {seg}: no hanger")
    # outputs
    os.makedirs(os.path.join(OUT, "parts"), exist_ok=True); os.makedirs(os.path.join(OUT, "context"), exist_ok=True)
    pj = []
    for i, p in enumerate(pieces):
        f = f"{i:02d}.stl"
        MeshPart.meshFromShape(Shape=p["shape"], LinearDeflection=0.05, AngularDeflection=0.3).write(os.path.join(OUT, "parts", f))
        pj.append(dict(file=f, label=p["name"], role={"duct body": "printed", "duct cover": "accent", "duct hanger": "printed"}[p["role"]]))
    json.dump(pj, open(os.path.join(OUT, "parts", "parts.json"), "w"), indent=1)
    cj = []
    for i, (L, s) in enumerate(parts.items()):
        f = f"c{i:03d}.stl"
        MeshPart.meshFromShape(Shape=s, LinearDeflection=0.2, AngularDeflection=0.5).write(os.path.join(OUT, "context", f))
        cj.append(dict(file=f, label=L, role="before"))
    for k, s in frame_s.items():
        if "window" in k or "panel" in k: continue
        f = "f_" + k.replace(" ", "_").replace(",", "") + ".stl"
        MeshPart.meshFromShape(Shape=s, LinearDeflection=0.2).write(os.path.join(OUT, "context", f))
        cj.append(dict(file=f, label=k, role="before"))
    json.dump(cj, open(os.path.join(OUT, "context", "parts.json"), "w"), indent=1)
    comp = Part.makeCompound([p["shape"] for p in pieces]); comp.exportStep(os.path.join(OUT, "ducts.step"))
    res = dict(model=os.path.basename(EBOX), out=OUT, problems=problems, hardware=hw,
               section=dict(floor=FLOOR, wall=WALL, inset=INSET, cover=COVER_T, lip=LIP_T, slot=[SLOT_W, SLOT_P, SLOT_FLOOR]),
               runs=[dict(name=r["name"], stand_in=r["label"], length=round(r["u1"] - r["u0"], 1), width=r["W"],
                          segments=[[round(a, 1), round(b, 1)] for a, b in segments(r)]) for r in runs],
               pieces=[dict(name=p["name"], kind=p["kind"], volume_cm3=round(p["shape"].Volume / 1000, 2),
                            footprint=p["footprint"], height=p["height"], chamfer=p["chamfer"]) for p in pieces])
    json.dump(res, open(OUTJ, "w"), indent=1)
    log(f"\nhardware: {hw}")
    log(f"meshes: {OUT}")
    log("ebox ducts: OK" if not problems else f"ebox ducts: FAILED ({len(problems)})")


if not os.environ.get("EBOX_DUCTS_AS_LIB"):
    try:
        main()
    except Exception:
        import traceback; log(traceback.format_exc()); log("ebox ducts: FAILED (exception)")
