#!/usr/bin/env bash
# Repair an STL with MeshFix (stl_fix.py), in its own pinned venv, made on first use and reused after.
#
#   platform/mesh/stl_fix.sh in.stl out.stl [--scale 1000] [--keep-small] [--max-change 5] [--max-size 1]
#
# The venv: ${STL_FIX_VENV:-${XDG_CACHE_HOME:-~/.cache}/platform-mesh/venv-<hash of requirements.txt>}, built from
# requirements.txt with every wheel's sha256 checked (uv if present, else python3 -m venv + pip). A changed
# requirements.txt gets a new venv; delete old ones by hand. Prints stl_fix.py's "stl-fix: OK/FAILED" line.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REQ="$HERE/requirements.txt"
KEY="$(sha256sum "$REQ" | cut -c1-12)"
VENV="${STL_FIX_VENV:-${XDG_CACHE_HOME:-$HOME/.cache}/platform-mesh/venv-$KEY}"
if [[ ! -x "$VENV/bin/python" ]] || ! "$VENV/bin/python" -I -c "import pymeshfix, numpy" 2>/dev/null; then
    echo "stl-fix: making the MeshFix venv in $VENV (once)" >&2
    rm -rf "$VENV"; mkdir -p "$(dirname "$VENV")"
    if command -v uv >/dev/null; then
        uv venv -q --python 3.13 "$VENV" >&2
        uv pip install -q --python "$VENV/bin/python" --require-hashes -r "$REQ" >&2
    else
        python3 -m venv "$VENV" >&2
        "$VENV/bin/pip" install -q --require-hashes --no-deps -r "$REQ" >&2
    fi
fi
exec "$VENV/bin/python" -I "$HERE/stl_fix.py" "$@"
