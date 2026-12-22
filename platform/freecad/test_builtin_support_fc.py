# SPDX-License-Identifier: GPL-3.0-or-later
# builtin_support: a U of fins, a cube and a tube under a part made for the test, and the faults check() has to catch.
#   VT350_REPO=$PWD $APP freecadcmd $PWD/platform/freecad/test_builtin_support_fc.py     (log: $BS_TEST_LOG, default /tmp/test_builtin_support.log)
import FreeCAD, Part, json, os, sys, tempfile, traceback
R = os.environ.get("VT350_REPO") or os.getcwd(); sys.path.insert(0, os.path.join(R, "platform/freecad"))
import builtin_support as bs, paramdoc as pd
V = FreeCAD.Vector; LOG = open(os.environ.get("BS_TEST_LOG", "/tmp/test_builtin_support.log"), "w"); bad = 0
def ok(c, m):
    global bad; bad += not c; LOG.write(("ok   " if c else "FAIL ") + m + "\n")
def part():
    """a block on the bed; an arm out of its side 6.03 up; a hole from the bed with a floor 8.1 up, a smaller one through it"""
    p = Part.makeBox(30, 20, 14).fuse(Part.makeBox(30, 12, 4, V(0, -12, 6.03)))
    return p.cut(Part.makeCylinder(4, 8.1, V(15, 10, 0))).cut(Part.makeCylinder(1.5, 20, V(15, 10, 0))).removeSplitter()
def build(prof, **k):
    doc = FreeCAD.newDocument("t"); P = pd.params(doc, {"ARM_Z": 6.03, "HOLE_Z": 8.1, **bs.rows(prof)})
    s = [bs.support(doc, P, "Arm", "fins", k.get("ax", 6.0), k.get("ay", -9.0), P.ARM_Z, w=4.0, d=3.4), bs.support(doc, P, "Toe", "cube", 22.0, -9.0, P.ARM_Z, w=3.0, d=3.0),
         bs.support(doc, P, "Hole", "tube", 15.0, 10.0, P.HOLE_Z, w=k.get("tw", 6.0))]
    doc.recompute(); return doc, P, s
OUT = [(0, -1, 0), (0, -1, 0), (0, 0, -1)]
try:
    prof = bs.profile(os.path.join(R, "cad/data/print-profile.json")); pt = part(); chk = lambda s, q=prof, o=OUT: bs.check(pt, [x.Shape for x in s], q, o, ["Arm", "Toe", "Hole"])
    ok(prof["fin"] == 0.8 and abs(bs.lines(4, prof) - 1.61) < 0.005 and abs(bs.lines(6, prof) - 2.43) < 0.006, f"fin {prof['fin']}, 4 lines {bs.lines(4, prof):.3f}, 6 lines {bs.lines(6, prof):.3f}")
    doc, P, s = build(prof); b = chk(s); ok(not b, f"fins, cube and tube under the part are right {b}")
    sk = [o for o in doc.Objects if o.isDerivedFrom("Sketcher::SketchObject")]; ok(len(sk) == 8 and all(o.FullyConstrained for o in sk), f"{len(sk)} sketches, fully constrained")
    ok([x["name"] for x in bs.boxes(s)] == ["Support_Arm", "Support_Toe", "Support_Hole"] and bs.boxes(s)[2]["max"][2] == 7.9, f"boxes: {bs.boxes(s)[2]}")
    P.set("HOLE_Z", 7.5); doc.recompute(); ok(abs(s[2].Shape.BoundBox.ZMax - 7.3) < 1e-6, "the tube follows the sheet")
    # faults
    for n, over, word in (("no gap", {"gap_layers": 0}, "0 empty layers"), ("two empty layers", {"gap_layers": 2}, "2 empty layers")):
        q = chk(build({**prof, **over})[2]); ok(len([x for x in q if word in x]) == 3, f"{n}: caught {q[:1]}")
    q = chk(build(prof, ay=-2.0)[2]); ok(any("at the side" in x and "Arm" in x for x in q), f"fins 0.3 mm from the wall: caught {q}")
    q = chk(build(prof, tw=7.6)[2]); ok(any("at the side" in x and "Hole" in x for x in q), f"a tube too wide for its hole: caught {q}")
    q = chk(s[:0] + build(prof)[2], o=[(0, 1, 0), (0, -1, 0), (1, 0, 0)]); ok(sum("can't come out" in x for x in q) == 2, f"no way out: caught {len(q)}")
    q = chk(build(prof, ay=-30.0)[2]); ok(any("nothing of the part" in x for x in q), "a support under nothing: caught")
    try: build(prof, tw=2.0); ok(False, "a 2 mm tube is refused")
    except ValueError as e: ok("1 mm between" in str(e), f"a 2 mm tube is refused: {e}")
except Exception: ok(False, traceback.format_exc())
LOG.write("test_builtin_support: " + ("OK" if not bad else f"FAILED {bad}") + "\n"); LOG.close(); os._exit(1 if bad else 0)
