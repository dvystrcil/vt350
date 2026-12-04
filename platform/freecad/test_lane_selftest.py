# Tests for lane_selftest.py, the homelab batch-lane canary's script (homelab#2012). Plain python3: the script
# imports nothing from FreeCAD, so it runs here as it runs under freecadcmd in the lane.
#
#   python3 platform/freecad/test_lane_selftest.py
import os, subprocess, sys, tempfile, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lane_selftest.py")


def run(out, **env):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("LANE_", "GPU_BATCH_"))}
    e.update(GPU_BATCH_OUT=out, **{k: str(v) for k, v in env.items()})
    return subprocess.run([sys.executable, SCRIPT], env=e, capture_output=True, text=True, timeout=60)


class LaneSelftest(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.out, True))

    def report(self):
        return dict(l.split(" ", 1) for l in open(os.path.join(self.out, "selftest.txt")).read().splitlines())

    def test_writes_its_report_and_prints_the_marker_last(self):
        p = run(self.out)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.strip().splitlines()[-1], "lane-selftest: OK")
        r = self.report()
        self.assertEqual(r["held_mb"], "0")
        self.assertLessEqual(int(r["started"]), int(r["finished"]))

    def test_holds_the_memory_it_was_asked_for(self):
        p = run(self.out, LANE_ALLOC_MB=128)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.report()["held_mb"], "128")
        self.assertIn("holding 128 MB", p.stdout)

    def test_rounds_the_allocation_down_to_64_mb_chunks(self):
        self.assertEqual(run(self.out, LANE_ALLOC_MB=100).returncode, 0)
        self.assertEqual(self.report()["held_mb"], "64")

    def test_without_an_out_dir_it_fails_loudly(self):
        p = run(os.path.join(self.out, "missing"))
        self.assertNotEqual(p.returncode, 0)
        self.assertNotIn("lane-selftest: OK", p.stdout)


if __name__ == "__main__":
    unittest.main()
