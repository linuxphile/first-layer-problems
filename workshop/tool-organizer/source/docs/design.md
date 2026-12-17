# Modular Cordless Tool Organizer: Design

Date: 2026-12-13.

## Intent

A wall-mounted, 3D-printed organizer for cordless drills and impact drivers, modeled on a common plywood shop cabinet: a row of slotted bays that tools hang in, an enclosed shelf tier above for batteries and fastener boxes, and an open top shelf. The printed version is modular in width. The two side panels are the same part at any width, and the width grows by adding identical row modules between them.

The primary tools are DeWalt 20V MAX. The organizer must also hold the equivalent Milwaukee M18, Ryobi 18V ONE+, Makita 18V LXT and Ridgid 18V tools without a brand-specific part.

## Goals

- Hold a drill or impact driver with a 5 Ah battery (about 5 lb) in every bay indefinitely without sag or creep.
- Assemble into one rigid unit at any supported width. Rigidity does not depend on the wall.
- Every part prints on a Bambu Lab P1S (256 x 256 x 256 mm) without supports.
- One side panel part serves as both the left and the right side.
- An optional mount for battery chargers on the outside of a side panel.
- A parametric build: bay pitch, slot width, depth, tier heights and module bay count are parameters.

## Non-goals

- Battery-rail clips that engage a specific brand's battery interface.
- Holders for circular saws, reciprocating saws or other large tools. A second top-shelf tier or tall-tool bay can follow later.
- Cable management or integrated power strips.

## Anti-goals

- A design that needs a plywood backer or wooden shelf to be sound. The unit is printed parts plus common hardware.
- A design that puts a primary load across layer lines without a calculated safety factor of at least 10 against PETG interlayer strength.
- Brand-specific geometry anywhere in the tool bays.

## Constraints

- Printers available: Bambu Lab P1S (256 mm cube) and Anycubic Kobra S1 Max (larger bed). The P1S is the limiting envelope. Parts leave at least 3 mm margin per axis.
- Material: PETG throughout. PETG-CF is optional for the hanger modules.
- Tools: CADCraft CLI (`cadcraft-cli`) for dimensioned 2D drawings. It has no confirmed solid extrusion or mesh export, so Blender 4.3 headless (`/Applications/Blender.app/Contents/MacOS/Blender --background --python`) generates the solids and exports the meshes.
- Units: millimeters in the model. US customary hardware (5/16"-18 rod, #10 wood screws) because it is stocked locally; metric equivalents are noted.
- Project location: `~/Projects/tool-organizer`, following the layout of `~/Projects/headphone-lamp` (parameter module, build script, tests, `out/`, README).

## Approaches considered

**A. Full-height columns.** One part per bay, about 100 mm wide, containing its slice of every tier. One part design. Rejected: the shelf tier gets a partition every 100 mm, which fits batteries but not fastener boxes or chargers.

**B. Separate rows between common side panels (selected).** A hanger module and a shelf module of equal width stack in two tiers between two identical side panels. Shelf cubbies are a full module wide, and each part prints in its strongest orientation. Costs more part designs than A.

**C. Printed brackets carrying a plywood shelf.** Strongest per gram of filament. Rejected: it is not a printed organizer.

Approach B is used. The side panels are the same part at every width, and the row module sets the minimum bay count.

## Design

### Assembly

```
front view, 4-bay unit (2 modules wide)

 S |                top shelf (open)                | S
 I |------------------------+-----------------------| I
 D |      shelf module      |      shelf module     | D
 E |     (one open cubby)   |    (one open cubby)   | E
   |------------------------+-----------------------|
 P |  hanger module         |  hanger module        | P
 A |  bay   |   bay         |  bay   |   bay        | A
 N |__  ____|____  ____   __|__  ____|____  ____  __| N
 E    slot       slot          slot       slot        E
 L                                                    L
```

- Bay pitch 100 mm. Module width 200 mm (two bays). The minimum unit is one module wide: two drill bays.
- Overall depth 200 mm. Overall height at most 250 mm.
- One stack is supported: hanger tier below, shelf tier above. Hanger-only units, double hanger tiers and mixed rows are out of scope, so the side panel has one hole pattern.
- Tier heights are fixed first (hanger about 105 mm, shelf about 130 mm). The side panel end stop takes whatever remains under the 250 mm print limit, about 12 mm.
- Unit width = 200 mm x module count + two side panel thicknesses.
- The top surface of the shelf tier is the open top shelf. The side panels rise above it as end stops.

### Hanger module

A closed frame two bays wide: back wall, top wall, two end walls, one center divider, and a slotted floor.

- Slot width 40 mm, open at the front, 110 mm deep, with a rounded closed end. The tool goes in chuck first, toward the wall, as in the reference cabinet. The handle slides into the slot and the tool rests on the floor strips by its motor housing, with the handle 20 to 70 mm behind the front edge. 40 mm matches the 1-1/2 in slot common in plywood versions; it is a parameter.
- Floor strips are 60 mm wide under the center divider and 30 mm wide at each end wall. Floor thickness 6 mm. Each strip is attached along its full depth to the wall above it, so the tool load bends a 30 mm overhang rather than a long cantilever.
- A 3 mm raised lip at the front edge of each floor strip keeps a tool from walking forward.
- Clear bay height about 95 mm.
- Print orientation: on its back wall. The front elevation is the layer cross-section, extruded 200 mm in Z. Every wall is vertical on the bed, so there are no supports, and the tool load is carried within layers.

### Shelf module

The same frame as the hanger module without the divider or slots: one open-front cubby about 190 mm wide, 120 mm high and 195 mm deep. Its top wall is 6 mm thick with ribs underneath, because it is the top shelf. Same print orientation.

Design loads per module: 5 lb per tool bay, 15 lb in the shelf cubby, 10 lb on the top shelf, 35 lb in total.

A shelf module partitions the shelf tier every 200 mm. A three-bay (300 mm) variant of both modules is a parameter change and prints on the Kobra S1 Max only.

### Side panel

A flat ribbed plate about 200 x 250 x 8 mm, printed flat. The hole pattern is symmetric front to back, so the same part serves the left and right ends. It carries:

- clearance holes for the tie rods,
- bolt holes into the end walls of the hanger and shelf modules,
- a square pattern of four threaded-insert positions on the outer face for the charger plate.

### Joining

Three mechanisms, each covering a different load:

1. **Tie rods.** Three 5/16"-18 (or M8) threaded rods run through every module and both side panels: two in the shelf tier, near its top-back and top-front corners, and one in the hanger tier near its top-back corner. The hanger tier has a front rod hole as well, because the side panel hole pattern is symmetric, but no rod is installed there: it would cross the bay openings and limit tool height. The front shelf rod crosses the cubby opening with its centre 9 mm below the underside of the top wall. Nuts and fender washers on the outside of the side panels clamp the row into one beam. Rod holes are 9.0 mm and teardrop-shaped for the print orientation. A 36 in rod covers up to four modules (eight bays).
2. **Printed keys.** Mating end walls carry alignment cones and sockets so floors and fronts line up before the rods are tightened. The tier interface (hanger top to shelf floor) has no keys: the M5 tier bolts, the rods and the side panels locate the tiers.
3. **Wall screws.** The back wall of every shelf module has two rows of horizontal slots for #10 wood screws across its full width, about 75 mm apart, so a stud at any position can be reached with a driver through the open cubby. The front shelf rod sits in front of the slots, so the driver needs a bit extension of at least 200 mm (8 in), or the front shelf rod is fitted after the wall screws where there is room at one side to slide it in. The hanger tier has no wall screws: a tool's chuck faces its back wall, and the tie rods block driver access near its top. The hanger back wall bears on the wall in compression. Because the rods make the unit a beam, screws go wherever studs fall; not every module needs a stud. A one-module unit mounts to one stud with a screw in each row. Wider units use every stud they span, two screws per stud.

The overturning moment of the load pulls the frame off its back wall across layer lines. At the design load this is about 16 N·m per module, under 0.1 MPa over the section that joins the shelf back wall to the shelf module, which is accepted under the layer-adhesion rule above. The calculation is recorded in the README.

### Charger plate (optional)

A plate 120 x 120 x 10 mm that bolts to the outer face of either side panel on the square four-bolt pattern, so it can be mounted in any of four rotations 90 degrees apart. It sits between the rod ends, centered front to back, on four bosses 15 mm tall, so its face stands proud of the rod nuts and bolt heads and a charger wider than the plate clears them. Its face has parallel T-slot tracks that hold M4 square nuts. Two M4 screws set at any spacing along one track engage the keyhole slots on the back of a charger; the plate is rotated so the tracks run in the direction the keyholes are spaced. This avoids designing around one charger's keyhole spacing. A side panel carries one charger plate; a unit carries up to two.

### Materials and print settings

- PETG, 0.4 mm nozzle, 0.24 mm layers, 5 perimeters, 25 percent gyroid infill as the baseline.
- PETG-CF is recommended for hanger modules if a hardened nozzle is fitted: it is stiffer and creeps less, and the hanger's print orientation keeps its weaker layer adhesion out of the load path. Side panels stay in plain PETG for toughness around the rod and bolt holes.
- Rough filament estimate: about 500 g per module and 250 g per side panel at the baseline settings (solid volumes are about 720 cm3 and 260 cm3). A four-bay unit is about 2.5 kg. The slicer figure governs.

### Hardware (four-bay unit)

- 3 x 5/16"-18 threaded rod cut to about 450 mm, 6 nuts, 6 fender washers 5/16 in x 1-1/4 in (outside diameter 35 mm or less) or M8 x 32.
- M5 bolts with nuts and washers through round 5.5 mm holes; no M5 inserts. M5 x 20 at panel and module joints (10 mm stack), M5 x 16 at tier joints (8 mm stack): 6 and 4 for a four-bay unit.
- #10 x 2-1/2" wood screws with washers for the wall, and a driver bit extension of at least 200 mm (8 in).
- Per charger plate: 4 x M4 short heat-set inserts (4 mm long), 4 x M4 x 25 socket head screws, 2 x M4 square nuts, 2 x M4 x 8 or M4 x 10 pan-head screws.

## Deliverables

- `out/*.stl`: one file per part in print orientation: `hanger_2bay`, `shelf_2bay`, `side_panel`, `charger_plate`, plus `fit_test_slice`, a 20 mm deep slice of one hanger bay front at full tier height, in one piece.
- `out/tool_organizer.3mf`: the parts as one Bambu Studio project, when Bambu Studio is installed.
- `out/preview.png` and a section view of one loaded bay.
- `drawings/`: CADCraft DXF and PDF: front elevation, side section, and one dimensioned sheet per part.
- `README.md`: build command, parameters, print settings, bill of materials, assembly steps.

## Verification

The build fails if any of these is false. It removes every earlier build output (STL, 3MF, `result.json`, previews, `.blend`) from the output directory before it starts and writes new outputs only after every check passes, so a failed build leaves none:

- every part is one closed manifold solid (a single connected shell),
- every part prints without supports in its print orientation: no downward-facing surface more than 45 degrees from vertical except flat bridges of 10 mm or less and horizontal round holes of 6 mm or less,
- every part fits 250 x 250 x 250 mm in print orientation,
- no two parts overlap in the assembled position,
- a stand-in drill seats chuck-in in every bay without touching its neighbor, the tie rods or the wall, and bears on each floor strip by at least 10 mm. Stand-in: body 185 mm long, 65 mm wide, 75 mm tall; handle neck 38 mm wide and 50 mm long, starting 20 mm from the rear of the body; battery 90 mm wide and 130 mm long below the slot,
- rod holes are collinear across hanger module, shelf module and side panel,
- the side panel is identical to its own front-to-back mirror image.

A hand calculation of floor-strip bending stress, top-shelf bending stress, rod tension and back-wall pull-off at the design loads is recorded in the README. Required safety factor: 5 against PETG yield within layers, 10 across layers.

## Left to the builder

- Exact rib layout, fillet radii and chamfers.
- Number and position of M5 joints, and the form of the alignment keys.
- T-slot profile dimensions and insert hole sizes, including print tolerances.
- Whether CADCraft drawings are generated from the same parameter module as the Blender build or drawn from exported outlines.
- Test structure.

## Open assumptions

- The 40 mm slot and 100 mm pitch are from typical handle and battery widths, not from measurements of the owner's tools. The first print should be a 20 mm deep test slice of one bay to check fit before a full module is printed.
- Charger keyhole spacing is unmeasured; the T-slot plate is designed to make it irrelevant.

## Coordinate convention

The model frame is right-handed with Y from the wall toward the front and Z up, so +X points to the viewer's left when facing the unit. Key cones are on the +X end wall of each module. `side_pos_x` is the panel at the +X end, the viewer's left; `side_neg_x` is at the -X end, the viewer's right.
