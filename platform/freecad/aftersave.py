# What a model pass runs once it has saved (vt350#383 AC5): a printer's own step, such as pushing the new model to
# fc-viewer, started by litelib.Pass.finish after every SAVED line. Plain python3; no FreeCAD needed.
#
# Which command, first that applies:
#   1. the setting pass_after_save (env PASS_AFTER_SAVE, or the "platform" section of the GPU_BATCH_VALUES file):
#      a command line, split like a shell would; empty = no hook at all
#   2. an executable file named after-save next to the pass script (the printer keeps its hook with its passes)
#   3. nothing
# The saved files' paths are added as arguments. The hook runs detached in its own session, with its output in a
# log, so FreeCAD ends as soon as the pass is done, and a hook that fails (no network, a server down) never
# touches the pass, whose model is already saved. By hand: run the hook with the saved model's path.
import os, shlex, subprocess

import batchvalues

HOOK_NAME = "after-save"


def command(pass_file, environ=None):
    """The hook as an argv list, or None."""
    environ = os.environ if environ is None else environ
    line = batchvalues.setting("pass_after_save", env="PASS_AFTER_SAVE", default=None, environ=environ)
    if line is not None:
        return shlex.split(line) or None
    p = os.path.join(os.path.dirname(os.path.abspath(pass_file)), HOOK_NAME)
    return [p] if os.path.isfile(p) and os.access(p, os.X_OK) else None


def outside_env(environ=None):
    """The environment without the AppImage's own entries. Run from FreeCAD's AppImage, PATH, LD_LIBRARY_PATH,
    PYTHONHOME and PYTHONPATH point into its mount ($APPDIR); the hook outlives FreeCAD, the mount goes, and its
    python3 died with "Failed to import encodings module" (lite-89, 2026-12-04). Each entry under $APPDIR goes; a
    setting left empty goes; APPDIR, APPIMAGE and the like stay (harmless)."""
    environ = dict(os.environ if environ is None else environ)
    root = environ.get("APPDIR", "").rstrip("/")
    if not root: return environ
    out = {}
    for k, v in environ.items():
        if k in ("APPDIR", "APPIMAGE", "ARGV0", "OWD"): out[k] = v; continue
        parts = v.split(":")
        kept = [x for x in parts if not (x == root or x.startswith(root + "/"))]
        if len(kept) == len(parts): out[k] = v
        elif kept: out[k] = ":".join(kept)
    return out


def start(cmd, paths, log_path, environ=None):
    """Start cmd + paths detached, output to log_path, outside the AppImage's environment; returns the pid at once.
    OSError if it can't start."""
    with open(log_path, "w") as log:
        return subprocess.Popen(list(cmd) + list(paths), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=True, close_fds=True, env=outside_env(environ)).pid
