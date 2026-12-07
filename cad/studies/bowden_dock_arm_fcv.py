# vt350#312: the dock-held swing arm layout (bowden_swing_arm.py "dock 112 20" + the 160 mm 0.032 in spine) as a
# FreeCAD file for fc-viewer, to see it inside the printer. Read-only: builds a new document from the saved shapes,
# opens no model. GUI under xvfb keeps the colours (headless works, without colours):
#   DOCK_FCV_OUT=~/Documents/VT350/fcv/dock-arms.FCStd ~/.claude/scripts/heavy-run.sh \
#       xvfb-run -a -s "-screen 0 1280x1024x24" $APP $PWD/cad/studies/bowden_dock_arm_fcv.py
# then push it with the printer around it (cad/viewer/fcv/dock-arms-context.json), see notes/scripts.md.
# Groups (one eye each in the viewer's tree):
#   "All docked": the five arms held up at Z 670 by the dock lever, each pointing at its docked head, and the five
#     bundles from the tip down to the O2S lock (spine in steel).
#   "T<n> active, head <where>": that tool's arm released (20 mm down, on its stop), swivelled at its head, and its
#     bundle; for T0, T2, T4 at the lock's left-most, right-most and front-most positions of the walk.
# The arm: a 10 x 8 bar from the pivot (over the roof exit, Y 468) to the tip, a R 15 hub at the pivot; the hinge,
# stop, plunger and cable are not drawn (not designed yet). The bundle: a 9.2 mm tube (PTFE + O2S cable side by side).
import json, os, sys, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "data", "bowden_swing_arm_wire0.8128_dock_spine160_shapes.json")
CFG = "dock 112 20"
OUT = os.path.expanduser(os.environ.get("DOCK_FCV_OUT", "~/Documents/VT350/fcv/dock-arms.FCStd"))
BUNDLE_R, ARM_W, ARM_T, HUB_R = 4.6, 10.0, 8.0, 15.0
SHOW = {"0": "T0", "2": "T2", "4": "T4"}
COL = {"arm": (0.95, 0.55, 0.10), "arm_active": (0.85, 0.15, 0.15), "bundle": (0.20, 0.45, 0.85),
       "bundle_active": (0.10, 0.75, 0.35), "spine": (0.75, 0.75, 0.78), "hub": (0.30, 0.30, 0.30)}


def log(msg):
    with open(OUT + ".log", "a") as f: f.write(f"{msg}\n")
    print(msg)


def main():
    import FreeCAD, Part
    V = FreeCAD.Vector
    if os.path.exists(OUT + ".log"): os.remove(OUT + ".log")
    d = json.load(open(SRC))["shapes"][CFG]
    doc = FreeCAD.newDocument("DockArms")
    doc.License = "GPL-3.0-or-later"                      # our own work (REUSE.toml); fc-viewer shows it
    doc.LicenseURL = "https://www.gnu.org/licenses/gpl-3.0.html"

    def pts(w):
        X = w["X"]; return [V(*X[i:i + 3]) for i in range(0, len(X), 3)]

    def tube(P):
        out = []
        for a, b in zip(P[:-1], P[1:]):
            L = (b - a).Length
            if L > 1e-6: out.append(Part.makeCylinder(BUNDLE_R, L, a, (b - a) * (1.0 / L)))
            out.append(Part.makeSphere(BUNDLE_R, b))
        return Part.makeCompound(out) if out else None

    def split(P, spine):
        """the polyline's last `spine` mm (above the lock) apart from the rest"""
        acc, k = 0.0, len(P) - 1
        while k > 0 and acc < spine:
            acc += (P[k] - P[k - 1]).Length; k -= 1
        return P[:k + 1], P[k:]

    def arm(anchor, tip):
        a, t = V(*anchor), V(*tip); u = t - a; L = u.Length; u.normalize()
        bar = Part.makeBox(L, ARM_W, ARM_T, V(0, -ARM_W / 2, -ARM_T / 2))
        bar.Placement = FreeCAD.Placement(a, FreeCAD.Rotation(V(1, 0, 0), u))
        return bar

    def add(group, label, shape, colour):
        f = doc.addObject("Part::Feature", "Part"); f.Shape = shape; f.Label = label; group.addObject(f)
        if FreeCAD.GuiUp:
            f.ViewObject.ShapeColor = COL[colour]

    def pose(group, t, tool, w, active):
        P = pts(w); body, sp = split(P, w["spine"])
        add(group, f"T{t} arm{' (released, on its stop)' if active else ' (held up by the dock)'}",
            arm(tool["anchor"], w["tip"]), "arm_active" if active else "arm")
        add(group, f"T{t} pivot hub", Part.makeCylinder(HUB_R, ARM_T, V(*tool["anchor"]) - V(0, 0, ARM_T / 2)), "hub")
        if len(body) > 1: add(group, f"T{t} bundle", tube(body), "bundle_active" if active else "bundle")
        add(group, f"T{t} spine, 0.032 in wire ({w['spine']:.0f} mm)", tube(sp), "spine")

    top = doc.addObject("App::DocumentObjectGroup", "Group"); top.Label = "Dock-held swing arms (#312, study)"
    g = doc.addObject("App::DocumentObjectGroup", "Group"); g.Label = "All docked"; top.addObject(g)
    for t, tool in sorted(d.items(), key=lambda kv: int(kv[0])):
        pose(g, t, tool, tool["parked"], False)
    n = 0
    for t, name in SHOW.items():
        tool = d[t]; walk = [w for w in tool["walk"] if w]
        lock = lambda w: w["X"][-3:]
        picks = {"left": min(walk, key=lambda w: lock(w)[0]), "right": max(walk, key=lambda w: lock(w)[0]),
                 "front": min(walk, key=lambda w: lock(w)[1])}
        for where, w in picks.items():
            x, y, _ = lock(w)
            g = doc.addObject("App::DocumentObjectGroup", "Group")
            g.Label = f"{name} active, head {where} (lock X {x:.0f} Y {y:.0f}; bend R {w['lock']:.0f})"
            top.addObject(g); pose(g, t, tool, w, True); n += 1
    doc.recompute()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.saveAs(OUT)
    log(f"dock-arm-fcv: OK {OUT} (5 docked + {n} active poses, {os.path.getsize(OUT) / 2 ** 20:.1f} MB"
        + ("" if FreeCAD.GuiUp else ", headless: no colours") + ")")


try: main()                                        # no __name__ guard: freecadcmd runs a script under another name
except SystemExit as e: log(e)
except Exception: log("FAILED\n" + traceback.format_exc())
finally:
    sys.stdout.flush(); os._exit(0)
