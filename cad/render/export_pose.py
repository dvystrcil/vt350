# Headless export of one toolhead-sweep pose for Blender (render.py). Read-only: never saves the model.
#   VT350_POSE="Left:front-left, top" VT350_RENDER_OUT=<dir> \
#     $APP freecadcmd /home/dan/Code/vt350/cad/render/export_pose.py
# Uses sweep_toolhead.plan() for the groups and the pose, so the picture shows exactly what the sweep checked.
# Colours are by ROLE, not the model's own (headless has no GuiDocument colours): carried head, plate, the two
# plate-bracket variants (lite-22 and before), carriage, Beacon (lite-24), belts (the gantry part, as the sweep
# clips it), gantry, bed, frame, and the overlap volumes themselves in red.
# Left out so the cameras can see in: door, roof and side panels, insulation, camera housing, ebox envelope.
# scene.json gets "views" (close-ups on the clash), which render.py renders instead of its default views.
# Design studies (#78) may also set:
#   VT350_POSE_NOZZLE="x,y[,bed dZ]": the head named in VT350_POSE ("Left:<any name>") carried with its nozzle there;
#   VT350_POSE_ADD=<json>: [{"label", "box": [x0, y0, z0, x1, y1, z1], "color"}] solids to add (a part not modelled
#     yet), in bucket "added", checked for overlaps like the frame;
#   VT350_POSE_VIEWS=<json>: the cameras, in place of the clash close-ups.
# Stand-ins (StandInFor) are left out and the real parts drawn, as in every render.
import FreeCAD, Mesh, MeshPart, os, sys, json, time, traceback, tempfile
_HERE = os.path.dirname(os.path.abspath(__file__))   # then the checkout's code folders (vt350#122); a gpu-batch pod stages all flat in _HERE
sys.path[:0] = [_HERE] + [p for p in (os.path.join(os.path.dirname(os.path.dirname(_HERE)), d) for d in ('cad/studies', 'cad/scripts', 'platform/freecad')) if os.path.isdir(p)]
import linkgeo                                     # parts may be App::Links (vt350#195)
V = FreeCAD.Vector
POSE = os.environ.get("VT350_POSE", "Left:front-left, top")
OUT = os.environ.get("VT350_RENDER_OUT", "/tmp/vt350-pose-render")
SKIP_PATHS = {"Door (1) (1)", "Insulation: carbon felt sealed in aluminium"}
SKIP_LABEL_PREFIX = ("Roof panel", "Right side panel", "Camera housing", "Nocturne", "Ebox envelope", "Filter envelope")
os.makedirs(OUT, exist_ok=True)
logf = open(os.path.join(OUT, "export.log"), "w"); t0 = time.time()
def log(*a): logf.write(f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a) + "\n"); logf.flush()
try:
    import sweep_toolhead as sw
    head, pid = POSE.split(":", 1)
    with tempfile.TemporaryDirectory(prefix="pose-") as d:        # the plan JSON is read once, then removed
        pj = os.path.join(d, "plan.json"); sw.plan(pj); plan = json.load(open(pj))
    doc = FreeCAD.ActiveDocument
    if os.environ.get("VT350_POSE_NOZZLE"):          # a study's own pose: the head carried with its nozzle at x, y
        v = [float(x) for x in os.environ["VT350_POSE_NOZZLE"].split(",")]
        c = plan["carried"][head]; (nx, ny, nz), (tx, ty, tz) = c["nozzle"], c["T"]
        tc = (v[0] - nx + tx, v[1] - ny + ty, 0.0); th = (tc[0] - tx, tc[1] - ty, tc[2] - tz)
        dz = v[2] if len(v) > 2 else 0.0
        tr = {"bed": (0, 0, dz), "gantry": (0, tc[1], 0), "belt": (0, tc[1], 0), "carriage": tc, "head": th}
        meta = dict(what=f"{head} carried, nozzle over ({v[0]:.2f}, {v[1]:.2f}), bed dZ {dz:+.2f}",
                    nozzle=(nx + th[0], ny + th[1], nz + th[2]), bed_dz=dz, carriage=tc)
    else:
        tr = plan["poses"][head][pid]
        meta = plan["meta"][f"{head}:{pid}"]
    log("pose", POSE, meta["what"], "translations", tr)
    t = plan["tool"][head]
    role = {}                                        # name -> (bucket, colour, material, transparency, group)
    def put(names, bucket, col, mat="Default", trn=0.0, grp=None):
        for n in names: role[n] = (bucket, col, mat, trn, grp)
    for n in plan["bed"]: role[n] = ("bed", (0.25, 0.25, 0.27), "Default", 0.0, "bed")
    put(plan["gantry"], "gantry", (0.20, 0.40, 0.85), "Default", 0.0, "gantry")    # role colour, not metal
    put(plan["carriage"], "carriage", (0.18, 0.18, 0.2), "Default", 0.0, "carriage")
    put(t["head"], "head", (0.78, 0.78, 0.8), "Default", 0.0, "head")
    put(t["plate"], "plate", (0.55, 0.2, 0.7), "Default", 0.0, "head")
    put(t.get("std", []), "bracket_std", (1.0, 0.5, 0.05), "Default", 0.0, "head")
    put(t.get("alt", []), "bracket_alt", (1.0, 0.9, 0.1), "Default", 0.6, "head")
    put(plan.get("belt", []), "belt", (0.1, 0.1, 0.1), "Default", 0.0, "belt")
    clipb = {n: getattr(sw, "BELT_CLIP", None) for n in plan.get("belt", [])}
    other = [h for h in plan["heads"] if h != head][0]
    put([n for n in plan["heads"][other]], "parked_head", (0.6, 0.6, 0.62), "Default", 0.0, None)
    standin = {o.Name: o.StandInFor for o in doc.Objects if getattr(o, "StandInFor", "")}
    excl = (set(plan["exclude"]) - set(standin.values())) | {plan["tubes"][head]} | set(standin)
    buckets, moved, n_skip = {}, {}, 0
    for o in doc.Objects:
        if not linkgeo.is_leaf(o): continue          # a Part::Feature, or a link to one (vt350#195)
        if o.Name in excl: continue
        path = {p.Label for p in o.InListRecursive}
        if path & SKIP_PATHS or o.Label.startswith(SKIP_LABEL_PREFIX): n_skip += 1; continue
        bucket, col, mat, trn, grp = role.get(o.Name, ("frame", (0.62, 0.63, 0.66), "Aluminum", 0.0, None))
        if o.Label.startswith("Bowden"): bucket, col, mat = "bowden", (0.92, 0.92, 0.85), "PTFE"
        if o.Label.startswith(getattr(sw, "BEAM", "\0")): bucket, col = "beacon", (0.1, 0.35, 0.8)
        if bucket == "frame" and any(l.startswith("Toolhead slot") for l in path): bucket, col, mat = "parked_head", (0.6, 0.6, 0.62), "Default"
        if grp == "head" and o.Label.startswith("Crossbow"): bucket, col = "crossbow", (0.1, 0.55, 0.75)   # the carried head's cutter
        s = linkgeo.gshape(o)
        if clipb.get(o.Name):
            import Part
            x0, y0, z0, x1, y1, z1 = clipb[o.Name]; s = s.common(Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0)))
        if grp: s.translate(V(*tr.get(grp, (0, 0, 0))))
        moved[o.Name] = (s, grp, o.Label)
        b = buckets.setdefault(bucket, {"mesh": Mesh.Mesh(), "color": col, "material": mat, "transparency": trn, "labels": []})
        b["mesh"].addMesh(MeshPart.meshFromShape(Shape=s, LinearDeflection=0.08, AngularDeflection=0.35, Relative=False))
        b["labels"].append(o.Label)
    if os.environ.get("VT350_POSE_ADD"):            # solids a study adds (not modelled yet)
        import Part
        for a in json.load(open(os.environ["VT350_POSE_ADD"])):
            x0, y0, z0, x1, y1, z1 = a["box"]; s = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
            moved["added:" + a["label"]] = (s, None, a["label"])
            b = buckets.setdefault("added", {"mesh": Mesh.Mesh(), "color": tuple(a.get("color", (0.95, 0.45, 0.05))),
                                             "material": "Default", "transparency": 0.0, "labels": []})
            b["mesh"].addMesh(MeshPart.meshFromShape(Shape=s, LinearDeflection=0.08, AngularDeflection=0.35, Relative=False))
            b["labels"].append(a["label"]); log(f"added {a['label']}: box {a['box']}")
    # overlap volumes: carried head + carriage against everything that isn't on the head/carriage
    clash = Mesh.Mesh(); found = []
    mov = [(n, v) for n, v in moved.items() if v[1] in ("head", "carriage")]
    rest = [(n, v) for n, v in moved.items() if v[1] not in ("head", "carriage")]
    for na, (sa, ga, la) in mov:
        ba = sa.BoundBox
        for nb, (sb, gb, lb) in rest:
            if gb == "belt" and ga == "carriage": continue        # clamped in the carriage (the sweep skips it too)
            if not ba.intersect(sb.BoundBox): continue
            try: c = sa.common(sb)
            except Exception: continue
            if c.Volume > 0.01:
                found.append((c.Volume, la, lb)); clash.addMesh(MeshPart.meshFromShape(Shape=c, LinearDeflection=0.05, AngularDeflection=0.3, Relative=False))
    # belts (gantry-rigid part) against the PARKED head: the sweep checks these too (attach slide, #53)
    parked = {n for n in plan["heads"][other]}
    for na, (sa, ga, la) in [(n, v) for n, v in moved.items() if v[1] == "belt"]:
        for nb, (sb, gb, lb) in [(n, v) for n, v in moved.items() if n in parked]:
            if not sa.BoundBox.intersect(sb.BoundBox): continue
            c = sa.common(sb)
            if c.Volume > 0.01:
                found.append((c.Volume, la, lb)); clash.addMesh(MeshPart.meshFromShape(Shape=c, LinearDeflection=0.05, AngularDeflection=0.3, Relative=False))
    if found:
        buckets["clash"] = {"mesh": clash, "color": (0.95, 0.05, 0.05), "material": "Default", "transparency": 0.0, "labels": ["overlap volumes"]}
    for v, la, lb in sorted(found, reverse=True): log(f"   overlap {v:8.2f} mm3  {la} x {lb}")
    scene = {"model": f"{os.path.basename(sw.MODEL)[:-6]}-{head}-{pid.replace(', ', '-').replace(' ', '-')}.FCStd", "buckets": {}, "lights": [], "camera": None}
    for k, b in buckets.items():
        b["mesh"].write(os.path.join(OUT, k + ".stl"))
        scene["buckets"][k] = {"color": b["color"], "material": b["material"], "transparency": b["transparency"],
                               "n": len(b["labels"]), "facets": b["mesh"].CountFacets, "labels": sorted(set(b["labels"]))[:40]}
        log(f"{k}: {len(b['labels'])} solids, {b['mesh'].CountFacets} facets")
    # cameras aimed at the overlap centre
    if found:
        cc = clash.BoundBox; c = V((cc.XMin + cc.XMax) / 2, (cc.YMin + cc.YMax) / 2, (cc.ZMin + cc.ZMax) / 2)
    else:
        nz = meta["nozzle"]; c = V(nz[0], nz[1], nz[2] + 50)
    side = 1 if c.x > -245 else -1                    # look from the chamber side, toward the frame wall
    # close-ups look from OUTSIDE the joint (frame hidden), so the head doesn't hide its own bracket
    focus = dict(hide=["frame", "bed", "parked_head", "bowden"], alpha={"head": 0.12, "gantry": 0.4, "bracket_alt": 0.35})
    scene["views"] = [
        {"name": "closeup", "pos": [c.x + side * 170, c.y - 150, c.z + 70], "look": [c.x, c.y, c.z], "lens_mm": 45, **focus},
        {"name": "top", "pos": [c.x + side * 30, c.y - 40, c.z + 240], "look": [c.x, c.y, c.z], "lens_mm": 40, **focus},
        {"name": "context", "pos": [c.x - side * 420, c.y - 520, c.z + 330], "look": [c.x - side * 120, c.y + 60, c.z - 40], "lens_mm": 30},
    ]
    if os.environ.get("VT350_POSE_VIEWS"): scene["views"] = json.load(open(os.environ["VT350_POSE_VIEWS"]))
    scene["pose"] = {"pose": POSE, "what": meta["what"], "translations": tr, "overlaps": [[round(v, 2), la, lb] for v, la, lb in sorted(found, reverse=True)]}
    json.dump(scene, open(os.path.join(OUT, "scene.json"), "w"), indent=1)
    log(f"done: {len(buckets)} buckets, {len(found)} overlaps, {n_skip} solids left out for the view; centre {c}")
except Exception: log("FAILED\n" + traceback.format_exc())
finally: logf.close(); os._exit(0)
