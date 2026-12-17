"""The four printed parts, in assembled position, plus dummies for the purchased hardware."""
import math

from mathutils import Vector

from . import geo
from .params import Params

RIB_T = 1.6
RIB_H = 6.0
POST_D = 8.0
POST_H = 20.0
POST_XY = ((-45.0, 25.0), (45.0, 25.0))
PANEL_W = 30.0
PANEL_Z = (6.0, 21.0)
DISH_D = 20.0
DISH_DEPTH = 1.2
CLIP_ANGLES = (90.0, 210.0, 330.0)
FOOT_D = 10.5
FOOT_DEPTH = 0.8
FOOT_R = 55.0
PLUG_WALL = 2.0
PLUG_H = 6.0
CORNER_R = 8.0


def _named(ob, name):
    ob.name = name
    ob.data.name = name
    return ob


def make_stem(p: Params):
    return _named(geo.tube(p.stem_od, p.stem_id, p.stem_z0, p.stem_z1), "stem")


def make_plate(p: Params):
    sx, sy = p.switch_center
    ring_od = 2 * p.inner_r - 2 * p.fit_clearance
    ring = geo.difference(
        geo.tube(ring_od, ring_od - 4.0, -0.5, p.plate_ring_h),
        geo.box(-3, 3, 0, p.base_d, -1, p.plate_ring_h + 1))          # gap for the cable, rear
    pad = geo.box(sx - 20, sx + 20, sy - 6, sy + 6, -0.5, p.pad_top)
    plate = geo.union(geo.cyl(p.base_d, -p.plate_t, 0), ring, pad)
    feet = []
    for deg in (45, 135, 225, 315):
        a = math.radians(deg)
        feet.append(geo.cyl(FOOT_D, -p.plate_t - 1, -p.plate_t + FOOT_DEPTH,
                            x=FOOT_R * math.cos(a), y=FOOT_R * math.sin(a)))
    return _named(geo.difference(plate, *feet), "bottom_plate")


def _clip(p: Params, deg: float):
    """Wedge tab that holds the puck down. Lead-in faces the deck, flat face is the catch."""
    r_bore = p.pocket_d / 2
    tip = r_bore - p.clip_protrusion
    z_under = p.puck_z0 + p.puck_h + 0.2
    profile = ((r_bore + 0.5, p.deck_top), (r_bore, p.deck_top), (tip, z_under + 0.3),
               (tip, z_under), (r_bore + 0.5, z_under))
    a = math.radians(deg)
    pts = []
    for t in (-p.clip_w / 2, p.clip_w / 2):
        for r, z in profile:
            pts.append(Vector((r * math.cos(a) - t * math.sin(a), r * math.sin(a) + t * math.cos(a), z)))
    return geo.hull(pts)


def make_base(p: Params):
    p.validate()
    R = p.base_d / 2
    sx, sy = p.switch_center
    bx, by = p.button_center
    du, dt = p.deck_under, p.deck_top

    shell = geo.difference(geo.cyl(p.base_d, 0, dt), geo.cyl(2 * p.inner_r, -1, du))
    hub = geo.cyl(p.hub_od, p.hub_z0, dt)

    hl, hw = p.pocket_l / 2, p.pocket_w / 2
    ribs = geo.difference(
        geo.box(sx - hl - RIB_T, sx + hl + RIB_T, sy - hw - RIB_T, sy + hw + RIB_T, du - RIB_H, du + 0.5),
        geo.box(sx - hl, sx + hl, sy - hw, sy + hw, du - RIB_H - 1, du + 1),
        geo.box(sx - hl - RIB_T - 1, sx + hl + RIB_T + 1, sy - p.cable_d / 2, sy + p.cable_d / 2,
                du - RIB_H - 1, du + 1))                                # cable slots, both short ends

    posts = [geo.cyl(POST_D, du - POST_H, du + 0.5, x=x, y=y) for x, y in POST_XY]

    facet_y = -math.sqrt(R * R - (PANEL_W / 2) ** 2)
    backing = geo.intersect(
        geo.box(-PANEL_W / 2 - 2, PANEL_W / 2 + 2, facet_y, facet_y + p.wall + 1.43, 4.0, du + 0.5),
        geo.cyl(p.base_d, 0, dt))

    body = geo.union(shell, hub, ribs, backing, *posts)

    dish_r = ((DISH_D / 2) ** 2 + DISH_DEPTH ** 2) / (2 * DISH_DEPTH)
    cutters = [
        geo.cyl(p.pocket_d, p.cone_z0 + p.cone_h, dt + 1),                           # puck bore
        geo.cyl(p.through_d, p.cone_z0, p.cone_z0 + p.cone_h, d_top=p.pocket_d),     # 45 degree ledge
        geo.cyl(p.through_d, p.hub_z0 - 1, p.cone_z0 + 0.1),                         # through bore
        geo.tube(p.groove_od, p.groove_id, dt - p.groove_depth, dt + 1),             # stem groove
        geo.cyl(p.button_d + 1.0, du - 1, dt + 1, x=bx, y=by),                       # button hole
        geo.sphere(dish_r, (bx, by, dt - DISH_DEPTH + dish_r)),                      # finger dish
        geo.box(-p.cable_d / 2, p.cable_d / 2, R - p.wall - 3, R + 2, -1, 10.0),     # rear cable notch
        geo.box(-PANEL_W / 2, PANEL_W / 2, -R - 2, facet_y, PANEL_Z[0], PANEL_Z[1]), # v2 panel facet
    ]
    body = geo.difference(body, *cutters)
    body = geo.union(body, *[_clip(p, deg) for deg in CLIP_ANGLES])
    return _named(body, "base")


def make_cradle(p: Params):
    z0, z1 = p.stem_z1, p.flare_z1
    top = p.saddle_top + p.lip_h
    lx, ly = p.cradle_len, p.cradle_total_w

    flare = geo.hull(geo.circle_points(p.stem_od, z0) + geo.rounded_rect_points(lx, ly, CORNER_R, z1))
    prism = geo.hull(geo.rounded_rect_points(lx, ly, CORNER_R, z1)
                     + geo.rounded_rect_points(lx, ly, CORNER_R, top + 5))
    saddle = geo.intersect(prism, geo.y_cyl(p.cradle_r + p.lip_h, -ly / 2 - 1, ly / 2 + 1, 0, p.saddle_axis_z))
    channel = geo.difference(
        geo.box(-lx / 2 - 1, lx / 2 + 1, -p.cradle_w / 2, p.cradle_w / 2, z1 + 1, top + 10),
        geo.y_cyl(p.cradle_r, -p.cradle_w / 2 - 1, p.cradle_w / 2 + 1, 0, p.saddle_axis_z))

    plug_od = p.stem_id - 2 * p.fit_clearance
    plug_id = plug_od - 2 * PLUG_WALL
    plug = geo.cyl(plug_od, z0 - PLUG_H, z0 + 1)
    void = geo.union(geo.cyl(plug_id, z0 - PLUG_H - 1, z0 + 0.01),
                     geo.cyl(plug_id, z0, z0 + plug_id / 2 - 0.2, d_top=0.4))   # 45 degree cone

    body = geo.union(flare, saddle, plug)
    return _named(geo.difference(body, channel, void), "cradle")


def make_puck_dummy(p: Params):
    return _named(geo.cyl(p.puck_d, p.puck_z0, p.puck_z0 + p.puck_h), "puck_dummy")


def make_switch_dummy(p: Params):
    sx, sy = p.switch_center
    return _named(geo.box(sx - p.switch_l / 2, sx + p.switch_l / 2, sy - p.switch_w / 2, sy + p.switch_w / 2,
                          p.deck_under - p.switch_t, p.deck_under), "switch_dummy")
