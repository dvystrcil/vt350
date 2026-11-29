# SPDX-License-Identifier: GPL-3.0-or-later
"""vt350#78, option G: a static post fixed partway along the left Y extrusion (owner 2026-11-28: "the depressor can be
attached halfway on the left Y gantry extrusion"). The head moves -X into it at the left travel limit. Real shapes,
read-only.

  1. the post: a base on the 2040's top at mid-Y, an arm reaching +X over the XY left joint's path at the lever's Z;
  2. the cut: first touch, full press, the head body's clearance at full press;
  3. the gantry pass: the gantry, XY left joint, carriage and carried head travel the whole Y range at two X positions
     and must never meet the post;
  4. the notch: the nozzle positions near the post the head can't use while printing (it would touch the post, or
     fire the cutter).

    $APP freecadcmd $PWD/cad/studies/crossbow_ypost_probe_fc.py     # -> cad/data/crossbow_ypost_probe.json + .log
    VT350_MODEL=<.FCStd> (default vt350-lite-81); CROSSBOW_THROW=9.0; YPOST_Y=205.5 (nozzle Y of the cut)
"""
import json, os, sys, time, tempfile, traceback
REPO = os.environ.get("VT350_REPO", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = REPO + "/cad/data/crossbow_ypost_probe"
MODEL = os.environ.get("VT350_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-81.FCStd"))
THROW = float(os.environ.get("CROSSBOW_THROW", "9.0"))
YCUT = float(os.environ.get("YPOST_Y", "205.5"))      # the print square's centre in Y
sys.path[:0] = [REPO + "/cad/studies", REPO + "/platform/freecad", REPO + "/cad/scripts"]
HEAD = "Left"
X_LIMIT = -416.0          # nozzle X: the carriage's SpeedClip meets the XY left joint at -417 (sweep)
EXTR = (-520.0, -480.0, 450.0)       # the left Y 2040: X span and its top Z (lite-81 part index, "2040 (3)001")
BASE_HALF = 10.0          # the base's half length in Y on the extrusion (T-nuts in its top slot)
OVERLAP_Z = float(os.environ.get("YPOST_OVERLAP_Z", "2.0"))   # mm of the lever's height the arm meets (owner: ~2 mm)
ARM_T = 8.0               # the arm's height (Z), up from its bottom
Y_MARGIN = 1.5            # mm the post extends past the contact path in Y, each side
PUSH = float(os.environ.get("YPOST_PUSH", "9.0"))   # head travel past first touch (AFC's cut_move_dist 8.5 + 0.5)
FLEX = ("Bowden", "O2S USB cable", "O2S cable")
t0 = time.time(); logl = []
def log(*a):
    s = f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a); logl.append(s); print(s, flush=True)
res = {"model": os.path.basename(MODEL), "throw": THROW, "y_cut": YCUT}
try:
    import FreeCAD, Part
    import linkgeo, sweep_toolhead as ST
    V = FreeCAD.Vector
    ST.MODEL = MODEL
    with tempfile.TemporaryDirectory(prefix="ypost-") as d:
        pj = os.path.join(d, "plan.json"); ST.plan(pj); plan = json.load(open(pj))
    doc = FreeCAD.ActiveDocument
    lab = {o.Name: o.Label for o in doc.Objects}
    c = plan["carried"][HEAD]; (nx, ny, nz), (tx, ty, tz) = c["nozzle"], c["T"]
    def moves(x, y):                      # -> carriage, head, gantry translations for carried nozzle (x, y)
        tc = V(x - nx + tx, y - ny + ty, 0.0); return tc, tc - V(tx, ty, tz), V(0.0, tc.y, 0.0)
    head = list(plan["heads"][HEAD]); carriage = list(plan["carriage"]); gantry = list(plan["gantry"])
    shp = {}
    def S(n):
        if n not in shp: shp[n] = linkgeo.gshape(doc.getObject(n))
        return shp[n]
    lever = [n for n in head if lab[n].startswith("Crossbow - Lever")]
    if len(lever) != 1: raise RuntimeError(f"{len(lever)} Crossbow levers in the {HEAD} head")
    lv = S(lever[0]); lb = lv.BoundBox
    # the lever's tip, relative to the nozzle (docked shape; the carried head is the same shape moved)
    tipx, tipy = None, None
    y = lb.YMin
    while y < lb.YMax:
        cm = lv.common(Part.makeBox(lb.XLength + 2, 1.0, lb.ZLength + 2, V(lb.XMin - 1, y, lb.ZMin - 1)))
        if cm.Volume > 1e-4 and (tipx is None or cm.BoundBox.XMin < tipx): tipx, tipy = cm.BoundBox.XMin, y + 0.5
        y += 1.0
    tipx -= nx; tipy -= ny
    lz0, lz1 = lb.ZMin - tz, lb.ZMax - tz      # carried lever Z (the head drops tz onto the carriage)
    log(f"lever tip rel X {tipx:+.2f} at rel Y {tipy:+.2f}; carried Z {lz0:.2f}..{lz1:.2f}")
    # the XY left joint's top: the highest gantry part inside the arm's X span
    jtop = max(S(n).BoundBox.ZMax for n in gantry if S(n).BoundBox.XMax > EXTR[1] and S(n).BoundBox.XMin < -420.0
               and S(n).BoundBox.ZMax < lz1)
    log(f"XY left joint and gantry top under the arm: Z {jtop:.2f}")
    # 1. the lever's pivot: the Ø4.58 bore (Crossbow "Lever arm" drawing), a cylinder face of radius ~2.29
    cyl = [f for f in lv.Faces if f.Surface.__class__.__name__ == "Cylinder" and abs(f.Surface.Radius - 2.29) < 0.1]
    if not cyl: raise RuntimeError("no Ø4.58 pivot bore on the lever")
    ax = cyl[0].Surface.Axis; pc = cyl[0].Surface.Center
    if abs(abs(ax.z) - 1.0) > 1e-3: raise RuntimeError(f"pivot axis is not vertical: {ax}")
    piv_rel = (pc.x - nx, pc.y - ny)
    log(f"pivot: Ø{2 * cyl[0].Surface.Radius:.2f} bore at rel X {piv_rel[0]:+.2f}, Y {piv_rel[1]:+.2f} from the nozzle")
    res["pivot_rel"] = [round(v, 2) for v in piv_rel]
    face = X_LIMIT + PUSH + tipx               # full press lands at the travel limit
    x_touch, x_full = face - tipx, face - PUSH - tipx
    az0 = lz1 - OVERLAP_Z; az1 = az0 + ARM_T
    contact = (az0, lz1)
    # 2. the swing: the head moves -X from first touch; the lever turns about its pivot (fixed in the head) just enough
    #    to stay on the post face. A wide slab (Y +-12 of the cut) stands in for the post while the path is found.
    def lever_at(x, ang):                       # the carried lever with the nozzle at (x, YCUT), turned by ang deg
        _, th, _ = moves(x, YCUT); l = lv.copy(); l.translate(th)
        if ang: l.rotate(V(pc.x, pc.y, 0) + th, V(0, 0, 1), ang)
        return l
    def xmin_in(l, y0, y1):                     # the lever's min X inside the post's Y-Z band, with its Y
        band = Part.makeBox(200, y1 - y0, az1 - az0, V(face - 100, y0, az0))
        cm = l.common(band)
        if cm.Volume < 1e-6: return None, None
        xm = cm.BoundBox.XMin                   # the contact patch: the lever within 0.3 mm of its min X
        pt = cm.common(Part.makeBox(0.3, y1 - y0, az1 - az0, V(xm, y0, az0)))
        yc = (pt.BoundBox.YMin, pt.BoundBox.YMax) if pt.Volume > 1e-6 else None
        # (a nearest-point query to a plane picked a wrong point here; the patch is measured, not guessed)
        return xm, yc
    W = (YCUT - 12.0, YCUT + 12.0)
    l0 = lever_at(x_touch - 1.0, 0.0); x_a, _ = xmin_in(l0, *W)
    l1 = lever_at(x_touch - 1.0, 2.0); x_b, _ = xmin_in(l1, *W)
    sign = 1.0 if x_b > x_a else -1.0           # the turn that moves the tip +X (pushed in)
    path = []
    for k in range(0, int(round(PUSH / 0.5)) + 1):
        d = k * 0.5; x = x_touch - d
        lo, hi = 0.0, 0.0
        if d > 0:
            hi = 2.0
            while (xmin_in(lever_at(x, sign * hi), *W)[0] or 1e9) < face and hi < 64: hi *= 2.0
            for _ in range(22):
                mid = (lo + hi) / 2
                if (xmin_in(lever_at(x, sign * mid), *W)[0] or 1e9) < face: lo = mid
                else: hi = mid
        xm, yc = xmin_in(lever_at(x, sign * hi), *W)
        path.append(dict(push=d, nozzle_x=round(x, 2), angle=round(hi, 3), contact_y=[round(v, 2) for v in yc] if yc else None))
        log(f"   push {d:4.1f} mm (nozzle X {x:.2f}): lever turned {hi:6.3f} deg, contact patch Y "
            + (f"{yc[0]:.2f}..{yc[1]:.2f}" if yc else "NONE"))
    res["swing"] = path
    cy = [v for q in path if q["contact_y"] for v in q["contact_y"]]
    y0, y1 = min(cy) - Y_MARGIN, max(cy) + Y_MARGIN
    arm = [EXTR[1], y0, az0, face, y1, az1]
    base = [EXTR[0] + 10.0, min(y0, YCUT - BASE_HALF), EXTR[2], EXTR[1], max(y1, YCUT + BASE_HALF), az1]
    res["post"] = dict(arm=[round(v, 2) for v in arm], base=[round(v, 2) for v in base], face_x=round(face, 2),
                       nozzle_touch=round(x_touch, 2), nozzle_full=round(x_full, 2),
                       contact_z=[round(v, 2) for v in contact], contact_y=[round(min(cy), 2), round(max(cy), 2)],
                       angle_full=path[-1]["angle"])
    log(f"post: arm {res['post']['arm']}, base {res['post']['base']}; face X {face:.2f}; first touch at nozzle X "
        f"{x_touch:.2f}, full press ({PUSH} mm) at {x_full:.2f}; the contact moves over Y {min(cy):.2f}..{max(cy):.2f}; "
        f"lever turned {path[-1]['angle']:.2f} deg at full press; it meets the arm over Z {contact[0]:.2f}..{contact[1]:.2f} "
        f"({OVERLAP_Z} of the lever's {lz1 - lz0:.2f} mm), {az0 - jtop:.2f} mm above the joint's top")
    def bx(b): return Part.makeBox(b[3] - b[0], b[4] - b[1], b[5] - b[2], V(b[0], b[1], b[2]))
    post = bx(arm).fuse(bx(base))
    pb = post.BoundBox
    # fixed parts the post meets where it stands (it must sit on the extrusion and touch nothing else)
    moving = set(plan["bed"]) | set(gantry) | set(plan.get("belt", [])) | set(carriage)
    for h in plan["heads"]: moving |= set(plan["heads"][h])
    standin = {o.Name for o in doc.Objects if getattr(o, "StandInFor", "")}
    fx = []
    for o in doc.Objects:
        if not linkgeo.is_leaf(o) or o.Name in moving or o.Name in standin or o.Name in plan["exclude"]: continue
        try: s = linkgeo.gshape(o)
        except Exception: continue
        if not s.BoundBox.intersect(pb): continue
        v = s.common(post).Volume
        if v > 0.01: fx.append((round(v, 2), o.Label))
    res["post"]["fixed_in_it"] = sorted(fx, reverse=True)
    log(f"   fixed parts in the post: {fx or 'none'}")
    def hits(x, y, parts=("head", "carriage", "gantry"), skip_lever=False, lever_turned=None):
        """[(volume, part)] of the moving parts in the post with the carried nozzle at (x, y)"""
        tc, th, tg = moves(x, y)
        grp = dict(head=(head, th), carriage=(carriage, tc), gantry=(gantry, tg))
        out = []
        for g in parts:
            names, t = grp[g]
            for n in names:
                if lab[n].startswith(FLEX) or (skip_lever and n in lever): continue
                b = FreeCAD.BoundBox(S(n).BoundBox); b.move(t)
                if not b.intersect(pb): continue
                s = S(n).copy(); s.translate(t)
                try: v = s.common(post).Volume
                except Exception: v = -1.0
                if v > 0.01 or v < 0: out.append((round(v, 2), lab[n]))
        if lever_turned is not None:
            v = lever_at(x, sign * lever_turned).common(post).Volume
            if v > 0.01: out.append((round(v, 2), lab[lever[0]]))
        return sorted(out, reverse=True)
    # 2. the cut
    res["cut"] = dict(before_touch=hits(x_touch + 0.5, YCUT),
                      full_press_body=hits(x_full, YCUT, skip_lever=True, lever_turned=path[-1]["angle"] + 0.05))
    log(f"   0.5 mm before first touch, on the post: {res['cut']['before_touch'] or 'nothing'}")
    log(f"   full press, lever turned about its pivot (+0.05 deg): {res['cut']['full_press_body'] or 'nothing'}")
    lost = []                                   # recheck on the final post's own Y band: the lever must still sit on its face
    for q in path:
        xm, yc = xmin_in(lever_at(q["nozzle_x"], sign * q["angle"]), y0, y1)
        if xm is None or abs(xm - face) > 0.1 or not yc: lost.append(q["push"])
    res["cut"]["contact_lost_at"] = lost
    log(f"   contact on the final post through the push: {'held at every step' if not lost else 'LOST at ' + str(lost)}")
    gap = None
    for k in range(0, 41):
        if hits(x_full - k * 0.25, YCUT, skip_lever=True): gap = k * 0.25; break
    res["cut"]["body_gap_at_full"] = gap
    log(f"   head body meets the post {gap} mm beyond full press" if gap is not None
        else "   head body clear of the post for 10 mm beyond full press")
    # 3. the gantry pass, nozzle Y over the whole reach, 2 mm short of first touch and further right
    ylo, yhi = -50.0, 370.69                  # the carried nozzle's Y reach (front past the docks' pickup, rear)
    passing = {}
    for x in (x_touch + 2.0, -300.0, -100.0):
        bad = []
        yy = ylo
        while yy <= yhi:
            h = hits(x, yy)
            if h: bad.append((round(yy, 1), h[:2]))
            yy += 2.0
        passing[round(x, 2)] = bad
        log(f"   gantry pass at nozzle X {x:.2f}, Y {ylo}..{yhi}: {bad[:6] or 'clear'}")
    res["gantry_pass"] = passing
    # 4. the notch: nozzle positions near the post the head can't print at
    notch = []
    for i in range(0, int(round(x_touch + 6 - X_LIMIT)) + 1):
        x = X_LIMIT + i
        for j in range(-20, 21):
            yy = YCUT + j
            h = hits(x, yy, parts=("head",))
            if h: notch.append((round(x, 1), round(yy, 1), h[0][1]))
    res["notch"] = notch
    if notch:
        xs = [n[0] for n in notch]; ys = [n[1] for n in notch]
        res["notch_box"] = [min(xs), min(ys), max(xs), max(ys)]
        log(f"   notch: {len(notch)} of the 1 mm nozzle grid points; nozzle X {min(xs)}..{max(xs)}, Y {min(ys)}..{max(ys)}; "
            f"parts: {sorted({n[2] for n in notch})}")
    else: log("   notch: none")
except Exception:
    res["error"] = traceback.format_exc(); log("FAILED\n" + res["error"])
finally:
    json.dump(res, open(OUT + ".json", "w"), indent=1)
    open(OUT + ".log", "w").write("\n".join(logl) + "\n")
    os._exit(0)
