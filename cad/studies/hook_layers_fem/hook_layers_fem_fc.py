# Which way up should the wall hook print? Two pictures of one FEM result (vt350#448): how hard a bag on the arm pulls the
# LAYERS apart, printed standing and printed on its side. A study: it changes nothing, and no button uses it.
#
# Everything is FreeCAD's own FEM workbench: its gmsh mesh, its CalculiX solver, its result object, its mesh colours. The orange
# lines are Print Preflight's layers. ONE solve serves both pictures: the part and its load are the same, and only the direction
# across the layers changes. The stress ACROSS the layers is n . S . n, with n the way up; only pulling (above 0) splits layers.
#
# First a bar with a known answer goes through the same code: pulled along its length, force / area across the layers when it was
# printed standing, about nothing when it was printed lying. If that is wrong, there are no pictures.
#
# It compares two directions. It can't say that the hook holds: that needs the measured layer strength of your filament.
#
#   OUT=<dir> FREECAD_USER_HOME=<an empty folder: it sets a white background> xvfb-run -a -s "-screen 0 1920x1080x24" $APP $PWD/cad/studies/hook_layers_fem/hook_layers_fem_fc.py     # needs the window
# Out: hook_layers_fem.png, hook_layers_fem.txt (last line "hook_layers_fem: OK" or "FAILED"). About a minute.
import math, os, shutil, sys, tempfile, time, traceback

import FreeCAD as App, FreeCADGui as Gui, Part
from PySide import QtCore, QtGui, QtWidgets as W

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../../platform/freecad"))
import preflight
OUT = os.environ["OUT"]; V = App.Vector; LOG = open(os.path.join(OUT, "hook_layers_fem.txt"), "w")
BAG = 50.0                       # N, a bag of about 5 kg. Everything scales with it, so it doesn't change the comparison
WAYS = (("Printed standing", (0, 0, 1)), ("Printed on its side", (1, 0, 0)))
SIZE = (900, 800)
TMP = tempfile.mkdtemp(dir=OUT)


def say(*a): LOG.write(" ".join(map(str, a)) + "\n"); LOG.flush()


def solve(name, shape, held, pulled, force, size):
    """FreeCAD's FEM: (the mesh object, {node: (sxx, syy, szz, sxy, sxz, syz)} in MPa). held, pulled: tests that pick faces"""
    import ObjectsFem
    from femmesh.gmshtools import GmshTools
    from femtools import ccxtools
    t = time.time(); doc = App.newDocument(name); part = doc.addObject("Part::Feature", "Part"); part.Shape = shape; pick = lambda f: [(part, f"Face{i}") for i, q in enumerate(shape.Faces, 1) if f(q)]
    an = ObjectsFem.makeAnalysis(doc, "Analysis"); solver = ObjectsFem.makeSolverCalculiXCcxTools(doc); an.addObject(solver)
    mat = ObjectsFem.makeMaterialSolid(doc); mat.Material = dict(Name="Plastic", YoungsModulus="2500 MPa", PoissonRatio="0.35"); an.addObject(mat)      # solid plastic; the stress hardly depends on these
    fix = ObjectsFem.makeConstraintFixed(doc); fix.References = pick(held); an.addObject(fix)
    pull = ObjectsFem.makeConstraintForce(doc); pull.References = pick(pulled); pull.Force = f"{force.Length} N"; an.addObject(pull)
    way = doc.addObject("Part::Line", "Way"); way.X2, way.Y2, way.Z2 = force; doc.recompute(); pull.Direction = (way, ["Edge1"]); pull.Reversed = False; doc.recompute()
    if pull.DirectionVector.dot(force) < 0: pull.Reversed = True
    mesh = ObjectsFem.makeMeshGmsh(doc); mesh.Shape = part; mesh.CharacteristicLengthMax = f"{size} mm"; mesh.ElementOrder = "2nd"; an.addObject(mesh); doc.recompute()
    err = GmshTools(mesh).create_mesh()
    if err or not mesh.FemMesh.NodeCount: raise RuntimeError(f"{name}: the mesh failed: {err}")
    fea = ccxtools.FemToolsCcx(an, solver); fea.update_objects(); fea.setup_working_dir(TMP); fea.setup_ccx(); no = fea.check_prerequisites()
    if no: raise RuntimeError(f"{name}: {no}")
    fea.write_inp_file(); fea.ccx_run(); fea.load_results()
    r = next(o for o in doc.Objects if o.isDerivedFrom("Fem::FemResultObject")); S = dict(zip(r.NodeNumbers, zip(r.NodeStressXX, r.NodeStressYY, r.NodeStressZZ, r.NodeStressXY, r.NodeStressXZ, r.NodeStressYZ)))
    say(f"{name}: held {len(fix.References[0][1])} faces, pulled {len(pull.References[0][1])} by {tuple(round(c * force.Length, 1) for c in pull.DirectionVector)} N; {mesh.FemMesh.NodeCount} nodes, {mesh.FemMesh.VolumeCount} tetrahedra, volume {mesh.FemMesh.Volume.Value:.0f} of {shape.Volume:.0f} mm3, {time.time() - t:.0f} s")
    return mesh, S


def across(s, n): x, y, z = n; return s[0] * x * x + s[1] * y * y + s[2] * z * z + 2 * (s[3] * x * y + s[4] * x * z + s[5] * y * z)


def bar():
    """10 x 10 x 60 mm, pulled along its length with 100 N: 1 MPa across the layers when printed standing, 0 when printed lying"""
    end = lambda z: lambda f: abs(f.CenterOfMass.z - z) < 1e-6
    mesh, S = solve("bar", Part.makeBox(10, 10, 60), end(0), end(60), V(0, 0, 100), 3); P = mesh.FemMesh.Nodes; mid = [s for n, s in S.items() if 20 < P[n].z < 40]
    got = [sum(across(s, up) for s in mid) / len(mid) for up in ((0, 0, 1), (1, 0, 0))]; ok = abs(got[0] - 1) < 0.02 and abs(got[1]) < 0.02
    say(f"known answer: standing {got[0]:.3f} MPa (must be 1), lying {got[1]:.3f} MPa (must be 0), over {len(mid)} nodes in the middle: {'OK' if ok else 'WRONG'}"); App.closeDocument("bar")
    if not ok: raise RuntimeError("the bar with a known answer is wrong")


def colour(k):
    """0 calm grey-blue, over yellow, to 1 dark red"""
    C = ((0.80, 0.85, 0.90), (1.0, 0.92, 0.45), (0.96, 0.50, 0.20), (0.70, 0.05, 0.10)); k = min(max(k, 0.0), 1.0) * 3; i = min(int(k), 2); return tuple(a + (b - a) * (k - i) for a, b in zip(C[i], C[i + 1]))


def spin(n=30):
    for _ in range(n): W.QApplication.processEvents(); time.sleep(0.01)


def main():
    from pivy import coin
    from print_preflight.chain import orient
    bar()
    src = App.openDocument(os.path.join(preflight.HOME, "example/wall-hook.FCStd")); sh = src.getObject("Hook").Shape.copy(); thick, reach = (src.getObject("Params").get(k) for k in ("THICK", "REACH")); App.closeDocument(src.Name)
    up = lambda f, z: f.Surface.TypeId == "Part::GeomPlane" and f.normalAt(0, 0).z > 0.999 and abs(f.CenterOfMass.z - z) < 1e-6
    bore = lambda f: f.Surface.TypeId == "Part::GeomCylinder" and abs(abs(f.Surface.Axis.y) - 1) < 1e-6
    mesh, S = solve("hook", sh, bore, lambda f: up(f, thick), V(0, 0, -BAG), 1.5); P = mesh.FemMesh.Nodes
    axes = [f.Surface.Center for f in sh.Faces if bore(f)]; free = [n for n in S if all(math.hypot(P[n].x - c.x, P[n].z - c.z) > 5 for c in axes)]      # held stiffly at the holes: the peak there comes from that, not from the bag
    got = {name: {n: max(0.0, across(s, d)) for n, s in S.items()} for name, d in WAYS}; peak = {name: max((v[n], n) for n in free) for name, v in got.items()}; top = max(p for p, _ in peak.values())
    for name, (p, n) in peak.items(): say(f"{name}: hardest pull across the layers, away from the holes: {p:.2f} MPa at {tuple(round(c, 1) for c in P[n])}")
    a, b = (peak[name][0] for name, _ in WAYS); say(f"standing / on its side: {a / b:.1f}")
    doc = mesh.Document; view = Gui.getDocument(doc.Name).ActiveView; view.setCameraType("Orthographic"); view.setAxisCross(False)
    for o in doc.Objects: o.ViewObject.Visibility = o is mesh
    m = mesh.ViewObject; m.DisplayMode = "Faces"; m.BackfaceCulling = True; m.ColorMode = "ByNode"; tris = orient.triangles(sh); shots = []; z = V(1.0, 1.15, 0.75).normalize(); x = V(0, 0, 1).cross(z).normalize()
    for name, d in WAYS:
        m.NodeColor = {n: colour(v / top) for n, v in got[name].items()}; spin()
        h = [sum(p[i] * d[i] for i in range(3)) for t in tris for p in t]; lo, hi = min(h), max(h); n = round((hi - lo) / 2); pts = [p for i in range(n) for seg in orient.outline(tris, d, lo + (hi - lo) * (i + 0.5) / n) for p in seg]
        shots.append((name, picture(coin, view, m.RootNode, [tuple(p[i] + 0.15 * z[i] for i in range(3)) for p in pts], App.Rotation(x, z.cross(x), z).Q), peak[name][0]))      # the lines a little towards the eye, or the surface hides them
    page(shots)


def picture(coin, view, part, pts, turn):
    """the coloured mesh with its layer lines, from the window: the view's saveImage leaves out what a script adds"""
    lamp = coin.SoDirectionalLight(); lamp.direction.setValue(-0.15, -1, -0.25); lamp.intensity.setValue(0.55); part.insertChild(lamp, 0)      # the front would be dark
    lines = coin.SoSeparator(); light = coin.SoLightModel(); light.model = coin.SoLightModel.BASE_COLOR; c = coin.SoBaseColor(); c.rgb.setValue(0.93, 0.42, 0.0); w = coin.SoDrawStyle(); w.lineWidth = 2
    q = coin.SoCoordinate3(); q.point.setValues(0, len(pts), pts); l = coin.SoLineSet(); l.numVertices.setValues(0, len(pts) // 2, [2] * (len(pts) // 2))
    for k in (light, c, w, q, l): lines.addChild(k)
    cam = view.getCameraNode(); cam.orientation.setValue(*turn); spin(); view.fitAll(); spin(); cam.height = cam.height.getValue() * 1.12; view.getSceneGraph().addChild(lines); spin()
    img = view.graphicsView().grab().toImage(); view.getSceneGraph().removeChild(lines); part.removeChild(lamp); return img.copy((img.width() - SIZE[0]) // 2, (img.height() - SIZE[1]) // 2, *SIZE)


def page(shots):
    """both pictures side by side, with one colour scale and the words"""
    w, h = SIZE; img = QtGui.QImage(2 * w, h + 400, QtGui.QImage.Format_RGB32); img.fill(QtGui.QColor("white")); p = QtGui.QPainter(img); p.setRenderHint(QtGui.QPainter.Antialiasing)
    def text(x, y, wide, size, words, bold=False, align=QtCore.Qt.AlignHCenter): f = QtGui.QFont("Noto Sans"); f.setPixelSize(size); f.setBold(bold); p.setFont(f); p.setPen(QtGui.QColor("#222")); p.drawText(QtCore.QRect(x, y, wide, 200), align | QtCore.Qt.TextWordWrap, words)
    text(0, 18, 2 * w, 40, "The same hook, the same bag: how hard are the layers pulled apart?", True)
    for i, ((name, q, most), words) in enumerate(zip(shots, ("The bag pulls the layers apart where it is red.", "Here the bag pulls along the layers, not across them."))):
        p.drawImage(i * w, 150, q); text(i * w, 88, w, 34, name, True); text(i * w, h + 160, w, 34, f"at most {most:.1f} N on each mm\u00b2", True); text(i * w + 40, h + 206, w - 80, 26, words)
    x0, y0, long = w - 330, h + 262, 660
    for i in range(long): p.fillRect(x0 + i, y0, 1, 24, QtGui.QColor.fromRgbF(*colour(i / long)))
    text(x0 - 320, y0 - 6, 300, 27, "not at all", align=QtCore.Qt.AlignRight); text(x0 + long + 20, y0 - 6, 300, 27, "hardest", align=QtCore.Qt.AlignLeft)
    text(40, y0 + 42, 2 * w - 80, 24, f"Orange lines: the layers, drawn 2 mm apart. The bag weighs {BAG / 9.81:.0f} kg. This compares two ways up. It doesn't predict when the hook breaks. The colour right at the lower screw hole comes from how the calculation holds the hook there, so the numbers leave the holes out.")
    p.end(); img.save(os.path.join(OUT, "hook_layers_fem.png"))


def go():
    ok = False; look = App.ParamGet("User parameter:BaseApp/Preferences/View"); look.SetBool("ShowNaviCube", False); look.SetBool("CornerCoordSystem", False); look.SetBool("Simple", True); look.SetBool("Gradient", False); look.SetUnsigned("BackgroundColor", 0xFFFFFFFF)
    mw = Gui.getMainWindow(); mw.move(0, 0); mw.resize(1920, 1080); spin()
    try: main(); ok = True
    except Exception: say(traceback.format_exc())
    shutil.rmtree(TMP, ignore_errors=True)
    say("hook_layers_fem:", "OK" if ok else "FAILED"); LOG.close(); os._exit(0 if ok else 1)


QtCore.QTimer.singleShot(2000, go)
