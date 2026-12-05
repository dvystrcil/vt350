"""vt350#54: drawing sheet for the side standoffs (standoffs_fc.py meshes + the swept envelope from side2_map.py).
    A  section X = -283 (through both clips and the cord column), looking from -X
    B  section X = -270 (through the riser), in the carriage's print pose: front face on the bed
    C  plan at Z 465.5 (through the arm, the screw and the clip block)
    D  the clip block in its own print pose
Grey hatch = space swept by any docked head at any pickup/detach/Y move, the carried head, or the gantry end at the
far-left stop. Writes img/side_standoffs_sheet.png.
    python3 cad/studies/beacon_cord/side/side_draw.py      (numpy, trimesh, shapely, matplotlib)"""
import os, numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, PathPatch
from matplotlib.path import Path as MPath
O = os.path.expanduser("~/.cache/vt350/beacon_cord"); ST = O + "/standoffs"
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img")
S = np.load(O + "/side2_sweep.npz"); xs, ys, zs = S["xs"], S["ys"], S["zs"]; occ = np.load(O + "/side2_all.npy")
M = {n: trimesh.load(f"{ST}/{n}.stl") for n in ("carriage", "block", "cord", "head")}
ACC = "#d9480f"
COL = {"carriage": ("#e9ecef", "#343a40"), "block": ("#ffa94d", "#a63e00"), "cord": ("#212529", "#000000"), "head": ("none", "#adb5bd")}


def section(m, origin, normal, axes):
    s = m.section(plane_origin=origin, plane_normal=normal)
    if s is None: return []
    out = []
    for ent in s.discrete:
        out.append(ent[:, axes])
    return out


def draw_sec(ax, origin, normal, axes, flip=None, names=("head", "carriage", "block", "cord"), shift=None):
    """all loops of one part as one even-odd path, so holes and bores show as holes"""
    for n in names:
        fc, ec = COL[n]; o = np.array(origin, float)
        if shift and n in shift: o = o + np.array(shift[n])
        loops = [flip(p) if flip else p for p in section(M[n], o, normal, axes)]
        if not loops: continue
        verts = np.concatenate([np.r_[l, l[:1]] for l in loops]); codes = []
        for l in loops: codes += [MPath.MOVETO] + [MPath.LINETO] * (len(l) - 1) + [MPath.CLOSEPOLY]
        pp = PathPatch(MPath(verts, codes), fc=fc, ec=ec, lw=0.8 if n != "head" else 0.5)
        pp.get_path().should_simplify = False; ax.add_patch(pp)


def hatch_occ(ax, mask, u, v, flip=None):
    U, Vv = np.meshgrid(u, v, indexing="ij")
    pts = np.c_[U[mask], Vv[mask]]
    if flip is not None and len(pts): pts = flip(pts)
    ax.scatter(pts[:, 0], pts[:, 1], s=1.2, c="#868e96", marker="s", lw=0, alpha=0.45, zorder=0)


fig = plt.figure(figsize=(17, 11.5)); fig.patch.set_facecolor("white")
gs = fig.add_gridspec(2, 3, width_ratios=[1.15, 1, 0.8])
# A: section X = -283 (Y horizontal, front to the left; Z up)
ax = fig.add_subplot(gs[:, 0]); i = np.argmin(abs(xs + 283))
hatch_occ(ax, occ[i - 1:i + 2].any(axis=0), ys, zs)
draw_sec(ax, [-283, 0, 0], [1, 0, 0], [1, 2], names=("head", "carriage", "block"))
import json
from shapely.geometry import LineString
R = np.array(json.load(open(O + "/side_route.json"))["path"]); R = R[R[:, 0] < -276]      # the cord outside the carriage
cpoly = LineString(R[:, [1, 2]]).buffer(2.55)
ax.add_patch(MPoly(np.array(cpoly.exterior.coords), closed=True, fc="#212529", ec="k", lw=0.5, zorder=3))
ax.text(262, 395, "cord from the plug (behind, X > -276)", fontsize=7)
ax.axvspan(257.5, 259.64, ymin=0, ymax=0, color="none")
ax.add_patch(plt.Rectangle((257.5, 428.75), 2.14, 22.5, fc="#5c3d2e", ec="none", alpha=0.6)); ax.text(258.6, 452.5, "belts\n(beside, X > -275)", ha="center", fontsize=7)
ax.annotate("clip block (bolt-on), cut through its bore\nand front opening; arm (one piece) behind", (246, 466), (221, 476), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.annotate("lower clip (one piece with the carriage):\njaws above and below the cord", (257, 396), (226, 392), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.annotate("cord Ø5.1 column\nX -283, Y 239.5", (239.5, 440), (222, 432), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.annotate("M3 x 16 from behind\ninto a heat-set insert", (262, 465.5), (264, 476), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.set_xlim(218, 285); ax.set_ylim(390, 482); ax.set_aspect("equal"); ax.grid(lw=0.3, alpha=0.4)
ax.set_title("A  section X = -283 (looking from the left)\nfront of the printer to the left", fontsize=10)
ax.set_xlabel("Y (mm)"); ax.set_ylabel("Z (mm)")
# B: section X = -270 in the print pose: print Z = Y - 251.22 (up), print X = model Z
ax = fig.add_subplot(gs[0, 1]); i = np.argmin(abs(xs + 270))
fl = lambda p: np.c_[p[:, 1], p[:, 0] - 251.22]
hatch_occ(ax, occ[i - 1:i + 2].any(axis=0), ys, zs, flip=fl)
draw_sec(ax, [-270, 0, 0], [1, 0, 0], [1, 2], flip=fl, names=("carriage",))
ax.axhline(0, color=ACC, lw=3); [ax.plot([x, x - 1.5], [0, -1.5], color=ACC, lw=0.8) for x in np.arange(392, 476, 3)]
ax.text(393, -4.2, "print bed = carriage front face (as upstream).  0.5 chamfer only on this face", color=ACC, fontsize=8)
ax.annotate("riser: 2.8 mm off the bed, a 6.4 mm bridge\nbetween the carriage top and the arm", (459, 2.8), (430, 18), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.set_xlim(390, 476); ax.set_ylim(-6, 26); ax.set_aspect("equal"); ax.grid(lw=0.3, alpha=0.4)
ax.set_title("B  section X = -270 in the print pose (model Z across, print height up)", fontsize=10)
ax.set_xlabel("model Z (mm)"); ax.set_ylabel("print height (mm)")
# C: plan at Z 465.5
ax = fig.add_subplot(gs[1, 1]); k = np.argmin(abs(zs - 465.5))
hatch_occ(ax, occ[:, :, k - 1:k + 2].any(axis=2), xs, ys)
draw_sec(ax, [0, 0, 465.5], [0, 0, 1], [0, 1])
ax.plot([-283, -283], [262, 265.5], color="k", lw=2.5); ax.text(-282, 266.5, "screw head", fontsize=7)
ax.set_xlim(-296, -255); ax.set_ylim(228, 270); ax.set_aspect("equal"); ax.grid(lw=0.3, alpha=0.4)
ax.set_title("C  plan at Z 465.5 (arm, screw, clip block)", fontsize=10); ax.set_xlabel("X (mm)"); ax.set_ylabel("Y (mm)")
# D: clip block in its print pose
ax = fig.add_subplot(gs[0, 2]); b = trimesh.load(f"{ST}/clip_block_print.stl")
for p in section(b, [0, 0, 3.5], [0, 0, 1], [0, 1]): ax.add_patch(MPoly(p, closed=True, fc=COL["block"][0], ec=COL["block"][1]))
ax.text(0, -4, "clip block, printed standing on its bottom face:\ncord bore vertical (no support);\ninsert hole horizontal: teardrop roof (#364)", fontsize=8)
ax.set_xlim(-2, 16); ax.set_ylim(-8, 19); ax.set_aspect("equal"); ax.grid(lw=0.3, alpha=0.4)
ax.set_title("D  clip block, plan in its print pose\n(13.5 x 16.7 x 7, pinch opening 4.3 to the front)", fontsize=10)
ax = fig.add_subplot(gs[1, 2]); ax.axis("off")
ax.text(0, 1, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "data", "logs", "beacon_cord_standoffs.log")).read()
        + "\n(gap to anything that moves past;\n the carriage's own front-left edge: 0.72)\n\ngrey = swept by docked heads at every\npickup / detach / Y move, the carried head\nand the gantry end at the far-left stop",
        va="top", family="monospace", fontsize=8)
fig.suptitle("vt350#54: Beacon cord on two standoffs beside the carriage (study; boxes, cast rounds come with the remix)", fontsize=12)
fig.tight_layout(); os.makedirs(IMG, exist_ok=True); fig.savefig(os.path.join(IMG, "side_standoffs_sheet.png"), dpi=110)
print("drawn")
