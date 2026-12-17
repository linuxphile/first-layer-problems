"""CADCraft command scripts for the dimensioned 2D drawings, generated from Params.

Pure Python (no bpy, parts or geo). Each sheet is a list of CADCraft command-line script lines that
`cadcraft-cli run --metric --script-file` executes in order, one line per typed input.

Syntax verified against cadcraft-cli in the spike (units: millimetres, y up):
    -layer m NAME c COLOR NAME      make/select layer NAME with colour; the LAYER prompt stays open
    (blank line)                    ends the open prompt; required after -layer, line and text
    rectang X0,Y0 X1,Y1             rectangle (closed polyline)
    circle CX,CY d DIAMETER         circle by diameter
    line P0 P1 P2 ...               polyline of segments; ends at the following blank line
    text X,Y HEIGHT 0 STRING        left-justified single-line text; ends at a blank line
    dimscale N                      scales dimension text and arrows (default text height 2.5)
    dimlinear P1 P2 AT              horizontal or vertical (chosen from AT) linear dimension
    dimdiameter PICK TEXTPT         diameter dimension; PICK is a point on the circle
Dimension text is measured from the points given, so p2 - p1 is the value shown.

Views use these mappings: front/back elevations (X, Z); end view of the +X face (Y, Z); underside
view with the front edge at the bottom (X, depth - Y); section at x = bay centre (Y, Z).
"""
import math

from organizer.params import Params

GEO, DIM, HID, TOOL, NOTE = "GEO", "DIM", "HID", "TOOL", "NOTE"
LAYERS = {GEO: "white", DIM: "green", HID: "cyan", TOOL: "magenta", NOTE: "yellow"}


def f(v):
    s = f"{round(float(v), 3):.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def pt(x, y):
    return f"{f(x)},{f(y)}"


class Sheet:
    def __init__(self, name, scale=1.5):
        self.lines = []
        self.layer = None
        self.scale = scale
        self.lines.append("dimscale %s" % f(scale))
        for n, c in LAYERS.items():
            self.use(n)
        self.use(GEO)

    def use(self, layer):
        if layer != self.layer:
            self.lines += [f"-layer m {layer} c {LAYERS[layer]} {layer}", ""]
            self.layer = layer

    def title(self, name, x=0, y=0):
        self.use(NOTE)
        self.text(x, y, 7, f"SHEET {name}   units: mm")
        self.use(GEO)

    # primitives
    def rect(self, x0, y0, x1, y1):
        self.lines.append(f"rectang {pt(x0, y0)} {pt(x1, y1)}")

    def circle(self, x, y, d):
        self.lines.append(f"circle {pt(x, y)} d {f(d)}")

    def line(self, *pts):
        self.lines += ["line " + " ".join(pt(*q) for q in pts), ""]

    def text(self, x, y, h, s):
        self.lines += [f"text {pt(x, y)} {f(h)} 0 {s}", ""]

    def note(self, x, y, s, h=4):
        keep = self.layer
        self.use(NOTE)
        self.text(x, y, h, s)
        self.use(keep)

    # dimensions
    def _dim(self, cmd):
        keep = self.layer
        self.use(DIM)
        self.lines.append(cmd)
        self.use(keep)

    def hdim(self, x0, x1, y, ydim, xt=None):
        """Horizontal dimension between x0 and x1, extension lines starting at height y."""
        xt = (x0 + x1) / 2 if xt is None else xt
        self._dim(f"dimlinear {pt(x0, y)} {pt(x1, y)} {pt(xt, ydim)}")

    def vdim(self, y0, y1, x, xdim, yt=None):
        yt = (y0 + y1) / 2 if yt is None else yt
        self._dim(f"dimlinear {pt(x, y0)} {pt(x, y1)} {pt(xdim, yt)}")

    def ddim(self, cx, cy, d, ang, tx, ty):
        """Diameter dimension of the circle at (cx, cy); the pick point lies at angle ang (degrees)."""
        a = math.radians(ang)
        self._dim(f"dimdiameter {pt(cx + d / 2 * math.cos(a), cy + d / 2 * math.sin(a))} {pt(tx, ty)}")

    def done(self):
        return self.lines


def _slot_pts(p, cx, flip_h=None):
    """Slot outline points (x, y): open end at y = 0 (front, underside view), semicircle at the top."""
    r = p.slot_w / 2
    yc = p.slot_depth - r
    arc = [(cx + r * math.cos(math.pi * i / 12), yc + r * math.sin(math.pi * i / 12)) for i in range(13)]
    return [(cx + r, 0)] + arc + [(cx - r, 0)]


def _holes_end_view(s, p, ox, oy, h, z0, rod_z):
    """End view (Y, Z) of the +X wall of a tier with rod, joint and key cone positions."""
    s.rect(ox, oy, ox + p.depth, oy + h)
    for y in p.rod_ys:
        s.circle(ox + y, oy + rod_z, p.rod_d)
    for y, z in p.panel_joint_holes:
        if z0 <= z < z0 + h:
            s.circle(ox + y, oy + z - z0, p.joint_d)
    for y, z in p.key_cones:
        if z0 <= z < z0 + h:
            s.circle(ox + y, oy + z - z0, p.key_cone_d)


def _end_view_label(p):
    return (f"END VIEW (+X face): rod holes d{f(p.rod_d)}, joint holes d{f(p.joint_d)}, "
            f"key cones d{f(p.key_cone_d)}")


def _end_view_dims(s, p, ox, oy, h, z0, rod_z, label):
    d = p.depth
    s.hdim(ox, ox + d, oy, oy - 30)
    s.vdim(oy, oy + h, ox, ox - 30)
    # rod holes
    y0, y1 = p.rod_ys
    s.hdim(ox + y0, ox + y1, oy + rod_z, oy + h + 20)
    s.vdim(oy, oy + rod_z, ox + d, ox + d + 25)
    s.ddim(ox + y1, oy + rod_z, p.rod_d, 45, ox + d + 20, oy + h + 15)
    for y, z in p.panel_joint_holes:
        if z0 <= z < z0 + h:
            s.hdim(ox, ox + y, oy + z - z0, oy + z - z0 + 14, ox + y / 2)
            s.vdim(oy, oy + z - z0, ox + d, ox + d + 50)
            s.ddim(ox + y, oy + z - z0, p.joint_d, 90, ox + y + 25, oy + z - z0 + 35)
            break
    cones = [(y, z - z0) for y, z in p.key_cones if z0 <= z < z0 + h]
    if cones:
        cy, cz = cones[0]
        s.hdim(ox, ox + cy, oy + cz, oy + cz - 12, ox + cy / 2 - 10)
        s.vdim(oy, oy + cz, ox, ox - 55)
    s.note(ox, oy + h + 30, label)


def _section_polys(s, p, ox, oy, x, which):
    """Section (Y, Z) of one tier through x; the polygon traces the cut material."""
    d, w = p.depth, p.wall_t
    if which == "hanger":
        h, ft, tt = p.hanger_h, p.floor_t, p.hanger_top_t
        sy0 = p.depth - p.slot_depth
        pts = [(0, 0), (sy0, 0), (sy0, ft), (w, ft), (w, h - tt), (d, h - tt), (d, h), (0, h)]
    else:
        h, ft, tt = p.shelf_h, p.shelf_floor_t, p.shelf_top_t
        rib = p.shelf_rib_h
        pts = [(0, 0), (d, 0), (d, ft), (w, ft), (w, h - tt - rib), (d, h - tt - rib), (d, h), (0, h)]
    q = [(ox + a, oy + b) for a, b in pts]
    s.line(*q, q[0])


def _hanger_views(s, p):
    w, d, h = p.module_w, p.depth, p.hanger_h
    # Underside view at the origin, front edge at the bottom.
    s.rect(0, 0, w, d)
    s.rect(p.wall_t, p.wall_t, w - p.wall_t, d)
    for i in range(1, p.bays_per_module):
        x = i * p.bay_pitch
        s.line((x - p.wall_t / 2, 0), (x - p.wall_t / 2, d - p.wall_t))
        s.line((x + p.wall_t / 2, 0), (x + p.wall_t / 2, d - p.wall_t))
    for i in range(p.bays_per_module):
        cx = (i + 0.5) * p.bay_pitch
        s.line(*[(x, y) for x, y in _slot_pts(p, cx)])
    s.use(HID)
    for x, y in p.tier_joint_holes:
        s.circle(x, d - y, p.joint_d)
    s.use(GEO)
    s.note(0, d + 80, "UNDERSIDE VIEW (floor, front edge at bottom). PRINT: back wall down")
    c0 = p.bay_pitch / 2
    s.hdim(c0 - p.slot_w / 2, c0 + p.slot_w / 2, 0, -15)
    s.hdim(c0, c0 + p.bay_pitch, 0, -40)
    s.hdim(0, w, 0, -65)
    s.vdim(0, d, 0, -25)
    s.vdim(0, p.slot_depth, w, w + 20)
    s.hdim(0, p.tier_joint_holes[0][0], d - p.tier_joint_holes[0][1], d + 12, 0 + 12)
    s.vdim(d - p.tier_joint_holes[0][1], d, w, w + 45)
    s.ddim(p.tier_joint_holes[1][0], d - p.tier_joint_holes[1][1], p.joint_d, 45, 165, 150)
    s.note(0, d + 65, f"Floor strips: {f(c0 - p.slot_w / 2)} wide at end walls, "
                      f"{f(p.bay_pitch - p.slot_w)} under divider", 3.5)

    # End view of the +X face.
    ox = w + 130
    _holes_end_view(s, p, ox, 0, h, 0, p.rod_z_hanger)
    _end_view_dims(s, p, ox, 0, h, 0, p.rod_z_hanger, _end_view_label(p))
    s.note(ox, -80, f"Key cones d{f(p.key_cone_d)} x {f(p.key_cone_h)} high on +X face; sockets on -X face", 3.5)

    # Front view and section below.
    oy = -(h + 130)
    s.rect(0, oy, w, oy + h)
    s.rect(p.wall_t, oy + p.floor_t, w - p.wall_t, oy + h - p.hanger_top_t)
    for i in range(1, p.bays_per_module):
        x = i * p.bay_pitch
        s.rect(x - p.wall_t / 2, oy + p.floor_t, x + p.wall_t / 2, oy + h - p.hanger_top_t)
    s.vdim(oy, oy + h, 0, -30)
    s.vdim(oy, oy + p.floor_t, w, w + 25)
    s.vdim(oy + h - p.hanger_top_t, oy + h, w, w + 50)
    s.hdim(0, p.wall_t, oy, oy - 15, p.wall_t + 25)
    s.hdim(0, w, oy, oy - 40)
    s.note(0, oy + h + 15, "FRONT VIEW: clear height %s, divider %s thick" % (f(p.hanger_clear_h), f(p.wall_t)))
    sx = w + 130
    _section_polys(s, p, sx, oy, p.bay_pitch / 2, "hanger")
    for y in p.rod_ys:
        s.circle(sx + y, oy + p.rod_z_hanger, p.rod_d)
    s.vdim(oy, oy + h, sx, sx - 30)
    s.vdim(oy, oy + p.floor_t, sx + d - p.slot_depth - 20, sx + d - p.slot_depth - 45)
    s.vdim(oy + h - p.hanger_top_t, oy + h, sx + d, sx + d + 25)
    s.hdim(sx, sx + p.wall_t, oy + h, oy + h + 15, sx + p.wall_t + 25)
    s.hdim(sx + d - p.slot_depth, sx + d, oy, oy - 25)
    s.hdim(sx, sx + d, oy, oy - 50)
    s.note(sx, oy + h + 30, "SECTION through slot centre (x = %s)" % f(p.bay_pitch / 2))


def _shelf_views(s, p):
    w, d, h = p.module_w, p.depth, p.shelf_h
    z0 = p.hanger_h
    s.rect(0, 0, w, d)
    s.rect(p.wall_t, p.wall_t, w - p.wall_t, d)
    s.use(HID)
    for x, y in p.tier_joint_holes:
        s.circle(x, d - y, p.joint_d)
    s.use(GEO)
    s.note(0, d + 45, "UNDERSIDE VIEW (floor, front edge at bottom). PRINT: back wall down")
    s.hdim(0, w, 0, -20)
    s.vdim(0, d, 0, -25)
    s.hdim(0, p.tier_joint_holes[0][0], d - p.tier_joint_holes[0][1], d + 12, 12)
    s.vdim(d - p.tier_joint_holes[0][1], d, w, w + 25)
    s.ddim(p.tier_joint_holes[1][0], d - p.tier_joint_holes[1][1], p.joint_d, 45, 165, 150)

    ox = w + 130
    _holes_end_view(s, p, ox, 0, h, z0, p.shelf_rod_z_local)
    _end_view_dims(s, p, ox, 0, h, z0, p.shelf_rod_z_local, _end_view_label(p))

    # Back elevation with wall slots, below the plan.
    oy = -(h + 90)
    s.rect(0, oy, w, oy + h)
    xs = p.wall_slot_xs
    for z in p.wall_slot_zs_local:
        for x in xs:
            s.rect(x - p.wall_slot_l / 2, oy + z - p.wall_slot_w / 2, x + p.wall_slot_l / 2, oy + z + p.wall_slot_w / 2)
    zl = p.wall_slot_zs_local
    s.hdim(xs[0], xs[1], oy + zl[1], oy + zl[1] + 20)
    s.hdim(xs[0] - p.wall_slot_l / 2, xs[0] + p.wall_slot_l / 2, oy + zl[0] - p.wall_slot_w / 2, oy - 15, xs[0] + 25)
    s.vdim(oy, oy + zl[0], 0, -30)
    s.vdim(oy, oy + zl[1], 0, -55)
    s.vdim(oy + zl[0] - p.wall_slot_w / 2, oy + zl[0] + p.wall_slot_w / 2, w, w + 20)
    s.vdim(oy, oy + h, w, w + 45)
    s.hdim(0, w, oy, oy - 40)
    s.note(0, oy + h + 12, "BACK VIEW: wall slots %s x %s, pitch %s" % (f(p.wall_slot_l), f(p.wall_slot_w), f(p.wall_slot_pitch)))

    # Front view with the ribs.
    fy = oy - h - 110
    s.rect(0, fy, w, fy + h)
    s.rect(p.wall_t, fy + p.shelf_floor_t, w - p.wall_t, fy + h - p.shelf_top_t)
    for x in p.shelf_rib_xs:
        s.rect(x - p.shelf_rib_w / 2, fy + h - p.shelf_top_t - p.shelf_rib_h, x + p.shelf_rib_w / 2, fy + h - p.shelf_top_t)
    s.vdim(fy, fy + h, 0, -30)
    s.vdim(fy, fy + p.shelf_floor_t, w, w + 25)
    s.vdim(fy + h - p.shelf_top_t, fy + h, w, w + 50)
    rx = p.shelf_rib_xs[0]
    s.hdim(rx - p.shelf_rib_w / 2, rx + p.shelf_rib_w / 2, fy + h, fy + h + 10, rx + 25)
    s.vdim(fy + h - p.shelf_top_t - p.shelf_rib_h, fy + h - p.shelf_top_t, rx + p.shelf_rib_w / 2, rx + 20)
    s.hdim(0, w, fy, fy - 40)
    s.note(0, fy + h + 28, "FRONT VIEW: %d ribs %s wide, %s high, front to back" % (p.shelf_rib_count, f(p.shelf_rib_w), f(p.shelf_rib_h)))

    sx = w + 130
    _section_polys(s, p, sx, fy, p.shelf_rib_xs[0], "shelf")
    for y in p.rod_ys:
        s.circle(sx + y, fy + p.shelf_rod_z_local, p.rod_d)
    s.vdim(fy, fy + h, sx, sx - 30)
    s.vdim(fy, fy + p.shelf_floor_t, sx + d, sx + d + 25)
    s.vdim(fy + h - p.shelf_top_t, fy + h, sx + d, sx + d + 50)
    s.hdim(sx, sx + p.wall_t, fy, fy - 15, sx + p.wall_t + 25)
    s.hdim(sx, sx + d, fy, fy - 40)
    s.note(sx, fy + h + 28, "SECTION through rib at x = %s (rib shown thickened under top)" % f(p.shelf_rib_xs[0]))


def front_elevation(p, modules):
    s = Sheet("front_elevation", 2)
    w = p.module_w * modules + 2 * p.side_t
    s.title("front_elevation", 0, p.side_h + 52)
    s.rect(0, 0, p.side_t, p.side_h)
    s.rect(w - p.side_t, 0, w, p.side_h)
    for i in range(modules):
        x0 = p.side_t + i * p.module_w
        x1 = x0 + p.module_w
        for z0, h, tt, ft in ((0, p.hanger_h, p.hanger_top_t, p.floor_t),
                              (p.hanger_h, p.shelf_h, p.shelf_top_t, p.shelf_floor_t)):
            s.rect(x0, z0, x1, z0 + h)
            s.rect(x0 + p.wall_t, z0 + ft, x1 - p.wall_t, z0 + h - tt)
        for j in range(1, p.bays_per_module):
            xd = x0 + j * p.bay_pitch
            s.rect(xd - p.wall_t / 2, p.floor_t, xd + p.wall_t / 2, p.hanger_h - p.hanger_top_t)
    s.use(HID)
    for z in (p.rod_z_hanger, p.rod_z_shelf):
        s.line((0, z), (w, z))
    s.use(GEO)
    s.hdim(0, w, 0, -30)
    for i in range(modules):
        x0 = p.side_t + i * p.module_w
        s.hdim(x0, x0 + p.module_w, 0, -60)
    s.hdim(0, p.side_t, 0, -90, p.side_t + 30)
    s.vdim(0, p.rod_z_hanger, 0, -30)
    s.vdim(0, p.rod_z_shelf, 0, -60)
    s.vdim(0, p.side_h, 0, -90)
    s.vdim(0, p.hanger_h, w, w + 30)
    s.vdim(p.hanger_h, p.unit_h, w, w + 30)
    s.vdim(0, p.unit_h, w, w + 65)
    s.note(0, p.side_h + 38, f"FRONT ELEVATION: {modules} modules, hanger tier below shelf tier, side panels at both ends", 5)
    s.note(0, p.side_h + 12, "Viewed from the front: +X = viewer's left. The drawing's left end is the +X end.", 4)
    s.note(0, p.side_h + 25, f"Key cones (d{f(p.key_cone_d)} x {f(p.key_cone_h)}) protrude {f(p.key_cone_h)} mm on the +X face of each "
                              "module and are not shown. Cyan lines: rod centres.", 4)
    return s.done()


def side_section(p, modules):
    s = Sheet("side_section", 1.5)
    d = p.depth
    s.title("side_section", 0, p.unit_h + 70)
    _section_polys(s, p, 0, 0, p.bay_pitch / 2, "hanger")
    _section_polys(s, p, 0, p.hanger_h, p.bay_pitch / 2, "shelf")
    for y in p.rod_ys:
        s.circle(y, p.rod_z_hanger, p.rod_d)
        s.circle(y, p.rod_z_shelf, p.rod_d)
    s.use(TOOL)
    for y0, y1, z0, z1 in p.tool_yz.values():
        s.rect(y0, z0, y1, z1)
    s.use(GEO)
    sy0 = d - p.slot_depth
    low = p.tool_yz["battery"][2]
    s.hdim(0, d, 0, low - 20)
    s.vdim(0, p.hanger_h, d, d + 30)
    s.vdim(p.hanger_h, p.unit_h, d, d + 30)
    s.vdim(0, p.floor_t, sy0 - 15, sy0 - 40)
    s.vdim(p.hanger_h - p.hanger_top_t, p.hanger_h, d, d + 60)
    s.vdim(p.hanger_h, p.hanger_h + p.shelf_floor_t, d, d + 85)
    s.vdim(p.unit_h - p.shelf_top_t, p.unit_h, d, d + 110)
    s.hdim(0, p.wall_t, p.unit_h, p.unit_h + 15, p.wall_t + 25)
    s.hdim(sy0, d, 0, -25)
    s.hdim(p.rod_y, d - p.rod_y, p.rod_z_shelf, p.unit_h + 40)
    s.vdim(0, p.rod_z_hanger, 0, -30)
    s.vdim(0, p.rod_z_shelf, 0, -55)
    s.ddim(d - p.rod_y, p.rod_z_shelf, p.rod_d, 45, d - 45, p.unit_h + 20)
    s.note(d + 110, 0, "SECTION through bay centre x = %s" % f(p.bay_pitch / 2), 4)
    s.note(d + 110, -15, "Magenta: stand-in tool (illustrative, not a part)", 4)
    s.note(d + 110, -30, f"Tool body {f(p.tool_body_l)} x {f(p.tool_body_w)} x {f(p.tool_body_h)}, neck {f(p.tool_neck_w)} wide x {f(p.tool_neck_l)}", 4)
    s.note(d + 110, -45, f"Battery {f(p.tool_batt_w)} x {f(p.tool_batt_l)} x {f(p.tool_batt_h)}, hangs {f(p.tool_batt_drop)} below floor", 4)
    return s.done()


def hanger_2bay(p, modules):
    s = Sheet("hanger_2bay", 1.5)
    s.title("hanger_2bay", 0, 300)
    _hanger_views(s, p)
    return s.done()


def shelf_2bay(p, modules):
    s = Sheet("shelf_2bay", 1.5)
    s.title("shelf_2bay", 0, 270)
    _shelf_views(s, p)
    return s.done()


def side_panel(p, modules):
    s = Sheet("side_panel", 1.5)
    d, h, t, pt_, rw = p.depth, p.side_h, p.side_t, p.side_plate_t, p.side_rib_w
    s.title("side_panel", 0, h + 45)
    s.rect(0, 0, d, h)
    # Rib pockets: gaps between the perimeter rib, cross ribs and the next rib.
    def gaps(length, centres):
        e = [(0, rw)] + [(c - rw / 2, c + rw / 2) for c in sorted(centres)] + [(length - rw, length)]
        return [(a[1], b[0]) for a, b in zip(e, e[1:])]
    for y0, y1 in gaps(d, p.side_rib_ys):
        for z0, z1 in gaps(h, p.side_rib_zs):
            s.rect(y0, z0, y1, z1)
    s.use(HID)
    for y in p.rod_ys:
        for z in (p.rod_z_hanger, p.rod_z_shelf):
            s.circle(y, z, 2 * p.side_washer_clear_r)
    s.use(GEO)
    for y in p.rod_ys:
        for z in (p.rod_z_hanger, p.rod_z_shelf):
            s.circle(y, z, p.rod_d)
    for y, z in p.panel_joint_holes:
        s.circle(y, z, p.joint_d)
    for y, z in p.side_insert_pts:
        s.circle(y, z, p.side_boss_d)
        s.circle(y, z, p.side_insert_d)
    s.use(HID)
    for y, z in p.key_cones:
        s.circle(y, z, p.key_cone_d + 2 * p.fit_clearance)
    s.use(GEO)
    # Dimensions.
    s.hdim(0, d, 0, -30)
    s.vdim(0, h, 0, -30)
    y0, y1 = p.rod_ys
    s.hdim(0, y0, p.rod_z_hanger, -15, 10)
    s.hdim(y0, y1, p.rod_z_hanger, -50, d / 2)
    s.vdim(0, p.rod_z_hanger, d, d + 25)
    s.vdim(0, p.rod_z_shelf, d, d + 50)
    s.ddim(y1, p.rod_z_hanger, p.rod_d, 180, 115, p.rod_z_hanger + 15)
    jy, jz0 = p.panel_joint_holes[0]
    s.vdim(0, jz0, d, d + 75)
    s.vdim(0, p.panel_joint_holes[1][1], d, d + 100)
    s.ddim(jy, jz0, p.joint_d, 270, jy + 20, jz0 - 22)
    s.ddim(p.side_insert_pts[3][0], p.side_insert_pts[3][1], p.side_insert_d, 90, 120, 190)
    s.hdim(p.side_insert_pts[0][0], p.side_insert_pts[1][0], p.side_insert_pts[0][1], p.side_insert_pts[0][1] - 18)
    s.vdim(p.side_insert_pts[0][1], p.side_insert_pts[2][1], p.side_insert_pts[0][0], p.side_insert_pts[0][0] - 20)
    s.ddim(p.side_insert_pts[0][0], p.side_insert_pts[0][1], p.side_boss_d, 225, 10, 60)
    iy0, iz0 = p.side_insert_pts[0]
    s.hdim(0, iy0, iz0, iz0 - 22, iy0 / 2)
    s.vdim(0, iz0, iy0, iy0 + 14)
    s.note(0, h + 30, "OUTER FACE (inner face down in print). Pockets between ribs; hidden lines: washer seats d%s and key socket mouths d%s" % (
        f(2 * p.side_washer_clear_r), f(p.key_cone_d + 2 * p.fit_clearance)), 3.5)
    s.note(0, h + 20, "Ribs %s wide, cross ribs at y=%s and z=%s. Insert holes d%s x %s deep, in d%s bosses" % (
        f(rw), "/".join(map(f, p.side_rib_ys)), "/".join(map(f, p.side_rib_zs)),
        f(p.side_insert_d), f(p.side_insert_depth), f(p.side_boss_d)), 3.5)
    # Edge view of the thickness.
    ox = d + 200
    s.rect(ox, 0, ox + t, h)
    s.line((ox + pt_, 0), (ox + pt_, h))
    s.hdim(ox, ox + t, 0, -30, ox + t + 20)
    s.hdim(ox, ox + pt_, h, h + 20, ox + pt_ + 25)
    s.vdim(0, h, ox + t, ox + t + 25)
    s.note(ox, h + 30, "EDGE VIEW: plate %s, ribs and bosses to %s" % (f(pt_), f(t)), 3.5)
    return s.done()


def charger_plate(p, modules):
    s = Sheet("charger_plate", 1.5)
    cy, cz = p.charger_center
    half = p.charger_size / 2
    y0, y1, z0, z1 = cy - half, cy + half, cz - half, cz + half
    s.title("charger_plate", y0, z1 + 67)
    s.rect(y0, z0, y1, z1)
    ty1 = y1 - p.tslot_end_margin
    for z in p.tslot_zs:
        s.rect(y0, z - p.tslot_channel_w / 2, ty1, z + p.tslot_channel_w / 2)
        s.rect(y0, z - p.tslot_neck_w / 2, ty1, z + p.tslot_neck_w / 2)
    for y, z in p.side_insert_pts:
        s.circle(y, z, p.charger_boss_d)
        s.circle(y, z, p.charger_hole_d)
        s.circle(y, z, p.charger_cbore_d)
    s.hdim(y0, y1, z0, z0 - 25)
    s.vdim(z0, z1, y0, y0 - 25)
    iy = [q[0] for q in p.side_insert_pts[:2]]
    iz = [q[1] for q in p.side_insert_pts[::2]]
    s.hdim(iy[0], iy[1], iz[1], z1 + 18)
    s.vdim(iz[0], iz[1], y1, y1 + 25)
    zs = p.tslot_zs
    s.vdim(zs[0], zs[1], y1, y1 + 50)
    s.vdim(zs[1], zs[2], y1, y1 + 50)
    s.hdim(ty1, y1, zs[0], z0 - 50, ty1 + 4)
    s.ddim(iy[0], iz[0], p.charger_boss_d, 225, y0 - 30, z0 - 5)
    s.ddim(iy[1], iz[0], p.charger_hole_d, 315, y1 - 20, z0 - 10)
    s.ddim(iy[1], iz[1], p.charger_cbore_d, 45, y1 - 5, z1 + 12)
    s.vdim(zs[2] - p.tslot_channel_w / 2, zs[2] + p.tslot_channel_w / 2, y0 + 10, y0 + 30)
    s.vdim(zs[2] - p.tslot_neck_w / 2, zs[2] + p.tslot_neck_w / 2, y0 + 20, y0 + 40)
    s.note(y0, z1 + 50, "FACE VIEW (slotted face; print face down, bosses up)", 4)
    s.note(y0, z1 + 40, f"T-slot tracks along Y: neck {f(p.tslot_neck_w)}, channel {f(p.tslot_channel_w)} x {f(p.tslot_channel_h)}", 3)
    s.note(y0, z1 + 34, f"open at low-y edge, closed {f(p.tslot_end_margin)} short of high-y edge", 3)
    # Edge view: profile along X at the right.
    ox = y1 + 130
    face = p.charger_face_x
    s.rect(ox + p.charger_boss_h, z0, ox + face, z1)
    for y, z in p.side_insert_pts[::2]:
        s.rect(ox, z - p.charger_boss_d / 2, ox + p.charger_boss_h, z + p.charger_boss_d / 2)
    roof = face - p.tslot_neck_depth
    for z in zs:
        s.rect(ox + roof - p.tslot_channel_h, z - p.tslot_channel_w / 2, ox + roof, z + p.tslot_channel_w / 2)
        s.rect(ox + roof - p.tslot_channel_h / 2, z - p.tslot_neck_w / 2, ox + face, z + p.tslot_neck_w / 2)
    s.hdim(ox, ox + p.charger_boss_h, z0, z0 - 25)
    s.hdim(ox + p.charger_boss_h, ox + face, z0, z0 - 25, ox + face + 25)
    s.hdim(ox, ox + face, z0, z0 - 50, ox + face / 2)
    s.vdim(iz[0] - p.charger_boss_d / 2, iz[0] + p.charger_boss_d / 2, ox, ox - 25)
    s.vdim(z0, z1, ox + face, ox + face + 25)
    s.note(ox, z1 + 50, "EDGE VIEW from low-y edge", 4)
    s.note(ox, z1 + 40, f"Track skin over channel {f(p.tslot_neck_depth)}", 3)
    return s.done()


def sheets(p: Params, modules=2):
    """Sheet name -> list of CADCraft script lines."""
    return {
        "front_elevation": front_elevation(p, modules),
        "side_section": side_section(p, modules),
        "hanger_2bay": hanger_2bay(p, modules),
        "shelf_2bay": shelf_2bay(p, modules),
        "side_panel": side_panel(p, modules),
        "charger_plate": charger_plate(p, modules),
    }
