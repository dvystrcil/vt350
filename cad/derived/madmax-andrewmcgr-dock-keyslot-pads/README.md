# Dock keyslot plate with standoff pads (derived from MadMax / andrewmcgr)

**This folder is licensed GPL-3.0 (see `LICENSE` here), the licence of the part it was made from (the rest of this repo is GPL-3.0-or-later).**
It's a modified version of a GPL-3.0 part.

| | |
|---|---|
| Original | `Dock Asembly` (the dock's keyslot plate; upstream spelling) from andrewmcgr's [XOL-A4T-Cartographer](https://github.com/zruncho3d/madmax/tree/main/User%20Mods/andrewmcgr/XOL-A4T-Cartographer) mod in [zruncho3d/madmax](https://github.com/zruncho3d/madmax), commit `6bf670d`; the unmodified copy is `parts/printed/madmax/andrewmcgr/Dock Asembly.stl` |
| Original licence | GPL-3.0 (the madmax repository's `LICENSE`) |
| Modified | 2026-11-18, by Daniel Vystrcil (with Claude Code) |
| Change | **The dock reaches to the cowl** (vt350#59, owner's idea): a **pad** on the plate's inner face at each keyslot, carrying the keyslot's 2 mm head channel at its face, so the screw head meets the same keyslot nearer the toolhead. The plate's through-hole at each parked screw runs on through the pad. The **rear-bottom keyslot moves 18.5 mm forward and 6.25 mm up** (the cowl is only 2 mm deep where it was) and the plate grows a wing to carry it; the old keyslot is filled. Each pad face is square to the screw and stops ≥ 1 mm from the toolhead over the whole 6 mm pickup slide (the play the dock needs). |
| Pads (mm) | front-top 7.69, rear-bottom 7.42, rear-top 4.16 (right) / **none (left)**: the left head's Crossbow lever stands 1.75 mm off the plate there, so that keyslot sits flush in the plate face (lite-72 lowered it 0.16 mm: lite-68's 0.16 mm pad sliced as one stray layer) |
| Why | lite-23 put the dock screws on bosses on the 4010 duct, which couldn't print flat. lite-67 cut them off into a separate spacer, which nothing could hold on (the screw heads stand proud as docking hooks, so they clamp nothing). On the dock the extension is free: it doesn't ride on the toolhead |
| How it was made | `cad/passes/lite68_dock_pads.py` (lite-67 → lite-68); `cad/scripts/derive_stls.py` lays each plate on its outer face (pads up) |

**Hardware per head** (the cowl side, `../a4tv2-duct-4010-madmax-dock/`): 3 short M3 heat-set inserts (3 mm long,
5 mm OD) in the cowl; 3 M3 male-female round standoffs (4 mm body, Ø5, **stud ground to 3 mm**) screwed into them;
3 M3×6 flat-head screws (FHCS; ground to 5 mm on the 4 mm standoffs), **alloy steel**, strongly magnetic, not stainless,
in the standoffs' tops (the heads are the hooks).
Every standoff is 4 mm, except the left head's rear-top: **8 mm** (an M3×8+6 standoff, its stud also ground to 3 mm; or two 4 mm stacked).
The screw clamps on the standoff, so the hook height is the standoff's body, not how far a screw is turned.
**Magnets:** the plate's hex hole at each parked screw takes a 6×3 N52. With the pads it's up to 11.7 mm long: press the magnet
in **from the back** (the outer face) until it stops on the lip, flush with the channel's floor, right behind the screw head,
as on the upstream plate. The lip leaves less than 6 mm open on the pad side, so it can't go in there. Slots 3 and 4: press
all six in before the pair is screwed to the tongue, which covers the backs.
Step by step: `docs/assembly/stage-12-toolheads.md`.

> **WARNING: don't print the STLs in this folder (2026-12-23).** Their keyslots are straight-sided and don't hold the hooks' heads.
> The docks that do are in the model from lite-92. Their print files, with break-off supports, come from
> `cad/studies/dock_print_fixes_run.sh`. They replace these STLs when the first one has been printed and has held a real head.
> See `cad/studies/dock-as-printed-review.md`.

**Print:** outer face down, pads up, no supports. `standoff pads left`: 1 (slot 4); `pair slot 3 (R)`: 1 (slot 3);
`one piece slot 1 (L)`, `slot 2 (L)`, `slot 5 (R)`: 1 each (lite-88: plate and holder as one part, printed on the plate's outer
face; `standoff pads right` was slot 5's and is gone). The mounting holes and their heat-sets are unchanged, except on the slot 3 variant.

## Slot 3 in the 3+4 pair (lite-87, vt350#330)

Slots 3 and 4 hang from one hanger, whose 2 mm tongue sits between the two plates' outer faces. Eight M3×10 SHCS go
through **slot 3's plate** and the tongue into **slot 4's** heat-set inserts. So slot 3 gets its own variant,
`Dock Asembly pair slot 3 (R).stl`:

| | |
|---|---|
| Change | The plate's 8 M3 heat-set holes (Ø4.7) are filled and re-drilled as Ø3.4 clearance holes, each with a Ø5.8 × 3.2 counterbore from the pad side, so the heads sit below the plate's inner face. Pads, keyslots and magnet pockets are as on `standoff pads right` |
| Hardware | **No heat-sets** in this plate. 8 × M3×10 SHCS (ISO 4762). Slot 4's plate keeps its 8 heat-sets, and the screws thread into them |
| How it was made | `cad/passes/lite87_dock_hanger.py` (lite-86 → lite-87); `cad/scripts/derive_stls.py` lays it on its outer face |
