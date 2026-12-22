# The docks as printed: findings (lite-91, 2026-12-21)

**Don't print a dock yet.** None of the 15 keyslots holds its hook (finding 1). The fix is ready to look at, and a 9-minute
test piece can prove it first. This is a study: no lite-N model or committed STL was changed.

| # | Finding | How bad | Where | Recommendation | Picture |
| --- | --- | --- | --- | --- | --- |
| 1 | The keyslot has straight walls 6.04 wide. A 6.0 head comes straight out; only the magnets hold the tool. It also has just 0.02 mm to spare each side, so a printed one will jam | **Critical** | All five docks, all three hooks | Bring back the undercut: neck 4.5 wide, opening at 40° behind the head | [1](../renders/dock-as-printed/1-keyslot-undercut.png) |
| 2 | The one-piece docks' ring has no clearance on the 20.00 bar | High: a print won't slide on | Slots 1, 2, 5 | Take 0.25 off the rear leg's inside | [2](../renders/dock-as-printed/5-ring-clearance.png) |
| 3 | Our notes sent the magnets in from the pad side. They only go in from the back. The press fit runs up to 8.7 mm | High for assembly | All docks | Notes corrected here. Widen the way in, and press over the last 3.5 mm only | [3](../renders/dock-as-printed/3-magnet-side.png) |
| 4 | The wall beside the press-fit magnet is 0.83 mm | Medium: may split when pressed | Front-top and rear-bottom, all docks | A round boss on the hole's axis makes it 1.38 or more | [4](../renders/dock-as-printed/4-magnet-wall.png) |
| 5 | Four walls of 0.20 mm between counterbores: too thin to print properly | Medium | Slot 3 | Join each pair into one slot | [5](../renders/dock-as-printed/2-counterbore-walls.png) |
| 6 | Ten bores lie flat in print without a point | Low | Pair hanger | Add the usual teardrop points | [6](../renders/dock-as-printed/6-hanger-bores.png) |

Not worth a picture:

- A slit 0.02 mm wide is left where the old rear-bottom keyslot was filled. The proposal closes it.
- Two blend faces under 0.3 mm² on the right end bracket are invalid in FreeCAD. FreeCAD's own repair fixes them. Not changed here.
- The docks and hanger need a little support (0.14 to 0.36 cm³). The dock README says none.
- The slicer flags one 5.2 mm bridge on each one-piece dock and 8.1 mm on the hanger (limit 5). The proposal doesn't change these.

## By design, checked

- **Keyslot heights.** The pads stand at different heights on purpose, so that a 4 mm standoff (8 mm at the left head's
  rear-top) reaches each one. The channel is 2.00 deep everywhere. Its floor is at 8.16 on the right rear-top and 4.00 on the left.
- **The head stops short of the magnet's axis**, by 1.62 mm at front-top and rear-bottom. MadMax's does too (1.26), and the
  proposal is 1.40. The model draws the parked head 1.4 to 1.6 mm too far in.

## How finding 1 happened

`cad/passes/lite68_dock_pads.py` took one section of MadMax's channel, 1 mm down, and extruded it. MadMax's channel is a
dovetail, so the lip was lost. The hooks' screws aren't in the model, so no check could see it.

## The test

The hook's head is slid home and then pulled straight out. The number is how much plastic is in its way.

| Keyslot | Head 6.0 | Head 5.5 | A head 0.1 bigger all round |
| --- | --- | --- | --- |
| MadMax's own plate | 4.1 mm³ | 2.6 mm³ | slides |
| Today | **0.0** | **0.0** | jams |
| Proposed | 5.3 mm³ | 3.8 mm³ | slides |

This is geometry only. It doesn't say how strong the lip is, or how much force a pickup needs.

The proposal's new material stays at least 2.58 mm from the parked heads, and 1.54 mm as a head slides its 6 mm out. It adds
no overlap with the closed parts round it.

## Run it

Files go to `~/Documents/VT350/prints/dock-print-fixes/`: `<part>-now.stl`, `<part>-fixed.stl` and `keyslot-test-fixed.stl`.

1. Take the parts out of the model: `cad/studies/dock_extract_fc.py` (about a minute, read-only).
2. Build and test: `~/.claude/scripts/heavy-run.sh cad/studies/dock_print_fixes_run.sh`.
3. Draw the pictures: `cad/studies/dock_as_printed_figs.py`.

The keyslot test piece has three keyslots with magnet holes. One dot is the proposal, two dots is 0.1 mm wider, three dots is 0.2 mm wider.
