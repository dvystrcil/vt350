# Is a printable mesh a closed solid, and does the CAD shape behind it mesh cleanly? (vt350#357)
#
# FreeCAD's Shape.isValid() can say True for a shape whose mesh is open, non-manifold or self-intersecting: a tiny
# B-spline blend that folds back on itself is a valid face, but its triangles fold over each other and the slicer gets a
# broken STL. Two checks:
#   mesh_report(mesh)      -> the written mesh: closed solid, manifold, self-intersections, facets, volume
#   folded_faces(shape)    -> the faces whose own mesh intersects itself (a fold or loop in the surface)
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
