"""Printable parts, each returned in the assembled frame with its tier's left-back-bottom corner at the origin."""
from organizer import geo
from organizer.params import Params

O = geo.OVERSHOOT


def _cone_base_d(d, h):
    """Base diameter of a cone that has diameter d at its nominal base and its apex h from it, when the base
    is moved O further from the apex, so that a cutter or a fused cone starts past the face it sits on."""
    return d * (h + O) / h


def _frame(p: Params, h, top_t, floor_t, rod_z, z0=0):
    """Module shell shared by the hanger and shelf tiers.

    Back wall, two end walls, top and floor; rod teardrops along X through the end walls at rod_z
    (tier-local); M5 joint holes through the end walls; key cones on the right end wall and matching
    sockets on the left. z0 is the assembled height of the tier underside: it selects the panel joint
    holes and key cones from Params that fall in this tier and shifts them to tier-local z.
    """
    w, d = p.module_w, p.depth
    ob = geo.box(0, w, 0, d, 0, h)
    ob = geo.cut(ob, geo.box(p.wall_t, w - p.wall_t, p.wall_t, d + O, floor_t, h - top_t))
    for y in p.rod_ys:
        ob = geo.cut(ob, geo.teardrop_x(p.rod_d, -O, w + O, y, rod_z))
    for y, z in p.panel_joint_holes:
        if z0 <= z < z0 + h:
            ob = geo.cut(ob, geo.cyl_x(p.joint_d, -O, w + O, y, z - z0))
    cone_d = _cone_base_d(p.key_cone_d, p.key_cone_h)
    sock_h = p.key_cone_h + p.fit_clearance
    sock_d = _cone_base_d(p.key_cone_d + 2 * p.fit_clearance, sock_h)
    for y, z in p.key_cones:
        if z0 <= z < z0 + h:
            ob = geo.union(ob, geo.cone_x(cone_d, w - O, w + p.key_cone_h, y, z - z0))
            ob = geo.cut(ob, geo.cone_x(sock_d, -O, sock_h, y, z - z0))
    return ob


def _slot_outline(p: Params, cx):
    """Slot open at the front (y = depth), running back slot_depth, with a semicircular closed end."""
    r = p.slot_w / 2
    yc = p.depth - p.slot_depth + r
    n = geo.SEGMENTS // 2
    arc = [geo.circle_points(p.slot_w, cx, yc, 2 * n)[(n + i) % (2 * n)] for i in range(n + 1)]
    return [(cx + r, p.depth + O), (cx - r, p.depth + O)] + arc


def make_hanger(p: Params):
    h, w, d = p.hanger_h, p.module_w, p.depth
    ob = _frame(p, h, p.hanger_top_t, p.floor_t, p.rod_z_hanger)

    # Dividers between bays, full depth and full clear height.
    for i in range(1, p.bays_per_module):
        x = i * p.bay_pitch
        ob = geo.union(ob, geo.box(x - p.wall_t / 2, x + p.wall_t / 2, p.wall_t - O, d,
                                   p.floor_t - O, h - p.hanger_top_t + O))
        for y in p.rod_ys:
            ob = geo.cut(ob, geo.teardrop_x(p.rod_d, x - p.wall_t / 2 - O, x + p.wall_t / 2 + O,
                                            y, p.rod_z_hanger))

    # Front lip: 45 degree ramp on the floor top, from z floor_t at y depth - floor_lip_h to
    # z floor_t + floor_lip_h at the front face. The section continues below the floor top so the
    # union shares no horizontal face with the floor.
    lip = p.floor_lip_h
    ob = geo.union(ob, geo.prism_x([(d - lip - O, p.floor_t - O), (d, p.floor_t - O), (d, p.floor_t + lip)],
                                   p.wall_t - O, w - p.wall_t + O))

    for i in range(p.bays_per_module):
        cx = (i + 0.5) * p.bay_pitch
        ob = geo.cut(ob, geo.prism(_slot_outline(p, cx), -O, p.floor_t + lip + O))

    for x, y in p.tier_joint_holes:
        ob = geo.cut(ob, geo.cyl_z(p.joint_d, x, y, h - p.hanger_top_t - O, h + O))
    return ob


def make_fit_test_slice(p: Params):
    """Front fit_slice_depth of the left hanger bay at full tier height: one slot, the floor strips with the lip,
    the end wall, half the divider and the top wall. The top wall joins the two floor strips, so the slice is one
    piece and holds them at the slot width."""
    return geo.intersect(make_hanger(p),
                         geo.box(-O, p.bay_pitch, p.depth - p.fit_slice_depth, p.depth + O, -O, p.hanger_h + O))


def make_shelf(p: Params):
    """Open cubby tier in tier-local coordinates (z 0 at the shelf floor underside).

    Ribs run front to back under the top wall. In print orientation (back wall down) they grow
    straight up from the back wall, so they need no chamfer. The rod holes are cut through each rib
    so the rods clear them.
    """
    h, w, d = p.shelf_h, p.module_w, p.depth
    ob = _frame(p, h, p.shelf_top_t, p.shelf_floor_t, p.shelf_rod_z_local, z0=p.hanger_h)

    # Horizontal slots through the back wall.
    for z in p.wall_slot_zs_local:
        for x in p.wall_slot_xs:
            ob = geo.cut(ob, geo.box(x - p.wall_slot_l / 2, x + p.wall_slot_l / 2, -O, p.wall_t + O,
                                     z - p.wall_slot_w / 2, z + p.wall_slot_w / 2))

    top = h - p.shelf_top_t
    for x in p.shelf_rib_xs:
        rib = geo.box(x - p.shelf_rib_w / 2, x + p.shelf_rib_w / 2, p.wall_t - O, d,
                      top - p.shelf_rib_h, top + O)
        for y in p.rod_ys:
            rib = geo.cut(rib, geo.teardrop_x(p.rod_d, x - p.shelf_rib_w / 2 - O, x + p.shelf_rib_w / 2 + O,
                                              y, p.shelf_rod_z_local))
        ob = geo.union(ob, rib)

    for x, y in p.tier_joint_holes:
        ob = geo.cut(ob, geo.cyl_z(p.joint_d, x, y, -O, p.shelf_floor_t + O))
    return ob


def _intervals(length, w, centres):
    """Gaps between ribs of width w at the given centres plus the two perimeter ribs, as (lo, hi) pairs."""
    edges = [(0.0, w)] + [(c - w / 2, c + w / 2) for c in sorted(centres)] + [(length - w, length)]
    return [(a[1], b[0]) for a, b in zip(edges, edges[1:])]


def make_side(p: Params):
    """End panel in the YZ plane: inner face at x = 0, outer face at x = side_t, y 0..depth, z 0..side_h.

    A side_plate_t plate carries a perimeter rib, cross ribs and full-thickness bosses on the outer face.
    Everything is symmetric about Y = depth / 2, so one part serves both ends. Ribs are removed from a
    side_washer_clear_r circle around each rod hole and from the charger square. Rod, joint and insert
    holes are round and vertical in print (the panel prints flat, inner face down).
    """
    d, h, t, pt, w = p.depth, p.side_h, p.side_t, p.side_plate_t, p.side_rib_w
    ob = geo.box(0, t, 0, d, 0, h)

    # Pockets between ribs, cut from the plate surface to the outer face.
    for y0, y1 in _intervals(d, w, p.side_rib_ys):
        for z0, z1 in _intervals(h, w, p.side_rib_zs):
            ob = geo.cut(ob, geo.box(pt, t + O, y0, y1, z0, z1))

    # Fender washer seats.
    for y in p.rod_ys:
        for z in (p.rod_z_hanger, p.rod_z_shelf):
            ob = geo.cut(ob, geo.cyl_x(2 * p.side_washer_clear_r, pt, t + O, y, z))

    for y, z in p.side_insert_pts:
        ob = geo.union(ob, geo.cyl_x(p.side_boss_d, pt - O, t, y, z))

    for y in p.rod_ys:
        for z in (p.rod_z_hanger, p.rod_z_shelf):
            ob = geo.cut(ob, geo.cyl_x(p.rod_d, -O, t + O, y, z))
    for y, z in p.panel_joint_holes:
        ob = geo.cut(ob, geo.cyl_x(p.joint_d, -O, t + O, y, z))
    for y, z in p.side_insert_pts:
        ob = geo.cut(ob, geo.cyl_x(p.side_insert_d, t - p.side_insert_depth, t + O, y, z))

    # Key sockets on the inner face, which is on the bed in print: a 45 degree flat-topped cone, so the
    # ceiling is a short flat bridge and the wall is within the overhang limit. The mouth has fit_clearance
    # around the key cone base; the socket is side_socket_extra deeper than the cone.
    mouth = p.key_cone_d + 2 * p.fit_clearance
    depth = p.side_socket_depth
    for y, z in p.key_cones:
        ob = geo.cut(ob, geo.frustum_x(mouth + 2 * O, mouth - 2 * depth, -O, depth, y, z))
    return ob


def make_charger_plate(p: Params):
    """Charger mounting plate: x = 0 at the boss feet, slotted face at x = charger_boss_h + charger_t.

    Four bosses stand the plate off the side panel on the insert pattern, each with an M4 clearance hole
    through boss and plate and a socket head counterbore from the face. Tracks along Y hold M4 square nuts:
    a neck open to the face over a wider channel, open at the low-y plate edge and closed short of the
    high-y edge. y and z are in the side panel frame.
    """
    cy, cz = p.charger_center
    half = p.charger_size / 2
    y0, y1 = cy - half, cy + half
    face = p.charger_face_x
    ob = geo.box(p.charger_boss_h, face, y0, y1, cz - half, cz + half)
    for y, z in p.side_insert_pts:
        ob = geo.union(ob, geo.cyl_x(p.charger_boss_d, 0, p.charger_boss_h + p.charger_t / 2, y, z))
    for y, z in p.side_insert_pts:
        ob = geo.cut(ob, geo.cyl_x(p.charger_hole_d, -O, face + O, y, z))
        ob = geo.cut(ob, geo.cyl_x(p.charger_cbore_d, face - p.charger_cbore_depth, face + O, y, z))
    roof = face - p.tslot_neck_depth
    for z in p.tslot_zs:
        track_y1 = y1 - p.tslot_end_margin
        ob = geo.cut(ob, geo.box(roof - p.tslot_channel_h, roof, y0 - O, track_y1,
                                 z - p.tslot_channel_w / 2, z + p.tslot_channel_w / 2))
        ob = geo.cut(ob, geo.box(roof - p.tslot_channel_h / 2, face + O, y0 - O, track_y1,
                                 z - p.tslot_neck_w / 2, z + p.tslot_neck_w / 2))
    return ob
