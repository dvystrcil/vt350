# FreeCAD GUI script: export a working copy as meshes for Blender (platform/render/render.py).
#   VT350_MODEL = .FCStd to read (default: the current working copy), VT350_RENDER_OUT = output folder,
#   VT350_EXTRA = more .FCStd files in the same global frame, ':'-separated (e.g. vt350-ebox.FCStd, lite-19),
#   VT350_COLOURS = colour map (default cad/render/colours.json; "none" = the model's own colours only).
#   VT350_GROUPS = a motion groups file (cad/motion/play.py's, vt350#135 AC4; platform/render/groups.py): each moving
#     group's parts go in buckets of their own, "<group>__<key>", with "group" in scene.json, so render.py --frames
#     can move them; "clip" parts are exported cut to their box, "hide" parts are left out. Unset: as before.
# Writes one binary STL per bucket in global coordinates (mm) and scene.json describing each bucket (colour,
# FreeCAD material card, labels, colour-map role), plus the camera / LED positions found in the model. A part the
# colour map gives a role goes in that role's bucket (#38). The rest bucket by (material, model colour) as before.
# Also writes each model's per-part box index beside it, <model>.parts.json (platform/freecad/part_index.py, #90),
# unless it is fresh; a failure there is logged as "index: FAILED" and does not fail the export.
# Stand-ins (vt350#195 AC3): an object with a StandInFor property (a Part::Feature or a Mesh::Feature) is a cheap shape the
# GUI shows in place of a hidden real part (named by it). The export walks the real part, hidden or not (its bucket, role
# and motion group), never the stand-in (colours.standin_skip). RENDER_STANDINS=1, a quicker preview, draws the real part
# with its stand-in's geometry (colours.standin_source). Every other part follows its visibility, as before.
# Visibility flags (colours.json "visibility", user 2026-11-15): a flagged part goes in a bucket of its own,
# "vis_<tag>__<key>", with "vis" in scene.json and the rules in scene["visibility"]; render.py hides it per view.
# Writes colour-audit.txt (vt350#91): every part the colour map matched no rule for, whatever its material, grouped
# by group path and material with counts (colours.audit). From the full part list: scene.json keeps 40 labels a bucket.
# Part selection (vt350#220, the 3D viewer): RENDER_SELECT = a selection file (platform/viewer/rules.py): only the parts
# it includes are exported, each moved by its rule's "move" if any (a parked head onto the gantry carriage), and
# scene.json gets "parts", every exported part's label, group path and bucket, for the licence check. Unset: as before.
# Meshes that equal another run's, under the same "renders" folder, are stored once (hard links, sharemesh.py,
# homelab#3258). So a mesh already in OUT is removed before the new one is written: Mesh.write truncates the file it
# finds, which through a hard link would rewrite the other run too.
# Never saves the model.
import FreeCAD, Part, Mesh, MeshPart, os, json, time, traceback, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # colours.py sits next to this script (laptop or a gpu-batch pod)
_UP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # platform/, or a pod's job dir
sys.path[:0] = [os.path.join(_UP, "freecad"), os.path.join(_UP, "scripts")]   # linkgeo.py: platform/freecad, or scripts/
import linkgeo                                     # parts may be App::Links to one stored shape (vt350#195)
import colours
import logos                                       # Voron logos: orange, white inset (shared with export_exploded.py)
MODEL = os.environ.get("VT350_MODEL", "/home/dan/Documents/VT350/vt350-lite-16.FCStd")
OUT = os.environ.get("VT350_RENDER_OUT", "/tmp/claude-1000/-home-dan-Code/49170e9e-d71c-4cd7-8f69-23f113691ee5/scratchpad/render")
EXTRA = [p for p in os.environ.get("VT350_EXTRA", "").split(":") if p]
STANDINS = os.environ.get("RENDER_STANDINS") == "1"   # draw real parts with their stand-ins' geometry (a quick preview)
CMAP = None if os.environ.get("VT350_COLOURS") == "none" else colours.load(os.environ.get("VT350_COLOURS", colours.MAP_FILE))
class STATIC:                                      # no motion groups (as groups.Assign(None), without importing it:
    bucket = staticmethod(lambda name, key: (key, None))   # the batch lane's vt350-render chain stages no groups.py)
    hidden = staticmethod(lambda name: False); clip = staticmethod(lambda name: None)
GROUPS = STATIC
SEL = None
if os.environ.get("RENDER_SELECT"):                # a part selection (vt350#220); rules.py: platform/viewer, or flat in a pod
    sys.path[:0] = [os.path.join(_UP, "viewer")]
    import rules
    SEL = rules.load_selection(os.environ["RENDER_SELECT"])
if os.environ.get("VT350_GROUPS"):                 # motion groups -> buckets (vt350#135 AC4)
    import groups
    GROUPS = groups.Assign(json.load(open(os.environ["VT350_GROUPS"])))
os.makedirs(OUT, exist_ok=True)
logf = open(os.path.join(OUT, "export.log"), "w"); t0 = time.time()
def log(*a): logf.write(f"[{time.time() - t0:7.1f}s] " + " ".join(str(x) for x in a) + "\n"); logf.flush()
try:
    buckets, scene = {}, {"model": os.path.basename(MODEL), "extra": [os.path.basename(p) for p in EXTRA], "buckets": {},
                          "lights": [], "camera": None, "roles": CMAP["roles"] if CMAP else {}}
    hidden = 0; seen = []; n_role = {}; n_motion = {"hide": 0, "clip": 0, "moving": 0}; n_vis = {}
    scene["visibility"] = CMAP.get("visibility", []) if CMAP else []
    if os.environ.get("VT350_GROUPS"): scene["groups_file"] = os.environ["VT350_GROUPS"]
    if SEL: scene["select_file"] = os.path.basename(os.environ["RENDER_SELECT"]); scene["parts"] = []; scene["moves"] = {}
    for path_ in [MODEL] + EXTRA:
      doc = FreeCAD.openDocument(path_); log("opened", path_)
      G = GROUPS if path_ == MODEL else STATIC     # the groups name MODEL's objects; an extra file's may reuse a Name
      leaves = {o.Name: o for o in doc.Objects if linkgeo.is_leaf(o)}
      par = linkgeo.group_parents(doc.Objects)    # innermost container: the same paths as the part index (#220)
      by_real = {o.StandInFor: o for o in doc.Objects if getattr(o, "StandInFor", "")}   # stand-ins, shapes or meshes (#195)
      real = set(by_real)
      if real: log(f"stand-ins: {len(real)}, drawing the {'stand-ins' if STANDINS else 'real parts'}")
      def gpath(o):
          return " / ".join(linkgeo.group_path(o, par))
      for o in leaves.values():
        vo = o.ViewObject if FreeCAD.GuiUp else None
        tgt = linkgeo.link_target(o)                 # a link shows its target's colour and material
        if colours.standin_skip(o.Name, vo is None or vo.isVisible(), getattr(o, "StandInFor", ""), real):
            hidden += 1; continue
        if G.hidden(o.Name): n_motion["hide"] += 1; continue
        if EXTRA and o.Label.startswith(("Ebox envelope", "Filter envelope", "EMU envelope")): continue   # placeholders for vt350-ebox / vt350-filter / vt350-emu merged in (lite-19, lite-27, lite-55)
        mv = None
        if SEL:                                      # a part selection (vt350#220): only what it includes
            keep, mv = SEL.pick(o.Label, rules.split_path(gpath(o)))
            if not keep: continue
            if mv and mv not in scene["moves"]:      # measured once: "from"'s box onto "to"'s (two copies of one part)
                bx = lambda n: (lambda b: [b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax])(linkgeo.gshape(doc.getObject(n)).BoundBox)
                m_ = SEL.moves[mv]; scene["moves"][mv] = dict(m_, by=rules.translation(bx(m_["from"]), bx(m_["to"])))
                log(f"move {mv}: {m_['from']} -> {m_['to']} by {[round(v, 3) for v in scene['moves'][mv]['by']]}")
        if any(o2.isDerivedFrom('Part::Feature') and o2.Name in leaves for o2 in o.InList if o2.TypeId != 'App::Part'):
            continue    # consumed by a feature that is itself a leaf
        try:
            avo = linkgeo.drawn_vo(o) if vo is not None else None    # a link: its target's, not its own undrawn default
            col = tuple(round(c, 2) for c in avo.ShapeAppearance[0].DiffuseColor[:3]) if avo else (0.7, 0.7, 0.7)
            tr = round(avo.Transparency / 100, 2) if avo else 0.0
        except Exception: col, tr = (0.7, 0.7, 0.7), 0.0
        mat = getattr(getattr(tgt, 'ShapeMaterial', None), 'Name', '') or 'Default'
        key = f"{re.sub('[^A-Za-z0-9]+', '_', mat)}__{int(col[0]*100):02d}_{int(col[1]*100):02d}_{int(col[2]*100):02d}_t{int(tr*100)}"
        role = None
        if o.Label.startswith("LED channel"): key = "LED_emitter"
        elif CMAP:
            gp = gpath(o); seen.append((o.Label, gp, mat))   # the audit's input: every part the map is asked about
            role = colours.role_of(CMAP, o.Label, gp, mat)
            if role: key = f"role_{role}_t{int(tr*100)}"; n_role[role] = n_role.get(role, 0) + 1
        tag = colours.vis_tag(CMAP, o.Label, gpath(o)) if CMAP else None
        if tag: key = f"vis_{tag}__{key}"; n_vis[tag] = n_vis.get(tag, 0) + 1
        key, grp = G.bucket(o.Name, key)
        if grp: n_motion["moving"] += 1
        b = buckets.setdefault(key, {"mesh": Mesh.Mesh(), "color": col, "material": mat, "transparency": tr, "labels": [],
                                     "role": role, "group": grp, "vis": tag})
        sn = colours.standin_source(o.Name, {k: v.Name for k, v in by_real.items()}, STANDINS)
        if SEL: scene["parts"].append({"label": o.Label, "path": gpath(o), "bucket": key, **({"move": mv} if mv else {})})
        if sn and linkgeo.is_mesh(by_real[o.Name]):   # a mesh stand-in (or a link to one): its triangles, in the real part's bucket
            m_ = linkgeo.gmesh(by_real[o.Name])
            if mv: m_ = m_.copy(); m_.translate(*scene["moves"][mv]["by"])
            b["mesh"].addMesh(m_); b["labels"].append(o.Label); continue
        src = by_real[o.Name] if sn else o           # a shape stand-in (the springs' tubes) stands in for the shape
        s = linkgeo.gshape(src)
        if mv: s = s.copy(); s.translate(FreeCAD.Vector(*scene["moves"][mv]["by"]))
        cb = G.clip(o.Name)
        if cb:                                       # a belt loop: only the part that moves rigidly (player.py's clip)
            x0, y0, z0, x1, y1, z1 = cb; s = s.common(Part.makeBox(x1 - x0, y1 - y0, z1 - z0, FreeCAD.Vector(x0, y0, z0)))
            n_motion["clip"] += 1
        lg = logos.split(o.Label, s) if CMAP else None
        if lg:                                       # the inset goes to the printed (white) role's bucket
            ib = buckets.setdefault(G.bucket(o.Name, f"role_printed_t{int(tr*100)}")[0],
                                    {"mesh": Mesh.Mesh(), "color": col, "material": mat, "transparency": tr,
                                     "labels": [], "role": "printed", "group": grp})
            ib["mesh"].addMesh(MeshPart.meshFromShape(Shape=Part.Compound(lg[0]),
                               LinearDeflection=0.08, AngularDeflection=0.35, Relative=False))
            ib["labels"].append(o.Label + " (logo inset)"); s = Part.Compound(lg[1])
            log(f"logo {o.Label}: {len(lg[0])} inset faces white, {len(lg[1])} {role}")
        b["mesh"].addMesh(MeshPart.meshFromShape(Shape=s, LinearDeflection=0.08, AngularDeflection=0.35, Relative=False))
        b["labels"].append(o.Label)
        if o.Label.startswith("LED channel"):
            bb = s.BoundBox; scene["lights"].append({"label": o.Label, "bbox": [bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax]})
        if o.Label == "Nocturne lens":
            pl = linkgeo.gplace(o); d = pl.Rotation.multVec(FreeCAD.Vector(0, 0, 1))
            scene["camera"] = {"pos": [pl.Base.x, pl.Base.y, pl.Base.z], "dir": [d.x, d.y, d.z], "fov_diag_deg": 96.0, "aspect": 16 / 9}
    for k, b in buckets.items():
        stl = os.path.join(OUT, k + ".stl")
        if os.path.lexists(stl): os.remove(stl)    # never write through a hard link into another run (sharemesh.py)
        b["mesh"].write(stl)
        scene["buckets"][k] = {"color": b["color"], "material": b["material"], "transparency": b["transparency"], "role": b["role"],
                               **({"group": b["group"]} if b.get("group") else {}),
                               **({"vis": b["vis"]} if b.get("vis") else {}),
                               "n": len(b["labels"]), "facets": b["mesh"].CountFacets, "labels": sorted(set(b["labels"]))[:40]}
        log(f"{k}: {len(b['labels'])} solids, {b['mesh'].CountFacets} facets")
    json.dump(scene, open(os.path.join(OUT, "scene.json"), "w"), indent=1)
    for path_ in [MODEL] + EXTRA:                  # per-part box index beside each model (#90); never fails the export
        try:
            up = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # platform/freecad, or a pod's scripts/
            sys.path[:0] = [os.path.join(up, "freecad"), os.path.join(up, "scripts")]
            import part_index
            doc = next(d for d in FreeCAD.listDocuments().values() if os.path.realpath(d.FileName) == os.path.realpath(path_))
            log(f"index: {part_index.refresh(doc, path_)} {part_index.sidecar(path_)}")
        except Exception as e: log(f"index: FAILED for {path_}: {type(e).__name__}: {e}")
    try:                                           # the batch lane ships no sharemesh.py; never fails the export
        import sharemesh
        n_same, saved = sharemesh.share(OUT)
        log(f"share: {n_same} of {len(buckets)} meshes equal another run's, {saved / 1e6:.0f} MB not stored again")
    except Exception as e: log(f"share: skipped, every mesh is a file of its own: {type(e).__name__}: {e}")
    audit = colours.audit_text(colours.audit(CMAP, seen) if CMAP else None, len(seen))
    open(os.path.join(OUT, "colour-audit.txt"), "w").write(audit)
    log(f"visibility flags: {n_vis or 'none'}")
    log(f"colour map: {n_role or 'off'}; {audit.splitlines()[0]} (colour-audit.txt)")
    if os.environ.get("VT350_GROUPS"):
        log(f"motion groups: {n_motion['moving']} moving solids, {n_motion['clip']} clipped, {n_motion['hide']} left out")
    log(f"done: {len(buckets)} buckets, {hidden} hidden solids skipped")
except Exception: log("FAILED\n" + traceback.format_exc())
finally: logf.close(); os._exit(0)
