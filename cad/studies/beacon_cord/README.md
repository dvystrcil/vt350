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
4. **Through the carriage: the owner's pick (2026-12-05), for #357's rebuild.** Between the wings the belt plane is
   empty (the belts end in the SpeedClip pockets), so a channel loses no reach. It fits only **bare cores, not the
   jacketed cord**. See finding 7 and `img/channel_*.png`.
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
   (Y 515.1), and the cord leaves through the back panel at hinge height. With the channel (finding 7), the run
   from the plug to the clip is ~75 mm, not ~125. The head end is re-crimped anyway, so cut the spare 50 mm off
   there; the sheave then hangs where it does above.

7. **The channel through the carriage** (`channel_*.py`; `logs/beacon_cord_channel.log`).

   The method:
   - every hard part around the carriage is sliced every 0.5 mm in Z: the rail block, rail, beam, belts, magnets,
     the Beacon, the carried slot-3 head, and the gantry's left end as the carriage meets it at the far-left stop
     (nozzle X −416);
   - so are the carriage's own keep-outs: the four rail-block M3 screws, the centre M3 and its nut pocket, both
     SpeedClip pockets and their vertical screws, and the lower wing screws;
   - the carriage material itself may be cut;
   - a voxel search, then a smoothed curve that keeps its clearance, finds the path from the plug to the arm's clip
     (X −282, Y 252, Z 470, unchanged from finding 5).

   - **The path.** From the plug, the cord runs forward under the rail block (Z ≤ 422) and enters the carriage's
     underside at X −249.5, Y 258.5. It then rises in a straight slant up and to the left, behind the magnet stack and
     against the rail block's front face. On the way it passes right of the lower-left rail-block screw and left of the
     upper-left one, and it leaves the top-left of the carriage at X −261, Z 456. From there it runs under the head's
     O2S parts to the clip. Inside the carriage it is ~32 mm long; from the plug to the clip, ~75 mm.
   - **Why the jacketed Ø5.1 cord can't go.** At Y 258 the cord is held between the magnets (in front) and the rail
     block (behind), so the path is flat in X–Z. To come out at the top it must get past the upper-left rail-block
     screw (X −255.3, Z 449.7) and under the head's back-plate lug, which sits 1.5 mm over the carriage top. The gap
     between them is 1.1 mm tall even with no margin, so the cord has to wrap round the screw at **R ≈ 5**
     (`band_jacket`: R 4.6 measured over a 3 mm chord). The same holds for any carriage that keeps the MGN12H screw
     pattern, the SpeedClip pockets and this head. With that screw left out it is still R ≈ 6, at the top-left
     exit.
   - **Bare cores fit.** Strip the jacket from the plug to the clip; the four cores make a Ø3.0 bundle in a Ø3.5
     channel. Their path is the straight slant described above, and it keeps ≥ 0.5 mm from every hard part
     (`band_bare`). Its tightest bend is R ≈ 4–6, where it leaves the top-left; that is static, and fine for 24–30 AWG
     cores. The cut takes 327 mm³ out of the carriage.
   - **Thin walls.** The channel leaves ~0.5 mm of plastic to the upper-left screw's shank and ~0.6 mm to the
     SpeedClip pocket. The rebuild should check those walls (and the channel's teardrop, #364) in its print
     orientation.
   - **Fitting it.** The CLIK-Mate housing is bigger than the channel, so thread the bare cores down from the top
     before crimping the housing on. The jacket starts at the clip, which is the strain relief. Below Z 461 the clip's
     bracket must stay right of X −272.7 (carriage frame), the gantry's left end at the far-left stop (Z 420..460
     only, `channel_xend_fc.py`).

## Run

    APP=/home/dan/FreeCAD/FreeCAD_26.3rc2-Linux-x86_64.AppImage   # every FreeCAD run via ~/.claude/scripts/heavy-run.sh
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/extract_fc.py      # then head_probe_fc, sections*_fc
    python3 cad/studies/beacon_cord/sections_svg.py ~/.cache/vt350/beacon_cord sections2.json
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/xend_clear_fc.py   # the front route vs the X end
    BEACON_WHERE=between python3 cad/studies/beacon_cord/route.py           # numpy + scipy, ~15 min, 10 workers
    BEACON_WHERE=outboard python3 cad/studies/beacon_cord/route.py
    python3 cad/studies/beacon_cord/verify_pick.py && python3 cad/studies/beacon_cord/route_draw.py <dir>

    # the channel (finding 7), after extract_fc + head_probe_fc:
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/channel_slices_fc.py       # slices for the path search
    for P in y258 z440 z450 z458 z461; do PL=$P heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/channel_sections_fc.py; done
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/channel_xsec_fc.py; heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/channel_xend_fc.py
    O=~/.cache/vt350/beacon_cord; PY="uv run --with numpy --with scipy --with matplotlib python3"
    $PY cad/studies/beacon_cord/channel_search.py $O 2.55 0.4 j 3 0.005; $PY cad/studies/beacon_cord/channel_search.py $O 1.5 0.5 b 4 0.01
    $PY cad/studies/beacon_cord/channel_relax.py $O 2.55 0.4 jacket j; $PY cad/studies/beacon_cord/channel_relax.py $O 1.5 0.5 bare b
    $PY cad/studies/beacon_cord/channel_bend.py $O/band_jacket.json $O/band_bare.json; $PY cad/studies/beacon_cord/channel_draw.py $O cad/studies/beacon_cord/img
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/channel_export_fc.py      # then platform/render/render_parts.py on $O/r3d_*
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/channel_fcv_fc.py         # one FCStd for fc-viewer, subject beacon-channel
    FC_VIEWER_URL=https://fc-viewer.sirddail.net python3 platform/fcviewer/fcvpush.py beacon-channel ~/Documents/VT350/fcv/beacon-channel-study.FCStd -m "..."

The estimates the results depend on: the cord's EI (300–1000 N mm², not measured) and weight (35 g/m); the carried
head's place from the slot 3 head's magnets (+3.42, +277.72, −0.315), which puts the carried nozzle where
carriage_clearance.log does.
