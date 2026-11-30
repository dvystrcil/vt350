# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# lite-83 + vt350-ebox-5 -> lite-84 + vt350-ebox-6 (vt350#5): the printed e-box wiring ducts go into the model.
#
#   headless:  VT350_REPO=$PWD $APP freecadcmd $PWD/cad/passes/lite84_ebox_ducts.py   (dry run, never saves)
#   GUI:       PASS_GUI_NOTICE=none xvfb-run -a $APP $PWD/cad/passes/lite84_ebox_ducts.py (saves both)
#   LITE84_PREVIEW=<dir>: a GUI run saves <dir>/vt350-lite-84-preview.FCStd + <dir>/vt350-ebox-6.FCStd instead
#   (renders for the owner before the pass is final; the same checks must pass first)
#
# lite-54 left five 40 x 40 boxes where the e-box's wiring ducts go. The study cad/studies/ebox_ducts.py (#344, owner
# approved the shapes 2026-11-29; owner 2026-11-27: "model our own duct", and "for the channels there is no need for
# the treatment": print chamfers only, no cast rounding) designed printable ones: 13 white U-channel bodies with finger
# slots, 13 orange snap-on covers, 15 hangers (a tongue into each TS35 rail's lip pocket; duct 3 on the inner top 2020
# with an M5). This pass builds those same pieces with the study's own builder (build_pieces) from ebox-5's stand-ins,
# removes the five stand-ins and puts the 41 pieces in their place, in a group of their own in the e-box layout.
# lite-84 = lite-83 with the e-box envelope's label pointing at ebox-6 and its box grown to hold ebox-6: duct 3's
# hangers reach up to the inner top 2020 (Z 669.8; the envelope's top was Z 636).
# Hardware (listed in the BOM, not modelled): 21 M3x6 FHCS + 21 M3 heat-set inserts (duct floors to the hangers),
# 3 M5x12 SHCS + 3 M5 drop-in T-nuts (duct 3's hangers to the inner top 2020).
#
# Checks (refuses to save on any): the five stand-ins found, nothing uses them; the study's builder reports no problem
# (every chamfer made, none missed); 41 pieces, each one valid solid; each fits the bed as printed with a 5 mm margin;
# bodies and covers inside their stand-in's box; no piece overlaps an ebox-5 part (the stand-ins aside), a lite-83 part
# (the envelopes aside) or another piece; after the edit: the stand-ins gone, the pieces in place, ebox-6 solids
# = ebox-5 - 5 + 41, lite-84's envelope = lite-83's grown to hold ebox-6 (duct 3's hangers reach above the stand-in, up to
# the inner top 2020), the colour roles (bodies and hangers printed, covers accent);
# lite-84's solids = lite-83's, the envelope's label names ebox-6.
import FreeCAD, Part, os, sys, json
_REPO = os.environ.get("VT350_REPO", "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(_REPO, "platform/freecad"), os.path.join(_REPO, "platform/render"),
                os.path.join(_REPO, "cad/passes"), os.path.join(_REPO, "cad/studies")]
os.environ["LITE78_AS_LIB"] = "1"; os.environ["EBOX_DUCTS_AS_LIB"] = "1"
import litelib, linkgeo, colours
import lite78_front17 as l78
import ebox_ducts as ducts
from litelib import MODELS
V = FreeCAD.Vector
SRC, DST = f"{MODELS}/vt350-lite-83.FCStd", f"{MODELS}/vt350-lite-84.FCStd"
EBOX5, EBOX6 = f"{MODELS}/vt350-ebox-5.FCStd", f"{MODELS}/vt350-ebox-6.FCStd"
_PV = os.environ.get("LITE84_PREVIEW")
if _PV: DST, EBOX6 = f"{_PV}/vt350-lite-84-preview.FCStd", f"{_PV}/vt350-ebox-6.FCStd"
ENV = "Ebox envelope (contents in vt350-ebox-5.FCStd)"
N_PIECES = 41
TOL = 1e-3
GROUP = "E-box wiring ducts, printed (lite-84, #5)"
SUFFIX = {"body": "white, printed floor down", "cover": "orange, printed plate down", "hanger": "white, printed"}
ROLE = {"body": "printed", "cover": "accent", "hanger": "printed"}


def hex_rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def build_cached(stand):
    """ducts.build_pieces(stand); with LITE84_CACHE=<dir>, the pieces are kept there as BREPs (the chamfers take ~20
    min) under a key of the study's source and the stand-ins' boxes, so a later run with the same inputs reuses them.
    The hardware and runs are cheap and always rebuilt."""
    import hashlib
    cdir = os.environ.get("LITE84_CACHE")
    if not cdir: return ducts.build_pieces(stand)
    key = hashlib.sha256(open(ducts.__file__, "rb").read() + repr(sorted(stand.items())).encode()).hexdigest()[:16]
    meta = os.path.join(cdir, f"pieces-{key}.json")
    if os.path.exists(meta):
        m = json.load(open(meta))
        pieces = []
        for q in m["pieces"]:
            sh = Part.Shape(); sh.read(os.path.join(cdir, q.pop("brep")))
            q["up"] = V(*q["up"]); q["seg"] = tuple(q["seg"]); q["shape"] = sh
            pieces.append(q)
        runs, R = ducts.runs_from(stand)
        return pieces, m["hw"], runs, R
    pieces, hw, runs, R = ducts.build_pieces(stand)
    os.makedirs(cdir, exist_ok=True)
    out = []
    for i, q in enumerate(pieces):
        f = f"piece-{key}-{i:02d}.brep"; q["shape"].exportBrep(os.path.join(cdir, f))
        out.append({k: v for k, v in q.items() if k not in ("shape", "up")} | {"brep": f, "up": [q["up"].x, q["up"].y, q["up"].z]})
    json.dump({"hw": hw, "pieces": out}, open(meta, "w"), indent=1)
    return pieces, hw, runs, R


def main(p):
    cmap = colours.load(f"{_REPO}/cad/render/colours.json")
    RGB = {r: hex_rgb(cmap["roles"][r]["hex"]) for r in set(ROLE.values())}
    ducts.LOG_TO = lambda s: p.log("  study: " + s) if s else None
    # ---- ebox-5: the stand-ins
    eb = p.open(EBOX5); ed = eb.doc
    sto = [o for o in eb.leaves if o.Label.startswith("Duct")]
    users = [(o.Label, u.Label) for o in sto for u in o.InList
             if u.TypeId != "App::DocumentObjectGroup" and not u.TypeId.startswith("App::Part")]
    p.check(len(sto) == 5 and not users, f"ebox-5: the 5 duct stand-ins ({len(sto)}), nothing uses them ({users})")
    if p.errs: return p.finish([])
    parent = sto[0].getParentGeoFeatureGroup()
    p.check(all(o.getParentGeoFeatureGroup() == parent for o in sto), f"the stand-ins share one container ({parent.Label})")
    stand = {}
    for o in sto:
        s = eb.shapes[o.Name]; b = s.BoundBox
        stand[o.Label] = (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, s.Volume)
    def ebox_box():
        bb = FreeCAD.BoundBox()
        for o in eb.leaves: bb.add(eb.shapes[o.Name].BoundBox)
        return bb
    box5, n5 = ebox_box(), len(eb.leaves)
    # ---- the pieces: the study's builder (the shapes the owner approved in #344)
    pieces, hw, runs, R = build_cached(stand)
    p.check(not ducts.problems, f"the study's builder: no problem ({ducts.problems[:4]})")
    p.check(len(pieces) == N_PIECES, f"{len(pieces)} pieces (want {N_PIECES}: 13 bodies, 13 covers, 15 hangers)")
    BED = json.load(open(os.path.join(_REPO, "cad/data/print-profile.json")))["bed_mm"]
    for q in pieces:
        s = q["shape"]
        p.check(len(s.Solids) == 1 and s.isValid(), f"{q['name']}: one valid solid ({len(s.Solids)})")
        b = s.BoundBox; up = q["up"]
        ax = [abs(up.x), abs(up.y), abs(up.z)].index(1.0)
        foot = sorted(d for i, d in enumerate((b.XLength, b.YLength, b.ZLength)) if i != ax)
        q["footprint"] = [round(foot[0], 1), round(foot[1], 1)]
        p.check(foot[0] <= BED[0] - 2 * ducts.MARGIN and foot[1] <= BED[1] - 2 * ducts.MARGIN,
                f"{q['name']}: footprint {foot[0]:.1f} x {foot[1]:.1f} in the {BED[0]} x {BED[1]} bed, {ducts.MARGIN} margin")
        if q["kind"] in ("body", "cover"):
            x0, x1, y0, y1, z0, z1 = R[q["run"]]["box"]
            p.check(b.XMin > x0 - TOL and b.XMax < x1 + TOL and b.YMin > y0 - TOL and b.YMax < y1 + TOL
                    and b.ZMin > z0 - TOL and b.ZMax < z1 + TOL, f"{q['name']}: inside its stand-in's box")
    items = [(q["name"], q["shape"]) for q in pieces]
    p.no_overlap(items, eb, lambda r: f"the pieces vs ebox-5 (the stand-ins aside): {r.hits[:8]}",
                 exclude={o.Name for o in sto})
    pr = p.open(SRC); doc = pr.doc
    envs = {o.Name for o in pr.leaves if "envelope" in o.Label.lower()}
    p.no_overlap(items, pr, lambda r: f"the pieces vs lite-83 (the envelopes aside): {r.hits[:8]}", exclude=envs)
    inner = []
    for i, a in enumerate(pieces):
        for b in pieces[i + 1:]:
            if a["shape"].BoundBox.intersect(b["shape"].BoundBox):
                v = a["shape"].common(b["shape"]).Volume
                if v > TOL: inner.append((a["name"], b["name"], round(v, 3)))
    p.check(not inner, f"the pieces don't overlap each other ({inner[:4]})")
    env = [o for o in pr.leaves if o.Label == ENV]
    p.check(len(env) == 1, f"lite-83: the e-box envelope labelled for ebox-5 ({len(env)})")
    if p.errs: return p.finish([])
    n_pr = len(pr.leaves)
    # ---- ebox-5 -> ebox-6
    sto_names = {o.Name for o in sto}
    for n in sto_names: ed.removeObject(n)
    grp = ed.addObject("App::Part", "Ducts84"); grp.Label = GROUP; parent.addObject(grp)
    newo = []
    for i, q in enumerate(pieces):
        o = ed.addObject("Part::Feature", f"Duct84_{i:02d}"); grp.addObject(o)
        o.Placement = FreeCAD.Placement(); o.Shape = l78.to_local(o, q["shape"])
        o.Label = f"{q['name']} ({SUFFIX[q['kind']]}, lite-84)"
        if FreeCAD.GuiUp: o.ViewObject.ShapeColor = RGB[ROLE[q["kind"]]]
        newo.append(o)
    ed.recompute(); eb.refresh()
    p.check(not [o for o in eb.leaves if o.Name in sto_names] and
            not [o for o in eb.leaves if o.Label.startswith("Duct") and o.Name not in {n.Name for n in newo}],
            "the stand-ins are gone")
    off = [q["name"] for q, o in zip(pieces, newo)
           if (eb.shapes[o.Name].BoundBox.Center - q["shape"].BoundBox.Center).Length > 1e-3
           or abs(eb.shapes[o.Name].Volume - q["shape"].Volume) > 1e-2]
    p.check(not off, f"the pieces in place, in their container's frame ({off[:4]})")
    p.check(len(eb.leaves) == n5 - 5 + N_PIECES, f"ebox-6 solids: {n5} - 5 + {N_PIECES} = {len(eb.leaves)}")
    box6 = ebox_box()
    d = max(abs(getattr(box6, k) - getattr(box5, k)) for k in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax"))
    p.log(f"e-box box before {box5}\n  after {box6}")
    for k in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax"):
        f = min if k.endswith("Min") else max
        o = f(eb.leaves, key=lambda o: getattr(eb.shapes[o.Name].BoundBox, k))
        p.log(f"  {k} {getattr(box6, k):.2f}: {o.Label[:70]}")
    eo = FreeCAD.BoundBox(pr.shapes[env[0].Name].BoundBox)  # lite-83's placeholder box for the e-box
    grown = FreeCAD.BoundBox(eo); grown.add(box6)          # only ever grown: it may hold more than the contents
    p.log(f"e-box envelope {eo} -> {grown} (ebox-6's contents {box6}; duct 3's hangers reach the inner top 2020)")
    def gpath(o):
        r_, g = [], o.getParentGeoFeatureGroup()
        while g is not None: r_.append(g.Label); g = g.getParentGeoFeatureGroup()
        return " / ".join(reversed(r_))
    bad = [(o.Label[:40], colours.role_of(cmap, o.Label, gpath(o), "Default")) for q, o in zip(pieces, newo)
           if colours.role_of(cmap, o.Label, gpath(o), "Default") != ROLE[q["kind"]]]
    p.check(not bad, f"colour roles: bodies and hangers printed, covers accent ({bad[:4]})")
    # ---- lite-83 -> lite-84
    p.resize_envelope(pr, env[0], grown, ENV.replace("vt350-ebox-5.FCStd", "vt350-ebox-6.FCStd"))
    pr.refresh()
    ne = [o for o in pr.leaves if o.Label == env[0].Label]
    dd = max(abs(getattr(pr.shapes[ne[0].Name].BoundBox, k) - getattr(grown, k)) for k in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax")) if ne else 1
    p.check(dd < 1e-6 and grown.ZMax > eo.ZMax, f"lite-84's e-box envelope = lite-83's grown to hold ebox-6 ({dd:.2e}; "
            f"top Z {eo.ZMax:.1f} -> {grown.ZMax:.1f})")
    p.check(len(pr.leaves) == n_pr, f"lite-84 solids = lite-83's ({len(pr.leaves)})")
    p.check(len([o for o in pr.leaves if o.Label == env[0].Label]) == 1, f"the envelope names ebox-6: {env[0].Label}")
    p.dump({"pieces": [dict(name=q["name"], kind=q["kind"], volume_cm3=round(q["shape"].Volume / 1000, 2),
                            footprint=q["footprint"], chamfer=q["chamfer"]) for q in pieces],
            "hardware": hw, "runs": [dict(name=r["name"], stand_in=r["label"]) for r in runs],
            "src": [os.path.basename(SRC), os.path.basename(EBOX5)]})
    return p.finish([(ed, EBOX6), (doc, DST)])


if not os.environ.get("LITE84_AS_LIB"): litelib.Pass("lite84_ebox_ducts").run(main)
