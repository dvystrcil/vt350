#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""preflight.py: how the scripts here find Print Preflight (fc-print-preflight#16). Plain python3 and git, no FreeCAD: stand-ins for the
checkout, for Print Preflight and for FreeCAD. Run: python3 platform/freecad/test_preflight.py"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.realpath(os.path.join(HERE, "../.."))
NAMES = ("floating", "meshcheck", "printchamfer", "printnote", "teardrop", "builtin_support", "paramdoc")
USES = re.compile(r"^[ \t]*(?:try:[ \t]*)?(?:import|from)[ \t][^#\n]*\b(?:%s|print_preflight)\b" % "|".join(NAMES), re.M)
FINDS = re.compile(r"^[ \t]*import preflight\b", re.M)
# Studies that are finished: they load everything from the worktree they were made in, at its old commit
FROZEN = "cad/studies/meshfix/carriage_refine/"


class Finds(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.t = os.path.realpath(t.name); self.repo = os.path.join(self.t, "vt350")
        self.old = os.path.join(self.repo, "platform/freecad"); os.makedirs(self.old); os.makedirs(os.path.join(self.repo, "platform/chain"))
        shutil.copy(os.path.join(HERE, "preflight.py"), self.old)
        with open(os.path.join(self.repo, "platform/chain/preflight-release.json"), "w") as f: json.dump({"repository": "https://example.org/pp", "expects": "v0.8.0"}, f)
        for n in NAMES: self.write(os.path.join(self.old, n + ".py"), "WHO = 'the copy'\n")      # a file of the same name left here changes nothing

    def write(self, p, text):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f: f.write(text)

    def pp(self, where="fc-print-preflight", version="0.8.0"):
        d = os.path.join(self.t, where); self.write(os.path.join(d, "package.xml"), f"<package>\n  <version>{version}</version>\n</package>\n"); self.write(os.path.join(d, "print_preflight/__init__.py"), "")
        self.write(os.path.join(d, "print_preflight/chain/__init__.py"), "")
        for n in NAMES: self.write(os.path.join(d, "print_preflight/chain", n + ".py"), ("from . import paramdoc\n" if n == "builtin_support" else "") + f"WHO = {where!r}\n")
        return d

    def run_py(self, code, **env):
        e = {k: v for k, v in os.environ.items() if k != "PRINT_PREFLIGHT"}; e.update(env)
        return subprocess.run([sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {self.old!r})\n" + code], cwd="/", env=e, capture_output=True, text=True)

    def says(self, code, want, **env):
        r = self.run_py(code, **env); self.assertEqual((r.returncode, r.stdout.strip()), (0, want), r.stderr); return r

    def test_the_folder_beside_the_checkout(self):
        d = self.pp(); self.says("import preflight; print(preflight.HOME)", d)

    def test_print_preflight_names_another_one(self):
        self.pp(); d = self.pp("elsewhere"); self.says("import preflight, meshcheck; print(preflight.HOME, meshcheck.WHO)", f"{d} elsewhere", PRINT_PREFLIGHT=d)

    def test_the_old_names_are_the_modules_of_print_preflight_whatever_lies_here(self):
        self.pp(); self.says("import preflight\n" + "".join(f"import {n}\n" for n in NAMES) + f"print({{m.WHO for m in ({', '.join(NAMES)})}})", "{'fc-print-preflight'}")

    def test_a_path_added_later_changes_nothing(self):
        self.pp(); self.says(f"import preflight; sys.path.insert(0, {self.old!r}); import teardrop; print(teardrop.WHO)", "fc-print-preflight")

    def test_both_names_give_one_module(self):
        self.pp(); self.says("import preflight, meshcheck; from print_preflight.chain import meshcheck as m, builtin_support as b, paramdoc as p; import paramdoc; print(m is meshcheck, b.paramdoc is paramdoc is p, m.__spec__.name)", "True True print_preflight.chain.meshcheck")

    def test_a_modules_file(self):
        d = self.pp(); self.says("import preflight; print(preflight.file('teardrop'))", os.path.join(d, "print_preflight/chain/teardrop.py"))

    def stops(self, *want, **env):
        r = self.run_py("import preflight", **env); self.assertNotEqual(r.returncode, 0)
        for w in want: self.assertIn(w, r.stderr.splitlines()[-1])

    def test_none_there_says_what_to_do(self): self.stops("no Print Preflight", os.path.join(self.t, "fc-print-preflight"), "git clone https://example.org/pp", "PRINT_PREFLIGHT")

    def test_print_preflight_that_leads_nowhere_is_not_ignored(self): self.pp(); self.stops("no Print Preflight", "/nowhere", PRINT_PREFLIGHT="/nowhere")

    def test_an_older_one_stops_the_script(self): d = self.pp(version="0.7.9"); self.stops("0.7.9", "v0.8.0", f"git -C {d} pull")

    def test_a_newer_one_runs_and_is_named(self):
        self.pp(version="0.10.0"); r = self.says("import preflight, floating; print(floating.WHO)", "fc-print-preflight"); self.assertIn("0.10.0", r.stderr); self.assertIn("v0.8.0", r.stderr)

    def test_the_expected_one_says_nothing(self): self.pp(); self.assertEqual(self.says("import preflight", "").stderr, "")

    def test_a_shell_script_asks_for_the_folder(self):
        d = self.pp(); me = os.path.join(self.old, "preflight.py"); r = subprocess.run([sys.executable, me], capture_output=True, text=True, env={**os.environ, "PRINT_PREFLIGHT": d}); self.assertEqual((r.returncode, r.stdout), (0, d + "\n"), r.stderr)
        r = subprocess.run([sys.executable, me], capture_output=True, text=True, env={**os.environ, "PRINT_PREFLIGHT": "/nowhere"}); self.assertEqual((r.returncode, r.stdout), (1, "")); self.assertNotIn("Traceback", r.stderr)

    def test_ci_gets_exactly_the_expected_release(self):
        d = self.pp("origin"); g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", d, *a], check=True, capture_output=True)
        g("init", "-q"); g("add", "."); g("commit", "-qm", "8"); g("tag", "v0.8.0"); self.pp("origin", "0.9.0"); g("commit", "-qam", "9")
        with open(os.path.join(self.repo, "platform/chain/preflight-release.json"), "w") as f: json.dump({"repository": "file://" + d, "expects": "v0.8.0"}, f)
        to = os.path.join(self.t, "ci/fc-print-preflight"); r = subprocess.run([sys.executable, os.path.join(self.old, "preflight.py"), "--get", to], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, to + "\n"), r.stderr)
        with open(os.path.join(to, "package.xml")) as f: self.assertIn("<version>0.8.0<", f.read())


class Everyone(unittest.TestCase):
    def files(self, *p):
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-co", "--exclude-standard", "--", *p], capture_output=True, text=True, check=True).stdout.split("\n")
        return [f for f in out if f and f != "platform/freecad/test_preflight.py" and os.path.isfile(os.path.join(ROOT, f)) and not os.path.islink(os.path.join(ROOT, f))]

    def read(self, f):
        with open(os.path.join(ROOT, f), encoding="utf-8") as h: return h.read()

    def test_a_script_that_uses_print_preflight_finds_it_with_preflight_py(self):
        users = [f for f in self.files("*.py") if USES.search(self.read(f)) and not f.startswith(FROZEN)]; self.assertGreater(len(users), 25); bad = []
        for f in users:
            t = self.read(f); p = FINDS.search(t)
            if not p or p.start() > USES.search(t).start(): bad.append(f)
        self.assertEqual(bad, [], "add `import preflight` above the first import from Print Preflight")

    def test_no_part_of_print_preflight_is_kept_here(self):
        """one copy, in its own repository. Two caused confusion (fc-print-preflight#16)"""
        own = re.compile(r"(?:^|/)(?:freecad-workbench/|print_preflight/|(?:%s)\.py$)" % "|".join(NAMES))
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True, check=True).stdout.split("\n")
        self.assertEqual([f for f in out if own.search(f) and os.path.lexists(os.path.join(ROOT, f))], [], "change it in https://github.com/dvystrcil/fc-print-preflight")

    def test_nothing_that_runs_looks_for_the_old_copy(self): self.assertEqual([f for f in self.files("*.py", "*.sh", "*.yml", "*.json", "*.toml") if "freecad-workbench" in self.read(f)], [])


if __name__ == "__main__": unittest.main()
