#!/usr/bin/env bash
# The VT350's render clean-up (homelab#3258): the meshes of runs older than 14 days go, everything else stays. The rules
# are in platform/render/prune_meshes.py; this adds the renders folder and the public pages whose newest run stays.
#
#   cad/render/prune_renders.sh [--names]     # look only: what would go, and how much space that frees
#   cad/render/prune_renders.sh --apply       # remove them
#   cad/render/prune_renders.sh --auto        # --apply for render_full.sh, export_glb.sh and pages.py export, after a
#                                             # good run: a problem is a WARNING on stderr, never a failed render
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DOCS="${VT350_DOCS:-$HOME/Documents/VT350}"
cmd=(python3 "$HERE/../../platform/render/prune_meshes.py" "$DOCS/renders")
for p in "$HERE"/../viewer/pages/*.json; do cmd+=(--keep-newest "vt350-lite-*-$(basename "$p" .json)-pages-*"); done
if [[ "${1:-}" == "--auto" ]]; then
    timeout 120 "${cmd[@]}" --apply \
        || echo "WARNING: the clean-up of old meshes failed (exit $?); the render itself is fine. See: cad/render/prune_renders.sh" >&2
    exit 0
fi
exec "${cmd[@]}" "$@"
