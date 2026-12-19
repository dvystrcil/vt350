#!/usr/bin/env bash
# SPIKE (vt350#224): run the same G-code on the virtual printer with each backend (simulavr, then the virtual MCU)
# and save bench.py's JSON for each.
#
#   bash platform/virtualmcu/spike.sh --source DIR --config REL --map REL [--home-file REL=SRC ...] \
#       [--backends "simulavr vmcu"] [--out DIR] [--image TAG]
#
# Builds nothing: build virtual-printer:local (virtualprinter.sh build) and this image first (see Dockerfile).
# Each run is its own container, no port published. Prints "spike: <backend> -> <file>".
set -euo pipefail
image=virtual-mcu:spike; out=${TMPDIR:-/tmp}/vmcu-spike; backends="simulavr vmcu"
source=; config=; map=; home=()
while (( $# )); do
    case $1 in
        --source) source=$(cd "$2" && pwd); shift 2 ;;
        --config) config=$2; shift 2 ;;
        --map) map=$2; shift 2 ;;
        --home-file) home+=(--home-file "$2"); shift 2 ;;
        --backends) backends=$2; shift 2 ;;
        --out) out=$2; shift 2 ;;
        --image) image=$2; shift 2 ;;
        *) echo "spike: unknown option $1"; exit 2 ;;
    esac
done
mkdir -p "$out"
SEQ=("G28" "G90" "G1 X175 Y175 Z10 F6000" "INITIALIZE_TOOLCHANGER" "T0"
     "G0 X175 Y-12.5 Z110 F6000" "TC_GET_PROBE_POSITION")
for b in $backends; do
    name=vmcu-spike-$b-$(basename "$out")
    docker rm -f "$name" > /dev/null 2>&1 || true
    docker run -d --rm --name "$name" -e VP_BACKEND="$b" -v "$source:/src:ro" "$image" \
        --source /src --config "$config" --map "$map" "${home[@]}" > /dev/null
    docker exec "$name" python3 /opt/virtualmcu/bench.py -- "${SEQ[@]}" > "$out/$b.json" || true
    docker logs "$name" > "$out/$b.container.log" 2>&1 || true
    docker cp "$name:/opt/printer_data/logs/klippy.log" "$out/$b.klippy.log" > /dev/null 2>&1 || true
    docker stop "$name" > /dev/null 2>&1 || true
    echo "spike: $b -> $out/$b.json"
done
