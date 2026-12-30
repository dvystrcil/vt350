# SPDX-License-Identifier: GPL-3.0-or-later
"""Finds Print Preflight (https://github.com/dvystrcil/fc-print-preflight), whose print chain our part scripts use. Import it once, with
platform/freecad on the path, before the first module of the chain:

    import preflight
    import teardrop as td, printchamfer          # the short names, NAMES below
    from print_preflight.chain import receipt    # everything else

It takes the folder PRINT_PREFLIGHT names, else fc-print-preflight beside this checkout. platform/chain/preflight-release.json names the
release we expect: an older one stops the script; a newer one runs, and a line on stderr names it. CI takes exactly that release.

    python3 platform/freecad/preflight.py                # prints the folder, for shell scripts
    python3 platform/freecad/preflight.py --get DIR      # clones the expected release into DIR and prints it, for CI
"""
import importlib, importlib.abc, importlib.util, json, os, re, subprocess, sys

NAMES = ("floating", "meshcheck", "printchamfer", "printnote", "teardrop", "builtin_support", "paramdoc")
_ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "../.."))
with open(os.path.join(_ROOT, "platform/chain/preflight-release.json"), encoding="utf-8") as _f: _PIN = json.load(_f)
EXPECTS, REPOSITORY = _PIN["expects"], _PIN["repository"]


def _numbers(v): return tuple(int(n) for n in v.lstrip("v").split("."))


def find():
    """Print Preflight's folder; an ImportError that says what to do when it isn't there or is too old"""
    home = os.path.realpath(os.environ.get("PRINT_PREFLIGHT") or os.path.join(_ROOT, "../fc-print-preflight"))
    try:
        with open(os.path.join(home, "package.xml"), encoding="utf-8") as f: has = re.search(r"<version>\s*([\d.]+)", f.read())[1]
    except (OSError, TypeError):
        raise ImportError(f"no Print Preflight in {home}. Get it: git clone {REPOSITORY} {os.path.join(os.path.dirname(_ROOT), 'fc-print-preflight')} (or name its folder in PRINT_PREFLIGHT)") from None
    if _numbers(has) < _numbers(EXPECTS): raise ImportError(f"Print Preflight in {home} is {has}, and this checkout needs {EXPECTS} or newer. Update it: git -C {home} pull")
    if _numbers(has) > _numbers(EXPECTS): print(f"preflight: Print Preflight {has} from {home} (this checkout names {EXPECTS})", file=sys.stderr)
    return home


def file(name):
    """the path of a chain module's file, for a cache that depends on its code"""
    return os.path.join(HOME, "print_preflight/chain", name + ".py")


class _Names(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """`import teardrop` gives print_preflight.chain.teardrop itself, not a second copy of it, whatever else is on the path"""
    def find_spec(self, name, path=None, target=None): return importlib.util.spec_from_loader(name, self) if name in NAMES else None

    def create_module(self, spec): m = importlib.import_module("print_preflight.chain." + spec.name); self.own = m.__spec__; return m

    def exec_module(self, module): module.__spec__ = self.own       # the import system put the short name's there


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--get"]:
            home = os.path.abspath(sys.argv[2]); subprocess.run(["git", "-c", "advice.detachedHead=false", "clone", "-q", "--depth", "1", "--branch", EXPECTS, REPOSITORY, home], check=True); print(home)
        else: print(find())
    except (ImportError, subprocess.CalledProcessError) as e: sys.exit(f"preflight: {e}")
else:
    HOME = find()
    if HOME not in sys.path: sys.path.insert(0, HOME)
    sys.meta_path.insert(0, _Names())
