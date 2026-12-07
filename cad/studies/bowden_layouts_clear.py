# vt350#312: do the four bundle layouts with a wire spine clear the printer? Headless, read-only, never saves:
#   VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/studies/bowden_layouts_clear.py
# (VT350_MODEL; default lite-90.) Log: $VT350_WORK/logs/bowden_layouts_clear.log (+ .json). Verdict lines:
# "<layout>: clear" (or NOT clear) per layout, and "bowden layouts: clear" at the end.
#
# The shapes come from bowden_swing_arm.py's saved walks (cad/data/bowden_swing_arm_wire0.8128_{cam,fixed670}_spine160
# _shapes.json, EI 2000, the 0.032 in spine), as bowden_layouts_shapes.py reads them for the page:
#   - "cam 240": lite-81's cam arms (in the model since lite-81): each tool's head span from its lowered loop over the
#     whole walk, and parked from its raised loop. The arms stay; only their own tool's arm is left out of its span's
#     check (the span hangs from that arm's loop).
#   - "fixed 228": five rigid brackets replace the arms: a bar ARM_W x ARM_T from the pivot (Y 468) to 228 forward at
#     Z 670, on a foot against the rear top 4040's front face (Y 480). The arms, their hinge brackets and shaft are left
#     out (this layout removes them). The brackets and every head span are checked.
# Checked against every fixed solid of the model (not the moving groups or sweep_toolhead's exclusions; not the bundles
# themselves or their sweep stand-ins: they re-route): the head spans as points every ~5 mm along each solved shape
# (above Z SPAN_Z0: below it only the moving head is near, and the study checks the sag), gap = distance - BUNDLE_R;
# the brackets as solids; the swing arms as points every ~5 mm along each pose's arm (pivot to tip, parked and every
#   walk position), gap = distance - ARM_W / 2.
#   - "swing 112": GalvanicGlaze's swing arms (the published long arm) replace the cam arms, each at its own height
#     (the study's best order), pointing at its head; like the fixed layout, lite-81's arms and hinge are left out. Not modelled: the dancer's rear route (bowden_arms_dancer_clear.py checks it; unchanged).
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE] + [p for p in (os.path.join(os.path.dirname(os.path.dirname(HERE)), d)
                                     for d in ("cad/scripts", "platform/freecad")) if os.path.isdir(p)]

MODEL = os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/vt350-lite-90.FCStd")
DATA = os.path.join(os.path.dirname(HERE), "data")
CASES = {"dock 112 20": "bowden_swing_arm_wire0.8128_dock_spine160_shapes.json",
         "swing 112": "bowden_swing_arm_wire0.8128_swing_spine160_shapes.json",
         "cam 240": "bowden_swing_arm_wire0.8128_cam_spine160_shapes.json",
         "fixed 228": "bowden_swing_arm_wire0.8128_fixed670_spine160_shapes.json"}
if os.environ.get("CLEAR_CASES"):              # e.g. CLEAR_CASES="dock 112 20" to check one layout
    CASES = {k: v for k, v in CASES.items() if k in os.environ["CLEAR_CASES"].split(",")}
BUNDLE_R = 4.6                     # half the bundle's width (PTFE 4 + O2S cable 5.1 side by side, 9.2)
ARM_W, ARM_T = 10.0, 8.0           # bracket width and thickness (bowden_swing_arm.py)
FOOT = (20.0, 12.0, 24.0)          # the bracket's foot: X wide, Y deep (468..480), Z tall (up to the bracket's top)
REAR_FACE_Y = 480.0
SPAN_Z0 = 575.0
STEP = 5.0
NEAR, CLEAR = 6.0, 1.0
BUNDLE = ("Bowden Left", "Bowden Right", "Bowden slot", "O2S USB cable", "Zip tie, black (2.5 mm) slot", "Sweep stand-in", "Bundle split clip")
ARMS = ("Bowden arm T", "Bowden arm hinge")


def resample(X, step):
    import math
    out = [X[0]]
    for a, b in zip(X[:-1], X[1:]):
        L = math.dist(a, b); n = max(1, int(L // step))
        out += [[a[j] + (b[j] - a[j]) * (i / n) for j in range(3)] for i in range(1, n + 1)]
    return out


def main(p):
    import tempfile
    import FreeCAD, Part
    import sweep_toolhead
    from litelib import _t_dist, _Err
    V = FreeCAD.Vector
    p.log(f"model {MODEL} (read-only); head spans from bowden_swing_arm.py's saved walks (EI 2000, 0.032 in spine 160); "
          f"bundle R {BUNDLE_R}; spans checked above Z {SPAN_Z0}, every ~{STEP} mm")
    pr = p.open(MODEL)
    sweep_toolhead.MODEL = MODEL
    with tempfile.TemporaryDirectory(prefix="layouts-clear-") as td:
        sweep_toolhead.plan(os.path.join(td, "plan.json"))
        plan = json.load(open(os.path.join(td, "plan.json")))
    moving = set(plan["bed"]) | set(plan["gantry"]) | set(plan["carriage"]) | set(plan["belt"]) \
        | set(plan["heads"]["Left"]) | set(plan["heads"]["Right"])
    skip = moving | set(plan["exclude"])
    lab = {o.Name: o.Label for o in pr.leaves}
    base = {o.Name: pr.shapes[o.Name] for o in pr.leaves
            if o.Name not in skip and not o.Label.startswith(BUNDLE) and pr.shapes[o.Name] is not None
            and not pr.shapes[o.Name].isNull()}
    arm_of = {n: lab[n] for n in base if lab[n].startswith(ARMS)}
    p.log(f"fixed solids {len(base)} (of which lite-81's arms + hinge {len(arm_of)})")

    def near(shape, fixed):
        bb = shape.BoundBox; bb.enlarge(NEAR + BUNDLE_R)
        names = [n for n, s in fixed.items() if s.BoundBox.isValid() and s.BoundBox.intersect(bb)]
        ds = p.map(_t_dist, [(shape, fixed[n]) for n in names])
        bad = [(n, x.msg) for n, x in zip(names, ds) if isinstance(x, _Err)]
        if bad: raise RuntimeError(f"distToShape failed: {bad[:3]}")
        return {n: x for n, x in zip(names, ds)}

    result, allok = {}, True
    for cfg, fn in CASES.items():
        d = json.load(open(os.path.join(DATA, fn)))["shapes"][cfg]
        kind = cfg.split()[0]
        fixed_all = {n: s for n, s in base.items() if not (kind in ("fixed", "swing", "dock") and n in arm_of)}
        rows, ok_cfg = [], True
        # the brackets (fixed layout): bar + foot, per tool
        if kind == "fixed":
            for t, tool in sorted(d.items(), key=lambda kv: int(kv[0])):
                ax, ay, az = tool["anchor"]; ty = tool["parked"]["tip"][1]
                bar = Part.makeBox(ARM_W, ay - ty, ARM_T, V(ax - ARM_W / 2, ty, az - ARM_T / 2))
                fx, fy, fz = FOOT
                foot = Part.makeBox(fx, fy, fz, V(ax - fx / 2, REAR_FACE_Y - fy, az + ARM_T / 2 - fz))
                br = bar.fuse(foot)
                gaps = near(br, fixed_all)
                close = sorted((round(g, 2), lab[n]) for n, g in gaps.items() if g < NEAR)
                worst = min([g for g, _ in close] + [float("inf")])
                # the foot sits ON the bar's face: a 0 gap to the rear top 4040 is the mount, not a clash
                clash = [(g, w) for g, w in close if g < CLEAR and not ("4040" in w and abs(g) < 0.05)]
                ok = not clash; ok_cfg &= ok
                p.check(ok, f"{cfg} bracket T{t}: {'clear' if ok else 'NOT clear'} (X {ax}, Y {ty:.0f}..{ay:.0f} + foot to "
                            f"{REAR_FACE_Y:.0f}, Z {az - ARM_T / 2:.0f}..{az + ARM_T / 2:.0f}; nearest {worst:.2f})")
                for g, w in close: p.log(f"      {g:7.2f}  {w}")
                rows.append(dict(what=f"bracket T{t}", worst=worst, close=close, ok=ok))
        # the swing arms: every pose of each arm, as points (the pivot's own bracket on the rear bar is not modelled)
        if kind in ("swing", "dock"):
            for t, tool in sorted(d.items(), key=lambda kv: int(kv[0])):
                pts = []
                for w in [tool["parked"]] + [w for w in tool["walk"] if w]:
                    pts += resample([tool["anchor"], w["tip"]], STEP)
                cloud = Part.makeCompound([Part.Vertex(V(*q)) for q in pts])
                gaps = {n: g - ARM_W / 2 for n, g in near(cloud, fixed_all).items()}
                close = sorted((round(g, 2), lab[n]) for n, g in gaps.items() if g < NEAR)
                worst = min([g for g, _ in close] + [float("inf")])
                ok = worst >= CLEAR; ok_cfg &= ok
                p.check(ok, f"{cfg} arm T{t} (Z {tool['z']:.0f}, every pose): {'clear' if ok else 'NOT clear'} "
                            f"(nearest {worst:.2f}, needs >= {CLEAR})")
                for g, w in close: p.log(f"      {g:7.2f}  {w}")
                rows.append(dict(what=f"arm T{t}", worst=worst, close=close, ok=ok))
        # the head spans: every walk position and parked, as points above SPAN_Z0
        for t, tool in sorted(d.items(), key=lambda kv: int(kv[0])):
            own = {n for n, l in arm_of.items() if l.startswith(f"Bowden arm T{t} ")}
            fixed = {n: s for n, s in fixed_all.items() if n not in own}
            pts = []
            for w in [tool["parked"]] + [w for w in tool["walk"] if w]:
                X = [w["X"][i:i + 3] for i in range(0, len(w["X"]), 3)]
                pts += [q for q in resample(X, STEP) if q[2] > SPAN_Z0]
            cloud = Part.makeCompound([Part.Vertex(V(*q)) for q in pts])
            gaps = {n: g - BUNDLE_R for n, g in near(cloud, fixed).items()}
            close = sorted((round(g, 2), lab[n]) for n, g in gaps.items() if g < NEAR)
            worst = min([g for g, _ in close] + [float("inf")])
            ok = worst >= CLEAR; ok_cfg &= ok
            p.check(ok, f"{cfg} T{t} head spans: {'clear' if ok else 'NOT clear'} ({len(pts)} points over "
                        f"{1 + sum(1 for w in tool['walk'] if w)} shapes; nearest {worst:.2f}, needs >= {CLEAR})")
            for g, w in close: p.log(f"      {g:7.2f}  {w}")
            rows.append(dict(what=f"T{t} head spans", worst=worst, close=close, ok=ok))
        allok &= ok_cfg
        p.log(f"{cfg}: {'clear' if ok_cfg else 'NOT clear'}")
        result[cfg] = dict(ok=ok_cfg, rows=rows)
    p.log(f"bowden layouts: {'clear' if allok else 'NOT clear'}")
    p.dump(dict(model=MODEL, result=result))
    p.finish([])
    if not p.errs: p.log("bowden_layouts_clear: done (read-only, nothing saved)")


if __name__ in ("__main__", "bowden_layouts_clear") and "FreeCAD" in sys.modules:
    import litelib
    litelib.Pass("bowden_layouts_clear").run(main)
