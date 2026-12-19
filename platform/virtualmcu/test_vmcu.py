#!/usr/bin/env python3
"""Tests for vmcu.py (SPIKE, vt350#224): the -E / -T options and the top config it writes. Plain python3.

    python3 platform/virtualmcu/test_vmcu.py
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmcu  # noqa: E402

CFG = """[printer]
kinematics: corexy
[mcu]
serial: /dev/null
[mcu tb]
serial: /dev/null
[stepper_x]
step_pin: PF13
dir_pin: !PF12
endstop_pin: ^PG6
microsteps: 16
rotation_distance: 40
position_min: 4
position_max: 346
[stepper_z]
step_pin: PF11
dir_pin: PG3
endstop_pin: probe:z_virtual_endstop
rotation_distance: 8
[extruder]
step_pin: tb:PB3
dir_pin: tb:PB4
heater_pin: tb:PB9
sensor_pin: tb:PA1
sensor_type: ATC Semitec 104GT-2
pullup_resistor: 2200
[heater_bed]
heater_pin: !PA0
sensor_pin: tb:PA2
[tools_calibrate]
pin: ^PG11
"""


class Vmcu(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.d.name, "src"))
        with open(os.path.join(self.d.name, "src", "printer.cfg"), "w") as f:
            f.write(CFG)

    def tearDown(self):
        self.d.cleanup()

    def go(self):
        d = self.d.name
        return vmcu.run(os.path.join(d, "src"), "printer.cfg", os.path.join(d, "data"), os.path.join(d, "run"),
                        os.path.join(d, "home"), {}, firmware="/fw")

    def test_an_endstop_on_the_board_becomes_an_axis_with_its_travel(self):
        out = self.go()
        # 200 * 16 / 40 = 80 steps/mm, 342 mm of travel, starting in the middle; dir inversion kept, pull-up dropped
        self.assertEqual(out["axes"], {"mcu": [("stepper_x", "PF13:!PF12:PG6:80:342:171")]})

    def test_a_heater_is_a_zone_only_with_heater_and_sensor_on_one_board(self):
        out = self.go()
        self.assertEqual(out["zones"], {"tb": [("extruder", "PB9:PA1:hotend", False)]})

    def test_the_top_config_points_each_mcu_at_its_pty_and_fixes_the_model_sensor(self):
        out = self.go()
        top = open(out["config"]).read()
        run = os.path.join(self.d.name, "run")
        self.assertIn(f"[mcu tb]\nserial: {run}/tb.tty\nrestart_method: command", top)
        self.assertIn("[extruder]\nsensor_type: EPCOS 100K B57560G104F\npullup_resistor: 4700", top)
        self.assertIn("[tools_calibrate]\npin: ^!PG11", top)
        self.assertNotIn("[heater_bed]", top)
        self.assertNotIn("verify_heater", top)

    def test_supervisord_runs_one_virtual_mcu_per_board_and_no_simulavr(self):
        sup = open(self.go()["supervisord"]).read()
        run = os.path.join(self.d.name, "run")
        self.assertIn(f"command=/fw -I {run}/mcu.tty -E PF13:!PF12:PG6:80:342:171 -T none", sup)
        self.assertIn(f"command=/fw -I {run}/tb.tty -E none -T PB9:PA1:hotend", sup)
        self.assertNotIn("simulavr", sup)
        self.assertNotIn("reset-watch", sup)


if __name__ == "__main__":
    unittest.main()
