# Tests for aftersave.py (vt350#383 AC5): what a model pass runs once it has saved. Plain python3, no FreeCAD:
#   python3 platform/freecad/test_aftersave.py
import json, os, stat, sys, tempfile, time, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aftersave


class Command(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.d = self.tmp.name
        self.pass_file = os.path.join(self.d, "lite99_x.py"); open(self.pass_file, "w").close()

    def tearDown(self):
        self.tmp.cleanup()

    def hook(self, body="#!/bin/sh\n"):
        p = os.path.join(self.d, aftersave.HOOK_NAME)
        with open(p, "w") as f: f.write(body)
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        return p

    def test_none_without_a_hook_file_or_setting(self):
        self.assertIsNone(aftersave.command(self.pass_file, environ={}))

    def test_the_hook_next_to_the_pass(self):
        self.assertEqual(aftersave.command(self.pass_file, environ={}), None)
        p = self.hook()
        self.assertEqual(aftersave.command(self.pass_file, environ={}), [p])

    def test_a_hook_that_cannot_run_is_not_used(self):
        p = self.hook(); os.chmod(p, 0o644)
        self.assertIsNone(aftersave.command(self.pass_file, environ={}))

    def test_the_setting_wins_and_empty_turns_it_off(self):
        self.hook()
        self.assertEqual(aftersave.command(self.pass_file, environ={"PASS_AFTER_SAVE": "/bin/echo hi"}), ["/bin/echo", "hi"])
        self.assertIsNone(aftersave.command(self.pass_file, environ={"PASS_AFTER_SAVE": ""}))
        vals = os.path.join(self.d, "values.json")
        json.dump({"platform": {"pass_after_save": "/usr/bin/true"}}, open(vals, "w"))
        self.assertEqual(aftersave.command(self.pass_file, environ={"GPU_BATCH_VALUES": vals}), ["/usr/bin/true"])


class Start(unittest.TestCase):
    def test_runs_detached_with_the_saved_paths_and_logs(self):
        with tempfile.TemporaryDirectory() as d:
            out, log = os.path.join(d, "args"), os.path.join(d, "after.log")
            cmd = ["/bin/sh", "-c", f'sleep 0.3; printf "%s\\n" "$@" > {out}; echo done', "sh"]
            t = time.time()
            pid = aftersave.start(cmd, ["/m/a b.FCStd", "/m/c.FCStd"], log)
            self.assertLess(time.time() - t, 0.25, "start() must not wait for the hook")
            self.assertGreater(pid, 0)
            deadline = time.time() + 10
            while not (os.path.exists(out) and "done" in open(log).read()) and time.time() < deadline: time.sleep(0.05)
            self.assertEqual(open(out).read().splitlines(), ["/m/a b.FCStd", "/m/c.FCStd"])

    def test_a_missing_program_is_an_error_not_a_crash(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(OSError):
                aftersave.start(["/no/such/hook"], ["/m/a.FCStd"], os.path.join(d, "after.log"))


if __name__ == "__main__":
    unittest.main()
