# Export a named set of a FreeCAD model's parts as one coloured STEP, for an fc-lens (Ondsel Lens) instance.
#
# Run in the FreeCAD GUI (colours live in the view objects; ImportGui.export writes them, Import.export drops them:
# freecad/LESSONS.md, "A STEP's colours"), headless under xvfb:
#   FC_LENS_SRC=<model.FCStd> FC_LENS_SETS=<sets.json> FC_LENS_SET=<name> FC_LENS_OUT=<out.step> \
#     xvfb-run -a $APP platform/fc-lens/step_export.py
# Prints "fc-lens-export: OK <n> parts -> <out>" on success, "fc-lens-export: FAILED ..." otherwise.
#
# Each part is copied as a plain Part::Feature with its global shape and drawn colour, inside one App::Part per
# group named in the set, so the STEP carries the assembly tree that fc-lens shows (expand, hide, show). Plain
# copies, not App::Links: a Lens worker is FreeCAD 1.0.x, and linked documents need its paid tier.
#
# The sets file (the printer's data):
#   {"sets": {"<name>": {"groups": ["<container label>", ...],    each becomes one App::Part with its parts
#                        "parts": ["<part label>", ...],           optional: single parts, each its own App::Part
#                        "skip_containers": ["<label prefix>"],    optional: containers inside a group to leave out
#                        "skip_labels": ["<substring>"]}}}         optional: parts to leave out (e.g. "stand-in")
import os, sys, json
import FreeCAD


def say(line):
    """to the process's real stdout: in a GUI run print() goes to FreeCAD's console, whose buffer os._exit drops"""
    os.write(1, (line + "\n").encode())

# not "GROUPS": that name is a bash builtin, and `GROUPS=... cmd` passes nothing (fc-lens, 2026-12-02)
ENV = {k: os.environ.get(k) for k in ("FC_LENS_SRC", "FC_LENS_SETS", "FC_LENS_SET", "FC_LENS_OUT")}
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.getcwd(), "platform/fc-lens")
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "freecad"))
import linkgeo


def tree(o, skip_containers):
    out = [o]
    for k in (getattr(o, "Group", []) or []):
        if k.TypeId == "App::Part" and any(k.Label.startswith(p) for p in skip_containers): continue
        out += tree(k, skip_containers)
    return out


def colour(o):
    vo = linkgeo.drawn_vo(o)
    try: return tuple(vo.ShapeAppearance[0].DiffuseColor)[:3]
    except Exception: return tuple(getattr(vo, "ShapeColor", (0.8, 0.8, 0.8)))[:3]


def main():
    missing = [k for k, v in ENV.items() if not v]
    if missing: raise SystemExit(f"set {', '.join(missing)}")
    spec = json.load(open(ENV["FC_LENS_SETS"]))["sets"][ENV["FC_LENS_SET"]]
    skc, skl = spec.get("skip_containers", []), [s.lower() for s in spec.get("skip_labels", [])]
    import ImportGui
    src = FreeCAD.openDocument(ENV["FC_LENS_SRC"], hidden=True)
    lab = {}
    for o in src.Objects: lab.setdefault(o.Label, o)
    names = spec.get("groups", []) + spec.get("parts", [])
    absent = [n for n in names if n not in lab]
    if absent: raise SystemExit(f"not in the model: {absent}")
    out = FreeCAD.newDocument("fc_lens_export")
    tops, n = [], 0
    for name in names:
        part = out.addObject("App::Part", "Grp"); part.Label = name; tops.append(part)
        for o in tree(lab[name], skc):
            if not linkgeo.is_leaf(o) or any(s in o.Label.lower() for s in skl): continue
            f = out.addObject("Part::Feature", "P"); f.Shape = linkgeo.gshape(o); f.Label = o.Label
            f.ViewObject.ShapeColor = colour(o); part.addObject(f); n += 1
    if not n: raise SystemExit("the set has no parts")
    out.recompute()
    ImportGui.export(tops, ENV["FC_LENS_OUT"])
    say(f"fc-lens-export: OK {n} parts -> {ENV['FC_LENS_OUT']} ({os.path.getsize(ENV['FC_LENS_OUT']) // 1024} KiB)")


try:
    main()
except BaseException as ex:      # SystemExit too: a GUI run must still reach os._exit below
    import traceback; traceback.print_exc()
    say(f"fc-lens-export: FAILED {ex}")
    os._exit(1)
os._exit(0)      # a GUI run ends here, without FreeCAD's window (litelib.Pass does the same)
