#!/usr/bin/env bash
# Put a release of Print Preflight in platform/freecad-workbench, or check that the release named in preflight-release.json is what is there.
# SPDX-License-Identifier: GPL-3.0-or-later
#
#   platform/chain/preflight_release.sh v0.2.0      take that release: replaces the folder and preflight-release.json, and stages both. Commit them yourself
#   platform/chain/preflight_release.sh --check     compare with the release on GitHub. The last line is "preflight release: OK" (exit 0) or "... FAILED: ..." (exit 1)
#
# PREFLIGHT_FROM: another repository to take it from, for example a clone on this computer.
set -euo pipefail
fail() { echo "preflight release: FAILED: $1"; exit 1; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"; PIN="$HERE/preflight-release.json"; COPY=platform/freecad-workbench
get() { python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$PIN" "$1"; }
REPO="$(get repository)"; EXPECTS="$(get expects)"; FROM="${PREFLIGHT_FROM:-$REPO}"; cd "$ROOT"
case "${1:-}" in --check) TAG="$(get release)" ;; v[0-9]*) TAG="$1" ;; *) sed -n '2,8s/^# \{0,1\}//p' "$0"; exit 2 ;; esac
git fetch -q --depth 1 --no-tags "$FROM" "refs/tags/$TAG" || fail "$FROM has no release $TAG"
TREE="$(git rev-parse 'FETCH_HEAD^{tree}')"
if [[ "$1" == --check ]]; then
    [[ "$TREE" == "$(get tree)" ]] || fail "preflight-release.json says $(get tree), and $TAG is $TREE"
    [[ "$(git rev-parse "HEAD:$COPY")" == "$TREE" ]] || fail "$COPY differs from $TAG"
    echo "preflight release: OK"; exit 0
fi
[[ -z "$(git status --porcelain -- "$COPY")" ]] || fail "$COPY has changes that aren't committed"
git rm -rq --cached -- "$COPY"; git read-tree --prefix="$COPY/" "$TREE"
git clean -fdq -- "$COPY"; git ls-files -z -- "$COPY" | git checkout-index -fqz --stdin
printf '{\n  "repository": "%s",\n  "release": "%s",\n  "tree": "%s",\n  "expects": "%s"\n}\n' "$REPO" "$TAG" "$TREE" "$EXPECTS" >"$PIN"; git add -- "$PIN"
echo "preflight release: $TAG is in $COPY. Look at it with: git diff --cached --stat"
