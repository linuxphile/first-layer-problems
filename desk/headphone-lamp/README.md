# Headphone Stand Lamp

A desk stand for over-ear headphones with a glowing stem. Four printed parts fit around a 60 x 8 mm USB LED puck (Bambu LED Lamp Kit 001 or a clone) and its inline push-button switch. The cable is used as supplied: no soldering and no cut wires.

![Assembled stand](preview.png)

Section through the base, front on the left:

![Section through the base](preview_section.png)

## Status

Work in progress. This generic design has not been printed. A character version built on the same puck and switch has been printed and is in use.

- The build passes its checks: closed solids, print volume, and no overlap between the parts or with stand-ins for the puck and switch.
- **Known risk: the switch.** The on/off button is pressed through a 6 mm hole in the top of the base. The position, height and travel of the button on the inline switch were assumed, not measured. In the printed Ghostface version, which uses the same switch, a printed plunger did not operate the button reliably; a cutout large enough to press the button directly with a fingertip does work. The 6 mm hole in this design is closer to the first arrangement than the second and has not been tested. Measure the switch and set `button_offset_x`, `button_offset_y` and `button_d` in `source/lamp/params.py` before printing the base, or enlarge the opening.
- Brightness falls off from the bottom of the stem to the top. This is accepted in the design.
- Stability with headphones on the cradle has not been tested.

## Why

The author's son had been borrowing the household's Bose QuietComfort headphones and leaving them wherever he last used them. A pair of Beats of his own did not change the habit. He is also a big fan of the Scream films.

The answer was a gift: a Ghostface headphone stand that lights up, a variation on the MakerWorld and Bambu Lab LED lamp kit projects. The headphones get one place to live, and the stand is something he wants on his desk.

This folder holds the generic design that came first, a plain stand with a glowing stem. The Ghostface version that was printed and given is built on a third-party figure model licensed for personal use only, so it is not published here. Versions based on characters the author's daughters like are planned.

Requirements for the generic design:

- Hold over-ear headphones by the headband without deforming the pads.
- The stem glows. It is ambient light, not a task light.
- Use an off-the-shelf USB LED puck and keep its inline switch as the on/off control on the base.
- No glue. The puck snaps under three tabs and the parts press together.
- No supports in the light path of the stem.
- Every dimension that depends on purchased hardware is a named parameter.

## Files

Print-ready parts are in [`stl/`](stl/), in print orientation, in millimeters.

| File | Part | Filament |
|---|---|---|
| `stem.stl` | Tube, 70 mm diameter, 200 mm tall, 1.2 mm wall | White |
| `base.stl` | Base with puck seat and switch pocket | Opaque |
| `cradle.stl` | Saddle for the headband; caps the stem | Opaque |
| `bottom_plate.stl` | Closes the base and supports the switch | Opaque |
| `headphone_lamp.3mf` | The four parts as one Bambu Studio project | |

Assembled size: about 136 mm in diameter and 285 mm tall.

## Printing

0.4 mm nozzle, 0.2 mm layers. No part needs supports.

| Part | Orientation | Notes |
|---|---|---|
| Stem | Upright | 3 walls. The wall is 1.2 mm, so there is no infill |
| Base | Inverted, top deck on the bed | 15 percent infill |
| Cradle | Plug ring on the bed | 15 percent infill |
| Bottom plate | Flange on the bed | 15 percent infill |

Hardware and assembly steps: [`ASSEMBLY.md`](ASSEMBLY.md).

Parameters and build commands: [`source/README.md`](source/README.md).

## How an LLM was used

The design was produced with Claude Code, using Blender 4.3 headless. No part was modeled by hand.

1. **Design document.** The agent wrote [`source/docs/design.md`](source/docs/design.md) from a plain-language description: goals, constraints, three approaches and the one chosen. It lists the assumptions it made about hardware it could not measure.
2. **Cross-section review.** The agent drew [`source/docs/cross-section.svg`](source/docs/cross-section.svg) before writing code. Reviewing it led to the three snap tabs that hold the puck when the base is turned over.
3. **Plan and implementation.** The agent wrote [`source/docs/plan.md`](source/docs/plan.md), a task list with a failing test for each step, and implemented it as a parametric generator.
4. **Checks in code.** The build script refuses to write output unless every part is a closed solid, fits the bed and clears the other parts and the hardware stand-ins.

Changes the planning step made to the first design are listed at the end of the design document: the puck seat became a through bore so the switch and USB plug can pass, and the cradle gained a 45 degree flare so that it prints without supports.

The limit of this method is visible in the Status section. The agent cannot measure a purchased part, so the switch dimensions are assumptions until someone puts calipers on it.

## License

Model files, renders and documentation: [CC BY 4.0](../../LICENSE-CC-BY-4.0.txt). Generator code and tests: [MIT](../../LICENSE).

The LED puck is a purchased part and is not covered by this license.
