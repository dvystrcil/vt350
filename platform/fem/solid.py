"""A solid (tetrahedral) FEM of one part, solved by CalculiX (ccx) (vt350#330). Plain python3 (stdlib); no FreeCAD.

The mesh comes from gmsh's Abaqus/CalculiX writer (`gmsh part.brep -3 -order 2 -format inp`), which writes every
element it made: the volume's tetrahedra (C3D10, or C3D4 at order 1) and the surface triangles, whose nodes are the
part's outer skin. This module reads that file, picks node sets by position (the faces that bear on the frame, the
patches a load acts on), writes one ccx deck with one static step per load case, runs it and reads the `.dat` back:
the displacement of every loaded node, the peak von Mises stress and each element's strain energy.

Units: mm, N, MPa. Linear and isotropic, so every result scales with the load and with 1/E: two parts compared under
the same loads compare in stiffness whatever E is. Supports are bonded (all three translations fixed): a screwed,
preloaded face on an aluminium bar is close to that, and it treats every part being compared alike.
"""
import math
import os
import subprocess

SOLID_TYPES = {"C3D4": 4, "C3D10": 10}
SURFACE_TYPES = {"CPS3": 3, "CPS6": 6, "S3": 3, "S6": 6, "STRI65": 6}


class SolidError(RuntimeError):
    pass


class Mesh:
    def __init__(self, nodes, elems, etype, skin):
        self.nodes = nodes          # {id: (x, y, z)}
        self.elems = elems          # [(id, [node ids])], all of one solid type
        self.etype = etype          # "C3D10" or "C3D4"
        self.skin = skin            # set of node ids on the outer surface

    def select(self, pred, skin=True):
        """the node ids whose (x, y, z) satisfies pred; on the skin only, by default"""
        pool = self.skin if skin else self.nodes.keys()
        return sorted(n for n in pool if pred(*self.nodes[n]))

    def tet_volume(self, ns):
        """a tetrahedron's signed volume (mm^3) from its four corner nodes; > 0 for ccx's node order"""
        a, b, c, d = (self.nodes[n] for n in ns[:4])
        u = [b[i] - a[i] for i in range(3)]; w = [c[i] - a[i] for i in range(3)]; t = [d[i] - a[i] for i in range(3)]
        return (u[0] * (w[1] * t[2] - w[2] * t[1]) - u[1] * (w[0] * t[2] - w[2] * t[0]) + u[2] * (w[0] * t[1] - w[1] * t[0])) / 6

    def volume(self):
        """the mesh's volume (mm^3)"""
        return sum(abs(self.tet_volume(ns)) for _, ns in self.elems)

    def drop_slivers(self, tol=1e-9):
        """remove the flat tetrahedra (volume under tol mm^3) a mesher leaves at tiny CAD faces: ccx rejects them
        ("nonpositive jacobian"), and they carry nothing. -> (count, their total volume)"""
        keep, gone, gv = [], 0, 0.0
        for e, ns in self.elems:
            v = self.tet_volume(ns)
            if v < tol:
                gone += 1; gv += abs(v)
            else:
                keep.append((e, ns))
        if gone:
            self.elems = keep
            used = {n for _, ns in keep for n in ns}
            self.nodes = {n: p for n, p in self.nodes.items() if n in used}
            self.skin &= used
        return gone, gv


def read_inp(text):
    """gmsh's .inp -> Mesh. Solid elements of one type (the highest order present); surface triangles -> skin."""
    nodes, solids, skin = {}, {}, set()
    mode, etype = None, None
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("**"):
            continue
        if s.startswith("*"):
            key = s.split(",")[0].upper()
            mode = None
            if key == "*NODE":
                mode = "node"
            elif key == "*ELEMENT":
                t = [p.split("=")[1].strip().upper() for p in s.split(",") if p.strip().upper().startswith("TYPE")]
                etype = t[0] if t else None
                mode = "solid" if etype in SOLID_TYPES else "surf" if etype in SURFACE_TYPES else "skip"
            continue
        f = [x for x in s.replace(",", " ").split()]
        if mode == "node":
            nodes[int(f[0])] = (float(f[1]), float(f[2]), float(f[3]))
        elif mode == "solid":
            solids.setdefault(etype, []).append((int(f[0]), [int(x) for x in f[1:]]))
        elif mode == "surf":
            skin.update(int(x) for x in f[1:])
    if not solids:
        raise SolidError("no solid elements in the mesh (did gmsh mesh the volume? -3)")
    etype = "C3D10" if "C3D10" in solids else "C3D4"
    elems = solids[etype]
    if not skin:
        raise SolidError("no surface triangles in the mesh: gmsh writes them unless physical groups are set")
    used = {n for _, ns in elems for n in ns}
    return Mesh({n: p for n, p in nodes.items() if n in used}, elems, etype, skin & used)


def spread(nodes, total, mesh=None):
    """a force vector (fx, fy, fz) shared equally over nodes -> [(node, dof, F)]"""
    n = len(nodes)
    if not n:
        raise SolidError("a load has no nodes to act on")
    return [(nd, i + 1, total[i] / n) for nd in nodes for i in range(3) if total[i]]


def _lines(ids, per=8):
    ids = list(ids)
    return "\n".join(", ".join(str(x) for x in ids[i:i + per]) for i in range(0, len(ids), per))


def deck(mesh, material, fixed, cases, watch):
    """the ccx input: the mesh, material {"E", "nu"}, fixed node ids (all translations), and one static step per load
    case: cases = [{"name", "loads": [(node, dof, F)]}]. watch = node ids whose displacements are printed."""
    L = ["*HEADING", "vt350 solid FEM (platform/fem/solid.py)", "*NODE"]
    L += [f"{n}, {x:.6f}, {y:.6f}, {z:.6f}" for n, (x, y, z) in sorted(mesh.nodes.items())]
    L.append(f"*ELEMENT, TYPE={mesh.etype}, ELSET=EALL")
    for e, ns in mesh.elems:
        L.append(f"{e}, " + ", ".join(str(n) for n in ns[:8]) + ("," if len(ns) > 8 else ""))
        if len(ns) > 8:
            L.append(", ".join(str(n) for n in ns[8:]))
    L += ["*NSET, NSET=FIXED", _lines(fixed), "*NSET, NSET=WATCH", _lines(sorted(set(watch)))]
    L += ["*MATERIAL, NAME=M", "*ELASTIC", f"{material['E']}, {material['nu']}", "*SOLID SECTION, ELSET=EALL, MATERIAL=M",
          "*BOUNDARY", "FIXED, 1, 3"]
    for c in cases:
        L += ["*STEP", "*STATIC", "*CLOAD, OP=NEW"]
        L += [f"{n}, {d}, {F:.9g}" for n, d, F in c["loads"]]
        L += ["*NODE PRINT, NSET=WATCH", "U", "*EL PRINT, ELSET=EALL", "S", "*EL PRINT, ELSET=EALL", "ELSE", "*END STEP"]
    return "\n".join(L) + "\n"


def von_mises(sxx, syy, szz, sxy, sxz, syz):
    return math.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2) + 3 * (sxy ** 2 + sxz ** 2 + syz ** 2))


def read_dat(text):
    """ccx .dat of a deck() -> one dict per step, in order: {"u": {node: (ux, uy, uz)}, "vm": {elem: peak von Mises
    over its integration points}, "sn": {elem: (sxx, syy, szz), each the largest (most tensile) over its integration
    points}, "energy": {elem: strain energy, N mm}}. "sn" is for a printed part: the normal stress across its layers
    (szz for a part printed with +Z up) is what pulls layers apart."""
    steps, cur, mode = [], None, None
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("displacements"):
            cur = {"u": {}, "vm": {}, "sn": {}, "energy": {}}; steps.append(cur); mode = "u"; continue
        if s.startswith("stresses"):
            mode = "s"; continue
        if s.startswith("energy") or "internal energy" in s:
            mode = "e"; continue
        f = s.split()
        try:
            if mode == "u" and len(f) == 4:
                cur["u"][int(f[0])] = (float(f[1]), float(f[2]), float(f[3]))
            elif mode == "s" and len(f) == 8:
                e, sv = int(f[0]), [float(x) for x in f[2:]]
                vm = von_mises(*sv)
                if vm > cur["vm"].get(e, -1.0):
                    cur["vm"][e] = vm
                old = cur["sn"].get(e)
                cur["sn"][e] = tuple(sv[:3]) if old is None else tuple(max(a, b) for a, b in zip(old, sv[:3]))
            elif mode == "e" and len(f) == 2:
                cur["energy"][int(f[0])] = float(f[1])
            else:
                mode = None if mode and not f[0].lstrip("-").replace(".", "").isdigit() else mode
        except ValueError:
            mode = None
    return steps


def run(inp, workdir, ccx, name="solid", timeout=1800):
    """Write inp to workdir/name.inp, run ccx there, -> read_dat of the result. A ccx error raises SolidError."""
    os.makedirs(workdir, exist_ok=True)
    with open(os.path.join(workdir, name + ".inp"), "w") as f:
        f.write(inp)
    env = dict(os.environ, OMP_NUM_THREADS=os.environ.get("OMP_NUM_THREADS", "4"))
    r = subprocess.run([ccx, "-i", name], cwd=workdir, capture_output=True, text=True, timeout=timeout, env=env)
    with open(os.path.join(workdir, name + ".log"), "w") as f:
        f.write(r.stdout + r.stderr)
    errs = [l.strip() for l in (r.stdout + r.stderr).splitlines() if "*ERROR" in l]
    dat = os.path.join(workdir, name + ".dat")
    if r.returncode or errs or not os.path.isfile(dat):
        raise SolidError(f"ccx {name}: rc {r.returncode}; {errs[:3] or 'no .dat'} (log {workdir}/{name}.log)")
    with open(dat) as f:
        return read_dat(f.read())


def mean_disp(step, nodes, direction):
    """the loaded patch's mean displacement along a unit direction (mm)"""
    d = math.sqrt(sum(c * c for c in direction)); u = [c / d for c in direction]
    return sum(sum(step["u"][n][i] * u[i] for i in range(3)) for n in nodes) / len(nodes)
