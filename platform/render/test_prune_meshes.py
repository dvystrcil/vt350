# Tests for prune_meshes.py (homelab#3258 AC3): the meshes of old runs go, everything else stays.
# Plain python, synthetic files:   python3 platform/render/test_prune_meshes.py      # "Ran N tests" + "OK"
import contextlib, io, json, os, shutil, sys, tempfile, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import prune_meshes

DAY = 86400


class Prune(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="prune-meshes-test-"); self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "renders"); os.makedirs(self.root); self.now = time.time()
        self.model = self.put(os.path.join(self.tmp, "m.FCStd"), b"model", 90)

    def put(self, p, data, days):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f: f.write(data)
        os.utime(p, (self.now - days * DAY,) * 2); return p

    def run_dir(self, name, days=20, sub="export", buckets=("a", "b"), done=True, scene=None, mesh_days=None):
        """One finished export of self.model in run `name`, `days` old, with a picture. Returns the export folder."""
        e = os.path.join(self.root, name, sub)
        for k in buckets: self.put(f"{e}/{k}.stl", (name + k).encode() * 50, days if mesh_days is None else mesh_days)
        s = dict({"model": "m.FCStd", "extra": [], "buckets": {k: {} for k in buckets}}, **(scene or {}))
        self.put(f"{e}/scene.json", json.dumps(s).encode(), days)
        log = f"[    1.0s] opened {self.model}\n" + ("[   80.0s] done: 2 buckets\n" if done else "")
        self.put(f"{e}/export.log", log.encode(), days)
        self.put(os.path.join(self.root, name, "out", "view.png"), b"png", days)
        return e

    def files(self): return sorted(os.path.relpath(os.path.join(d, f), self.root) for d, _, fs in os.walk(self.root) for f in fs)
    def meshes(self): return [f for f in self.files() if f.endswith(".stl")]

    def prune(self, *args, root=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = prune_meshes.main([root or self.root, *args])
        return rc, out.getvalue()

    # ---- what goes

    def test_look_only_by_default(self):
        self.run_dir("old"); before = self.files(); rc, out = self.prune()
        self.assertEqual((rc, self.files()), (0, before), out); self.assertIn("LOOK ONLY", out)
        self.assertRegex(out, r"COMPLETE runs=1 files=2 freed_bytes=400 ")

    def test_only_the_meshes_of_an_old_run_go(self):
        self.run_dir("old"); self.put(f"{self.root}/old/v.glb", b"glb", 20); rc, out = self.prune("--apply")
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.files(), ["old/export/export.log", "old/export/scene.json", "old/out/view.png", "old/v.glb"])
        self.assertRegex(out, r"COMPLETE runs=1 files=2 freed_bytes=400 ")

    def test_before_and_after_of_one_preview_both_go(self):
        self.run_dir("old", sub="before/export"); self.run_dir("old", sub="after/export")
        self.prune("--apply"); self.assertEqual(self.meshes(), [])

    # ---- age

    def test_a_run_younger_than_the_limit_stays(self):
        self.run_dir("young", days=13); self.prune("--apply"); self.assertEqual(len(self.meshes()), 2)

    def test_the_age_is_not_the_meshes_date(self):
        # link-duplicates gives a linked mesh the oldest date of its copies
        self.run_dir("young", days=3, mesh_days=60); self.prune("--apply"); self.assertEqual(len(self.meshes()), 2)
        self.run_dir("old", days=60, mesh_days=1); self.prune("--apply")
        self.assertEqual({m.split("/")[0] for m in self.meshes()}, {"young"})

    def test_the_time_in_the_name_counts_too(self):
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(self.now - 3 * DAY))
        self.run_dir("m-" + stamp, days=60); self.prune("--apply"); self.assertEqual(len(self.meshes()), 2)

    def test_one_fresh_file_anywhere_in_the_run_keeps_it(self):
        self.run_dir("old"); self.put(f"{self.root}/old/after/blender.out", b"x", 0)
        self.prune("--apply"); self.assertEqual(len(self.meshes()), 2)

    # ---- what is still needed

    def test_a_run_a_process_works_on_stays(self):
        self.run_dir("old")
        with mock.patch.object(prune_meshes, "command_lines", return_value=["blender -b -- /x/renders/old/export /tmp/o"]):
            self.prune("--apply")
        self.assertEqual(len(self.meshes()), 2)

    def test_a_process_on_a_run_with_a_longer_name_does_not_count(self):
        self.run_dir("old")
        with mock.patch.object(prune_meshes, "command_lines", return_value=["blender -- /x/renders/old-2/export", "gold older"]):
            self.prune("--apply")
        self.assertEqual(self.meshes(), [])

    def test_the_newest_run_of_a_page_stays(self):
        self.run_dir("m-1-pages", days=40); self.run_dir("m-2-pages", days=20); self.run_dir("m-2", days=20)
        for n, d in (("m-1-pages", 40), ("m-2-pages", 20)): os.utime(f"{self.root}/{n}", (self.now - d * DAY,) * 2)
        self.prune("--apply", "--keep-newest", "m-*-pages")
        self.assertEqual({m.split("/")[0] for m in self.meshes()}, {"m-2-pages"})

    def test_meshes_stay_when_the_model_was_saved_after_the_export_or_is_gone(self):
        self.run_dir("old"); os.utime(self.model, (self.now - 19 * DAY,) * 2)
        self.prune("--apply"); self.assertEqual(len(self.meshes()), 2)
        os.unlink(self.model); self.prune("--apply"); self.assertEqual(len(self.meshes()), 2)

    def test_a_model_saved_while_it_was_exported_counts_as_changed(self):
        self.run_dir("old"); t = self.now - 20 * DAY - 40; os.utime(self.model, (t, t))   # 40 s into the 80 s export
        self.prune("--apply"); self.assertEqual(len(self.meshes()), 2)

    def test_meshes_stay_when_the_motion_groups_file_is_gone(self):
        self.run_dir("old", scene={"groups_file": "/nonexistent/groups.json"})
        self.prune("--apply"); self.assertEqual(len(self.meshes()), 2)

    def test_what_is_not_a_finished_full_export_stays(self):
        self.run_dir("unfinished", done=False); self.run_dir("other-model", scene={"model": "exploded view"})
        self.put(f"{self.root}/study/parts/p.stl", b"p", 60); self.put(f"{self.root}/study/parts/parts.json", b"[]", 60)
        self.put(f"{self.root}/broken/export/scene.json", b"{", 60); self.put(f"{self.root}/broken/export/a.stl", b"p", 60)
        n = len(self.meshes()); rc, out = self.prune("--apply"); self.assertEqual((rc, len(self.meshes())), (0, n), out)

    def test_a_mesh_the_export_did_not_write_stays(self):
        e = self.run_dir("old"); self.put(f"{e}/mine.stl", b"x", 60)
        self.prune("--apply"); self.assertEqual(self.meshes(), ["old/export/mine.stl"])

    # ---- links

    def test_symlinks_are_not_followed(self):
        real = os.path.join(self.tmp, "elsewhere"); self.run_dir("old")
        shutil.move(f"{self.root}/old", real); os.symlink(real, f"{self.root}/old")
        self.run_dir("old2"); os.unlink(f"{self.root}/old2/export/a.stl")
        os.symlink(f"{real}/export/a.stl", f"{self.root}/old2/export/a.stl")
        self.prune("--apply")
        self.assertEqual(sorted(os.listdir(f"{real}/export")), ["a.stl", "b.stl", "export.log", "scene.json"])
        self.assertTrue(os.path.islink(f"{self.root}/old2/export/a.stl"))

    def test_space_counts_only_when_the_last_run_with_a_mesh_loses_it(self):
        a, b, y = self.run_dir("old1"), self.run_dir("old2"), self.run_dir("young", days=1)
        for f, others in (("a", [b]), ("b", [b, y])):           # a: only in old runs; b: a young run has it too
            for o in others: os.unlink(f"{o}/{f}.stl"); os.link(f"{a}/{f}.stl", f"{o}/{f}.stl")
        for args in ((), ("--apply",)):
            self.assertRegex(self.prune(*args)[1], r"COMPLETE runs=2 files=4 freed_bytes=250 still_shared=1 ")
        self.assertEqual(len(self.meshes()), 2)

    # ---- mistakes

    def test_a_folder_not_named_renders_is_refused(self):
        self.run_dir("old"); other = os.path.join(self.tmp, "models"); shutil.move(self.root, other)
        rc, out = self.prune("--apply", root=other); self.assertEqual(rc, 2, out)
        self.assertTrue(os.path.isfile(f"{other}/old/export/a.stl"))

    def test_a_limit_under_a_day_is_refused(self):
        self.run_dir("old"); self.assertEqual(self.prune("--apply", "--days", "0")[0], 2); self.assertEqual(len(self.meshes()), 2)

    def test_a_mesh_that_cannot_be_removed_is_reported(self):
        self.run_dir("old")
        with mock.patch.object(prune_meshes.os, "unlink", side_effect=PermissionError(13, "no")): rc, out = self.prune("--apply")
        self.assertEqual(rc, 1); self.assertIn("failed=2", out); self.assertIn("files=0 freed_bytes=0", out)

    def test_names_are_shown_only_on_request(self):
        self.run_dir("old-secret"); self.assertNotIn("old-secret", self.prune()[1]); self.assertIn("old-secret", self.prune("--names")[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
