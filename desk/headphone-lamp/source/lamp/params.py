"""Dimensions for the headphone stand lamp. All values are millimeters."""
from dataclasses import dataclass
from math import hypot


@dataclass(frozen=True)
class Params:
    # LED puck
    puck_d: float = 60.0
    puck_h: float = 8.0
    pocket_clearance: float = 1.0
    clip_protrusion: float = 0.7
    clip_w: float = 6.0
    # stem
    stem_od: float = 70.0
    stem_wall: float = 1.2
    stem_h: float = 200.0
    # base
    base_d: float = 136.0
    base_h: float = 34.0
    wall: float = 2.4
    deck_t: float = 2.4
    groove_depth: float = 6.0
    # inline switch
    switch_l: float = 45.5
    switch_w: float = 15.5
    switch_t: float = 12.5
    switch_y: float = -50.0
    button_d: float = 5.0
    button_offset_x: float = 0.0
    button_offset_y: float = 0.0
    button_protrusion: float = 1.0
    cable_d: float = 4.5
    # cradle
    cradle_len: float = 120.0
    cradle_w: float = 40.0
    cradle_r: float = 100.0
    lip_w: float = 3.0
    lip_h: float = 4.0
    flare_h: float = 25.0
    saddle_end_t: float = 6.0
    # fits and plate
    fit_clearance: float = 0.2
    plate_t: float = 2.0
    plate_ring_h: float = 4.0
    # printer
    max_xy: float = 256.0
    max_z: float = 236.0

    # --- base ---
    @property
    def deck_top(self): return self.base_h

    @property
    def deck_under(self): return self.base_h - self.deck_t

    @property
    def inner_r(self): return self.base_d / 2 - self.wall

    @property
    def pocket_d(self): return self.puck_d + self.pocket_clearance

    @property
    def pocket_depth(self): return self.puck_h + 1.0

    @property
    def through_d(self): return self.puck_d - 4.0

    @property
    def cone_h(self): return (self.pocket_d - self.through_d) / 2

    @property
    def cone_z0(self): return self.deck_top - self.pocket_depth - self.cone_h

    @property
    def hub_z0(self): return self.cone_z0 - 1.5

    @property
    def puck_z0(self): return self.cone_z0 + (self.puck_d - self.through_d) / 2

    @property
    def groove_id(self): return self.stem_od - 2 * self.stem_wall - 2 * self.fit_clearance

    @property
    def groove_od(self): return self.stem_od + 2 * self.fit_clearance

    @property
    def hub_od(self): return self.groove_od + 3.2

    # --- stem ---
    @property
    def stem_id(self): return self.stem_od - 2 * self.stem_wall

    @property
    def stem_z0(self): return self.deck_top - self.groove_depth

    @property
    def stem_z1(self): return self.stem_z0 + self.stem_h

    # --- switch ---
    @property
    def switch_center(self): return (0.0, self.switch_y)

    @property
    def button_center(self):
        return (self.button_offset_x, self.switch_y + self.button_offset_y)

    @property
    def pocket_l(self): return self.switch_l + 0.6

    @property
    def pocket_w(self): return self.switch_w + 0.6

    @property
    def pad_top(self): return self.deck_under - self.switch_t - 0.3

    # --- cradle ---
    @property
    def cradle_total_w(self): return self.cradle_w + 2 * self.lip_w

    @property
    def flare_z1(self): return self.stem_z1 + self.flare_h

    @property
    def saddle_sag(self):
        half = self.cradle_len / 2
        return self.cradle_r - (self.cradle_r ** 2 - half ** 2) ** 0.5

    @property
    def saddle_top(self): return self.flare_z1 + self.saddle_end_t + self.saddle_sag

    @property
    def saddle_axis_z(self): return self.saddle_top - self.cradle_r

    def validate(self) -> None:
        rib = 1.6
        hx = self.pocket_l / 2 + rib
        hy_out = abs(self.switch_y) + self.pocket_w / 2 + rib
        if hypot(hx, hy_out) > self.inner_r - 0.5:
            raise ValueError(
                f"switch_l/switch_w ({self.switch_l} x {self.switch_w}) do not fit inside "
                f"base_d={self.base_d}: increase base_d")
        if abs(self.switch_y) - self.pocket_w / 2 - rib < self.hub_od / 2 + 1.0:
            raise ValueError("switch_w/switch_y: switch pocket collides with the stem hub")
        if self.pad_top < self.plate_ring_h + 1.0:
            raise ValueError(f"switch_t={self.switch_t} leaves no room under the switch: increase base_h")
        bx, by = self.button_center
        if (abs(self.button_offset_x) > self.switch_l / 2 - self.button_d / 2
                or abs(self.button_offset_y) > self.switch_w / 2 - self.button_d / 2):
            raise ValueError("button_offset_x/button_offset_y put the button off the switch body")
        d = hypot(bx, by)
        if d - 10 < self.hub_od / 2 or d + 10 > self.base_d / 2 - 1:
            raise ValueError("button_offset_x/button_offset_y: finger dish leaves the deck")
        if self.stem_h > self.max_z:
            raise ValueError(f"stem_h={self.stem_h} exceeds max_z={self.max_z}")
        if self.through_d >= self.puck_d or self.clip_protrusion <= 0:
            raise ValueError("puck_d/clip_protrusion invalid")
        if self.cradle_len / 2 >= self.cradle_r:
            raise ValueError("cradle_len must be less than 2 * cradle_r")
