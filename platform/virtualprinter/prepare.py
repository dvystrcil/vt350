#!/usr/bin/env python3
"""Set up a virtual printer's data folder before supervisord starts it (vt350#224).

    prepare.py --source /src --config cad/klipper/printer.cfg [--home-file REL=SRC ...]
    prepare.py --check --source . --config cad/klipper/printer.cfg \\
               [--sensors <Kalico's klippy/extras/temperature_sensors.cfg>]     # "virtual-printer: check OK"

Run by entrypoint.sh in the virtual-printer image. --config and each SRC are paths inside --source (the printer's
files, mounted read-only); nothing under --source is written. Each [mcu] becomes one virtual MCU: Kalico's MCU code
as a Linux process with simulated pins (Dockerfile, virtual-mcu.config), on its own pty. It takes the config's own
pin names, so the config runs unchanged. It writes:

- <data>/config/src/...      the printer's config and every file it includes, unchanged, same layout as under
                             --source
- <data>/config/printer.cfg  [include src/<config>], then each [mcu]'s serial pointed at its virtual MCU's pty, each
                             simulated heater whose sensor the model has no curve for set to the model's default
                             thermistor, each probe input that isn't an axis's endstop inverted so it reads
                             untriggered, and homing_retract_dist: 0 for an endstop with no simulated axis (see
                             top_config)
- <data>/config/moonraker.conf
- <home>/<REL>               a copy of SRC for each --home-file (e.g. a save file seeded from its template)
- the supervisord config:    one virtual MCU per [mcu], with its axes (-E) and heaters (-T), then klippy, Moonraker
                             and nginx

What the virtual MCU simulates, and how the config decides it:

- Axes (-E STEP:[!]DIR:[!]ENDSTOP:STEPS_PER_MM:LENGTH_MM:START_MM): each [stepper_*] whose step, dir and endstop pins
  are on one board. It counts the step pin's steps and reads the endstop triggered at either end of a rail of
  position_max - position_min, starting in the middle, so homing travels and retracts as on a printer. On CoreXY an
  axis is one motor (stepper_x = A = x+y), not the head's X: homing works, the trigger position isn't the head's.
- Heaters (-T HEATER:SENSOR:hotend|bed[:THERMISTOR:PULLUP]): each heater whose heater and sensor pins are on one board and whose
  sensor_type is a thermistor. The model is a first-order heater (hotend: about 200 C after 40 s, 300 C at full
  power; bed: 60 C after 150 s, 130 C) read through the heater's own sensor_type and pullup_resistor, so its config
  runs unchanged. The model has curves for the thermistors in MODEL_SENSORS and no inline_resistor: a heater with
  another one reads as the default (EPCOS 100K B57560G104F, 4.7 kOhm), and the top config sets that sensor on it.
- Any other input reads its pull-up, so a probe reads triggered (hence the inversion), and an analog pin with no
  heater reads 25 C. No TMC driver, accelerometer or Beacon answers: a config with one fails at connect.

--check writes nothing: it fails when the virtual printer no longer covers the config (drift, e.g. printer.cfg gains
a [heater_bed] on another board): a pin name the virtual MCU doesn't have, a heater it wouldn't simulate (heater and
sensor on different boards, a sensor_type that isn't a thermistor in --sensors or the config's own [thermistor]
sections, an inverted heater pin, which the model doesn't follow), or more than MAX_PER_BOARD axes or heaters on one
board. Such a heater would read a steady 25 C, and a target on it would shut the printer down. CI runs it on the
printer's config.

Generic: no printer knowledge. Plain python3, standard library only.
"""
import argparse
import os
import re
import shutil
import sys

# cfgpins.py sits next to this file in the image, and in platform/klipper in the repo (prepare.py --check, in CI)
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "klipper"))
import cfgpins  # noqa: E402

KALICO = "/opt/klipper"
KLIPPY_PYTHON = "/opt/venv/bin/python"
MOONRAKER = "/opt/moonraker/moonraker/moonraker.py"
MOONRAKER_PYTHON = "/opt/moonraker-env/bin/python"
NGINX_CONF = "/opt/virtualprinter/nginx.conf"
# Kalico's built-in thermistors ([thermistor <sensor_type>] sections)
SENSORS_CFG = KALICO + "/klippy/extras/temperature_sensors.cfg"
FIRMWARE = "/opt/virtualprinter/firmware/klipper.elf"
MOONRAKER_PORT = 7125
# The heater model's thermistors (src/virtual/thermal.c), by sensor_type: the same curves as SENSORS_CFG's
MODEL_SENSORS = {"EPCOS 100K B57560G104F": "epcos", "ATC Semitec 104GT-2": "104gt2",
                 "ATC Semitec 104NT-4-R025H42G": "104nt4", "Generic 3950": "3950",
                 "NTC 100K MGB18-104F39050L32": "mgb18"}
# What a zone that names no thermistor reads as; the pull-up is Klipper's default too
MODEL_SENSOR, MODEL_PULLUP = "EPCOS 100K B57560G104F", 4700
# src/virtual: MAX_AXES (motion.c) and MAX_ZONES (thermal.c)
MAX_PER_BOARD = 8
# Pin names the virtual MCU has (src/virtual/gpio.c): PA0..PL15 and gpio0..gpio47
PIN = re.compile(r"^(?:P[A-L](?:[0-9]|1[0-5])|gpio(?:[0-9]|[1-3][0-9]|4[0-7]))$")
# Sections whose option is a probe's input: a simulated input reads its pull-up (high), so each is inverted to read
# untriggered (top_config). Matched on the section name's first word ([tool_probe T0] too).
PROBE_PINS = {"probe": "pin", "tools_calibrate": "pin", "tool_probe": "pin"}
# Moonraker sees requests from nginx, with the viewer's address in X-Real-IP: the host through Docker's bridge
TRUSTED = ["127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "FE80::/10", "::1/128"]


def _inside(root, rel, what):
    path = os.path.normpath(os.path.join(root, rel))
    if os.path.isabs(rel) or not (path == root or path.startswith(root.rstrip(os.sep) + os.sep)):
        raise ValueError(f"{what} {rel!r}: must be relative and stay inside {root}")
    return path


def section(mcu):
    return "mcu" if mcu == "mcu" else f"mcu {mcu}"


def _num(opts, key, default):
    return float(opts.get(key, default))


def axes(cfg, mcus):
    """{mcu: [(stepper section, -E spec)]}: each [stepper_*] whose step, dir and endstop pins are on that board."""
    out = {}
    for name, opts in sorted(cfg.sections.items()):
        if not name.lower().startswith("stepper_") or not all(opts.get(k) for k in ("endstop_pin", "step_pin",
                                                                                      "dir_pin")):
            continue
        emods, echip, epin = cfgpins.split_pin(opts["endstop_pin"])
        _, schip, spin = cfgpins.split_pin(opts["step_pin"])
        dmods, dchip, dpin = cfgpins.split_pin(opts["dir_pin"])
        if echip not in mcus or not (schip == dchip == echip):
            continue
        steps = _num(opts, "full_steps_per_rotation", 200) * _num(opts, "microsteps", 16) \
            / _num(opts, "rotation_distance", 40)
        length = _num(opts, "position_max", 300) - _num(opts, "position_min", 0)
        dinv = "!" if dmods.count("!") % 2 else ""
        einv = "!" if emods.count("!") % 2 else ""
        out.setdefault(echip, []).append(
            (name, f"{spin}:{dinv}{dpin}:{einv}{epin}:{steps:g}:{length:g}:{length / 2:g}"))
    return out


def thermistors(*cfgs):
    """The sensor_type names that are thermistors: each config's [thermistor <name>] sections."""
    out = set()
    for cfg in cfgs:
        for name in cfg.sections:
            kind, _, sensor = name.partition(" ")
            if kind.lower() == "thermistor" and sensor.strip():
                out.add(sensor.strip())
    return out


def model_sensor(opts):
    """A heater's ":THERMISTOR:PULLUP" for its -T spec, or None when the model can't read as its sensor."""
    name = MODEL_SENSORS.get(opts.get("sensor_type", "").strip())
    if not name or _num(opts, "inline_resistor", 0):
        return None
    return f":{name}:{_num(opts, 'pullup_resistor', MODEL_PULLUP):g}"


def zones(cfg, mcus, sensors):
    """({mcu: [(heater section, -T spec)]}, [skipped heaters and why]). A heater is simulated when its heater_pin and
    sensor_pin are on one board, its heater pin isn't inverted and its sensor_type is a thermistor (in `sensors`)."""
    out, skipped = {}, []
    for name, opts in sorted(cfg.sections.items()):
        if not (opts.get("heater_pin") and opts.get("sensor_pin")):
            continue
        hmods, hchip, hpin = cfgpins.split_pin(opts["heater_pin"])
        _, schip, spin = cfgpins.split_pin(opts["sensor_pin"])
        sensor = opts.get("sensor_type", "").strip()
        if hchip not in mcus or schip != hchip:
            skipped.append(f"[{name}]: heater and sensor not on one simulated board")
        elif "!" in hmods:
            skipped.append(f"[{name}]: heater_pin is inverted; the heater model doesn't follow that")
        elif sensor not in sensors:
            skipped.append(f"[{name}]: sensor_type {sensor!r} is not a thermistor")
        else:
            preset = "hotend" if name.lower().startswith("extruder") else "bed"
            out.setdefault(hchip, []).append((name, f"{hpin}:{spin}:{preset}{model_sensor(opts) or ''}"))
    return out, skipped


def unsimulated_endstops(cfg, mcus, simulated):
    """Sections whose endstop_pin is an input on a board but has no simulated axis: it reads triggered from the start."""
    return sorted(name for name, opts in cfg.sections.items()
                  if opts.get("endstop_pin") and cfgpins.split_pin(opts["endstop_pin"])[1] in mcus
                  and name not in simulated)


def invert_pin(desc):
    """'^PC2' -> '^!PC2' and back: the pull-up kept, the inversion flipped (Klipper reads ^/~ before !)."""
    mods, chip, pin = cfgpins.split_pin(desc)
    pull = "".join(c for c in mods if c in "^~")
    bang = "" if mods.count("!") % 2 else "!"
    return f"{pull}{bang}{chip + ':' if chip != 'mcu' or ':' in desc else ''}{pin}"


def probe_pins(cfg, mcus, endstops=()):
    """[(section, option, inverted value)] for each probe input on a board that isn't a simulated axis's endstop."""
    taken = {cfgpins.split_pin(cfg.sections[n]["endstop_pin"])[1:] for n in endstops}
    out = []
    for name, opts in cfg.sections.items():
        option = PROBE_PINS.get(name.split()[0].lower())
        value = opts.get(option) if option else None
        if value and cfgpins.split_pin(value)[1] in mcus and cfgpins.split_pin(value)[1:] not in taken:
            out.append((name, option, invert_pin(value)))
    return sorted(out)


def _load_sensors(cfg, sensors_cfg):
    if not os.path.exists(sensors_cfg):
        raise ValueError(f"no thermistor list at {sensors_cfg} (Kalico's klippy/extras/temperature_sensors.cfg; "
                         "pass --sensors)")
    return thermistors(cfgpins.load(sensors_cfg), cfg)


def check(source, config, sensors_cfg=SENSORS_CFG):
    """(problems, simulated heaters) for the config: problems is [] when the virtual MCU has every pin the config
    uses and simulates every heater (see zones). Writes nothing."""
    source = os.path.abspath(source)
    cfg = cfgpins.load(_inside(source, config, "--config"))
    mcus = cfgpins.mcu_names(cfg)
    problems, seen = [], set()
    for u in cfgpins.pin_uses(cfg):
        if not PIN.match(u.pin) and (u.mcu, u.pin) not in seen:
            seen.add((u.mcu, u.pin))
            problems.append(f"pin {u.mcu}:{u.pin} ({u.where}): the virtual MCU has PA0..PL15 and gpio0..gpio47")
    zn, skipped = zones(cfg, mcus, _load_sensors(cfg, sensors_cfg))
    problems += [f"heater not simulated: {why}" for why in skipped]
    for kind, per in (("axes", axes(cfg, mcus)), ("heaters", zn)):
        problems += [f"{mcu}: {len(v)} simulated {kind}; a virtual MCU has at most {MAX_PER_BOARD}"
                     for mcu, v in sorted(per.items()) if len(v) > MAX_PER_BOARD]
    return problems, sorted(n for v in zn.values() for n, _ in v)


def top_config(include, mcus, run, heaters=(), probes=(), endstops=()):
    lines = ["# Generated by platform/virtualprinter/prepare.py at container start; each run replaces it.",
             "# The printer's own config, unchanged:", f"[include {include}]", "",
             "# Each MCU is a virtual MCU (a Linux process): its serial is that process's pty. A pty has no DTR line",
             "# to reset a board with, so each is reset by command (config_reset runs the process again).", ""]
    for mcu in sorted(mcus):
        lines += [f"[{section(mcu)}]", f"serial: {os.path.join(run, mcu + '.tty')}", "restart_method: command", ""]
    if heaters:
        lines += ["# The virtual MCU's heater model has no curve for these heaters' own sensors: each reads as an",
                  f"# {MODEL_SENSOR} on a {MODEL_PULLUP} ohm pull-up.", ""]
        for name in heaters:
            lines += [f"[{name}]", f"sensor_type: {MODEL_SENSOR}", f"pullup_resistor: {MODEL_PULLUP}",
                      "inline_resistor: 0", ""]
    if probes:
        lines += ["# A simulated probe input reads its pull-up, so it would read triggered from the start",
                  "# (\"Probe triggered prior to movement\"). Inverted, it reads untriggered: each probing move runs its",
                  "# full distance, as in batch mode (platform/kalisim). The printer's own config is unchanged.", ""]
        for name, option, value in probes:
            lines += [f"[{name}]", f"{option}: {value}", ""]
    if endstops:
        lines += ["# An endstop with no simulated axis reads its pull-up: triggered from the start, so a homing retract",
                  "# would never clear it. With no retract, homing ends at once, at position_endstop.", ""]
        for name in endstops:
            lines += [f"[{name}]", "homing_retract_dist: 0", ""]
    return "\n".join(lines)


def moonraker_conf(data, run):
    trusted = "\n".join("  " + t for t in TRUSTED)
    return f"""# Generated by platform/virtualprinter/prepare.py at container start.
[server]
host: 127.0.0.1
port: {MOONRAKER_PORT}
klippy_uds_address: {os.path.join(data, "comms", "klippy.sock")}

[authorization]
trusted_clients:
{trusted}
cors_domains:
  *://localhost
  *://localhost:*
  *://127.0.0.1
  *://127.0.0.1:*

[machine]
provider: supervisord_cli
supervisord_config_path: {os.path.join(run, "supervisord.conf")}
validate_service: False
validate_config: False

[file_manager]
enable_object_processing: False

[history]
"""


def supervisord_conf(mcus, data, run, firmware, ax=None, zn=None):
    ax, zn = ax or {}, zn or {}

    def program(name, command, priority=900):
        return [f"[program:{name}]", f"command={command}", "autostart=true", "autorestart=true", "startsecs=1",
                f"priority={priority}", "redirect_stderr=true", "stdout_logfile=/dev/stdout",
                "stdout_logfile_maxbytes=0", ""]

    cfg = os.path.join(data, "config", "printer.cfg")
    lines = ["; Generated by platform/virtualprinter/prepare.py at container start.",
             "[supervisord]", "nodaemon=true", "logfile=/dev/null", "logfile_maxbytes=0",
             f"pidfile={os.path.join(run, 'supervisord.pid')}", "",
             "[unix_http_server]", f"file={os.path.join(run, 'supervisor.sock')}", "",
             "[rpcinterface:supervisor]",
             "supervisor.rpcinterface_factory = supervisor.rpcinterface:make_main_rpcinterface", "",
             "[supervisorctl]", f"serverurl=unix://{os.path.join(run, 'supervisor.sock')}", ""]
    for mcu in sorted(mcus):
        args = [f"-I {os.path.join(run, mcu + '.tty')}"]
        args += [f"-E {spec}" for _, spec in ax.get(mcu, [])] or ["-E none"]
        args += [f"-T {spec}" for _, spec in zn.get(mcu, [])] or ["-T none"]
        lines += program(f"vmcu-{mcu}", f"{firmware} {' '.join(args)}", priority=100)
    lines += program("klippy", f"{KLIPPY_PYTHON} {KALICO}/klippy/klippy.py {cfg} "
                     f"-l {os.path.join(data, 'logs', 'klippy.log')} -a {os.path.join(data, 'comms', 'klippy.sock')}")
    lines += program("moonraker", f"{MOONRAKER_PYTHON} {MOONRAKER} -d {data} "
                     f"-c {os.path.join(data, 'config', 'moonraker.conf')} "
                     f"-l {os.path.join(data, 'logs', 'moonraker.log')}")
    lines += program("nginx", f"nginx -e stderr -c {NGINX_CONF} -g 'daemon off;'")
    return "\n".join(lines)


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def prepare(source, config, data, run, home, home_files, firmware=FIRMWARE, sensors_cfg=SENSORS_CFG):
    """Write the virtual printer's configs; returns {"config", "supervisord", "heaters", "unheated", "axes"}."""
    source = os.path.abspath(source)
    config_src = _inside(source, config, "--config")
    seeds = {_inside(home, rel, "--home-file"): _inside(source, src, "--home-file source")
             for rel, src in home_files.items()}
    cfg = cfgpins.load(config_src)
    mcus = cfgpins.mcu_names(cfg)
    ax = axes(cfg, mcus)
    zn, skipped = zones(cfg, mcus, thermistors(*([cfgpins.load(sensors_cfg)] if os.path.exists(sensors_cfg)
                                                  else []), cfg))
    simulated = {n for v in ax.values() for n, _ in v}
    heaters = sorted(n for v in zn.values() for n, _ in v)

    for d in ("config", "logs", "gcodes", "comms", "database"):
        os.makedirs(os.path.join(data, d), exist_ok=True)
    os.makedirs(run, exist_ok=True)
    tree = os.path.join(data, "config", "src")
    shutil.rmtree(tree, ignore_errors=True)
    top = cfgpins.copy_tree(config_src, tree)
    top_cfg = os.path.join(data, "config", "printer.cfg")
    _write(top_cfg, top_config(os.path.relpath(top, os.path.dirname(top_cfg)), mcus, run,
                               [h for h in heaters if model_sensor(cfg.sections[h]) is None],
                               probe_pins(cfg, mcus, simulated), unsimulated_endstops(cfg, mcus, simulated)))
    _write(os.path.join(data, "config", "moonraker.conf"), moonraker_conf(data, run))
    for dst, src in seeds.items():
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
    sup = os.path.join(run, "supervisord.conf")
    _write(sup, supervisord_conf(mcus, data, run, firmware, ax, zn))
    return {"config": top_cfg, "supervisord": sup, "heaters": heaters, "unheated": skipped,
            "axes": {m: [n for n, _ in v] for m, v in ax.items()}}


def main(argv):
    ap = argparse.ArgumentParser(prog="prepare", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--source", required=True, help="the printer's files (read-only)")
    ap.add_argument("--config", required=True, help="the top config, relative to --source")
    ap.add_argument("--home-file", action="append", default=[], metavar="REL=SRC",
                    help="copy SRC (relative to --source) to REL in the home folder, e.g.\n"
                         "printer_data/config/offset_save_file.cfg=cad/klipper/madmax/offset_save_file.cfg")
    ap.add_argument("--data", default=os.environ.get("VP_DATA", "/opt/printer_data"))
    ap.add_argument("--run", default=os.environ.get("VP_RUN", "/tmp/virtualprinter"))
    ap.add_argument("--home", default=os.path.expanduser("~"))
    ap.add_argument("--check", action="store_true", help="write nothing; fail if the virtual printer doesn't cover "
                    "the config (pins, heaters)")
    ap.add_argument("--sensors", default=SENSORS_CFG, help="--check: Kalico's temperature_sensors.cfg")
    a = ap.parse_args(argv)
    if a.check:
        problems, heaters = check(a.source, a.config, a.sensors)
        for p in problems:
            print(f"virtual-printer: {p}")
        if problems:
            print("virtual-printer: check FAILED")
            return 1
        print(f"virtual-printer: simulated heaters: {', '.join(heaters) or 'none'}")
        print("virtual-printer: check OK")
        return 0
    home_files = {}
    for h in a.home_file:
        rel, sep, src = h.partition("=")
        if not sep:
            ap.error(f"--home-file {h!r}: expected REL=SRC")
        home_files[rel] = src
    out = prepare(a.source, a.config, a.data, a.run, a.home, home_files)
    print(f"virtual-printer: config {out['config']}")
    for mcu, names in sorted(out["axes"].items()):
        print(f"virtual-printer: {mcu}: simulated axes: {', '.join(names)}")
    print(f"virtual-printer: simulated heaters: {', '.join(out['heaters']) or 'none'}")
    for why in out["unheated"]:
        print(f"virtual-printer: not simulated (reads a steady 25 C): {why}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except ValueError as e:
        print(f"virtual-printer: {e}")
        sys.exit(1)
