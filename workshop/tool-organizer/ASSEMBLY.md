# Tool Organizer: Assembly

Printed parts are in [`stl/`](stl/). Print settings are in the [README](README.md#printing).

## Bill of materials

Symbols: m = module count; unit width = 200 m + 16 mm (two 8 mm side panels).

| Item | Quantity | Four-bay unit (m = 2) |
|---|---|---|
| Hanger module | m | 2 |
| Shelf module | m | 2 |
| Side panel | 2 | 2 |
| Threaded rod, 5/16"-18 (or M8) | 3, each 200 m + 16 + 30 mm | 3 at 446 mm |
| Nut, 5/16"-18 (or M8) | 6 | 6 |
| Fender washer for the rod, 5/16 in x 1-1/4 in (outside diameter 35 mm or less), or M8 x 32 | 6 | 6 |
| M5 x 20 bolt, nut and two washers: panel joints and module joints | 2 m + 2 | 6 |
| M5 x 16 bolt, nut and two washers: tier joints | 2 m | 4 |
| #10 wood screw with washer, 2-1/2 in | 2 per stud spanned | 2 or 4 |
| M4 short heat-set insert, 4 mm long, per charger plate | 4 | 4 |

Notes:

- Rod length is the unit width plus about 30 mm for nuts and washers: 246, 446, 646 and 846 mm for one to four modules. A 36 in (914 mm) rod covers up to four modules (eight bays).
- Three rods are installed: shelf tier back, shelf tier front, hanger tier back. The hanger tier front rod hole is left empty. A rod there would cross each bay opening just above the tool and limit tool height.
- Fender washers seat in the 36 mm rib-free circle around each rod hole; a washer of more than 35 mm outside diameter does not fit.
- Panel joints: one M5 bolt per tier at each side panel (`panel_joint_holes`, 2 per panel, 4 per unit). Module joints: one M5 bolt per tier at each interface between adjacent modules, 2 per interface, 2 (m - 1) per unit. Tier joints: 2 per module (`tier_joint_holes`), 2 m per unit. M5 totals: 4 + 2 (m - 1) + 2 m = 4 m + 2 bolts, so 10 for m = 2.
- M5 bolt lengths follow from the clamped stack plus one washer under the head, one under the nut (1 mm each) and the nut (4 mm). Panel joints: the side panel is the 5 mm plate at the joint holes (`side_plate_t`), plus the 5 mm end wall: 10 mm. Module joints: two 5 mm end walls: 10 mm. Both take M5 x 20 (10 + 2 + 4 = 16 mm, 4 mm of thread past the nut). Tier joints: 4 mm hanger top plus 4 mm shelf floor: 8 mm, M5 x 16 (8 + 2 + 4 = 14 mm, 2 mm past the nut).
- Hardware is not modeled in the assembly. A change to the joint-hole or charger parameters is not checked for clashes with bolts, nuts or washers.
- Wall screws: two per stud (one in each slot row), into every stud the unit spans. A one-module unit uses one stud. Slots run the full module width at 25 mm pitch, so a stud at any position can be reached.
- Charger plate, per plate: 4 M4 short heat-set inserts, 4 mm long (5.6 mm hole, 6 mm deep, 2 mm of material behind it in the 8 mm panel); the common 8 mm insert does not fit. 4 M4 x 25 socket head screws, 2 M4 square nuts (DIN 562), 2 M4 x 8 or M4 x 10 pan-head screws for the charger keyholes. The 25 mm screw length is set by the geometry: 15 mm boss plus 10 mm plate, less the 4.5 mm counterbore, leaves 20.5 mm before the insert.
- Keyhole screw length: the square nut sits in a channel whose floor is 4.8 mm below the plate face (2 mm skin plus 2.8 mm channel). With the screw tip on the channel floor, the head stands 3.2 mm off the face for M4 x 8 and 5.2 mm for M4 x 10. Choose the length that suits the depth of the charger's keyholes.
- Tools: a driver bit extension of at least 200 mm (8 in) for the wall screws (see Assembly step 7); a soldering iron with an M4 insert tip.

## Coordinate convention

The model frame is right-handed: X is width, Y runs from the wall (Y = 0) to the front (Y = `depth`), Z is up (Z = 0 at the underside of the hanger floor). Facing the unit, +X points to the viewer's left.

Consequences for assembly:

- The key cones are on the +X end wall of each module, which is the viewer's left side. The sockets are on the -X end wall, the viewer's right side.
- Each module's cones seat in the next module's sockets toward +X, and the last module's cones seat in the sockets of the panel at the +X end (`side_pos_x`, the viewer's left panel).
- The panel at the -X end (`side_neg_x`, the viewer's right panel) is the same part turned 180 degrees about the vertical axis. It receives no cones.
- Stand-in tools are numbered `tool_0`, `tool_1`, ... from the -X end (the viewer's right).
- Build the row from the viewer's right toward the viewer's left.

## Assembly

Insert order follows the coordinate convention above.

1. If a charger plate is used, press the four M4 short heat-set inserts (4 mm long) into the blind holes on the outer face of the side panel with a soldering iron. The holes sit in full-thickness 14 mm bosses with 2 mm of material behind them. Press slowly, and check that the inner face of the panel stays flat behind each insert.
2. Stack each shelf module on a hanger module. The tier joint holes line up through the hanger top and the shelf floor. Fit the two M5 x 16 bolts with a washer under each head and nut, heads under the hanger top and nuts in the cubby, so the bolt tails stand up into the cubby and clear of the tool.
3. Join the stacks side by side. Each stack's +X end wall carries four key cones that seat in the sockets on the next stack's -X end wall. Fit one M5 x 20 bolt per tier, with a washer under the head and the nut, through the aligned holes in the touching end walls, reaching the heads and nuts from inside the bays.
4. Fit the side panel at the -X end (the viewer's right) with an M5 x 20 bolt and two washers per tier, head on the panel's outer face and nut inside the bay. This panel has no key engagement; the rods and joint bolts locate it.
5. Pass the three rods through the rod holes of the whole row. Press the side panel at the +X end (the viewer's left) onto the last module's cones, align it on the rods, and fit its two M5 x 20 bolts.
6. Put a fender washer and nut on each rod end, outside the side panels. Snug the nuts evenly by hand until the row is rigid; do not torque them. Re-check them after a week, because PETG creeps under sustained clamping load. The rods turn the row into one beam; rigidity does not depend on the wall.
7. Hold the unit against the wall and mark the studs it spans. Drive two #10 screws with washers per stud through the back-wall slots of the shelf tier, one per slot row. The driver reaches the slots through the open cubby from the front, past the front shelf rod; the slots are about 195 mm behind the front edge, so a bit extension of at least 200 mm (8 in) is needed. Where there is room at one side of the unit to slide the front shelf rod in afterwards, the wall screws can be driven before that rod is fitted. The hanger tier has no wall screws: its back wall bears on the wall in compression.
8. For a charger, place the plate on the side panel on its four bosses and fix it with four M4 x 25 screws. The pattern is square, so the plate mounts in any of four rotations 90 degrees apart. Choose the rotation from the charger's keyholes: both keyhole screws go in one track, so the tracks run in the direction the keyholes are spaced. For keyholes one above the other, mount the plate with the tracks vertical and the open ends up, so the square nuts cannot slide out. For keyholes side by side, mount it with the tracks horizontal. Slide two M4 square nuts into one T-slot track from its open end, thread an M4 x 8 or M4 x 10 pan-head screw (see Bill of materials) into each nut, set the two screws at the spacing of the charger's keyholes, tighten them to leave the head standing off the face, and hang the charger on them. The three tracks are 30 mm apart; the middle track centers the charger on the plate. A unit carries up to two charger plates, one per side panel.
