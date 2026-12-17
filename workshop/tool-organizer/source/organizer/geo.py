"""Mesh primitives, checked exact booleans and mesh measurements. 1 Blender unit = 1 mm.

Prismatic shapes are built directly from an outline (`prism`, `prism_x`) so that most parts need few
booleans. Every boolean result is cleaned and verified to be a closed solid; a failed check raises.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SEGMENTS = 128
OVERSHOOT = 1.0  # cutters extend this far past the faces they open, so no cut face is coplanar
CONTACT_TOL = 1e-3  # surfaces closer than this (mm) count as touching, not interfering
_counter = 0

# Maps local (u, v, w) to (Y, Z, X): a prism built along local Z then runs along X.
_ALONG_X = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

# Rotation from the assembled frame to print orientation, by part name.
PRINT_ROTATIONS = {
    "hanger": Matrix.Rotation(math.pi / 2, 4, "X"),  # back wall down: assembled +Y becomes print +Z
    "shelf": Matrix.Rotation(math.pi / 2, 4, "X"),
    # Inner face (x = 0) down: (x, y, z) -> (y, z, x), a proper rotation giving a 200 x 248 x 8 print box.
    "side": Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))),
    # Slotted face (+x) down: (x, y, z) -> (z, y, -x), a proper rotation giving a 120 x 120 x 25 print box.
    "charger": Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))),
}


def reset_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)


def _obj_from_bm(bm, name="solid"):
    global _counter
    _counter += 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}_{_counter}")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"{name}_{_counter}", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def delete(ob):
    """Remove ob and its mesh, if no other object uses the mesh."""
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)


def box(x0, x1, y0, y1, z0, z1):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def prism(points_xy, z0, z1):
    """Extrude a simple closed outline (no repeated end point) from z0 to z1."""
    bm = bmesh.new()
    bottom = [bm.verts.new((x, y, z0)) for x, y in points_xy]
    top = [bm.verts.new((x, y, z1)) for x, y in points_xy]
    bm.faces.new(bottom)
    bm.faces.new(top)
    n = len(points_xy)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    return _obj_from_bm(bm, "prism")


def prism_x(points_yz, x0, x1):
    """Extrude an outline drawn in the YZ plane from x0 to x1."""
    return transform(prism(points_yz, x0, x1), _ALONG_X)


def circle_points(d, cx, cy, n=SEGMENTS):
    r = d / 2
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def cyl_z(d, x, y, z0, z1):
    return prism(circle_points(d, x, y), z0, z1)


def cyl_x(d, x0, x1, y, z):
    return prism_x(circle_points(d, y, z), x0, x1)


def cone_x(d, x0, x1, y, z, n=SEGMENTS):
    """Cone along X: base of diameter d centred on (y, z) at x0, apex at x1."""
    bm = bmesh.new()
    r = d / 2
    ring = [bm.verts.new((x0, y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)))
            for i in range(n)]
    apex = bm.verts.new((x1, y, z))
    bm.faces.new(ring)
    for i in range(n):
        bm.faces.new((ring[i], ring[(i + 1) % n], apex))
    return _obj_from_bm(bm, "cone")


def frustum_x(d0, d1, x0, x1, y, z, n=SEGMENTS):
    """Truncated cone along X centred on (y, z): diameter d0 at x0, d1 at x1, flat ends."""
    bm = bmesh.new()
    rings = []
    for x, d in ((x0, d0), (x1, d1)):
        r = d / 2
        rings.append([bm.verts.new((x, y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)))
                      for i in range(n)])
    a, b = rings
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return _obj_from_bm(bm, "frustum")


def teardrop_points(d, cy, cz, n=SEGMENTS):
    """Teardrop outline in the YZ plane: a circle with 45 degree flanks meeting at an apex on +Y."""
    r = d / 2
    pts = [(cy + r * math.sqrt(2), cz)]
    for i in range(n + 1):
        a = math.radians(45 + 270 * i / n)
        pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def teardrop_x(d, x0, x1, y, z):
    """Hole of diameter d along X from x0 to x1, centred on (y, z), apex toward +Y."""
    return prism_x(teardrop_points(d, y, z), x0, x1)


def copy(ob):
    c = ob.copy()
    c.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(c)
    return c


def transform(ob, matrix):
    ob.data.transform(matrix)
    ob.data.update()
    return ob


def _shell_count(bm):
    """Number of edge-connected face groups in bm."""
    seen, shells = set(), 0
    for f in bm.faces:
        if f.index in seen:
            continue
        shells += 1
        seen.add(f.index)
        stack = [f]
        while stack:
            for e in stack.pop().edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
    return shells


def mesh_report(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    manifold = len(bm.faces) > 0 and all(e.is_manifold for e in bm.edges)
    vol = bm.calc_volume(signed=True) if bm.faces else 0.0
    shells = _shell_count(bm)
    bm.free()
    box = bbox(ob) if ob.data.vertices else (Vector((0, 0, 0)), Vector((0, 0, 0)))
    return {"manifold": manifold, "boundary_edges": boundary, "volume": vol, "shells": shells, "bbox": box}


def check_solid(ob, what):
    """Raise RuntimeError unless ob is one closed, outward-facing solid."""
    r = mesh_report(ob)
    if not r["manifold"] or r["boundary_edges"] or r["volume"] <= 0 or r["shells"] != 1:
        raise RuntimeError(
            f"{what}: not one closed solid (manifold={r['manifold']}, boundary_edges={r['boundary_edges']}, "
            f"volume={r['volume']:.3f}, {r['shells']} shells)"
        )
    return ob


def _boolean(a, b, op):
    """Exact boolean of a and b; consumes both and returns a new object (possibly empty)."""
    mod = a.modifiers.new("b", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = b
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(a.evaluated_get(dg))
    # The exact solver returns n-gons with bridged holes; later booleans on those can leave open
    # edges. Triangulating and welding coincident vertices gives clean input for the next step.
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    global _counter
    _counter += 1
    out = bpy.data.objects.new(f"solid_{_counter}", me)
    bpy.context.scene.collection.objects.link(out)
    delete(a)
    delete(b)
    return out


def union(a, b):
    return check_solid(_boolean(a, b, "UNION"), "union")


def cut(a, b):
    return check_solid(_boolean(a, b, "DIFFERENCE"), "cut")


def intersect(a, b):
    return check_solid(_boolean(a, b, "INTERSECT"), "intersect")


def bbox(ob, matrix=None):
    """(lo, hi) corners of the axis-aligned bounding box of ob's vertices, after matrix (a 3x3 or 4x4) if given."""
    co = [v.co for v in ob.data.vertices]
    if matrix is not None:
        co = [matrix @ c for c in co]
    return (Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)]))


def bvh_tree(ob):
    """BVH tree of ob's mesh, for ray casts and nearest-point queries."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def _shrunk_bmesh(ob, d):
    """BMesh of ob with its surface moved d mm inward along the vertex normals."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    for v in bm.verts:
        v.co -= v.normal * d
    return bm


def _shrunk_tree(ob, d):
    """BVH tree of ob's surface moved d mm inward, and one of its vertices."""
    bm = _shrunk_bmesh(ob, d)
    tree = BVHTree.FromBMesh(bm)
    point = next(iter(bm.verts)).co.copy()
    bm.free()
    return tree, point


def _shrunk_copy(ob, d):
    return _obj_from_bm(_shrunk_bmesh(ob, d), "shrunk")


def point_inside(tree, point):
    """Ray parity test against a BVH tree. The ray is skewed so it does not run along mesh edges or faces."""
    d = Vector((1.0, 0.01371, 0.00713)).normalized()
    origin = Vector(point)
    hits = 0
    while hits < 10000:
        loc, _n, _i, _dist = tree.ray_cast(origin, d)
        if loc is None:
            break
        hits += 1
        origin = loc + d * 1e-3
    return hits % 2 == 1


def interference(a, b):
    """Volume (mm3) shared by a and b. Leaves a and b unchanged.

    Surfaces in contact count as no interference, and a penetration shallower than CONTACT_TOL is not detected:
    1. If the bounding boxes overlap by CONTACT_TOL or less on any axis, the result is 0.
    2. Both surfaces are moved CONTACT_TOL inward along their vertex normals. If the moved surfaces do not cross
       and neither contains a vertex of the other (ray parity), the result is 0.
    3. Otherwise the result is the volume of the exact intersection of a, moved CONTACT_TOL inward, with b. The
       offset keeps the exact solver away from coincident faces that differ by floating-point noise, which it
       mishandles and which make it slow.
    """
    (alo, ahi), (blo, bhi) = bbox(a), bbox(b)
    lo = Vector([max(alo[i], blo[i]) for i in range(3)])
    hi = Vector([min(ahi[i], bhi[i]) for i in range(3)])
    if any(hi[i] - lo[i] <= CONTACT_TOL for i in range(3)):
        return 0.0
    ta, pa = _shrunk_tree(a, CONTACT_TOL)
    tb, pb = _shrunk_tree(b, CONTACT_TOL)
    if not ta.overlap(tb) and not point_inside(tb, pa) and not point_inside(ta, pb):
        return 0.0
    out = _boolean(_shrunk_copy(a, CONTACT_TOL), copy(b), "INTERSECT")
    vol = abs(mesh_report(out)["volume"])
    delete(out)
    return vol


def to_print(ob, part_name, placement=None):
    """Copy of ob rotated to the part's print orientation, resting on z = 0. placement, if given, is the matrix
    that moved the part from its own frame to where ob is; it is undone first."""
    m = PRINT_ROTATIONS[part_name] if placement is None else PRINT_ROTATIONS[part_name] @ placement.inverted()
    c = transform(copy(ob), m)
    z0 = bbox(c)[0][2]
    return transform(c, Matrix.Translation((0, 0, -z0)))


def downward_regions(ob, max_deg):
    """Edge-connected groups of the faces of ob that face down and are more than max_deg from vertical, leaving
    out faces on the plane z = 0 (the print bed). Each face is a dict: normal (out of the solid), area, centre
    and verts (coordinates)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    limit = math.sin(math.radians(max_deg))
    picked = {f for f in bm.faces
              if f.calc_area() > 1e-9 and -f.normal.z > limit and max(v.co.z for v in f.verts) > CONTACT_TOL}
    groups, seen = [], set()
    for f in picked:
        if f in seen:
            continue
        seen.add(f)
        group, stack = [], [f]
        while stack:
            g = stack.pop()
            group.append({"normal": g.normal.copy(), "area": g.calc_area(), "centre": g.calc_center_median(),
                          "verts": [v.co.copy() for v in g.verts]})
            for e in g.edges:
                for h in e.link_faces:
                    if h in picked and h not in seen:
                        seen.add(h)
                        stack.append(h)
        groups.append(group)
    bm.free()
    return groups
