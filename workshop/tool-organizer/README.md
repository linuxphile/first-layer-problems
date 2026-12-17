# Modular Cordless Tool Organizer

A wall-mounted, 3D-printed organizer for cordless drills and impact drivers. A row of slotted bays holds the tools by the body, with the handle and battery hanging through the slot. An enclosed shelf tier above holds batteries and fastener boxes, and its top is an open shelf. Width is modular: two identical side panels enclose any number of identical two-bay modules. A plate on either side panel mounts a battery charger.

![Assembled four-bay unit with two tools loaded](preview.png)

Section through one loaded bay, wall on the left:

![Section through one bay](preview_section.png)

## Status

Designed and checked in software. Not yet printed.

- The build passes its checks: closed solids, print volume, overhangs, interference between parts, a stand-in drill seated in every bay, and load safety factors. The test suite (125 tests) passes.
- The strength figures are closed-form hand calculations, not test results.
- The slot width (40 mm) and bay spacing (100 mm) come from typical handle and battery dimensions. They have not been measured against real tools. Print `stl/fit_test_slice.stl` first and try each tool in it before printing a full module.
- Charger keyhole spacing is unmeasured; the charger plate uses sliding T-slot tracks so that the spacing is adjustable.
- Bolts, nuts and washers are not modeled in the interference check.

## Why

The drills hung on a pegboard over the workbench. Their accessories ended up everywhere and were frequently misplaced. The chargers were on the same pegboard and awkward to reach.

The reference was a common plywood wall cabinet: a row of slotted bays that the drills hang in, an enclosed shelf above, and an open shelf on top. Three printers, AI assistants and scriptable CAD tools made printing it more convenient than cutting plywood. Buying a rack was not considered for long: building it is the point, and a level of self-sufficiency is never a bad thing.

The organizer goes on the wall over the workbench. The requirements that shaped it:

- Sturdy enough for drills and impact drivers with batteries attached.
- Not specific to one brand. The tools on hand are DeWalt 20V; the slot and bay geometry is generic, intended to fit Milwaukee, Ryobi, Makita and Ridgid 18 V class tools as well.
- Modular width, for two reasons: the unit can grow as tools are added, and anyone else can build it at the width their wall allows. The side panels are the same part at any width, and the minimum unit is one two-bay module.
- Structurally sound once assembled. Threaded rods run the full width and clamp the modules and side panels into one beam, so rigidity does not depend on the wall.
- Printable in PETG on a 256 mm bed without supports. PETG-CF is optional for the hanger modules.
- Chargers on the side panels. This puts them within easy reach and keeps charged batteries next to the drills.

The design is published free because the community of builders has given the author plenty, and after an adult lifetime of advocating for open source it was time to give something back.

## Files

Print-ready parts are in [`stl/`](stl/), in print orientation, in millimeters.

| File | Part | Print size (mm) |
|---|---|---|
| `fit_test_slice.stl` | 20 mm slice of one bay front, for a fit check. Print this first | 100 x 105 x 20 |
| `hanger_2bay.stl` | Two-bay hanger module | 202 x 105 x 200 |
| `shelf_2bay.stl` | Shelf module, stacks on a hanger module | 202 x 130 x 200 |
| `side_panel.stl` | Side panel. One part serves both ends | 200 x 248 x 8 |
| `charger_plate.stl` | Optional charger mounting plate | 120 x 120 x 25 |
| `tool_organizer.3mf` | The four parts as one Bambu Studio project, without the fit-test slice | |
| `result.json` | Safety factors and per-part volume from the build | |

Dimensioned drawings (PDF and DXF) are in [`source/drawings/`](source/drawings/).

## Printing

PETG. Baseline settings: 0.4 mm nozzle, 0.24 mm layers, 5 perimeters, 25 percent gyroid infill. No part needs supports.

| Part | Quantity for a four-bay unit | Orientation |
|---|---|---|
| Fit-test slice | 1, first | As exported |
| Hanger module | 2 | On its back wall |
| Shelf module | 2 | On its back wall |
| Side panel | 2 | Flat, inner face down |
| Charger plate | 0 to 2 | Slotted face down, bosses up |

A unit of *m* modules has 2 *m* bays and is 200 *m* + 16 mm wide. It needs *m* hanger modules, *m* shelf modules and two side panels.

Hardware, assembly order and wall mounting: [`ASSEMBLY.md`](ASSEMBLY.md).

Parameters, load calculation, size limits and build commands: [`source/README.md`](source/README.md).

## How an LLM was used

The design was produced in one Claude Code session with Claude Fable 5.2, using Blender 4.3 headless for the solids and `cadcraft-cli` for the drawings. No part was modeled by hand.

1. **Requirements.** The request was a few sentences plus a reference photo of a plywood drill cabinet. Material, module strategy and charger mounting were settled in conversation before the design was written.
2. **Design document.** The agent wrote [`source/docs/design.md`](source/docs/design.md): goals, constraints, the approaches considered and the one chosen. It was approved before any code was written.
3. **Plan.** The agent wrote [`source/docs/plan.md`](source/docs/plan.md), a task list with a failing test for each step. The plan is kept as written and a few of its values were later superseded; the README files and the code are current.
4. **Implementation.** A controller agent handed each task to a separate implementer agent and then to a separate reviewer agent, and sent review findings back for fixes. A final review of the whole branch ran on Claude Opus.
5. **Checks in code.** The build script refuses to write output unless every part is a closed solid, fits the bed, prints without supports and clears every other part, and the load safety factors are met.

Decisions made by a person: the requirements, approval of the design document, and the choice of execution method.

Errors the process caught before anything was printed:

- A tie rod crossed the front of every tool bay. It was visible in the first assembled render and was removed, which left three rods.
- The top shelf sagged 0.95 mm under its design load. Its thickness was raised from 4 mm to 6 mm.
- The first hardware list specified bolts too short to reach their nuts with washers fitted, and heat-set inserts longer than the wall they go into. The final review found both.
- The rod holes were too tight for a 5/16 in rod and were enlarged to 9.0 mm.
- The fit-test slice was two disconnected pieces. A one-shell check was added to the build.

## License

Model files, drawings, renders and documentation: [CC BY 4.0](../../LICENSE-CC-BY-4.0.txt). Generator code and tests: [MIT](../../LICENSE).

This part mounts to a wall and carries load. Use it at your own risk.
