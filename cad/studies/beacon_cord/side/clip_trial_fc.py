# vt350#54: test print for the side-standoff pinch clips (#407). The owner measured the cord's jacket at Ø4.43
# (2026-12-05). Two kinds of clip, four pinch openings each, so the grip is picked by hand before the carriage remix:
#   block_<w>.stl   the bolt-on clip block itself (13.5 x 16.7 x 10, model Z 460..470; the insert axis at model Z 464.5), printed standing with the cord bore vertical,
#                   with its M3 heat-set insert hole (horizontal: teardrop point). It is the real part: a good one
#                   can go on the printer.
#   lower_<w>.stl   a piece of the lower standoff (the clip that will be one piece with the carriage), printed as it
#                   will be in the carriage: the carriage's front face on the bed, so the bore runs up, the opening
#                   to the side. A 4 mm stub stands in for the carriage it grows from.
#   plate.stl       all eight on one plate.
# Variant marks: 1..4 grooves on the top face = opening 3.4 / 3.6 / 3.8 / 4.0 mm.
# Headless, no model file:
#   heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/clip_trial_fc.py
# Out: ~/Documents/VT350/prints/beacon-clip-test/ (not in git); log cad/data/logs/beacon_clip_test.log.
# Then the slice: python3 platform/parts/slice-check.py ~/Documents/VT350/prints/beacon-clip-test/plate.stl --out <dir>
import os, sys, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.environ.get("CLIP_TEST_OUT", os.path.expanduser("~/Documents/VT350/prints/beacon-clip-test"))
LOG = os.path.join(REPO, "cad/data/logs/beacon_clip_test.log")
_log = open(LOG, "w")
def log(*a): _log.write(" ".join(str(x) for x in a) + "\n"); _log.flush()

CORD = 4.43                      # owner's calliper, 2026-12-05
BORE = 4.65                      # +0.22: the cord sits in it without squeezing; the opening does the pinching
OPEN = tuple(float(x) for x in os.environ.get("CLIP_TEST_OPEN", "3.6").split(","))   # first plate: 3.4,3.6,3.8,4.0; owner
#                                  picked 3.6 (firm on both, 2026-12-05), so the re-test prints only that
# M3 heat-set insert hole from the block's back face, for the owner's CNC Kitchen M3x5x4 (Voron: OD 5.0, 4 long).
# CNC Kitchen: hole 4.4, at least insert + 1 deep, straight, no chamfer; printed holes come out ~0.1 small, so 4.5.
# The first plate had 4.0 x 6.0 (for a 4.6 OD insert): too small for these. Axis 1 mm lower than before (4.5, was 5.5)
# so the steep point's tip keeps INS_COVER under the top face.
INS_D, INS_L, INS_Z = 4.5, 5.5, 4.5
INS_COVER = 1.6                  # CNC Kitchen's minimum wall around an M3 insert
INS_FLANK = 50.0                 # its point's flanks, from horizontal: steeper than Orca's 45-degree support threshold


def main():
    sys.path.insert(0, os.path.join(REPO, "platform", "freecad"))
    import FreeCAD, Part
    import preflight
    import printchamfer, teardrop as td, floating
    V = FreeCAD.Vector
    PROF = os.path.join(REPO, "cad/data/print-profile.json")
    CH, TD = printchamfer.profile(PROF), td.profile(PROF)
    UP = V(0, 0, 1)
    os.makedirs(OUT, exist_ok=True); bad = []

    def check(ok, what):
        log(("ok  " if ok else "FAIL"), what)
        if not ok: bad.append(what)

    def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

    def marks(sh, n, x0, y0, along=V(0, 1, 0)):
        """n grooves 0.6 wide, 0.4 deep, 3 long on the top face, from (x0, y0) spaced 1.4 in X"""
        top = sh.BoundBox.ZMax
        for i in range(n):
            sh = sh.cut(box(x0 + 1.4 * i, x0 + 1.4 * i + 0.6, y0, y0 + 3.0, top - 0.4, top + 1))
        return sh

    def block(w):
        # print frame = model frame shifted: X -290..-276.5 -> 0..13.5, Y 234.5..251.22 -> 0..16.72, Z 460..470 -> 0..10
        # (10 tall, not the study's 7: the insert hole's point needs cover; 1.0 gap to the movers either way)
        cx, cy = 7.0, 5.0                                   # the cord at (-283, 239.5)
        b = box(0, 13.5, 0, 16.72, 0, 10)
        # its front-left vertical edge rounded R3 (cast style; and it takes that corner 1 mm off the docked heads' path)
        b = b.makeFillet(3.0, [e for e in b.Edges if all(abs(v.X) < 1e-6 and abs(v.Y) < 1e-6 for v in e.Vertexes)])
        b = b.cut(Part.makeCylinder(BORE / 2, 13, V(cx, cy, -1), UP)).cut(box(cx - w / 2, cx + w / 2, -1, cy, -1, 12))
        # the insert hole lies flat: a full point, flanks at INS_FLANK, so it needs no support,
        # Orca's 45-degree support check put support in it with the profile's shallow 0.2 point
        c0, ax = V(cx, 16.72 - INS_L, INS_Z), V(0, 1, 0)
        b = b.cut(Part.makeCylinder(INS_D / 2, INS_L + 0.01, c0, ax).fuse(td.point(c0, ax, UP, INS_D / 2, INS_L + 0.01, INS_D / 2 * (1 / math.cos(math.radians(INS_FLANK)) - 1))))
        return b.removeSplitter()

    def lower(w):
        # model lower standoff X -289..-273.93, Y 251.22..262, Z 395..405 + a 4 mm stub for the carriage; print pose:
        # model Y up (front face on the bed). Print frame: X = model X + 289, Y = model Z - 395, Z = model Y - 251.22
        H = 262.0 - 251.22
        b = box(0, 15.07 + 4.0, 0, 10.0, 0, H)
        b = b.cut(Part.makeCylinder(BORE / 2, H + 2, V(6.0, 5.0, -1), UP)).cut(box(-1, 6.0, 5.0 - w / 2, 5.0 + w / 2, -1, H + 1))
        return b.removeSplitter()

    parts = []
    for w in OPEN:
        k = round((w - 3.4) / 0.2) + 1                      # grooves as on the first plate: 3.4 = 1 ... 4.0 = 4
        for kind, fn, mx in (("block", block, (9.3, 11.0)), ("lower", lower, (12.0, 1.0))):
            s = fn(w)
            s, rep = td.teardrop(s, UP, **TD)
            check(not td.missing(s, UP, **TD), f"{kind} {w}: every bridged bore has its point ({[r['kind'] + '/' + r['action'] for r in rep]})")
            s = marks(s, k, *mx)
            # the pinch opening's walls stay sharp: OCC can't chamfer where they meet the bore in a cusp, and a sharp
            # mouth keeps the opening its size. Its front corners get a 0.5 lead-in instead (vertical edges)
            if kind == "block": mouth = lambda e: all(abs(v.X - 7.0) <= w / 2 + 0.01 and v.Y <= 5.0 + 0.01 for v in e.Vertexes)
            else: mouth = lambda e: all(abs(v.Y - 5.0) <= w / 2 + 0.01 and v.X <= 6.0 + 0.01 for v in e.Vertexes)
            s, info = printchamfer.chamfer(s, UP, leave=mouth, **CH)
            check(not info.get("failed"), f"{kind} {w}: print-chamfered ({info['bottom']} bed, {info['top']} top, left {len(info.get('left') or [])}) failed {info.get('failed')}")
            lead = [e for e in s.Edges if abs(e.Vertexes[0].Z - e.Vertexes[-1].Z) > 1 and e.Curve.TypeId == "Part::GeomLine"
                    and (abs(e.Vertexes[0].Y) < 1e-6 and abs(abs(e.Vertexes[0].X - 7.0) - w / 2) < 1e-3 if kind == "block"
                         else abs(e.Vertexes[0].X) < 1e-6 and abs(abs(e.Vertexes[0].Y - 5.0) - w / 2) < 1e-3)]
            try: s = s.makeChamfer(0.5, lead); check(len(lead) == 2, f"{kind} {w}: lead-in on the mouth's {len(lead)} corners")
            except Exception as ex: check(False, f"{kind} {w}: lead-in refused: {ex}")
            check(s.isValid() and len(s.Solids) == 1, f"{kind} {w}: one valid solid, {s.Volume:.0f} mm3")
            # the opening and bore as built: probe across the mouth and the bore at mid height
            z = s.BoundBox.ZLength / 2
            if kind == "block":
                gap = [x / 100 for x in range(350, 1050) if not s.isInside(V(x / 100, 0.5, z), 1e-4, True)]   # clear of the R3 round
                hole = [y / 100 for y in range(0, 1000) if not s.isInside(V(7.0, y / 100, z), 1e-4, True)]
            else:
                gap = [y / 100 for y in range(0, 1000) if not s.isInside(V(1.0, y / 100, z), 1e-4, True)]
                hole = [x / 100 for x in range(300, 1500) if not s.isInside(V(x / 100, 5.0, z), 1e-4, True)]
            gw = max(gap) - min(gap) + 0.01 if gap else 0
            check(abs(gw - w) < 0.05 or abs(gw - w - 1.0) < 0.05, f"{kind} {w}: opening measures {gw:.2f} (at the face: + the lead-in)")
            hl = max(hole) + 0.01 - (min(hole) if kind == "lower" else 0)
            log(f"     {kind} {w}: bore {BORE} (cord {CORD}: {BORE - CORD:.2f} slack), opening {w} = {w / CORD:.2f} of the OD")
            apex_z = INS_Z + INS_D / 2 / math.cos(math.radians(INS_FLANK))           # the insert hole's teardrop ridge: a roof's peak, normal
            if kind == "block":
                bz = s.BoundBox.ZMax
                check(bz - apex_z >= INS_COVER and INS_Z - INS_D / 2 >= INS_COVER,
                      f"block {w}: insert hole walls: {bz - apex_z:.2f} over the point's tip, {INS_Z - INS_D / 2:.2f} under the hole (>= {INS_COVER})")
            hang = [h for h in floating.hanging_edges(s, 0.0) if not (kind == "block" and abs(h[2] - apex_z) < 0.05)]
            check(not hang, f"{kind} {w}: no edge prints held only at its ends: {hang}")
            fn_ = os.path.join(OUT, f"{kind}_{w:.1f}.stl"); s.exportStl(fn_)
            fl = floating.floating_starts(*floating.stl_triangles(fn_), tol=0.01)
            check(not fl, f"{kind}_{w:.1f}.stl: nothing starts in mid-air: {fl}")
            parts.append((kind, w, s))
    # one plate: blocks in a row, lowers in a row behind, 6 mm apart
    plate = []
    for i, (kind, w, s) in enumerate(parts):
        c = s.copy(); col = i // 2
        c.translate(V(col * 26.0, 0 if kind == "block" else 24.0, 0)); plate.append(c)
    pl = Part.makeCompound(plate); pl.translate(V(-pl.BoundBox.Center.x, -pl.BoundBox.Center.y, 0))
    pl.exportStl(os.path.join(OUT, "plate.stl"))
    check(pl.BoundBox.XLength < 200 and pl.BoundBox.YLength < 200, f"plate {pl.BoundBox.XLength:.0f} x {pl.BoundBox.YLength:.0f} fits the 220 bed")
    json.dump([{"file": f"{k}_{w:.1f}.stl", "label": f"{k} opening {w}", "role": "printed" if k == "lower" else "accent"} for k, w, _ in parts],
              open(os.path.join(OUT, "parts.json"), "w"))
    log("OK" if not bad else f"FAILED: {len(bad)}")


try:
    main()
except Exception:
    log("FAILED (exception):\n" + traceback.format_exc())
_log.close(); os._exit(0)
