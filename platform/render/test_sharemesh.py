# Tests for sharemesh.py (homelab#3258 AC3): an export's meshes that equal an earlier run's take no extra space.
# Plain python, synthetic files:   python3 platform/render/test_sharemesh.py      # "Ran N tests" + "OK"
import errno, os, shutil, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sharemesh

A, B = b"solid a" * 1000, b"solid b" * 1000                 # same size, other bytes


class Share(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sharemesh-test-"); self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "renders")

    def put(self, rel, data):
        p = os.path.join(self.root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f: f.write(data)
        return p

    def out(self, run): return os.path.join(self.root, run, "export")
    def read(self, p):
        with open(p, "rb") as f: return f.read()

    def test_an_identical_mesh_of_an_earlier_run_is_stored_once(self):
        old = self.put("run1/export/frame.stl", A); new = self.put("run2/export/frame.stl", A)
        self.assertEqual(sharemesh.share(self.out("run2")), (1, len(A)))
        self.assertTrue(os.path.samefile(old, new)); self.assertEqual(self.read(new), A)

    def test_same_size_but_other_bytes_stays_a_file_of_its_own(self):
        old = self.put("run1/export/frame.stl", A); new = self.put("run2/export/frame.stl", B)
        self.assertEqual(sharemesh.share(self.out("run2")), (0, 0))
        self.assertFalse(os.path.samefile(old, new)); self.assertEqual(self.read(new), B)

    def test_before_and_after_of_one_preview_share(self):
        old = self.put("run1/before/export/frame.stl", A); new = self.put("run1/after/export/frame.stl", A)
        self.assertEqual(sharemesh.share(os.path.join(self.root, "run1", "after", "export")), (1, len(A)))
        self.assertTrue(os.path.samefile(old, new))

    def test_a_bucket_with_another_name_still_shares(self):
        old = self.put("run1/export/role_a.stl", A); new = self.put("run2/export/role_b.stl", A)
        sharemesh.share(self.out("run2")); self.assertTrue(os.path.samefile(old, new))

    def test_a_shared_mesh_is_read_only_so_nothing_can_write_both_runs_at_once(self):
        old = self.put("run1/export/frame.stl", A); new = self.put("run2/export/frame.stl", A)
        sharemesh.share(self.out("run2"))
        for p in (old, new): self.assertEqual(os.stat(p).st_mode & 0o222, 0)

    def test_only_meshes_are_shared(self):
        old = self.put("run1/export/scene.json", A); new = self.put("run2/export/scene.json", A)
        self.assertEqual(sharemesh.share(self.out("run2")), (0, 0)); self.assertFalse(os.path.samefile(old, new))

    def test_a_second_call_does_nothing_more(self):
        self.put("run1/export/frame.stl", A); self.put("run2/export/frame.stl", A)
        sharemesh.share(self.out("run2")); self.assertEqual(sharemesh.share(self.out("run2")), (0, 0))

    def test_when_a_link_is_not_possible_the_new_file_stays(self):
        old = self.put("run1/export/frame.stl", A); new = self.put("run2/export/frame.stl", A)
        for e in (errno.EXDEV, errno.EPERM, errno.EMLINK):      # another filesystem; no links there; too many links
            with mock.patch("os.link", side_effect=OSError(e, "no")):
                self.assertEqual(sharemesh.share(self.out("run2")), (0, 0))
        self.assertFalse(os.path.samefile(old, new)); self.assertEqual(self.read(new), A)
        self.assertEqual(os.listdir(self.out("run2")), ["frame.stl"])

    def test_an_export_outside_a_renders_folder_is_left_alone(self):
        # the batch lane's job folder, a test's or render_frames.py's work folder
        out = os.path.join(self.tmp, "job", "out"); os.makedirs(out)
        with open(os.path.join(out, "frame.stl"), "wb") as f: f.write(A)
        self.put("run1/export/frame.stl", A)
        self.assertIsNone(sharemesh.root_of(out)); self.assertEqual(sharemesh.share(out), (0, 0))

    def test_symlinks_are_neither_followed_nor_replaced(self):
        real = os.path.join(self.tmp, "elsewhere.stl")
        with open(real, "wb") as f: f.write(A)
        os.makedirs(self.out("run1")); os.symlink(real, os.path.join(self.out("run1"), "frame.stl"))
        new = self.put("run2/export/frame.stl", A)
        self.assertEqual(sharemesh.share(self.out("run2")), (0, 0)); self.assertFalse(os.path.samefile(real, new))


if __name__ == "__main__":
    unittest.main(verbosity=2)
