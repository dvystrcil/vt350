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

8. **Two standoffs beside the carriage (the owner's idea, 2026-12-05)** (`side/`; `logs/beacon_cord_standoffs.log`,
   `logs/beacon_cord_pick_sideclip.log`). The cord is held by two pinch clips on the carriage's left side, and it rises
   in front of the belts, clear of the head and the docks. The carriage itself gets no channel.
   - **Where the cord can rise.** Everything that passes the carriage's left side was swept into one voxel map:
     - each of the five slots at its pickup, through its own detach (slots 1, 2 and 4 by +X, slots 3 and 5 by −X);
     - the Y moves in and out at the park X and at the detach X;
     - the carried head;
     - the gantry end at the far-left stop.

     A vertical Ø5.1 cord fits only in one column, centred near **X −283, Y 239.5**. That is ~9 mm left of the
     carriage, ~18 mm in front of the belts and ~12 mm in front of the carriage's front face. Centres with ≥ 1 mm
     gap span X −285.2..−280.8, Y 238.2..240.8, over Z 418–468 (`side2_free.py`).
   - **No standoff can cross Z 420–460** beside the carriage. There the gantry end sits against the carriage's left
     face (Y ≥ 243), and the L-slot dock plates pass X −279..−274 at pickup. So one standoff goes below the belts and
     one goes above the carriage:
     - **Lower standoff**, one piece with the carriage: X −289..−273.9, Y 251.2..262, Z 395–405. It holds a Ø5.3 pinch
       bore along Y at Z 400, with a 4.3 opening to −X. Gap to anything that moves: **0.72 mm**. That is the same as
       the carriage's own front-left edge.
     - **Upper standoff**, one piece with the carriage: a riser on the top-left (X −272.5..−267.5, from Y 254) and
       an arm out to X −290 at Z 462–469. That is under the head's O2S restraint (Z 470.1). Gap **0.72 mm**, at the
       arm's front-right corner, again equal to the carriage's own edge.
     - **Clip block**, a separate part (13.5 × 16.7 × 10, Z 460–470 after the test print; first drawn 7 tall): it holds the cord vertical at (−283, 239.5) with a 4.3
       opening to the front. It fixes to the arm's front face with an M3 × 16 from behind the arm into an M3 heat-set
       insert. The screw runs straight behind the cord, so it misses the bore. Gap **0.75 mm** (1.0 at 7 tall).
   - **The cord's route** (`side_de.py`: a B-spline, widest bends with ≥ 1.2 mm gap). Out of the plug, it swings back
     under the rail block (Y ≈ 281, Z ≈ 411). It passes behind the lower standoff, through the lower clip, forward and
     up into the column, then on to the clip block. Length plug → upper clip ≈ 143 mm. Gap ≥ **1.5 mm**.
     - Bends: R ≥ 10 after the first 7 mm, then R ≈ 3 out of the housing.
     - All of this run rides on the carriage and never flexes. But R 10 is about 2 × OD on a cord rated R 28 for
       flexing. Bare cores (finding 7) would be easy on it; the jacket is tight.
   - **The arm still passes with the clip moved** from (−282, 252, 470) to (−283, 239.5, 468) (`verify_side_clip.py`,
     same rod model as `verify_pick.py`):
     - EI 300: R body 108, clip 25, active gap 28.7, parked gap 50;
     - EI 1000: R body 87, clip 40, active gap 28.9, parked gap 35.5.
   - **Printing.** The carriage prints on its front face, as upstream does (the four Ø6 counterbores are on the bed
     face):
     - The lower standoff and the arm sit flush with that face, so they print as straight extensions with no
       support. The lower clip's bore and the arm's M3 hole run along print Z, so they come out round with no
       support.
     - The riser starts 2.8 mm above the bed: it is a 6.4 mm bridge between the carriage's top and the arm. No
       slicer support is needed. If the bridge sags, a built-in sacrificial rib under it (one-layer air gap) would fix
       it.
     - The clip block can't be one piece with the carriage. It reaches 17 mm in front of the front face, which is
       below the bed in this pose. So it is a separate part, printed standing with the cord bore vertical (no
       support). Its insert hole is horizontal and gets a teardrop roof (#364).
   - **Test print (2026-12-05).** The owner measured the cord's jacket at **Ø4.43**, not 5.1, and keeps the jacket
     on. `side/clip_trial_fc.py` makes four sizes of each clip (bore Ø4.65; pinch opening 3.4 / 3.6 / 3.8 / 4.0,
     marked by 1–4 grooves on the top): the clip block itself, and a piece of the lower standoff printed as it will
     be in the carriage. Out: `~/Documents/VT350/prints/beacon-clip-test/` (`plate.stl`, ~18 min, 12 g, no support in
     Orca with the Neptune presets). The pinch mouths stay sharp, with a 0.5 lead-in on their corners; the bores'
     bed and top edges get no chamfer. The block grew to **10 tall (Z 460–470)**: its insert hole lies flat and needs
     a 50° point so Orca puts no support in it, and the point needs plastic over it. Its front-left edge is rounded
     R3. Gap to the movers: 0.75 mm. Pictures: `img/clip_test_plate.png`, `img/clip_test_slice.png`.
   - **Result (owner, 2026-12-05).** Opening **3.6** (two grooves) grips firmly in both clips. The insert hole was too
     small: the owner's inserts are CNC Kitchen **M3×5×4** (Voron: OD 5.0, 4 long), and CNC Kitchen asks for a Ø4.4
     hole at least 5 deep, straight, no chamfer. The first plate had Ø4.0 × 6 (a 4.6 OD insert's hole). Now Ø4.5 ×
     5.5 (printed holes come out ~0.1 small), its axis 1 mm lower at **Z 464.5**, so the point's tip keeps 2.0 mm
     under the top face and 2.25 mm under the hole (CNC Kitchen's minimum wall: 1.6). The M3×16 from behind the arm
     ends 0.28 short of the hole's floor. Re-test: `CLIP_TEST_OUT=~/Documents/VT350/prints/beacon-clip-test-2`
     (default `CLIP_TEST_OPEN=3.6`): one block and one lower piece, ~8 min, 3.1 g, no support.
   - Pictures: `img/side_standoffs_sheet.png` (sections A–D, print pose) and `img/side_standoffs_{front,below,head,top}.png`.
     In fc-viewer: subject `beacon-standoffs` r1.
   - **Open:**
     - the cast rounds and the print chamfers on the real remix;
     - whether the riser hides a SpeedClip insertion path;
     - the pinch force on a Ø5.1 jacket (test print);
     - the jacket's static R ≈ 10 vs cutting it back to bare cores.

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

    # the side standoffs (finding 8), after channel_slices_fc (vox.json) + extract_fc + head_probe_fc:
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/side_fc.py; $PY cad/studies/beacon_cord/side/side_map.py  # carried + xend
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/side2_fc.py           # the dock row at every pickup, detach 0..5
    S2="uv run --with numpy --with scipy --with trimesh --with shapely --with matplotlib --with rtree --with networkx python3"
    $S2 cad/studies/beacon_cord/side/side2_map.py; $S2 cad/studies/beacon_cord/side/side2_free.py; $S2 cad/studies/beacon_cord/side/side2_bound.py
    $S2 cad/studies/beacon_cord/side/side_path.py; $S2 cad/studies/beacon_cord/side/side_de.py          # clearance field, then the route
    $S2 cad/studies/beacon_cord/side/verify_side_clip.py                                   # the arm with the clip moved
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/standoffs_fc.py        # bodies, meshes, fc-viewer file
    $S2 cad/studies/beacon_cord/side/side_check.py; $S2 cad/studies/beacon_cord/side/side_draw.py
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/clip_trial_fc.py        # the test print (no model file)
    python3 platform/parts/slice-check.py ~/Documents/VT350/prints/beacon-clip-test/plate.stl --out ~/Documents/VT350/prints/beacon-clip-test/slice --max-bridge 5
    FC_VIEWER_URL=https://fc-viewer.sirddail.net python3 platform/fcviewer/fcvpush.py beacon-standoffs ~/Documents/VT350/fcv/beacon-standoffs-study.FCStd -m "..."
    # the route decision (#357, 2026-12-06): lite-90's carriage, the standoffs run to the TRUE left face, the two bores
    heavy-run.sh $APP freecadcmd $PWD/cad/studies/beacon_cord/side/route_fcv_fc.py      # -> beacon-standoffs r3
    FC_VIEWER_URL=https://fc-viewer.sirddail.net python3 platform/fcviewer/fcvpush.py beacon-standoffs ~/Documents/VT350/fcv/beacon-standoffs-route.FCStd -m "..."

The estimates the results depend on: the cord's EI (300–1000 N mm², not measured) and weight (35 g/m); the carried
head's place from the slot 3 head's magnets (+3.42, +277.72, −0.315), which puts the carried nozzle where
carriage_clearance.log does.
