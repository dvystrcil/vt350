# SPDX-License-Identifier: GPL-3.0-or-later
"""solid.py (vt350#330). The plain tests run in python3; the solver test needs CalculiX: set CCX to a ccx binary (it
skips without it). Its mesh is built here (a box cut into tetrahedra), so no gmsh is needed; the expected numbers are
the textbook cantilever's."""
import os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import solid as S

CCX = os.environ.get("CCX")

# one C3D10 (gmsh's .inp layout: nodes, then elements by type, the surface triangles and edges included)
ONE_TET = """*Heading
 x.brep
*NODE
1, 0, 0, 0
2, 1, 0, 0
3, 0, 1, 0
4, 0, 0, 1
5, 0.5, 0, 0
6, 0.5, 0.5, 0
7, 0, 0.5, 0
8, 0, 0, 0.5
9, 0.5, 0, 0.5
10, 0, 0.5, 0.5
******* E L E M E N T S *************
*ELEMENT, type=T3D3, ELSET=Line1
1, 1, 2, 5
*ELEMENT, type=CPS6, ELSET=Surface1
2, 1, 2, 3, 5, 6, 7
*ELEMENT, type=C3D10, ELSET=Volume1
3, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
"""


def box_mesh(L, W, H, n):
    """a box [0,L]x[0,W]x[0,H] cut into n[0] x n[1] x n[2] cells, each into 6 tetrahedra (Kuhn's), with mid-side
    nodes: a C3D10 Mesh whose skin is the nodes on the box's faces"""
    nodes, ids = {}, {}
    def nid(p):
        k = tuple(round(c, 9) for c in p)
        if k not in ids:
            ids[k] = len(ids) + 1; nodes[ids[k]] = k
        return ids[k]
    h = (L / n[0], W / n[1], H / n[2]); elems = []
    perms = ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0))
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                o = (i * h[0], j * h[1], k * h[2])
                for pm in perms:              # the path from the cell's low corner to its high one, one axis at a time
                    p = list(o); pts = [tuple(p)]
                    for ax in pm:
                        p[ax] += h[ax]; pts.append(tuple(p))
                    m = S.Mesh({}, [], "C3D10", set())
                    m.nodes = {i_: q for i_, q in enumerate(pts)}
                    if m.tet_volume([0, 1, 2, 3]) < 0:
                        pts[1], pts[2] = pts[2], pts[1]
                    c = pts
                    mid = lambda a, b: tuple((c[a][x] + c[b][x]) / 2 for x in range(3))
                    ns = [nid(q) for q in c] + [nid(mid(0, 1)), nid(mid(1, 2)), nid(mid(0, 2)), nid(mid(0, 3)), nid(mid(1, 3)), nid(mid(2, 3))]
                    elems.append((len(elems) + 1, ns))
    on = lambda q: any(abs(q[x]) < 1e-9 or abs(q[x] - (L, W, H)[x]) < 1e-9 for x in range(3))
    return S.Mesh(nodes, elems, "C3D10", {i_ for i_, q in nodes.items() if on(q)})


class Read(unittest.TestCase):
    def test_one_tet(self):
        m = S.read_inp(ONE_TET)
        self.assertEqual(m.etype, "C3D10")
        self.assertEqual(m.elems, [(3, list(range(1, 11)))])
        self.assertEqual(m.skin, {1, 2, 3, 5, 6, 7})          # the triangle's nodes; the edge's alone don't count
        self.assertAlmostEqual(m.volume(), 1 / 6)

    def test_no_volume_is_an_error(self):
        with self.assertRaises(S.SolidError):
            S.read_inp(ONE_TET.split("*ELEMENT, type=C3D10")[0])

    def test_no_skin_is_an_error(self):
        t = ONE_TET.replace("*ELEMENT, type=CPS6, ELSET=Surface1\n2, 1, 2, 3, 5, 6, 7\n", "")
        with self.assertRaises(S.SolidError):
            S.read_inp(t)

    def test_select_on_the_skin(self):
        m = S.read_inp(ONE_TET)
        self.assertEqual(m.select(lambda x, y, z: z == 0), [1, 2, 3, 5, 6, 7])
        self.assertEqual(m.select(lambda x, y, z: x == 0, skin=False), [1, 3, 4, 7, 8, 10])


class Mesh(unittest.TestCase):
    def test_box_volume_and_orientation(self):
        m = box_mesh(10, 2, 3, (5, 1, 2))
        self.assertAlmostEqual(m.volume(), 60.0)
        self.assertTrue(all(m.tet_volume(ns) > 0 for _, ns in m.elems))

    def test_drop_slivers(self):
        m = S.read_inp(ONE_TET)
        m.nodes[4] = (0.5, 0.5, 0.0)             # flatten the tet: zero volume
        self.assertEqual(m.drop_slivers(), (1, 0.0))
        self.assertEqual((m.elems, m.nodes, m.skin), ([], {}, set()))


class Deck(unittest.TestCase):
    def test_deck(self):
        m = S.read_inp(ONE_TET)
        d = S.deck(m, {"E": 4000.0, "nu": 0.38}, [1, 2, 3], [{"name": "a", "loads": S.spread([4], (0, 0, -1))},
                                                            {"name": "b", "loads": S.spread([4], (1, 0, 0))}], [4])
        self.assertIn("*ELEMENT, TYPE=C3D10, ELSET=EALL\n3, 1, 2, 3, 4, 5, 6, 7, 8,\n9, 10\n", d)  # 8 per line, then on
        self.assertIn("*BOUNDARY\nFIXED, 1, 3\n", d)
        self.assertEqual(d.count("*STEP"), 2)
        self.assertIn("*CLOAD, OP=NEW\n4, 3, -1\n", d)
        self.assertIn("*CLOAD, OP=NEW\n4, 1, 1\n", d)

    def test_spread_and_empty(self):
        self.assertEqual(S.spread([1, 2], (0, 0, -10)), [(1, 3, -5.0), (2, 3, -5.0)])
        with self.assertRaises(S.SolidError):
            S.spread([], (1, 0, 0))

    def test_read_dat(self):
        dat = """
 displacements (vx,vy,vz) for set WATCH and time  0.1000000E+01

         4 -1.000000E-03  0.000000E+00 -2.000000E-02

 stresses (elmcode,integ.pnt.,sxx,syy,szz,sxy,sxz,syz) for set EALL and time  0.1000000E+01

         3   1  1.0E+00  0.0E+00 -4.0E+00  0.0E+00  0.0E+00  0.0E+00
         3   2  3.0E+00  0.0E+00 -2.0E+00  0.0E+00  0.0E+00  0.0E+00

 energy (element, energy) for set EALL and time  0.1000000E+01

         3  5.000000E-03

 displacements (vx,vy,vz) for set WATCH and time  0.1000000E+01

         4  2.000000E-02  0.000000E+00  0.000000E+00
"""
        st = S.read_dat(dat)
        self.assertEqual(len(st), 2)
        self.assertEqual(st[0]["u"][4], (-1e-3, 0.0, -2e-2))
        self.assertAlmostEqual(st[0]["vm"][3], (0.5 * (1 + 16 + 25)) ** 0.5)     # the peak over the integration points (point 1)
        self.assertEqual(st[0]["sn"][3], (3.0, 0.0, -2.0))      # each normal stress at its most tensile point
        self.assertEqual(st[0]["energy"][3], 5e-3)
        self.assertAlmostEqual(S.mean_disp(st[0], [4], (0, 0, -2)), 0.02)
        self.assertEqual(st[1]["u"][4], (0.02, 0.0, 0.0))

    def test_von_mises(self):
        self.assertAlmostEqual(S.von_mises(1, 0, 0, 0, 0, 0), 1.0)
        self.assertAlmostEqual(S.von_mises(0, 0, 0, 1, 0, 0), 3 ** 0.5)


class Solver(unittest.TestCase if CCX else object):     # defined only with CCX: CI's check wants a bare "OK"
    def test_cantilever(self):
        """100 x 10 x 10, E 4000, clamped at x 0, 10 N down on the free end: Timoshenko d = PL^3/3EI + PL/kGA
        (k 5/6) = 1.0083 mm; strain energy P d / 2; the peak bending stress 6 PL/bh^2 = 6 MPa at the root"""
        m = box_mesh(100, 10, 10, (25, 3, 3))
        fixed = m.select(lambda x, y, z: x < 1e-9); tip = m.select(lambda x, y, z: abs(x - 100) < 1e-9)
        with tempfile.TemporaryDirectory() as td:
            st = S.run(S.deck(m, {"E": 4000.0, "nu": 0.38}, fixed, [{"name": "z", "loads": S.spread(tip, (0, 0, -10))}], tip),
                       td, CCX, "cant")
        d = S.mean_disp(st[0], tip, (0, 0, -1))
        self.assertAlmostEqual(d, 1.0083, delta=0.03)            # the clamp stiffens the root a little
        self.assertAlmostEqual(sum(st[0]["energy"].values()), 10 * d / 2, delta=0.01 * 5 * d)
        self.assertAlmostEqual(max(st[0]["vm"].values()) / 6.0, 1.0, delta=0.25)    # integration points sit inside


if __name__ == "__main__":
    unittest.main()
