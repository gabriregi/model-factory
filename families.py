"""Parametric model families. Each returns a cadquery Workplane (mm, Z up, flat on bed)."""
import cadquery as cq
from cadquery import Vector as V


def _screw_cut(x, y, z, d=4.2, head=8.5, direction=(0, 1, 0), length=30):
    """Countersunk screw hole as a cuttable solid, starting at (x,y,z) going along direction."""
    dr = V(*direction)
    p = V(x, y, z)
    shaft = cq.Solid.makeCylinder(d / 2, length, p, dr)
    cone = cq.Solid.makeCone(head / 2, d / 2, (head - d) / 2, p, dr)
    return cq.Workplane("XY").add(shaft).union(cq.Workplane("XY").add(cone))


def screwdriver_rack(n=6, hole_d=8.0, depth=40.0, wall=4.0):
    pitch = hole_d + 2 * wall
    length = pitch * n
    width = hole_d + 2 * wall
    ear = 14.0
    body = cq.Workplane("XY").box(length, width, depth, centered=(True, True, False))
    for i in range(n):
        x = -length / 2 + pitch * (i + 0.5)
        h = cq.Workplane("XY").workplane(offset=4).center(x, 0).circle(hole_d / 2 + 0.2).extrude(depth)
        body = body.cut(h)
    plate = (cq.Workplane("XY").box(length + 2 * ear, 5, depth, centered=(True, True, False))
             .translate((0, -(width / 2 + 2.5), 0)))
    body = body.union(plate)
    for sx in (-1, 1):
        x = sx * (length / 2 + ear / 2)
        body = body.cut(_screw_cut(x, width / 2 - 8 + 5 - 5 + 0, depth / 2, direction=(0, -1, 0), length=30)
                        .translate((0, 0, 0)) if False else
                        _screw_cut(x, 0, depth / 2, direction=(0, -1, 0), length=30))
    return body


def cable_clip(cable_d=6.0, wall=2.4, base_h=3.0):
    outer = cable_d + 2 * wall
    bl = outer + 14
    base = cq.Workplane("XY").box(bl, outer + 4, base_h, centered=(True, True, False))
    ring = cq.Workplane("XY").workplane(offset=base_h).circle(outer / 2).extrude(outer * 0.8)
    cut = cq.Workplane("XY").workplane(offset=base_h + 0.01).circle(cable_d / 2 + 0.2).extrude(outer)
    slot = (cq.Workplane("XY").workplane(offset=base_h + outer * 0.35)
            .rect(cable_d * 0.7, outer * 2).extrude(outer))
    body = base.union(ring).cut(cut).cut(slot)
    # screw hole in the base, countersunk from the top, away from the ring
    return body.cut(_screw_cut(-(bl / 2 - 3.8), 0, base_h, d=3.4, head=6.8, direction=(0, 0, -1), length=base_h + 1))


def desk_hook(thickness=25.0, reach=45.0, width=18.0, wall=4.0):
    t, r, k = thickness, reach, wall
    pts = [(0, -35), (k + 22, -35), (k + 22, -23), (k + 18, -23), (k + 18, -35 + k), (k, -35 + k),
           (k, 0), (r, 0), (r, k), (k, k), (k, t + k), (r, t + k), (r, t + 2 * k), (0, t + 2 * k)]
    return cq.Workplane("XZ").polyline(pts).close().extrude(-width)


FAMILIES = {"screwdriver_rack": screwdriver_rack, "cable_clip": cable_clip, "desk_hook": desk_hook}
