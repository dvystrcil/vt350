# vt350#364 AC2 groundwork: which printed parts in the model still have a bore whose top prints as a bridge with no
# point (teardrop.py's own classify + missing, the printer's print-profile.json). Read-only; saves nothing.
#   VT350_MODEL=<lite-N.FCStd> $APP freecadcmd $PWD/cad/studies/teardrop_audit_fc.py
# The parts: derive_stls.py's FLAT rows (our own parts, with the print direction their pass settled), then every other
# visible part whose label says it is printed or cast, printed on its largest planar face (a guess: marked "guessed").
# Upstream parts we remixed (derive_stls' JOBS) print in the upstream orientation and keep upstream's holes: listed apart.
# Known false reading: a loop or ring drawn as short cylinder segments (the bowden arms' tip loop, r 6.2 in 3 mm pieces)
# reads as tilted bores; where the check spot falls outside the part (arms T1, T3) it reads "ok" without a point.
import FreeCAD, Part, os, sys, re, time, json
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [os.path.join(REPO, "platform", "freecad")]
import preflight
import teardrop as td
from linkgeo import gshape, is_leaf
V = FreeCAD.Vector
PROF = td.profile(os.path.join(REPO, "cad", "data", "print-profile.json"))
MODEL = os.environ.get("VT350_MODEL", os.path.expanduser("~/Documents/VT350/vt350-lite-89.FCStd"))
LOG = os.path.join(REPO, "cad", "data", "logs", "teardrop_audit.log")
t0 = time.time(); out = open(LOG, "w")
def log(*a):
    s = " ".join(str(x) for x in a); out.write(s + "\n"); out.flush(); print(s, flush=True)

# derive_stls' FLAT table, read from its source (importing it would run it)
src = open(os.path.join(REPO, "cad", "scripts", "derive_stls.py")).read()
head = src[src.index("DUCTS = "):src.index("ONLY = ")]
ns = dict(REPO=REPO, UP="", os=os)
exec(head, ns)
FLAT = ns["FLAT"]
JOB_LABELS = re.findall(r'\("([^"]+)", "([^"]+)"\),\s*\("([^"]+)", "([^"]+)"\)', src[src.index("JOBS = "):src.index("log_f = ")])

d = FreeCAD.openDocument(MODEL)
log(f"teardrop audit (vt350#364) on {os.path.basename(MODEL)}; profile {PROF}")

def find(label, group):
    if label.endswith(" *"):
        c = [o for o in d.Objects if o.Label.startswith(label[:-1]) and group in [a.Label for a in o.InListRecursive]]
    else:
        c = [o for o in d.getObjectsByLabel(label) if group in [a.Label for a in o.InListRecursive]]
    return c

def largest_face_up(s):
    f = max((x for x in s.Faces if x.Surface.__class__.__name__ == "Plane"), key=lambda x: x.Area)
    u0, u1, v0, v1 = f.ParameterRange
    n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
    return n * -1                                   # the face goes down: up is its inward normal

totals = dict(parts=0, bores=0, need=0, missing=0)
def audit(name, s, up, how):
    res = td.classify(s, up, **PROF)
    need = [r for r, c in res if c is not None]
    miss = td.missing(s, up, **PROF)
    kinds = {}
    for r, _ in res: kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    totals["parts"] += 1; totals["bores"] += len(res); totals["need"] += len(need); totals["missing"] += len(miss)
    log(f"{'MISSING' if miss else 'ok     '} {name[:86]:<86} up {tuple(round(x, 3) for x in up)} ({how}): "
        f"{len(res)} bores {kinds}, {len(need)} bridge, {len(miss)} without a point")
    for m in miss:
        log(f"          - {m['kind']} r {m['r']} len {m['length']} at {m['centre']} axis {m['axis']}")

seen = set()
log("== our own parts (derive_stls FLAT rows, the pass's print direction)")
for row in FLAT:
    (label, group) = row[2]
    up = V(*row[3]) if len(row) > 3 else None
    for o in find(label, group):
        if o.Name in seen: continue
        seen.add(o.Name)
        s = gshape(o)
        if up is None: audit(o.Label, s, largest_face_up(s), "largest face down, as derive_stls prints it")
        else: audit(o.Label, s, up, "the pass's direction")
log("== other printed or cast parts (no STL row yet: print direction guessed, largest planar face down)")
pat = re.compile(r"printed|\bcast\b|\(cast|GPL-3\.0-or-later", re.I)
for o in d.Objects:
    if o.Name in seen or not is_leaf(o) or not getattr(o, "Visibility", True) or not pat.search(o.Label): continue
    if re.search(r"felt|liner|paint|stand-in", o.Label, re.I): continue
    try:
        s = gshape(o)
        if s.isNull() or not s.Solids: continue
        seen.add(o.Name)
        audit(o.Label, s, largest_face_up(s), "guessed")
    except Exception as e:
        log(f"ERROR   {o.Label[:86]}: {e}")
log("== upstream parts we remixed (derive_stls JOBS: upstream's orientation and holes; not audited)")
for ol, og, nl, ng in JOB_LABELS: log(f"   {nl} ({ng})")
log(f"== {totals['parts']} parts, {totals['bores']} bores, {totals['need']} bridge, {totals['missing']} without a point "
    f"({time.time() - t0:.0f} s)")
