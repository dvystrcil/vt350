#!/usr/bin/env bash
# The VT350 as a virtual printer (vt350#224): its config on simulated boards, with Moonraker and Fluidd.
#
#   bash cad/klipper/virtual-printer.sh start    # builds, starts, waits: "virtual-printer: ready"; Fluidd at http://127.0.0.1:8080/
#   bash cad/klipper/virtual-printer.sh status   # "virtual-printer: ready"
#   bash cad/klipper/virtual-printer.sh smoke    # home, pick up T0, probe over the Zero, heat T0: "bench: OK"
#   bash cad/klipper/virtual-printer.sh stop     # "virtual-printer: stopped"
#
# The VT350's values for the generic platform/virtualprinter/virtualprinter.sh: the MCU Kconfig fragments, printer.cfg,
# MadMax's save file seeded as the batch tests seed it, and smoke's G-code. Extra options (--port N) pass through.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
cmd=${1:-}; shift || true
smoke=()
if [ "$cmd" = smoke ]; then
    # TC_GET_PROBE_POSITION over the Mellow Zero (X 175, Y -12.5; README "Nozzle offsets"): no probe touches in the
    # virtual printer, so it runs its full stroke and ends "No trigger on probe after full movement" (expected).
    # On simulavr this move shut the printer down ("Timer too close", vt350#224).
    smoke=(--allow-error "No trigger on probe after full movement" -- "G28" "G90" "G1 X175 Y175 Z10 F6000"
           "INITIALIZE_TOOLCHANGER" "T0" "G0 X175 Y-12.5 Z110 F6000" "TC_GET_PROBE_POSITION")
fi
exec bash "$root/platform/virtualprinter/virtualprinter.sh" "$cmd" \
    --kconfig "$root/cad/klipper/kconfig" --source "$root" \
    --config cad/klipper/printer.cfg \
    --home-file printer_data/config/offset_save_file.cfg=cad/klipper/madmax/offset_save_file.cfg "$@" "${smoke[@]}"
