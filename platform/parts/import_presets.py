#!/usr/bin/env python3
"""Import OrcaSlicer presets from a preset store (vt350#376), with the machine's private print-host fields blanked.

  python3 platform/parts/import_presets.py --store <git URL or path> --sets <orca.json> [--sets <sets.json> ...]
                                           [--ref <branch, tag or commit>] [--target <folder>]

The store is a git repository (bare or not) laid out as presets/<type>/<name>.json (with a <name>.info beside each,
which is not imported), type one of filament, machine, process. It is fetched read-only (depth 1) into a temp dir
that is removed afterwards; nothing is ever pushed to it. `--ref` picks the branch, tag or commit (default: main).

The sets files name the presets, each as `<type>/<name>.json` relative to the target folder:
  - `machine`, `process`, `filament`: the slicer's presets (orca.json, as slice-check.py reads it);
  - `materials[].filament` and the non-null `slot_filaments` values: a projects sets file's filaments
    (orca_projects.py's sets.json).
`--target` defaults to the first sets file's folder. Each preset is written to <target>/<type>/<name>.json.

Private fields are blanked in every preset: print_host, print_host_webui, every printhost_* key and
flashforge_serial_number (OrcaSlicer 2.5.3's physical-printer connection keys that hold an address, a credential
or a device id). A key that is present gets the empty string, as the hand-exported presets have; an absent key stays
absent. The value is replaced in place, on its own line, so the rest of the file is the store's byte for byte
(indents, key order, line endings, trailing newline), and a preset whose content is unchanged is not rewritten.
A private value that isn't a string on its own line is refused, not guessed at.

Everything is checked before anything is written: a preset the store lacks, a path outside its type folder or an
unreachable store fails with "import-presets: FAILED: ..." (exit 1) and leaves the target as it was. Otherwise it
prints one line per preset (changed or unchanged) and, last, "import-presets: OK <n> presets". Stdlib and git only.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

TYPES = ("filament", "machine", "process")
PRIVATE_KEYS = {"print_host", "print_host_webui", "flashforge_serial_number"}
PRIVATE_PREFIX = "printhost_"


class Failed(Exception):
    pass


def is_private(key):
    return key in PRIVATE_KEYS or key.startswith(PRIVATE_PREFIX)


def named_presets(sets_files):
    """the preset paths the sets files name, in order, each once"""
    out = []
    for path in sets_files:
        try:
            with open(path) as f:
                s = json.load(f)
        except (OSError, ValueError) as e:
            raise Failed(f"can't read sets file {path}: {e}")
        names = [s.get(k) for k in TYPES]
        names += [m.get("filament") for m in s.get("materials", [])]
        names += list(s.get("slot_filaments", {}).values())
        for n in names:
            if n is None:
                continue
            if not isinstance(n, str) or not valid_path(n):
                raise Failed(f"{path}: preset {n!r} is not <type>/<name>.json with type one of {', '.join(TYPES)}")
            if n not in out:
                out.append(n)
    return out


def valid_path(rel):
    parts = rel.split("/")
    return (len(parts) == 2 and parts[0] in TYPES and parts[1].endswith(".json") and parts[1] not in (".json",)
            and not parts[1].startswith("..") and "\\" not in rel)


def scrub(body, rel):
    """the preset with every private value blanked in place; the same object when there is nothing to blank"""
    try:
        text = body.decode("utf-8")
        data = json.loads(text)
    except ValueError as e:
        raise Failed(f"{rel}: not a JSON preset: {e}")
    if not isinstance(data, dict):
        raise Failed(f"{rel}: not a JSON object")
    todo = [k for k, v in data.items() if is_private(k) and v != ""]
    if not todo:
        return body
    for k in todo:
        if not isinstance(data[k], str):
            raise Failed(f"{rel}: private key {k} holds a {type(data[k]).__name__}, not a string; refusing to guess")
        line = re.compile(r'(?m)^([ \t]*"' + re.escape(k) + r'"[ \t]*:[ \t]*)"(?:[^"\\\r\n]|\\.)*"')
        hits = line.findall(text)
        if len(hits) != 1:
            raise Failed(f"{rel}: private key {k} is not on a line of its own ({len(hits)} matches); refusing to guess")
        text = line.sub(lambda m: m.group(1) + '""', text)
    got = json.loads(text)
    want = {k: ("" if k in todo else v) for k, v in data.items()}
    if got != want or list(got) != list(want):
        raise Failed(f"{rel}: blanking the private keys changed something else; refusing to write it")
    return text.encode("utf-8")


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True)


def fetch(store, ref, tmp):
    """a bare repo in tmp holding `ref` of the store, as FETCH_HEAD"""
    if os.path.exists(store):
        store = os.path.abspath(store)
    repo = os.path.join(tmp, "store.git")
    r = git("init", "-q", "--bare", repo)
    if r.returncode:
        raise Failed("git init failed: " + r.stderr.decode(errors="replace").strip())
    r = git("--git-dir", repo, "fetch", "-q", "--no-tags", "--depth", "1", "--", store, ref)
    if r.returncode:
        why = (r.stderr.decode(errors="replace").strip().splitlines() or ["git fetch failed"])[-1]
        raise Failed(f"can't fetch {ref!r} from the store: {why}")
    return repo


def read_presets(repo, names):
    r = git("--git-dir", repo, "ls-tree", "-r", "-z", "--name-only", "FETCH_HEAD", "--", "presets")
    if r.returncode:
        raise Failed("can't list the store's presets: " + r.stderr.decode(errors="replace").strip())
    have = set(r.stdout.decode().split("\0"))
    missing = [n for n in names if "presets/" + n not in have]
    if missing:
        raise Failed(f"the store has no {', '.join(missing)} (looked under presets/)")
    out = {}
    for n in names:
        r = git("--git-dir", repo, "cat-file", "blob", "FETCH_HEAD:presets/" + n)
        if r.returncode:
            raise Failed(f"can't read presets/{n}: " + r.stderr.decode(errors="replace").strip())
        out[n] = r.stdout
    return out


def write_if_changed(path, body):
    try:
        with open(path, "rb") as f:
            if f.read() == body:
                return False
    except FileNotFoundError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".import-tmp"
    with open(tmp, "wb") as f:
        f.write(body)
    os.replace(tmp, path)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--store", required=True, help="the preset store: a git URL or a local path")
    ap.add_argument("--ref", default="main", help="branch, tag or commit of the store (default: main)")
    ap.add_argument("--sets", required=True, action="append", help="a sets file naming presets (repeatable)")
    ap.add_argument("--target", help="folder the presets go to (default: the first sets file's folder)")
    a = ap.parse_args(argv)
    target = a.target or os.path.dirname(os.path.abspath(a.sets[0]))
    tmp = tempfile.mkdtemp(prefix="import-presets-")
    try:
        names = named_presets(a.sets)
        if not names:
            raise Failed("the sets files name no presets")
        presets = {n: scrub(b, n) for n, b in read_presets(fetch(a.store, a.ref, tmp), names).items()}
    except Failed as e:
        print(f"import-presets: FAILED: {e}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    changed = 0
    for n, body in presets.items():
        c = write_if_changed(os.path.join(target, n), body)
        changed += c
        print(f"{'changed  ' if c else 'unchanged'} {n}")
    print(f"{changed} changed")
    print(f"import-presets: OK {len(presets)} presets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
