#!/usr/bin/env python3
"""Push a file to fc-viewer as the next revision of a name, and print the links to look at it (vt350#383).

  fcvpush.py <name> <file> -m "<message>"            prints the revision's link and the overlay compare with the one before
  fcvpush.py <name> --link A..B [--side]              prints a compare link, pushes nothing

fc-viewer keeps every push of a name as its next revision (an identical file stores nothing and answers the latest).
The server is FC_VIEWER_URL, else the values file's "fc_viewer_url" (platform/freecad/batchvalues.py), else
http://localhost:8642. Plain python 3, no packages. The same as:
  curl --data-binary @<file> "<url>/api/models/<name>?filename=<file>&message=<message>"
"""
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "freecad"))
import batchvalues

DEFAULT_URL = "http://localhost:8642"


def server(environ=None):
    return batchvalues.setting("fc_viewer_url", env="FC_VIEWER_URL", default=DEFAULT_URL, environ=environ).rstrip("/")


def quote(name):
    return urllib.parse.quote(name, safe="")


def push(url, name, path, message, timeout=600):
    """POST the file; the stored revision as fc-viewer returns it ({"rev": n, ..., "unchanged": true if a repeat})."""
    q = urllib.parse.urlencode({"filename": os.path.basename(path), "message": message})
    with open(path, "rb") as f:
        req = urllib.request.Request(f"{url}/api/models/{quote(name)}?{q}", data=f.read(), method="POST",
                                     headers={"Content-Type": "application/octet-stream"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"fcvpush: HTTP {e.code} {e.read()[:300]!r}")


def link(url, name, rev=None, before=None, mode="overlay"):
    """The viewer's bookmarkable link: one revision, or before..rev compared ("overlay" or "side")."""
    if before is None: return f"{url}/#/m/{quote(name)}/{rev}"
    return f"{url}/#/m/{quote(name)}/{before}..{rev}?{mode}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("name"); ap.add_argument("file", nargs="?")
    ap.add_argument("-m", "--message", default="")
    ap.add_argument("--link", help="A..B: print the compare link of two revisions, push nothing")
    ap.add_argument("--side", action="store_true", help="side by side instead of overlay")
    a = ap.parse_args(argv)
    url, mode = server(), ("side" if a.side else "overlay")
    if a.link:
        b0, b1 = a.link.split("..")
        print(link(url, a.name, int(b1), int(b0), mode)); return 0
    if not a.file: ap.error("a file to push, or --link")
    r = push(url, a.name, a.file, a.message)
    n = r["rev"]
    print(f"fcvpush: OK {a.name} r{n}{' (unchanged)' if r.get('unchanged') else ''}: {link(url, a.name, n)}")
    if n > 1: print(f"fcvpush: compare r{n - 1} -> r{n}: {link(url, a.name, n, n - 1, mode)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
