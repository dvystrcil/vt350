# screwcheck: does a screw reach, and not bottom out, and can a key reach its head? (vt350#330, owner 2026-12-02 on the
# dock bar end bracket: "did you consider the length of screw needed?", "did you make sure the screw did not bottom
# out?"). Generic: any screw into any part; the sizes (screw length, the nut's thickness, the key) are the caller's.
#
#   import screwcheck as sc
#   r = sc.stackup(seat, axis, length, part, target)   # seat: the head's bearing point; axis: into the work
#   r -> {"grip": the part's material under the head (mm), "into": how far the tip passes the extrusion's face,
#         "target_spans": [(a, b), ...] the extrusion's material along the axis from the seat, "floor": the slot's
#         floor (its first material past the opening), "clear": floor - tip (< 0: it bottoms out)}
#   k = sc.key_access(seat, axis, head_h, obstacles, key_r=2.31, reach=40.0)
#   k -> {"clear": how far a straight key (a cylinder key_r round the axis, from the head's top back out) runs before
#         it meets an obstacle, "hit": the obstacle's label or None}
#
# Measured along the axis line itself (a segment's common with each shape), so it works on any extrusion profile: a
# 2020/2040 slot's opening is empty on the axis, and the slot floor (the profile's core) is the first material past it.
# lite-88's end brackets: M5x10, grip 5 -> 1.3 clear of a 2020's floor (6.3 below its face); grip 4.8 -> 1.1.
import FreeCAD, Part

V = FreeCAD.Vector


def spans_along(p, axis, target, reach):
    """[(a, b)]: the stretches of target's material on the segment p .. p + axis * reach, as distances from p"""
    a = V(axis); a.normalize()
    seg = Part.LineSegment(p, p + a * reach).toShape()
    c = seg.common(target)
    out = []
    for e in c.Edges:
        d0 = (e.valueAt(e.FirstParameter) - p).dot(a); d1 = (e.valueAt(e.LastParameter) - p).dot(a)
        out.append((round(min(d0, d1), 3), round(max(d0, d1), 3)))
    return sorted(out)


def _off(axis, d):
    """a vector d long, square to axis"""
    a = V(axis); a.normalize()
    q = V(1, 0, 0) if abs(a.x) < 0.9 else V(0, 1, 0)
    n = a.cross(q); n.normalize()
    return n * d


def stackup(seat, axis, length, part, target, reach=40.0, grip_off=3.5):
    """seat: the head's bearing point on the axis; axis: into the work; length: the screw's (under the head).
    grip: part's material from the seat on (the clamped plastic; part sits on target's face there). On a T-slot the
    axis runs through the slot's empty opening, so target's first material on the axis is the slot floor (the profile's
    core): clear = floor - length, < 0 when the screw bottoms out. A target with material right at the grip (no
    opening on the axis: a plain hole or a tapped part) has no floor: clear None."""
    # the grip off the axis (the part has its clearance hole on it), under the head: grip_off < the head's radius
    ps = spans_along(seat + _off(axis, grip_off), axis, part, reach)
    grip = ps[0][1] if ps and ps[0][0] < 1e-3 else 0.0
    ts = spans_along(seat, axis, target, reach)
    floor = next((a for a, b in ts if a > grip + 1e-3), None)
    blocked = any(a <= grip + 1e-3 < b for a, b in ts)          # material at the face on the axis: no opening
    return {"grip": round(grip, 3), "into": round(length - grip, 3), "target_spans": ts,
            "floor": None if blocked else floor, "clear": None if blocked or floor is None else round(floor - length, 3)}


def key_access(seat, axis, head_h, obstacles, key_r=2.31, reach=40.0):
    """a straight hex key in the head's socket, run back out along the axis: how far before it meets an obstacle.
    obstacles: [(label, shape)]. key_r: the key's corner radius (a 4 mm key for M5 SHCS: 2.31)."""
    a = V(axis); a.normalize()
    top = seat - a * head_h                      # the head's top face, where the key enters
    key = Part.makeCylinder(key_r, reach, top, a * -1)
    best = (reach, None)
    for lab, sh in obstacles:
        if not sh.BoundBox.intersect(key.BoundBox): continue
        c = key.common(sh)
        if c.isNull() or c.Volume < 1e-6: continue
        # the nearest point of the obstacle's overlap, measured back from the head's top
        d = min((v.Point - top).dot(a * -1) for v in c.Vertexes) if c.Vertexes else 0.0
        if d < best[0]: best = (max(d, 0.0), lab)
    return {"clear": round(best[0], 2), "hit": best[1]}
