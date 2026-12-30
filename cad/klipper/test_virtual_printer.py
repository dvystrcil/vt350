#!/usr/bin/env python3
"""The virtual printer follows printer.cfg (vt350#224): when the config gains a heater (a [heater_bed]; #15), CI fails
unless the virtual printer simulates it, and a pin the virtual MCU doesn't have fails too.

Runs prepare.py --check, as kalico-batch CI does, on a temp copy of this folder with a fake [heater_bed] added. Plain
python3, no Docker, no Kalico (a small thermistor list stands in for Kalico's temperature_sensors.cfg; CI runs the
real one on the real config):  python3 cad/klipper/test_virtual_printer.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PREPARE = os.path.join(ROOT, "platform", "virtualprinter", "prepare.py")

# The thermistors printer.cfg and the fake bed name, as in Kalico's klippy/extras/temperature_sensors.cfg
SENSORS = """\
[thermistor ATC Semitec 104GT-2]
temperature1: 20
resistance1: 126800
temperature2: 150
resistance2: 1360
temperature3: 300
resistance3: 80.65

[thermistor Generic 3950]
temperature1: 25
resistance1: 100000
beta: 3950
"""
# An Octopus Pro's bed output and its first thermistor input, neither used by printer.cfg yet
BED = """
[heater_bed]
heater_pin: {heater}
sensor_pin: PF3
sensor_type: {sensor}
min_temp: 0
max_temp: 120
control: pid
pid_Kp: 50
pid_Ki: 1
pid_Kd: 500
"""


class Drift(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.klipper = os.path.join(self.root, "cad", "klipper")
        shutil.copytree(HERE, self.klipper, ignore=shutil.ignore_patterns("__pycache__"))
        # frontend.cfg includes the front end's client config from the platform
        frontends = os.path.join("platform", "klipper", "frontends")
        shutil.copytree(os.path.join(ROOT, frontends), os.path.join(self.root, frontends))
        self.sensors = os.path.join(self.root, "temperature_sensors.cfg")
        with open(self.sensors, "w") as f:
            f.write(SENSORS)

    def _run(self, *cmd):
        r = subprocess.run([sys.executable, *cmd], capture_output=True, text=True, cwd=self.root)
        lines = r.stdout.strip().splitlines()
        return r.returncode, lines

    def prepare_check(self):
        return self._run(PREPARE, "--check", "--source", self.root, "--config", "cad/klipper/printer.cfg",
                         "--sensors", self.sensors)

    def add(self, text):
        with open(os.path.join(self.klipper, "printer.cfg"), "a") as f:
            f.write(text)

    def add_bed(self, sensor="Generic 3950", heater="PA1"):
        self.add(BED.format(sensor=sensor, heater=heater))

    def test_the_config_as_committed_passes(self):
        rc, out = self.prepare_check()
        self.assertEqual((rc, out[-1]), (0, "virtual-printer: check OK"), out)
        self.assertIn("virtual-printer: simulated heaters: extruder, extruder1", out)

    def test_a_new_heater_bed_is_simulated_with_no_map_to_regenerate(self):
        self.add_bed()
        rc, out = self.prepare_check()
        self.assertEqual((rc, out[-1]), (0, "virtual-printer: check OK"), out)
        self.assertIn("virtual-printer: simulated heaters: extruder, extruder1, heater_bed", out)

    def test_a_heater_the_virtual_printer_cant_simulate_fails(self):
        for kw, why in (({"sensor": "PT1000"}, "sensor_type 'PT1000' is not a thermistor"),
                        ({"heater": "o2s_left:PA2"}, "heater and sensor not on one simulated board"),
                        ({"heater": "!PA1"}, "heater_pin is inverted; the heater model doesn't follow that")):
            with self.subTest(**kw):
                self.setUp()
                self.add_bed(**kw)
                rc, out = self.prepare_check()
                self.assertEqual((rc, out[-1]), (1, "virtual-printer: check FAILED"), out)
                self.assertIn(f"virtual-printer: heater not simulated: [heater_bed]: {why}", out)

    def test_a_pin_the_virtual_mcu_does_not_have_fails(self):
        self.add("\n[output_pin lpc]\npin: P1.27\n")
        rc, out = self.prepare_check()
        self.assertEqual((rc, out[-1]), (1, "virtual-printer: check FAILED"), out)
        self.assertIn("virtual-printer: pin mcu:P1.27 ([output_pin lpc] pin): the virtual MCU has PA0..PL15 and "
                      "gpio0..gpio47", out)


if __name__ == "__main__":
    unittest.main()
