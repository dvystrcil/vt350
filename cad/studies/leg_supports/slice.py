#!/usr/bin/env python3
"""Slice the leg four ways with OrcaSlicer: as drawn without supports, with Orca's own, with ours, with today's slopes. leg_supports_fc.py makes the STLs.

  python3 cad/studies/leg_supports/slice.py <OUT>      # -> <OUT>/<way>/report.md and the g-code; the table at the end

Orca's supports: the owner's settings as far as their picture shows them (normal, snug, 30 degrees, from the bed only). Everything else is parts/slice/orca/.
"""
import importlib.util, json, os, re, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")); out = os.path.abspath(sys.argv[1])
OFF = dict(enable_support="0"); ORCA = dict(enable_support="1", support_type="normal(auto)", support_style="snug", support_threshold_angle="30", support_on_build_plate_only="1")
spec = importlib.util.spec_from_file_location("sc", os.path.join(ROOT, "platform/parts/slice-check.py")); sc = importlib.util.module_from_spec(spec); spec.loader.exec_module(sc)
PLACES = (("foot", lambda x: x < -92), ("tongue end", lambda x: x > 99.5), ("elsewhere", lambda x: -92 <= x <= 99.5)); rows = []


def hangs(stl, gcode):
    """per place: how many layers have a strand over 5 mm in air, and the longest. A support's lines, Orca's or ours, count as held"""
    segs = sc.parse_gcode(open(gcode, encoding="utf-8", errors="replace").read())["segments"]; to_stl = sc.to_stl_map(sc.stl_points(stl), [q for q in segs if not sc.is_support(q[0])])
    if isinstance(to_stl, tuple): to_stl = to_stl[0]
    if any(sc.is_support(q[0]) for q in segs):                    # for the picture: Orca's support, in the STL's coordinates
        json.dump([[to_stl(q[1], q[2], q[5]), to_stl(q[3], q[4], q[5])] for q in segs if sc.is_support(q[0])], open(os.path.join(os.path.dirname(gcode), "..", "orca-support.json"), "w"))
    out = {}
    for n, there in PLACES:
        got = [a for a in sc.air_spans([(("Sparse infill",) + tuple(q[1:])) if sc.is_support(q[0]) else q for q in segs], to_stl) if there(a[1])]; out[n] = (sum(a[3] > 5 for a in got), max([a[3] for a in got] or [0]))
    return out


for way, stl, sup in (("none", "drawn", OFF), ("orca", "drawn", ORCA), ("ours", "ours", OFF), ("slopes", "slopes", OFF)):
    d = os.path.join(out, "slice-" + way); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); p = os.path.join(d, "presets"); shutil.copytree(os.path.join(ROOT, "parts/slice/orca"), p)
    m = json.load(open(os.path.join(p, "orca.json"))); m["support_check"] = sup; json.dump(m, open(os.path.join(p, "orca.json"), "w")); src = os.path.join(d, way + ".stl"); shutil.copy(os.path.join(out, stl + ".stl"), src)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "platform/parts/slice-check.py"), src, "--orca", os.path.join(p, "orca.json"), "--max-air", "5", "--out", d], capture_output=True, text=True)
    rep = open(os.path.join(d, "report.md")).read(); c = [q.strip() for q in next(l for l in rep.splitlines() if l.startswith(f"| {way}.stl |")).split("|")]; rows.append((way, c[4], c[6], c[2], c[3], hangs(src, os.path.join(d, way + ".gcode"))))
    print(f"== {way}\n{r.stdout[-3000:]}{r.stderr[-600:]}")
for r in rows: print(f"{r[0]:<7} time {r[1]}, {r[2]} g, slicer's support {r[3]} {r[4]} cm3; layers with over 5 mm in air (longest): " + ", ".join(f"{k} {n} ({m:.1f})" for k, (n, m) in r[5].items()))
