"""fclens.py against a fake Lens backend (no network): python3 platform/fc-lens/test_fclens.py"""
import io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fclens


class FakeLens:
    """the few Lens endpoints fclens uses, recording each call"""
    def __init__(self): self.calls, self.versions = [], 0

    def __call__(self, req):
        m, path = req.get_method(), req.full_url.split("3030", 1)[1]
        body = req.data
        self.calls.append((m, path, req.headers.get("Authorization"), req.headers.get("Content-type"), body))
        if path == "/authentication": out = {"accessToken": "TOK"}
        elif path == "/upload": out = {"id": "x"}
        elif path == "/workspaces": out = {"data": [{"_id": "W", "name": "Default", "refName": "default", "open": False,
                                                     "rootDirectory": {"_id": "D", "name": "/"}}]}
        elif m == "POST" and path == "/file": self.versions = 1; out = {"_id": "F", "versions": ["v1"]}
        elif m == "PATCH" and path == "/file/F": self.versions += 1; out = {"_id": "F", "versions": ["v"] * self.versions}
        elif path.startswith("/models"): out = {"_id": "M", "isObjGenerated": True}
        else: raise AssertionError(f"unexpected {m} {path}")
        return io.BytesIO(json.dumps(out).encode())


class Tests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.addCleanup(self.d.cleanup)
        self.step = os.path.join(self.d.name, "a.step")
        with open(self.step, "wb") as f: f.write(b"ISO-10303-21;")

    def test_multipart(self):
        body, ct = fclens.multipart("file", "u.step", b"DATA", boundary="BND")
        self.assertEqual(ct, "multipart/form-data; boundary=BND")
        self.assertIn(b'name="file"; filename="u.step"', body)
        self.assertTrue(body.endswith(b"DATA\r\n--BND--\r\n"))

    def test_first_push_creates_then_next_is_a_revision(self):
        fake = FakeLens(); lens = fclens.Lens("http://h:3030", "e", "p", opener=fake)
        state = {}
        s = lens.push(state, "docks", self.step, "first")
        self.assertEqual(s, {"file": "F", "model": "M", "revisions": 1})
        posted = json.loads([c for c in fake.calls if c[:2] == ("POST", "/file")][0][4])
        self.assertTrue(posted["shouldCommitNewVersion"])
        self.assertEqual(posted["directory"], {"_id": "D", "name": "/"})
        self.assertTrue(posted["version"]["uniqueFileName"].endswith(".step"))
        self.assertEqual(posted["custFileName"], "docks.step")      # the set's name, not a.step
        s = lens.push(state, "docks", self.step, "second")
        self.assertEqual(s["revisions"], 2)
        self.assertIn(("PATCH", "/models/M"), [c[:2] for c in fake.calls])
        # every call after login carries the token; the upload is multipart
        self.assertTrue(all(c[2] == "TOK" for c in fake.calls[1:]))
        self.assertTrue([c for c in fake.calls if c[1] == "/upload"][0][3].startswith("multipart/form-data"))

    def test_cli_push_writes_state_and_list_reads_it(self):
        pw = os.path.join(self.d.name, "pw"); open(pw, "w").write("secret\n")
        st = os.path.join(self.d.name, "state.json")
        fake = FakeLens()
        orig = fclens.urllib.request.urlopen; fclens.urllib.request.urlopen = fake
        self.addCleanup(setattr, fclens.urllib.request, "urlopen", orig)
        args = ["--url", "http://h:3030", "--email", "e", "--password-file", pw, "--state", st]
        self.assertEqual(fclens.main(["push", "docks", self.step, "-m", "one"] + args), 0)
        self.assertEqual(json.load(open(st))["docks"]["model"], "M")
        login = json.loads(fake.calls[0][4]); self.assertEqual(login["password"], "secret")
        self.assertFalse(os.path.exists(st + ".new"))
        self.assertEqual(fclens.main(["list", "--state", st, "--url", "http://h:3030"]), 0)

    def test_lens_name(self):
        self.assertEqual(fclens.lens_name("docks-1-2", "/x/docks-1-2-lite87.STEP"), "docks-1-2.step")

    def test_web_url(self):
        self.assertEqual(fclens.web_url("http://localhost:3030/"), "http://localhost:3000")


if __name__ == "__main__":
    unittest.main()
