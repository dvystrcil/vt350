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



class OutsideEnv(unittest.TestCase):
    """The hook runs outside FreeCAD's AppImage (lite-89: its python3 died, the mount gone)"""
    E = {"APPDIR": "/tmp/.mount_FreeCAx", "PATH": "/tmp/.mount_FreeCAx/usr/bin:/usr/bin:/bin",
         "PYTHONHOME": "/tmp/.mount_FreeCAx/usr", "PYTHONPATH": "/tmp/.mount_FreeCAx/usr/lib/python3.11",
         "LD_LIBRARY_PATH": "/tmp/.mount_FreeCAx/usr/lib:/opt/lib", "HOME": "/home/u", "EMPTY": "",
         "OTHER": "/tmp/.mount_FreeCAxy/bin"}

    def test_appimage_entries_go(self):
        e = aftersave.outside_env(self.E)
        self.assertEqual(e["PATH"], "/usr/bin:/bin")
        self.assertEqual(e["LD_LIBRARY_PATH"], "/opt/lib")
        self.assertNotIn("PYTHONHOME", e); self.assertNotIn("PYTHONPATH", e)

    def test_the_rest_stays(self):
        e = aftersave.outside_env(self.E)
        self.assertEqual((e["HOME"], e["EMPTY"], e["OTHER"], e["APPDIR"]), ("/home/u", "", "/tmp/.mount_FreeCAxy/bin", "/tmp/.mount_FreeCAx"))

    def test_no_appimage_no_change(self):
        e = {"PATH": "/usr/bin", "PYTHONHOME": "/usr"}
        self.assertEqual(aftersave.outside_env(e), e)

    def test_the_hook_gets_it(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "log")
            pid = aftersave.start(["/bin/sh", "-c", 'echo "PH=${PYTHONHOME-unset} P=$PATH"'], [], log,
                                  environ=dict(self.E, PATH="/tmp/.mount_FreeCAx/usr/bin:/usr/bin:/bin"))
            for _ in range(50):
                if open(log).read(): break
                time.sleep(0.1)
            self.assertEqual(open(log).read().strip(), "PH=unset P=/usr/bin:/bin")

if __name__ == "__main__":
    unittest.main()
