# Tool Organizer: Generator

A wall-mounted, 3D-printed organizer for cordless drills and impact drivers. A row of slotted bays holds the tools chuck first, with the tool body resting on the floor strips and the handle in the slot. An enclosed shelf tier above holds batteries and fastener boxes, and its top surface is an open shelf. Width is modular: two identical side panels enclose any number of identical two-bay row modules. The slot and bay geometry is generic and not specific to one brand.

A Blender Python script generates every part from one parameter module, checks the assembly, and exports STL files, a Bambu Studio 3MF and preview images. A second script writes dimensioned CADCraft drawings.

Design: `docs/design.md`.

## Requirements

- Blender 4.3 or later. The commands below use the macOS path.
- Python 3 and `cadcraft-cli`, for the drawings only.
- Bambu Studio, optional, for the 3MF bundle.
- Printer: Bambu Lab P1S (256 mm build volume) or larger. Every part fits 250 x 250 x 250 mm in print orientation and prints without supports.

## Build

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --python build.py -- [OUT_DIR] [--modules N]
```

`OUT_DIR` defaults to `out/`. `--modules` sets the module count used for the assembled preview and the rod tension figure; it defaults to 2 (a four-bay unit). The printed parts are the same at any module count.

The build exits with status 1 and leaves no build output in `OUT_DIR` if any check fails. The checks are: every part is one closed manifold solid (a single connected shell); every part fits the print volume; every part prints without supports (see Printing); no two parts overlap in the assembled position; a stand-in drill seats in every bay and bears on each floor strip by at least 10 mm; the tie rods pass through every module and both side panels without interference; the side panel equals its own front-to-back mirror image; the load safety factors meet the required minimums.

Output in `out/`:

| File | Contents |
|---|---|
| `hanger_2bay.stl`, `shelf_2bay.stl`, `side_panel.stl`, `charger_plate.stl` | One part each, in print orientation, millimeters |
| `fit_test_slice.stl` | 20 mm slice of one hanger bay front at full tier height, for a fit check before the full print |
| `tool_organizer.3mf` | The four parts above as one Bambu Studio project. `fit_test_slice.stl` is not included. Written only when Bambu Studio is installed |
| `tool_organizer.blend` | Assembled unit with stand-ins for the tools and tie rods |
| `preview.png` | Assembled view with two bays loaded |
| `preview_section.png` | Section through one loaded bay, wall on the left |
| `result.json` | Safety factors, rod tension, and per-part print size and volume |

The files published with this model in [`../stl/`](../stl/) are a copy of this output for the default parameters.

A failed build removes every earlier build output from `OUT_DIR` (STL, 3MF, `result.json`, previews, `.blend`); other files in the directory are left in place.

Build results for the default parameters (from `out/result.json`):

| Part | Print size (mm) | Solid volume (cm^3) |
|---|---|---|
| `hanger_2bay` | 202 x 105 x 200 | 720.12 |
| `shelf_2bay` | 202 x 130 x 200 | 759.21 |
| `side_panel` | 200 x 248 x 8 | 262.01 |
| `charger_plate` | 120 x 120 x 25 | 141.11 |
| `fit_test_slice` | 100 x 105 x 20 | 29.42 |

Module width is 200 mm plus 2 mm for each key cone, hence 202 mm.

### Drawings

```sh
python3 drawings.py [OUT_DIR]
```

Writes `drawings/<sheet>.scr` and runs `cadcraft-cli` to produce `<sheet>.dxf` and `<sheet>.pdf` for `front_elevation`, `side_section`, `hanger_2bay`, `shelf_2bay`, `side_panel` and `charger_plate`.

## Tests

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --python tests/run_tests.py -- [PATTERN]
```

`PATTERN` is a file pattern such as `test_hanger.py`. Without it the full suite runs, in about 4 to 5 minutes.

## Parameters

All dimensions are fields of `Params` in `organizer/params.py`, in millimeters. Change a default and rebuild. `Params.validate()` rejects combinations that give a floor strip overhang (`strip_overhang`, divider face to slot edge) below `min_strip_overhang` (20 mm), leave no clearance around the stand-in tool, place the stand-in tool body less than 3 mm below the hanger rod, make the unit taller than the side panel, or exceed the print volume.

| Parameter | Default | Meaning |
|---|---|---|
| `bay_pitch` | 100 | Bay center spacing |
| `bays_per_module` | 2 | Bays per module. 3 is rejected: a 300 mm module does not fit the print volume |
| `depth` | 200 | Unit depth, wall to front |
| `wall_t` | 5 | Back wall, end walls and divider thickness |
| `slot_w` | 40 | Hanger slot width |
| `slot_depth` | 110 | Hanger slot depth from the front edge |
| `floor_t`, `floor_lip_h` | 6, 3 | Hanger floor thickness; height of the 45 degree front lip |
| `hanger_h`, `hanger_top_t` | 105, 4 | Hanger tier height; hanger top wall thickness |
| `shelf_h` | 130 | Shelf tier height |
| `shelf_floor_t`, `shelf_top_t` | 4, 6 | Shelf floor and top shelf thickness |
| `shelf_rib_h`, `shelf_rib_w`, `shelf_rib_count` | 8, 3, 3 | Ribs under the top shelf |
| `side_t`, `side_h` | 8, 248 | Side panel thickness and height |
| `rod_d`, `rod_y` | 9.0, 20 | Rod clearance hole diameter (0.53 mm radial clearance on a 5/16 in rod); rod distance from the back and front |
| `rod_z_hanger`, `rod_z_shelf` | 90, 220 | Rod heights |
| `joint_d` | 5.5 | M5 clearance hole |
| `panel_joint_holes` | (100, 50), (100, 170) | Joint holes in the end walls and side panels, (y, z) |
| `tier_joint_holes` | (50, 100), (150, 100) | Joint holes between the hanger top and shelf floor, (x, y) |
| `key_cone_d`, `key_cone_h` | 10, 2 | Alignment cone base diameter and height |
| `fit_clearance` | 0.2 | Radial clearance at the key socket mouth |
| `side_socket_extra` | 0.8 | Extra depth of the side panel key sockets beyond the cone height (socket depth 2.8) |
| `wall_slot_w`, `wall_slot_l`, `wall_slot_pitch` | 5.5, 15, 25 | Wall-screw slots in the shelf back wall |
| `wall_slot_zs` | 125, 200 | Assembled heights of the two slot rows |
| `charger_size`, `charger_t` | 120, 10 | Charger plate size and thickness |
| `charger_boss_h`, `charger_boss_d` | 15, 14 | Standoff height and diameter |
| `charger_pattern` | 100 | Square bolt pattern |
| `max_xy`, `max_z` | 250, 250 | Print volume limit applied to every part |
| `max_overhang_deg`, `max_bridge`, `max_round_hole_d` | 45, 10, 6 | Printability limits checked in print orientation |
| `tool_body_l`, `tool_body_w`, `tool_body_h` | 185, 65, 75 | Stand-in tool body |
| `tool_neck_w`, `tool_neck_l` | 38, 50 | Stand-in handle neck |
| `tool_batt_w`, `tool_batt_l`, `tool_batt_h` | 90, 130, 60 | Stand-in battery |

Derived: module width `bay_pitch * bays_per_module` = 200 mm; floor strips 60 mm wide under the divider and 30 mm at each end wall, overhanging 27.5 mm past the divider face and 25 mm past the end wall inner face; hanger clear height 95 mm.

## Printing

PETG throughout. Baseline settings: 0.4 mm nozzle, 0.24 mm layers, 5 perimeters, 25 percent gyroid infill. No part needs supports. PETG-CF is optional for the hanger modules and needs a hardened nozzle; the side panels and the charger plate stay in plain PETG.

The STL files are already in print orientation.

| Part | Qty (four-bay unit) | Orientation | Print size (mm) |
|---|---|---|---|
| Hanger module | 2 | On its back wall; the front elevation is the layer cross-section | 202 x 105 x 200 |
| Shelf module | 2 | On its back wall | 202 x 130 x 200 |
| Side panel | 2 | Flat, inner face down | 200 x 248 x 8 |
| Charger plate | 0 to 2 | Slotted face down, bosses up | 120 x 120 x 25 |
| Fit-test slice | 1, first | As exported | 100 x 105 x 20 |

The quantity of hanger modules and shelf modules each equals the module count. One side panel part serves both ends. A charger plate is optional, one per side panel.

Printing on the back wall puts every wall in a vertical plane on the bed. Tool load is carried within layers. Only the rod holes are teardrop-shaped, with the apex toward the print's up direction; the M5 joint holes are round (5.5 mm, printed as short bridges).

The build checks every part in its print orientation: no downward-facing surface is more than 45 degrees from vertical, except flat bridges of 10 mm or less and horizontal round holes of 6 mm or less. The check classifies a flat region by its narrow dimension and a round hole by its face normals; it does not confirm that a bridge is supported on both sides or that all faces of a hole lie on one cylinder. After a change to part geometry, inspect the sliced preview for unsupported areas. The remaining overhangs are the 5.5 mm joint holes (hanger and shelf modules), the 7.4 mm T-slot channel ceilings and the 8 mm counterbore annuli (charger plate), and the 4.8 mm flat tops of the key sockets (side panel; the sockets are 45 degree cones with a flat top, 2.8 mm deep).

## First print

Print `fit_test_slice.stl` (published in `../stl/`, written to `out/` by a build) before any full part. It is the front 20 mm of one hanger bay at full tier height: one slot, two floor strips with lips, the end wall, half the divider and the top wall, as one piece.

1. Place each tool's handle in the slot.
2. Check that the tool body bears on both floor strips and that the handle moves freely in the slot.
3. If a tool does not fit, change `slot_w` (slot width) or `bay_pitch` (bay spacing) in `organizer/params.py` and rebuild. `validate()` reports combinations that leave the strips too thin or the batteries touching.

`slot_w` (40 mm) and `bay_pitch` (100 mm) come from typical tool handle and battery dimensions. They have not been measured against specific tools. The tool body limits are listed under Limits.

Charger keyhole spacing is also unmeasured; the T-slot tracks on the charger plate are designed so that it does not matter.

## Load calculation

Formulas are in `organizer/loads.py`; the build recomputes them and fails below the required safety factors. Material: PETG, yield 45 MPa, interlayer strength 20 MPa, modulus 2000 MPa. Required safety factor: 5 within layers, 10 across layers.

Design loads per module: 22.2 N per tool bay, 66.7 N in the one shelf cubby, 44.5 N on the top shelf: 2 x 22.2 + 66.7 + 44.5 = 155.6 N per module.

| Check | Model | Stress | Safety factor | Required |
|---|---|---|---|---|
| Floor strip | Cantilever of 27.5 mm overhang, half the tool load at the tip, 50 mm effective width, 6 mm thick; 6FL / (b t^2) | 1.02 MPa | 44.2 | 5 |
| Top shelf | Plate strip simply supported across 190 mm, uniform load, 200 mm deep, 6 mm thick; ribs excluded | 0.88 MPa | 51.1 | 5 |
| Back wall pull-off | Load times depth / 2, divided by the lever arm (unit height 235 mm less 35 mm), over the section that joins the shelf back wall to the rest of the shelf module: top wall 200 x 6 mm, floor 200 x 4 mm and two end walls 5 x 130 mm, 3300 mm^2. Only the shelf tier is screwed to the wall, and this section is a layer interface in print. The ribs are excluded | 0.024 MPa | 848.3 | 10 |

- Top shelf deflection at midspan, plate only (the ribs run along Y and the back-wall support is ignored): 0.55 mm.
- Pull-off force at the back plane: 155.6 N x 100 mm / 200 mm = 77.8 N per module. This corresponds to an overturning moment of 15.6 N m per module.
- Rod tension per shelf-tier rod: modules x 77.8 N / 2, which is 38.9 N per module and 77.8 N for the four-bay unit (`rod_tension_n` in `result.json`).

The three safety factors and the rod tension match `out/result.json`.

## Limits

- One stack: hanger tier below, shelf tier above. Hanger-only units, double hanger tiers and mixed rows are not supported, so the side panel has one hole pattern.
- Two-bay modules only. A three-bay module is 300 mm wide and does not fit a 256 mm bed.
- Tool body length: 192 mm from behind the front lip (Y = 197) to the back wall inner face (Y = 5). The stand-in tool body is 185 mm long; a body longer than 192 mm rests on the front lip.
- Tool body height: 80 mm above the floor top in the rear 25 mm of the bay, under the rear hanger rod (rod centre 90 mm, 7.94 mm rod, floor top 6 mm). Forward of the rod the limit is the 95 mm clear height.
- Free space below the unit: the tool battery hangs below the hanger floor. The stand-in battery reaches 180 mm below the floor underside.
- The front shelf rod centre is 9 mm below the underside of the top wall, across the cubby opening.
- Floor strip overhang: 25 mm past the end wall inner face and 27.5 mm past the divider face. `validate()` rejects a `strip_overhang` (the divider-side value) below `min_strip_overhang` (20 mm).
- The side panel at the -X end (the viewer's right) has no key engagement. It is located by the rods and the joint bolts.
- Design loads per module: 22.2 N per tool bay, 66.7 N in the shelf cubby, 44.5 N on the top shelf.
- Hardware (bolts, nuts, washers) is not modeled, so a change to the joint-hole or charger parameters is not checked for hardware clashes.
- Slot width and bay pitch are unmeasured against specific tools. See First print.

## Layout

| File | Role |
|---|---|
| `organizer/params.py` | Dimensions, derived values, validation |
| `organizer/loads.py` | Strength calculations |
| `organizer/geo.py` | Primitives, booleans, mesh checks |
| `organizer/parts.py` | The printed parts and the fit-test slice |
| `organizer/assembly.py` | Assembled unit, stand-in tools and rods, assembly checks |
| `organizer/drawings.py` | CADCraft script generation |
| `build.py` | Checks, export, previews |
| `drawings.py` | Drawing runner |
| `tests/` | Test suite, run inside Blender |
| `drawings/` | DXF and PDF sheets |

## Assembly

Coordinate convention, bill of materials and assembly steps: [`../ASSEMBLY.md`](../ASSEMBLY.md).
