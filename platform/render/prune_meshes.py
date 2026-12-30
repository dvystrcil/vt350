#!/usr/bin/env python3
"""Remove the meshes of old render runs; keep everything else (homelab#3258, the owner's rule of 2026-12-27).

    prune_meshes.py <renders folder> [--days 14] [--keep-newest GLOB]...            # look only
    prune_meshes.py <renders folder> [--days 14] [--keep-newest GLOB]... --apply    # remove them

A run is a folder directly in the renders folder. What goes: the <bucket>.stl files that export_meshes.py wrote for a
run older than --days. What stays: pictures, scene.json, logs, GLBs, pages, and every other file. The model gives the
meshes back: run the export again.

The meshes of an old run stay too when
  - a process has renders/<run> in its command line (a render that is still working on it);
  - it is the newest run that matches a --keep-newest pattern (the page tool goes on with that one);
  - the export can't be made again exactly: the model, an extra model or the motion groups file is gone, or was saved
    after the export began;
  - it is not a finished full export: no scene.json, no "done:" in export.log, or the two name different models (the
    exploded views, poses and studies, which have scripts of their own).

A run's age comes from the time in its name and from the newest file in it that is not a mesh, whichever is later. A
mesh's own date says nothing: one file can belong to many runs (sharemesh.py), with the date of the first.
render_full.sh notes each reuse of an export in its reused.log, so a run in use stays young.

freed_bytes counts a mesh only when its last name goes; still_shared counts the files that another run still holds.
Counts only; --names adds the runs. The last line is "prune-meshes: COMPLETE ...". Exit code: 0 fine, 1 a mesh could
not be removed, 2 wrong arguments (nothing done).
"""
import argparse, calendar, collections, fnmatch, glob, json, os, re, stat, sys, time

DAY = 86400
STAMP = re.compile(r"(20\d{6})[Tt](\d{6})")
ELAPSED = re.compile(r"^\[ *([\d.]+)s\] ", re.M)


def command_lines():
    out = []
    for p in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            with open(p, "rb") as f: out.append(f.read().replace(b"\0", b" ").decode(errors="replace"))
        except OSError: pass                         # it ended meanwhile
    return out


def last_used(run):
    """The time in the run's name or of its newest file that is not a mesh; None when there is neither."""
    times = []
    m = STAMP.search(os.path.basename(run))
    if m:
        try: times.append(calendar.timegm(time.strptime(m[1] + m[2], "%Y%m%d%H%M%S")))
        except ValueError: pass
    for d, _, fs in os.walk(run):
        times += [os.lstat(os.path.join(d, f)).st_mtime for f in fs if not f.endswith(".stl")]
    return max(times, default=None)


def remakeable(export):
    """(the meshes export_meshes.py wrote here, None), or ([], why they stay)."""
    try:
        with open(os.path.join(export, "scene.json"), encoding="utf-8") as f: scene = json.load(f)
        with open(os.path.join(export, "export.log"), encoding="utf-8", errors="replace") as f: log = f.read()
        ended = os.stat(os.path.join(export, "export.log")).st_mtime
        named = sorted([scene["model"]] + list(scene.get("extra", []))); buckets = list(scene["buckets"])
    except (OSError, ValueError, KeyError, TypeError): return [], "not_full_export"
    opened = re.findall(r"\] opened (.+)", log)
    if "] done: " not in log or sorted(map(os.path.basename, opened)) != named: return [], "not_full_export"
    began = ended - max(map(float, ELAPSED.findall(log)), default=0)
    try: same = all(os.stat(p).st_mtime < began for p in opened + [p for p in [scene.get("groups_file")] if p])
    except OSError: same = False
    if not same: return [], "model_changed"
    out = []
    for p in (os.path.join(export, k + ".stl") for k in buckets):
        try: st = os.lstat(p)
        except OSError: continue
        if stat.S_ISREG(st.st_mode): out.append(p)
    return out, None


def newest(runs, patterns):
    keep = set()
    for g in patterns:
        hit = [r for r in runs if fnmatch.fnmatchcase(os.path.basename(r), g)]
        # pages.py takes the newest folder date; the newest use is kept as well, should the two differ
        if hit: keep |= {max(hit, key=os.path.getmtime), max(hit, key=lambda r: last_used(r) or 0)}
    return keep


def meshes_to_remove(run, days, keep, kept):
    """This run's meshes that go. Counts in `kept` why others stay."""
    exports = [d for d, _, fs in os.walk(run) if any(f.endswith(".stl") for f in fs)]
    if not exports: return []
    used = last_used(run); name = re.compile(r"renders/+" + re.escape(os.path.basename(run)) + r"(?![\w.-])")
    why = "young" if used is None or time.time() - used < days * DAY else "newest_page" if run in keep else \
          "in_use" if any(name.search(c) for c in command_lines()) else None
    if why: kept[why] += 1; return []
    out = []
    for e in exports:
        files, why = remakeable(e); out += files
        if why: kept[why] += 1
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help='the folder that holds the runs; it must be named "renders"')
    ap.add_argument("--days", type=int, default=14, help="runs younger than this stay (default 14)")
    ap.add_argument("--keep-newest", action="append", default=[], metavar="GLOB", help="the newest such run stays")
    ap.add_argument("--apply", action="store_true", help="remove the meshes (default: look only)")
    ap.add_argument("--names", action="store_true", help="also print the runs")
    a = ap.parse_args(argv)
    root = os.path.realpath(a.folder)
    if os.path.basename(root) != "renders" or not os.path.isdir(root):
        print('prune-meshes: refused: not a folder named "renders"', file=sys.stderr); return 2
    if a.days < 1: print("prune-meshes: refused: --days must be 1 or more", file=sys.stderr); return 2
    runs = sorted(e.path for e in os.scandir(root) if e.is_dir(follow_symlinks=False))
    keep = newest(runs, a.keep_newest); kept = collections.Counter(); n = collections.Counter()
    gone = collections.Counter(); size = {}; links = {}     # by inode: names removed, bytes, names before
    for run in runs:                                        # each run is judged right before its meshes go
        done = 0
        for p in meshes_to_remove(run, a.days, keep, kept):
            try:
                st = os.lstat(p)
                if a.apply: os.unlink(p)
            except OSError as e:
                n["failed"] += 1; print(f"prune-meshes: a mesh could not be removed: {e.strerror}", file=sys.stderr); continue
            done += 1; gone[st.st_ino] += 1; size[st.st_ino] = st.st_size; links.setdefault(st.st_ino, st.st_nlink)
        if done:
            n["runs"] += 1; n["files"] += done
            if a.names: print(f"{'removed' if a.apply else 'would remove'} {done} meshes: {os.path.basename(run)}")
    free = [i for i in gone if gone[i] >= links[i]]
    n["freed_bytes"] = sum(size[i] for i in free); n["still_shared"] = len(gone) - len(free)
    if not a.apply: print("LOOK ONLY: nothing was removed. --apply removes the meshes.")
    print("meshes kept: " + (", ".join(f"{k}={v}" for k, v in sorted(kept.items())) or "none for a special reason") +
          "  (young, in_use, newest_page: runs; the others: export folders)")
    print(f"{n['freed_bytes'] / 1e9:.1f} GB {'freed' if a.apply else 'would be freed'}")
    print("prune-meshes: COMPLETE " + " ".join(f"{k}={n[k]}" for k in ("runs", "files", "freed_bytes", "still_shared", "failed")))
    return 1 if n["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
