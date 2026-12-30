#!/usr/bin/env bash
# Build Kalico's virtual MCU from a Kconfig fragment (vt350#224).
#
#   build_firmware.sh <kalico checkout> <virtual-mcu checkout> <fragment> <dest dir>
#
# Adds the virtual MCU to the Kalico tree (the virtual-mcu repo's klipper/virtual-mcu/install.sh: src/virtual, and
# one MACH_VIRTUAL choice in src/Kconfig), and fails if that changed any other tracked Kalico file. Then resolves
# the full config (make olddefconfig), checks that every setting the fragment asks for survived resolution
# (olddefconfig drops a misspelt symbol or an unmet dependency silently), builds, and copies klipper.elf,
# klipper.dict and the resolved .config to <dest>. Prints "build-firmware: OK" on success.
set -euo pipefail
kalico=$1; vmcu=$2; frag=$3; dest=$4
sh "$vmcu/klipper/virtual-mcu/install.sh" "$kalico"
changed=$(git -C "$kalico" status --porcelain --untracked-files=no | grep -v '^ M src/Kconfig$' || true)
[ -z "$changed" ] || { echo "build-firmware: install.sh changed more than src/Kconfig: $changed"; exit 1; }
out=$(mktemp -d); cfg="$out/.config"
trap 'rm -rf "$out"' EXIT
grep -E '^(CONFIG_|# CONFIG_.* is not set)' "$frag" > "$cfg"
make -C "$kalico" -s OUT="$out/" KCONFIG_CONFIG="$cfg" olddefconfig
while IFS= read -r want; do
    grep -qxF -- "$want" "$cfg" || { echo "build-firmware: Kconfig dropped '$want'"; exit 1; }
done < <(grep -E '^(CONFIG_|# CONFIG_.* is not set)' "$frag")
make -C "$kalico" -s -j"$(nproc)" OUT="$out/" KCONFIG_CONFIG="$cfg"
mkdir -p "$dest"
cp "$out/klipper.elf" "$out/klipper.dict" "$dest/"
cp "$cfg" "$dest/klipper.config"
echo "build-firmware: klipper.elf ($(wc -c < "$dest/klipper.elf") bytes)"
echo "build-firmware: OK"
