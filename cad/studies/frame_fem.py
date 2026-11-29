# SPDX-License-Identifier: GPL-3.0-or-later
"""The frame FEM study (vt350#322): how far the extrusion frame moves under the printer's loads, and its first natural
frequencies, for each joint style and each set of side panels (bare, polycarbonate, ACM, aluminium; #331). Plain
python3 + CalculiX (ccx); read-only on every input; never opens FreeCAD.

    python3 cad/studies/frame_fem.py [N]      # N = lite-N (default: the newest index in ~/Documents/VT350)
    CCX=<ccx binary> (default ~/.cache/vt350-ccx/bin/ccx.sh; notes/scripts.md says how to get it from the AppImage)

Inputs: the model's part index (<model>.parts.json: the frame bars, the joint plates, the feet), the profiles' section
values (cad/data/extrusion_sections.json), the masses (cad/data/frame_fem_masses.json: published figures and
estimates, since the CAD can't give them), the panels (cad/data/frame_fem_panels.json: materials, screws, the bays
each panel is screwed to, and the configurations to compare; platform/fem/panels.py) and max_accel (cad/klipper/printer.cfg). Writes cad/data/frame_fem.json,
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
import panels as PN                                           # noqa: E402

MODELS = os.environ.get("VT350_MODELS", os.path.expanduser("~/Documents/VT350"))
CCX = os.environ.get("CCX", os.path.expanduser("~/.cache/vt350-ccx/bin/ccx.sh"))
SECTIONS = os.path.join(REPO, "cad", "data", "extrusion_sections.json")
MASSES = os.path.join(REPO, "cad", "data", "frame_fem_masses.json")
PANELS = os.path.join(REPO, "cad", "data", "frame_fem_panels.json")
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
        self.panels = json.load(open(PANELS))
        self.braces, self.panel_masses = [], []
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
        for pn in self.panels["panels"]:
            for bay in pn["bays"]:
                pts += [tuple(c) for c in bay]
        self.snapped = {p: snap(self.bars, p) for p in pts}
        stations = list(self.feet) + list(self.snapped.values())
        self.mesh = F.Mesh(self.bars, self.jts, stations=stations)
        self.rail_bars = [snap(self.bars, (x, 200.0, z))[0] for x, z in Y_RAILS.values()]
        bar_kg = sum(self.profiles[b.profile]["A"] * (b.hi - b.lo) for b in self.bars) * self.material["rho"] * 1e3
        self.log(f"lite-{self.n}: {len(self.bars)} frame bars ({bar_kg:.1f} kg of extrusion), {len(jt)} touching joints, "
                 f"{len(pj)} plate joints, {len(self.feet)} feet; {len(self.mesh.nodes)} nodes, "
                 f"{len(self.mesh.elems)} beam elements, {len(self.mesh.links)} joint links")
        self.bar_kg = bar_kg

    def apply_config(self, cfg):
        """The panels of one configuration: two crossed braces per bay (platform/fem/panels.py) and each bay's sheet
        mass on its corners. -> a summary for the log and the JSON."""
        self.mesh.braces, self.panel_masses = [], []
        if not cfg.get("material"):
            return {}
        mat = self.panels["materials"][cfg["material"]]
        sc = self.panels["screw"]
        G = mat["E"] / (2 * (1 + mat["nu"]))
        k_s = PN.huth_k(sc["d"], mat.get("bearing_t", mat["t"]), mat["E"], sc["lip_t"], sc["lip_E"], sc["E"])
        kg, bays = 0.0, []
        for pn in self.panels["panels"]:
            for bay in pn["bays"]:
                c = [tuple(x) for x in bay]
                w, h = math.dist(c[0], c[1]), math.dist(c[1], c[2])
                K = PN.bay_k(G, mat.get("shear_t", mat["t"]), w, h, k_s, cfg["pitch"])
                A = PN.brace_area(K, w, h, self.material["E"])
                n = [self.node(x) for x in c]
                self.mesh.braces += [(n[0], n[2], A), (n[1], n[3], A)]
                m = mat["rho"] * mat["t"] * w * h                        # t
                self.panel_masses += [(x, m / 4) for x in n]
                kg += m * 1000.0
                bays.append(dict(panel=pn["name"], w=round(w), h=round(h), sheet_N_per_mm=round(PN.sheet_k(
                    G, mat.get("shear_t", mat["t"]), w, h)), screws_N_per_mm=round(PN.screws_k(k_s, cfg["pitch"], w, h)),
                    bay_N_per_mm=round(K)))
        return dict(material=cfg["material"], pitch=cfg["pitch"], screw_N_per_mm=round(k_s), panels_kg=round(kg, 2),
                    bays=bays)

    def screw_sizes(self, sizes=(4, 5, 6), pitch=100):
        """How much the screw's diameter matters: one side bay's racking stiffness (N/mm) per aluminium sheet and
        screw size, at one pitch. Plain arithmetic on platform/fem/panels.py, no solve."""
        sc = self.panels["screw"]
        c = [tuple(x) for x in self.panels["panels"][0]["bays"][0]]
        w, h = math.dist(c[0], c[1]), math.dist(c[1], c[2])
        out = {"bay": [round(w), round(h)], "panel": self.panels["panels"][0]["name"], "pitch": pitch, "sheets": {}}
        for name, mat in self.panels["materials"].items():
            if not name.startswith(("aluminium", "steel")):
                continue
            G, t = mat["E"] / (2 * (1 + mat["nu"])), mat["t"]
            row = {}
            for d in sizes:
                k_s = PN.huth_k(d, t, mat["E"], sc["lip_t"], sc["lip_E"], sc["E"])
                row[f"M{d}"] = dict(screw=round(k_s), sheet=round(PN.sheet_k(G, t, w, h)),
                                    screws=round(PN.screws_k(k_s, pitch, w, h)), bay=round(PN.bay_k(G, t, w, h, k_s, pitch)))
            out["sheets"][name] = row
        return out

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
        return out + list(self.panel_masses)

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
        # the rails' ends sit on the uprights: their movement is the whole frame leaning; the rest is the rail bars
        # bending between them
        ends = [self.mesh.at(i, t) for i in self.rail_bars for t in (self.bars[i].lo, self.bars[i].hi)]
        r["rails_ends_along_um"] = round(max(abs(tr[n][d]) for n in ends) * 1000.0, 2)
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
        res = {"model": f"vt350-lite-{self.n}", "index": os.path.basename(self.index_path),
               "generated": time.strftime("%Y-%m-%d %H:%M %Z"), "max_accel": self.accel,
               "frame": {"bars": len(self.bars), "joints": len(self.jts), "extrusion_kg": round(self.bar_kg, 2)},
               "masses_kg": {m["name"]: m["kg"] for m in self.masses}, "styles": [s_["name"] for s_ in STYLES],
               "configs": {}}
        self.shapes = {}
        with tempfile.TemporaryDirectory(prefix="frame_fem.") as wd:
            for cfg in self.panels["configs"]:
                info = self.apply_config(cfg)
                cases = self.cases()
                crow = res["configs"].setdefault(cfg["name"], {"panels": info, "cases": {}})
                self.log(f"panels: {cfg['name']}" + (f" (screw {info['screw_N_per_mm']} N/mm, sheets "
                                                       f"{info['panels_kg']} kg; bays "
                                                       + ", ".join(f"{b_['panel']} {b_['w']}x{b_['h']} "
                                                                   f"{b_['bay_N_per_mm']} N/mm" for b_ in info["bays"]) + ")"
                                                       if info else ""))
                for st in STYLES:
                    self.log(f"  joint style: {st['name']}")
                    for c in cases:
                        out = F.run(F.deck(self.mesh, self.profiles, self.material, st, c), wd, CCX, c["name"])
                        row = crow["cases"].setdefault(c["name"], {"about": c["about"], "by_style": {}})
                        if c["kind"] == "frequency":
                            row["by_style"][st["name"]] = {"freq_hz": [round(f, 1) for f in out["freq_hz"]]}
                            self.log(f"     {c['name']:16s} {', '.join(f'{f:.1f}' for f in out['freq_hz'][:6])} Hz")
                        else:
                            r = self.measure(c, out["u"])
                            row["by_style"][st["name"]] = r
                            if st is STYLES[0]:
                                self.shapes[(cfg["name"], c["name"])] = out["u"]
                            self.log(f"     {c['name']:16s} rails {r['rails_max_along_um']:8.2f} um along the load "
                                     f"({r['rails_max_um']:.2f} total), frame max {r['max_um']:.2f} um at {r['max_at']}"
                                     + (f"; {r['compliance_um_per_N']} um/N" if "compliance_um_per_N" in r else ""))
        # what the joint style costs (loosest against rigid), and what each panel set buys (against the bare frame)
        lo, hi = STYLES[0]["name"], STYLES[-1]["name"]
        bare = next(iter(res["configs"]))
        for cname, crow in res["configs"].items():
            cmp_ = {}
            for name, row in crow["cases"].items():
                a, b = row["by_style"][lo], row["by_style"][hi]
                if "freq_hz" in a:
                    cmp_[name] = f"first mode {a['freq_hz'][0]:.1f} Hz rigid, {b['freq_hz'][0]:.1f} Hz loose"
                else:
                    k = a["rails_max_along_um"]
                    cmp_[name] = (f"rails {k:.2f} um rigid, {b['rails_max_along_um']:.2f} um loose "
                                  f"(x{b['rails_max_along_um'] / k:.1f})" if k else "")
            crow["style_difference"] = cmp_
            if cname == bare:
                for k, v in cmp_.items():
                    self.log(f"joint style difference, bare frame, {k}: {v}")
            else:
                gain = {}
                for st in res["styles"]:
                    for name, row in crow["cases"].items():
                        a, b = res["configs"][bare]["cases"][name]["by_style"][st], row["by_style"][st]
                        if "freq_hz" in a:
                            gain.setdefault(st, {})[name] = round(b["freq_hz"][0] / a["freq_hz"][0], 2)
                        elif a["rails_max_along_um"]:
                            gain.setdefault(st, {})[name] = round(b["rails_max_along_um"] / a["rails_max_along_um"], 3)
                crow["vs_bare"] = gain                   # deflection ratios (< 1 is stiffer); modes: frequency ratio
                g = gain[STYLES[0]["name"]]
                self.log(f"vs bare, {cname}: accel_x_middle x{g['accel_x_middle']}, accel_y x{g['accel_y']}, "
                         f"first mode x{g['modes']} (rigid joints)")
        res["screw_sizes"] = self.screw_sizes()
        for name, row in res["screw_sizes"]["sheets"].items():
            self.log(f"screw size, {name}, bay N/mm: " + ", ".join(f"{d} {v['bay']}" for d, v in row.items()))
        self.res = res
        with open(OUT_JSON, "w") as f:
            json.dump(res, f, indent=1)
        write_page(self)
        self.log(f"wrote {os.path.relpath(OUT_JSON, REPO)}, {os.path.relpath(PAGE, REPO)}")
        self.log("frame_fem: OK")


# ---- the reference page
def frame_svg(st, key, view, scale):
    """The frame's centre lines, undeformed (grey) and deflected (orange, x scale), in one view: 'front' (X, Z) or
    'top' (X, Y). key: (config, case)."""
    mesh, u = st.mesh, st.shapes[key]
    a, b = (0, 2) if view == "front" else (0, 1)
    pts = [(p[a], p[b]) for p in mesh.nodes]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    pad, W = 30.0, 420.0
    s = (W - 2 * pad) / max(max(xs) - min(xs), max(ys) - min(ys))
    H = (max(ys) - min(ys)) * s + 2 * pad
    X = lambda x: pad + (x - min(xs)) * s
    Y = lambda y: H - pad - (y - min(ys)) * s
    zero = (0.0,) * 6
    def lines(off, cls):
        o = []
        for n1, n2, _ in mesh.elems:
            p1, p2 = mesh.nodes[n1 - 1], mesh.nodes[n2 - 1]
            d1, d2 = (u.get(n1, zero), u.get(n2, zero)) if off else (zero, zero)
            o.append(f'<line x1="{X(p1[a] + scale * d1[a]):.1f}" y1="{Y(p1[b] + scale * d1[b]):.1f}" '
                     f'x2="{X(p2[a] + scale * d2[a]):.1f}" y2="{Y(p2[b] + scale * d2[b]):.1f}" class="{cls}"/>')
        return "".join(o)
    return f'<svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="{view} view">' + lines(False, "u0") + lines(True, "u1") + "</svg>"


def bar_chart(rows, series, unit, fmt="{:.1f}", note=""):
    """Horizontal grouped bars: rows [(label, {series: value})], series [(name, css class)]."""
    vmax = max(v for _, d in rows for v in d.values()) or 1.0
    W, lw, bh, gap = 720.0, 250.0, 14.0, 10.0
    h = len(rows) * (len(series) * bh + gap) + 30
    o = [f'<svg class="chart" viewBox="0 0 {W:.0f} {h:.0f}" role="img" aria-label="{html.escape(note)}">']
    y = 10.0
    for label, d in rows:
        o.append(f'<text x="{lw - 8}" y="{y + len(series) * bh / 2 + 4:.1f}" text-anchor="end" class="lbl">{html.escape(label)}</text>')
        for name, cls in series:
            v = d[name]
            w = (W - lw - 70) * v / vmax
            o.append(f'<rect x="{lw}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{bh - 2}" class="{cls}"/>')
            o.append(f'<text x="{lw + w + 5:.1f}" y="{y + bh - 4:.1f}" class="val">{fmt.format(v)} {unit}</text>')
            y += bh
        y += gap
    key = "".join(f'<rect x="{lw + 160 * i}" y="{y + 4:.1f}" width="12" height="10" class="{cls}"/>'
                  f'<text x="{lw + 160 * i + 17}" y="{y + 13:.1f}" class="lbl">{html.escape(name)}</text>'
                  for i, (name, cls) in enumerate(series))
    return "".join(o) + key + "</svg>"


def write_page(st):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from printer_dimensions import CSS
    r, e = st.res, (lambda s_: html.escape(str(s_)))
    styles = r["styles"]
    rigid, loose = styles[0], styles[-1]
    cfgs = r["configs"]
    names = list(cfgs)
    bare = names[0]
    short = {rigid: "rigid joints", loose: "loose joints (placeholder)"}
    val = lambda c, case, stl: cfgs[c]["cases"][case]["by_style"][stl]
    um = lambda c, case, stl: val(c, case, stl)["rails_max_along_um"]
    hz = lambda c, stl: val(c, "modes", stl)["freq_hz"][0]
    series = [(rigid, "s1"), (loose, "s2")]
    ch_x = bar_chart([(c, {rigid: um(c, "accel_x_middle", rigid), loose: um(c, "accel_x_middle", loose)}) for c in names],
                     series, "µm", "{:.2f}", "Y rails, head accelerating in X")
    ch_y = bar_chart([(c, {rigid: um(c, "accel_y", rigid), loose: um(c, "accel_y", loose)}) for c in names],
                     series, "µm", "{:.2f}", "Y rails, gantry accelerating in Y")
    ch_f = bar_chart([(c, {rigid: hz(c, rigid), loose: hz(c, loose)}) for c in names], series, "Hz", "{:.1f}",
                     "first natural frequency")
    pc = next(c for c in names if c.startswith("polycarbonate"))
    al = next(c for c in names if c.startswith("aluminium 5 mm") and "every 100" in c)
    al3 = next((c for c in names if c.startswith("aluminium 3 mm")), None)
    stl3 = next((c for c in names if c.startswith("steel")), None)
    # the main table
    th = "<tr><th>Configuration</th>" + "".join(
        f"<th>{h}</th>" for h in ("Head in X<br><small>rails µm</small>", "Gantry in Y<br><small>rails µm</small>",
                                  "Gravity<br><small>rails µm</small>", "Lifted<br><small>rails µm</small>",
                                  "First mode<br><small>Hz</small>", "Sheets<br><small>kg</small>")) + "</tr>"
    def trows(stl):
        out = []
        for c in names:
            kg = cfgs[c]["panels"].get("panels_kg", 0.0) if cfgs[c]["panels"] else 0.0
            out.append(f"<tr><td>{e(c)}</td>" + "".join(f"<td class=n>{v}</td>" for v in (
                f"{um(c, 'accel_x_middle', stl):.2f}", f"{um(c, 'accel_y', stl):.2f}", f"{um(c, 'gravity', stl):.1f}",
                f"{um(c, 'lift', stl):.1f}", f"{hz(c, stl):.1f}", f"{kg:.1f}" if kg else "–")) + "</tr>")
        return "".join(out)
    tables = "".join(f"<h3>{e(short[stl].capitalize())}</h3><div class=tablewrap><table>{th}{trows(stl)}</table></div>"
                     for stl in (rigid, loose))
    # all cases, every style, per configuration (details)
    det = []
    for c in names:
        head = "<tr><th>Case</th>" + "".join(f"<th>{e(x)}</th>" for x in styles) + "</tr>"
        rows = []
        for case, row in cfgs[c]["cases"].items():
            cells = []
            for stl in styles:
                v = row["by_style"][stl]
                cells.append(", ".join(f"{f:.1f}" for f in v["freq_hz"][:3]) + " Hz" if "freq_hz" in v else
                             f"{v['rails_max_along_um']:.2f} µm" + (f"<br><small>{v['compliance_um_per_N']} µm/N</small>"
                                                                    if "compliance_um_per_N" in v else ""))
            rows.append(f"<tr><td><b>{e(case)}</b><br><small>{e(row['about'])}</small></td>"
                        + "".join(f"<td class=n>{x}</td>" for x in cells) + "</tr>")
        info = cfgs[c]["panels"]
        bays = ""
        if info:
            bays = ("<p><small>Screw stiffness " + f"{info['screw_N_per_mm']:,} N/mm each (Huth). Bays, racking stiffness "
                    "(sheet alone / screws alone / together, N/mm): "
                    + "; ".join(f"{e(b_['panel'])} {b_['w']}×{b_['h']}: {b_['sheet_N_per_mm']:,} / {b_['screws_N_per_mm']:,}"
                                f" / <b>{b_['bay_N_per_mm']:,}</b>" for b_ in info["bays"]) + "</small></p>")
        det.append(f"<details><summary>{e(c)}</summary>{bays}<div class=tablewrap><table>{head}{''.join(rows)}</table></div></details>")
    # the deflected shapes, same scale
    key_b, key_a = (bare, "accel_x_middle"), (al, "accel_x_middle")
    peak = max(max(abs(x) for x in v[:3]) for v in st.shapes[key_b].values()) or 1e-9
    scale = 60.0 / peak
    shapes = (f'<div class="views"><div class="view"><h3>Bare frame, front</h3>{frame_svg(st, key_b, "front", scale)}</div>'
              f'<div class="view"><h3>{e(al)}, front</h3>{frame_svg(st, key_a, "front", scale)}</div></div>')
    masses = "".join(f"<tr><td>{e(m['name'])}</td><td class=n>{m['kg']:.2f}</td><td>{e(m['source'])}</td></tr>"
                     for m in st.masses)
    mats = "".join(f"<li><b>{e(k)}</b>: {e(v['about'])}</li>" for k, v in st.panels["materials"].items())
    # the headline numbers
    xb, xp, xa = um(bare, "accel_x_middle", rigid), um(pc, "accel_x_middle", rigid), um(al, "accel_x_middle", rigid)
    xbl, xpl, xal = um(bare, "accel_x_middle", loose), um(pc, "accel_x_middle", loose), um(al, "accel_x_middle", loose)
    fb, fp, fa = hz(bare, rigid), hz(pc, rigid), hz(al, rigid)
    fbl, fpl, fal = hz(bare, loose), hz(pc, loose), hz(al, loose)
    ends = lambda c, case, stl: val(c, case, stl)["rails_ends_along_um"]
    al50 = next(c for c in names if c.startswith("aluminium 5 mm") and "every 50" in c)
    al200 = next(c for c in names if c.startswith("aluminium 5 mm") and "every 200" in c)
    acm = next(c for c in names if c.startswith("ACM"))
    al3_li = "" if al3 is None else f"""
  <li><b>3 mm aluminium does what 5 mm does.</b> In the sheet's own plane, which is all the frame asks of it, a 3 mm
  sheet is already about as stiff as the screws holding it, and the bay is the two in series, so a thicker sheet adds
  little (the screw table below has the numbers): gantry in Y
  {um(al3, "accel_y", rigid):.2f} µm vs {um(al, "accel_y", rigid):.2f}, head in X {um(al3, "accel_x_middle", rigid):.2f} vs
  {um(al, "accel_x_middle", rigid):.2f} µm (rigid joints). Being {cfgs[al]["panels"]["panels_kg"] - cfgs[al3]["panels"]["panels_kg"]:.1f} kg
  lighter, it rings a little faster: {hz(al3, rigid):.1f} Hz vs {fa:.1f}. The cost is the screw heads: 3 mm is too thin to
  countersink an M5 flat head flush, so it takes button heads.</li>"""
    if stl3 is not None and al3 is not None:
        al3_li += f"""
  <li><b>Steel buys nothing here.</b> 3 mm steel is about three times as stiff as 3 mm aluminium, but the screws were
  already the weaker spring, so the rails barely move less: gantry in Y {um(stl3, "accel_y", rigid):.2f} vs
  {um(al3, "accel_y", rigid):.2f} µm, head in X {um(stl3, "accel_x_middle", rigid):.2f} vs {um(al3, "accel_x_middle", rigid):.2f} µm.
  It weighs {cfgs[stl3]["panels"]["panels_kg"]:.1f} kg instead of {cfgs[al3]["panels"]["panels_kg"]:.1f}, so the frame rings
  slower ({hz(stl3, rigid):.1f} vs {hz(al3, rigid):.1f} Hz). And it expands half as much with heat as the aluminium frame:
  a 40 °C warm-up leaves a 700 mm panel about 0.3 mm short of its bars, a strain the screws and frame carry every heat
  cycle.</li>"""
    ss = r["screw_sizes"]
    sizes = list(next(iter(ss["sheets"].values())))
    srows = "".join(f"<tr><td>{e(n)}</td>" + "".join(f"<td class=n>{v[d]['bay']:,}</td>" for d in sizes) + "</tr>"
                    for n, v in ss["sheets"].items())
    n5 = next(iter(ss["sheets"]))
    b = ss["sheets"][n5]
    step = max(b[sizes[i + 1]]["bay"] / b[sizes[i]]["bay"] - 1 for i in range(len(sizes) - 1)) * 100
    screws_sec = f"""<p>Not much, for stiffness. Each screw is a small spring between the sheet and its T-nut (Huth's
  formula, below), and a bay's stiffness is the sheet's and its screws' in series. One {e(ss["panel"])} bay,
  {ss["bay"][0]}×{ss["bay"][1]} mm, screws every {ss["pitch"]} mm; racking stiffness in N/mm (how hard to push it to shear
  it 1 mm out of square; bigger is stiffer):</p>
  <div class="tablewrap"><table><tr><th>Sheet</th>{"".join(f"<th>{d}</th>" for d in sizes)}</tr>{srows}</table></div>
  <ul>
  <li><b>Size:</b> each step changes the bay by at most {step:.0f}%. The rails notice even less: halving the pitch
  roughly doubles a bay's stiffness and moves the gantry-in-Y result only from {um(al200, "accel_y", rigid):.2f} to
  {um(al50, "accel_y", rigid):.2f} µm.</li>
  <li><b>The screws never slip.</b> The frame's whole inertial push is a few newtons, under 1 N per screw; a snug M5's
  clamp holds hundreds of newtons by friction. So nothing slides in its hole, and the model's springs (a screw bearing on
  the side of its hole) are the softer case: real panels should be at least this stiff.</li>
  <li><b>Head type</b> (flat or button) doesn't enter. A flat head centres itself in its countersink so the sheet can't
  shift by the hole's clearance; a button head relies on friction, which is plenty at these loads. 3 mm sheet is too thin
  to countersink an M5 (about 2.8 mm deep), so it takes button heads.</li>
  <li><b>What does matter:</b> that the screws stay tight (polycarbonate's creep, ACM's 80 °C rating) and a sturdy
  T-nut bearing on the full slot lip ({st.panels["screw"]["lip_t"]} mm assumed): the T-nut is the softer part of each
  screw's spring.</li>
  </ul>"""
    ratio = lambda c, case, stl: um(c, case, stl) / um(bare, case, stl)
    says = f"""<ol>
  <li><b>On the bare frame, the joints decide.</b> With the head accelerating in X, loose corners let the rails move
  {xbl / xb:.1f}× as far as rigid ones ({xb:.2f} → {xbl:.2f} µm), and the first frequency falls from {fb:.1f} to
  {fbl:.1f} Hz. Almost all of that is the whole frame leaning: the rails' ends, on the uprights, move
  {ends(bare, "accel_x_middle", loose):.2f} µm of the {xbl:.2f}.</li>
  <li><b>Any sheet stops the frame racking front to back.</b> With the gantry accelerating in Y, the rails move
  {ratio(pc, "accel_y", rigid):.2f}× the bare frame's movement with polycarbonate, {ratio(acm, "accel_y", rigid):.2f}× with ACM and
  {ratio(al, "accel_y", rigid):.3f}× with aluminium (rigid joints): the side panels lie in that plane and take the load in shear.</li>
  <li><b>Side to side (X), the sheets help less.</b> An X push meets the side panels face-on, where a sheet is weak,
  and the front is the door, which holds nothing. Only the back and the roof resist it. Aluminium still cuts the frame's
  lean from {ends(bare, "accel_x_middle", rigid):.2f} to {ends(al, "accel_x_middle", rigid):.2f} µm (rigid joints) and from
  {ends(bare, "accel_x_middle", loose):.2f} to {ends(al, "accel_x_middle", loose):.2f} µm (loose). What's left,
  {xa - ends(al, "accel_x_middle", rigid):.2f} µm, is the Y-rail bars themselves bending sideways over their 600 mm between the
  uprights, on the 2040's weak side; no panel touches that.</li>
  <li><b>With aluminium sides, the joint style hardly matters.</b> Loose corners cost {xbl / xb:.1f}× on the bare frame
  but only {xal / xa:.1f}× with 5 mm aluminium ({xa:.2f} → {xal:.2f} µm), because the sheets carry the racking the
  corners used to. That makes vt350#7's joint choice much less important if the sides are structural.</li>
  <li><b>Screw pitch:</b> every 200, 100 or 50 mm gives {um(al200, "accel_y", rigid):.3f}, {um(al, "accel_y", rigid):.3f} and
  {um(al50, "accel_y", rigid):.3f} µm (gantry in Y, rigid). The bays' racking stiffness roughly doubles from 200 to 50,
  but the frame is already so stiff in Y that the rails barely notice; 100 mm is plenty.</li>
  <li><b>Weight:</b> the aluminium sheets add {cfgs[al]["panels"]["panels_kg"]:.1f} kg (polycarbonate
  {cfgs[pc]["panels"]["panels_kg"]:.1f} kg), and the frame still rings faster: {fa:.1f} Hz vs {fb:.1f} Hz bare,
  rigid joints.</li>
  <li><b>Polycarbonate</b> already does most of the Y-direction work and little in X, when new; it creeps at chamber
  heat. <b>ACM</b> sits between it and aluminium, but it is rated to 80 °C, so at 60–70 °C its result is a best case
  too.</li>{al3_li}
</ol>"""
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Frame FEM</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>{CSS}
svg line.u0{{stroke:var(--muted);stroke-width:1.2;opacity:.45}} svg line.u1{{stroke:#e2662a;stroke-width:1.6}}
svg.chart{{width:100%;height:auto;display:block;margin:.5rem 0 1rem}}
svg.chart .s1{{fill:#2f6f9f}} svg.chart .s2{{fill:#e2662a}}
svg.chart text{{font:12px "IBM Plex Sans",system-ui,sans-serif;fill:var(--text,currentColor)}} svg.chart .val{{font-family:"IBM Plex Mono",monospace;font-size:11px}}
details{{margin:.4rem 0}} summary{{cursor:pointer;font-weight:600}}
.callout{{border-left:4px solid #2f6f9f;padding:.4rem .9rem;margin:1rem 0;background:color-mix(in srgb,#2f6f9f 8%,transparent)}}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Reference · {e(r["model"])} · generated {e(r["generated"])}</div>
  <h1>Frame FEM: bare, plastic or aluminium sides</h1>
  <p>How far the VT350's frame moves when the head and gantry accelerate, under its weight and when lifted, and how
  fast it rings, for the bare frame and for three kinds of side panel. A beam model of the {r["frame"]["bars"]} frame
  bars solved by CalculiX, written by <code>cad/studies/frame_fem.py</code> from the model's part index on every run
  (<a href="https://github.com/dvystrcil/vt350/issues/322">vt350#322</a>,
  <a href="https://github.com/dvystrcil/vt350/issues/331">#331</a>).</p>
</header>

<section class="note">
  <h2>The answer</h2>
  <div class="callout"><p>With the head accelerating in X at {r["max_accel"]:g} mm/s², the Y rails move
  <b>{xb:.2f} µm</b> on the bare frame, <b>{xp:.2f} µm</b> with 3 mm polycarbonate sides and <b>{xa:.2f} µm</b> with
  5 mm aluminium sides, if the frame's joints are rigid. If they're as loose as the placeholder, the same three are
  <b>{xbl:.2f}</b>, <b>{xpl:.2f}</b> and <b>{xal:.2f} µm</b>. The first natural frequency goes from {fb:.1f} Hz bare to
  {fp:.1f} Hz (polycarbonate) and {fa:.1f} Hz (aluminium) with rigid joints; {fbl:.1f}, {fpl:.1f} and {fal:.1f} Hz with
  loose ones.</p></div>
  <h3>Y rails, head accelerating in X (gantry mid-Y)</h3>{ch_x}
  <h3>Y rails, gantry accelerating in Y</h3>{ch_y}
  <h3>First natural frequency (higher is better)</h3>{ch_f}
</section>

<section class="note">
  <h2>What the results say</h2>
  {says}
</section>

<section class="note">
  <h2>How to read this</h2>
  <h3>What the model is</h3>
  <ul>
    <li><b>Bars as beams.</b> Each extrusion is a line with its profile's stiffness (how hard it is to stretch, bend and
    twist: the area and inertias in <code>cad/data/extrusion_sections.json</code>). The solver cuts each into 25 mm
    pieces and finds how every piece moves.</li>
    <li><b>Joints as springs.</b> Where two bars meet, a short link holds them. <i>Rigid</i> means the corner can't
    turn at all. A real bolted corner turns a little under load; the two <i>bolted</i> styles are springs that let it,
    {e(styles[1])} and {e(styles[2])}. Neither is measured yet; they bracket the joint styles of
    <a href="https://github.com/dvystrcil/vt350/issues/7">vt350#7</a>.</li>
    <li><b>Panels as crossed braces.</b> A sheet screwed to a rectangle of bars stops the rectangle leaning into a
    parallelogram (<i>racking</i>). The model gives each rectangle two diagonal braces as stiff as the sheet and its
    screws together: the sheet resists by shearing, each screw by bending and bearing in its hole, and the two act in
    series, like two springs end to end, so the weaker one sets the result.</li>
    <li><b>Masses and loads.</b> The parts' weight hangs where they're fixed; the moving head and gantry push on the
    frame when they accelerate (force = mass × acceleration). The feet stand on the floor.</li>
  </ul>
  <h3>What the numbers mean</h3>
  <ul>
    <li><b>µm on the Y rails</b> is how far the rails the gantry runs on move along the push, while the head is
    accelerating. When the push stops, the frame springs back; a frame that moves more springs back more, and that
    shows on prints as ringing (ghosting) after corners. 1 µm is a thousandth of a millimetre; a 0.2 mm layer is
    200 µm.</li>
    <li><b>µm/N</b> (in the details) is the same per newton of push. The moving masses are estimates: multiply by the
    force with a weighed toolhead or a tuned max_accel (both linear) and you have the new deflection without a rerun.</li>
    <li><b>Natural frequency</b> is how fast the loaded frame rings by itself if struck. Klipper's input shaper
    cancels the printer's lowest resonances, which it measures with an accelerometer; a higher frame frequency keeps
    the frame out of that fight. Higher is better.</li>
    <li><b>Gravity and lifting</b> are sanity checks: how much the frame sags under its own load and when carried by
    the top corners. Neither moves during a print.</li>
  </ul>
  <h3>Why the panels and joints matter so much</h3>
  <ul>
    <li>A bare frame of bars resists racking only by bending its bars and turning its corners. That's why the joint
    style decides so much on the bare frame: the loose corners let it lean several times further.</li>
    <li>A screwed sheet resists racking by shear, which is far stiffer than bending a bar: a cardboard box is floppy
    without its flaps and stiff with them taped. Once a sheet carries the racking, the corners matter much less.</li>
    <li>The screws are springs too. Closer screws mean more of them sharing the load, so the sheet's edges slip less.
    Past some pitch the sheet itself is the weaker spring and closer screws stop helping; the aluminium rows show where.</li>
    <li>Polycarbonate is about 30 times less stiff than aluminium (2.3 vs 69 GPa) and is 3 mm, not 5. It still helps
    the bare frame a lot, but it creeps (slowly gives) under load at the chamber's 60–70 °C, so its screws loosen over
    time: its numbers are the best case, when new.</li>
  </ul>
</section>

<section class="note">
  <h2>All the configurations</h2>
  <p>Y-rail movement along the load (µm) and the first natural frequency, for rigid joints and the loose placeholder.
  The left and right sides, the back and the roof all get panels; the doors stay as they are.</p>
  {tables}
  <h3>Every case, every joint style</h3>
  {"".join(det)}
</section>

<section class="note">
  <h2>Deflected shape, head accelerating in X</h2>
  <p>Grey: the frame's centre lines. Orange: deflected, at the same magnification in both views (the bare frame's
  largest movement drawn 60 mm long, ×{scale:,.0f}). The uprights lean as the head pushes the rails sideways; the
  aluminium sides hold them.</p>
  {shapes}
</section>

<section class="note">
  <h2>Does the screw matter?</h2>
  {screws_sec}
</section>

<section class="note">
  <h2>Assumptions</h2>
  <h3>Panels</h3>
  <ul>{mats}
  <li><b>Screws</b>: {e(st.panels["screw"]["about"])}</li></ul>
  <h3>Masses</h3>
  <p>From <code>cad/data/frame_fem_masses.json</code>. Most are estimates: the CAD can't give masses (meshes, hollow
  imports, an envelope for the EMU). Weigh them when the parts are in hand.</p>
  <div class="tablewrap"><table><tr><th>Mass</th><th>kg</th><th>Source</th></tr>{masses}</table></div>
  <h3>Not in this model yet</h3>
  <ul><li>Measured joint stiffnesses for vt350#7's two styles (the biggest unknown on the bare frame).</li>
  <li>The doors as structure (they're masses only), and the e-box's own panels.</li>
  <li>The toolchange shock on the dock bar (needs the dock magnets' release force).</li>
  <li>Stresses (the loads are small; deflection governs).</li></ul>
</section>
<footer>
  <div>Sources: <code>{e(r["index"])}</code>; <code>cad/data/extrusion_sections.json</code>; <code>cad/data/frame_fem_masses.json</code>; <code>cad/data/frame_fem_panels.json</code>; max_accel from <code>cad/klipper/printer.cfg</code> (a placeholder until tuning); fastener stiffness: H. Huth, ASTM STP 927 (1986).</div>
  <div>Regenerate: <code>python3 cad/studies/frame_fem.py {st.n}</code>. Tracked in <a href="https://github.com/dvystrcil/vt350/issues/322">vt350#322</a> and <a href="https://github.com/dvystrcil/vt350/issues/331">#331</a>.</div>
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
