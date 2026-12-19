#!/usr/bin/env python3
"""Tests for cfgpins.py: a config with its includes, and its MCU pins (was test_cfgpins.py's parse half).

Plain python3, no Kalico:  python3 platform/klipper/test_cfgpins.py
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cfgpins  # noqa: E402

MAIN = """\
[mcu]
serial: /dev/null

[mcu tb]
serial: /dev/null

[stepper_x]
step_pin: PF13
dir_pin: !PF12
enable_pin: !PF14
endstop_pin: ^PG6

[extruder]
step_pin: tb:PB3
heater_pin: tb:PB9
sensor_type: Generic 3950
sensor_pin: tb:PA1

[probe]
pin: ^PG11

[stepper_z]
endstop_pin: probe:z_virtual_endstop

[gcode_macro FOO]
variable_some_pin: PZ9
gcode:
  pin: PZ8

[include extra.cfg]
"""

EXTRA = """\
[fan]
pin: tb:PA10   # inline comment
# pin: PZ7
"""


def write_tree(d, files):
    for rel, text in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)
    return os.path.join(d, "printer.cfg")


class Parse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = write_tree(self.tmp.name, {"printer.cfg": MAIN, "extra.cfg": EXTRA})

    def tearDown(self):
        self.tmp.cleanup()

    def uses(self, path=None):
        return {(u.mcu, u.pin): u for u in cfgpins.pin_uses(cfgpins.load(path or self.cfg))}

    def test_finds_mcu_pins_in_the_config_and_its_includes(self):
        self.assertEqual(set(self.uses()), {("mcu", "PF13"), ("mcu", "PF12"), ("mcu", "PF14"), ("mcu", "PG6"),
                                            ("tb", "PB3"), ("tb", "PB9"), ("tb", "PA1"), ("mcu", "PG11"),
                                            ("tb", "PA10")})

    def test_skips_virtual_pins_macro_variables_macro_bodies_and_comments(self):
        pins = {p for _, p in self.uses()}
        for p in ("z_virtual_endstop", "PZ9", "PZ8", "PZ7"):
            self.assertNotIn(p, pins)

    def test_a_later_repeat_of_a_section_overrides_the_option(self):
        cfg = write_tree(self.tmp.name, {"printer.cfg": "[mcu]\n[probe]\npin: P1.27\n[include over.cfg]\n",
                                         "over.cfg": "[probe]\npin: ^PG11\n"})
        self.assertEqual(set(self.uses(cfg)), {("mcu", "PG11")})

    def test_pin_lists(self):
        cfg = write_tree(self.tmp.name, {"printer.cfg": "[mcu]\n[static_digital_output x]\npins: PA1, !PA2\n"})
        self.assertEqual(set(self.uses(cfg)), {("mcu", "PA1"), ("mcu", "PA2")})

    def test_include_glob_and_subfolder(self):
        cfg = write_tree(self.tmp.name, {"printer.cfg": "[mcu]\n[include sub/*.cfg]\n",
                                         "sub/a.cfg": "[fan]\npin: PB1\n", "sub/b.cfg": "[include ../c.cfg]\n",
                                         "c.cfg": "[heater_bed]\nheater_pin: PB2\n"})
        self.assertEqual(set(self.uses(cfg)), {("mcu", "PB1"), ("mcu", "PB2")})

    def test_board_pins_aliases_are_refused(self):
        cfg = write_tree(self.tmp.name, {"printer.cfg": "[mcu]\n[board_pins x]\naliases: A=PA1\n"})
        with self.assertRaisesRegex(ValueError, "board_pins"):
            cfgpins.pin_uses(cfgpins.load(cfg))

    def test_copy_tree_keeps_the_layout_and_the_text(self):
        cfg = write_tree(self.tmp.name, {"printer.cfg": "[mcu]\n[include sub/a.cfg]\n",
                                         "sub/a.cfg": "[fan]\npin: PB1  # kept\n"})
        with tempfile.TemporaryDirectory() as out:
            top = cfgpins.copy_tree(cfg, out)
            self.assertEqual(top, os.path.join(out, "printer.cfg"))
            with open(os.path.join(out, "sub", "a.cfg")) as f:
                self.assertEqual(f.read(), "[fan]\npin: PB1  # kept\n")


if __name__ == "__main__":
    unittest.main()
