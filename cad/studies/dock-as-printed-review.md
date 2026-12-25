# The docks as printed: findings (lite-91, 2026-12-21; reworked 2026-12-22; test piece printed 2026-12-23)

**Don't print a dock from the STLs in this repo.** None of lite-91's 15 keyslots holds its hook (finding 1). The fix below was proved on
a test piece (2026-12-23) and is in the model from lite-92 ([`lite92_docks.py`](../passes/lite92_docks.py)). The repo's STLs
follow when one whole dock has been printed and has held a real head.

## The test piece, printed (2026-12-23)

| Hole | Drawn as | Screw on its standoff | Magnet | Support |
| --- | --- | --- | --- | --- |
| **1** | the proposal | **best fit** | **held** | came out, clean |
| 2 | 0.1 wider each side (hex +0.2 across flats) | too loose | not held | came out, clean |
| 3 | 0.2 wider each side (hex +0.4) | too loose | not held | came out, clean |
| 4 | as 1, but no support | too loose | not held | none; ragged at the bed face |

- **Decided by the owner:** the keyslot, the hex and the supports stay as proposed, with one 6x3 magnet per hole.
- **The three supports came out with a finger, no pliers.** The first whole dock has to confirm it: its tubes are taller
  (about 11.5 mm; the test piece is 8 mm thick).
- Hole 4 is drawn exactly like hole 1, so its loose fit comes from the print. The cause isn't known.
- A second magnet would fit behind the first at front-top and rear-bottom, but not at rear-top. Nothing was changed for it.

The first proposal (2026-12-21) added clearances and walls as plain numbers. The owner sent it back: it didn't apply "the
understanding of how the 3d printer will work with them". This one is sized in printed lines and layers, and every dock is an
editable FreeCAD history.

| # | Finding | How bad | Where | Proposal | Picture |
| --- | --- | --- | --- | --- | --- |
| 1 | The keyslot has straight walls 6.04 wide. A 6.0 head comes straight out; only the magnets hold the tool. With 0.02 mm to spare each side, a printed one will jam | **Critical** | All five docks, all three hooks | Bring back the undercut: neck 4.5 wide and exactly 2 layers thick, then opening at 40° behind the head | [1](../renders/dock-as-printed/1-keyslot-undercut.png) |
| 2 | The one-piece docks' ring has no clearance on the 20.00 bar, and sharp inside corners | High: a print won't slide on | Slots 1, 2, 5 | 0.25 clearance. A 1.0 mm radius cylinder opens both inside corners, 0.5 past each face. The hanger's corner on the bar gets the same | [2](../renders/dock-as-printed/5-ring-clearance.png) |
| 3 | Our notes sent the magnets in from the pad side. They only go in from the back. The press fit runs up to 8.7 mm | High for assembly | All docks | Notes corrected. A round, loose way in, a 45° lead, then a press fit of 3.1 (3.5 less 2 layers) | [3](../renders/dock-as-printed/3-magnet-side.png) |
| 4 | The wall beside the press-fit magnet is 0.83 mm: 2 printed lines | Medium: may split when pressed | Front-top and rear-bottom, all docks | At least 1.61 mm: exactly 4 lines | [4](../renders/dock-as-printed/4-magnet-wall.png) |
| 5 | Eight screws hold docks 3 and 4 to the hanger, in pairs so near each other that their head recesses leave 0.20 mm: less than one line | Medium | Slot 3 (recesses), slot 4 (inserts), hanger | One screw per corner, 4 in all | [joint](../renders/dock-as-printed/2-what-the-recesses-do.png), [plate](../renders/dock-as-printed/2-pair-screws.png) |
| 6 | Ten bores lie flat in print without a point | Low | Pair hanger | Add the usual points (six bores left) | [6](../renders/dock-as-printed/6-hanger-bores.png) |

## Sized for the printer

The slicer preset (`parts/slice/orca/`) lays classic walls: 0.42 mm outer lines, 0.45 inner, 0.2 mm layers. Neighbouring lines
overlap a little, so a wall is solid lines only at 0.80 (2 lines), 1.61 (4) or 2.43 (6). The first proposal's 1.38 was
2 lines and a filler strip. The parameter sheet works out `WALL4` and `WALL6` from the line widths and the layer height.

- In the sliced slot 4, the wall at the magnet's way in is 4 lines at its end and 6 at its side, with nothing between them.
  Where the hole is a hexagon (the press fit), the wall is thicker, and one filler strip fills the difference.
- The keyslot lip, its depth, the press fit and the screw recesses are given as whole layers.

## In the model: what lite-92 changed

- **The pads end on whole layers.** 13.69 is now 13.60, 13.42 is 13.40, and the right rear-top's 10.16 is 10.20. The slicer
  printed them at these heights already. The left rear-top stays at 6.00: the owner dropped its 0.16 pad in lite-72.
- **The standoffs allow it.** A head stands on three standoffs, so what counts is how much the three pads disagree: 0.14 mm at
  most. A hook has 0.21 mm of play behind its lip, so all three still seat and hold. Raising 13.69 to 13.80 instead would not
  bring them closer together.
- **Print slot 4 first** (`slot4-print.stl`, 18 min, 11 g). It is the smallest dock, and it has the same three hooks and magnets as
  slots 1 and 2. It needs no hanger for the test: hold it in your hand or in a vise, and hang a left head on it.
- ![The one-piece dock of slot 1 and the slots 3+4 pair, taken apart](../renders/dock-as-printed/8-lite92-docks.jpg)
- **If one pad or standoff comes out 0.1 to 0.2 mm off, the head should still go in, slightly tilted.** Held perfectly square, it has
  only 0.07 mm to spare (left; 0.08 right), so an error of 0.1 mm would use that up. But three hooks can always follow three pads by
  tilting. One pad 0.2 mm off tilts the head by up to 1.0°, and all three off the worst way by up to 1.6°. A hook has room for
  about 2° in its slot. This is worked out, not tried: **the first printed dock has to show it.**

  | Measure on the first dock | Expect | What it tells |
  | --- | --- | --- |
  | Caliper, back to pad face: front-top, rear-bottom, rear-top | 13.6, 13.4, 6.0 (right docks: 10.2), each within 0.1 | the pads' print error |
  | Head docked: a feeler gauge between each standoff and its pad | 0.1 slides in at one pad at most; 0.2 at none | whether all three hooks seat |
  | Pull the docked head straight off the dock | it moves about 0.2 and stops at all three hooks | whether the lips hold |

- **A parked head stops 1.6 mm short of where the model draws it** (1.58 left, 1.63 right). The keyslot's round end stops the screw
  before the magnet's axis. Every head clears its dock there. The model's heads and Klipper's dock positions were not moved.
- **The two humps on the rear edge are 0.3 mm lower.** With them as they were, slot 1's head passed slot 2's dock at 1.58 mm; now
  it is 1.64, as in lite-91.
- **Top edges have a 1.0 mm chamfer** (0.8 on the cap), cut in the history right after each pad (`Edge_*`), so you can edit it. The
  hooks' pads keep sharp top edges: the standoffs stand there, and the walls are only 4 and 6 lines.
- lite-88's R3 cast rounds on the one-piece docks' holders are not on the new ones.

## If the first dock jams

Take the three measurements above before you change a size. The names in capitals are cells in the dock's parameter sheet
([`dock_plates_fc.py`](../parts/dock_plates_fc.py)). The numbers follow from the keyslot's drawn shape; none has been tried on a print.

1. Make sure that the break-off supports and loose strands are out of all the keyslots.
2. Try **one** screw head in each keyslot by itself: a spare standoff with its M3 screw, held in your fingers.
3. Find your case in the table.

| What you find | What it means | Change |
| --- | --- | --- |
| All three pads are off by the same amount | harmless: the head just sits that much nearer or farther | nothing |
| One pad is off by 0.15 to 0.3 more than the other two (caliper) | that pad printed too high or too low | that pad's height by one layer, 0.2: `FT_H`, `RB_H` or `RT_H`. Too high: lower it |
| Pads agree within 0.1, but one standoff has a gap of 0.2 or more | the head's side: the insert or standoff isn't fully seated | **not the dock.** Seat that standoff: 4.0 from the cowl's spot-face to its end (8.0 at the left rear-top) |
| Each screw head slides by itself, but the three together stop at the round openings | the standoffs' spacing is off by more than 0.25 | **not the dock.** Measure it: front-top to rear-top is 20.0 between centres, front-top to rear-bottom 47.8 |
| One screw head by itself is stiff in every keyslot; the straight pull moves less than 0.1 | the lip printed too thick or too narrow | `HEAD_CLEAR` from 0 to 0.05: the play goes from 0.21 to 0.27. At most 0.1 (0.33): the wider holes of the test piece were too loose |
| The straight pull moves 0.4 or more, or a hook comes out | the screw head is too small, or the lip too wide | measure the head first: it must be 5.8 to 6.0 across. If it is, `HEAD_CLEAR` to -0.05: the play goes to 0.15 |

- **Don't change the lip's thickness (`NECK_LAYERS`).** One layer more leaves no play at all (0.01); one layer less doubles it (0.41).
- `HEAD_CLEAR` leaves the magnet's hole as it is. That hole held the magnet on the test piece.
- Change one size at a time, on this one dock, and print it again before the others.

## Edit it

Open `~/Documents/VT350/prints/dock-print-fixes/slot4.FCStd` (or another dock). Change a value in the `Params` sheet, or a sketch.
Then rebuild, check and export your edit:

`DOCK_PART=slot4 DOCK_FROM=<your file> VT350_REPO=$PWD ~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/parts/dock_plates_fc.py`

It takes your file as it is, sheet and sketches, and saves the result to `slot4.FCStd` in the output folder. Keep your edited copy
under another name, because running the script without `DOCK_FROM` writes the proposal there again. The hanger is still today's solid with cuts
on it, not a history.

## The test

The hook's head is slid home and then pulled straight out. The number is how much plastic is in its way. "As printed" is the
part rebuilt as 0.2 mm layers, less anything narrower than a line.

| Keyslot | Head 6.0 | Head 5.5 | A head 0.1 bigger all round |
| --- | --- | --- | --- |
| MadMax's own plate | 4.1 mm³ | 2.6 mm³ | slides |
| Today | **0.0** | **0.0** | jams |
| Proposed, as drawn | 5.3 mm³ | 3.8 mm³ | slides |
| Proposed, as printed | 5.1 mm³ | 3.6 mm³ | slides |

This is geometry only. It doesn't say how strong the lip is, how much force a pickup needs, or how strong the 4-screw joint is.

The new material stays at least 2.40 mm from the parked heads, and 1.35 mm as a head slides its 6 mm out. It adds no overlap
with the closed parts round it.

## Printing

- **Slice `<part>-print.stl` with supports off.** Each dock has its own two break-off supports, drawn as part of the model
  ([picture](../renders/dock-as-printed/7-built-in-support.png)). The hanger needs none.
- After printing, push each support out through the back with a finger, from the keyslot side. Do it before the magnets go in.
  If one sticks: a hex key on its middle web, or small needle-nose pliers from the back.
- **Why a support and not a build-up** (the last choice, `platform/freecad/PRINT-RULES.md` rule 9):

  | Overhang | Without help | What it gets | Why |
  | --- | --- | --- | --- |
  | The lip over the front-top and rear-bottom magnets, all docks | Its curved edge hangs 7.9 mm in air | Break-off support: 4.3 to 4.8 mm | The magnet seats flat against this lip. A slope under it would hold the magnet off, so it would pull less |
  | The lip over the rear-top magnet | Reaches 0.3 mm over the hole; its strand is 4.0 to 4.3 mm | Nothing | Short enough |
  | The hanger's two front M5 recesses | 7.0 mm, straight, held at both ends | Nothing more | The floor already closes in steps, a build-up from lite-87. A slope would lift the screw head off its seat |
  | Flat M5 bores (hanger, one-piece docks) | 5.3 mm | Their shallow point | Rule 4 |

- An earlier version of this page called the lip a 5.4 to 5.7 mm bridge. Those lines lie on a wall. What hangs is the lip's edge.
- The first layer has its 0.5 chamfer. Two small V marks on the plate's rear edge, left from MadMax's outline, are gone.

## By design, checked

- **Keyslot heights.** The pads stand at different heights on purpose, so that a 4 mm standoff (8 mm at the left head's
  rear-top) reaches each one. The channel is 2.00 deep everywhere. Its floor is at 8.16 on the right rear-top and 4.00 on the left.
- **The head stops short of the magnet's axis**, by 1.62 mm at front-top and rear-bottom. MadMax's does too (1.26), and the
  proposal is 1.44. The model draws the parked head 1.4 to 1.6 mm too far in.
- Two blend faces under 0.3 mm² on the right end bracket are invalid in FreeCAD. FreeCAD's own repair fixes them. Not changed here.

## How finding 1 happened

`cad/passes/lite68_dock_pads.py` took one section of MadMax's channel, 1 mm down, and extruded it. MadMax's channel is a
dovetail, so the lip was lost. The hooks' screws aren't in the model, so no check could see it.

## Run it

Files go to `~/Documents/VT350/prints/dock-print-fixes/`: `<part>.FCStd` (the history), `<part>-now.stl`, `<part>-fixed.stl`
and, with the supports, `<part>-print.stl`.

1. Take the parts out of the model: `cad/studies/dock_extract_fc.py` (about a minute, read-only).
2. Build, test and slice: `~/.claude/scripts/heavy-run.sh cad/studies/dock_print_fixes_run.sh` (about 2.5 minutes).
3. Draw the pictures: `cad/studies/dock_as_printed_figs.py` and `dock_support_fig.py`.

The keyslot test piece has four keyslots with magnet holes. Four dots is the proposal again **without** a support, to see if
it is needed. One dot is the proposal, two dots is 0.1 mm wider on each side,
three dots is 0.2 mm wider on each side.
