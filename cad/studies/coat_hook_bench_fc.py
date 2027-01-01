# SPDX-License-Identifier: GPL-3.0-or-later
# STUDY: a bench kit for the coat hook (no-arm-ideas.md, idea 1). Seven small prints screwed to an upright board stand in for one dock, its two
# rails and the bundle's rear entry, at the printer's own heights and distances. How to build and use it: coat-hook-bench.md.
#   ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/studies/coat_hook_bench_fc.py
#   HOOKKIT_FROM=<edited .FCStd> ...   rebuild from a hand-edited history (its sheet and sketches), then bake and check
# Out ($HOOKKIT_OUT, default ~/Documents/VT350/prints/coat-hook-bench): coat_hook_bench.FCStd (histories + Baked_*), one .step, .stl and
# .print.json per part, the assembled set for a render; cad/data/logs/coat_hook_bench.log.
# Frame: x = the model's Y (door left, rear right), y = the model's Z (height), z = out of the board. Each part prints with its back on the bed.
# Reads cad/data/coat_hook_slide.json: the collar and bundle at 12 head positions for 4 bundle stiffnesses, checked against the solids here.
import FreeCAD, Part, MeshPart, json, math, os, sys, traceback
REPO = os.environ.get("VT350_REPO") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "platform/freecad"))
import preflight
import paramdoc as pd, printchamfer, floating
import teardrop as td
V, UP = FreeCAD.Vector, FreeCAD.Vector(0, 0, 1)
OUT = os.environ.get("HOOKKIT_OUT", os.path.expanduser("~/Documents/VT350/prints/coat-hook-bench"))
FROM, PROF = os.environ.get("HOOKKIT_FROM"), os.path.join(REPO, "cad/data/print-profile.json")
LOG = open(os.path.join(REPO, "cad/data/logs/coat_hook_bench.log"), "w"); ERR = []


def say(*a): LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()
def check(ok, msg):
    say(("ok   " if ok else "FAIL ") + msg)
    if not ok: ERR.append(msg)


PARAMS = {
    # the printer's numbers (lite-92; no_arm_ideas.py, coat_hook_slide.py), for the bundle's centre line
    "LOCK_Y": (-9.08, "docked O2S lock, model Y"), "LOCK_Z": (560.11, "lock, model Z: the bundle leaves it straight up"),
    "ENTRY_Y": (449.0, "rear entry, model Y"), "ENTRY_Z": (678.0, "rear entry, model Z"),
    "TOP_Y": (100.0, "rail: upper end, model Y"), "TOP_Z": (670.0, "rail: upper end, model Z"),
    "LOW_Y": (187.5, "rail: where the flare starts, model Y"), "LOW_Z": (636.0, "the same, model Z"),
    "LIP_Y": (225.0, "flare: its open end, model Y"), "LIP_Z": (606.0, "the same, model Z"),
    "CAB_D": (5.1, "O2S USB cable"), "TUBE_D": (4.1, "PTFE tube"),
    # collar
    "COL_LEN": (20.0, "collar: length along the bundle"), "COL_FLOOR": (1.6, "collar: floor, 8 layers"), "COL_WALL": (1.61, "collar: side walls, 4 lines"),
    "COL_CH": (9.5, "collar: channel width (tube + cable 9.2, + 0.3)"), "COL_DEEP": (5.2, "collar: channel depth"),
    "NOTCH": (0.8, "collar: tie notch depth, so the tie bears on the cable and not on the walls"), "TIE_W": (3.5, "tie notch width (2.5 mm ties)"), "TIE_Y": (6.5, "tie notches, each side of the pins"),
    "PIN_R": (2.5, "collar: pin radius"), "PIN_Z": (1.8, "pin axis over the collar's bottom: its flat side is on the bed"), "PIN_IN": (4.0, "pin reach into each cheek"),
    # cheeks
    "CHK_T": (5.0, "cheek thickness"), "GAP": (16.4, "between the cheeks: collar 12.7, a tie (1.2) on each side, 0.6 spare a side"),
    "POST_R": (5.0, "posts between the cheeks"), "SCREW_D": (4.6, "holes for #8 (4.2) wood screws"), "STOP_Y": (93.5, "the slot's closed end"),
    # head block and its ledge
    "BLK_W": (30.0, "head block: width"), "BLK_H": (50.0, "head block: height; its top is the lock"), "BLK_CH": (5.3, "its channel (cable + 0.2)"), "BLK_DEEP": (9.0, "channel depth: 0.2 less than the bundle, so the ties clamp it"),
    "LDG_T": (4.0, "ledge and guide plates"), "LDG_L": (179.0, "ledge: length"), "STOP_T": (6.0, "ledge: end stop"), "SHELF_T": (6.0, "ledge: shelf"), "SHELF_W": (24.0, "shelf's front edge, out from the board"),
    # rear guide, string roller
    "GD_R": (6.0, "guide posts: radius"), "GD_GAP": (6.0, "guide posts: gap for the bundle (5.1)"), "GD_H": (22.0, "guide posts: top, out from the board"),
    "ROL_X": (640.0, "string roller, model Y"), "ROL_R": (12.0, "roller radius"), "ROL_V": (3.0, "its V groove: depth (flanks 51 degrees, so it prints without support)"), "ROL_H": (20.0, "roller: thickness"), "ROL_BORE": (4.8, "turns on a #8 screw"),
}
PARTS = {   # print name: (what it is, why this way up, loads, fits)
    "cheek_post": ("back rail with the three posts", "flat: each rail edge is drawn in every layer",
                   [{"what": "the collar's pins rest on the rail, under 2 N", "stretch": [1, 0, 0]}], [{"what": "#8 screw (4.2) in 4.6", "clearance": 0.4, "why": "free; the screw pulls it down"}]),
    "cheek": ("front rail", "flat, as the back rail", [{"what": "the collar's pins rest on the rail, under 2 N", "stretch": [1, 0, 0]}],
              [{"what": "pins (5.0) under the keeper edge", "clearance": 1.5, "why": "slides; the keeper must never touch"}, {"what": "#8 screw (4.2) in 4.6", "clearance": 0.4, "why": "free"}]),
    "collar": ("collar for the bundle", "floor down: the pins bend along their length, which lies in the layers",
               [{"what": "pins carry the bundle, under 2 N", "stretch": [1, 0, 0]}], [{"what": "tube and cable (9.2) in the channel", "clearance": 0.3, "why": "the tube must still slide"}, {"what": "collar and tie between the cheeks", "clearance": 1.2, "why": "slides"}]),
    "head_block": ("stands in for the docking head", "on its back: the channel opens upwards", "none: a hand pushes it along the ledge", [{"what": "bundle (9.2) in 9.0 deep", "clearance": -0.2, "why": "the ties clamp it"}]),
    "ledge": ("the head's path and its docked stop", "on its back", [{"what": "a hand leans on the shelf, about 5 N", "stretch": [0, 0, 1], "accepted": "small, over a shelf 6 thick and 179 long"}], [{"what": "block on the shelf", "clearance": 0, "why": "it just stands on it"}]),
    "guide": ("the rear entry", "on its back", [{"what": "the bundle presses on the posts, under 2 N", "stretch": [0, 0, 1], "accepted": "posts 12 thick, 18 high"}], [{"what": "bundle (5.1) between the posts", "clearance": 0.9, "why": "slides and tilts"}]),
    "roller": ("the string's roller", "standing on its end", "none: 130 g of weight at most", [{"what": "#8 screw (4.2) in 4.8", "clearance": 0.6, "why": "turns freely"}]),
}

EXC = {"collar": [{"rule": "bed", "at": [x, y, 0.0], "within": 3.0, "why": "a round pin, flat where it stands on the bed: its side already leaves the bed at 44 degrees, and the flat never meets the rail"}
                  for x in (-8.78, 8.78) for y in (-1.23, 1.23)]}


def frame(x=0.0, y=0.0, z=0.0): return pd.frame(V(x, y, z), V(1, 0, 0), V(0, 1, 0))


def build(doc):
    P = pd.params(doc, PARAMS); B = {}
    def body(n): B[n] = doc.addObject("PartDesign::Body", n); return B[n]
    drop = P.COL_FLOOR + P.CAB_D / 2 - P.PIN_Z                # the pins' axis lies this far under the bundle's centre line
    posts = [(94.0, 690.0), (213.0, 690.0), (213.0, 594.0)]
    th1 = math.atan2(PARAMS["TOP_Z"][0] - PARAMS["LOW_Z"][0], PARAMS["LOW_Y"][0] - PARAMS["TOP_Y"][0]); th2 = math.atan2(PARAMS["LOW_Z"][0] - PARAMS["LIP_Z"][0], PARAMS["LIP_Y"][0] - PARAMS["LOW_Y"][0])
    f = lambda t: round(1 / math.cos(t), 4)
    slope = (P.TOP_Z - P.LOW_Z) / (P.LOW_Y - P.TOP_Y); e0 = P.TOP_Z - drop - P.PIN_R * f(th1)
    corners = [((82, 654), 6), ((181, 615), 6), ((199, 582), 6), ((P.LIP_Y, 582), 4), ((P.LIP_Y, P.LIP_Z - drop - P.PIN_R * f(th2)), 2),
               ((P.LOW_Y, P.LOW_Z - drop - P.PIN_R * f(th1)), 20), ((P.STOP_Y, e0 + (P.TOP_Y - P.STOP_Y) * slope), 1.5), ((P.STOP_Y, 677), 1.5), ((P.LIP_Y, 666), 2), ((P.LIP_Y, 700), 6), ((82, 700), 6)]
    for n in ("cheek_post", "cheek"):
        b = body(n); pd.pad(b, pd.polygon(b, n + "_outline", frame(), corners), P.CHK_T, name=n + "_plate")
        if n == "cheek_post": pd.pad(b, pd.circles(b, "posts", frame(), posts, P.POST_R), P.CHK_T + P.GAP, name="post_pads")
        pd.pocket(b, pd.circles(b, n + "_screws", frame(), posts, P.SCREW_D / 2), name=n + "_holes")
    b = body("collar"); w = P.COL_CH / 2 + P.COL_WALL; h = P.COL_FLOOR + P.COL_DEEP; n2 = P.COL_LEN / 2
    rect = lambda b, n, x0, x1, y0, y1, fr=None, r=None: pd.outline(b, n, fr or frame(), [((x0, y0), r), ((x1, y0), r), ((x1, y1), r), ((x0, y1), r)])
    pd.pad(b, rect(b, "col_out", -w, w, -n2, n2), h, name="col_block")
    pd.pad(b, pd.circles(b, "col_pin", pd.frame(V(0, 0, 0), V(0, 1, 0), V(0, 0, 1)), [(0, P.PIN_Z)], P.PIN_R), P.GAP + P.PIN_IN * 2, symmetric=True, name="col_pins")
    pd.pocket(b, rect(b, "col_bed", -20, 20, -12, 12), 5, name="col_flat")
    top = frame(z=PARAMS["COL_FLOOR"][0] + PARAMS["COL_DEEP"][0])
    sk = rect(b, "col_ch", -P.COL_CH / 2, P.COL_CH / 2, -12, 12, top); sk.setExpression("Placement.Base.z", h.expr); pd.pocket(b, sk, P.COL_DEEP, name="col_channel")
    for s, t in ((-1, "a"), (1, "b")):
        y0, y1 = (P.TIE_Y - P.TIE_W / 2, P.TIE_Y + P.TIE_W / 2) if s > 0 else (-P.TIE_Y - P.TIE_W / 2, -P.TIE_Y + P.TIE_W / 2)
        sk = rect(b, "col_n" + t, -20, 20, y0, y1, top); sk.setExpression("Placement.Base.z", h.expr); pd.pocket(b, sk, P.NOTCH, name="col_notch" + t)
    b = body("head_block"); mid = P.CHK_T + P.GAP / 2 - P.LDG_T; floor = mid - (P.CAB_D + P.TUBE_D) / 2; th = floor + P.BLK_DEEP
    pd.pad(b, rect(b, "blk_out", -P.BLK_W / 2, P.BLK_W / 2, 0, P.BLK_H, r=3), th, name="blk_block")
    sk = rect(b, "blk_ch", -P.BLK_CH / 2, P.BLK_CH / 2, -2, P.BLK_H + 2, frame(z=th.value)); sk.setExpression("Placement.Base.z", th.expr); pd.pocket(b, sk, P.BLK_DEEP, name="blk_channel")
    for y, t in ((10, "a"), (38, "b")): pd.pocket(b, rect(b, "blk_t" + t, y, y + 4, 1.2, 3.2, pd.frame(V(0, 0, 0), V(0, 1, 0), V(0, 0, 1))), name="blk_tie" + t)
    b = body("ledge"); x0 = P.LOCK_Y - P.BLK_W / 2 - P.STOP_T; s1 = P.LOCK_Z - P.BLK_H; s0 = s1 - P.SHELF_T
    pd.pad(b, rect(b, "ldg_out", x0, x0 + P.LDG_L, s0 - 18, s1 + 30, r=4), P.LDG_T, name="ldg_plate")
    pd.pad(b, rect(b, "ldg_shelf", x0, x0 + P.LDG_L, s0, s1), P.SHELF_W, name="ldg_shelf_pad")
    pd.pad(b, rect(b, "ldg_stop", x0, x0 + P.STOP_T, s0, s1 + 20), P.SHELF_W, name="ldg_stop_pad")
    pd.pocket(b, pd.circles(b, "ldg_screws", frame(), [(x0 + 15, s0 - 9), (x0 + P.LDG_L - 15, s0 - 9)], P.SCREW_D / 2), name="ldg_holes")
    b = body("guide"); o = P.GD_GAP / 2 + P.GD_R
    pd.pad(b, rect(b, "gd_out", P.ENTRY_Y - 15, P.ENTRY_Y + 15, P.ENTRY_Z - 31, P.ENTRY_Z + 31, r=6), P.LDG_T, name="gd_plate")
    pd.pad(b, pd.circles(b, "gd_posts", frame(), [(P.ENTRY_Y, P.ENTRY_Z - o), (P.ENTRY_Y, P.ENTRY_Z + o)], P.GD_R), P.GD_H, name="gd_post_pads")
    pd.pocket(b, pd.circles(b, "gd_screws", frame(), [(P.ENTRY_Y, P.ENTRY_Z - 24), (P.ENTRY_Y, P.ENTRY_Z + 24)], P.SCREW_D / 2), name="gd_holes")
    b = body("roller"); zc = P.CHK_T + P.GAP / 2; xz = pd.frame(V(0, 0, 0), V(1, 0, 0), V(0, 0, 1))
    pd.pad(b, pd.circles(b, "rol_out", frame(), [(0, 0)], P.ROL_R), P.ROL_H, name="rol_disc")
    pd.groove(b, pd.polygon(b, "rol_v", xz, [((P.ROL_R - P.ROL_V, zc), None), ((P.ROL_R + 1, zc - (P.ROL_V + 1) * 1.25), None), ((P.ROL_R + 1, zc + (P.ROL_V + 1) * 1.25), None)]), name="rol_groove")
    pd.pocket(b, pd.circles(b, "rol_bore", frame(), [(0, 0)], P.ROL_BORE / 2), name="rol_hole")
    doc.recompute(); return B


def bake(n, sh):
    """Print preparation, outside the tree: points on lying holes (none here but checked), then the bed chamfer."""
    t = json.load(open(PROF))["teardrop"]; sh = td.teardrop(sh, UP, t["flank_deg"], t["apex"], t["overhang_deg"])
    sh = sh[0] if isinstance(sh, tuple) else sh; c = dict(printchamfer.profile(PROF)); c["top"] = 0.0
    out, info = printchamfer.chamfer(sh, UP, **c); say(f"     {n}: bed chamfer on {info.get('bottom')} edges, skipped {info.get('skipped')}, failed {info.get('failed')}")
    return out


def collar_at(sh, v, q, tilt):
    """The collar on the bundle at q (model Y, Z), turned to its slope: its long side along the bundle, its floor down."""
    s = sh.copy(); c = V(0, 0, v["COL_FLOOR"] + v["CAB_D"] / 2); s.translate(-c)
    s.transformShape(FreeCAD.Matrix(0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1), True)        # collar y -> x, z -> y, x -> z
    s.rotate(V(0, 0, 0), UP, tilt); s.translate(V(q[0], q[1], v["CHK_T"] + v["GAP"] / 2)); return s


def main():
    os.makedirs(OUT, exist_ok=True)
    if FROM:
        doc = FreeCAD.openDocument(FROM)
        for o in [o for o in doc.Objects if o.Name.startswith("Baked_")]: doc.removeObject(o.Name)
        doc.recompute(); B = {n: doc.getObject(n) for n in PARTS}
    else: doc = FreeCAD.newDocument("coat_hook_bench"); B = build(doc)
    v = {k: float(doc.getObject("Params").get(k)) for k in PARAMS}
    sk = [o for o in doc.Objects if o.isDerivedFrom("Sketcher::SketchObject")]
    check(all(o.FullyConstrained and not o.ConflictingConstraints and not o.RedundantConstraints for o in sk), f"history: {len(sk)} sketches fully constrained")
    bad = [o.Label for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]; check(not bad, f"history: every feature recomputes {bad}")
    K = {}
    for n in PARTS:
        K[n] = bake(n, B[n].Shape.copy()); s = K[n]; b = s.BoundBox
        check(s.isValid() and len(s.Solids) == 1 and abs(b.ZMin) < 1e-6 and max(b.XLength, b.YLength) < 225, f"{n}: one solid on the bed, {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f}, {s.Volume / 1000 * 1.27:.0f} g solid")
        o = doc.addObject("Part::Feature", "Baked_" + n); o.Shape = s; o.Visibility = False
        what, why, loads, fits = PARTS[n]; s.exportStep(os.path.join(OUT, n + ".step"))
        json.dump(dict(up=[0, 0, 1], why_up=why, loads=loads, fits=fits, top_chamfer="none", exceptions=EXC.get(n, [])), open(os.path.join(OUT, n + ".print.json"), "w"), indent=1)
        p = s.copy(); p.translate(V(-b.Center.x, -b.Center.y, 0)); stl = os.path.join(OUT, n + ".stl"); p.exportStl(stl)
        check(not floating.floating_starts(*floating.stl_triangles(stl), tol=0.01), f"{n}: nothing starts in mid air"); h = floating.hanging_edges(p, 0.0)
        check(n == "head_block" or not h, f"{n}: no edge hangs by its ends {h}")
        if n == "head_block": check(all(abs(q[2] - 3.2) < .3 if isinstance(q, (tuple, list)) and len(q) > 2 and isinstance(q[2], float) else True for q in h), f"head_block: only the two tie tunnels' roofs hang, 4 mm wide (the profile allows 5): {h}")
    # the assembly
    A = {n: K[n].copy() for n in PARTS}
    A["cheek"].translate(V(0, 0, v["CHK_T"] + v["GAP"])); A["roller"].translate(V(v["ROL_X"], v["ENTRY_Z"] - v["ROL_R"] + v["ROL_V"], 0))
    blk = lambda dy: (lambda s: (s.translate(V(v["LOCK_Y"] + dy, v["LOCK_Z"] - v["BLK_H"], v["LDG_T"])), s)[1])(K["head_block"].copy())
    A["head_block"] = blk(0); check(A["head_block"].common(A["ledge"]).Volume < 1e-3 and A["head_block"].distToShape(A["ledge"])[0] < 1e-6, "docked: the block stands on the ledge, against its stop")
    check(abs(A["head_block"].BoundBox.YMax - v["LOCK_Z"]) < 1e-6, f"the block's top is the lock, height {v['LOCK_Z']}")
    fixed = A["cheek_post"].fuse(A["cheek"]); D = json.load(open(os.path.join(REPO, "cad/data/coat_hook_slide.json"))); mid = v["CHK_T"] + v["GAP"] / 2
    check([list(x) for x in D["rail"]] == [[v["TOP_Y"], v["TOP_Z"]], [v["LOW_Y"], v["LOW_Z"]], [v["LIP_Y"], v["LIP_Z"]]], "the rail is the one coat_hook_slide.py walked")
    posts = A["cheek_post"].common(Part.makeBox(400, 400, v["GAP"] - .02, V(0, 400, v["CHK_T"] + .01))); rest = posts.fuse([A["ledge"]])
    for c in D["cases"]:
        hit, gap, tail = 0.0, 1e9, 1e9
        for s in c["steps"]:
            k = collar_at(K["collar"], v, s["q"], s["tilt"]); hit = max(hit, k.common(fixed).Volume); tail = min(tail, k.distToShape(posts)[0])
            w = Part.makePolygon([V(x, y, mid) for x, y in s["X"]]); gap = min(gap, w.distToShape(posts)[0])
        last = c["steps"][-1]["q"]
        check(hit < 4.0, f"EI {c['EI']:.0f}: the collar never runs into the cheeks at {len(c['steps'])} head positions (most overlap {hit:.2f} mm3, a pin's edge on the rail)")
        check(gap > v["CAB_D"] / 2 + 1 and tail > 1, f"EI {c['EI']:.0f}: bundle {gap - v['CAB_D'] / 2:.1f} and collar {tail:.1f} mm clear of the posts"); check(last[0] - v["PIN_R"] - v["STOP_Y"] > 3, f"EI {c['EI']:.0f}: docked, the pin stops {last[0] - v['PIN_R'] - v['STOP_Y']:.1f} mm short of the slot's end")
    b = K["collar"].optimalBoundingBox(False); check(abs(b.XLength - v["GAP"] - 2 * v["PIN_IN"]) < .01, f"pins reach {v['PIN_IN']} into each {v['CHK_T']} cheek; off centre at the worst {v['PIN_IN'] - (v['GAP'] - v['COL_CH'] - 2 * v['COL_WALL']) / 2:.2f}")
    asm = os.path.join(OUT, "assembled"); os.makedirs(asm, exist_ok=True); st = D["cases"][1]["steps"][-1]
    A["collar"] = collar_at(K["collar"], v, st["q"], st["tilt"]); A["board"] = Part.makeBox(750, 300, 18, V(-60, 440, -18))
    def tube(r, dz):                                          # for the picture only: short cylinders, a sweep along this curve can crash OCC
        pts = [V(x, y, mid + dz) for x, y in [[st["X"][0][0], v["LOCK_Z"] - v["BLK_H"]]] + st["X"] + [[490, 678]]]
        return Part.makeCompound([Part.makeCylinder(r, (b - a).Length, a, b - a) for a, b in zip(pts, pts[1:])] + [Part.makeSphere(r, p) for p in pts[1:-1]])
    A["cable"], A["tube"] = tube(v["CAB_D"] / 2, 2.05), tube(v["TUBE_D"] / 2, -2.55)
    role = dict(board="frame", cable="hardware", tube="accent", collar="accent", head_block="accent")
    for n, s in A.items(): MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.3, Relative=False).write(os.path.join(asm, n + ".stl"))
    json.dump([dict(file=n + ".stl", label=n, role=role.get(n, "printed")) for n in A], open(os.path.join(asm, "parts.json"), "w"))
    doc.License, doc.LicenseURL, doc.CreatedBy = "GPL-3.0-or-later", "https://www.gnu.org/licenses/gpl-3.0.html", "dvystrcil"
    doc.recompute(); doc.saveAs(os.path.join(OUT, "coat_hook_bench.FCStd"))


try: main()
except Exception: ERR.append("crashed"); say(traceback.format_exc())
say("coat-hook-bench: " + ("OK" if not ERR else f"FAILED, {len(ERR)} problems")); LOG.close(); os._exit(0)
