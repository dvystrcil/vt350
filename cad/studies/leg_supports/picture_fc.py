# The pictures of the leg study, after leg_supports_fc.py and slice.py. In a FreeCAD window (xvfb is enough): OUT=<dir> FreeCAD $PWD/cad/studies/leg_supports/picture_fc.py
# Writes OUT/pic-<way>-<place>.png. Orca's support is drawn from its own g-code, line by line.
import json, os, traceback
import FreeCAD as App, FreeCADGui as Gui, Part
from pivy import coin  # noqa: F401  (the camera needs it)
from PySide import QtCore, QtWidgets
OUT = os.environ["OUT"]; V = App.Vector; LEG, SUP = (0.80, 0.80, 0.78), (0.20, 0.65, 0.25)


def go():
    App.ParamGet("User parameter:BaseApp/Preferences/View").SetBool("ShowNaviCube", False)
    d = App.newDocument("pic"); v = Gui.activeDocument().activeView(); v.setAxisCross(False); v.setCornerCrossVisible(False); v.setCameraType("Orthographic")
    def add(n, col):
        s = Part.Shape(); s.read(os.path.join(OUT, n + ".brep")); o = d.addObject("Part::Feature", n); o.Shape = s; o.ViewObject.ShapeColor = col; o.ViewObject.LineWidth = 1.5; o.ViewObject.Deviation = 0.05; return o
    o = {n: add(n, c) for n, c in (("drawn", LEG), ("slopes", LEG), ("supports", SUP))}
    base = o["drawn"].Shape; new = o["slopes"].Shape.cut(base); w = d.addObject("Part::Feature", "wedges"); w.Shape = Part.makeCompound([q for q in new.Solids if q.Volume > 5]); w.ViewObject.ShapeColor = (0.95, 0.55, 0.10); o["wedges"] = w
    bed = d.addObject("Part::Feature", "bed"); bed.Shape = Part.makeBox(234, 60, 0.4, V(-117, -30, -0.45)); bed.ViewObject.ShapeColor = (0.32, 0.36, 0.42); bed.ViewObject.DisplayMode = "Shaded"
    q = json.load(open(os.path.join(OUT, "orca-support.json"))); w = d.addObject("Part::Feature", "orca"); w.Shape = Part.makeCompound([Part.makeLine(V(*a), V(*b)) for a, b in q if V(*a).distanceToPoint(V(*b)) > 0.05]); w.ViewObject.LineColor = SUP; w.ViewObject.LineWidth = 3; w.ViewObject.PointSize = 1; w.ViewObject.PointColor = SUP; o["orca"] = w
    for way, shown in (("none", ["drawn"]), ("orca", ["drawn", "orca"]), ("ours", ["drawn", "supports"]), ("slopes", ["drawn", "wedges"])):
        for n, x in o.items(): x.ViewObject.Visibility = n in shown
        for place, eye, at, high in (("foot", V(-1, -1.1, 0.30), V(-98, 0, 11), 34), ("tongue", V(1, -1.0, 0.30), V(102.5, 0, 6), 17), ("all", V(0.15, -1, 0.30), V(0, 0, 25), 118)):
            v.setViewDirection(tuple(eye * -1)); cam = v.getCameraNode(); r = App.Rotation(V(1, 0, 0), V(0, 0, 1), V(*eye).normalize(), "ZYX"); z = V(*eye).normalize(); x = V(0, 0, 1).cross(z).normalize(); y = z.cross(x); mt = App.Matrix(x.x, y.x, z.x, 0, x.y, y.y, z.y, 0, x.z, y.z, z.z, 0, 0, 0, 0, 1); cam.orientation = App.Placement(mt).Rotation.Q
            cam.position = tuple(V(*at) + z * 300); cam.nearDistance = 1; cam.farDistance = 900; cam.height = high; Gui.updateGui()
            for _ in range(8): QtWidgets.QApplication.processEvents(); QtCore.QThread.msleep(10)
            v.saveImage(os.path.join(OUT, f"pic-{way}-{place}.png"), *((1100, 420) if place == "all" else (560, 470)), "White")


try: go(); open(os.path.join(OUT, "pic.txt"), "w").write("OK")
except Exception: open(os.path.join(OUT, "pic.txt"), "w").write(traceback.format_exc())
os._exit(0)
