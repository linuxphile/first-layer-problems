"""Closed-form strength checks for the organizer. Units: mm, N, MPa."""


def _unit_load(p):
    """Total design load carried by one module width, both tiers: one tool per bay, one shelf cubby, the top
    shelf."""
    return p.bays_per_module * p.load_tool + p.load_cubby + p.load_top_shelf


def _pulloff_force(p):
    """Axial force at the back plane from the load acting depth / 2 out from the wall."""
    return _unit_load(p) * (p.depth / 2) / (p.unit_h - p.pulloff_lever_trim)


def floor_strip_stress(p):
    """Cantilever floor strip, half the tool load at its tip: 6FL / (b t^2)."""
    force = p.load_tool / 2
    return 6 * force * p.strip_overhang / (p.strip_eff_w * p.floor_t ** 2)


def top_shelf_stress(p):
    """Simply supported plate strip under uniform load; the ribs are excluded."""
    span = p.module_w - 2 * p.wall_t
    moment = p.load_top_shelf * span / 8
    return 6 * moment / (p.depth * p.shelf_top_t ** 2)


def top_shelf_deflection(p):
    """Midspan deflection (mm): 5 W L^3 / (384 E I) for the plate alone, I = b t^3 / 12.

    The ribs run along Y, perpendicular to the X span, so they are not counted as stiffeners; the
    back-wall support of the plate is also ignored. Both make the result conservative.
    """
    span = p.module_w - 2 * p.wall_t
    inertia = p.depth * p.shelf_top_t ** 3 / 12
    return 5 * p.load_top_shelf * span ** 3 / (384 * p.modulus_mpa * inertia)


def back_wall_pulloff_stress(p):
    """Pull-off force over the section that joins the shelf back wall to the rest of the shelf module: top wall,
    floor and both end walls. Only the shelf tier is screwed to the wall, and in print orientation this section
    is a layer interface. The ribs under the top wall are excluded."""
    area = p.module_w * (p.shelf_top_t + p.shelf_floor_t) + 2 * p.wall_t * p.shelf_h
    return _pulloff_force(p) / area


def rod_tension(p, modules):
    """Tension (N) in each of the two shelf-tier rods for `modules` modules."""
    return modules * _pulloff_force(p) / 2


def safety_factors(p):
    return {
        "floor_strip": p.yield_mpa / floor_strip_stress(p),
        "top_shelf": p.yield_mpa / top_shelf_stress(p),
        "back_wall": p.interlayer_mpa / back_wall_pulloff_stress(p),
    }
