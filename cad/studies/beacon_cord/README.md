# Beacon USB cord: an arm and a dancer instead of drag chains (vt350#54)

A numbers study on lite-89. It changes no model. The owner's direction (2026-12-04):
- no drag chains;
- the Beacon's cord gets its own arm, hinged like the bowden arms (#312) but resting lower, with no cam;
- a third, single-sheave dancer on the left takes up the slack;
- the cord is an LDO one, like the Nitehawk O2S cable (Ø5.1, rated bend R 28); the owner's is 1,960 mm;
- it plugs into the Nitehawk Hexa's USB-A aux port;
- the arm must never bring the cord round the front of the head, where it could twist round the active bowden bundle.

## Findings

1. **At the head end, the Beacon takes a Molex CLIK-Mate housing (0355070400), not USB-C** (Beacon docs, "USB
   Cables"). The pins take 24–30 AWG (#54 AC3). An LDO USB cable needs that housing crimped on, in the RevH pin order
   (5 V, D−, D+, GND), or a short pigtail. The header is under the MGN12H block with 20 mm free above it, so the cord
   turns flat straight out of the housing. That bend is static, so bare cores (jacket stripped back) are fine.
2. **Front route, beside the carriage (the owner's idea).** The cord goes:
   - out of the plug, along −X under the MGN block (Z 418, Y 268.8);
   - past the carriage's left wing (X −273.9);
   - forward under the belts (bottom Z 428.75);
   - up in front of them at X −282, Y 252.

   Gaps: 2.5 mm to the carriage, 2.8 mm to the belts, 18 mm or more to the carried head. The belt there is clamped
   in the carriage, so it never slides past the cord. Pictures: `img/front_route_*.png`, `img/carried_head_y262.png`.
   **But at the X end on the cord's side, it runs into the gantry's joint** (the VC9-JLB plate first, then the idler
   bearings and VC9-JLA). It keeps ≥ 1 mm only down to nozzle X −405.2 (`xend_clear_fc.py`). That loses ~11 mm of
   reach (the printable edge is −416), and slot 1's pickup (−409.70) is blocked. The right side mirrors this with
   slot 5.
3. **Behind the beam instead** costs rear reach. At the rear stop, the bowden dancers' leg guides (Y 439.5) are 0.6 mm
   behind the beam's rear face (Y 438.9).
4. **Through the carriage.** Between the wings, the belt plane is empty: the belts end in the clamps. So a channel
   through the printed carriage, in front of the MGN block, would lose no reach. That is a carriage change, so it
   belongs with #357's carriage rebuild (on hold until zruncho3d replies).
5. **The arm.** It works only if its loop sits **outboard of every bowden arm, on the clip's side**
   (`route.py`, the rod model of #312, the bowden bundles solved with their own design at the same head positions):
   - With the loop in a gap between two bowden arms, all 72 designs fail. The cord rises 37 mm left of the O2S lock,
     so it must cross the active bundle whenever that bundle's tip is left of the Beacon tip
     (`logs/beacon_cord_route_between.log`).
   - Outboard, 41 of 54 designs pass (`logs/beacon_cord_route_outboard.log`).
   - The pick is the loop at X −450 (its own bracket and pin past the shaft's left bracket, on the same axis Y 490,
     Z 640), resting at Z 610, arm 240, clip Z 470 (`logs/beacon_cord_pick.log`, `img/arm_route_worst_poses.png`).

   Results at EI 300 / 1000:
   - gap to the active bundle: 28.3 / 28.4 mm;
   - gap to the parked bundles: 52.9 / 37.9 mm;
   - tightest bend along the cord: R 107.7 / 86.7;
   - **just above the clip: R 24.7 / 40.1**, so the clip needs a flared exit of R 28 or more;
   - cord from the clip to the loop: 140..466 mm, so the dancer travels ~165 mm.

   At slot 5's pickup the cord crosses the chamber **under** the parked bundles.
6. **Length.** Plug to clip ~125 + clip to loop ≤ 466 + arm 240 + hinge to the dancer legs ~20 + exit to the Hexa
   ~215 + ends ~30. With 1,960 mm, each dancer leg is 432..595 mm, so the sheave hangs between Z ~45 and ~210.
   That's below the left Y motor, in the free rear-left corner (X −480..−395, Y 420..515, under Z 421;
   `dancer_room_fc.py`). The legs pass 7.7 mm behind the motor (Y 500.3) and 3 mm in front of the back felt
   (Y 515.1), and the cord leaves through the back panel at hinge height.

## Run

    APP=/home/dan/FreeCAD/FreeCAD_26.3rc2-Linux-x86_64.AppImage   # every FreeCAD run via ~/.claude/scripts/heavy-run.sh
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/extract_fc.py      # then head_probe_fc, sections*_fc
    python3 cad/studies/beacon_cord/sections_svg.py ~/.cache/vt350/beacon_cord sections2.json
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/xend_clear_fc.py   # the front route vs the X end
    BEACON_WHERE=between python3 cad/studies/beacon_cord/route.py           # numpy + scipy, ~15 min, 10 workers
    BEACON_WHERE=outboard python3 cad/studies/beacon_cord/route.py
    python3 cad/studies/beacon_cord/verify_pick.py && python3 cad/studies/beacon_cord/route_draw.py <dir>

The estimates the results depend on: the cord's EI (300–1000 N mm², not measured) and weight (35 g/m); the carried
head's place from the slot 3 head's magnets (+3.42, +277.72, −0.315), which puts the carried nozzle where
carriage_clearance.log does.
