"""The organizer in its assembled position, with stand-in tools and tie rods, and the checks the build runs on it.

Module i of each tier sits at x = i * module_w; the hanger tier at z = 0, the shelf tier at z = hanger_h. The side
panel part, inner face at its own x = 0, is translated to the +X end (side_pos_x, inner face at
x = modules * module_w); side_neg_x is the same part turned 180 degrees about the vertical axis through
y = depth / 2, occupying x -side_t..0. Key cones on each module's +X end wall seat in the next module's sockets, or
in side_pos_x's. Facing the unit, +X points to the viewer's left.
"""
import math
from itertools import combinations

from mathutils import Matrix, Vector

from organizer import geo, loads, parts
from organizer.params import Params

O = geo.OVERSHOOT
MAX_INTERFERENCE = 1.0  # mm3
MIRROR_TOL = 1e-3  # mm, distance from a mirrored vertex to the part surface
FLAT_TOL_DEG = 0.5  # a downward face within this angle of horizontal is flat; also the slack on max_overhang_deg
HOLE_AXIS_TOL = 1e-3  # |cos| between a hole axis and the vertical or a face normal, for a round horizontal hole
MIN_OVERHANG_AREA = 0.01  # mm^2; smaller regions are slivers left by the boolean solver, with unreliable normals
LAYER_FACTORS = ("floor_strip", "top_shelf")  # loads carried within layers; the rest cross layers


def _half_turn(x, y):
    """Rotation of 180 degrees about the vertical axis through (x, y)."""
    return Matrix(((-1, 0, 0, 2 * x), (0, -1, 0, 2 * y), (0, 0, 1, 0), (0, 0, 0, 1)))


def _place(ob, name, matrix):
    """Move ob from its part frame by matrix and name it. The matrix is kept on the object as "placement", so
    the checks can put the part back in its own frame (and so in its print orientation)."""
    geo.transform(ob, matrix)
    ob.name = name
    ob.data.name = name
    ob["placement"] = [v for row in matrix for v in row]
    return ob


def placement(ob):
    """The matrix _place moved ob by; the identity for an object that was not placed."""
    if "placement" not in ob:
        return Matrix.Identity(4)
    v = list(ob["placement"])
    return Matrix([v[0:4], v[4:8], v[8:12], v[12:16]])


def make_tool_dummy(p: Params):
    """Stand-in drill in the first bay, from Params.tool_yz: body on the floor top, chuck toward the wall, body
    rear behind the front lip; handle neck down through the slot; battery below, its rear in line with the body
    rear. The neck runs O into the body and the battery so the unions share no faces."""
    cx = p.bay_pitch / 2
    yz = p.tool_yz
    body = geo.box(cx - p.tool_body_w / 2, cx + p.tool_body_w / 2, *yz["body"])
    ny0, ny1, nz0, nz1 = yz["neck"]
    neck = geo.box(cx - p.tool_neck_w / 2, cx + p.tool_neck_w / 2, ny0, ny1, nz0 - O, nz1 + O)
    batt = geo.box(cx - p.tool_batt_w / 2, cx + p.tool_batt_w / 2, *yz["battery"])
    return geo.union(geo.union(body, neck), batt)


def make_rod_dummy(p: Params, modules: int):
    """The installed tie rods (p.installed_rods, in order), each running rod_dummy_overhang past both side
    panels."""
    x0 = -p.side_t - p.rod_dummy_overhang
    x1 = modules * p.module_w + p.side_t + p.rod_dummy_overhang
    return [geo.cyl_x(p.rod_dummy_d, x0, x1, y, z) for y, z in p.installed_rods]


def place_tools(p: Params, modules: int):
    """One stand-in tool per bay, keyed tool_0.. from -X (the viewer's right)."""
    base = make_tool_dummy(p)
    tools = {}
    for j in range(modules * p.bays_per_module):
        tools[f"tool_{j}"] = _place(geo.copy(base), f"tool_{j}", Matrix.Translation((j * p.bay_pitch, 0, 0)))
    geo.delete(base)
    return tools


def assemble(p: Params, modules: int = 2, chargers: int = 1):
    """Every part, tool and rod in the assembled position. chargers = 1 mounts a charger plate on side_pos_x;
    chargers = 2 adds one on side_neg_x."""
    w, d, n = p.module_w, p.depth, modules
    objs = {}
    for tier, make, z in (("hanger", parts.make_hanger, 0), ("shelf", parts.make_shelf, p.hanger_h)):
        base = make(p)
        for i in range(n):
            objs[f"{tier}_{i}"] = _place(geo.copy(base), f"{tier}_{i}", Matrix.Translation((i * w, 0, z)))
        geo.delete(base)

    side = parts.make_side(p)
    objs["side_neg_x"] = _place(geo.copy(side), "side_neg_x", _half_turn(0, d / 2))
    objs["side_pos_x"] = _place(side, "side_pos_x", Matrix.Translation((n * w, 0, 0)))

    charger = parts.make_charger_plate(p)
    mounts = [Matrix.Translation((n * w + p.side_t, 0, 0)), _half_turn(-p.side_t / 2, d / 2)]
    for k in range(chargers):
        objs[f"charger_{k}"] = _place(geo.copy(charger), f"charger_{k}", mounts[k])
    geo.delete(charger)

    objs.update(place_tools(p, n))
    for k, rod in enumerate(make_rod_dummy(p, n)):
        objs[f"rod_{k}"] = _place(rod, f"rod_{k}", Matrix.Identity(4))
    return objs


def kind(name):
    """Part kind (a key of geo.PRINT_ROTATIONS) of a printed part, or None for tools, rods and other dummies."""
    k = name.split("_")[0]
    return k if k in geo.PRINT_ROTATIONS else None


def print_size(ob, part_kind):
    """Bounding box size (x, y, z) of ob in its print orientation."""
    lo, hi = geo.bbox(ob, geo.PRINT_ROTATIONS[part_kind] @ placement(ob).inverted())
    return tuple(hi[i] - lo[i] for i in range(3))


def mirror_error(ob, y_mid):
    """Largest distance (mm) from a vertex of ob, reflected about the plane y = y_mid, to the surface of ob.
    Zero when ob equals its own mirror image."""
    tree = geo.bvh_tree(ob)
    worst = 0.0
    for v in ob.data.vertices:
        _loc, _n, _i, dist = tree.find_nearest(Vector((v.co.x, 2 * y_mid - v.co.y, v.co.z)))
        worst = max(worst, dist)
    return worst


def _round_hole_d(faces):
    """Diameter (mm) of the horizontal round hole whose ceiling is the given faces, or None when the faces do
    not lie on one cylinder with a horizontal axis. Face normals point out of the solid, toward the hole axis."""
    a, b = max(((a, b) for a in faces for b in faces),
               key=lambda q: q[0]["normal"].cross(q[1]["normal"]).length)
    axis = a["normal"].cross(b["normal"])
    if axis.length < 1e-6:
        return None
    axis.normalize()
    if abs(axis.z) > HOLE_AXIS_TOL or any(abs(f["normal"].dot(axis)) > HOLE_AXIS_TOL for f in faces):
        return None
    # Both faces lie at radius r from the axis: centre_a + r n_a = centre_b + r n_b, across the axis.
    gap = b["centre"] - a["centre"]
    gap -= axis * gap.dot(axis)
    return 2 * gap.length / (a["normal"] - b["normal"]).length


def overhang_regions(p: Params, ob, part_kind):
    """Downward-facing surfaces of ob, in its print orientation, that are more than p.max_overhang_deg from
    vertical, leaving out the bed. One dict per edge-connected region: feature ("bridge" for a flat ceiling,
    "round hole" for the top of a horizontal round hole, "overhang" for anything else); size (bridge span, the
    shorter side of the ceiling's bounding box in the bed plane; hole diameter; or the region's largest extent);
    area (mm^2); z (lowest point above the bed); allowed (a bridge of at most p.max_bridge or a round hole of at
    most p.max_round_hole_d). Regions under MIN_OVERHANG_AREA are left out."""
    flat = geo.to_print(ob, part_kind, placement(ob))
    groups = geo.downward_regions(flat, p.max_overhang_deg + FLAT_TOL_DEG)
    geo.delete(flat)
    flat_nz = -math.cos(math.radians(FLAT_TOL_DEG))
    regions = []
    for faces in groups:
        if sum(f["area"] for f in faces) < MIN_OVERHANG_AREA:
            continue
        pts = [c for f in faces for c in f["verts"]]
        lo = Vector([min(c[i] for c in pts) for i in range(3)])
        hi = Vector([max(c[i] for c in pts) for i in range(3)])
        r = {"area": sum(f["area"] for f in faces), "z": lo.z}
        hole_d = None
        if all(f["normal"].z < flat_nz for f in faces):
            span = min(hi.x - lo.x, hi.y - lo.y)
            r.update(feature="bridge", size=span, allowed=span <= p.max_bridge + geo.CONTACT_TOL)
        elif (hole_d := _round_hole_d(faces)) is not None:
            r.update(feature="round hole", size=hole_d, allowed=hole_d <= p.max_round_hole_d + geo.CONTACT_TOL)
        else:
            r.update(feature="overhang", size=max(hi - lo), allowed=False)
        regions.append(r)
    return regions


def overhang_problems(p: Params, name, ob, part_kind):
    """One line per region from overhang_regions that is not allowed."""
    problems = []
    for r in overhang_regions(p, ob, part_kind):
        if r["allowed"]:
            continue
        what = {"bridge": f"flat ceiling spanning {r['size']:.1f} mm (limit {p.max_bridge} mm)",
                "round hole": f"round hole d{r['size']:.1f} mm (limit d{p.max_round_hole_d} mm)",
                "overhang": f"surface more than {p.max_overhang_deg} degrees from vertical, "
                            f"{r['size']:.1f} mm across"}[r["feature"]]
        problems.append(f"{name}: unsupported overhang: {what}, {r['area']:.1f} mm^2, {r['z']:.1f} mm above the bed")
    return problems


def _boxes_overlap(a, b):
    (alo, ahi), (blo, bhi) = a, b
    return all(min(ahi[i], bhi[i]) - max(alo[i], blo[i]) > geo.CONTACT_TOL for i in range(3))


def _closed(r):
    return r["manifold"] and not r["boundary_edges"] and r["volume"] > 0 and r["shells"] == 1


def _x_intervals(tree, y, z, x0, x1):
    """Solid intervals of a closed mesh along the line (y, z) from x0 to x1, by ray casting along +x. Each cast
    restarts 1e-3 mm past the last hit: the BVH works in single precision, so a smaller step can return the same
    hit again."""
    hits, x, d = [], x0, Vector((1, 0, 0))
    for _ in range(10000):
        loc, _n, _i, _dist = tree.ray_cast(Vector((x, y, z)), d, x1 - x)
        if loc is None:
            break
        hits.append(loc.x)
        x = loc.x + 1e-3
    return list(zip(hits[0::2], hits[1::2]))


def tool_bearing(p: Params, tool, hanger):
    """Smallest width (mm) over which the tool's footprint just above the floor top overlaps the floor strip on
    either side of its slot, sampled along three lines across the bay over the straight part of the slot.
    0 when the footprint does not reach a strip on both sides."""
    trees = [geo.bvh_tree(tool), geo.bvh_tree(hanger)]
    lo, hi = geo.bbox(hanger)
    y0 = p.depth - p.slot_depth + p.slot_w / 2
    y1 = p.depth - p.floor_lip_h
    worst = float("inf")
    for f in (0.1037, 0.5037, 0.8937):  # off-round fractions keep the lines clear of mesh edges
        y = y0 + f * (y1 - y0)
        body = _x_intervals(trees[0], y, p.floor_t + 0.05, lo.x - 1, hi.x + 1)
        floor = _x_intervals(trees[1], y, p.floor_t - 0.05, lo.x - 1, hi.x + 1)
        seats = [min(b1, f1) - max(b0, f0) for b0, b1 in body for f0, f1 in floor if min(b1, f1) > max(b0, f0)]
        worst = min(worst, min(seats[0], seats[-1]) if len(seats) >= 2 else 0.0)
    return worst


def _bearing_problems(p: Params, name, tool, hangers):
    lo, hi = geo.bbox(tool)
    cx = (lo.x + hi.x) / 2
    below = [h for h in hangers if geo.bbox(h)[0].x <= cx <= geo.bbox(h)[1].x]
    if not below:
        return [f"{name}: no hanger module below it"]
    bearing = tool_bearing(p, tool, below[0])
    if bearing < p.min_tool_bearing:
        return [f"{name}: bears {bearing:.1f} mm on a floor strip, below {p.min_tool_bearing} mm"]
    return []


def part_problems(p: Params, name, ob, part_kind=None):
    """Closed-solid check (one shell) for any object; print-size and overhang checks when part_kind is given;
    mirror check for side panels."""
    r = geo.mesh_report(ob)
    if not _closed(r):
        return [f"{name}: not one closed solid (manifold={r['manifold']}, open edges={r['boundary_edges']}, "
                f"volume={r['volume']:.0f} mm^3, {r['shells']} shells)"]
    problems = []
    if part_kind is not None:
        sx, sy, sz = print_size(ob, part_kind)
        if max(sx, sy) > p.max_xy or sz > p.max_z:
            problems.append(f"{name}: print size {sx:.1f} x {sy:.1f} x {sz:.1f} mm exceeds "
                            f"{p.max_xy} x {p.max_xy} x {p.max_z} mm")
        problems += overhang_problems(p, name, ob, part_kind)
    if part_kind == "side":
        err = mirror_error(ob, p.depth / 2)
        if err > MIRROR_TOL:
            problems.append(f"{name}: not its own mirror image about y = {p.depth / 2} (deviation {err:.3f} mm)")
    return problems


def check(p: Params, objs):
    """Problems with the assembly, one line each, naming the part; an empty list when it is sound."""
    problems = []
    try:
        p.validate()
    except ValueError as exc:
        problems.append(f"params: {exc}")

    solid = {}
    for name, ob in objs.items():
        problems += part_problems(p, name, ob, kind(name))
        if _closed(geo.mesh_report(ob)):
            solid[name] = ob

    for factor, value in loads.safety_factors(p).items():
        need = p.min_sf_layer if factor in LAYER_FACTORS else p.min_sf_interlayer
        if value < need:
            problems.append(f"safety factor {factor} = {value:.1f}, below {need}")

    hangers = [ob for name, ob in solid.items() if name.startswith("hanger_")]
    for name, ob in solid.items():
        if name.startswith("tool_"):
            problems += _bearing_problems(p, name, ob, hangers)

    if not solid:
        return problems
    # The wall plane: a 10 mm slab behind y = 0, 10 mm larger in x and z than everything else.
    boxes = {name: geo.bbox(ob) for name, ob in solid.items()}
    lo = [min(b[0][i] for b in boxes.values()) - 10 for i in range(3)]
    hi = [max(b[1][i] for b in boxes.values()) + 10 for i in range(3)]
    wall = geo.box(lo[0], hi[0], -10, 0, lo[2], hi[2])
    bodies = dict(solid, wall=wall)
    boxes["wall"] = geo.bbox(wall)
    for a, b in combinations(bodies, 2):
        if not _boxes_overlap(boxes[a], boxes[b]):
            continue
        vol = geo.interference(bodies[a], bodies[b])
        if vol >= MAX_INTERFERENCE:
            problems.append(f"{a} and {b} overlap by {vol:.1f} mm^3")
    geo.delete(wall)
    return problems
