"""Mesh primitives, exact booleans and mesh checks. 1 Blender unit = 1 mm."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SEGMENTS = 128
_counter = 0


def reset_scene() -> None:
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


def _delete(ob):
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)


def cyl(d, z0, z1, x=0.0, y=0.0, d_top=None):
    """Cylinder, or a cone frustum when d_top is given (d_top=0 gives a cone)."""
    bm = bmesh.new()
    r2 = d / 2 if d_top is None else d_top / 2
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=SEGMENTS,
                          radius1=d / 2, radius2=r2, depth=z1 - z0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, (z0 + z1) / 2))
    return _obj_from_bm(bm, "cyl")


def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(x1 - x0, y1 - y0, z1 - z0))
    bmesh.ops.translate(bm, verts=bm.verts, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return _obj_from_bm(bm, "box")


def y_cyl(r, y0, y1, cx, cz):
    """Cylinder whose axis is parallel to Y."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=2 * SEGMENTS,
                          radius1=r, radius2=r, depth=y1 - y0)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, (y0 + y1) / 2, cz))
    return _obj_from_bm(bm, "ycyl")


def sphere(r, center):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    return _obj_from_bm(bm, "sphere")


def rounded_rect_points(lx, ly, r, z, n=16):
    pts = []
    for cx, cy, a0 in ((lx / 2 - r, ly / 2 - r, 0), (-lx / 2 + r, ly / 2 - r, 90),
                       (-lx / 2 + r, -ly / 2 + r, 180), (lx / 2 - r, -ly / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), z)))
    return pts


def circle_points(d, z, n=SEGMENTS):
    return [Vector((d / 2 * math.cos(2 * math.pi * i / n), d / 2 * math.sin(2 * math.pi * i / n), z))
            for i in range(n)]


def hull(points):
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    junk = [e for e in res.get("geom_interior", []) + res.get("geom_unused", [])
            if isinstance(e, bmesh.types.BMVert)]
    if junk:
        bmesh.ops.delete(bm, geom=junk, context="VERTS")
    return _obj_from_bm(bm, "hull")


def _boolean(a, b, op):
    mod = a.modifiers.new("b", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = b
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(a.evaluated_get(dg))
    # Triangulate and weld: the exact solver returns n-gons with bridged holes, and
    # cutting those again in a later boolean can leave open edges.
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(me)
    bm.free()
    global _counter
    _counter += 1
    out = bpy.data.objects.new(f"solid_{_counter}", me)
    bpy.context.scene.collection.objects.link(out)
    _delete(a)
    _delete(b)
    return out


def union(*objs):
    out = objs[0]
    for o in objs[1:]:
        out = _boolean(out, o, "UNION")
    return out


def difference(a, *cutters):
    for c in cutters:
        a = _boolean(a, c, "DIFFERENCE")
    return a


def intersect(a, b):
    return _boolean(a, b, "INTERSECT")


def tube(od, id_, z0, z1):
    return difference(cyl(od, z0, z1), cyl(id_, z0 - 1, z1 + 1))


def copy(ob):
    c = ob.copy()
    c.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(c)
    return c


def transform(ob, matrix):
    ob.data.transform(matrix)
    ob.data.update()
    return ob


def _bm(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    return bm


def mesh_report(ob) -> dict:
    bm = _bm(ob)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    manifold = len(bm.faces) > 0 and all(e.is_manifold for e in bm.edges)
    vol = bm.calc_volume(signed=True) if bm.faces else 0.0
    if bm.verts:
        lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
        hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    else:
        lo = hi = Vector((0, 0, 0))
    bm.free()
    return {"manifold": manifold, "boundary_edges": boundary, "volume": vol, "bbox": (lo, hi)}


def volume(ob) -> float:
    return abs(mesh_report(ob)["volume"])


def is_inside(ob, point) -> bool:
    """Ray parity test. The direction is skewed so rays do not run along mesh edges."""
    bm = _bm(ob)
    tree = BVHTree.FromBMesh(bm)
    d = Vector((1.0, 0.01371, 0.00713)).normalized()
    origin = Vector(point)
    hits = 0
    while hits < 1000:
        loc, _n, _i, _dist = tree.ray_cast(origin, d)
        if loc is None:
            break
        hits += 1
        origin = loc + d * 1e-3   # larger than float32 noise, so one surface is not counted twice
    bm.free()
    return hits % 2 == 1


def faces(ob):
    """Yield (normal, [vertex coordinates]) for every face."""
    bm = _bm(ob)
    out = [(f.normal.copy(), [v.co.copy() for v in f.verts]) for f in bm.faces]
    bm.free()
    return out
