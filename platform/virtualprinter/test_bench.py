#!/usr/bin/env python3
"""bench.py --check's verdict and its klippy.log reading, without a printer (vt350#224).

    python3 platform/virtualprinter/test_bench.py
"""
import argparse
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402

ARGS = argparse.Namespace(gcode=["G28", "TC_GET_PROBE_POSITION"], target=200.0,
                          allow_error=["No trigger on probe after full movement"])


def run(**change):
    out = {"ready_s": 4.5, "ready_state": "ready", "host_restarts": 0, "final_state": "ready",
           "steps": [{"gcode": "G28", "s": 39.7, "error": None},
                     {"gcode": "TC_GET_PROBE_POSITION", "s": 49.2, "error": "No trigger on probe after full movement"}],
           "cold": 25.1, "heat_s": 46.0, "heat_error": None, "hold": {"s": 30, "min": 197.5, "max": 200.9},
           "log": {"timer_too_close": 0, "shutdowns": [], "lost_communication": 0, "clock_warnings": []}}
    out.update(change)
    return bench.verdict(out, ARGS)


class Verdict(unittest.TestCase):
    def test_the_virtual_mcu_run_passes(self):
        self.assertEqual(run(), [])

    def test_the_simulavr_run_fails_for_each_reason(self):
        why = run(steps=[{"gcode": "G28", "s": 22.2, "error": None},
                         {"gcode": "TC_GET_PROBE_POSITION", "s": 104.4, "error": "Probing failed due to printer shutdown"}],
                  final_state="shutdown",
                  log={"timer_too_close": 3, "shutdowns": ["MCU shutdown"], "lost_communication": 0,
                       "clock_warnings": [{"mcu": "mcu", "configured": "20", "running": "2"}]})
        self.assertEqual(why, ["TC_GET_PROBE_POSITION: Probing failed due to printer shutdown",
                               "klippy.log: timer_too_close x3", "klippy.log: shutdown: MCU shutdown",
                               "klippy.log: an MCU runs slow: {'mcu': 'mcu', 'configured': '20', 'running': '2'}",
                               "klippy shutdown at the end"])

    def test_not_ready_a_restart_a_cut_short_run_or_a_drifting_heater_fail(self):
        self.assertEqual(run(ready_s=None, ready_state="error"), ["ready error after 0 host restarts"])
        self.assertEqual(run(host_restarts=1), ["ready ready after 1 host restarts"])
        self.assertEqual(run(steps=[{"gcode": "G28", "s": 1, "error": "timeout"}]),
                         ["G28: timeout", "ran 1 of 2 G-code lines"])
        self.assertEqual(run(hold={"s": 30, "min": 190.0, "max": 201.0}), ["held 190.0..201.0, not within 5 of 200"])
        self.assertEqual(run(heat_error="timeout"), ["heating: timeout"])

    def test_a_heater_read_through_the_wrong_thermistor_fails(self):
        # a 104GT-2 on 2.2 kOhm in the config, the model's default EPCOS on 4.7 kOhm in the virtual MCU
        self.assertEqual(run(cold=42.0),
                         ["read 42.0 before heating, not within 2 of 25: wrong thermistor or pull-up"])


class Log(unittest.TestCase):
    def test_reads_klippys_timing_trouble(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "klippy.log")
            with open(p, "w") as f:
                f.write("MCU 'mcu' configured for 20Mhz but running at 2Mhz!\nTimer too close\n"
                        "Transition to shutdown state: MCU shutdown\nStats 1.0: gcodein=0\n")
            facts = bench.log_facts(p)
        self.assertEqual(facts["timer_too_close"], 1)
        self.assertEqual(facts["shutdowns"], ["MCU shutdown"])
        self.assertEqual(facts["clock_warnings"], [{"mcu": "mcu", "configured": "20", "running": "2"}])
        self.assertEqual(facts["last_stats"], "Stats 1.0: gcodein=0")


if __name__ == "__main__":
    unittest.main()
