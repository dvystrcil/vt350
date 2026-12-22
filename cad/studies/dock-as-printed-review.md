# The docks as printed: findings (lite-91, 2026-12-21; proposal reworked 2026-12-22)

**Don't print a dock yet.** None of the 15 keyslots holds its hook (finding 1). A 12-minute test piece can prove the fix first.
This is a study: no lite-N model or committed STL was changed.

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
- After printing, push each support out through the back: put a hex key through the keyslot, on the support's middle web.
  Do it before the magnets go in. Small needle-nose pliers reach them from the back too.
- **Why a support and not a build-up** (the last choice, `platform/freecad/PRINT-RULES.md` rule 9):

  | Overhang | Without help | What it gets | Why |
  | --- | --- | --- | --- |
  | The lip over the front-top and rear-bottom magnets, all docks | Its curved edge hangs 7.9 mm in air | Break-off support: 4.3 to 4.8 mm | The magnet seats flat against this lip. A slope under it would hold the magnet off, so it would pull less |
  | The lip over the rear-top magnet | Reaches 0.3 mm over the hole; its strand is 4.0 to 4.3 mm | Nothing | Short enough |
  | The hanger's two front M5 recesses | 7.0 mm, straight, held at both ends | Nothing more | The floor already closes in steps, a build-up from lite-87. A slope would lift the screw head off its seat |
  | Flat M5 bores (hanger, one-piece docks) | 5.3 mm | Their shallow point | Rule 4 |

- An earlier version of this page called the lip a 5.4 to 5.7 mm bridge. Those lines lie on a wall. What hangs is the lip's edge.
- The first layer has its 0.5 chamfer. The 1 mm top chamfers and the cast rounds are not on these parts: lite-86's cast adds them in
  the model pass. Two small V marks on the plate's rear edge, left from MadMax's outline, are gone.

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
