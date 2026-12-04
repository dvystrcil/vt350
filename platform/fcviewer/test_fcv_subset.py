#!/usr/bin/env python3
"""Tests for fcv_subset.py (vt350#383 AC3): copy one assembly out of an .FCStd for fc-viewer, with no FreeCAD.
Plain python 3: python3 platform/fcviewer/test_fcv_subset.py"""
import io, os, sys, tempfile, unittest, zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fcv_subset

OBJS = [  # (type, name, label, group, linked, shape file)
    ("App::Part", "Printer", "Printer", ["Frame", "Toolhead", "Toolhead001", "Other"], None, None),
    ("App::Part", "Frame", "Frame", ["Bar", "Rail"], None, None),
    ("Part::Feature", "Bar", "Dock bar", [], None, "Bar.Shape.brp"),
    ("Part::Feature", "Rail", "Y rail", [], None, "Rail.Shape.brp"),
    ("App::Part", "Toolhead", "Left Toolhead", ["Fan", "Body"], None, None),
    ("Part::Feature", "Fan", "Blower", [], None, "Fan.Shape.brp"),
    ("PartDesign::Body", "Body", "Duct", ["Pad"], None, "Body.Shape.brp"),
    ("PartDesign::Pad", "Pad", "Pad", [], None, "Pad.Shape.brp"),
    ("App::Link", "Toolhead001", "Toolhead slot 2", [], "Toolhead", None),
    ("Part::Feature", "Other", "Door", [], None, "Other.Shape.brp"),
]


def make_fcstd(path):
    objects = "".join(f'<Object type="{t}" name="{n}" id="{i}"/>' for i, (t, n, *_ ) in enumerate(OBJS))
    data = []
    for t, n, label, group, linked, shape in OBJS:
        props = [f'<Property name="Label" type="App::PropertyString"><String value="{label}"/></Property>',
                 '<Property name="Placement" type="App::PropertyPlacement"><PropertyPlacement Px="1" Py="0" Pz="0" Q0="0" Q1="0" Q2="0" Q3="1"/></Property>']
        if group:
            props.append('<Property name="Group" type="App::PropertyLinkList"><LinkList count="%d">%s</LinkList></Property>'
                         % (len(group), "".join(f'<Link value="{g}"/>' for g in group)))
        if linked:
            props.append(f'<Property name="LinkedObject" type="App::PropertyXLink"><XLink file="" stamp="" name="{linked}"/></Property>')
        if shape:
            props.append(f'<Property name="Shape" type="Part::PropertyPartShape"><Part file="{shape}"/></Property>')
        data.append(f'<Object name="{n}"><Properties Count="{len(props)}">{"".join(props)}</Properties></Object>')
    doc = (f'<?xml version="1.0" encoding="utf-8"?><Document SchemaVersion="4"><Objects Count="{len(OBJS)}">{objects}</Objects>'
           f'<ObjectData Count="{len(OBJS)}">{"".join(data)}</ObjectData></Document>')
    vps = "".join(f'<ViewProvider name="{n}"><Properties Count="1"><Property name="ShapeAppearance" type="App::PropertyMaterialList">'
                  f'<MaterialList file="SA_{n}"/></Property></Properties></ViewProvider>' for _, n, *_ in OBJS)
    gui = f'<?xml version="1.0" encoding="utf-8"?><Document SchemaVersion="1"><ViewProviderData Count="{len(OBJS)}">{vps}</ViewProviderData></Document>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Document.xml", doc); z.writestr("GuiDocument.xml", gui); z.writestr("thumbnails/Thumbnail.png", b"png")
        for _, n, *_, shape in OBJS:
            if shape: z.writestr(shape, f"brep {n}")
            z.writestr(f"SA_{n}", f"colour {n}")


class Subset(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "model.FCStd"); make_fcstd(self.src)
        self.out = os.path.join(self.tmp.name, "out.FCStd")

    def tearDown(self):
        self.tmp.cleanup()

    def read(self):
        z = zipfile.ZipFile(self.out)
        doc = ET.fromstring(z.read("Document.xml"))
        names = [o.get("name") for o in doc.find("Objects")]
        groups = {o.get("name"): [l.get("value") for l in o.iter("Link")]
                  for o in doc.find("ObjectData") if o.find(".//Property[@name='Group']") is not None}
        return z, doc, names, groups

    def test_keeps_the_assembly_its_parents_and_link_targets_only(self):
        r = fcv_subset.subset(self.src, ["Dock bar", "Toolhead slot"], [], self.out)
        z, doc, names, groups = self.read()
        # Dock bar + its parent chain; the slot-2 link + its target's tree (the Left Toolhead) + the Printer above
        self.assertEqual(sorted(names), sorted(["Printer", "Frame", "Bar", "Toolhead001", "Toolhead", "Fan", "Body", "Pad"]))
        self.assertEqual(groups["Printer"], ["Frame", "Toolhead", "Toolhead001"])   # Door left out
        self.assertEqual(groups["Frame"], ["Bar"])                                   # Y rail left out
        self.assertEqual(doc.find("Objects").get("Count"), "8")
        self.assertEqual(doc.find("ObjectData").get("Count"), "8")
        self.assertEqual(r["selected"], 2)

    def test_brings_only_the_kept_objects_files_and_colours(self):
        fcv_subset.subset(self.src, ["Left Toolhead"], [], self.out)
        z, doc, names, groups = self.read()
        files = set(z.namelist())
        self.assertIn("Fan.Shape.brp", files); self.assertIn("SA_Fan", files); self.assertIn("Body.Shape.brp", files)
        self.assertNotIn("Other.Shape.brp", files); self.assertNotIn("SA_Other", files); self.assertNotIn("Rail.Shape.brp", files)
        gui = ET.fromstring(z.read("GuiDocument.xml"))
        vps = [v.get("name") for v in gui.iter("ViewProvider")]
        self.assertEqual(sorted(vps), sorted(names))
        self.assertEqual(gui.find("ViewProviderData").get("Count"), str(len(names)))

    def test_exclude_wins_and_nothing_selected_fails(self):
        fcv_subset.subset(self.src, ["Left Toolhead"], ["Blower"], self.out)
        self.assertNotIn("Fan", self.read()[2])
        with self.assertRaises(SystemExit):
            fcv_subset.subset(self.src, ["No such label"], [], self.out)

    def test_the_same_cut_twice_is_the_same_bytes(self):
        # so fc-viewer sees an unchanged assembly as unchanged (same hash), not as a new revision
        import time
        fcv_subset.subset(self.src, ["Left Toolhead"], [], self.out); a = open(self.out, "rb").read()
        time.sleep(2.1)                                  # the zip clock counts in 2 s steps
        fcv_subset.subset(self.src, ["Left Toolhead"], [], self.out)
        self.assertEqual(open(self.out, "rb").read(), a)

    def test_file_names_carry_no_model_number(self):
        # a bundle's file names are in its bytes: an e-box unchanged from lite-88 to lite-89 must not look changed
        import contextlib, io, json
        subj = os.path.join(self.tmp.name, "s.json")
        json.dump({"subset": [{"source": "model", "include": ["Dock bar"]}]}, open(subj, "w"))
        outs = []
        for n in (88, 89):
            m = os.path.join(self.tmp.name, f"vt350-lite-{n}.FCStd"); make_fcstd(m)
            d = os.path.join(self.tmp.name, f"out{n}"); buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                fcv_subset.main([subj, m, "--out-dir", d, "--name", "s"])
            outs.append(buf.getvalue().strip())
        self.assertEqual([os.path.basename(o) for o in outs], ["s-1-model.FCStd"] * 2)
        self.assertEqual(open(outs[0], "rb").read(), open(outs[1], "rb").read())

    def test_whole_copies_the_file_as_it_is(self):
        r = fcv_subset.subset(self.src, None, [], self.out)
        self.assertEqual(open(self.out, "rb").read(), open(self.src, "rb").read())
        self.assertEqual(r["selected"], "all")

    def test_the_printers_assembly_subjects_load(self):
        import json
        d = os.path.join(os.path.dirname(os.path.dirname(HERE)), "cad", "viewer", "fcv")
        subs = [f for f in sorted(os.listdir(d)) if f.endswith(".json") and "subset" in json.load(open(os.path.join(d, f)))]
        self.assertTrue(subs)
        for f in subs:
            for part in fcv_subset.load_subject(os.path.join(d, f)):
                self.assertTrue(part["source"]); self.assertTrue(part.get("whole") or part["include"], f)


if __name__ == "__main__":
    unittest.main()
