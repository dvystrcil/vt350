# Crossbow depressor: the options (#78)

The Crossbow cuts when its lever is pushed in. The owner's rules (2026-11-18): never cut at the dock. The cut is a
macro after pickup, against a fixed brace. The push should seat the head on the carriage, never peel it off (AC7).
This page lists where that brace can go, and what each place costs. Numbers are from lite-81's bounding boxes
(`cad/studies/crossbow_depressor_probe_fc.py` → `cad/data/crossbow_depressor_probe.json`), the committed toolhead
sweep (`cad/data/logs/sweep_toolhead.log`), and the part index of lite-81. Nothing here is modelled yet (AC4).

![Option A, plan and front elevation](../cad/renders/c78-depressor/option-a.png)

## What the model says

- **Every head's lever is on its −X side.** The tip is at nozzle X −38.06. That holds for both carried heads and all
  five docked ones, since every head is the same A4Tv2 build. So one brace on the left serves every tool.
- **The lever is 5.7 mm tall** (Z 458.49–464.19), right above the XY left joint's top (Z 458.5). It is 18.0 mm in front
  of the joint's front face, and 26–55 mm in front of the carriage's front face.
- **Left travel limit: nozzle X −416.** At −417 the carriage's SpeedClip hits the XY left joint (sweep). The print
  area's left edge is already set there (342.0 mm wide).
- **The slot 1 dock holds its head at nozzle X −409.7,** so that head's lever tip sits at X −447.8. A brace on the
  gantry, right of −447.8, presses that lever while the head is docked or being picked up. That is a cut at the dock.
- **The front is full of docks:** five slots, nozzles at X −409.7 to −80.3. There is no free front zone for a brace
  fixed to the frame.

## Throw (AC1): not published, so measure it

Neither the Crossbow README nor its drawings give the lever's travel or force. AFC's cut macro defaults to
`cut_move_dist` 8.5 mm (compressed), plus a 6 mm park before the push, and speeds of 32 mm/s then 10 mm/s
([AFC_Macro_Vars.cfg](https://www.afcproject.dev/configuration/AFC_Macro_Vars.cfg.html)). That's a generic
default, not a Crossbow measurement. The numbers below use **9.0 mm** (8.5 + 0.5). **To measure on the real cutter:**
- the throw: from first touch to fully pressed;
- the force: a luggage scale on the lever tip.

Both numbers decide the options below.

## Prior art (AC2)

Both upstream depressors ride on the gantry, on the left, and both are CC BY-NC-SA 4.0. That's fine to use on our own
printer, and to remix with attribution under the same licence. Neither is copied into this repo.

- **DW-Tas, Monolith gantry** (the Crossbow repo, `CAD/Crossbow Depressor Arm and Holder [Monolith Gantry].step`): a
  printed base, 20 × 55 × 16 mm, held with 2 × M3 × 10 BHCS. On it sits an arm that reaches 45.6 mm, 6 mm thick, held
  with 2 × M3 × 14–18 into heat inserts. The arm is slotted, so its position adjusts.
- **Rob Searing, ZeroG FMG** (Printables, 6 mm and 9 mm belt versions): sits on top of the ZeroG front motor gantry.
  He prints it weak on purpose (ASA, 10–20 % infill, 2–3 walls), so a failed cut breaks the depressor, not the
  Crossbow. He re-checks the cut position after re-tensioning belts.

## Options (AC3)

| | Where the brace is | Print reach lost (left edge) | Clash | Extra parts |
|---|---|---|---|---|
| **A1** | finger on the XY left joint (the DW-Tas pattern); face X −445.1, pressed at the travel limit | **10.0 mm** (342.0 → 332.0) | slot 1 dock: presses its lever by 2.7 mm. **Fix: move the slot 1 dock +X by ≥ 3.7 mm** (a dock pass and a sweep) | printed finger + 2 screws |
| **A2** | same finger, docks unchanged; face X −448.8 (1 mm clear of slot 1's lever) | 6.3 mm (342.0 → 335.7) | none, **only if the measured throw is ≤ 5.3 mm** | printed finger + 2 screws |
| **C** | finger on the joint, *beyond* the print area; the cut alone travels past the print limit | **none** | needs about 10 mm more carriage travel to the left (nozzle −426), so first clear the SpeedClip / MadMax plate against the XY left joint, which today hits at −417 | carriage-side change |
| **D** | finger on the joint that swings in only for the cut (servo; spring-back so it fails retracted) | **none** | none while retracted | servo, cable, Klipper `[servo]`, a sensed position |
| **G** | **a static post halfway along the left Y 2040; at the travel limit, the head moves rearward (+Y) into it, which pushes the lever's tip forward** (owner, 2026-11-28). Measured on real shapes, below | **a 2 × 11 mm strip** at the left edge, mid-Y (printer X 4–5, Y 176–186): the lever, nothing else | none: the gantry and XY joint pass under the arm at every Y | printed post (base on the 2040's top slot + arm) |
| F | a static post by the slot 2 dock, cut in a lane in front of the parked heads (my first reading of the owner's idea) | none | the lane is 1 mm from slot 2's parked head | printed post + arm to the slot 2 dock bracket |
| ~~E~~ | at each dock, cut during drop-off | — | — | ruled out by the owner, 2026-11-18 |
| ~~B~~ | fixed to the frame, in front, between the docks | — | the five docks fill the front | — |

**My recommendation:**
- Measure the throw first.
- If it's ≤ 5.3 mm, take A2: one small printed part, no dock change, and 6.3 mm lost on the left.
- If it's more, choose between A1 (move a dock, 10 mm lost) and D (no reach lost, but a servo that must never
  stick out).
- C is the cleanest result but the biggest job. It only makes sense if #53-style clearance work at the left end is
  happening anyway.

## Option G: a static post on the left Y extrusion, measured on real shapes

The owner, 2026-11-28: "make the depressor static, and move the head to cut instead", "the depressor can be attached
halfway on the left Y gantry extrusion", about 2 mm of overlap is enough because the contact grows as the lever moves,
and "it cuts as you push the lever forward". `cad/studies/crossbow_ypost_probe_fc.py` →
`cad/data/crossbow_ypost_probe.{json,log}`, on lite-81 with the CNC aluminium Crossbow (the one in the BOM and the model).

**How the lever moves.** It pivots on a screw (Crossbow README, "Lever Arm Pivot"; the CNC lever's drawing: a Ø4.58
bore). In the model the bore is 10.0 mm left of the nozzle and 23.1 mm in front of it, on a vertical axis. Turned 2°
each way in its own head:
- tip **forward** (−Y): it meets only the blade caddy, the part it drives. **This is the cut.**
- tip rearward (+Y): it runs into an M3×8 screw head at once. That's its stop.

So the post sits **behind** the tip and the head moves **rearward (+Y)** into it. (My first two versions pushed the
tip +X, toward the head: the stop direction. They're replaced here.)

| | model | printer (origin: the print square's front-left corner) |
|---|---|---|
| the cut's nozzle X (the travel limit) | −416.0 | **X 4.0** (`position_min`) |
| first touch / full press (9 mm), nozzle Y | 205.5 / 214.5 | **Y 175.0 / 184.0** |
| the arm's front face | Y 205.44 | Y 174.9 |
| the arm's end, 2 mm past the tip | X −452.06 | X −32.1 (outside the print square) |
| the patch the head can't print in | X −416..−415, Y 206.5..216.5 | **X 4–5, Y 176–186** |
| the base on the 2040 | X −510..−480, Y 199.4..219.4 | X −90..−60, Y 169–189 |

- **The post:**
  - A base on the 2040's top, X −510..−480, Y 199.4–219.4, screwed into the top slot with T-nuts (sizes not chosen yet).
  - An arm reaching +X over the XY left joint's path, 8 mm deep in Y, its front face on the tip's rear edge at Y 205.44.
    It reaches **2 mm past the tip** in X, to X −452.06.
  - It meets the lever's **top 2 mm** in Z (462.19–464.19), so it sits 3.69 mm above the XY left joint's top (Z 458.5).
  - It touches nothing fixed.
- **The swing.** The probe moves the head +Y from first touch. At each 0.5 mm it turns the lever (the cutting way)
  just enough to stay behind the face, then measures where they touch: the part of the lever within 0.3 mm of the face.
  - Over a 9 mm push the lever turns **17.3°**.
  - The tip swings outward (−X) as it turns, so **the contact patch grows**: from X −453.7..−452.1 (1.6 mm) at first
    touch to −459.1..−454.1 (5.1 mm) at full press. That's the owner's point: 2 mm of overlap at first touch is enough.
  - The contact holds on the arm at every step.
  - Turned 17.3° in its own head, the lever overlaps the blade caddy (the part it drives) and an M3×8 screw head by
    0.27 mm³, which is the model's fit, not a stop.
- **The cut:**
  - Nothing touches the post before first touch.
  - At full press, nothing touches it but the lever.
  - The head body stays clear for 10 mm past full press.
  - The gantry, joint, carriage and head travel the whole Y reach at nozzle X −412, −300 and −100 without touching it.
  - The 9 mm push is AFC's default (8.5 mm) + 0.5 mm, not a Crossbow figure: neither the README nor the drawings give
    the lever's travel. Measure the push that cuts.
- **What it costs:** the head can't print at printer X 4–5, Y 176–186, because the lever would meet the post there. The
  slicer's bed shape, or a Klipper exclusion, has to leave that 2 × 11 mm strip out. A z-hop doesn't help with that, since
  the bed moves in Z and the head doesn't. The cut move itself can cross a part, because a 5 mm z-hop clears it.
- **What it gives:**
  - no print area lost beyond that strip;
  - no moving part, and no dock change;
  - each tool cuts in the same place;
  - a short cut move: z-hop, go to printer X 4.0, Y 165 (10 mm in front of first touch), then +Y to Y 184.0 and back.

![Option G on the print-area drawing](../cad/renders/c78-depressor/print-area-ypost.png)

| approaching (nozzle Y 165.0, printer) | first touch (Y 175.0) | approaching, from above | first touch, from above |
|---|---|---|---|
| ![approach](../cad/renders/c78-depressor/ypost-approach-contact.jpg) | ![first touch](../cad/renders/c78-depressor/ypost-touch-contact.jpg) | ![approach, above](../cad/renders/c78-depressor/ypost-approach-above.jpg) | ![first touch, above](../cad/renders/c78-depressor/ypost-touch-above.jpg) |

In these renders, the post is orange boxes, the lever is teal, and the XY left joint is blue.

The yaw moment (AC7, below) is the same as for A: the post meets the lever's tip.

## Option F (my first reading): a post by the slot 2 dock

I first read "move the head to cut" as a post near the docks. A first try from
bounding boxes put the lane at nozzle Y 13. A render of it showed the carried head's extruder inside slot 2's parked O2S
heat sink, and the lever passing beside the post. So every number below comes from the real solids:
`cad/studies/crossbow_post_probe_fc.py` → `cad/data/crossbow_post_probe.{json,log}`, run on lite-81.

- **The lever is a diagonal arm.** Its tip (most −X) is at nozzle X −38.06, only over nozzle Y −3.35 to −0.35. Behind
  that, the lever runs back +X: at nozzle Y −10 it reaches only X −28. Z 458.49–464.19 with the head carried.
- **The lane: nozzle Y 16.82.** That's the first Y where the carried head and carriage clear everything fixed (260 solids
  in the docks' corner) across nozzle X −300 to −345, plus 1 mm. The tightest pair is the carried head's HubHousing
  against slot 2's parked O2S heat sink (clear from Y 15.82). The lane is outside the print area (which starts at Y 30.5).
- **The post:** X −376 to −368, Y 12.97 to 16.97, Z 458.99 to 465.69, which is the lever's tip strip at that lane.
  - First touch at nozzle X −329.94, full press (9 mm) at −338.94.
  - 0.5 mm before first touch, nothing touches the post.
  - At full press, nothing but the lever touches it. The head body would meet the post 3.75 mm past full press.
    That's the overtravel margin.
- **The arm** runs from the post back to the slot 2 dock bracket: X −376 to −370, Y −60 to 12.97, Z 460 to 465.69.
  - It touches nothing fixed.
  - The carried head never touches it along the lane, out to full press + 1 mm.
  - This assumes the lever stops at the post: its tip stays at the face while the head moves on. If the lever pivots
    instead, check again once the real cutter has been measured. A rigid lever riding all 9 mm with the head would touch
    the arm (20.9 mm³), but the real one doesn't do that.
  - A flush arm (face at −368) would touch slot 2's dock standoff pad (6.8 mm³).

| approach (nozzle X −305) | first touch (−329.9) | full press (−338.9) |
|---|---|---|
| ![approach](../cad/renders/c78-depressor/post-approach.jpg) | ![first touch](../cad/renders/c78-depressor/post-touch.jpg) | ![full press](../cad/renders/c78-depressor/post-press.jpg) |

These are the real lite-81 model (`cad/render/export_pose.py` with `VT350_POSE_NOZZLE` and `VT350_POSE_ADD`). The post
and arm are orange boxes, the carried head's Crossbow is teal, and the parked heads are drawn as they are.

**What F gives:**
- no print reach lost;
- no moving part;
- no dock change;
- each tool cuts in the same place, since every head is the same build.

**What it costs:**
- a move to the front-left corner after each pickup;
- the lane passes 1 mm in front of slot 2's parked head, so the cut move needs that head's dock to be where the model
  puts it;
- the post's force goes into the slot 2 dock bracket.

The yaw moment (below) is the same as for A: the post meets the lever's tip, 26–55 mm in front of the carriage face.

## Reaction force (AC7)

The brace pushes the lever tip in +X; on a binding retreat, the pull is in −X. Either way the force acts **in the
plane of the carriage face**, so it doesn't pull the head straight off the magnets. But it acts 26–55 mm in front of
the carriage face (the lever's Y span; the box gives no exact contact point), so it makes a **yaw moment about Z**.
That moment lifts one vertical edge of the head off the carriage:
- pushing in (+X) lifts the head's −X edge;
- a stuck retreat (−X) lifts the +X edge.

The lifting force at a magnet is about F × (26 to 55 mm) / (magnet spacing in X). If the magnets were 40 mm apart (an
illustration, not the MadMax figure), the edge would see **0.7 to 1.4 × the lever force**. So the owner's worry is real, and the hold to compare against is a single
magnet's pull, not the sum.

The answer needs:
- the lever force (measure it, above);
- the MadMax magnet size, count and X spacing (from the MadMax BOM, not guessed).

Two things shrink the moment:
- a finger that touches the lever's **rear** end (nearest the carriage: the 26 mm end, not the 55 mm one);
- a slow retreat (AC8).

The A1/A2 finger in the drawing spans the lever's whole Y depth. A real part would sit on the rear 10 mm.

## The cut move (sketch for AC5 and AC8; written properly once an option is chosen)

1. After pickup, drop the bed 5 mm (z-hop), so the nozzle clears whatever is printed under the cut's path (owner,
   2026-11-28). Then travel to the post's nozzle Y (G: 205.5), and move X to its first touch + 6 mm (the park).
2. Push −X to full press:
   - fast (32 mm/s) for 85 % of the throw, then slow (10 mm/s);
   - dwell 50 ms;
   - then back +X slowly.
3. Check that the tool is still seated (tool-detect). If it isn't, stop with an error.

## Next

- [ ] Owner: measure the throw and force on a cutter, and whether the lever slides or pivots. G needs a throw of 9 mm or less at this face.
- [ ] MadMax magnet data for AC7 (the MadMax BOM).
- [ ] The chosen brace in a lite-N pass, then a refresh (AC4). Note: `sweep_toolhead.py` checks only the Left and Right heads
      (the outer docks), not the middle three.
