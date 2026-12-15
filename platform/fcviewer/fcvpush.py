#!/usr/bin/env python3
"""Push a file to fc-viewer as the next revision of a name, and print the links to look at it (vt350#383).

  fcvpush.py <name> <file> -m "<message>"            prints the revision's link and the overlay compare with the one before
  fcvpush.py <name> <file> <file>... -m "<message>"  several files as one revision: an fc-viewer bundle (a .zip of
                                                     them, drawn in one tree; fc-viewer 1.3.0 or later)
  fcvpush.py <name> --link A..B [--side]              prints a compare link, pushes nothing

fc-viewer keeps every push of a name as its next revision (an identical file stores nothing and answers the latest).
The server is FC_VIEWER_URL, else the values file's "fc_viewer_url" (platform/freecad/batchvalues.py), else
http://localhost:8642. Plain python 3, no packages. The same as:
  curl --data-binary @<file> "<url>/api/models/<name>?filename=<file>&message=<message>"
"""
import argparse, io, json, os, sys, urllib.error, urllib.parse, urllib.request, zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "freecad"))
import batchvalues

DEFAULT_URL = "http://localhost:8642"


def server(environ=None):
    return batchvalues.setting("fc_viewer_url", env="FC_VIEWER_URL", default=DEFAULT_URL, environ=environ).rstrip("/")


def quote(name):
    return urllib.parse.quote(name, safe="")


def push(url, name, path, message, timeout=600):
    """POST the file; the stored revision as fc-viewer returns it ({"rev": n, ..., "unchanged": true if a repeat})."""
    with open(path, "rb") as f:
        return push_bytes(url, name, os.path.basename(path), f.read(), message, timeout)


def bundle(paths):
    """fc-viewer's bundle: the files at the top level of a .zip, in this order, stored (an .FCStd is a zip already).
    No bundle.json, so each file's own groups go straight into the tree and its part paths stay as in the file:
    a revision compares with the next part by part, whatever the files are called. A fixed date makes the same
    files the same zip, so a repeat push stores nothing."""
    names = [os.path.basename(p) for p in paths]
    if len(set(names)) != len(names):
        raise SystemExit(f"fcvpush: a bundle needs distinct file names: {names}")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for p, n in zip(paths, names):
            with open(p, "rb") as f:
                z.writestr(zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0)), f.read())
    return buf.getvalue()


def push_files(url, name, paths, message, timeout=600):
    """One file as it is; several as one bundle, <name>.zip."""
    if len(paths) == 1: return push(url, name, paths[0], message, timeout)
    return push_bytes(url, name, f"{name}.zip", bundle(paths), message, timeout)


def push_bytes(url, name, filename, data, message, timeout=600):
    q = urllib.parse.urlencode({"filename": filename, "message": message})
    req = urllib.request.Request(f"{url}/api/models/{quote(name)}?{q}", data=data, method="POST",
                                 headers={"Content-Type": "application/octet-stream"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"fcvpush: HTTP {e.code} {e.read()[:300]!r}")
    except urllib.error.URLError as e:
        raise SystemExit(f"fcvpush: can't reach {url}: {e.reason} (set FC_VIEWER_URL, or the values file's fc_viewer_url)")


def link(url, name, rev=None, before=None, mode="overlay"):
    """The viewer's bookmarkable link: one revision, or before..rev compared ("overlay" or "side")."""
    if before is None: return f"{url}/#/m/{quote(name)}/{rev}"
    return f"{url}/#/m/{quote(name)}/{before}..{rev}?{mode}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("name"); ap.add_argument("file", nargs="*", help="one file, or several to push as one bundle")
    ap.add_argument("-m", "--message", default="")
    ap.add_argument("--link", help="A..B: print the compare link of two revisions, push nothing")
    ap.add_argument("--side", action="store_true", help="side by side instead of overlay")
    a = ap.parse_args(argv)
    url, mode = server(), ("side" if a.side else "overlay")
    if a.link:
        b0, b1 = a.link.split("..")
        print(link(url, a.name, int(b1), int(b0), mode)); return 0
    if not a.file: ap.error("a file to push, or --link")
    r = push_files(url, a.name, a.file, a.message)
    n = r["rev"]
    print(f"fcvpush: OK {a.name} r{n}{' (unchanged)' if r.get('unchanged') else ''}: {link(url, a.name, n)}")
    if n > 1: print(f"fcvpush: compare r{n - 1} -> r{n}: {link(url, a.name, n, n - 1, mode)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
