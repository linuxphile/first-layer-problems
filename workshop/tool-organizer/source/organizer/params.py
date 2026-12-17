"""Parameters for the modular cordless tool organizer. Units: millimeters, newtons, megapascals.

Assembled frame: X = width, Y = depth (0 at the wall), Z = up (0 at the underside of the hanger floor).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    # Module layout
    bay_pitch: int = 100
    bays_per_module: int = 2
    depth: int = 200
    wall_t: int = 5

    # Hanger tier
    slot_w: int = 40
    slot_depth: int = 110
    floor_t: int = 6
    floor_lip_h: int = 3
    hanger_h: int = 105
    hanger_top_t: int = 4
    min_strip_overhang: float = 20.0

    # Fit-test slice: front of one hanger bay, full tier height
    fit_slice_depth: float = 20

    # Shelf tier
    shelf_h: int = 130
    shelf_floor_t: int = 4
    shelf_top_t: int = 6
    shelf_rib_h: int = 8
    shelf_rib_w: int = 3
    shelf_rib_count: int = 3

    # Side panel
    side_t: int = 8
    side_h: int = 248
    side_plate_t: float = 5  # plate thickness; ribs and bosses stand side_t - side_plate_t above it
    side_rib_w: float = 3
    side_rib_ys: tuple = (34, 166)  # cross rib centres running along Z
    side_rib_zs: tuple = (32, 200)  # cross rib centres running along Y
    side_washer_clear_r: float = 18  # rib-free radius around each rod hole for a fender washer
    side_boss_d: float = 14  # full-thickness boss around each charger insert hole
    side_insert_d: float = 5.6  # M4 heat-set insert hole
    side_insert_depth: float = 6  # blind, from the outer face

    # Rods and joints
    rod_d: float = 9.0  # clearance hole: 0.53 mm radial clearance on a 5/16 in rod
    rod_y: int = 20
    rod_z_hanger: int = 90
    rod_z_shelf: int = 220
    joint_d: float = 5.5
    panel_joint_holes: tuple = ((100, 50), (100, 170))  # (y, z)
    tier_joint_holes: tuple = ((50, 100), (150, 100))  # (x, y)
    key_cone_d: float = 10
    key_cone_h: float = 2
    key_cones: tuple = ((60, 20), (140, 20), (60, 125), (140, 125))  # (y, z)
    fit_clearance: float = 0.2
    side_socket_extra: float = 0.8  # side panel key sockets are this much deeper than the cone height

    # Wall slots (shelf tier only)
    wall_slot_w: float = 5.5
    wall_slot_l: float = 15
    wall_slot_pitch: float = 25
    wall_slot_zs: tuple = (125, 200)

    # Charger plate
    charger_size: int = 120
    charger_t: int = 10
    charger_boss_h: int = 15
    charger_boss_d: int = 14
    charger_pattern: int = 100  # square bolt pattern
    charger_center: tuple = (100, 125)  # (y, z)
    charger_hole_d: float = 4.5  # M4 clearance through boss and plate
    charger_cbore_d: float = 8  # M4 socket head counterbore, cut from the slotted face
    charger_cbore_depth: float = 4.5

    # T-slot tracks
    tslot_count: int = 3
    tslot_pitch: float = 30
    tslot_neck_w: float = 4.4
    tslot_channel_w: float = 7.4
    tslot_channel_h: float = 2.8
    tslot_neck_depth: float = 2.0  # face skin over the channel
    tslot_end_margin: float = 8  # closed end of each track, short of the plate edge at high y

    # Print volume and printability (print orientation, no supports)
    max_xy: int = 250
    max_z: int = 250
    max_overhang_deg: float = 45  # steepest downward-facing surface, measured from vertical
    max_bridge: float = 10  # widest flat bridge
    max_round_hole_d: float = 6  # largest horizontal round hole printed without a teardrop

    # Stand-in tool: body (length along Y, width along X, height along Z), handle neck, battery
    tool_body_l: float = 185
    tool_body_w: float = 65
    tool_body_h: float = 75
    tool_neck_w: float = 38
    tool_neck_l: float = 50
    tool_neck_offset: float = 20  # from the body rear to the neck start
    tool_batt_w: float = 90
    tool_batt_l: float = 130
    tool_batt_h: float = 60
    tool_batt_drop: float = 120  # below the floor underside
    min_tool_bearing: float = 10  # body overlap on each floor strip

    # Tie rod stand-ins (5/16 in rod) for the assembly checks
    rod_dummy_d: float = 7.94
    rod_dummy_overhang: float = 15  # past the outer face of each side panel

    # Design loads (N)
    load_tool: float = 22.2  # per bay
    load_cubby: float = 66.7  # per module (one shelf cubby per module)
    load_top_shelf: float = 44.5  # per module

    # Required safety factors: within layers (against yield) and across layers (against interlayer strength)
    min_sf_layer: float = 5
    min_sf_interlayer: float = 10

    # Material (PETG, MPa)
    yield_mpa: float = 45
    interlayer_mpa: float = 20
    modulus_mpa: float = 2000

    # Load model constants
    strip_eff_w: float = 50  # effective width of a floor strip in bending
    pulloff_lever_trim: float = 35  # subtracted from unit_h to get the pull-off lever arm

    @property
    def module_w(self):
        return self.bay_pitch * self.bays_per_module

    @property
    def strip_overhang(self):
        """Floor strip projection past the divider face on each side."""
        return (self.bay_pitch - self.slot_w - self.wall_t) / 2

    @property
    def shelf_rod_z_local(self):
        """Shelf rod height above the shelf floor underside."""
        return self.rod_z_shelf - self.hanger_h

    @property
    def wall_slot_zs_local(self):
        """Wall slot centre heights above the shelf floor underside."""
        return tuple(z - self.hanger_h for z in self.wall_slot_zs)

    @property
    def wall_slot_xs(self):
        """Wall slot centres along X: half a pitch in from each end wall, at the slot pitch."""
        n = int((self.module_w - self.wall_slot_pitch) // self.wall_slot_pitch) + 1
        return tuple(self.wall_slot_pitch / 2 + k * self.wall_slot_pitch for k in range(n))

    @property
    def shelf_rib_xs(self):
        """Rib centres along X, evenly spaced across the module width."""
        n = self.shelf_rib_count
        return tuple((i + 1) * self.module_w / (n + 1) for i in range(n))

    @property
    def side_insert_pts(self):
        """Charger insert positions (y, z): the corners of the square bolt pattern about charger_center."""
        cy, cz = self.charger_center
        h = self.charger_pattern / 2
        return tuple((cy + sy * h, cz + sz * h) for sz in (-1, 1) for sy in (-1, 1))

    @property
    def charger_face_x(self):
        """Slotted face of the charger plate; x = 0 is the boss feet."""
        return self.charger_boss_h + self.charger_t

    @property
    def tslot_zs(self):
        """Track centre heights (z), centred on charger_center."""
        n = self.tslot_count
        return tuple(self.charger_center[1] + (i - (n - 1) / 2) * self.tslot_pitch for i in range(n))

    @property
    def hanger_clear_h(self):
        return self.hanger_h - self.floor_t - self.hanger_top_t

    @property
    def unit_h(self):
        return self.hanger_h + self.shelf_h

    @property
    def rod_ys(self):
        return (self.rod_y, self.depth - self.rod_y)

    @property
    def installed_rods(self):
        """(y, z) of the tie rods fitted at assembly. Every part carries holes at all four rod positions, but the
        hanger tier's front rod is left out: it would cross each bay opening just above the tool."""
        back, front = self.rod_ys
        return ((back, self.rod_z_hanger), (back, self.rod_z_shelf), (front, self.rod_z_shelf))

    @property
    def side_socket_depth(self):
        """Depth of the key sockets in the side panel inner face."""
        return self.key_cone_h + self.side_socket_extra

    @property
    def tool_yz(self):
        """Stand-in tool boxes in the assembled frame, (y0, y1, z0, z1) for "body", "neck" and "battery".

        The body rests on the floor top, chuck toward the wall, its rear at depth - floor_lip_h; the neck starts
        tool_neck_offset in front of the body rear and runs from the battery top to the floor top; the battery
        hangs tool_batt_drop below the floor underside with its rear in line with the body rear.
        """
        rear = self.depth - self.floor_lip_h
        neck_y1 = rear - self.tool_neck_offset
        batt_top = -self.tool_batt_drop
        return {
            "body": (rear - self.tool_body_l, rear, self.floor_t, self.floor_t + self.tool_body_h),
            "neck": (neck_y1 - self.tool_neck_l, neck_y1, batt_top, self.floor_t),
            "battery": (rear - self.tool_batt_l, rear, batt_top - self.tool_batt_h, batt_top),
        }

    @property
    def bay_clear_w(self):
        """Clear width between walls in one bay."""
        n = self.bays_per_module
        return (self.module_w - (n + 1) * self.wall_t) / n

    def validate(self):
        if self.module_w > self.max_xy - 2 * self.key_cone_h:
            raise ValueError(
                f"hanger module width {self.module_w} mm (with key cones) exceeds print volume {self.max_xy} mm; "
                "300 mm three-bay modules do not fit"
            )
        if self.depth > self.max_xy or self.side_h > self.max_xy:
            raise ValueError(f"depth {self.depth} / side_h {self.side_h} exceeds print volume {self.max_xy} mm")
        if self.unit_h > self.side_h:
            raise ValueError(f"unit height {self.unit_h} mm exceeds the side panel height {self.side_h} mm")
        if self.strip_overhang < self.min_strip_overhang:
            raise ValueError(
                f"floor strip overhang {self.strip_overhang} mm is below the {self.min_strip_overhang} mm minimum"
            )
        if self.slot_w - self.tool_neck_w < 2 * self.fit_clearance:
            raise ValueError(f"slot {self.slot_w} mm leaves no clearance for the {self.tool_neck_w} mm tool neck")
        if self.bay_clear_w - self.tool_batt_w < 2 * self.fit_clearance:
            raise ValueError(
                f"battery {self.tool_batt_w} mm does not clear the {self.bay_clear_w} mm bay between walls"
            )
        if self.bay_clear_w - self.tool_body_w < 2 * self.fit_clearance:
            raise ValueError(f"tool body {self.tool_body_w} mm does not clear the {self.bay_clear_w} mm bay")
        rear = self.depth - self.floor_lip_h
        if rear - self.tool_body_l < 0:
            raise ValueError("tool body extends through the wall plane")
        if rear - self.tool_neck_offset - self.tool_neck_l < self.depth - self.slot_depth:
            raise ValueError("tool neck extends past the back of the slot")
        if self.rod_z_hanger - self.rod_d / 2 - (self.floor_t + self.tool_body_h) < 3:
            raise ValueError("tool body is less than 3 mm below the hanger rod")
