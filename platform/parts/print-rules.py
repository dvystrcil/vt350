#!/usr/bin/env python3
"""Does every part of ours that is new or changed follow the print rules? (vt350#450; the rules: fc-print-preflight, PRINT-RULES.md)

Reads receipts; it doesn't open a model, so it needs no FreeCAD and runs in CI and in the refresh chain. A receipt is
what platform/chain/partchain.sh writes when it takes a part through the chain. It sits beside the STL:
parts/printed/<part>.stl -> parts/printed/<part>.receipt.json.

Fails (exit 1) when:
  - a part of ours has no receipt, or one made for another STL, or one with a failure in it;
  - the About Your Part answers in the receipt are incomplete (checked again here, printnote.py);
  - it starts in mid-air somewhere, and its About Your Part file only says that the slicer adds a support;
  - parts/printed/rules-known.json lists a part that has a receipt or is gone from the manifest, or (with --base-known)
    lists more than it did before.
rules-known.json: the parts designed before the rules, each with its STL's sha256. They pass until they change. The list
may only get shorter. Upstream parts (another repo in the manifest) are left alone.
What it can't see: whether those answers are true, or whether somebody edited the receipt by hand.

  python3 platform/parts/print-rules.py [--root DIR] [--base-known OLD.json]     # last line "print-rules: OK" / "FAILED"
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../freecad")]
import preflight  # noqa: E402
from print_preflight.chain import printnote  # noqa: E402
from print_preflight.chain.receipt import used  # noqa: E402

THIS_REPO = "dvystrcil/vt350"
PRINTED, KNOWN, PROFILE = "parts/printed", "parts/printed/rules-known.json", "cad/data/print-profile.json"
RUN = "send its FreeCAD project through platform/chain/partchain.sh, and commit the receipt beside the STL"


def _json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def receipt_problem(rec, sha):
    """why this receipt doesn't cover the STL with this sha256, or None"""
    if rec.get("stl_sha256") != sha: return f"its receipt is for another STL: {RUN}"
    if rec.get("fails") or rec.get("result") != "OK":
        what = "; ".join(f"{f['rule']}: {f['text']}" + (f" at {f['at']}" if f.get("at") else "") for f in rec.get("fails", []))
        return f"its receipt has failures: {what or rec.get('result')}"
    bad = printnote.problems(rec.get("note") or {})
    if bad: return f"its About Your Part file: {'; '.join(bad)}"
    n = sum(f["rule"] == "air" and f["text"].startswith("starts in mid-air") for f in rec.get("warns", []))      # the note's "support": "slicer" lets it pass on a person's own printer
    return f"{n} place(s) start in mid-air, and its About Your Part file leaves them to the slicer: build the part up to them, or write an exception that says why not" if n else None


def check(root, repo=THIS_REPO, base_known=None):
    """([problem, ...], {"ok": [...], "known": [...], "warn": [...]})"""
    known = _json(os.path.join(root, KNOWN))["parts"]; now = used(_json(os.path.join(root, PROFILE)))
    with open(os.path.join(root, PRINTED, "manifest.csv"), newline="", encoding="utf-8") as f:
        rows = {r["path"]: r["sha256"] for r in csv.DictReader(f) if r["path"] and r["repo"] == repo}
    bad, info = [], dict(ok=[], known=[], warn=[])
    for path, sha in rows.items():
        rp = os.path.join(root, PRINTED, os.path.splitext(path)[0] + ".receipt.json"); rec = None
        if os.path.isfile(rp):
            try: rec = _json(rp)
            except ValueError as e: bad.append(f"{path}: can't read its receipt: {e}"); continue
        if rec is None:
            if known.get(path) == sha: info["known"].append(path)
            elif path in known: bad.append(f"{path}: changed since the rules came in, and has no receipt: {RUN}")
            else: bad.append(f"{path}: no receipt: {RUN}")
            continue
        p = receipt_problem(rec, sha)
        if p: bad.append(f"{path}: {p}"); continue
        if path in known: bad.append(f"{path}: has a receipt now: take it off {KNOWN}"); continue
        info["ok"].append(path)
        if used(rec.get("profile") or {}) != now: info["warn"].append(f"{path}: made with other printer numbers than {PROFILE} has now")
    bad += [f"{p}: in {KNOWN}, but not a part of ours in the manifest: take it off" for p in known if p not in rows]
    if base_known is not None:
        bad += [f"{p}: added to {KNOWN} or changed there; that list may only get shorter: {RUN}" for p, s in known.items() if base_known.get(p) != s]
    return bad, info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.abspath(os.path.join(HERE, "../..")))
    ap.add_argument("--base-known", help="the list as it was before this change (CI: main's)")
    a = ap.parse_args(argv)
    bad, info = check(a.root, base_known=_json(a.base_known)["parts"] if a.base_known else None)
    for p in info["known"]: print(f"  known {p}: from before the rules, unchanged")
    for w in info["warn"]: print(f"  warn  {w}")
    for b in bad: print(f"  FAIL  {b}")
    print(f"{len(info['ok'])} with a receipt, {len(info['known'])} from before the rules, {len(bad)} problems")
    print(f"print-rules: {'FAILED' if bad else 'OK'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
