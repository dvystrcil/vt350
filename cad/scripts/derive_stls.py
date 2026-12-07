# Printable STLs of remixed parts, in the UPSTREAM part's print orientation.   (headless, read-only on the models)
#   VT350_UPSTREAM=<dir with the upstream STLs> freecadcmd /home/dan/Code/vt350/cad/scripts/derive_stls.py
#   VT350_MODELS=<dir with vt350-lite-N.FCStd> (default ~/Documents/VT350), VT350_REPO=<checkout> (homelab#1961)
# For each part: the part as it sat in the OLD model (before the remix) is matched to the upstream STL by a rigid
# transform: principal axes of inertia (old solid vs the upstream mesh, 4 proper sign choices), refined by closest-point
# iterations (Kabsch), then checked: every sampled upstream vertex within TOL of the transformed old part. Upstream
# prints are often at non-right angles (the A4Tv2 ducts are). The same transform then takes the REMIXED part from the
# new model to the print orientation. A part that doesn't match is reported and not written.
import FreeCAD, Part, Mesh, MeshPart, os, time, traceback
import numpy as np
V = FreeCAD.Vector
REPO = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
UP = os.environ.get("VT350_UPSTREAM", "/home/dan/Documents/VT350/downloads/upstream")
M = os.environ.get("VT350_MODELS", "/home/dan/Documents/VT350") + "/vt350-lite-{}.FCStd"   # dir; the batch lane sets it
TOL = 0.05
DUCTS = f"{REPO}/cad/derived/a4tv2-duct-4010-madmax-dock"
ARMS = f"{REPO}/cad/derived/madmax-andrewmcgr-dock-arm"
CARRIAGE = f"{REPO}/cad/derived/madmax-andrewmcgr-carriage-beacon"
KEYPLATES = f"{REPO}/cad/derived/madmax-andrewmcgr-dock-keyslot-pads"
DOCKCAST = f"{REPO}/cad/derived/vt350-dock-cast"
STACKS = f"{REPO}/cad/derived/vt350-dancer-stacks"
BEACON = f"{REPO}/cad/derived/vt350-beacon-cord"
_DANCERS = "Bowden arms + dancers (lite-81, #312)"
_SEC = {1: "with its foot (rests on the backbone) (printed standing, Z -2..155",
        2: "the middle: the axle grooves (printed standing, Z 155..350",
        3: "with its cap (M5 + drop-in T-nut in the gantry 2020's bottom slot, +-6 along X) (printed standing, Z 350..430"}
_POST = {"-324.2": "3 plates tied by a post at X -390.2", "-167": "4 plates tied by a post at X -101"}
# Parts of our own, with no upstream to register to: each printed on its largest planar face, or, with a 4th field,
# with that model direction up (the pass settled the part's print orientation). (model, output, label + group[, up].)
# A separate table, because these have no upstream STL to register to. derive_stls runs them on the batch lane too
# (refresh.py's lane chain), so the cluster's submitter (homelab gpu-batch-submit.py) stages each FLAT row's model as
# well as JOBS's (homelab#2672; before it, lite-86's rows failed on the lane: vt350#354).
FLAT = [
    # lite-68 (vt350#59): the dock reaches to the cowl. The keyslot plate gets a pad per keyslot (and the moved
    # rear-bottom keyslot a wing); printed on its outer face, pads up. lite-67's spacers are gone. lite-72 fills the old
    # keyslot and the pad overhang past the edge, and lowers the left rear-top keyslot flush (its 0.16 mm pad dropped).
    # Since lite-88 only slot 4 uses one (the left, the same part); the right was slot 5's and is gone.
    (72, f"{KEYPLATES}/Dock Asembly standoff pads left.stl",
     ("Dock Asembly, standoff pads left (MadMax remix, GPL-3.0)", "Left Dock")),
    # lite-87 (vt350#330): the slots 3+4 pair hanger redesigned (owner 2026-11-30): a tongue between the two keyslot
    # plates, a front plate on the bar's front face with flush M5 counterbores, a cap and a keel; printed on its front
    # face (+Y up). Slot 3's plate becomes its own variant: the 8 heat-set holes filled and re-drilled as M3
    # clearance + counterbores from its pad side (the screws go through it and the tongue into slot 4's inserts).
    (87, f"{DOCKCAST}/Dock pair hanger slots 3+4.stl",
     ("Dock pair hanger slots 3+4 (tongue between the keyslot plates, to bar)", "Dock slot 3 (R)"), (0, 1, 0)),
    (87, f"{KEYPLATES}/Dock Asembly pair slot 3 (R).stl",
     ("Dock Asembly, pair slot 3 (R) (MadMax remix, GPL-3.0)", "Dock slot 3 (R)")),
    # lite-88 (vt350#330): the single docks at slots 1, 2 and 5 as one piece each, keyslot plate + holder (rev F, with
    # the leg behind the bar; notes/reference/dock-single-concept.html), printed on the plate's outer face, pads up as
    # upstream prints the plate. They replace lite-86's side brackets and these slots' standoff-pad plates.
    (88, f"{KEYPLATES}/Dock Asembly one piece slot 1 (L).stl",
     ("Dock Asembly, one piece with holder, slot 1 (L) (MadMax remix, GPL-3.0)", "Left Dock"), (1, 0, 0)),
    (88, f"{KEYPLATES}/Dock Asembly one piece slot 2 (L).stl",
     ("Dock Asembly, one piece with holder, slot 2 (L) (MadMax remix, GPL-3.0)", "Dock slot 2 (L)"), (1, 0, 0)),
    (88, f"{KEYPLATES}/Dock Asembly one piece slot 5 (R).stl",
     ("Dock Asembly, one piece with holder, slot 5 (R) (MadMax remix, GPL-3.0)", "Right Dock"), (-1, 0, 0)),
    # lite-88 also makes the bar's end brackets tall (owner 2026-12-02, option A), printed on the face that sits on the
    # upright (owner: "the new positioning on the plate"), so their two M5s print upright and round. They replace
    # lite-86's end brackets; lite-86's side brackets (slots 1, 2, 5) are gone, into the one pieces.
    (88, f"{DOCKCAST}/Dock bar end bracket (left).stl", ("Dock bar end bracket (left)", "Horizontals"), (1, 0, 0)),
    (88, f"{DOCKCAST}/Dock bar end bracket (right).stl", ("Dock bar end bracket (right)", "Horizontals"), (-1, 0, 0)),
] + [
    # lite-89 (vt350#382): the dancer stacks, 2 stacks x 3 sections, printed standing (model +Z up), as the pass checked
    # them: one chevron line across the post, a full-width foot, the cap supported at 45 deg with its M5 head pocket and
    # a web behind it down to the bed face. No bridge over 5 mm (slice-check). Their own labels still say lite-81.
    (89, f"{STACKS}/Dancer stack X {x} section {k} of 3.stl",
     (f"Dancer stack X {x}, section {k}/3, {_SEC[k]}; {_POST[x]}) [lite-81, #312]", _DANCERS), (0, 0, 1))
    for x in ("-324.2", "-167") for k in (1, 2, 3)
] + [
    # lite-91 (vt350#357): the Beacon cord's upper clip block, a separate part on the carriage's arm, printed on its
    # bottom face (model +Z up). Its editable history: cad/parts/beacon_cord_clip_block_fc.py.
    (91, f"{BEACON}/Beacon cord clip block.stl",
     ("Beacon cord clip block (separate part, M3 x 16 + M3x5x4 insert)", "Carriage (1)"), (0, 0, 1)),
]
ONLY = os.environ.get("VT350_ONLY")          # write only the jobs whose output name contains this
# (old model, new model, output, upstream STL, old label + group, new label + group, which solid: "low" = lowest Z)
JOBS = [
    # lite-67 (vt350#59) cut the bosses off on the print face; lite-68 adds the spot-faces and short inserts; lite-72 cuts
    # lite-23's old rear-bottom stub off: from lite-72
    (22, 72, f"{DUCTS}/A4Tv2 Duct-4010-left MadMax dock.stl", f"{UP}/A4Tv2_4010_Ducts.stl",
     ("[a]_Duct-4010-left", "Left Toolhead"), ("[a]_Duct-4010-left MadMax dock bosses (remix, CC BY-NC-SA 4.0)", "Left Toolhead"), None),
    (22, 72, f"{DUCTS}/A4Tv2 Duct-4010-right MadMax dock.stl", f"{UP}/A4Tv2_4010_Ducts.stl",
     ("[a]_Duct-4010-right001", "Right Toolhead"), ("[a]_Duct-4010-right MadMax dock bosses (remix, CC BY-NC-SA 4.0)", "Right Toolhead"), None),
    (22, 23, f"{ARMS}/Dock Arm {{net}}.stl", f"{ARMS}/Dock Arm +5mm.stl",
     ("Dock Arm v1 Bottom +5mm", "Left Dock"), ("Dock Arm v1 Bottom *", "Left Dock"), "low"),
    (23, 24, f"{CARRIAGE}/MadMaxCarriage Beacon RevH pocket.stl", f"{UP}/MadMaxCarriage.stl",
     ("COMPOUND", "Carriage (1)"), ("COMPOUND", "Carriage (1)"), None),
]
log_f = open(f"{REPO}/cad/data/logs/derive_stls" + (f"_{ONLY.split()[0].lower()}" if ONLY else "") + ".log", "w"); t0 = time.time()
def log(*a):
    log_f.write(f"[{time.time()-t0:7.1f}s] " + " ".join(str(x) for x in a) + "\n"); log_f.flush()
import sys; sys.path[:0] = [f"{REPO}/cad/scripts", f"{REPO}/platform/freecad"]   # reglib: beside this (a gpu-batch pod), or platform/ (vt350#122)
from reglib import mesh_inertia, shape_inertia, mat, moved, dists, register   # noqa: F401 (moved there)
try: import meshcheck                          # vt350#357: is each written mesh a closed, manifold solid?
except ImportError: meshcheck = None           # a lane pod staged before the submitter ships it: skip the check
MESH_BAD = []                                  # (output, report, folded faces): the written meshes a slicer must repair


def write_mesh(out, shape):
    """write shape's STL to out: the finest mesh setting that comes out clean (meshcheck.clean_mesh, vt350#357), log its
    health; a broken one also names the faces that fold (meshcheck.folded_faces). -> the mesh as written"""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if meshcheck is None:
        msh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.1); msh.write(out)
        log("   mesh check unavailable (meshcheck.py not staged)"); return msh
    # read back from out: writing merges the seams' duplicate points, so the in-memory mesh can look open where
    # the STL is closed
    msh, (ld, ad), r, tried = meshcheck.clean_mesh(shape, out)
    log("   " + meshcheck.report_text(r) + f", deflection {ld} mm / {ad} rad"
        + (f" (finer: {len(tried) - 1} not clean)" if len(tried) > 1 and r["ok"] else "")
        + (f", after removing {r['slivers_removed']} sliver face(s) under {meshcheck.SLIVER_MM2} mm2" if r.get("slivers_removed") else ""))
    if not r["ok"]:
        f = meshcheck.folded_faces(shape)
        log(f"   MESH NOT CLEAN {os.path.basename(out)} at every setting: folded faces {f[:6]}")
        MESH_BAD.append((os.path.relpath(out, REPO), r, f))
    return msh
def part(doc, label, group, which):
    """(shape, label); a label ending in ' *' matches by prefix (and must not be the old part's exact label)"""
    if label.endswith(" *"):
        c = [o for o in doc.Objects if o.Label.startswith(label[:-1]) and "Mirror" not in o.Label and "+5mm" not in o.Label
             and group in [a.Label for a in o.InListRecursive]]
    else: c = [o for o in doc.getObjectsByLabel(label) if group in [a.Label for a in o.InListRecursive]]
    if len(c) != 1: raise RuntimeError(f"{len(c)} objects {label!r} under {group!r}")
    import linkgeo                                   # c[0] may be an App::Link (vt350#195); lazily: plain-python tests
    s = linkgeo.gshape(c[0])
    if which == "low": s = min(s.Solids, key=lambda x: x.BoundBox.ZMin)
    return s, c[0].Label
def flat(s):
    """s turned so its largest planar face lies on Z = 0, the part above it (a part printed on that face)."""
    f = max((x for x in s.Faces if x.Surface.__class__.__name__ == "Plane"), key=lambda x: x.Area)
    u0, u1, v0, v1 = f.ParameterRange
    n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)                       # outward: it goes to -Z
    r = s.copy()
    r.rotate(f.CenterOfMass, *rot_to(n, V(0, 0, -1)))
    b = r.BoundBox; r.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    return r
def upright(s, up):
    """s turned so the model direction `up` points to +Z, its lowest point on Z = 0 (a part printed that way up)"""
    r = s.copy()
    r.rotate(r.BoundBox.Center, *rot_to(V(*up).normalize(), V(0, 0, 1)))
    b = r.BoundBox; r.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    return r
def rot_to(a, b):
    """(axis, degrees) turning unit vector a onto b."""
    import math
    ax = a.cross(b)
    if ax.Length < 1e-9: return (V(1, 0, 0), 0.0 if a.dot(b) > 0 else 180.0)
    return (ax.normalize(), math.degrees(math.acos(max(-1.0, min(1.0, a.dot(b))))))
try:
    docs = {}
    def model(n):
        if n not in docs: docs[n] = FreeCAD.openDocument(M.format(n))
        return docs[n]
    res = []
    for mo, mn, out, up, (ol, og), (nl, ng), which in JOBS:
        if ONLY and ONLY not in out: continue
        so, _ = part(model(mo), ol, og, which); sn, nlab = part(model(mn), nl, ng, which)
        out = out.replace("{net}", nlab.split()[-1])
        comps = [c for c in Mesh.Mesh(up).getSeparateComponents() if c.CountFacets >= 50]
        # the upstream component with the same volume (the A4Tv2 STL holds both ducts)
        ci, cm = min(enumerate(comps), key=lambda x: abs(x[1].Volume - so.Volume))
        if abs(cm.Volume - so.Volume) > 0.005 * so.Volume:
            log(f"NO MATCH {os.path.basename(out)}: no upstream component within 0.5% of volume {so.Volume:.1f} "
                + str([round(c.Volume, 1) for c in comps])); res.append((out, None)); continue
        R, t, dmax, dmed, sep = register(so, cm)
        if dmax > TOL:
            log(f"NO MATCH {os.path.basename(out)}: component {ci}, max vertex distance {dmax:.4f} (median {dmed:.4f}), "
                f"inertia axes separation {sep:.3f}"); res.append((out, None)); continue
        ang = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
        log(f"{os.path.basename(out)}: old part = component {ci} of {os.path.basename(up)} (volume {cm.Volume:.1f} vs {so.Volume:.1f}); "
            f"rotation {ang:.2f} deg; max vertex distance {dmax:.4f} mm (median {dmed:.4f})")
        r = moved(sn, R, t)
        msh = write_mesh(out, r)
        b = r.BoundBox
        log(f"   wrote {os.path.relpath(out, REPO)}: {msh.CountFacets} facets, {b.XLength:.2f} x {b.YLength:.2f} x {b.ZLength:.2f} mm, volume {r.Volume:.1f} (old {so.Volume:.1f}); solid valid {r.isValid()}")
        res.append((out, dict(volume=r.Volume, size=(b.XLength, b.YLength, b.ZLength), old_volume=so.Volume)))
    for mn, out, (nl, ng), *up in FLAT:
        if ONLY and ONLY not in out: continue
        sn, nlab = part(model(mn), nl, ng, None)
        r = upright(sn.Solids[0], up[0]) if up else flat(sn.Solids[0])
        msh = write_mesh(out, r)
        b = r.BoundBox
        log(f"{os.path.basename(out)}: our own part, " + (f"model {up[0]} up (lite-{mn})" if up else f"flat on its largest planar face (lite-{mn})"))
        log(f"   wrote {os.path.relpath(out, REPO)}: {msh.CountFacets} facets, {b.XLength:.2f} x {b.YLength:.2f} x {b.ZLength:.2f} mm, "
            f"volume {r.Volume:.1f}; solid valid {r.isValid()}")
        res.append((out, dict(volume=r.Volume, size=(b.XLength, b.YLength, b.ZLength))))
    if meshcheck is not None:
        n = sum(1 for _, x in res if x)
        log(f"meshes: {n - len(MESH_BAD)} of {n} clean (closed, manifold, no self-intersection); not clean: "
            + str([m for m, _, _ in MESH_BAD]))
    log("done:", sum(1 for _, x in res if x), "of", len(res), "written")
except Exception:
    log("FAILED\n" + traceback.format_exc())
finally:
    log_f.close(); os._exit(0)
