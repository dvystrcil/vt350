# Is a printable mesh a closed solid, and does the CAD shape behind it mesh cleanly? (vt350#357)
#
# FreeCAD's Shape.isValid() can say True for a shape whose mesh is open, non-manifold or self-intersecting: a tiny
# B-spline blend that folds back on itself is a valid face, but its triangles fold over each other and the slicer gets a
# broken STL. Two checks:
#   mesh_report(mesh)      -> the written mesh: closed solid, manifold, self-intersections, facets, volume
#   folded_faces(shape)    -> the faces whose own mesh intersects itself (a fold or loop in the surface)
#   clean_mesh(shape, path) -> writes the mesh at the finest setting of LADDER that comes out clean (lite-90)
# Generic (platform): no printer names. Needs FreeCAD (Mesh, Part); the tests are test_meshcheck_fc.py.
import FreeCAD


def mesh_report(mesh):
    """the mesh's health (pass the STL as read back, Mesh.Mesh(path): an in-memory mesh from meshFromShape keeps
    duplicate points along the face seams and can read as open where the written file is closed): dict(closed, manifold, selfint, ok, facets, volume); ok = closed and manifold and no
    self-intersection (what a slicer takes without repair)"""
    closed = bool(mesh.isSolid())
    manifold = not mesh.hasNonManifolds()
    selfint = bool(mesh.hasSelfIntersections())
    return dict(closed=closed, manifold=manifold, selfint=selfint, ok=closed and manifold and not selfint,
                facets=mesh.CountFacets, volume=round(mesh.Volume, 2))


def report_text(r):
    """one log line: 'mesh closed True, manifold True, self-intersecting False (facets N, volume V)'"""
    return (f"mesh closed {r['closed']}, manifold {r['manifold']}, self-intersecting {r['selfint']} "
            f"(facets {r['facets']}, volume {r['volume']})")


def folded_faces(shape, linear=0.01, angular=0.1):
    """faces whose own mesh intersects itself: a surface that folds or loops back over itself (a valid face to
    Shape.isValid(), a broken STL to a slicer). Each face is meshed alone with the printed part's settings.
    -> [(index, surface type, area, self-intersections, (xmin, ymin, zmin))]"""
    import MeshPart
    out = []
    for i, f in enumerate(shape.Faces):
        try: m = MeshPart.meshFromShape(Shape=f, LinearDeflection=linear, AngularDeflection=angular)
        except Exception: continue
        if m.CountFacets and m.hasSelfIntersections():
            b = f.BoundBox
            out.append((i, type(f.Surface).__name__, round(f.Area, 3), len(m.getSelfIntersections()),
                        (round(b.XMin, 1), round(b.YMin, 1), round(b.ZMin, 1))))
    return out


def shape_mesh(shape, linear=0.01, angular=0.1):
    """the mesh a printed part is written with (derive_stls's settings)"""
    import MeshPart
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=linear, AngularDeflection=angular)


# Finest first. At 0.01 mm the mesher packs needle triangles against a CAD part's sliver faces (a 0.001 mm2 plane
# left by a boolean, a 0.3 mm2 blend), and they cross their neighbours: a closed B-rep, a self-intersecting STL. A
# coarser chord tolerance spans the sliver instead (vt350#357: 7 of 9 broken parts came out clean at 0.05 / 0.2).
# 0.1 mm is a quarter of a 0.4 mm nozzle's line, half a 0.2 mm layer.
LADDER = [(0.01, 0.1), (0.02, 0.1), (0.05, 0.2), (0.1, 0.3)]


def clean_mesh(shape, path, ladder=LADDER, max_dv=0.005):
    """write shape's mesh to path at the first (linear, angular) of ladder whose written STL is clean (mesh_report ok)
    and holds the shape's volume to max_dv (a fraction). None clean: the first setting's mesh is written (the caller
    reports it). A B-rep defect (an open seam, overlapping faces) stays broken at every setting: fix the part.
    -> (mesh as read back, (linear, angular), report, [(linear, angular, report) tried])"""
    import Mesh
    tried, first = [], None
    for ld, ad in ladder:
        shape_mesh(shape, ld, ad).write(path)
        m = Mesh.Mesh(path); r = mesh_report(m)
        r["dv"] = (m.Volume - shape.Volume) / shape.Volume if shape.Volume else 0.0
        tried.append((ld, ad, r))
        if first is None: first = (m, (ld, ad), r)
        if r["ok"] and abs(r["dv"]) <= max_dv:
            return m, (ld, ad), r, tried
    m, s, r = first
    shape_mesh(shape, *s).write(path)
    return Mesh.Mesh(path), s, r, tried
