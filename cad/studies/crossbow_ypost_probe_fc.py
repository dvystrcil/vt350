# SPDX-License-Identifier: GPL-3.0-or-later
"""vt350#78, option G: a static post fixed partway along the left Y extrusion (owner 2026-11-28: "the depressor can be
attached halfway on the left Y gantry extrusion"). Real shapes, read-only.

The Crossbow lever pivots (README "Lever Arm Pivot"; the CNC lever's Ø4.58 bore), and it cuts when its tip is pushed
FORWARD, toward the printer's front (owner, 2026-11-28; the model agrees: turned the other way it runs into a screw at
once). So the post sits behind the tip and the head moves REARWARD (+Y) into it, at the left travel limit.

  1. which way the lever cuts: turned each way about its pivot, the stop side hits the head's own parts;
  2. the post: an arm reaching +X over the XY left joint's path, overlapping the tip by YPOST_OVERLAP_X in X and the
     lever's top YPOST_OVERLAP_Z in Z (owner: ~2 mm), its front face on the tip's rear;
  3. the swing: the head moves +Y from first touch; at each 0.5 mm the lever turns just enough to stay on the face, and
     the contact patch is measured (the lever within 0.3 mm of the face);
  4. the cut, the gantry pass over the whole Y reach, and the notch (nozzle positions the head can't print at).

    $APP freecadcmd $PWD/cad/studies/crossbow_ypost_probe_fc.py     # -> cad/data/crossbow_ypost_probe.json + .log
    VT350_MODEL=<.FCStd> (default vt350-lite-81); YPOST_PUSH=9.0; YPOST_Y=205.5 (nozzle Y at first touch);
    YPOST_OVERLAP_X=2.0; YPOST_OVERLAP_Z=2.0
"""
import json, os, sys, time, tempfile, traceback
REPO = os.environ.get("VT350_REPO", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = REPO + "/cad/data/crossbow_ypost_probe"
MODEL = os.environ.get("VT350_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-81.FCStd"))
YCUT = float(os.environ.get("YPOST_Y", "205.5"))      # the print square's centre in Y
sys.path[:0] = [REPO + "/cad/studies", REPO + "/platform/freecad", REPO + "/cad/scripts"]
HEAD = "Left"
X_LIMIT = -416.0          # nozzle X: the carriage's SpeedClip meets the XY left joint at -417 (sweep)
EXTR = (-520.0, -480.0, 450.0)       # the left Y 2040: X span and its top Z (lite-81 part index, "2040 (3)001")
BASE_HALF = 10.0          # the base's half length in Y on the extrusion (T-nuts in its top slot)
OVERLAP_Z = float(os.environ.get("YPOST_OVERLAP_Z", "2.0"))   # mm of the lever's height the arm meets (owner: ~2 mm)
ARM_T = 8.0               # the arm's height (Z), up from its bottom
OVERLAP_X = float(os.environ.get("YPOST_OVERLAP_X", "2.0"))   # mm the arm reaches past the tip in X at first touch
ARM_W = 8.0               # the arm's depth in Y, rearward from its front face
PUSH = float(os.environ.get("YPOST_PUSH", "9.0"))   # head travel past first touch (AFC's cut_move_dist 8.5 + 0.5)
FLEX = ("Bowden", "O2S USB cable", "O2S cable")
t0 = time.time(); logl = []
def log(*a):
    s = f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a); logl.append(s); print(s, flush=True)
res = {"model": os.path.basename(MODEL), "push": PUSH, "y_cut": YCUT}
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
    #    which way it cuts: turn it 2 deg each way (docked, in its own head) and see what it runs into
    eb = FreeCAD.BoundBox(lb); eb.enlarge(15)
    nb_ = [n for n in head if n not in lever and not lab[n].startswith(FLEX) and S(n).BoundBox.intersect(eb)]
    base0 = {n: lv.common(S(n)).Volume for n in nb_}
    def turned_docked(ang):
        l = lv.copy(); l.rotate(V(pc.x, pc.y, 0), V(0, 0, 1), ang); return l
    def clash(ang):
        l = turned_docked(ang); out = {}
        for n in nb_:
            try: v = l.common(S(n)).Volume - base0[n]
            except Exception: v = -1.0
            if v > 0.01: out[lab[n]] = round(v, 3)
        return out
    tip0 = min(lv.Vertexes, key=lambda v: v.Point.x).Point
    turn = {}
    for sg in (1.0, -1.0):
        t = min(turned_docked(sg * 2.0).Vertexes, key=lambda v: v.Point.x).Point
        cl = clash(sg * 2.0)
        stop = sum(v for k, v in cl.items() if not k.startswith("Crossbow - Blade caddy"))
        turn[sg] = (stop, t.y - tip0.y, cl)
        log(f"   turned {sg * 2:+.0f} deg: tip dY {t.y - tip0.y:+.2f}; runs into {cl or 'nothing'}")
    sign = min(turn, key=lambda k: turn[k][0])
    if turn[sign][1] >= 0: raise RuntimeError("the free turn moves the tip rearward: not the forward push the owner describes")
    res["cut_turn"] = dict(sign=sign, stop_side=turn[-sign][2], cut_side=turn[sign][2])
    log(f"the lever cuts turning {sign:+.0f} (tip forward, -Y); the other way is its stop")
    # 2. the post, at the travel limit
    XCUT = X_LIMIT
    tip_abs = XCUT + tipx
    arm_end = tip_abs + OVERLAP_X
    az0, az1 = lz1 - OVERLAP_Z, lz1 - OVERLAP_Z + ARM_T
    contact = (az0, lz1)
    def lever_at(x, y, ang):                    # the carried lever with the nozzle at (x, y), turned by ang deg
        _, th, _ = moves(x, y); l = lv.copy(); l.translate(th)
        if ang: l.rotate(V(pc.x, pc.y, 0) + th, V(0, 0, 1), ang)
        return l
    def band(y0, y1): return Part.makeBox(arm_end - (tip_abs - 30.0), y1 - y0, az1 - az0, V(tip_abs - 30.0, y0, az0))
    def ymax_in(l):                             # the lever's max Y inside the arm's X-Z band, and its contact patch in X
        cm = l.common(band(YCUT - 80.0, YCUT + 80.0))
        if cm.Volume < 1e-6: return None, None
        ym = cm.BoundBox.YMax
        pt = cm.common(Part.makeBox(200.0, 0.3, az1 - az0, V(tip_abs - 100.0, ym - 0.3, az0)))
        return ym, ((pt.BoundBox.XMin, pt.BoundBox.XMax) if pt.Volume > 1e-6 else None)
    yface, _ = ymax_in(lever_at(XCUT, YCUT, 0.0))
    if yface is None: raise RuntimeError("the lever doesn't reach the arm's band at the cut position")
    # 3. the swing: the head moves +Y; the lever turns (cut side) just enough to stay behind the face
    path = []
    for k in range(0, int(round(PUSH / 0.5)) + 1):
        d = k * 0.5; y = YCUT + d
        lo, hi = 0.0, 0.0
        if d > 0:
            hi = 2.0
            while (ymax_in(lever_at(XCUT, y, sign * hi))[0] or -1e9) > yface and hi < 64: hi *= 2.0
            for _ in range(22):
                mid = (lo + hi) / 2
                if (ymax_in(lever_at(XCUT, y, sign * mid))[0] or -1e9) > yface: lo = mid
                else: hi = mid
        ym, xc = ymax_in(lever_at(XCUT, y, sign * hi))
        path.append(dict(push=d, nozzle_y=round(y, 2), angle=round(hi, 3), contact_x=[round(v, 2) for v in xc] if xc else None))
        log(f"   push {d:4.1f} mm (nozzle Y {y:.2f}): lever turned {hi:6.3f} deg, contact patch X "
            + (f"{xc[0]:.2f}..{xc[1]:.2f}" if xc else "NONE"))
    res["swing"] = path
    cut_clash = clash(sign * (path[-1]["angle"]))
    res["cut_turn"]["at_full_press"] = cut_clash
    log(f"   the lever turned {path[-1]['angle']:.2f} deg in its own head runs into: {cut_clash or 'nothing'} "
        "(the blade caddy is the part it drives)")
    arm = [EXTR[1], yface, az0, arm_end, yface + ARM_W, az1]
    base = [EXTR[0] + 10.0, yface - 6.0, EXTR[2], EXTR[1], yface + 14.0, az1]
    y_touch, y_full = YCUT, YCUT + PUSH
    res["post"] = dict(arm=[round(v, 2) for v in arm], base=[round(v, 2) for v in base], face_y=round(yface, 2),
                       arm_end_x=round(arm_end, 2), nozzle_x=XCUT, nozzle_touch_y=round(y_touch, 2),
                       nozzle_full_y=round(y_full, 2), contact_z=[round(v, 2) for v in contact],
                       angle_full=path[-1]["angle"], sign=sign)
    log(f"post: arm {res['post']['arm']}, base {res['post']['base']}; front face Y {yface:.2f}, reaching to X "
        f"{arm_end:.2f} ({OVERLAP_X} mm past the tip at X {tip_abs:.2f}); nozzle X {XCUT}: first touch at Y {y_touch:.2f}, "
        f"full press ({PUSH} mm) at Y {y_full:.2f}; lever turned {path[-1]['angle']:.2f} deg; meets the arm over Z "
        f"{contact[0]:.2f}..{contact[1]:.2f} ({OVERLAP_Z} of the lever's {lz1 - lz0:.2f} mm), {az0 - jtop:.2f} mm above "
        "the joint's top")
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
            v = lever_at(x, y, sign * lever_turned).common(post).Volume
            if v > 0.01: out.append((round(v, 2), lab[lever[0]]))
        return sorted(out, reverse=True)
    # 4. the cut
    res["cut"] = dict(before_touch=hits(XCUT, y_touch - 0.5),
                      full_press_body=hits(XCUT, y_full, skip_lever=True, lever_turned=path[-1]["angle"] + 0.05))
    log(f"   0.5 mm before first touch, on the post: {res['cut']['before_touch'] or 'nothing'}")
    log(f"   full press, lever turned about its pivot (+0.05 deg): {res['cut']['full_press_body'] or 'nothing'}")
    lost = []                                   # on the final post: the lever must still sit on its face, inside its X
    for q in path:
        cm = lever_at(XCUT, q["nozzle_y"], sign * q["angle"]).common(post)
        near = lever_at(XCUT, q["nozzle_y"], sign * q["angle"]).common(
            Part.makeBox(arm_end - EXTR[1], 0.3, az1 - az0, V(EXTR[1], yface - 0.3, az0)))
        if cm.Volume > 0.05 or near.Volume < 1e-6: lost.append(q["push"])
    res["cut"]["contact_lost_at"] = lost
    log(f"   contact on the final post through the push: {'held at every step' if not lost else 'LOST at ' + str(lost)}")
    gap = None
    for k in range(0, 41):
        if hits(XCUT, y_full + k * 0.25, skip_lever=True): gap = k * 0.25; break
    res["cut"]["body_gap_at_full"] = gap
    log(f"   head body meets the post {gap} mm beyond full press" if gap is not None
        else "   head body clear of the post for 10 mm beyond full press")
    # 5. the gantry pass, nozzle Y over the whole reach, just right of the notch and further right
    ylo, yhi = -50.0, 370.69                  # the carried nozzle's Y reach (front past the docks' pickup, rear)
    passing = {}
    for x in (XCUT + OVERLAP_X + 2.0, -300.0, -100.0):
        bad = []
        yy = ylo
        while yy <= yhi:
            h = hits(x, yy)
            if h: bad.append((round(yy, 1), h[:2]))
            yy += 2.0
        passing[round(x, 2)] = bad
        log(f"   gantry pass at nozzle X {x:.2f}, Y {ylo}..{yhi}: {bad[:6] or 'clear'}")
    res["gantry_pass"] = passing
    # 6. the notch: nozzle positions near the post the head can't print at
    notch = []
    for i in range(0, 13):
        x = X_LIMIT + i
        for j in range(-15, 31):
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
