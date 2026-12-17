# Modular Cordless Tool Organizer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate print-ready STL/3MF files, previews and dimensioned drawings for a modular wall-mounted cordless tool organizer from one parameter module.

**Architecture:** A pure-Python `Params` dataclass and load calculator, a Blender-Python geometry layer that builds each part as a closed solid in assembled coordinates, and a build script that checks the assembly and exports parts in print orientation. A second pure-Python module emits CADCraft command scripts from the same `Params` for the 2D drawings.

**Tech Stack:** Blender 4.3.2 headless (`/Applications/Blender.app/Contents/MacOS/Blender --background --python`), `bpy`/`bmesh`/`mathutils`, `unittest`, `cadcraft-cli` (`~/.local/bin/cadcraft-cli`), Bambu Studio CLI for 3MF.

**Spec:** `docs/design.md`

**Reference project:** `~/Projects/headphone-lamp`. Copy `lamp/geo.py` as the starting point for `organizer/geo.py`, and follow `build.py` (check, then export; 3MF via Bambu Studio; preview render) and `tests/run_tests.py`.

## Global Constraints

- Units are millimeters. Every dimension is a field or property of `Params`; no literals in `parts.py`.
- Assembled coordinate system: X = width; +X is the viewer's left, Y = depth (0 at the wall, `depth` at the front), Z = up (0 at the underside of the hanger floor). Each `make_*` returns its part in this frame with its -X, back, bottom corner at the origin of its own tier.
- Every part fits 250 x 250 x 250 mm in print orientation and needs no supports: no surface steeper than 45 degrees from vertical except bridges of 10 mm or less.
- Print orientations: hanger and shelf modules on the back wall (assembled +Y becomes print +Z); side panel flat, inner face down; charger plate face down, bosses up.
- The build writes nothing to `out/` if any check fails, and exits non-zero.
- One side panel part serves both ends: it equals its own mirror image about the plane Y = depth / 2.
- Documentation is plain, technical, third person.
- Tests run with `/Applications/Blender.app/Contents/MacOS/Blender --background --python tests/run_tests.py -- [pattern]` (abbreviated `BLENDER tests [pattern]` below).

## Pinned dimensions

| Param | Value | Param | Value |
|---|---|---|---|
| `bay_pitch` | 100 | `bays_per_module` | 2 |
| `depth` | 200 | `wall_t` (back, end walls, divider) | 5 |
| `slot_w` | 40 | `slot_depth` | 110 |
| `floor_t` | 6 | `floor_lip_h` (45 degree ramp at front) | 3 |
| `hanger_h` | 105 | `hanger_top_t` | 4 |
| `shelf_h` | 130 | `shelf_floor_t` / `shelf_top_t` | 4 / 5 |
| `shelf_rib_h` / `shelf_rib_w` / count | 8 / 3 / 3 | `side_t` / `side_h` | 8 / 248 |
| `rod_d` (clearance hole) | 8.4 | `rod_y` | 20 and `depth - 20` |
| `rod_z` hanger / shelf | 90 / 220 | `joint_d` (M5 clearance) | 5.5 |
| panel joint holes (y, z) | (100, 50), (100, 170) | tier joint holes (x, y) | (50, 100), (150, 100) |
| key cones (y, z), base d 10, h 2 | (60, 20), (140, 20), (60, 125), (140, 125) | `fit_clearance` | 0.2 |
| wall slots, shelf only | 5.5 x 15, 25 pitch, z = 125 and 200 | `charger_size` / `charger_t` | 120 / 10 |
| charger insert pattern | 100 square, centre (y 100, z 125) | `charger_boss_h` / `charger_boss_d` | 15 / 14 |
| T-slot tracks | 3 at 30 pitch; neck 4.4, channel 7.4 x 2.8, open at one edge | `max_xy` / `max_z` | 250 / 250 |

Derived: `module_w = bay_pitch * bays_per_module` (200); floor strips 60 wide under the divider, 30 at end walls; hanger clear height 95.

Stand-in tool (in `Params`): body 185 x 65 x 75, handle neck 38 wide x 50 long starting 20 from the body rear, battery 90 wide x 130 long x 60 tall hanging 120 below the floor underside. Placed chuck toward the wall with the body rear at Y = `depth - floor_lip_h`, behind the front lip.

Design loads (N): tool 22.2 per bay, shelf cubby 66.7, top shelf 44.5 per module. Material: PETG yield 45 MPa, interlayer 20 MPa, modulus 2000 MPa.

## Review Focus

1. A boolean cut that silently fails leaves a part that looks right but is open or missing a feature. Expected: build fails naming the part. Pinned in Tasks 2 to 5 by manifold plus exact-volume assertions.
2. `bays_per_module = 3` makes a 300 mm module. Expected: `validate()` raises with the part name and size before any geometry is made. Pinned in Task 1.
3. A narrower `bay_pitch` or wider `slot_w` leaves floor strips too thin, or adjacent batteries touching. Expected: `validate()` rejects strip overhang under 20 mm and `bay_pitch - stand-in battery width` under 8 mm. Pinned in Task 1.
4. Rod-hole teardrops pointing the wrong way print as sagging arches. Expected: the apex points to assembled +Y in both modules. Pinned in Task 2.
5. A stale `out/` from an earlier passing build survives a failing build and gets printed. Expected: a failing build leaves `out/` without STL files. Pinned in Task 6.

---

### Task 1: Project scaffold, parameters and load calculations

**Files:**
- Create: `.gitignore` (`out/`, `__pycache__/`, `*.blend1`, `.superpowers/`), `organizer/__init__.py`, `organizer/params.py`, `organizer/loads.py`, `tests/__init__.py`, `tests/run_tests.py`, `tests/test_params.py`, `tests/test_loads.py`

**Interfaces:**
- Produces: `Params` (frozen dataclass, fields from Pinned dimensions; properties `module_w`, `strip_overhang`, `hanger_clear_h`, `unit_h`, `validate() -> None` raising `ValueError`).
- Produces in `loads.py`: `floor_strip_stress(p) -> float` (MPa), `top_shelf_stress(p) -> float`, `top_shelf_deflection(p) -> float` (mm), `back_wall_pulloff_stress(p) -> float`, `rod_tension(p, modules: int) -> float` (N), `safety_factors(p) -> dict[str, float]` with keys `floor_strip`, `top_shelf`, `back_wall`.

- [x] **Step 1:** `git init`; write `.gitignore` and `tests/run_tests.py` (copy from the reference project).
- [x] **Step 2: Failing tests** in `tests/test_params.py`:

```python
def test_defaults_validate(self): Params().validate()
def test_derived(self):
    p = Params(); self.assertEqual(p.module_w, 200); self.assertAlmostEqual(p.strip_overhang, 27.5)
    self.assertEqual(p.hanger_clear_h, 95); self.assertEqual(p.unit_h, 235)
def test_three_bay_module_rejected(self):
    with self.assertRaisesRegex(ValueError, "hanger.*300"): replace(Params(), bays_per_module=3).validate()
def test_thin_strip_rejected(self):
    with self.assertRaisesRegex(ValueError, "strip"): replace(Params(), slot_w=62).validate()
def test_battery_clearance_rejected(self):
    with self.assertRaisesRegex(ValueError, "battery"): replace(Params(), bay_pitch=95).validate()
def test_side_panel_symmetric_inputs(self):
    p = Params(); self.assertEqual(sorted(p.rod_ys), [20, 180])
def test_tool_clears_rods(self):
    p = Params(); self.assertGreaterEqual(p.rod_z_hanger - p.rod_d / 2 - (p.floor_t + p.tool_body_h), 3)
```

- [x] **Step 3: Failing tests** in `tests/test_loads.py`:

```python
def test_floor_strip(self): self.assertAlmostEqual(loads.floor_strip_stress(Params()), 1.02, delta=0.05)
def test_top_shelf_deflection_under_1mm(self): self.assertLess(loads.top_shelf_deflection(Params()), 1.0)
def test_back_wall_under_point_one(self): self.assertLess(loads.back_wall_pulloff_stress(Params()), 0.1)
def test_safety_factors(self):
    sf = loads.safety_factors(Params())
    self.assertGreaterEqual(sf["floor_strip"], 5); self.assertGreaterEqual(sf["top_shelf"], 5)
    self.assertGreaterEqual(sf["back_wall"], 10)
```

- [x] **Step 4:** Run `BLENDER tests "test_params.py"` and `"test_loads.py"`; expect import errors.
- [x] **Step 5:** Implement `params.py` and `loads.py`. Formulas: floor strip is a cantilever of length `strip_overhang`, half the tool load at its tip, effective width 50 mm, thickness `floor_t` (`6FL / bt^2`). Top shelf is a simply supported plate strip spanning `module_w - 2 * wall_t`, uniform load, section includes the ribs for deflection and excludes them for stress. Back-wall pull-off is the module's total load times `depth / 2`, divided by lever arm `unit_h - 35` and by the cross-section of top walls and end walls at the back plane. Rod tension is the same moment summed over modules and shared by the two shelf-tier rods.
- [x] **Step 6:** Run both test files; expect PASS.
- [x] **Step 7:** Commit `feat: parameters and load calculations`.

### Task 2: Geometry helpers and hanger module

**Files:**
- Create: `organizer/geo.py` (from `~/Projects/headphone-lamp/lamp/geo.py`), `organizer/parts.py`, `tests/test_geo.py`, `tests/test_hanger.py`

**Interfaces:**
- Produces in `geo.py`: `reset_scene()`, `box(x0, x1, y0, y1, z0, z1)`, `prism(points_xy, z0, z1)`, `union(a, b)`, `cut(a, b)`, `copy(ob)`, `transform(ob, matrix)`, `mesh_report(ob) -> dict` with `manifold`, `boundary_edges`, `volume`, `bbox`; `interference(a, b) -> float` (mm3); `teardrop_x(d, x0, x1, y, z)` (hole along X, apex toward +Y); `to_print(ob, part_name) -> ob` (copy rotated to print orientation, resting on z = 0).
- Produces in `parts.py`: `make_hanger(p: Params)` and the shared `_frame(p, h, top_t, floor_t, rod_z)` used by Task 3; `make_fit_test_slice(p)` (front 20 mm of one bay: one slot, two half strips with lips, divider stubs 30 mm tall).

- [x] **Step 1: Failing tests** in `tests/test_geo.py`: a `box` reports the exact volume and `manifold`; `cut` of a through hole reduces volume by the hole volume within 1 percent; `interference` of two boxes overlapping by 10 x 10 x 10 returns 1000 within 1 percent; `teardrop_x` bbox extends further in +Y than in -Y.
- [x] **Step 2: Failing tests** in `tests/test_hanger.py`:

```python
def test_closed_solid(self): r = report(make_hanger(P)); self.assertTrue(r["manifold"]); self.assertEqual(r["boundary_edges"], 0)
def test_envelope(self): self.assertSize(make_hanger(P), (200, 200, 105))
def test_print_fits(self): self.assertFits(to_print(make_hanger(P), "hanger"), 250, 250, 250)
def test_slots_open(self):   # probe points
    for x in (50, 150): self.assertOutside(h, (x, 150, 3)); self.assertInside(h, (x, 50, 3))
def test_strips_and_divider(self): self.assertInside(h, (100, 150, 3)); self.assertInside(h, (100, 100, 50)); self.assertInside(h, (15, 150, 3))
def test_no_wall_slots(self): self.assertInside(h, (62.5, 2, 80))
def test_rod_holes_through(self):
    for y in (20, 180):
        for x in (2, 100, 198): self.assertOutside(h, (x, y, 90))
def test_teardrop_apex_points_print_up(self): self.assertOutside(h, (2, 20 + 4.8, 90)); self.assertInside(h, (2, 20 - 4.8, 90))
def test_front_lip_is_ramp(self): self.assertInside(h, (100, 199, 7.5)); self.assertOutside(h, (100, 194, 8.5))
def test_volume_matches_analytic(self): self.assertAlmostEqual(report(h)["volume"], expected_hanger_volume(P), delta=0.02 * expected_hanger_volume(P))
def test_fit_slice(self): s = make_fit_test_slice(P); self.assertTrue(report(s)["manifold"]); self.assertSize(s, (100, 20, 39), tol=1)
```

The lip is a 45 degree ramp on the floor top, rising from z 6 at y 197 to z 9 at y 200. `assertInside`/`assertOutside` use `mathutils.bvhtree` ray parity; put them in `tests/helpers.py` with `report`, `assertSize`, `assertFits`. `expected_hanger_volume` is computed in the test from `Params` by adding walls and subtracting slots and holes, ignoring keys and the lip.

- [x] **Step 3:** Run `BLENDER tests "test_geo.py"` and `"test_hanger.py"`; expect failures.
- [x] **Step 4:** Implement `geo.py` additions and `make_hanger`. Build the front-elevation outline as a `prism` extruded along Y where possible; cut slots with rounded closed ends, rod teardrops, the M5 joint holes in end walls and top; add key cones on the right end wall and matching sockets (`+ fit_clearance`) on the left.
- [x] **Step 5:** Run both files; expect PASS.
- [x] **Step 6:** Commit `feat: geometry helpers and hanger module`.

### Task 3: Shelf module

**Files:**
- Modify: `organizer/parts.py`
- Create: `tests/test_shelf.py`

**Interfaces:**
- Consumes: `_frame`, `geo.*`, test helpers.
- Produces: `make_shelf(p: Params)` in tier-local coordinates (z 0 at the shelf floor underside; the build places it at z = `hanger_h`).

- [x] **Step 1: Failing tests:** closed solid; envelope 200 x 200 x 130; print fits; cubby open (probe (100, 150, 60) outside, no divider); floor has no slots (probe (50, 150, 2) inside); three ribs under the top wall (probe (50, 100, 130 - 5 - 4) inside, (75, 100, 130 - 5 - 4) outside, with ribs at x = 50, 100, 150); wall slots at local z 20 and 95 (probe (62.5, 2, 20) outside, (75, 2, 20) inside); rod holes at local z 115; tier joint holes through the floor at (50, 100) and (150, 100); volume within 2 percent of analytic.
- [x] **Step 2:** Run `BLENDER tests "test_shelf.py"`; expect failure.
- [x] **Step 3:** Implement `make_shelf`. Rib ends are chamfered 45 degrees at the back so they start on the back wall without an overhang.
- [x] **Step 4:** Run; expect PASS. Re-run `test_hanger.py`; expect PASS.
- [x] **Step 5:** Commit `feat: shelf module`.

### Task 4: Side panel

**Files:**
- Modify: `organizer/parts.py`
- Create: `tests/test_side.py`

**Interfaces:**
- Produces: `make_side(p: Params)`: plate in the YZ plane, x from 0 (inner face) to `side_t` (outer face), y 0 to `depth`, z 0 to `side_h`. The build places one at x = `-side_t` and one, rotated 180 degrees about the vertical axis through Y = `depth / 2`, at the right end.

- [x] **Step 1: Failing tests:** closed solid; envelope 8 x 200 x 248; print fits; rod holes through at (y, z) = (20, 90), (180, 90), (20, 220), (180, 220); joint holes through at (100, 50), (100, 170); key sockets on the inner face at the four key positions, depth 2 + `fit_clearance`; four blind insert holes on the outer face at (50, 75), (150, 75), (50, 175), (150, 175), 6 deep, not through; perimeter and cross ribs do not exceed the envelope; **mirror test:** `interference(side, mirror_about_y_mid(side))` equals the part volume within 0.5 percent.
- [x] **Step 2:** Run `BLENDER tests "test_side.py"`; expect failure.
- [x] **Step 3:** Implement `make_side`. The plate is 5 mm with 3 mm ribs on the outer face to total `side_t`; ribs keep 18 mm clear around rod holes for a fender washer and stay outside the 120 mm charger plate square.
- [x] **Step 4:** Run; expect PASS.
- [x] **Step 5:** Commit `feat: side panel`.

### Task 5: Charger plate

**Files:**
- Modify: `organizer/parts.py`
- Create: `tests/test_charger.py`

**Interfaces:**
- Produces: `make_charger_plate(p: Params)`: local frame with the back of the bosses at x = 0 and the slotted face at x = `charger_boss_h + charger_t`, centred on (y 100, z 125) of the side panel frame.

- [x] **Step 1: Failing tests:** closed solid; envelope 25 x 120 x 120; print fits face down; four bosses at the 100 mm square pattern with 4.5 mm through holes and counterbores from the face; three T-slot tracks: neck probe at face depth outside, channel probe 3 mm below the face and 3 mm off the track axis outside, same offset at face depth inside (captured nut); each track open at one plate edge and closed at the other; the part is unchanged by a 180 degree rotation of the bolt pattern, and the bolt pattern is unchanged by a 90 degree rotation.
- [x] **Step 2:** Run `BLENDER tests "test_charger.py"`; expect failure.
- [x] **Step 3:** Implement `make_charger_plate`.
- [x] **Step 4:** Run; expect PASS.
- [x] **Step 5:** Commit `feat: charger plate`.

### Task 6: Assembly checks and build script

**Files:**
- Create: `build.py`, `organizer/assembly.py`, `tests/test_assembly.py`, `tests/test_build.py`

**Interfaces:**
- Consumes: all `make_*`, `geo.*`, `loads.safety_factors`.
- Produces: `assembly.assemble(p, modules: int = 2, chargers: int = 1) -> dict[str, ob]` (keys `hanger_0..`, `shelf_0..`, `side_l`, `side_r`, `charger_0..`, `tool_0..`, `rod_0..3`); `assembly.check(p, objs) -> list[str]` (empty when sound); `make_tool_dummy(p)` and `make_rod_dummy(p, modules)`.
- Produces CLI: `BLENDER build.py -- [OUT_DIR] [--modules N]`; exit 0 and `out/result.json` on success.

- [x] **Step 1: Failing tests** in `tests/test_assembly.py`: `check` returns `[]` for defaults at 1, 2 and 4 modules; a tool dummy bears on each strip by at least 10 mm (`(tool_body_w - slot_w) / 2 >= 10`); no interference above 1 mm3 between any tool and its module, its neighbor tool, the rods, or a wall plane at Y = 0; rods (7.94 mm cylinders) pass through every module and both panels without interference; right side panel key sockets align with module key cones; `check` reports a problem naming the part when a part is replaced with an open mesh, when `replace(p, tool_body_h=90)` is used, and when a module is shifted 2 mm in Z.
- [x] **Step 2: Failing tests** in `tests/test_build.py` (run `build.py` in a subprocess into a temp dir): success writes `hanger_2bay.stl`, `shelf_2bay.stl`, `side_panel.stl`, `charger_plate.stl`, `fit_test_slice.stl`, `tool_organizer.blend`, `preview.png`, `preview_section.png`, `result.json`; each STL re-imports as a closed mesh resting on z = 0 within 250 x 250 x 250; `result.json` contains `safety_factors` and per-part `print_size` and `volume_cm3`; with the environment variable `ORGANIZER_FORCE_FAIL=1` the build exits non-zero and the output directory contains no `.stl`, including when STL files from an earlier run were present.
- [x] **Step 3:** Run both; expect failure.
- [x] **Step 4:** Implement `assembly.py` and `build.py`. Export to a temp directory and move into place only after every check passes; remove stale STL/3MF first. 3MF via Bambu Studio CLI when `/Applications/BambuStudio.app` exists (same call as the reference project), skipped otherwise. `preview.png`: assembled 4-bay unit with two tool dummies, three-quarter view. `preview_section.png`: section at X = 50 through one loaded bay.
- [x] **Step 5:** Run both test files, then the full suite `BLENDER tests`; expect PASS.
- [x] **Step 6:** Run `BLENDER build.py`; open `out/preview.png` and `out/preview_section.png` and confirm they show the unit described in the spec's assembly sketch.
- [x] **Step 7:** Commit `feat: assembly checks and build`.

### Task 7: CADCraft drawings

**Files:**
- Create: `organizer/drawings.py`, `drawings.py` (runner), `tests/test_drawings.py`

**Interfaces:**
- Consumes: `Params` only. No `bpy` import, so it also runs under system `python3`.
- Produces: `drawings.sheets(p, modules=2) -> dict[str, list[str]]` mapping sheet name (`front_elevation`, `side_section`, `hanger_2bay`, `shelf_2bay`, `side_panel`, `charger_plate`) to CADCraft command-line script lines; `python3 drawings.py [OUT_DIR]` writes `drawings/<sheet>.scr`, then runs `cadcraft-cli run --metric --script-file <sheet>.scr --save <sheet>.dxf --export <sheet>.pdf` per sheet.

- [x] **Step 1: Spike.** Run `cadcraft-cli commands dim` and `cadcraft-cli run --metric --script 'rectang 0,0 200,105' --script 'dimlinear 0,0 200,0 100,-15' --save /tmp/x.dxf --export /tmp/x.png` variants until a rectangle with one linear dimension renders. Record the working syntax for `line`, `rectang`, `circle`, `dimlinear`, `text` and layer selection in a comment at the top of `organizer/drawings.py`. If dimensions cannot be scripted, draw dimension text and extension lines with `line` and `text`.
- [x] **Step 2: Failing tests:** every sheet is non-empty; `front_elevation` contains a rectangle for each module and each side panel and its overall-width dimension reads `module_w * modules + 2 * side_t` (416); `hanger_2bay` contains slot edges at x = 30, 70, 130, 170 and dimensions for `slot_w`, `bay_pitch`, `hanger_h`, `floor_t`; `side_panel` contains circles at the four rod positions with diameter `rod_d`; changing `slot_w` to 44 changes the emitted slot coordinates; an end-to-end test (skipped when `cadcraft-cli` is absent) runs the runner and asserts each `.dxf` and `.pdf` exists and `cadcraft-cli info <sheet>.dxf` reports a non-zero entity count.
- [x] **Step 3:** Run `python3 -m unittest tests.test_drawings`; expect failure.
- [x] **Step 4:** Implement both files. Views: front elevation of the unit; side section through a bay with the tool dummy outline; one orthographic sheet per part in print orientation with overall and feature dimensions.
- [x] **Step 5:** Run tests; expect PASS. Run `python3 drawings.py`, export `front_elevation` to PNG and inspect it.
- [x] **Step 6:** Commit `feat: CADCraft drawings` (commit `drawings/*.dxf` and `*.pdf`).

### Task 8: README and final verification

**Files:**
- Create: `README.md`
- Modify: `tasks/todo.md` (review section)

- [x] **Step 1:** Write `README.md`: purpose; requirements; build and test commands; output table; parameter table; print settings and orientation per part (from the spec); bill of materials as a function of module count with the 4-bay example; assembly steps (inserts, keys, tier bolts, rods, side panels, wall screws, charger plate); the load calculation with the numbers from `out/result.json`; the fit-test-slice procedure and which parameters to change if a tool does not fit (`slot_w`, `bay_pitch`).
- [x] **Step 2:** Run the full suite and a clean build (`rm -rf out && BLENDER build.py`); confirm exit 0 and that the README's numbers match `out/result.json`.
- [x] **Step 3:** Open `out/tool_organizer.3mf` plate list with the Bambu Studio CLI slice-info command used in the reference project, or confirm the file lists five objects; record the result.
- [x] **Step 4:** Add a review section to this file: what was built, checks run with their output, deviations from the spec, open assumptions (slot width and pitch are unmeasured against real tools).
- [x] **Step 5:** Commit `docs: README and review`.

## Review

### What was built

A parametric Blender-Python generator for a modular, wall-mounted cordless tool organizer. `organizer/params.py` holds every dimension, `organizer/loads.py` the strength calculations, `organizer/parts.py` the five printed parts (hanger module, shelf module, side panel, charger plate, fit-test slice), `organizer/assembly.py` the assembled unit and its checks, and `build.py` the export. `drawings.py` and `organizer/drawings.py` write six CADCraft sheets (DXF and PDF). `README.md` documents build, parameters, print settings, bill of materials, assembly, loads and limits.

### Checks run

- Full suite: `BLENDER tests/run_tests.py`

  ```
  Ran 106 tests in 274.289s
  OK
  exit 0
  ```

  No warnings in the output. Wall time 4:36.
- Clean build: `rm -rf out && BLENDER build.py`, exit 0, 57.6 s. Output lines:

  ```
  hanger_2bay        202.0 x  105.0 x  200.0      720.4
  shelf_2bay         202.0 x  130.0 x  200.0      759.5
  side_panel         200.0 x  248.0 x    8.0      262.4
  charger_plate      120.0 x  120.0 x   25.0      141.1
  fit_test_slice     100.0 x   39.0 x   20.0       12.4
  floor_strip      44.2
  top_shelf        51.1
  back_wall       782.7
  ```

  `result.json`: `rod_tension_n` 111.15, `three_mf` true. The README figures were taken from `result.json` and `organizer/loads.py` and match.
- 3MF inspection without Bambu Studio's GUI: `unzip -l out/tool_organizer.3mf` lists 18 entries, including `3D/3dmodel.model`, four files `3D/Objects/object_1.model` to `object_4.model`, `Metadata/model_settings.config`, `Metadata/slice_info.config` and plate images. `3D/3dmodel.model` declares 4 objects (ids 2, 4, 6, 8), 4 components and 4 build items. `model_settings.config` names them `hanger_2bay.stl`, `shelf_2bay.stl`, `side_panel.stl` and `charger_plate.stl`. Each object file holds one mesh (4002, 6776, 4758 and 5328 vertices). The 3MF therefore holds four objects, not five: `build.py` bundles the four assembly parts and leaves `fit_test_slice.stl` out as a standalone file.

### Deviations from the original plan

- Three tie rods are installed instead of four: shelf tier back and front, hanger tier back. The hanger tier front rod hole stays in every part and is left empty, because a rod there would cross the bay openings.
- Top shelf thickness is 6 mm (plan: 5 mm).
- The stand-in tool body is 185 mm long, with its rear at Y = `depth - floor_lip_h`.
- Wall screws are in the shelf tier only. The hanger tier has no wall slots.
- The top shelf deflection model was corrected to the plate alone: the ribs run along Y, perpendicular to the X span, so they are not counted as stiffeners.
- The 3MF holds four parts; the fit-test slice is not in it.
- The README specifies M4 x 25 screws for the charger plate, from the geometry (15 mm boss + 10 mm plate - 4.5 mm counterbore = 20.5 mm before the insert), where `docs/design.md` lists M4 x 12. The README specifies M5 x 20 and M5 x 16 bolts with nuts, from the stack thickness, where the design lists M5 x 16 with heat-set inserts. The parts carry through-holes for the M5 joints, not insert holes.
- `organizer/loads.py` applies the cubby load once per bay (222.3 N per module, 22.2 N m overturning moment). `docs/design.md` assumes one cubby per module (35 lb, about 16 N m). The code value is the more conservative; the README states the code value.

### Open assumptions

- `slot_w` (40 mm) and `bay_pitch` (100 mm) come from typical handle and battery dimensions. They have not been measured against specific tools. The first print is `out/fit_test_slice.stl`.
- The bay accepts a tool body up to 192 mm long (lip to back wall inner face); 185 mm is the stand-in length.
- Charger keyhole spacing is unmeasured; the T-slot tracks make it irrelevant.
- The load model is closed-form and has not been checked by physical test or finite-element analysis.
- Bolt and screw lengths in the README follow from part thicknesses and have not been confirmed on a printed assembly.

### Final fix wave

Changes:

- Rod clearance hole `rod_d` 9.0 mm (0.53 mm radial clearance on the 5/16 in rod). Rod dummies stay 7.94 mm.
- Side panel key sockets: 45 degree cone with a flat top, 2.8 mm deep (`side_socket_extra` 0.8), mouth 10.4 mm, flat top 4.8 mm. A plain cone socket fails the overhang rule on the bed face. Module end-wall sockets unchanged.
- Load model: one shelf cubby per module (155.6 N per module); back-wall pull-off over the section joining the shelf back wall to the shelf module (3300 mm^2). `validate()` compares `unit_h` with `side_h`; every branch has a failing-input test.
- Checks: every part must be one connected shell; an overhang scan in print orientation allows only flat bridges of 10 mm or less and horizontal round holes of 6 mm or less. The fit-test slice now runs the full tier height so it is one piece.
- `build.py` removes every earlier output (STL, 3MF, `result.json`, previews, `.blend`) before building; a failed build leaves none.
- `geo.bbox`, `geo.delete`, `geo.bvh_tree` public; assembly keys `side_neg_x` / `side_pos_x`.
- Drawings: stand-in tool in `side_section` from `Params.tool_yz` (the assembly's boxes); charger notes clear of the 100 mm dimension; end-view labels from Params; insert positions dimensioned on `side_panel`; handedness note on `front_elevation`.
- README and `docs/design.md`: hardware (M5 x 20 and M5 x 16 with nuts and washers, short M4 inserts, fender washer size, bit extension), limits, charger mounting, rod nut tightening, numbers from `out/result.json`.

Full suite: `BLENDER tests/run_tests.py`

```
Ran 125 tests in 307.213s
OK
exit 0
```

Clean build: `rm -rf out && BLENDER build.py`, exit 0, 42.4 s:

```
hanger_2bay        202.0 x  105.0 x  200.0      720.1
shelf_2bay         202.0 x  130.0 x  200.0      759.2
side_panel         200.0 x  248.0 x    8.0      262.0
charger_plate      120.0 x  120.0 x   25.0      141.1
fit_test_slice     100.0 x  105.0 x   20.0       29.4
floor_strip     44.2
top_shelf       51.1
back_wall      848.3
```

`result.json`: `rod_tension_n` 77.8, `three_mf` true.
