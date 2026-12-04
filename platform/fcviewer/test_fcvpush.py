#!/usr/bin/env python3
"""Tests for fcvpush.py (vt350#383) against a small stand-in fc-viewer server. Plain python 3:
python3 platform/fcviewer/test_fcvpush.py"""
import http.server, io, json, os, sys, tempfile, threading, unittest, urllib.parse
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fcvpush


class Stub(http.server.BaseHTTPRequestHandler):
    """fc-viewer's push: every new body is the next revision; a body equal to the latest stores nothing."""
    store = {}

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        name = urllib.parse.unquote(u.path.split("/api/models/", 1)[1])
        q = urllib.parse.parse_qs(u.query)
        body = self.rfile.read(int(self.headers["Content-Length"]))
        revs = self.store.setdefault(name, [])
        if revs and revs[-1]["body"] == body:
            out, code = dict(revs[-1]["meta"], unchanged=True), 200
        else:
            meta = {"rev": len(revs) + 1, "filename": q["filename"][0], "message": q.get("message", [""])[0]}
            revs.append({"body": body, "meta": meta}); out, code = meta, 201
        data = json.dumps(out).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def log_message(self, *a): pass


class FcvPush(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        Stub.store.clear()
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def file(self, name, data):
        p = os.path.join(self.tmp.name, name)
        open(p, "wb").write(data)
        return p

    def test_revisions_count_up_and_a_repeat_stores_nothing(self):
        a, b = self.file("a.FCStd", b"one"), self.file("b.FCStd", b"two")
        self.assertEqual(fcvpush.push(self.url, "end brackets", a, "first")["rev"], 1)
        self.assertEqual(fcvpush.push(self.url, "end brackets", b, "second")["rev"], 2)
        r = fcvpush.push(self.url, "end brackets", b, "again")
        self.assertEqual((r["rev"], r.get("unchanged")), (2, True))
        self.assertEqual(Stub.store["end brackets"][0]["meta"]["message"], "first")

    def test_links(self):
        self.assertEqual(fcvpush.link("http://h", "end brackets", 3), "http://h/#/m/end%20brackets/3")
        self.assertEqual(fcvpush.link("http://h", "x", 3, 2), "http://h/#/m/x/2..3?overlay")
        self.assertEqual(fcvpush.link("http://h", "x", 3, 1, "side"), "http://h/#/m/x/1..3?side")

    def test_cli_prints_the_revision_and_the_compare(self):
        a, b = self.file("a.step", b"one"), self.file("b.step", b"two")
        env = dict(os.environ, FC_VIEWER_URL=self.url)
        out = io.StringIO()
        old = os.environ.copy()
        try:
            os.environ.clear(); os.environ.update(env)
            with redirect_stdout(out):
                fcvpush.main(["docks", a, "-m", "r1"])
                fcvpush.main(["docks", b, "-m", "r2"])
                fcvpush.main(["docks", "--link", "1..2", "--side"])
        finally:
            os.environ.clear(); os.environ.update(old)
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[0], f"fcvpush: OK docks r1: {self.url}/#/m/docks/1")
        self.assertEqual(lines[1], f"fcvpush: OK docks r2: {self.url}/#/m/docks/2")
        self.assertEqual(lines[2], f"fcvpush: compare r1 -> r2: {self.url}/#/m/docks/1..2?overlay")
        self.assertEqual(lines[3], f"{self.url}/#/m/docks/1..2?side")

    def test_server_comes_from_env_then_values_file_then_default(self):
        vals = self.file("values.json", json.dumps({"platform": {"fc_viewer_url": "http://values:1/"}}).encode())
        self.assertEqual(fcvpush.server({"FC_VIEWER_URL": "http://env:2/"}), "http://env:2")
        self.assertEqual(fcvpush.server({"GPU_BATCH_VALUES": vals}), "http://values:1")
        self.assertEqual(fcvpush.server({}), fcvpush.DEFAULT_URL)

    def test_several_files_go_up_as_one_bundle(self):
        import zipfile
        a, b = self.file("lite-88.FCStd", b"frame"), self.file("ebox-6.FCStd", b"box")
        r = fcvpush.push_files(self.url, "printer", [a, b], "lite-88 + e-box")
        self.assertEqual((r["rev"], r["filename"]), (1, "printer.zip"))
        z = zipfile.ZipFile(io.BytesIO(Stub.store["printer"][0]["body"]))
        self.assertEqual(z.namelist(), ["lite-88.FCStd", "ebox-6.FCStd"])   # top level, in order, no bundle.json
        self.assertEqual({i.compress_type for i in z.infolist()}, {zipfile.ZIP_STORED})   # .FCStd is a zip already
        self.assertEqual(z.read("ebox-6.FCStd"), b"box")
        r = fcvpush.push_files(self.url, "printer", [a, b], "again")
        self.assertEqual((r["rev"], r.get("unchanged")), (1, True))   # the same files make the same zip

    def test_one_file_goes_up_as_it_is(self):
        a = self.file("a.FCStd", b"one")
        self.assertEqual(fcvpush.push_files(self.url, "x", [a], "m")["filename"], "a.FCStd")
        self.assertEqual(Stub.store["x"][0]["body"], b"one")

    def test_a_bundle_refuses_two_files_of_one_name(self):
        os.makedirs(os.path.join(self.tmp.name, "d"))
        a, b = self.file("a.FCStd", b"one"), self.file(os.path.join("d", "a.FCStd"), b"two")
        with self.assertRaises(SystemExit):
            fcvpush.push_files(self.url, "x", [a, b], "m")
        self.assertNotIn("x", Stub.store)

    def test_the_printers_selection_files_load(self):
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "viewer"))
        import rules
        d = os.path.join(os.path.dirname(os.path.dirname(HERE)), "cad", "viewer", "fcv")
        files = sorted(f for f in os.listdir(d) if f.endswith(".json"))
        self.assertTrue(files)
        for f in files:
            data = json.load(open(os.path.join(d, f)))
            if "subset" in data: continue      # an assembly copied with no FreeCAD: test_fcv_subset.py checks it
            rules.Selection(data)
            self.assertTrue(data.get("include"), f)
            if "clip" in data:
                x0, x1, y0, y1, z0, z1 = data["clip"]
                self.assertTrue(x0 < x1 and y0 < y1 and z0 < z1, f)


if __name__ == "__main__":
    unittest.main(verbosity=1)
