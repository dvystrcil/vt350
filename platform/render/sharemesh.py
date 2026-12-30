"""Store an export's meshes once (homelab#3258): each full export writes the whole printer again, and most of its
buckets have not changed since an earlier run. share(out) replaces every .stl in out that equals, byte for byte, an .stl
of another run under the same "renders" folder by a hard link to it. export_meshes.py calls it at the end of an export.

- Every run folder still holds all its files. Deleting one run never takes a mesh away from another.
- A shared mesh is read-only: a script that writes it in place gets an error instead of changing both runs.
  export_meshes.py removes an old mesh before it writes a new one.
- Where a hard link is not possible (another filesystem, too many links), the new file simply stays.
- An export that is not under a folder named "renders" (a batch lane job, a work folder) is left alone.
"""
import os, stat

CHUNK = 1 << 20


def root_of(out):
    """The nearest folder named "renders" above out, or None."""
    d = os.path.dirname(os.path.realpath(out))
    while d != os.path.dirname(d):
        if os.path.basename(d) == "renders": return d
        d = os.path.dirname(d)
    return None


def meshes(folder):
    """(path, lstat) of every regular .stl in or below folder; symlinks are not followed."""
    for d, _, fs in os.walk(folder):
        for f in fs:
            if not f.endswith(".stl"): continue
            p = os.path.join(d, f)
            try: st = os.lstat(p)
            except FileNotFoundError: continue       # another run's clean-up
            if stat.S_ISREG(st.st_mode): yield p, st


def same_bytes(a, b):
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            x, y = fa.read(CHUNK), fb.read(CHUNK)
            if x != y: return False
            if not x: return True


def link(old, new):
    """Put a hard link to old in new's place if they are equal. False: they differ, or no link is possible."""
    tmp = f"{new}.share-{os.getpid()}"
    try: os.link(old, tmp)
    except OSError: return False
    try:
        if not same_bytes(tmp, new): return False    # compares what will be there with what is there
        os.chmod(tmp, stat.S_IMODE(os.lstat(tmp).st_mode) & ~0o222)
        os.replace(tmp, new)
        return True
    finally:
        if os.path.lexists(tmp): os.unlink(tmp)


def share(out):
    """(files linked, bytes saved)."""
    root = root_of(out); out = os.path.realpath(out)
    if root is None: return 0, 0
    others = {}                                      # size -> {inode: path}
    for p, st in meshes(root):
        if os.path.dirname(p) != out: others.setdefault(st.st_size, {}).setdefault(st.st_ino, p)
    n = saved = 0
    for p, st in list(meshes(out)):
        same = others.get(st.st_size, {})
        if os.path.dirname(p) != out or st.st_ino in same: continue
        if any(link(o, p) for o in same.values()): n += 1; saved += st.st_size
    return n, saved
