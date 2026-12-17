# Headphone Stand Lamp v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Blender Python generator that produces four printable, manifold STL parts (base, stem, cradle, bottom plate) for a headphone stand with a glowing stem.

**Architecture:** Each part is built as a union of positive solids minus a union of negative solids, using bmesh primitives and the EXACT boolean solver. All dimensions derive from one `Params` dataclass. Tests run inside headless Blender and check manifoldness, bounding boxes, solid/empty probe points, and assembled interference against dummy hardware.

**Tech Stack:** Blender 4.3.2 (`bpy`, `bmesh`, `mathutils.bvhtree`), Python `unittest`, git.

**Spec:** `docs/design.md`

## Global Constraints

- Blender binary: `/Applications/Blender.app/Contents/MacOS/Blender`, always run with `--background`. Referred to below as `$BLENDER`.
- Units: 1 Blender unit = 1 mm. STL export uses `global_scale=1.0`.
- Axes: Z up. Base underside is z = 0. Front of the stand is -Y, rear is +Y.
- Every part's bounding box is at most 236 mm on Z and 256 mm on X and Y.
- Wall thicknesses are multiples of 0.4 mm.
- Friction fits use `fit_clearance = 0.2` mm radial.
- No dimension literal appears in part code. Part code reads `Params` fields or values derived from them.
- A failed check exits Blender with a non-zero status. No STL is written from a non-manifold mesh.
- Cylinders use 128 segments.

## Review Focus

1. A hardware parameter changes (`puck_d` 59 or 62): the build still produces manifold parts and the puck dummy still fits. Test in Task 5.
2. `button_offset_x/y` non-zero: the button hole and finger dish move with it and stay inside the deck. Test in Task 3.
3. A larger switch body (50 x 18 x 14) that no longer fits between hub and wall: the build fails with a message naming the parameter, not with a silent bad mesh. Test in Task 3.
4. A boolean that yields a non-manifold result: `build.py` exits non-zero and writes nothing. Test in Task 5.
5. STL scale: a re-imported STL has the same millimeter bounding box as the source object. Test in Task 5.

---

## File Structure

| File | Responsibility |
|---|---|
| `lamp/params.py` | `Params` dataclass, derived dimensions, parameter validation |
| `lamp/geo.py` | Primitives, booleans, mesh checks, point-inside probe |
| `lamp/parts.py` | `make_stem`, `make_plate`, `make_base`, `make_cradle`, hardware dummies |
| `build.py` | Build all parts, run checks, export STL, save .blend, render preview |
| `tests/run_tests.py` | Discovers and runs `tests/test_*.py` inside Blender, `sys.exit(1)` on failure |
| `tests/test_geo.py`, `tests/test_parts.py`, `tests/test_build.py` | Tests |
| `README.md` | Run command, parameters, print settings, slicer steps for 3MF |

Test command for every task: `$BLENDER --background --python tests/run_tests.py`

## Dimensions (source of truth for `Params` defaults and derived values)

Inputs: `puck_d=60`, `puck_h=8`, `pocket_clearance=1.0`, `stem_od=70`, `stem_wall=1.2`, `stem_h=200`, `base_d=136`, `base_h=34`, `wall=2.4`, `deck_t=2.4`, `switch_l=45.5`, `switch_w=15.5`, `switch_t=12.5`, `button_d=5`, `button_offset_x=0`, `button_offset_y=0`, `button_protrusion=1.0`, `cable_d=4.5`, `cradle_len=120`, `cradle_w=40`, `cradle_r=100`, `fit_clearance=0.2`, `plate_t=2.0`.

Derived:

- Deck top z = 34. Deck underside z = 31.6.
- Puck seat: bore 61 dia for 9 deep from deck top, then a 45 degree cone narrowing to 56 dia, then a 56 dia through bore. The puck rests on the cone ledge. There is no pocket floor; the cable and switch pass through the bore.
- Puck clips: three wedge tabs on the seat bore wall at 90, 210 and 330 degrees, each `clip_w=6` wide. Flush with the bore at deck top (z 34), protruding `clip_protrusion=0.7` by z 33.0, flat underside at z 32.7 (0.2 above the puck top). The puck snaps past them from above.
- Stem groove: inner dia 67.2, outer dia 70.4, 6 deep from deck top.
- Hub: solid ring, outer dia 73.6, from deck top down 13 mm, carrying the seat and the groove.
- Switch pocket center: (0 + offset_x, -50 + offset_y). Pocket inner 46.1 x 16.1, long axis along X. Ribs 1.6 thick, 6 tall, hanging from the deck underside. A `cable_d` slot centered on each short end.
- Button hole: 6 dia through the deck at the pocket center. Finger dish: spherical cap 20 across, 1.2 deep.
- Cable posts: 8 dia, 20 tall, hanging from the deck underside at (-45, 25) and (45, 25).
- v2 panel: flat facet on the front wall, 30 wide, z 6 to 21, at y = -66.33. Backing block x -17..17, y -66.33..-62.5, z 4..31.6 keeps wall thickness at least 2.4.
- Rear cable notch: `cable_d` wide, z 0 to 10, through the wall at +Y.
- Bottom plate: flange disc 136 dia, z -2 to 0. Locating ring outer dia 130.8, 2 wide, z 0 to 4, with a 6 mm gap at +Y. Switch support pad 40 x 12 centered under the switch pocket, z 0 to 18.8. Four foot recesses 10.5 dia, 0.8 deep, on the underside at radius 55, at 45/135/225/315 degrees.
- Stem: tube, z 28 to 228 when assembled.
- Cradle, bottom to top: plug ring outer dia 67.2, wall 2.0, 6 tall (z 222 to 228); 45 degree flare from a 70 dia circle at z 228 to a 120 x 46 rounded rectangle (corner radius 8) at z 253; saddle block above, 6 thick at the X ends and 26 at the center, top surface an arc of radius 100 about a Y-parallel axis; lips 3 wide and 4 tall along both Y edges following the same arc at radius 104. Internal void: 63.2 dia cylinder 6 tall plus a 45 degree cone above it, so the part prints plug-down with no supports.
- Print orientations: stem upright; plate flange down; base deck down (inverted); cradle plug down.

---

### Task 1: Project scaffold, parameters, geometry helpers

**Files:**
- Create: `lamp/__init__.py`, `lamp/params.py`, `lamp/geo.py`, `tests/run_tests.py`, `tests/test_geo.py`, `.gitignore` (ignores `out/`, `__pycache__/`, `*.blend1`)

**Interfaces:**
- Produces, in `lamp/params.py`: `@dataclass(frozen=True) class Params` with the input fields above and read-only properties `deck_top`, `deck_under`, `pocket_d`, `pocket_depth`, `groove_id`, `groove_od`, `hub_od`, `switch_center -> tuple[float, float]`, `stem_z0`, `stem_z1`, `pad_top`. `Params.validate() -> None` raises `ValueError` naming the offending field.
- Produces, in `lamp/geo.py`:
  - `cyl(d: float, z0: float, z1: float, x=0.0, y=0.0, d_top: float | None = None) -> bpy.types.Object` (cone frustum when `d_top` is given)
  - `tube(od, id_, z0, z1) -> Object`
  - `box(x0, x1, y0, y1, z0, z1) -> Object`
  - `rounded_rect_points(lx, ly, r, z, n=16) -> list[Vector]`
  - `hull(points: list[Vector]) -> Object`
  - `y_cyl(r, y0, y1, cx, cz) -> Object` (axis parallel to Y)
  - `sphere(r, center) -> Object`
  - `union(*objs) -> Object`, `difference(a, *cutters) -> Object`, `intersect(a, b) -> Object`. All use the EXACT solver, apply the modifier, delete the operands, and return a new object.
  - `mesh_report(obj) -> dict` with keys `manifold: bool`, `boundary_edges: int`, `volume: float` (signed), `bbox: tuple[Vector, Vector]`
  - `is_inside(obj, point) -> bool` using `BVHTree` ray parity along +X
  - `reset_scene() -> None`

- [ ] **Step 1:** `git init` in the project root. Write `tests/run_tests.py`: insert the project root on `sys.path`, discover `tests/test_*.py` with `unittest`, `sys.exit(0 if result.wasSuccessful() else 1)`.
- [ ] **Step 2:** Write failing tests in `tests/test_geo.py`:
  - `test_difference_is_manifold`: `difference(box(-10,10,-10,10,0,10), cyl(8, -1, 11))` reports `manifold True`, `boundary_edges 0`, volume within 1 percent of `4000 - pi*16*10`.
  - `test_is_inside`: for that solid, `(9, 9, 5)` is inside and `(0, 0, 5)` is not.
  - `test_tube_bbox`: `tube(70, 67.6, 0, 200)` bbox is 70 x 70 x 200 within 0.05.
  - `test_params_derived`: defaults give `pocket_d == 61`, `groove_od - stem_od == 0.4`, `stem_od - 2*stem_wall - groove_id == 0.4`, `stem_z0 == 28`, `pad_top == 18.8`.
  - `test_validate_rejects_oversize_switch`: `Params(switch_l=50, switch_w=18, switch_t=14).validate()` raises `ValueError` whose message contains `switch`.
- [ ] **Step 3:** Run the test command. Expected: failures on import.
- [ ] **Step 4:** Implement `lamp/params.py` and `lamp/geo.py`. `validate()` checks: the switch pocket's outer rib corners lie inside radius `base_d/2 - wall`; its inner rib edge lies outside `hub_od/2`; the button hole and dish lie inside the deck annulus; `switch_t + 0.3 < deck_under - plate ring top`; `stem_h <= 236`.
- [ ] **Step 5:** Run the test command. Expected: all pass, exit 0.
- [ ] **Step 6:** Commit: `feat: params and geometry helpers`.

### Task 2: Stem and bottom plate

**Files:**
- Create: `lamp/parts.py`, `tests/test_parts.py`

**Interfaces:**
- Consumes: `Params`, `lamp.geo` functions.
- Produces: `make_stem(p: Params) -> Object` and `make_plate(p: Params) -> Object`, both in assembled position and named `stem` and `bottom_plate`.

- [ ] **Step 1:** Write failing tests:
  - `test_stem`: manifold; bbox 70 x 70 x 200; z range 28 to 228; `(34.4, 0, 100)` inside; `(0, 0, 100)` and `(33, 0, 100)` not inside.
  - `test_plate`: manifold; bbox X and Y 136, z range -2 to 18.8; `(0, -50, 10)` inside (pad); `(64.5, 0, 2)` inside (ring); `(0, 64.5, 2)` not inside (ring gap); `(38.9, 38.9, -1.8)` not inside (foot recess); `(0, 0, -1)` inside.
- [ ] **Step 2:** Run. Expected: fail.
- [ ] **Step 3:** Implement both functions per the Dimensions section.
- [ ] **Step 4:** Run. Expected: pass.
- [ ] **Step 5:** Commit: `feat: stem and bottom plate`.

### Task 3: Base

**Files:**
- Modify: `lamp/parts.py`, `tests/test_parts.py`

**Interfaces:**
- Produces: `make_base(p: Params) -> Object`, named `base`, assembled position. Calls `p.validate()` first.

- [ ] **Step 1:** Write failing tests in `test_base`, with default params:
  - manifold; bbox 136 x 136 x 34; z range 0 to 34.
  - Empty: `(0, 0, 30)` bore; `(29, 0, 30)` puck seat; `(34.4, 0, 31)` groove; `(0, -50, 33)` button hole; `(0, -50, 20)` cavity under switch; `(0, 67, 5)` rear notch; `(0, -67.5, 12)` facet cut; `(20, -50, 28)` switch pocket interior.
  - Solid: `(34.4, 0, 27)` under groove; `(32, 0, 30)` wall between seat and groove; `(0, -67, 2)` front wall below facet; `(0, -64, 12)` panel backing; `(45, 25, 20)` cable post; `(0, -58.9, 28)` front rib; `(60, 0, 33)` deck; `(67, 0, 15)` side wall.
  - Cable slot: `(23.8, -50, 28)` empty (slot in short-end rib), `(23.8, -44, 28)` solid (rib beside the slot).
  - Deck thickness at dish edge: `(0, -50 + 4, 32.0)` solid and `(0, -50 + 4, 33.5)` empty.
- [ ] **Step 2:** Write failing `test_base_button_offset`: with `button_offset_x=5, button_offset_y=2`, `(5, -48, 32)` is empty (hole moved) and `(-3, -50, 32)` is solid (old hole position is deck).
- [ ] **Step 3:** Write failing `test_base_rejects_oversize_switch`: `make_base(Params(switch_l=50, switch_w=18, switch_t=14))` raises `ValueError` containing `switch`.
- [ ] **Step 4:** Run. Expected: fail.
- [ ] **Step 5:** Implement `make_base`. Order: outer shell (cylinder minus cavity) union hub, ribs, posts, panel backing; then subtract seat bore and cone, groove, button hole, dish sphere, rib slots, rear notch, facet box.
- [ ] **Step 6:** Run. Expected: pass.
- [ ] **Step 7:** Commit: `feat: base with puck seat, switch pocket and v2 panel`.

### Task 4: Cradle

**Files:**
- Modify: `lamp/parts.py`, `tests/test_parts.py`

**Interfaces:**
- Produces: `make_cradle(p: Params) -> Object`, named `cradle`, assembled position.

- [ ] **Step 1:** Write failing tests in `test_cradle`:
  - manifold; bbox X 120, Y 46, z range 222 to 283 (lip top at center), each within 0.1.
  - Solid: `(32.6, 0, 225)` plug ring; `(0, 0, 270)` above the internal cone apex (apex z 259.6); `(55, 0, 256)` saddle end; `(0, 21.5, 281)` lip at center.
  - Empty: `(0, 0, 225)` inside plug ring; `(0, 0, 250)` internal cone; `(0, 0, 280)` above the saddle channel at center (channel surface z 279); `(55, 0, 264)` above the saddle near the end (surface z about 262.5 at x 55).
  - Overhang: for every face whose normal has z < -0.01, the angle between the normal and -Z is at least 44 degrees, except faces with all vertices at z <= 222.01 (bed contact) and the 1.4 mm shoulder at z = 228.
- [ ] **Step 2:** Run. Expected: fail.
- [ ] **Step 3:** Implement `make_cradle`: plug ring; flare via `hull` of a 70 dia circle at z 228 and `rounded_rect_points(120, 46, 8, 253)`; saddle block intersected with `y_cyl(r=104)`; channel cut = box of `cradle_w` width minus `y_cyl(r=100)`; subtract internal cylinder and cone.
- [ ] **Step 4:** Run. Expected: pass.
- [ ] **Step 5:** Commit: `feat: support-free cradle`.

### Task 5: Build script, assembly checks, export, README

**Files:**
- Create: `build.py`, `tests/test_build.py`, `README.md`
- Modify: `lamp/parts.py` (dummies)

**Interfaces:**
- Consumes: all `make_*` functions.
- Produces in `lamp/parts.py`: `make_puck_dummy(p) -> Object` (60 x 8 disc seated on the ledge), `make_switch_dummy(p) -> Object` (45.5 x 15.5 x 12.5 box against the deck underside at `switch_center`).
- Produces in `build.py`: `build(p: Params, out_dir: str, render: bool = True) -> dict` returning per-part `mesh_report` plus `interference: dict[str, float]` (intersection volumes in mm^3), and a `main()` that exits non-zero on any failure. `to_print_orientation(obj, name) -> Object` returns a copy rotated and translated so the part sits on z = 0 in its print orientation (base flipped 180 degrees about X).

- [ ] **Step 1:** Write failing tests:
  - `test_no_interference`: intersection volume is below 1 mm^3 for stem/base, stem/cradle, plate/base, puck dummy/base, puck dummy/stem, switch dummy/base, switch dummy/plate.
  - `test_fit_gaps`: switch dummy bottom z minus `pad_top` is 0.3 within 0.01; puck dummy top is at or below deck top.
  - `test_param_variants`: for `puck_d` in (59, 62), all four parts are manifold and puck/base interference is below 1 mm^3.
  - `test_export_roundtrip`: `build(Params(), tmpdir, render=False)` writes `base.stl`, `stem.stl`, `cradle.stl`, `bottom_plate.stl` and `headphone_lamp.blend`; each STL re-imported with `bpy.ops.wm.stl_import` is manifold, has min z = 0 within 0.01, and has bbox dimensions equal to the source part's within 0.05 (base 136 x 136 x 34, stem 70 x 70 x 200, cradle 120 x 46 x 61, plate 136 x 136 x 20.8); every bbox is at most 256 x 256 x 236.
  - `test_nonmanifold_aborts`: monkeypatch `lamp.parts.make_stem` to return an open-ended tube shell; `build(...)` raises `RuntimeError` and the output directory contains no `.stl` files.
- [ ] **Step 2:** Run. Expected: fail.
- [ ] **Step 3:** Implement dummies and `build.py`. Checks run before any file is written. Export with `bpy.ops.wm.stl_export(filepath=..., export_selected_objects=True, global_scale=1.0)`. Preview: 1600 x 1200 PNG to `out/preview.png`, camera at three-quarter front view, stem given an emissive white material and other parts dark gray; try `BLENDER_WORKBENCH` first and fall back to `CYCLES` on CPU at 32 samples if the render call raises. `main()` prints a table of part name, bbox, volume in cm^3, and the interference results.
- [ ] **Step 4:** Run the test command. Expected: pass.
- [ ] **Step 5:** Run `$BLENDER --background --python build.py`. Expected: exit 0, four STLs, `.blend` and `preview.png` in `out/`. Open `out/preview.png` and confirm the assembly looks like the design sketch.
- [ ] **Step 6:** Write `README.md`: purpose, run and test commands, parameter table, print orientation and material per part (stem in white, 3 walls, no infill needed; others opaque, 15 percent infill), assembly order (plate off, feed switch and plug down through the puck bore, seat puck, press switch into pocket, coil slack on posts, lead cable out the rear notch, press plate on, fit stem and cradle), and the Bambu Studio steps to import the four STLs and save a 3MF project.
- [ ] **Step 7:** Commit: `feat: build, checks, STL export and docs`.

## Review

(filled in after execution)
