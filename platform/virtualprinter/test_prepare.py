#!/usr/bin/env python3
"""prepare.py, without Docker (vt350#224): the config tree it writes, the virtual MCUs' options, the supervisord and
Moonraker configs, and --check.

    python3 platform/virtualprinter/test_prepare.py
"""
import configparser
import contextlib
import io
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "klipper"))
import prepare  # noqa: E402

PRINTER = """\
[mcu]
serial: /dev/serial/by-id/usb-Klipper_stm32h723xx_X-if00

[mcu tool]
serial: /dev/serial/by-id/usb-Klipper_stm32f072xb_T-if00
restart_method: command

[stepper_x]
step_pin: PF13
dir_pin: !PF12
endstop_pin: ^PG6
microsteps: 16
rotation_distance: 40
position_min: 4
position_max: 346

[stepper_y]
step_pin: PG0
endstop_pin: ^PG9

[stepper_z]
step_pin: PF11
dir_pin: PG3
endstop_pin: probe:z_virtual_endstop

[extruder]
heater_pin: tool:PB9
sensor_pin: tool:PA1
sensor_type: ATC Semitec 104GT-2
pullup_resistor: 2200
min_temp: 0
max_temp: 300

[include sub/more.cfg]
"""
MORE = ("[fan]\npin: !tool:PA10\n\n"
        "[tools_calibrate]\npin: ^PG11  # an NC switch: high (pull-up) when pressed\n\n"
        "[probe]\npin: !PG12\n")


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


SENSORS = """\
[adc_temperature]

[thermistor ATC Semitec 104GT-2]
temperature1: 20
resistance1: 126800
temperature2: 150
resistance2: 1360
temperature3: 300
resistance3: 80.65

[thermistor Generic Beta]
temperature1: 25
resistance1: 100000
beta: 3950
"""


class Prepare(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        t = self._tmp.name
        self.src = os.path.join(t, "src")
        _write(os.path.join(self.src, "printer", "printer.cfg"), PRINTER)
        _write(os.path.join(self.src, "printer", "sub", "more.cfg"), MORE)
        _write(os.path.join(self.src, "printer", "save.cfg"), "[gcode_macro x]\ngcode:\n")
        self.sensors = os.path.join(t, "kalico", "temperature_sensors.cfg")
        _write(self.sensors, SENSORS)
        self.data = os.path.join(t, "data")
        self.home = os.path.join(t, "home")
        self.run_dir = os.path.join(t, "run")
        self.before = self._snapshot(self.src)

    def tearDown(self):
        self._tmp.cleanup()

    def _snapshot(self, root):
        out = {}
        for d, _, files in os.walk(root):
            for f in files:
                with open(os.path.join(d, f)) as fh:
                    out[os.path.join(d, f)] = fh.read()
        return out

    def _prepare(self, home_files=None):
        return prepare.prepare(source=self.src, config="printer/printer.cfg", data=self.data, run=self.run_dir,
                               home=self.home, home_files=home_files or {}, firmware="/fw/klipper.elf",
                               sensors_cfg=self.sensors)

    def _top(self):
        self._prepare()
        with open(os.path.join(self.data, "config", "printer.cfg")) as f:
            return f.read()

    def test_config_tree_copied_unchanged_and_source_untouched(self):
        self._prepare()
        tree = os.path.join(self.data, "config", "src")
        with open(os.path.join(tree, "printer.cfg")) as f:
            self.assertEqual(f.read(), PRINTER)
        with open(os.path.join(tree, "sub", "more.cfg")) as f:
            self.assertEqual(f.read(), MORE)
        self.assertEqual(self._snapshot(self.src), self.before)

    def test_top_config_includes_the_tree_and_points_each_mcu_at_its_virtual_mcu(self):
        top = self._top()
        self.assertIn("[include src/printer.cfg]", top)
        for mcu, sec in (("mcu", "[mcu]"), ("tool", "[mcu tool]")):
            self.assertIn(f"{sec}\nserial: {os.path.join(self.run_dir, mcu + '.tty')}\nrestart_method: command\n", top)
        self.assertNotIn("baud", top)
        self.assertNotIn("verify_heater", top)

    def test_a_heater_keeps_its_own_thermistor_and_pullup(self):
        self.assertNotIn("[extruder]", self._top())          # the model reads as it: nothing to override

    def test_a_heater_the_model_has_no_curve_for_reads_the_default_thermistor(self):
        fallback = "sensor_type: EPCOS 100K B57560G104F\npullup_resistor: 4700\ninline_resistor: 0\n"
        for old, new in (("sensor_type: ATC Semitec 104GT-2", "sensor_type: Generic Beta"),
                         ("pullup_resistor: 2200", "pullup_resistor: 2200\ninline_resistor: 100")):
            with self.subTest(new):
                _write(os.path.join(self.src, "printer", "printer.cfg"), PRINTER.replace(old, new))
                self.assertIn("[extruder]\n" + fallback, self._top())
                with open(os.path.join(self.run_dir, "supervisord.conf")) as f:
                    self.assertIn("-T PB9:PA1:hotend\n", f.read())

    def test_the_zone_names_the_thermistor_and_pullup(self):
        for opts, spec in (({"sensor_type": "ATC Semitec 104GT-2", "pullup_resistor": "2200"}, ":104gt2:2200"),
                           ({"sensor_type": "Generic 3950"}, ":3950:4700"),      # Klipper's default pull-up
                           ({"sensor_type": "EPCOS 100K B57560G104F", "inline_resistor": "0"}, ":epcos:4700"),
                           ({"sensor_type": "Generic Beta"}, None),
                           ({"sensor_type": "Generic 3950", "inline_resistor": "10"}, None)):
            with self.subTest(**opts):
                self.assertEqual(prepare.model_sensor(opts), spec)

    def test_an_endstop_with_an_axis_homes_with_its_retract_and_one_without_does_not_retract(self):
        top = self._top()
        self.assertNotIn("[stepper_x]", top)                 # an axis: homing travels and retracts
        self.assertIn("[stepper_y]\nhoming_retract_dist: 0\n", top)   # no dir_pin: no axis, reads triggered
        self.assertNotIn("[stepper_z]", top)                 # a probe's virtual endstop isn't an input

    def test_probe_inputs_read_untriggered(self):
        top = self._top()
        self.assertIn("[tools_calibrate]\npin: ^!PG11\n", top)
        self.assertIn("[probe]\npin: PG12\n", top)

    def test_a_probe_on_an_axis_endstop_is_left_alone(self):
        _write(os.path.join(self.src, "printer", "sub", "more.cfg"), "[probe]\npin: ^PG6\n")
        self.assertNotIn("[probe]", self._top())

    def test_probe_pin_inversion(self):
        self.assertEqual(prepare.invert_pin("^PC2"), "^!PC2")
        self.assertEqual(prepare.invert_pin("^!PC2"), "^PC2")
        self.assertEqual(prepare.invert_pin("tool:PA0"), "!tool:PA0")
        self.assertEqual(prepare.invert_pin("!PG12"), "PG12")

    def test_axes_from_the_steppers(self):
        cfg = prepare.cfgpins.load(os.path.join(self.src, "printer", "printer.cfg"))
        # 200 * 16 / 40 = 80 steps/mm, 342 mm of travel, starting in the middle; dir inversion kept, pull-up dropped
        self.assertEqual(prepare.axes(cfg, {"mcu", "tool"}), {"mcu": [("stepper_x", "PF13:!PF12:PG6:80:342:171")]})

    def test_zones_and_why_a_heater_is_skipped(self):
        cfg = prepare.cfgpins.Config()
        cfg.sections = {
            "extruder": {"heater_pin": "tool:PB9", "sensor_pin": "tool:PA1", "sensor_type": "T"},
            "heater_bed": {"heater_pin": "PA1", "sensor_pin": "PF3", "sensor_type": "T"},
            "heater_generic a": {"heater_pin": "PA2", "sensor_pin": "tool:PA3", "sensor_type": "T"},
            "heater_generic b": {"heater_pin": "!PA4", "sensor_pin": "PF4", "sensor_type": "T"},
            "heater_generic c": {"heater_pin": "PA5", "sensor_pin": "PF5", "sensor_type": "PT1000"},
        }
        zn, skipped = prepare.zones(cfg, {"mcu", "tool"}, {"T"})
        self.assertEqual(zn, {"tool": [("extruder", "PB9:PA1:hotend")], "mcu": [("heater_bed", "PA1:PF3:bed")]})
        self.assertEqual(skipped, ["[heater_generic a]: heater and sensor not on one simulated board",
                                   "[heater_generic b]: heater_pin is inverted; the heater model doesn't follow that",
                                   "[heater_generic c]: sensor_type 'PT1000' is not a thermistor"])

    def test_supervisord_runs_one_virtual_mcu_per_board_then_klippy_moonraker_nginx(self):
        out = self._prepare()
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(out["supervisord"])
        self.assertEqual(sorted(s for s in cp.sections() if s.startswith("program:")),
                         ["program:klippy", "program:moonraker", "program:nginx", "program:vmcu-mcu",
                          "program:vmcu-tool"])
        run = self.run_dir
        self.assertEqual(cp["program:vmcu-mcu"]["command"],
                         f"/fw/klipper.elf -I {run}/mcu.tty -E PF13:!PF12:PG6:80:342:171 -T none")
        self.assertEqual(cp["program:vmcu-tool"]["command"], f"/fw/klipper.elf -I {run}/tool.tty -E none -T PB9:PA1:hotend:104gt2:2200")
        self.assertLess(int(cp["program:vmcu-mcu"]["priority"]), int(cp["program:klippy"]["priority"]))
        self.assertIn(os.path.join(self.data, "comms", "klippy.sock"), cp["program:klippy"]["command"])
        self.assertEqual((out["heaters"], out["unheated"], out["axes"]), (["extruder"], [], {"mcu": ["stepper_x"]}))

    def test_moonraker_talks_to_klippys_socket(self):
        self._prepare()
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(os.path.join(self.data, "config", "moonraker.conf"))
        self.assertEqual(cp["server"]["klippy_uds_address"], os.path.join(self.data, "comms", "klippy.sock"))
        self.assertEqual(cp["server"]["host"], "127.0.0.1")
        self.assertIn("172.16.0.0/12", cp["authorization"]["trusted_clients"])

    def test_home_files_are_seeded(self):
        self._prepare({"printer_data/config/offset_save_file.cfg": "printer/save.cfg"})
        with open(os.path.join(self.home, "printer_data", "config", "offset_save_file.cfg")) as f:
            self.assertIn("[gcode_macro x]", f.read())

    def test_home_file_outside_home_is_refused(self):
        with self.assertRaises(ValueError):
            self._prepare({"../escape.cfg": "printer/save.cfg"})
        with self.assertRaises(ValueError):
            self._prepare({"x.cfg": "../../etc/passwd"})

    def test_rerun_replaces_the_previous_tree(self):
        self._prepare()
        stale = os.path.join(self.data, "config", "src", "stale.cfg")
        _write(stale, "x")
        self._prepare()
        self.assertFalse(os.path.exists(stale))


class Check(unittest.TestCase):
    """prepare.py --check: the drift check CI runs on the printer's config (writes nothing)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = os.path.join(tmp.name, "src")
        _write(os.path.join(self.src, "printer", "printer.cfg"), PRINTER)
        _write(os.path.join(self.src, "printer", "sub", "more.cfg"), MORE)
        self.sensors = os.path.join(tmp.name, "temperature_sensors.cfg")
        _write(self.sensors, SENSORS)

    def _check(self, extra=""):
        if extra:
            with open(os.path.join(self.src, "printer", "printer.cfg"), "a") as f:
                f.write(extra)
        return prepare.check(self.src, "printer/printer.cfg", self.sensors)

    def test_a_covered_config_passes_and_names_its_heaters(self):
        self.assertEqual(self._check(), ([], ["extruder"]))

    def test_a_new_heater_on_one_board_just_works(self):
        self.assertEqual(self._check("\n[heater_bed]\nheater_pin: PA1\nsensor_pin: PF3\nsensor_type: Generic Beta\n"),
                         ([], ["extruder", "heater_bed"]))

    def test_a_pin_the_virtual_mcu_does_not_have_fails(self):
        problems, _ = self._check("\n[fan_generic aux]\npin: tool:P1.27\n\n[output_pin x]\npin: gpio48\n")
        self.assertEqual(problems, [
            "pin tool:P1.27 ([fan_generic aux] pin): the virtual MCU has PA0..PL15 and gpio0..gpio47",
            "pin mcu:gpio48 ([output_pin x] pin): the virtual MCU has PA0..PL15 and gpio0..gpio47"])

    def test_the_pin_names_the_virtual_mcu_has(self):
        for ok in ("PA0", "PL15", "PG11", "gpio0", "gpio47"):
            self.assertRegex(ok, prepare.PIN)
        for bad in ("PM0", "PA16", "PA01", "gpio48", "P1.27", "PA"):
            self.assertNotRegex(bad, prepare.PIN)

    def test_a_heater_it_would_not_simulate_fails(self):
        problems, heaters = self._check("\n[heater_bed]\nheater_pin: PA1\nsensor_pin: tool:PA2\n"
                                        "sensor_type: Generic Beta\n\n"
                                        "[heater_generic chamber]\nheater_pin: PA3\nsensor_pin: PF3\n"
                                        "sensor_type: PT1000\n")
        self.assertEqual(problems, ["heater not simulated: [heater_bed]: heater and sensor not on one simulated board",
                                    "heater not simulated: [heater_generic chamber]: sensor_type 'PT1000' is not a "
                                    "thermistor"])
        self.assertEqual(heaters, ["extruder"])

    def test_more_axes_or_heaters_than_a_board_has_fail(self):
        extra = "".join(f"\n[heater_generic h{i}]\nheater_pin: PB{i}\nsensor_pin: PC{i}\nsensor_type: Generic Beta\n"
                        for i in range(9))
        problems, _ = self._check(extra)
        self.assertEqual(problems, ["mcu: 9 simulated heaters; a virtual MCU has at most 8"])

    def test_a_missing_thermistor_list_is_an_error(self):
        os.remove(self.sensors)
        with self.assertRaisesRegex(ValueError, "no thermistor list"):
            self._check()

    def test_cli_says_ok_or_failed(self):
        def run(*extra):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = prepare.main(["--check", "--source", self.src, "--config", "printer/printer.cfg",
                                   "--sensors", self.sensors, *extra])
            return rc, out.getvalue().splitlines()
        rc, out = run()
        self.assertEqual((rc, out[-1]), (0, "virtual-printer: check OK"))
        self._check("\n[fan_generic aux]\npin: tool:P1.27\n")
        rc, out = run()
        self.assertEqual((rc, out[-1]), (1, "virtual-printer: check FAILED"))
        self.assertFalse(os.path.exists(os.path.join(self.src, "..", "data")))


if __name__ == "__main__":
    unittest.main()
