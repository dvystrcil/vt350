# SPDX-License-Identifier: GPL-3.0-or-later
"""The frame FEM study (vt350#322): how far the extrusion frame moves under the printer's loads, and its first natural
frequencies, for each joint style. Plain python3 + CalculiX (ccx); read-only on every input; never opens FreeCAD.

    python3 cad/studies/frame_fem.py [N]      # N = lite-N (default: the newest index in ~/Documents/VT350)
    CCX=<ccx binary> (default ~/.cache/vt350-ccx/bin/ccx.sh; notes/scripts.md says how to get it from the AppImage)

Inputs: the model's part index (<model>.parts.json: the frame bars, the joint plates, the feet), the profiles' section
values (cad/data/extrusion_sections.json), the masses (cad/data/frame_fem_masses.json: published figures and
estimates, since the CAD can't give them) and max_accel (cad/klipper/printer.cfg). Writes cad/data/frame_fem.json,
cad/data/logs/frame_fem.log (ends "frame_fem: OK" or "frame_fem: FAILED") and notes/reference/frame-fem.html.

The model (platform/fem/frame.py): each frame bar a beam with its profile's section; touching bars joined at their
centre lines; the Monolith rear plates join the gantry's rear 2020 to the side 2040s; the four feet pinned (they stand
on the floor; they don't clamp it). The bed frame rides on Z, so it is a mass, not structure.

Cases (each for every joint style):
  - accel_y: the gantry and head accelerate in Y at max_accel. The belts' pull lands on the XY motors at the rear.
  - accel_x at the gantry's front, middle and rear: the head accelerates in X; the X beam pushes on the Y rails
    through the XY joints.
  - gravity: every mass and the bars' own weight, standing on the feet.
  - lift: picked up by the four top corners (no EMU).
  - modes: the first natural frequencies with every mass on.
The analysis is linear: deflections scale with acceleration and mass. Each acceleration case also gives the
compliance (um per N), so a weighed toolhead or a tuned max_accel needs no rerun.
"""
import glob
import html
import json
import math
import os
import re
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "platform", "fem"))
import frame as F                                             # noqa: E402

MODELS = os.environ.get("VT350_MODELS", os.path.expanduser("~/Documents/VT350"))
CCX = os.environ.get("CCX", os.path.expanduser("~/.cache/vt350-ccx/bin/ccx.sh"))
SECTIONS = os.path.join(REPO, "cad", "data", "extrusion_sections.json")
MASSES = os.path.join(REPO, "cad", "data", "frame_fem_masses.json")
PRINTER_CFG = os.path.join(REPO, "cad", "klipper", "printer.cfg")
OUT_JSON = os.path.join(REPO, "cad", "data", "frame_fem.json")
LOG = os.path.join(REPO, "cad", "data", "logs", "frame_fem.log")
PAGE = os.path.join(REPO, "notes", "reference", "frame-fem.html")

FRAME_GROUP = "4040-350 VT Frame v12"
PROFILE = re.compile(r"(2020|2040|4040)")
PLATE = re.compile(r"VT9-R[LR][AB]$")                         # the Monolith rear plates (milled 6061)
FASTENER = re.compile(r"Screw|SHCS|BHCS|FHCS|Bolt", re.I)
FOOT = re.compile(r"Levelling foot \d T-slot bracket")
# the joint styles of vt350#7 (full blind joints, or hybrid countersunk) need measured rotational stiffnesses; until
# then the study brackets them: rigid, and two bolted-joint springs a decade apart
STYLES = [{"name": "rigid", "k_rot": None},
          {"name": "bolted, stiff (k_rot 1e7 N mm/rad, placeholder)", "k_rot": 1e7},
          {"name": "bolted, loose (k_rot 1e6 N mm/rad, placeholder)", "k_rot": 1e6}]
# where the gantry's XY joints ride (model mm): on the side Y 2040s' tops, the MGN9 Y rails' line
Y_RAILS = {"left": (-500.0, 440.0), "right": (10.0, 440.0)}   # (X, Z) of the bars' centre lines
RAIL_Y = (-52.0, 438.0)                                       # the MGN9 rails' extent along Y
GANTRY_Y = {"front": 0.0, "middle": 200.0, "rear": 400.0}     # the XY joints' centre Y for the accel_x cases
MOTORS = [(-500.0, 460.0, 440.0), (10.0, 460.0, 440.0)]       # the Monolith rear blocks (XY motors) on the Y 2040s
LIFT = [(-500.0, -100.0, 670.0), (10.0, -100.0, 670.0), (-500.0, 500.0, 670.0), (10.0, 500.0, 670.0)]
SNAP_MAX = 45.0                                               # mm: a load point further than this from a bar is an error


def newest():
    ns = [int(m.group(1)) for f in glob.glob(os.path.join(MODELS, "vt350-lite-*.parts.json"))
          if (m := re.search(r"vt350-lite-(\d+)\.parts\.json$", f))]
    if not ns:
        raise F.FrameError(f"no vt350-lite-N.parts.json in {MODELS}")
    return max(ns)


def max_accel():
    for line in open(PRINTER_CFG):
        m = re.match(r"\s*max_accel\s*:\s*([\d.]+)", line)
        if m:
            return float(m.group(1))
    raise F.FrameError("no max_accel in printer.cfg")


def seg_dist(bar, p):
    t = min(max(p[bar.axis], bar.lo), bar.hi)
    q = bar.point(t)
    return math.dist(q, p), t


def snap(bars, p):
    """A model point -> (bar index, t): the nearest bar, at the point's own coordinate along it."""
    d, i, t = min((seg_dist(b, p)[0], i, seg_dist(b, p)[1]) for i, b in enumerate(bars))
    if d > SNAP_MAX:
        raise F.FrameError(f"point {p} is {d:.0f} mm from the nearest bar ({bars[i].label!r})")
    return i, t


class Study:
    def __init__(self, n):
        self.n = n
        self.t0 = time.time()
        self.lines = []
        self.index_path = os.path.join(MODELS, f"vt350-lite-{n}.parts.json")
        self.ix = json.load(open(self.index_path))
        sec = json.load(open(SECTIONS))
        self.profiles, self.material = sec["profiles"], sec["material"]
        self.masses = json.load(open(MASSES))["masses"]
        self.accel = max_accel()

    def log(self, s):
        self.lines.append(f"[{time.time() - self.t0:6.1f}s] {s}")
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "w") as f:
            f.write("\n".join(self.lines) + "\n")

    # ---- the model
    def build(self):
        sel = lambda p: FRAME_GROUP in p["path"] and "Bed frame" not in p["path"] and PROFILE.match(p["label"])
        self.bars = F.bars_from_index(self.ix, self.profiles, select=sel)
        jt = [tuple(j) + ("touch",) * (5 - len(j)) for j in F.joints(self.bars)]
        pj = F.plate_joints(self.bars, self.ix, lambda p: PLATE.match(p["label"]),
                            fastener=lambda p: bool(FASTENER.search(p["label"])))
        self.jts = jt + pj
        g = F.groups(len(self.bars), self.jts)
        if len(g) != 1:
            raise F.FrameError(f"the frame is in {len(g)} pieces: {[[self.bars[i].label for i in x] for x in g[1:]]}")
        self.feet = F.supports(self.bars, self.ix, lambda p: bool(FOOT.match(p["label"])))
        if len(self.feet) != 4:
            raise F.FrameError(f"{len(self.feet)} feet, expected 4")
        # every point a load or a result needs, as a station (a node)
        pts = list(MOTORS) + list(LIFT)
        for y in GANTRY_Y.values():
            pts += [(x, y, z) for x, z in Y_RAILS.values()]
        for m in self.masses:
            if isinstance(m["at"], list):
                pts += [tuple(p) for p in m["at"]]
        self.snapped = {p: snap(self.bars, p) for p in pts}
        stations = list(self.feet) + list(self.snapped.values())
        self.mesh = F.Mesh(self.bars, self.jts, stations=stations)
        self.rail_bars = [snap(self.bars, (x, 200.0, z))[0] for x, z in Y_RAILS.values()]
        bar_kg = sum(self.profiles[b.profile]["A"] * (b.hi - b.lo) for b in self.bars) * self.material["rho"] * 1e3
        self.log(f"lite-{self.n}: {len(self.bars)} frame bars ({bar_kg:.1f} kg of extrusion), {len(jt)} touching joints, "
                 f"{len(pj)} plate joints, {len(self.feet)} feet; {len(self.mesh.nodes)} nodes, "
                 f"{len(self.mesh.elems)} beam elements, {len(self.mesh.links)} joint links")
        self.bar_kg = bar_kg

    def node(self, p):
        return self.mesh.at(*self.snapped[p])

    def mass_nodes(self, gantry_y, emu=True):
        """[(node, t)] for every mass; the moving ones at the gantry's Y."""
        out = []
        for m in self.masses:
            if not emu and m["name"].startswith("EMU"):
                continue
            pts = m["at"] if isinstance(m["at"], list) else [(x, gantry_y, z) for x, z in Y_RAILS.values()]
            for p in pts:
                out.append((self.node(tuple(p)), m["kg"] / len(pts) / 1000.0))      # kg -> t
        return out

    def moving(self, kind):
        return sum(m["kg"] for m in self.masses if m.get("moves") in kind)

    # ---- the cases
    def cases(self):
        feet = [(self.mesh.at(i, t), 1, 3) for i, t in self.feet]
        a = self.accel
        out = []
        m_y = self.moving(("xy", "y"))                       # kg moving in Y
        f_y = m_y * a / 1000.0                               # N
        out.append(dict(name="accel_y", kind="static", fixed=feet, force=f_y, dof=2, moving_kg=m_y,
                        loads=[(self.node(p), 2, -f_y / len(MOTORS)) for p in MOTORS],
                        about=f"gantry + head ({m_y:.2f} kg) accelerating in Y at {a:g} mm/s^2: {f_y:.2f} N into the "
                              "XY motors through the belts"))
        m_x = self.moving(("xy",))
        f_x = m_x * a / 1000.0
        for where, y in GANTRY_Y.items():
            nodes = [self.node((x, y, z)) for x, z in Y_RAILS.values()]
            out.append(dict(name=f"accel_x_{where}", kind="static", fixed=feet, force=f_x, dof=1, moving_kg=m_x,
                            loads=[(n, 1, -f_x / len(nodes)) for n in nodes], probe=nodes,
                            about=f"head ({m_x:.2f} kg) accelerating in X at {a:g} mm/s^2, gantry at Y {y:g}: "
                                  f"{f_x:.2f} N across the Y rails"))
        out.append(dict(name="gravity", kind="static", fixed=feet, masses=self.mass_nodes(GANTRY_Y["middle"]),
                        accel=(0.0, 0.0, 9810.0), gravity=True, dof=3,
                        about="every mass and the bars' own weight, standing on the feet"))
        out.append(dict(name="lift", kind="static", fixed=[(self.node(p), 1, 3) for p in LIFT],
                        masses=self.mass_nodes(GANTRY_Y["middle"], emu=False), accel=(0.0, 0.0, 9810.0),
                        gravity=True, dof=3, about="picked up by the four top corners, the EMU off"))
        out.append(dict(name="modes", kind="frequency", fixed=feet, masses=self.mass_nodes(GANTRY_Y["middle"]),
                        modes=8, about="natural frequencies, every mass on, gantry in the middle"))
        return out

    def measure(self, case, u):
        """Translations in um: the load points along the load, the Y rails' worst, the frame's worst."""
        tr = {n: v[:3] for n, v in u.items()}
        mag = {n: math.sqrt(sum(c * c for c in v)) * 1000.0 for n, v in tr.items()}
        rail = [self.mesh.at(i, t) for (i, t) in self.mesh._at if i in self.rail_bars and RAIL_Y[0] <= t <= RAIL_Y[1]]
        rail = sorted(set(rail))
        d = case.get("dof", 1) - 1
        r = {"max_um": round(max(mag.values()), 2),
             "max_at": self.where(max(mag, key=mag.get)),
             "rails_max_um": round(max(mag[n] for n in rail), 2),
             "rails_max_along_um": round(max(abs(tr[n][d]) for n in rail) * 1000.0, 2)}
        probe = case.get("probe") or [n for n, _, _ in case.get("loads", [])]
        if probe:
            r["at_load_um"] = round(max(abs(tr[n][d]) for n in probe) * 1000.0, 2)
        if case.get("force"):
            r["compliance_um_per_N"] = round(r["rails_max_along_um"] / case["force"], 3)
        return r

    def where(self, n):
        for (i, t), m in self.mesh._at.items():
            if m == n:
                return f"{self.bars[i].label} at {'XYZ'[self.bars[i].axis]} {t:.0f}"
        return f"node {n}"

    def run(self):
        if not (os.path.isfile(CCX) and os.access(CCX, os.X_OK)):
            raise F.FrameError(f"no ccx at {CCX} (set CCX)")
        self.build()
        cases = self.cases()
        res = {"model": f"vt350-lite-{self.n}", "index": os.path.basename(self.index_path),
               "generated": time.strftime("%Y-%m-%d %H:%M %Z"), "max_accel": self.accel,
               "frame": {"bars": len(self.bars), "joints": len(self.jts), "extrusion_kg": round(self.bar_kg, 2)},
               "masses_kg": {m["name"]: m["kg"] for m in self.masses}, "styles": [], "cases": {}}
        self.shapes = {}
        with tempfile.TemporaryDirectory(prefix="frame_fem.") as wd:
            for st in STYLES:
                res["styles"].append(st["name"])
                self.log(f"joint style: {st['name']}")
                for c in cases:
                    out = F.run(F.deck(self.mesh, self.profiles, self.material, st, c), wd, CCX, c["name"])
                    row = res["cases"].setdefault(c["name"], {"about": c["about"], "by_style": {}})
                    if c["kind"] == "frequency":
                        row["by_style"][st["name"]] = {"freq_hz": [round(f, 1) for f in out["freq_hz"]]}
                        self.log(f"   {c['name']:16s} {', '.join(f'{f:.1f}' for f in out['freq_hz'][:6])} Hz")
                    else:
                        r = self.measure(c, out["u"])
                        row["by_style"][st["name"]] = r
                        if st is STYLES[0]:
                            self.shapes[c["name"]] = out["u"]
                        self.log(f"   {c['name']:16s} rails {r['rails_max_along_um']:8.2f} um along the load "
                                 f"({r['rails_max_um']:.2f} total), frame max {r['max_um']:.2f} um at {r['max_at']}"
                                 + (f"; {r['compliance_um_per_N']} um/N" if "compliance_um_per_N" in r else ""))
        # what the joint style costs: the loosest against rigid
        lo, hi = STYLES[0]["name"], STYLES[-1]["name"]
        cmp_ = {}
        for name, row in res["cases"].items():
            a, b = row["by_style"][lo], row["by_style"][hi]
            if "freq_hz" in a:
                cmp_[name] = f"first mode {a['freq_hz'][0]:.1f} Hz rigid, {b['freq_hz'][0]:.1f} Hz loose"
            else:
                k = a["rails_max_along_um"]
                cmp_[name] = (f"rails {k:.2f} um rigid, {b['rails_max_along_um']:.2f} um loose "
                              f"(x{b['rails_max_along_um'] / k:.1f})" if k else "")
        res["style_difference"] = cmp_
        for k, v in cmp_.items():
            self.log(f"joint style difference, {k}: {v}")
        self.res = res
        with open(OUT_JSON, "w") as f:
            json.dump(res, f, indent=1)
        write_page(self)
        self.log(f"wrote {os.path.relpath(OUT_JSON, REPO)}, {os.path.relpath(PAGE, REPO)}")
        self.log("frame_fem: OK")


# ---- the reference page
def frame_svg(st, case, view, scale):
    """The frame's centre lines, undeformed (grey) and deflected (orange, x scale), in one view: 'front' (X, Z) or
    'top' (X, Y)."""
    mesh, u = st.mesh, st.shapes[case]
    a, b = (0, 2) if view == "front" else (0, 1)
    pts = [(p[a], p[b]) for p in mesh.nodes]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    pad, W = 40.0, 460.0
    s = (W - 2 * pad) / max(max(xs) - min(xs), max(ys) - min(ys))
    H = (max(ys) - min(ys)) * s + 2 * pad
    X = lambda x: pad + (x - min(xs)) * s
    Y = lambda y: H - pad - (y - min(ys)) * s
    def lines(off, cls):
        o = []
        for n1, n2, _ in mesh.elems:
            p1, p2 = mesh.nodes[n1 - 1], mesh.nodes[n2 - 1]
            d1, d2 = (u.get(n1, (0,) * 6), u.get(n2, (0,) * 6)) if off else ((0,) * 6, (0,) * 6)
            x1, y1 = p1[a] + scale * d1[a], p1[b] + scale * d1[b]
            x2, y2 = p2[a] + scale * d2[a], p2[b] + scale * d2[b]
            o.append(f'<line x1="{X(x1):.1f}" y1="{Y(y1):.1f}" x2="{X(x2):.1f}" y2="{Y(y2):.1f}" class="{cls}"/>')
        return "".join(o)
    return (f'<svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="{view} view">' + lines(False, "u0")
            + lines(True, "u1") + "</svg>")


def write_page(st):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from printer_dimensions import CSS
    r, e = st.res, (lambda s: html.escape(str(s)))
    styles = r["styles"]
    head = "<tr><th>Case</th>" + "".join(f"<th>{e(s)}</th>" for s in styles) + "</tr>"
    rows = []
    for name, row in r["cases"].items():
        cells = []
        for s in styles:
            v = row["by_style"][s]
            if "freq_hz" in v:
                cells.append(", ".join(f"{f:.1f}" for f in v["freq_hz"][:4]) + " Hz")
            else:
                cells.append(f"{v['rails_max_along_um']:.2f} µm" + (f"<br><small>{v['compliance_um_per_N']} µm/N</small>"
                                                                    if "compliance_um_per_N" in v else ""))
        rows.append(f"<tr><td><b>{e(name)}</b><br><small>{e(row['about'])}</small></td>"
                    + "".join(f"<td class=n>{c}</td>" for c in cells) + "</tr>")
    fig_case = "accel_x_middle"
    peak = max(max(abs(c) for c in v[:3]) for v in st.shapes[fig_case].values()) or 1e-9
    scale = 60.0 / peak                                      # the largest deflection drawn 60 mm long
    rigid = r["cases"]
    ay, ax = rigid["accel_y"]["by_style"][styles[0]], rigid["accel_x_middle"]["by_style"][styles[0]]
    modes = rigid["modes"]["by_style"][styles[0]]["freq_hz"]
    masses = "".join(f"<tr><td>{e(m['name'])}</td><td class=n>{m['kg']:.2f}</td><td>{e(m['source'])}</td></tr>"
                     for m in st.masses)
    diff = "".join(f"<li><b>{e(k)}</b>: {e(v.replace(' um', ' µm'))}</li>" for k, v in r["style_difference"].items() if v)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Frame FEM</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>{CSS}
svg line.u0{{stroke:var(--muted);stroke-width:1.2;opacity:.5}} svg line.u1{{stroke:#e2662a;stroke-width:1.6}}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Reference · {e(r["model"])} · generated {e(r["generated"])}</div>
  <h1>Frame FEM</h1>
  <p>How far the VT350's extrusion frame moves under its own loads, and how fast it rings. A beam model of the
  {r["frame"]["bars"]} frame bars ({r["frame"]["extrusion_kg"]:.1f} kg of extrusion) solved by CalculiX, written by
  <code>cad/studies/frame_fem.py</code> from the model's part index on every run.</p>
</header>
<div class="stats">
  <div class="stat vol"><small>Y rails, head accelerating in X</small><b>{ax["rails_max_along_um"]:.2f} µm</b><small>gantry mid-Y, max_accel {r["max_accel"]:g} mm/s², rigid joints</small></div>
  <div class="stat vol"><small>Y rails, gantry accelerating in Y</small><b>{ay["rails_max_along_um"]:.2f} µm</b><small>rigid joints</small></div>
  <div class="stat out"><small>First natural frequency</small><b>{modes[0]:.1f} Hz</b><small>every mass on, rigid joints</small></div>
</div>
<section class="note">
  <h2>Results by joint style</h2>
  <p>Deflection of the Y rails along the load, in µm (the frame's worst point is in the JSON). Acceleration cases also
  give the compliance: multiply by the force for another toolhead mass or max_accel.</p>
  <div class="tablewrap"><table>{head}{"".join(rows)}</table></div>
  <h3>What the joint style changes</h3>
  <ul>{diff}</ul>
  <p>The two joint styles of <a href="https://github.com/dvystrcil/vt350/issues/7">vt350#7</a> (full blind joints,
  hybrid countersunk) need measured rotational stiffnesses; until then the two bolted springs bracket them. Both are
  placeholders, not results.</p>
</section>
<section class="note">
  <h2>Deflected shape, head accelerating in X</h2>
  <p>Grey: the frame's centre lines. Orange: deflected, the largest movement drawn 60 mm long (×{scale:,.0f}). The
  uprights lean as the head pushes the Y rails sideways; the e-box's tall outer uprights lean furthest.</p>
  <div class="views"><div class="view"><h3>Front</h3>{frame_svg(st, fig_case, "front", scale)}</div>
  <div class="view"><h3>Top</h3>{frame_svg(st, fig_case, "top", scale)}</div></div>
</section>
<section class="note">
  <h2>Masses</h2>
  <p>From <code>cad/data/frame_fem_masses.json</code>. Most are estimates: the CAD can't give masses (meshes, hollow
  imports, an envelope for the EMU). Weigh them when the parts are in hand.</p>
  <div class="tablewrap"><table><tr><th>Mass</th><th>kg</th><th>Source</th></tr>{masses}</table></div>
</section>
<section class="note">
  <h2>Not in this model yet</h2>
  <ul><li>Panels as shear walls (bare frame only; vt350#331 compares plastic and 5 mm aluminium sides).</li>
  <li>The toolchange shock on the dock bar (needs the dock magnets' release force).</li>
  <li>Stresses (the loads are small; deflection governs).</li>
  <li>Measured joint stiffnesses for vt350#7's two styles.</li></ul>
</section>
<footer>
  <div>Sources: <code>{e(r["index"])}</code>; <code>cad/data/extrusion_sections.json</code>; <code>cad/data/frame_fem_masses.json</code>; max_accel from <code>cad/klipper/printer.cfg</code> (a placeholder until tuning).</div>
  <div>Regenerate: <code>python3 cad/studies/frame_fem.py {st.n}</code>. Tracked in <a href="https://github.com/dvystrcil/vt350/issues/322">vt350#322</a>.</div>
</footer>
</div>
</body>
</html>
"""
    with open(PAGE, "w") as f:
        f.write(page)


def main(argv):
    n = int(argv[1]) if len(argv) > 1 else newest()
    st = Study(n)
    try:
        st.run()
        return 0
    except Exception as ex:                                   # the log says why, and ends FAILED
        import traceback
        st.log(traceback.format_exc().rstrip())
        st.log("frame_fem: FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
