#!/usr/bin/env bash
# SPIKE (vt350#224): the virtual-MCU image's entrypoint. VP_BACKEND=simulavr runs the parent image's own entrypoint
# (prepare.py, pin map, simulavr) instead, so both backends run from one image for the comparison (bench.py).
set -euo pipefail
mkdir -p "$VP_RUN"
if [ "${VP_BACKEND:-vmcu}" = simulavr ]; then
    exec /opt/virtualprinter/entrypoint.sh "$@"
fi
args=()
while (( $# )); do      # prepare.py's --map has no use here
    case $1 in --map) shift 2 ;; *) args+=("$1"); shift ;; esac
done
python3 /opt/virtualmcu/vmcu.py "${args[@]}"
exec supervisord -c "$VP_RUN/supervisord.conf"
