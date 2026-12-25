# GUI pass: vt350-lite-91 -> vt350-lite-92   (headless = dry run, never saves)   vt350#59
# The five docks and the pair hanger as they will be printed (cad/studies/dock-as-printed-review.md; owner 2026-12-23, after
# printing the keyslot test piece: the proposed keyslot holds the hook and the magnet, the two wider ones don't).
#  - Slots 1..5 take the shapes of cad/parts/dock_plates_fc.py (editable histories): keyslots with their undercut back, 4 and
#    6 line walls, the ring's 0.25 clearance and relieved corners. The model and the print file come from the same code, so they
#    can't drift apart. The break-off supports are only in the print file: they are gone before the dock is mounted.
#  - The hanger: four M3 holes where there were eight, the corner on the bar relieved, a point on every lying bore
#    (cad/studies/dock_print_fixes_fc.py). Four of the pair's M3x10 go, the other four move to the new holes.
#  - Pad heights on whole layers: 13.69 -> 13.60, 13.42 -> 13.40, 10.16 -> 10.20 (what they print at anyway). The left
#    rear-top stays at 6.00 (the owner dropped its 0.16 pad in lite-72). The standoffs allow it: check "three hooks at once".
#  - The parked heads don't move. The model parks them with the screws on the magnets' axes; the keyslot's end really stops
#    them short of that, and the log says by how much.
# Checks (refuses to save on any): the new parts valid, on the old parts' back planes; per hook, with the standoff measured from the
# cowl's own spot-face: the screw goes in, slides, and can't be pulled out; one standoff position suits all three hooks; a 6x3
# magnet comes in from the back, is pressed and stops on the lip; no new overlap with the printer; lite-33's dock poses, plus the
# real parked one: every carried head clears the new parts by 2 mm (its own dock's pads by 1 mm, lite-68's rule) or
# no less than lite-91's did in the same slide; everything else untouched.
import FreeCAD, Part, json, math, os, subprocess, sys, tempfile
_REPO = os.environ.get("VT350_REPO") or (os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                         if "__file__" in globals() else "/home/dan/Code/vt350")
sys.path[:0] = [os.path.join(_REPO, d) for d in ("platform/freecad", "cad/passes", "platform/render", "cad/parts", "cad/studies")]
os.environ.update(LITE86_AS_LIB="1", LITE78_AS_LIB="1", LITE87_AS_LIB="1", DOCK_AS_LIB="1", VT350_REPO=_REPO)
import litelib, linkgeo
from litelib import MODELS
import lite78_front17 as l78, lite86_dock_cast as l86, lite87_dock_hanger as l87
import dock_plates_fc as dp, dock_print_fixes_fc as df

V = FreeCAD.Vector
SRC, DST = os.environ.get("LITE92_SRC", f"{MODELS}/vt350-lite-91.FCStd"), f"{MODELS}/vt350-lite-92.FCStd"
RED = os.environ.get("LITE92_RED", "")      # red runs: straight = lite-91's own docks (no undercut); high = the front-top pads 0.4 up
SLOTS = {1: ("Left Dock", "L"), 2: ("Dock slot 2 (L)", "L"), 3: ("Dock slot 3 (R)", "R"), 4: ("Dock slot 4 (L)", "L"), 5: ("Right Dock", "R")}
HOOKS = {"front-top": (-81.261, 452.3), "rear-top": (-61.261, 452.3), "rear-bottom": (-79.761, 404.55)}      # the parked screws' Y, Z
CHANNEL, ENTRY = 2.0, 6.0
OWNER_OK = {("[a]_Duct-4010-right", 1, "dock slot 2"): 1.60}      # lite-88: slot 1's head leaving past slot 2's dock, accepted by the owner
OWN_CLEAR = 1.0                              # a pad to its own head over the pickup slide (lite-68, owner 2026-11-18)


def build(p):
    """the five docks' shapes, each built by its own headless FreeCAD: in a window every step of a history is drawn again, and one dock
    took 1000 s instead of 30. So the dry run and the saving run place the same shapes"""
    env = {k: v for k, v in os.environ.items() if k != "DOCK_AS_LIB"}; got = {}
    if RED == "high": env["DOCK_FT_H"] = str(dp.values("slot1")["FT_H"][0] + 0.4)
    with tempfile.TemporaryDirectory(prefix="lite92-") as d:
        out = {n: os.path.join(d, f"slot{n}.brep") for n in SLOTS}
        ps = {n: subprocess.Popen(litelib.FREECADCMD + [os.path.join(_REPO, "cad/parts/dock_plates_fc.py")], env=dict(env, DOCK_PART=f"slot{n}", DOCK_BREP=out[n]), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for n in SLOTS}
        try: rc = {n: q.wait(timeout=600) for n, q in ps.items()}
        finally: [q.kill() for q in ps.values() if q.poll() is None]
        if any(rc.values()): raise RuntimeError(f"docks not built, exit codes {rc}")
        for n, f in out.items():
            B = Part.Shape(); B.read(f)
            with open(f + ".json") as h: got[n] = (B, json.load(h))
    p.log("the five docks built, headless"); return got


def to_model(sh, side, back):
    """a dock from its own frame (Z out of the back, dock_plates_fc.py) into the model"""
    s = 1 if side == "L" else -1
    m = FreeCAD.Matrix(0, 0, s, back, 0, 1, 0, dp.ORIGIN_Y, -s, 0, 0, dp.ORIGIN_Z, 0, 0, 0, 1)
    t = sh.copy(); t.transformShape(m, True, False)
    return t


def pad_height(sh, s, back, y, z):
    """the pad face round a hook: the highest flat face square to X there, above the dock's back"""
    return max(s * (f.CenterOfMass.x - back) for f in sh.Faces if isinstance(f.Surface, Part.Plane) and abs(abs(f.Surface.Axis.x) - 1) < 1e-6
               and f.distToShape(Part.Vertex(V(f.CenterOfMass.x, y, z)))[0] < 5.0)


def common(p, pairs):
    """[(a, b, what)] -> common volumes. A boolean OCC refuses is tried again solid by solid; one that still fails is a failed check"""
    out = p.volumes([(a, b) for a, b, _ in pairs])
    for i, v in enumerate(out):
        if v != float("inf"): continue
        a, b, what = pairs[i]; got = 0.0
        for q in b.Solids:
            try: got += 0.0 if a.distToShape(q)[0] > 1e-6 else a.common(q).Volume
            except Exception as e: got = float("inf"); p.check(False, f"overlap of {what}: measured ({e})"); break
        out[i] = got; p.log(f"  {what}: OCC refused the boolean; solid by solid {got:.3f} mm3 ({len(b.Solids)} solids)")
    return out


def hook(s, x, y, z, rim=3.0):
    """standoff end and M3 countersunk head (90 deg, 1.86 high) with the standoff's end face at x; s: away from the dock"""
    d = V(-s, 0, 0); k = rim - 1.5
    return Part.makeCone(1.5, rim, k, V(x, y, z), d).fuse(Part.makeCylinder(rim, 1.86 - k, V(x, y, z) + d * k, d)).removeSplitter()


def main(p):
    pr = p.open(SRC); doc = pr.doc; n0 = len(pr.leaves)
    before = {o.Name: (o.Label, pr.shapes[o.Name].Volume, pr.shapes[o.Name].BoundBox) for o in pr.leaves}
    obj = lambda lab: next(o for o in doc.Objects if o.Label == lab)
    leaves = lambda lab: [o for o in l86.tree(obj(lab)) if litelib.is_leaf(o)]
    plates = {}
    for n, (dock, side) in SLOTS.items():
        k = [o for o in leaves(dock) if o.Label.startswith("Dock Asembly")]
        p.check(len(k) == 1 and k[0].TypeId == "Part::Feature", f"slot {n}: one keyslot plate, not a link {[(o.Label, o.TypeId) for o in k]}"); plates[n] = k[0]
    hang = [o for o in pr.leaves if o.Label == l87.HANGER]; m3 = [o for o in pr.leaves if o.Label.startswith("M3x10 SHCS (ISO 4762), slot 3+4 pair")]
    p.check(len(hang) == 1 and len(m3) == 8, f"the pair hanger ({len(hang)}) and its M3x10s ({len(m3)})")
    if p.errs: return p.finish([])
    # ---- the new parts
    new, back = {}, {}; built = build(p)
    for n, (dock, side) in SLOTS.items():
        s = 1 if side == "L" else -1; old = pr.shapes[plates[n].Name]; back[n] = old.BoundBox.XMin if side == "L" else old.BoundBox.XMax
        B, info = built[n]
        p.check(abs(B.Volume - info["volume"]) < 1e-3, f"slot {n}: the shape as it was built ({B.Volume:.3f} mm3)")
        p.check(not (info["loose"] or info["no_point"] or info["failed"]), f"slot {n}: every sketch constrained, every lying bore pointed, {info['bottom']} first-layer chamfers ({info['loose']} {info['no_point']} {info['failed']})")
        N = old.copy() if RED == "straight" else to_model(B, side, back[n])
        if not N.isValid(): N.fix(1e-7, 1e-7, 1e-7)
        a, b = N.BoundBox, old.BoundBox; new[n] = N
        p.check(N.isValid() and len(N.Solids) == 1 and N.getTolerance(1) <= 0.05, f"slot {n}: one valid solid in the model, {old.Volume:.0f} -> {N.Volume:.0f} mm3")
        off = [round(v, 2) for v in ((a.XMin - b.XMin) if s == 1 else (a.XMax - b.XMax), a.YMin - b.YMin, a.YMax - b.YMax, a.ZMin - b.ZMin, a.ZMax - b.ZMax)]
        p.check(abs(off[0]) < 0.01 and all(abs(v) < 1.0 for v in off), f"slot {n}: its back in the old one's plane, its outline within 1 mm of the old one's (back, Y, Y, Z, Z: {off})")
    oh = hang[0]; Hold = pr.shapes[oh.Name]
    df.ERR.clear(); _, H, _ = df.hanger(Hold)
    p.check(not df.ERR and H.isValid() and len(H.Solids) == 1, f"the hanger: four M3 holes, corner relieved, bores pointed, one valid solid {Hold.Volume:.0f} -> {H.Volume:.0f} mm3 {df.ERR}")
    if p.errs: return p.finish([])
    # ---- the four pair screws left, heads in slot 3's new counterbores
    bb3 = back[3]; seat = bb3 - dp.SHEET["PLATE_T"][0] + dp.SHEET["LAYER"][0] * dp.PAIR["CB_LAYERS"][0]
    scr = [(f"M3x10 SHCS (ISO 4762), slot 3+4 pair Y{y:.1f} Z{z:.1f}", l87.shcs(V(seat, y, z), V(1, 0, 0), l87.M3_HEAD_R, l87.M3_HEAD_H, 1.5, l87.M3_L)) for y, z in df.SCREWS]
    for lb, sh in scr:
        v3, v4, vh = (sh.common(x).Volume for x in (new[3], new[4], H)); reach = sh.BoundBox.XMax - back[4]
        p.check(max(v3, v4, vh) < 0.01 and 4.5 < reach < dp.SHEET["PLATE_T"][0], f"{lb}: clear of slot 3, the tongue and slot 4 ({v3:.3f} {vh:.3f} {v4:.3f}); its tip {reach:.2f} into slot 4's 6.0 for the insert")
        p.check(sh.BoundBox.XMin >= bb3 - 6.0 - 1e-6, f"{lb}: its head flush in slot 3")
    # ---- every hook: the standoff from the cowl's own spot-face, the screw head in the keyslot
    park, report = {}, {}
    for n, (dock, side) in SLOTS.items():
        s = 1 if side == "L" else -1; N = new[n]; head = l86.SLOTS[n - 1][0]; duct = [o for o in leaves(head) if "MadMax dock bosses" in o.Label]
        p.check(len(duct) == 1, f"slot {n}: one cowl with the dock's bosses"); D = pr.shapes[duct[0].Name]; near, stops, held = {}, {}, {}
        for hk, (y, z) in HOOKS.items():
            spots = [f.CenterOfMass.x for f in D.Faces if isinstance(f.Surface, Part.Plane) and abs(abs(f.Surface.Axis.x) - 1) < 1e-6 and f.Area < 40
                     and f.distToShape(Part.Vertex(V(f.CenterOfMass.x, y, z)))[0] < 3.0]
            if not spots: p.check(False, f"slot {n} {hk}: the cowl's spot-face found"); continue
            spot = min(spots) if s == 1 else max(spots); L = 8.0 if side == "L" and hk == "rear-top" else 4.0
            h = pad_height(N, s, back[n], y, z); face = back[n] + s * h; near[hk] = s * (spot - face) - L      # room left when the standoff is seated; < 0: the pad pushes
            part = N.common(Part.makeBox(9, 20, 20, V(face - (7 if s == 1 else 2), y - 13, z - 10))); hit = lambda q, part=part: q.common(part).Volume
            S = hook(s, face + s * 0.02, y, z)
            path = [round(hit(S.translated(V(0, -ENTRY + 0.25 * k, 0))), 3) for k in range(18)]       # from the way in to 1.75 before the axis
            stop = next((dy / 50 for dy in range(-90, 10) if hit(S.translated(V(0, dy / 50 + 0.02, 0))) > 0.004), 0.2); stops[hk] = -stop
            held[hk] = lambda dy, S=S, hit=hit: next((k / 100 - 0.01 for k in range(1, 101) if hit(S.translated(V(s * k / 100, dy, 0))) > 0.004), 9.0)      # how far it can be pulled out at that Y
            bite = [max(hit(hook(s, face + s * 0.02, y, z, r).translated(V(s * k / 5, stop - 0.02, 0))) for k in range(1, 11)) for r in (3.0, 2.75)]
            way = Part.makeCylinder(3.2, CHANNEL - 0.05, V(face, y - ENTRY, z), V(-s, 0, 0)).common(N).Volume
            p.check(max(path) < 0.01 and way < 0.01 and 0 <= -stop < 1.7, f"slot {n} {hk}: the hook goes in and slides home ({max(path)} mm3 in the way), {-stop:.2f} short of the magnet's axis")
            free = held[hk](stop - 1.0); p.check(min(bite) > 1.0 and free < 0.3, f"slot {n} {hk}: the lip holds it: {free:.2f} mm of play 1 mm before the end, then {bite[0]:.1f} mm3 in its way (a 5.5 head: {bite[1]:.1f})")
            # the magnet, 6 x 3, from the back until it stops on the lip
            lip = h - CHANNEL; disc = lambda u, r=3.0, t=3.0: Part.makeCylinder(r, t, V(back[n] + s * (u - t), y, z), V(s, 0, 0))
            lead = lip - 3.5
            inn = disc(lead, 3.0, lead).common(N).Volume if lead > 0.2 else 0.0; press = disc(lip).common(N).Volume; stopm = disc(lip + 0.3, 3.0, 0.29).common(N).Volume
            p.check(inn < 0.01 and 0.5 < press < 3.0 and stopm > 0.5, f"slot {n} {hk}: a 6x3 magnet slides in loose ({inn:.3f}), is pressed by the six flats ({press:.2f} mm3) and stops on the lip ({stopm:.2f})")
        # one head, so one Y for all three hooks: the first to reach its end stops it. There the undercut's round end leaves almost no
        # play in X; the three pads differ by up to 0.2, so the head rests the first bit back where one X suits all three
        lo = max(-v for v in near.values())
        for k in range(0, 21):
            y_ = -max(stops.values()) - 0.05 * k; plays = {hk: held[hk](y_) for hk in held}; hi = min(plays[hk] - near[hk] for hk in near)
            if hi - lo >= 0.02: break
        park[n] = -y_; report[n] = dict(room=near, play=plays, stops_short=stops, parked_short=park[n], x_from=lo, x_to=hi)
        p.check(hi - lo >= 0.02 and max(abs(lo), abs(hi)) < 0.2, f"slot {n}: three hooks at once: room at each standoff {({q: round(v, 3) for q, v in near.items()})}, play {({q: round(v, 2) for q, v in plays.items()})}: the head can sit {lo:+.2f} to {hi:+.2f} from its drawn X")
        p.check(park[n] < 1.9, f"slot {n}: the model parks the head on the magnets' axes; it really stops {park[n]:.2f} mm short (each hook alone: {({q: round(v, 2) for q, v in stops.items()})})")
    if p.errs: return p.finish([])
    # ---- overlaps with the printer: none beyond lite-91's own
    gone = {o.Name for o in m3} | {oh.Name} | {o.Name for o in plates.values()}
    news = [(f"dock slot {n}", N, pr.shapes[plates[n].Name]) for n, N in new.items()] + [("pair hanger", H, Hold)] + [(lb, sh, None) for lb, sh in scr]
    cand = [(lb, sh, old, o) for lb, sh, old in news for o in pr.leaves if o.Name not in gone and pr.boxes[o.Name].intersect(sh.BoundBox)]
    cp = {o.Name: pr.shapes[o.Name].copy() for *_, o in cand}      # copies go to the worker pool; the model's own shapes don't
    vn = common(p, [(sh, cp[o.Name], f"{lb} and {o.Label[:50]}") for lb, sh, _, o in cand]); io = [i for i, c in enumerate(cand) if c[2] is not None]
    vo = dict(zip(io, common(p, [(cand[i][2], cp[cand[i][3].Name], f"lite-91's {cand[i][0]} and {cand[i][3].Label[:50]}") for i in io])))
    hits = [(c[0], c[3].Label[:44], round(v, 3), round(vo.get(i, 0.0), 3)) for i, (c, v) in enumerate(zip(cand, vn)) if not v <= vo.get(i, 0.0) + l86.CONTACT_TOL]
    p.check(not hits, f"no new overlap with the printer ({len(cand)} pairs; new, old mm3): {hits[:6]}")
    pairs = [(a, b) for i, a in enumerate(news) for b in news[i + 1:] if a[1].BoundBox.intersect(b[1].BoundBox)]
    hit = [(a[0], b[0], round(v, 3)) for (a, b), v in zip(pairs, common(p, [(a[1], b[1], f"{a[0]} and {b[0]}") for a, b in pairs])) if not v <= l86.CONTACT_TOL]
    p.check(not hit, f"the new parts clear of each other ({len(pairs)} pairs): {hit[:6]}")
    # ---- lite-33's dock moves, and the head where it really parks
    kb = {n: pr.shapes[plates[n].Name].BoundBox for n in SLOTS}; sweep = {}
    tubes = {n: [o for o in leaves(l86.SLOTS[n - 1][0]) if o.Label.startswith("Bowden")] for n in SLOTS}
    tubes[1] = [o for o in tubes[1] if o.Label == "Bowden Left"]; tubes[5] = [obj("Bowden Right")]
    car = {k: [o for c in l86.tree(obj(SLOTS[n][0])) if c.TypeId == "App::Part" and c.Label.startswith("Carriage") for o in l86.tree(c) if litelib.is_leaf(o)] for k, n in (("L", 1), ("R", 5))}
    olds = {lb: old for lb, _, old in news}
    for n, (dock, side) in SLOTS.items():
        cdx = kb[n].XMin - kb[1 if side == "L" else 5].XMin; mine = {c.Name for c in car[side]}
        grp = [o for o in leaves(l86.SLOTS[n - 1][0]) + leaves(dock) if not o.Label.startswith(("Bowden", "Dock Asembly", "Dock pair", "M3x10", "M5")) and o.Name not in mine] + tubes[n]
        group = [(o.Label, pr.shapes[o.Name].copy()) for o in grp] + [(o.Label, pr.shapes[o.Name].translated(V(cdx, 0, 0))) for o in car[side]]
        det = l86.DETACH if side == "L" else -l86.DETACH
        poses = [(0.0, dy) for dy in (*l86.DY_PARK, -park[n])] + [(det, dy) for dy in l86.DY_DETACH]; tasks, keys, fbs = [], [], {}
        far = l86.CLEAR + 0.3; moves = [V(dx, dy, l86.CARRIED_DZ) for dx, dy in poses]
        shift = lambda b, v: FreeCAD.BoundBox(b.XMin + v.x, b.YMin + v.y, b.ZMin + v.z, b.XMax + v.x, b.YMax + v.y, b.ZMax + v.z)
        for lab, sh in group:
            sb = sh.BoundBox                      # once: it is worked out anew at every call
            for lb, psh, _ in news:
                pb = psh.BoundBox
                hot = [(m, g) for m in moves for g in [l86.box_gap(sb, shift(pb, m * -1))] if g < far]
                if not hot: continue
                fb = fbs.setdefault(id(sh), [(f, f.BoundBox) for f in sh.Faces] if id(sh) not in fbs else None)
                for m, g in hot:                      # only the head's faces near the dock at that pose: exact for any distance under far (1.0 more: lite-91's part is a little larger)
                    q = shift(pb, m * -1); fs = [f for f, b in fb if l86.box_gap(b, q) < far + 1.0]
                    if fs: tasks.append((psh.translated(m * -1), Part.makeCompound(fs))); keys.append((lab, m.x, m.y, lb, g))      # the small part moves
        ds = p.map(litelib._t_dist, tasks); bad = [d for d in ds if isinstance(d, litelib._Err)]
        if bad: raise RuntimeError(f"distances failed on the pool: {bad[:2]}")
        res = [(max(d, k[4]), k, t) for d, k, t in zip(ds, keys, tasks)]
        own = lambda k: k[3] == f"dock slot {n}"
        ask = [r for r in res if r[0] < (OWN_CLEAR if own(r[1]) else l86.CLEAR)]
        was = p.map(litelib._t_dist, [(olds[r[1][3]].translated(V(r[1][1], r[1][2], l86.CARRIED_DZ) * -1), r[2][1]) for r in ask if olds.get(r[1][3]) is not None]) if ask else []
        it = iter(was); near = []; floor = {}        # the least lite-91 has for that part and dock anywhere in the same slide (same X): its flat face, seen where no hole was
        for (d, k, _), w in zip([a for a in ask if olds.get(a[1][3]) is not None], was): floor[k[0], k[1], k[3]] = min(w, floor.get((k[0], k[1], k[3]), w))
        for d, k, _ in ask:
            w = next(it) if olds.get(k[3]) is not None else float("inf")
            (p.log(f"  slot {n}: {k[0][:40]} @x{k[1]:+.0f} y{k[2]:+.1f} is {d:.2f} from {k[3]}, lite-91 {w:.2f} there, {floor.get((k[0], k[1], k[3]), w):.2f} at its least") if d >= floor.get((k[0], k[1], k[3]), w) - 0.01 or any(k[0].startswith(a) and n == b and k[3] == c and d >= fl for (a, b, c), fl in OWNER_OK.items()) else near.append((round(d, 2), round(w, 2), *k[:4])))
        lo_ = sorted((round(d, 2), k[0][:40], k[1], round(k[2], 2), k[3]) for d, k, _ in res)[:4]; sweep[n] = lo_[:1]; p.log(f"slot {n}: nearest {lo_}")
        pk = sorted((round(d, 2), k[0][:40], k[3]) for d, k, _ in res if k[1] == 0 and k[2] == -park[n])[:2]; p.log(f"slot {n}: parked where the keyslots really stop it: nearest {pk}")
        p.check(not near and len(res) == len(tasks) > 30, f"slot {n} ({side}): the carried head at {len(poses)} dock poses clears the new parts ({len(res)} pairs; distance, lite-91's): {near[:4]}")
    if p.errs: return p.finish([])
    # ---- write
    def put(o, sh):                       # a new shape has other faces: keep the part's one colour
        col = o.ViewObject.ShapeAppearance[0].DiffuseColor if FreeCAD.GuiUp else None
        o.Shape = l78.to_local(o, sh)
        if col: o.ViewObject.ShapeColor = col
    for n, o in plates.items(): put(o, new[n])
    put(oh, H)
    m3.sort(key=lambda o: o.Name)
    for o in m3[4:]: doc.removeObject(o.Name)
    for o, (lb, sh) in zip(m3[:4], scr): put(o, sh); o.Label = lb
    doc.recompute(); pr.refresh()
    com = lambda q: q.Solids[0].CenterOfMass
    for o, sh, lb in [(plates[n], new[n], f"slot {n}") for n in new] + [(oh, H, "hanger")] + [(o, sh, lb) for o, (lb, sh) in zip(m3[:4], scr)]:
        g = pr.shapes[o.Name]; d = abs(g.Volume - sh.Volume) + (com(g) - com(sh)).Length; p.check(d < 1e-3 and g.isValid(), f"{lb}: written in place, valid ({d:.5f})")
    p.check(len(pr.leaves) == n0 - 4, f"solids: {n0} less four M3x10 = {len(pr.leaves)}")
    ours = gone; now = {o.Name: (o.Label, pr.shapes[o.Name].Volume, pr.shapes[o.Name].BoundBox) for o in pr.leaves}
    diff = [before[k][0] for k in before if k not in ours and (k not in now or now[k][0] != before[k][0] or abs(now[k][1] - before[k][1]) > 1e-6 or (now[k][2].Center - before[k][2].Center).Length > 1e-6)]
    p.check(not diff, f"every other part as it was ({len(before) - len(ours)}): {diff[:5]}")
    p.dump({"src": os.path.basename(SRC), "volume_mm3": {n: round(s.Volume, 1) for n, s in new.items()}, "hanger_mm3": round(H.Volume, 1), "hooks": report, "nearest": sweep})
    p.check(not RED, f"not a red run ({RED!r})")
    return p.finish([(doc, DST)])


litelib.Pass("lite92_docks").run(main)
