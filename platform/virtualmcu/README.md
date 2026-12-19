# Virtual MCU spike (vt350#224)

**A spike, not a replacement yet.** The virtual printer (`platform/virtualprinter`) runs each `[mcu]` as a simulavr
atmega644p. That board runs 10 to 25 times slower than real time. This folder tries the other way to do it: Kalico's
MCU code built as a Linux process with simulated pins (the "virtual MCU",
[pedrolamas/docker-kalico-virtual-mcu](https://github.com/pedrolamas/docker-kalico-virtual-mcu)). It then runs the
same G-code on both and compares them.

Nothing in `platform/virtualprinter` or `cad/klipper` changes. The spike image is built FROM the virtual-printer
image and changes only the boards.

## Run it

```sh
bash platform/virtualprinter/virtualprinter.sh build --kconfig cad/klipper/kconfig     # virtual-printer:local
docker build --build-arg VIRTUALPRINTER_IMAGE=virtual-printer:local -t virtual-mcu:spike platform/virtualmcu
bash platform/virtualmcu/spike.sh --source . --config cad/klipper/printer.cfg --map cad/klipper/pinmap.json \
    --home-file printer_data/config/offset_save_file.cfg=cad/klipper/madmax/offset_save_file.cfg \
    --out "$PWD/vmcu-spike"            # "spike: simulavr -> …/simulavr.json", then "spike: vmcu -> …/vmcu.json"
python3 platform/virtualmcu/test_vmcu.py                                                  # no Docker
```

`spike.sh` runs one container for each backend (`VP_BACKEND=simulavr` runs the parent image's own entrypoint). In
each one, `bench.py` talks to klippy's API socket. It waits for `ready`, then runs `G28`, `G90`,
`G1 X175 Y175 Z10 F6000`, `INITIALIZE_TOOLCHANGER`, `T0`, `G0 X175 Y-12.5 Z110 F6000` and `TC_GET_PROBE_POSITION`.
Then it heats `extruder` to 200 °C, waits for 197 °C, and records the range for 30 s. Next to the JSON, it saves the
container log and klippy.log.

## What `vmcu.py` does differently from `prepare.py`

- **No pin map.** The virtual MCU takes STM32 pin names, so the config is copied with its pins unchanged.
- **Axes:** one `-E STEP:[!]DIR:[!]ENDSTOP:STEPS_PER_MM:LENGTH_MM:START_MM` for each `[stepper_*]` that has its
  endstop on that board. The length is `position_max − position_min`, and the start is the middle. For the VT350
  that is X 342 mm, Y 442.62 mm and Z 354.43 mm (at 80, 80 and 400 steps/mm). The endstop reads triggered at either
  end of the rail. So homing travels a real distance, with its retract and second touch, and needs no
  `homing_retract_dist: 0`.
- **Heaters:** one `-T HEATER:SENSOR:hotend|bed` for each heater whose heater and sensor are on the same board
  (`extruder` on `o2s_left`, `extruder1` on `o2s_right`).
- **The model's thermistor is fixed:** an EPCOS 100K B57560G104F on a 4.7 kΩ pull-up. The top config sets each
  simulated heater's `sensor_type`, `pullup_resistor` and `inline_resistor` to that. The VT350's own config
  (ATC Semitec 104GT-2, 2.2 kΩ) is unchanged. Without this override, Kalico reads about 42 °C at ambient.
- **Gone:** the verify_heater ×30 stretch, `heatsim.py`, `reset_watch.py` (`config_reset` re-execs the process) and
  the 5 s connect-window retries.
- **Kept:** the probe input (`[tools_calibrate] pin: ^PG11`) is still inverted, because a pin that isn't an axis's
  endstop reads its pull-up. The model's own probe triggers at Z=0 on the Z axis's endstop pin only.

## Results (2026-12-18, the owner's laptop, Kalico 991e182, virtual MCU b9833be)

| | simulavr | virtual MCU |
|---|---|---|
| klippy `ready` after start | 13.5 s | 4.5 s |
| MCU clock | "configured for 20Mhz but running at 2Mhz!" (all three boards) | 20 MHz (freq=19999913) |
| `G28` | 22.2 s, but the endstops read triggered from the start, so nothing really homes | 39.7 s of real travel: X 171 mm and Y about 390 mm at 50 mm/s, Z 177 mm at 8 mm/s, with retracts |
| `T0` (dock pick-up) | 48.1 s | 4.0 s |
| `G0 X175 Y-12.5 Z110` | 16.0 s | 1.3 s |
| `TC_GET_PROBE_POSITION` | **MCU shutdown: "Timer too close"** after 104 s | full probing stroke, 49.2 s, then "No trigger on probe after full movement" (expected: no probe touches) |
| Heat `extruder` to 197 °C | not reached (printer shut down) | 46.0 s |
| Hold at 200 °C for 30 s | — | 197.5 to 200.9 °C |
| "Timer too close" / shutdowns | 3 / 1 | 0 / 0 |
| Two printers at once | known to fail ("Timer too close", 2026-11-19) | both identical to a single run, 0 errors |

## What doesn't fit (yet)

- **CoreXY:** the model counts one stepper's steps as one rail. `stepper_x` is the A motor (x+y), so its endstop
  triggers on A's travel, not on X. Homing X, then Y, works, because each homing move ends on its own motor's rail
  end. But the "position" where an endstop triggers isn't the head's real X or Y. That is fine for exercising
  macros, and no use for checking positions.
- **No TMC drivers, accelerometers or Beacon** (simulavr has none either). The VT350's config has no `[tmc*]` yet. When
  stage #15 adds them, the virtual printer has to drop them, as with simulavr.
- **It changes Kalico's tree:** `install.sh` adds `src/virtual` and one `MACH_VIRTUAL` choice to `src/Kconfig`. The
  Dockerfile checks that `src/Kconfig` is the only tracked file it changed. (Earlier commits patched `src/stepper.c`.
  cf4f799 dropped that for the virtual MCU's own `timer.c`, which hides a late wake-up from the MCU.)
- **Licence:** the repo is MIT, and its `src/virtual` files say GPL-3.0 (as Kalico). Both are fine for us.
- **Pinning:** the spike pins the commit only. A real switch would also pin the tree sha256, as simulavr is pinned,
  and add it to `cad/tools.md` and the health review.

## If it's adopted

`platform/virtualprinter` would build the virtual MCU in place of simulavr's firmware and `pysimulavr`. `prepare.py`
would write `-E`/`-T` options in place of the pin map and `heaters-<mcu>.json`. Then `pinmap.py` (for the virtual
printer), `heatsim.py`, `reset_watch.py`, the verify_heater stretch, the restart-on-connect loop in
`virtualprinter.sh` and the simulavr pins in `health-review.yml` and `repin-virtualprinter.yml` would all go. That
is a separate PR, after the owner decides.
