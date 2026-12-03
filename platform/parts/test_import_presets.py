#!/usr/bin/env python3
"""Tests for platform/parts/import_presets.py (vt350#376): OrcaSlicer presets from a preset store (a git repo with
presets/<type>/<name>.json), with the machine's private print-host fields blanked.

Each test builds a made-up store (a git repo in a temp dir) and a target folder with its sets files. Every host, key
and password below is invented. The last tests check this repository's own sets files and committed presets.

Run: python3 platform/parts/test_import_presets.py            (the scrub tests alone: add `-k scrub`)
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location("import_presets", os.path.join(HERE, "import_presets.py"))
ip = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ip)

MACHINE = "machine/Test Printer (0.4 nozzle).json"
PROCESS = "process/0.20mm Test.json"
FILAMENT = "filament/Test PETG.json"
EXTRA = "filament/Test ASA.json"
SLOT = "filament/Test Clear.json"

# Every key OrcaSlicer 2.5.3 keeps for a physical printer's connection that holds an address, a credential or a
# device id (src/libslic3r/Preset.cpp s_PhysicalPrinter_opts), each with an invented value the scrub must blank.
PRIVATE = {
    "print_host": "http://printer.example.invalid:7125",
    "print_host_webui": "http://printer.example.invalid/",
    "printhost_apikey": "fake-api-key-0000",
    "printhost_cafile": "/fake/ca.pem",
    "printhost_port": "fake-port",
    "printhost_user": "fake-user",
    "printhost_password": "fake-password",
    "printhost_authorization_type": "user",
    "printhost_ssl_ignore_revoke": "1",
    "flashforge_serial_number": "FAKE-SERIAL-0000",
}


def tab_json(d):
    """the layout Orca writes a user preset in: tab-indented, one key per line, a trailing newline"""
    return json.dumps(d, indent="\t") + "\n"


def git(*args, cwd):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                    *args], cwd=cwd, check=True, capture_output=True)


class Fixture(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        self.store = os.path.join(self.d, "store")
        self.target = os.path.join(self.d, "repo", "orca")
        os.makedirs(self.store); os.makedirs(self.target)
        git("init", "-q", "-b", "main", cwd=self.store)
        self.machine = {"from": "User", "inherits": "Test Printer 0.4 nozzle", "name": "Test Printer (0.4 nozzle)",
                        "change_filament_gcode": "T[next_extruder]", **PRIVATE, "thumbnails": "300x300/PNG"}
        self.files = {
            MACHINE: tab_json(self.machine).encode(),
            PROCESS: tab_json({"inherits": "0.20mm Standard", "layer_height": "0.2"}).encode(),
            # one preset with CRLF and 4-space indents, as some of Orca's exports are: copied byte for byte
            FILAMENT: json.dumps({"inherits": "Generic PETG", "nozzle_temperature": ["240"]},
                                 indent=4).replace("\n", "\r\n").encode() + b"\r\n",
            EXTRA: tab_json({"inherits": "Generic ASA"}).encode(),
            SLOT: tab_json({"inherits": "Generic PETG", "filament_colour": ["#FFFFFF"]}).encode(),
        }
        self.commit(self.files, "first")
        self.orca = os.path.join(self.target, "orca.json")
        with open(self.orca, "w") as f:
            json.dump({"vendors": ["Test"], "machine": MACHINE, "process": PROCESS, "filament": FILAMENT}, f)
        self.projects = os.path.join(self.d, "repo", "sets.json")
        with open(self.projects, "w") as f:
            json.dump({"orca": "orca/orca.json",
                       "materials": [{"id": "a", "filament": FILAMENT}, {"id": "b", "filament": EXTRA}],
                       "slot_filaments": {"accent": None, "clear": SLOT}}, f)

    def commit(self, files, msg):
        for rel, body in files.items():
            p = os.path.join(self.store, "presets", rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(body)
            with open(p[:-len(".json")] + ".info", "w") as f:
                f.write("sync_info = \nuser_id = fake-user-id\n")
        git("add", "-A", cwd=self.store)
        git("commit", "-q", "-m", msg, cwd=self.store)

    def run_tool(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = ip.main(list(args))
        return rc, out.getvalue() + err.getvalue()

    def read(self, rel):
        with open(os.path.join(self.target, rel), "rb") as f:
            return f.read()


class TestImport(Fixture):
    def test_imports_the_presets_the_sets_file_names(self):
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.splitlines()[-1], "import-presets: OK 3 presets")
        self.assertEqual(self.read(PROCESS), self.files[PROCESS])
        self.assertEqual(self.read(FILAMENT), self.files[FILAMENT])     # CRLF and indents kept, byte for byte
        self.assertFalse(os.path.exists(os.path.join(self.target, EXTRA)))   # not named: not imported
        self.assertFalse([n for _, _, fs in os.walk(self.target) for n in fs if n.endswith(".info")])

    def test_a_projects_sets_file_adds_its_material_and_slot_filaments(self):
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca, "--sets", self.projects)
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.splitlines()[-1], "import-presets: OK 5 presets")
        self.assertEqual(self.read(EXTRA), self.files[EXTRA])
        self.assertEqual(self.read(SLOT), self.files[SLOT])

    def test_target_defaults_to_the_first_sets_files_folder(self):
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca, "--target", self.target)
        self.assertEqual(rc, 0, out)
        a = {rel: self.read(rel) for rel in (MACHINE, PROCESS, FILAMENT)}
        shutil.rmtree(os.path.join(self.target, "machine"))
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.read(MACHINE), a[MACHINE])

    def test_a_second_import_of_unchanged_presets_changes_nothing(self):
        self.assertEqual(self.run_tool("--store", self.store, "--sets", self.orca)[0], 0)
        before = {rel: (self.read(rel), os.stat(os.path.join(self.target, rel)).st_mtime_ns)
                  for rel in (MACHINE, PROCESS, FILAMENT)}
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
        self.assertEqual(rc, 0, out)
        self.assertIn("0 changed", out)
        for rel, (body, mtime) in before.items():
            self.assertEqual(self.read(rel), body)
            self.assertEqual(os.stat(os.path.join(self.target, rel)).st_mtime_ns, mtime, rel)   # not even rewritten

    def test_ref_picks_an_older_commit(self):
        self.commit({PROCESS: tab_json({"inherits": "0.20mm Standard", "layer_height": "0.16"}).encode()}, "tune")
        self.assertEqual(self.run_tool("--store", self.store, "--sets", self.orca)[0], 0)
        self.assertIn(b'"0.16"', self.read(PROCESS))
        git("tag", "old", "HEAD~1", cwd=self.store)
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca, "--ref", "old")
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.read(PROCESS), self.files[PROCESS])
        self.assertIn("1 changed", out)

    def test_a_file_url_store_works_too(self):
        rc, out = self.run_tool("--store", "file://" + self.store, "--sets", self.orca)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.read(PROCESS), self.files[PROCESS])

    def test_a_missing_preset_fails_and_writes_nothing(self):
        with open(self.orca, "w") as f:
            json.dump({"machine": MACHINE, "process": PROCESS, "filament": "filament/Not In Store.json"}, f)
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
        self.assertNotEqual(rc, 0)
        self.assertIn("import-presets: FAILED", out)
        self.assertIn("filament/Not In Store.json", out)
        self.assertFalse(os.path.exists(os.path.join(self.target, MACHINE)))   # all or nothing

    def test_an_unreachable_store_fails_clearly(self):
        rc, out = self.run_tool("--store", os.path.join(self.d, "no-such-store"), "--sets", self.orca)
        self.assertNotEqual(rc, 0)
        self.assertIn("import-presets: FAILED", out)
        self.assertIn("can't fetch", out)

    def test_an_unknown_ref_fails_clearly(self):
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca, "--ref", "no-such-branch")
        self.assertNotEqual(rc, 0)
        self.assertIn("can't fetch", out)

    def test_a_preset_path_outside_its_type_folder_is_refused(self):
        for bad in ("../escape.json", "machine/../../escape.json", "other/x.json", "/abs/machine/x.json",
                    "machine/x.ini"):
            with open(self.orca, "w") as f:
                json.dump({"machine": bad}, f)
            rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
            self.assertNotEqual(rc, 0, bad)
            self.assertIn("import-presets: FAILED", out)

    def test_the_temporary_clone_is_removed(self):
        tmp = tempfile.gettempdir()
        before = set(os.listdir(tmp))
        self.run_tool("--store", self.store, "--sets", self.orca)
        self.run_tool("--store", os.path.join(self.d, "no-such-store"), "--sets", self.orca)
        self.assertEqual(set(os.listdir(tmp)), before)


class TestScrub(Fixture):
    def test_scrub_blanks_every_private_field_the_store_holds_a_value_for(self):
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
        self.assertEqual(rc, 0, out)
        body = self.read(MACHINE)
        got = json.loads(body)
        for k, v in PRIVATE.items():
            self.assertEqual(got[k], "", k)                     # kept as an empty string, like the committed one
            if "fake" in v or "example" in v:                  # "user" and "1" also occur in key names
                self.assertNotIn(v.encode(), body, k)
        self.assertEqual(list(got), list(self.machine))         # key order kept
        self.assertEqual({k: v for k, v in got.items() if k not in PRIVATE},
                         {k: v for k, v in self.machine.items() if k not in PRIVATE})
        # only the private values' lines changed: the rest of the file is byte for byte the store's
        self.assertEqual(body, tab_json({k: ("" if k in PRIVATE else v) for k, v in self.machine.items()}).encode())

    def test_scrub_covers_every_key_the_test_lists_and_any_printhost_key(self):
        for k in list(PRIVATE) + ["printhost_some_future_key"]:
            self.assertTrue(ip.is_private(k), k)
        for k in ("host_type", "printer_agent", "bbl_use_printhost", "thumbnails", "inherits", "printable_area"):
            self.assertFalse(ip.is_private(k), k)

    def test_scrub_applies_to_every_preset_type_not_only_the_machine(self):
        self.commit({PROCESS: tab_json({"inherits": "x", "printhost_apikey": "fake-api-key-1111"}).encode()}, "odd")
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
        self.assertEqual(rc, 0, out)
        self.assertNotIn(b"fake-api-key-1111", self.read(PROCESS))

    def test_scrub_leaves_an_absent_key_absent(self):
        self.commit({MACHINE: tab_json({"inherits": "Test Printer 0.4 nozzle"}).encode()}, "bare")
        rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.loads(self.read(MACHINE)), {"inherits": "Test Printer 0.4 nozzle"})

    def test_scrub_refuses_a_private_value_it_cannot_blank_in_place(self):
        for odd in (["fake-api-key-2222"], {"k": "fake-api-key-2222"}, 7):
            self.commit({MACHINE: tab_json({"inherits": "x", "printhost_apikey": odd}).encode()}, "odd")
            rc, out = self.run_tool("--store", self.store, "--sets", self.orca)
            self.assertNotEqual(rc, 0, odd)
            self.assertIn("import-presets: FAILED", out)
            self.assertFalse(os.path.exists(os.path.join(self.target, MACHINE)))

    def test_scrub_ignores_a_private_key_name_inside_another_value(self):
        # a G-code string that mentions "print_host" (escaped quotes) is not the key: only the real key is blanked
        raw = '{\n\t"machine_start_gcode": "M117 \\"print_host\\": \\"x\\"",\n' \
              '\t"print_host": "http://printer.example.invalid"\n}\n'
        out = ip.scrub(raw.encode(), MACHINE)
        self.assertEqual(json.loads(out)["machine_start_gcode"], json.loads(raw)["machine_start_gcode"])
        self.assertEqual(json.loads(out)["print_host"], "")

    def test_scrub_is_a_no_op_on_a_preset_with_nothing_private(self):
        body = self.files[FILAMENT]
        self.assertIs(ip.scrub(body, FILAMENT), body)


class TestThisRepo(unittest.TestCase):
    """the printer's own sets files and committed presets"""
    ORCA = os.path.join(REPO, "parts", "slice", "orca", "orca.json")
    SETS = os.path.join(REPO, "parts", "slice", "sets.json")

    def test_every_preset_the_sets_files_name_is_committed(self):
        names = ip.named_presets([self.ORCA, self.SETS])
        self.assertEqual(len(names), 5, names)
        for rel in names:
            self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(self.ORCA), rel)), rel)

    def test_scrub_leaves_the_committed_presets_byte_for_byte(self):
        # they were blanked by hand on export; an import of the same content must reproduce them exactly (AC3)
        d = os.path.dirname(self.ORCA)
        for rel in ip.named_presets([self.ORCA, self.SETS]):
            with open(os.path.join(d, rel), "rb") as f:
                body = f.read()
            self.assertEqual(ip.scrub(body, rel), body, rel)
            for k, v in json.loads(body).items():
                if ip.is_private(k):
                    self.assertEqual(v, "", f"{rel}: {k}")


if __name__ == "__main__":
    unittest.main()
