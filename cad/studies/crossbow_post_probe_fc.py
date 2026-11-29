# SPDX-License-Identifier: GPL-3.0-or-later
"""vt350#78, the static post (owner 2026-11-28: "make the depressor static, and move the head to cut instead").
Real shapes, not boxes (the box estimate put the cut lane at nozzle Y 13; a render of it showed the carried head's
extruder in slot 2's parked O2S heat sink, and the lever passing beside the post). Read-only.

  1. the carried head's Crossbow lever: its outline in X per 1 mm of Y (relative to the nozzle), sliced through its
     Z band, so a post goes where the lever really is;
  2. the cut lane: the smallest nozzle Y at which the carried head and carriage stay clear of everything fixed (the
     parked heads, docks, frame) across the cut stroke, by stepping the head toward the docks by the real distance;
  3. the post: placed on the lever's reach at that lane, then the head body's clearance to it at full press.

    $APP freecadcmd $PWD/cad/studies/crossbow_post_probe_fc.py     # -> cad/data/crossbow_post_probe.json + .log
    VT350_MODEL=<.FCStd> (default vt350-lite-81); CROSSBOW_THROW=9.0 (mm, the lever's travel; measure it, AC1)
"""
import json, os, sys, time, tempfile, traceback
REPO = os.environ.get("VT350_REPO", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = REPO + "/cad/data/crossbow_post_probe"
MODEL = os.environ.get("VT350_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-81.FCStd"))
THROW = float(os.environ.get("CROSSBOW_THROW", "9.0"))
sys.path[:0] = [REPO + "/cad/studies", REPO + "/platform/freecad", REPO + "/cad/scripts"]
HEAD = "Left"                                   # slot 1, the head carried in the study
X_STROKE = (-300.0, -345.0)                     # nozzle X range of the cut moves near slot 2 (lane checked across it)
REGION = (-470.0, -130.0, 380.0, -240.0, 90.0, 530.0)   # fixed parts considered: the front-left docks' corner
FLEX = ("Bowden", "O2S USB cable", "O2S cable")          # flexible runs: posed for one position, not checked
ARMS = {                                        # the post's arm, back to the slot 2 dock bracket
    "drawn": [-376.0, -60.0, 460.0, -370.0, 12.97, 465.69],     # the one in the first renders
    "flush": [-376.0, -60.0, 460.0, -368.0, 12.97, 465.69],     # flush with the post face
}
CLEAR = 1.0                                     # mm kept between the carried head and anything fixed
t0 = time.time(); logl = []
def log(*a):
    s = f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a); logl.append(s); print(s, flush=True)
res = {"model": os.path.basename(MODEL), "throw": THROW}
try:
    import FreeCAD, Part
    import linkgeo, sweep_toolhead as ST
    V = FreeCAD.Vector
    ST.MODEL = MODEL
    with tempfile.TemporaryDirectory(prefix="post-") as d:
        pj = os.path.join(d, "plan.json"); ST.plan(pj); plan = json.load(open(pj))
    doc = FreeCAD.ActiveDocument
    lab = {o.Name: o.Label for o in doc.Objects}
    c = plan["carried"][HEAD]; (nx, ny, nz), (tx, ty, tz) = c["nozzle"], c["T"]
    def moves(x, y):
        tc = V(x - nx + tx, y - ny + ty, 0.0); return tc, tc - V(tx, ty, tz)
    head = [n for n in plan["heads"][HEAD]]
    carriage = list(plan["carriage"])
    standin = {o.Name for o in doc.Objects if getattr(o, "StandInFor", "")}
    moving = set(plan["bed"]) | set(plan["gantry"]) | set(plan.get("belt", [])) | set(carriage)
    for h in plan["heads"]: moving |= set(plan["heads"][h])
    shp = {}
    def S(n):
        if n not in shp: shp[n] = linkgeo.gshape(doc.getObject(n))
        return shp[n]
    lever = [n for n in head if lab[n].startswith("Crossbow - Lever")]
    if len(lever) != 1: raise RuntimeError(f"{len(lever)} Crossbow levers in the {HEAD} head")
    lv = S(lever[0]); lb = lv.BoundBox
    log(f"lever {lab[lever[0]]}: docked box X {lb.XMin:.2f}..{lb.XMax:.2f} Y {lb.YMin:.2f}..{lb.YMax:.2f} Z {lb.ZMin:.2f}..{lb.ZMax:.2f}; "
        f"docked nozzle ({nx:.2f}, {ny:.2f}, {nz:.2f})")
    # 1. lever outline: per 1 mm Y slab, the lever's min X (relative to the nozzle) and its Z span there
    prof = []
    y = lb.YMin
    while y < lb.YMax:
        cm = lv.common(Part.makeBox(lb.XLength + 2, 1.0, lb.ZLength + 2, V(lb.XMin - 1, y, lb.ZMin - 1)))
        if cm.Volume > 1e-4:
            b = cm.BoundBox
            prof.append(dict(y=round(y + 0.5 - ny, 2), xmin=round(b.XMin - nx, 2), xmax=round(b.XMax - nx, 2),
                             z=(round(b.ZMin - nz, 2), round(b.ZMax - nz, 2)), zabs=(round(b.ZMin - tz, 2), round(b.ZMax - tz, 2))))
        y += 1.0
    res["lever_profile"] = prof
    for p in prof: log(f"   lever rel Y {p['y']:+7.2f}: X {p['xmin']:+7.2f} .. {p['xmax']:+7.2f}, carried Z {p['zabs'][0]:.2f}..{p['zabs'][1]:.2f}")
    tip = min(prof, key=lambda p: p["xmin"])
    log(f"lever tip (most -X): rel X {tip['xmin']:+.2f} at rel Y {tip['y']:+.2f}")
    # 2. the lane
    def inreg(b):
        x0, y0, z0, x1, y1, z1 = REGION
        return b.XMax > x0 and b.XMin < x1 and b.YMax > y0 and b.YMin < y1 and b.ZMax > z0 and b.ZMin < z1
    fixed = []
    for o in doc.Objects:
        if not linkgeo.is_leaf(o) or o.Name in moving or o.Name in standin or o.Name in plan["exclude"]: continue
        if o.Label.startswith(FLEX): continue
        try: b = linkgeo.gshape(o).BoundBox
        except Exception: continue
        if inreg(b): fixed.append(o.Name)
    mov = [n for n in head + carriage if not lab[n].startswith(FLEX)]
    log(f"lane: {len(mov)} carried head + carriage solids against {len(fixed)} fixed solids in the docks' corner")
    def placed(names, t):
        out = []
        for n in names:
            s = S(n).copy(); s.translate(t); out.append((n, s))
        return out
    def near(b, g, m):
        return not (b.XMin - m > g.XMax or g.XMin - m > b.XMax or b.YMin - m > g.YMax or g.YMin - m > b.YMax
                    or b.ZMin - m > g.ZMax or g.ZMin - m > b.ZMax)
    def overlaps(x, y, extra=(), skip_lever=False, m=0.0):
        """[(volume, carried part, fixed part)] at nozzle (x, y); `m` grows the fixed side's boxes for the pre-filter"""
        tc, th = moves(x, y)
        ms = placed([n for n in head if not (skip_lever and n in lever)], th) + placed(carriage, tc)
        fx = [(f, S(f)) for f in fixed] + list(extra)
        out = []
        for n, s in ms:
            if lab[n].startswith(FLEX): continue
            b = s.BoundBox
            for f, g in fx:
                if not near(b, g.BoundBox, m): continue
                try: v = s.common(g).Volume
                except Exception: v = 0.0
                if v > 0.01: out.append((round(v, 2), lab[n], lab.get(f, f)))
        return sorted(out, reverse=True)
    lane = {}
    prev = json.load(open(OUT + ".json")) if os.environ.get("POST_ARMS_ONLY") else None
    for x in ([] if prev else [X_STROKE[0] + i * (X_STROKE[1] - X_STROKE[0]) / 4 for i in range(5)]):
        lo, hi = 0.0, 45.0                          # nozzle Y: lo assumed to clash, hi must be clear
        first = overlaps(x, lo)
        if not overlaps(x, hi) == []: raise RuntimeError(f"X {x}: the head isn't clear even at nozzle Y {hi}")
        if not first: hi = lo
        while hi - lo > 0.5:
            mid = (lo + hi) / 2
            if overlaps(x, mid): lo = mid
            else: hi = mid
        lane[round(x, 2)] = dict(y=round(hi, 2), at_lo=overlaps(x, lo)[:3] if hi > 0 else [])
        log(f"   nozzle X {x:8.2f}: clear from nozzle Y {hi:6.2f}; just below it: {lane[round(x, 2)]['at_lo']}")
    if prev: lane = prev["lane_by_x"]; log("lane: from the previous run (POST_ARMS_ONLY)")
    res["lane_by_x"] = lane
    ylane = max(v["y"] for v in lane.values()) + CLEAR
    res["lane_y"] = round(ylane, 2)
    log(f"lane: nozzle Y {ylane:.2f} (the first clear Y across X {X_STROKE[0]}..{X_STROKE[1]}, + {CLEAR} mm)")
    # 3. the post on the lever's tip strip
    tipband = [p for p in prof if p["xmin"] <= tip["xmin"] + 1.0]          # within 1 mm of the tip's reach
    py0, py1 = min(p["y"] for p in tipband) - 0.5, max(p["y"] for p in tipband) + 0.5
    face_rel = tip["xmin"] + 0.0                     # the post face where the tip first touches, rel. to the nozzle
    X_POST = -368.0                                   # the post's +X face (between the slot 1 and 2 parked heads)
    x_touch = X_POST - face_rel                       # nozzle X at first touch
    x_full = x_touch - THROW
    pz0, pz1 = tip["zabs"][0] + 0.5, tip["zabs"][1] + 1.5
    post = [X_POST - 8.0, ylane + py0, pz0, X_POST, ylane + py1, pz1]
    res["post"] = dict(box=[round(v, 2) for v in post], nozzle_touch=round(x_touch, 2), nozzle_full=round(x_full, 2),
                       tip_strip_rel_y=(round(py0, 2), round(py1, 2)))
    log(f"post: box {res['post']['box']}; first touch at nozzle X {x_touch:.2f}, full press ({THROW} mm) at {x_full:.2f}")
    ps = Part.makeBox(post[3] - post[0], post[4] - post[1], post[5] - post[2], V(post[0], post[1], post[2]))
    pin = [o for o in overlaps(x_touch + 0.5, ylane, extra=[("POST", ps)]) if o[2] == "POST"]
    log(f"   0.5 mm before touch, anything on the post: {pin}")
    res["post"]["before_touch"] = pin
    full = overlaps(x_full, ylane, extra=[("POST", ps)])
    lev_in = [o for o in full if o[2] == "POST" and o[1].startswith("Crossbow - Lever")]
    others = [o for o in full if not o[1].startswith("Crossbow - Lever")]
    log(f"   full press: the lever in the post (the rigid model's lever travel) {lev_in}; anything else: {others}")
    res["post"]["full_press_lever"] = lev_in; res["post"]["full_press_other"] = others
    # body clearance at full press: the head without its lever, moved further -X until it meets the post
    gap = None
    for k in range(0, 41):
        d = k * 0.25
        if [o for o in overlaps(x_full - d, ylane, extra=[("POST", ps)], skip_lever=True) if o[2] == "POST"]:
            gap = d; break
    res["post"]["body_gap_at_full"] = gap
    log(f"   head body (lever left out) meets the post {gap} mm beyond full press" if gap is not None
        else "   head body clear of the post for 10 mm beyond full press")
    # 4. the arm that holds the post: candidates, each must stay clear of everything fixed (the parked heads, docks)
    #    and of the carried head along the whole cut lane, out to full press + 1 mm
    def bx(b): return Part.makeBox(b[3] - b[0], b[4] - b[1], b[5] - b[2], V(b[0], b[1], b[2]))
    arms = {}
    for name, b in ARMS.items():
        a = bx(b)
        fx = [(round(v, 2), lab[f]) for f in fixed if near(a.BoundBox, S(f).BoundBox, 0.0)
              for v in [a.common(S(f)).Volume] if v > 0.01]
        hits = {}
        # the lever stops at the post (its tip holds at the post face, the head moves on: assumed to slide, not
        # pivot; check on the real cutter), so past first touch it stays at x_touch; the body goes to full press + 1
        for x in [X_STROKE[0] + i * ((x_full - 1.0) - X_STROKE[0]) / 8 for i in range(9)]:
            for o in overlaps(x, ylane, extra=[("ARM", a)], skip_lever=True):
                if o[2] == "ARM": hits.setdefault(o[1], []).append(round(x, 1))
            _, th = moves(max(x, x_touch), ylane)
            l = lv.copy(); l.translate(th); v = l.common(a).Volume
            if v > 0.01: hits.setdefault("Crossbow - Lever", []).append(round(x, 1))
        arms[name] = dict(box=b, fixed=sorted(fx, reverse=True), carried=hits)
        log(f"   arm {name} {b}: fixed parts in it {fx or 'none'}; carried head on it {hits or 'never'}")
    res["arms"] = arms
    res["fixed_count"] = len(fixed)
except Exception:
    res["error"] = traceback.format_exc(); log("FAILED\n" + res["error"])
finally:
    json.dump(res, open(OUT + ".json", "w"), indent=1)
    open(OUT + ".log", "w").write("\n".join(logl) + "\n")
    os._exit(0)
