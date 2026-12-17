# Headphone Stand Lamp: Generator

A 3D-printable desk stand for over-ear headphones with a glowing stem. A Blender Python script generates four parts sized around a 60 x 8 mm USB LED puck (Bambu LED Lamp Kit 001 or a clone) and its inline push-button switch.

Design: `docs/design.md`. Base cross-section: `docs/cross-section.svg`.

## Requirements

- Blender 4.3 or later. The commands below use the macOS path.
- Bambu Studio, optional, for the 3MF bundle.

## Build

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --python build.py
```

Output goes to `out/`:

| File | Contents |
|---|---|
| `base.stl`, `stem.stl`, `cradle.stl`, `bottom_plate.stl` | One part each, in print orientation, millimeters |
| `headphone_lamp.3mf` | The four STLs as one Bambu Studio project. Written only when Bambu Studio is installed |
| `headphone_lamp.blend` | Parts in assembled position, plus stand-ins for the puck and switch |
| `preview.png` | Assembled view |
| `preview_section.png` | Section through the base, front on the left |

The STL and 3MF files published with this model in [`../stl/`](../stl/) are a copy of this output for the default parameters.

The build stops with a non-zero exit status and writes nothing if any part is not a closed solid, exceeds the build volume, or overlaps another part or the hardware.

## Tests

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --python tests/run_tests.py
```

## Parameters

All dimensions are fields of `Params` in `lamp/params.py`, in millimeters. Change a default and rebuild.

| Parameter | Default | Meaning |
|---|---|---|
| `puck_d`, `puck_h` | 60, 8 | LED puck diameter and thickness |
| `pocket_clearance` | 1.0 | Diametral clearance around the puck |
| `clip_protrusion`, `clip_w` | 0.7, 6 | Snap tabs that hold the puck down |
| `stem_od`, `stem_wall`, `stem_h` | 70, 1.2, 200 | Glowing tube |
| `base_d`, `base_h` | 136, 34 | Base diameter and height |
| `switch_l`, `switch_w`, `switch_t` | 45.5, 15.5, 12.5 | Inline switch body |
| `button_d` | 5 | Push button diameter. The hole is 1 mm larger |
| `button_offset_x`, `button_offset_y` | 0, 0 | Button position on the switch face, from its center |
| `cable_d` | 4.5 | Width of cable slots and the rear notch |
| `cradle_len`, `cradle_w`, `cradle_r` | 120, 40, 100 | Saddle length, channel width, arc radius |
| `fit_clearance` | 0.2 | Radial clearance of press fits |
| `max_xy`, `max_z` | 256, 236 | Build volume limit applied to every part |

## Printing

0.4 mm nozzle, 0.2 mm layers. No part needs supports.

| Part | Filament | Orientation | Notes |
|---|---|---|---|
| Stem | White | Upright | 3 walls. The wall is 1.2 mm, so there is no infill |
| Base | Opaque | Inverted, top deck on the bed | 15 percent infill |
| Cradle | Opaque | Plug ring on the bed | 15 percent infill |
| Bottom plate | Opaque | Flange on the bed | 15 percent infill |

The STL files are already in these orientations. The 3MF places all four objects in one project; arrange them across plates and assign filaments in the slicer.

## Layout

| File | Role |
|---|---|
| `lamp/params.py` | Dimensions, derived values, validation |
| `lamp/geo.py` | Primitives, booleans, mesh checks |
| `lamp/parts.py` | The four parts and the hardware stand-ins |
| `build.py` | Checks, export, previews |
| `tests/` | Test suite, run inside Blender |

## Assembly

[`../ASSEMBLY.md`](../ASSEMBLY.md).
