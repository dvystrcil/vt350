#!/usr/bin/env python3
"""SPIKE (vt350#224): time one G-code sequence on a running virtual printer, through klippy's API socket.

    bench.py [--sock /opt/printer_data/comms/klippy.sock] [--log /opt/printer_data/logs/klippy.log]
             [--heater extruder] [--target 200] [--hold 30] [--step-timeout 900] -- GCODE ...

Run inside the container (docker exec), straight after it starts. Prints one JSON object: seconds to "ready" (and how
many host restarts that took), each G-code's seconds and its error if any, the heat-up time to target - 3 and the
range it then held, and what klippy.log says about timing (Timer too close, shutdowns, the MCU clock warning).
Plain python3, standard library only.
"""
import argparse
import json
import re
import socket
import sys
import time


class Klippy:
    def __init__(self, path):
        self.path, self.sock, self.buf, self.next_id = path, None, b"", 1

    def connect(self, deadline):
        while time.time() < deadline:
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.connect(self.path)
                self.sock = s
                return
            except OSError:
                time.sleep(0.5)
        raise TimeoutError("no klippy socket")

    def call(self, method, params=None, timeout=30):
        rid = self.next_id
        self.next_id += 1
        self.sock.sendall(json.dumps({"id": rid, "method": method, "params": params or {}}).encode() + b"\x03")
        self.sock.settimeout(timeout)
        while True:
            while b"\x03" not in self.buf:
                chunk = self.sock.recv(65536)
                if not chunk:
                    raise ConnectionError("klippy closed the socket")
                self.buf += chunk
            msg, _, self.buf = self.buf.partition(b"\x03")
            m = json.loads(msg)
            if m.get("id") == rid:
                return m


def state(k, deadline):
    try:
        return k.call("info", {}, timeout=5).get("result", {}).get("state", "?")
    except (OSError, ConnectionError, TimeoutError, ValueError):
        k.connect(deadline)
        return "down"


def log_facts(path):
    try:
        text = open(path, errors="replace").read()
    except OSError:
        return {}
    clock = re.findall(r"MCU '([^']+)' configured for (\d+)(?:Mhz|MHz|Hz) but running at (\d+)(?:Mhz|MHz|Hz)", text)
    stats = re.findall(r"^Stats .*$", text, re.M)
    return {"timer_too_close": text.count("Timer too close"),
            "shutdowns": re.findall(r"^(?:Transition to shutdown state|MCU '[^']+' shutdown): (.*)$", text, re.M)[:5],
            "lost_communication": text.count("Lost communication"),
            "clock_warnings": [{"mcu": m, "configured": c, "running": r} for m, c, r in clock][:6],
            "last_stats": stats[-1][:600] if stats else None}


def main(argv):
    ap = argparse.ArgumentParser(prog="bench")
    ap.add_argument("--sock", default="/opt/printer_data/comms/klippy.sock")
    ap.add_argument("--log", default="/opt/printer_data/logs/klippy.log")
    ap.add_argument("--heater", default="extruder")
    ap.add_argument("--target", type=float, default=200)
    ap.add_argument("--hold", type=float, default=30)
    ap.add_argument("--ready-timeout", type=float, default=300)
    ap.add_argument("--step-timeout", type=float, default=900)
    ap.add_argument("gcode", nargs="*")
    a = ap.parse_args(argv)
    out = {"steps": []}
    t0 = time.time()
    k = Klippy(a.sock)
    deadline = t0 + a.ready_timeout
    k.connect(deadline)
    restarts, s = 0, "down"
    while time.time() < deadline:
        s = state(k, deadline)
        if s == "ready":
            break
        if s in ("shutdown", "error") and restarts < 3:
            restarts += 1
            k.call("gcode/restart", {}, timeout=10)
            time.sleep(3)
        time.sleep(0.5)
    out["ready_s"] = round(time.time() - t0, 1) if s == "ready" else None
    out["ready_state"], out["host_restarts"] = s, restarts
    if s == "ready":
        for g in a.gcode:
            t = time.time()
            try:
                r = k.call("gcode/script", {"script": g}, timeout=a.step_timeout)
                err = r.get("error", {}).get("message") if "error" in r else None
            except (TimeoutError, socket.timeout):
                err = "timeout"
            out["steps"].append({"gcode": g, "s": round(time.time() - t, 1), "error": err})
            if err == "timeout" or state(k, time.time() + 10) != "ready":
                break
        else:
            h = a.heater
            k.call("gcode/script", {"script": f"SET_HEATER_TEMPERATURE HEATER={h} TARGET={a.target:g}"})
            t = time.time()
            try:
                r = k.call("gcode/script", {"script": f"TEMPERATURE_WAIT SENSOR={h} MINIMUM={a.target - 3:g}"},
                           timeout=a.step_timeout)
                err = r.get("error", {}).get("message") if "error" in r else None
            except (TimeoutError, socket.timeout):
                err = "timeout"
            out["heat_s"], out["heat_error"] = round(time.time() - t, 1), err
            if not err:
                temps, end = [], time.time() + a.hold
                while time.time() < end:
                    q = k.call("objects/query", {"objects": {h: ["temperature"]}})
                    temps.append(q["result"]["status"][h]["temperature"])
                    time.sleep(1)
                out["hold"] = {"s": a.hold, "min": round(min(temps), 2), "max": round(max(temps), 2)}
            k.call("gcode/script", {"script": f"SET_HEATER_TEMPERATURE HEATER={h} TARGET=0"}, timeout=10)
        out["final_state"] = state(k, time.time() + 10)
    out["total_s"] = round(time.time() - t0, 1)
    out["log"] = log_facts(a.log)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
