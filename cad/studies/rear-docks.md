# Study: the gantry turned 180°, heads docked at the rear, no arms

A study, not a design. Nothing in the model changed. Model: lite-92 (read-only). Related: #312 (arms), #3, #218.

**The question (owner, 2027-01-01):** turn the Monolith gantry 180° so the carriage picks up heads from a rear bar. Drop
the bowden arms and let piano wire hold the bundle's shape. How does that work with the A4Tv2?

## Answer

1. **The turn fits the frame and works with the A4Tv2.** Five heads still fit, and the docks leave the door opening.
2. **With rear docks the arms aren't needed.** With no arm, a bundle that slides under a light pull touches a parked one
   at 27 % of positions with today's docks and roof exits, and at 0 % with rear docks. It stays under today's roof.
3. **Piano wire alone (fixed length, no take-up) needs about 200 mm more roof height,** and the loops still touch at
   11 % of positions at best. The loops also sweep through the space where the EMU stands.
4. **A wire loop outside, in place of the dancer, drags too much** (the owner's suspicion, confirmed in the model).
5. **The gantry doesn't have to turn to lose the arms.** What matters is that the bundles enter near the docks. With
   today's gantry and today's docks, and the roof exits moved above the docks (**G**), nothing touches either. The
   price: the EMU stands on that part of the roof, and the take-up needs a place.

![Side view and plan of both ideas](rear-docks.png)

## The turned gantry

Turn it about **Y 195**, the middle of the open space between the posts. About the frame's centre (Y 205) the idler
stations run into the rear 4040 posts.

| | Today | Turned |
|---|---|---|
| Nozzle Y, hard stops | -71.9 .. 370.7 | 19.3 .. 461.9 |
| What limits the depth | rear stop, 9.8 mm short of the square | parked heads, **6.3 mm** short (68.3 mm gap to their nozzle row) |
| Printable depth | 340.2 mm | **343.7 mm**; 350 with the bed 6.3 mm forward or the docks 6.3 mm back |
| Door opening | five heads and the dock bar across it | clear in the middle; the two motors in its top corners (Z 414–506) |

The 68.3 mm gap is measured (`front_reach` on lite-76 and lite-77, worst X) and is the same for the turned pair. It was
not re-run on the turned model. karasgit's rear-mounted INDX on a Voron 2.4 loses 18 mm of Y.

Real-solid check (`rear_docks_solid_fc.py`, 73 pairs, dancers left out):

| Clash | Size | What it would take |
|---|---|---|
| Dock plates and hanger × the rear 2020 crossbar (Z 430–450) | up to 2,688 mm³ | New docks that hang on the crossbar, or the bar moved |
| Slot 3 head × the rear Z rail's stop and top screw | 1.3 mm deep, 81 mm³ | Shorter stop, or slot 3 moved sideways. The docks 6.3 mm back makes this worse |
| Spacers × the 2040 side rails | 0.4 mm³ each | Contact only |

Boxes only: the **dancer stacks stand where the heads would dock**, so they have to leave the rear of the chamber.

**Turning only the X beam** (motors stay at the rear; what karasgit did) leaves about 283 mm between the motor stations:
three A4Tv2 heads at our ~80 mm pitch, not five.

**Also changes:** the motor and belt-tension access (now at the door), Beacon's offset sign, the nozzle-offset probe and Crossbow
depressor positions, the chamber camera (it sits over slot 5), the umbilical and motor wiring.

## The bundles

Rod model of #312 (PTFE + O2S cable), every head walked over the print area. EI 2000 unless noted. Limits: bend R ≥ 30;
wire stress below about 1,400 MPa.

| | Roof | Top of bundle | Tightest bend | Wire stress | Push on the head | Touches a parked bundle |
|---|---|---|---|---|---|---|
| A. Fixed 740, 0.8 wire, gland straight up | raised | Z 888 | R 82 | 991 MPa | 0.5 N | 31 % |
| A2. Fixed 680, 0.8 wire, gland 60° up | raised | Z 858 | R 62 | 1,310 MPa | 0.6 N | **11 %** |
| A3. Fixed 680, 0.8 wire, gland straight up | today's (Z 679) | pressed on it | R 42 | 1,943 MPa | 2.6 N | 95 % |
| **B. Sliding, 0.42 N pull, no wire** | **today's** | Z 660 | R 46 (**29 at EI 700**) | – | 0.4 N | **0 %**, 34 mm between centres |
| B2. Sliding, 0.42 N pull, 0.8 wire | today's | Z 664 | R 57 (56 at EI 700) | 1,418 MPa | 0.6 N | **0 %**, 50 mm between centres |
| Today's docks and exits, sliding, no arm | today's | – | R 47 (30 at EI 700) | – | 0.4 N | 27 % |

The sliding rows were corrected on 2027-01-01: see "A bug in the pull" below. Two bundles touch at 9.2 mm between centres.

- **Why rear docks fix the crossing.** A parked bundle is now 70 mm long behind the work, not 500 mm across the ceiling.
- **Why a fixed length needs height.** The bundle must be about 680 mm to reach the far corner. Parked, its ends are 70 mm
  apart, so all of it stands up as a loop. Shorter than 680, the far corner pulls hard (620: R 31, 3.5 N).
- **1.0 mm wire is worse than 0.8:** the shapes hardly change; force and stress go up.
- **What B costs:** 480–505 mm of take-up per tool, so about 245 mm of dancer travel (lite-81's have 161), and the
  dancers need a new home, such as behind the back panel.
- StealthChanger builders use the fixed loop with a raised top: one settled on 60 cm after 70 cm loops caught under
  each other, and found flat spring steel (3 × 0.3) better sideways than round wire.

## The take-up: a wire loop outside, and three other ways

![Side views of ways C, D, F and G](rear-dock-ways.png)

**C. A slack loop outside, behind the printer (`rear_dock_outside.py`).** The loop must push or pull the bundle back out
when the head comes home. It has to beat the friction in the gland. Gland: a tube 30 mm long. Friction (μ) is assumed,
not measured. "Stays in" = the share of head positions where the loop is too weak to draw the bundle back.

| Loop outside | Its pull | Load on the gland's walls, median / max | Stays in at μ 0.05 / 0.1 / 0.2 | Worst pull on the head at μ 0.1 | Sticks out behind |
|---|---|---|---|---|---|
| 0.8 wire, springy C | 0.1–0.2 N | 2.8 / 6.9 N | 50 / 83 / 94 % | 0.9 N | 353 mm |
| 1.0 wire, springy C | 0.1–0.3 N | 4.4 / 10.8 N | 72 / 89 / 97 % | 1.3 N | 366 mm |
| 0.8 wire, hanging U | 0.4 N | 4.7 / 11.3 N | 12 / 62 / 90 % | 1.5 N | 285 mm |
| no wire, hanging U | 0.2–0.3 N | 3.5 / 5.3 N | 2 / 100 / 100 % | 0.8 N | 210 mm |

(Loops with 400 mm left outside when the head is farthest. 300 mm pulls up to 2.6 N with 0.8 wire; 500 mm is no better.)

- **Why it drags:** the tube has to hold the bent bundle straight. It does that with a pair of opposite wall loads, and
  those grow with stiffness. Wire adds pull, but it adds friction too, and the head feels both.
- At μ 0.1, every loop tried fails to draw the bundle back in at least a third of positions, whatever its length.
- A hanging U has two stable shapes. The table uses the one with the least energy; the springy C has only one.
- So the wire is best left out of any part that slides. This is the same rule #312 found on 2026-12-08.

**The other ways (`rear_dock_ways.py`, all five slots, EI 2000, no wire unless noted).** D, F and G replace the tube with a
rounded mouth, like a trumpet bell (R 35 or more). It carries no lever load, so only the friction round the bend is left.

| Way | Gantry | Touches a parked bundle | Tightest bend (at EI 700) | Push on the head | Take-up per tool | What's in the way |
|---|---|---|---|---|---|---|
| D. Mouth in the rear, weighted wheel hanging outside | turned | **0 %**, 11 mm between centres | R 45 (29) | 0.4 N | 491 mm | Hexa board and roof cables behind slots 2–3; new docks |
| E. Fixed 520 mm from the middle of the roof, 0.8 wire | turned | 58 % | R 52 | 1.2 N, 1,578 MPa | none | loops hang 73 mm below the head's top: **fails** |
| F. Mouths in the roof at Y 340, take-up above | turned | **0 %**, 11 mm | R 48 (30) | 0.4 N | 401 mm | place for the take-up; new docks |
| **G. Mouths in the roof at Y 90, take-up above** | **today's** | **0 %**, 11 mm | R 48 (31) | 0.4 N | 380 mm | the **EMU** stands there (Y -84..210) |
| G. Mouths at Y 50 | today's | **0 %**, 14 mm | R 47 (30) | 0.4 N | 407 mm | the EMU |
| G. Mouths at Y 230, just behind the EMU | today's | 4 %, misses by 2 mm | R 49 (32) | 0.4 N | 299 mm | nothing found on the roof |

- D, F and G settle at the same shape at every head position, whether walked forwards, backwards or solved cold (EI 2000).
- G at Y 230 with the exits spread 8 % wider: 3 %. With wire: 16 %, worse.
- #3 had this idea on 2026-11-15 ("an exit above each dock, with a hidden take-up above the roof"), from straight lines
  only. It wasn't taken further. This is the first solved version.

## Today's design (front docks, swinging arms), looked at again

- **It holds up.** Re-solved with the corrected pull, the accepted U row (pivots Y 448, arms Z 650) still works: touching
  2 % (was 1 %), tightest bend at the head R 29 at EI 700 (was R 24), wheel travel up to 183 mm (was 179).
  Data: `cad/data/bowden_swing_arm_feed_urow_p448_truepull.json`.
- **The arms treat a symptom.** The bundles enter at the rear and the heads park at the front, so every parked bundle lies
  across the work. The arms exist to lift them away.
- **Cost:** 14 printed parts per tool in r6/r7 (bracket, arm, two yoke halves, nine links, end link), 70 in all, before
  clamps and wheels. The closest arm pass is 0.24 mm, less than a normal print error. None of r7 is printed yet.
- **Friction, by hand** (bends over plain plastic μ 0.2, over wheels 0.03, both assumed; worst position, source 0.42 N):

| | Plain bends | Wheels | Pull on the head, drawing out | Pull left, going back |
|---|---|---|---|---|
| Arms: hump 107° + tip 150° | 257° | 180° | 1.1 N | 0.16 N |
| G: mouth 78° | 78° | 360° | 0.7 N | 0.26 N |
| D: mouth 68° | 68° | 270° | 0.6 N | 0.29 N |

- The filament goes round the same bends inside the tube: about 440° for the arms, 440° for G, 340° for D.

**Opinion:** keep the front docks and the gantry as they are, and try to get rid of the arms by moving the exits (G).
Rear docks work too, but they cost new docks and a turned gantry for a gain that G gets without either. If the EMU can't
move and the 2 mm at Y 230 can't be found, the arms remain a sound answer.

## A bug in the pull

`bowden_arms_reach.Span` counts the bundle's weight from Z 0. A "0.42 N" pull on a sliding bundle was therefore really
0.42 N + weight per mm × height, about **0.80 N**. Fixed in `rear_dock_bundles.settle` and `bowden_swing_arm.sane`, with a test
that lifts both ends 500 mm and expects the same length. Older #312 results from `bowden_swing_arm.py` keep the old pull
unless re-run; `bowden_arms_reach.py`'s own take-up runs (0.2 N) have the same bug and are **not** fixed here.

## What this doesn't show

- The bundle's own stiffness (EI) has never been measured (#3). B without wire just fails the bend limit (R 29) if it's 700.
- Static shapes only: no acceleration, wobble, or natural curl in the wire. Friction is added afterwards, with assumed μ;
  it doesn't change the shapes. In C, the inside shapes are those under 0.42 N, not under each loop's own pull.
- The mouths in D, F and G are points in the model. A real R 35 bell is about 80 mm wide and the slots are 76–92 mm
  apart, so neighbours would need flattened or staggered bells. That isn't drawn.
- No take-up above the roof is designed for F and G, and the EMU's own position isn't studied.
- Unsolved positions: 3 of 202 in A, 1 of 202 in A2, and A2's parked pose at EI 700. A2's parked loop has two stable
  shapes (it pushes the head 0.4 N forward or back), so it may snap between them.
- Nothing compares the push with what MadMax's magnets hold: that force isn't in our data.
- No check of the turned heads against the bed's rear carriage in motion, or of toolchange moves.

## Cheapest next test

Measure EI with a cantilevered piece of the real bundle (#3). It decides whether B needs wire, and it takes no printer parts.

## Run it again

```bash
python3 cad/studies/test_rear_docks.py
python3 cad/studies/rear_docks.py                       # boxes and reach, seconds
python3 cad/studies/rear_dock_bundles.py scan           # 96 designs, ~2.5 min
REAR_CACHE=walks.pkl REAR_CFGS='[[470,600,90,740,"0.8",1200],[470,660,0,0,"none",679]]' \
  python3 cad/studies/rear_dock_bundles.py verify       # exit Y, exit Z, tilt, length (0 = slides), wire, ceiling
python3 cad/studies/rear_docks_fig.py walks.pkl
python3 cad/studies/test_rear_dock_outside.py; python3 cad/studies/test_rear_dock_ways.py
REAR_CACHE=walks.pkl python3 cad/studies/rear_dock_outside.py        # C; after verify with both sliding designs, ~1 min
python3 cad/studies/rear_dock_ways.py scan                           # ~4 min with 5 workers
WAYS='[["G",90,1,0,"none"]]' WAYS_SHAPES=ways.json python3 cad/studies/rear_dock_ways.py verify
python3 cad/studies/rear_dock_ways_fig.py ways.json                  # needs D, F 340 and G 90 in ways.json
SWING_PIVOT_Y=448 SWING_LEVELS=650 SWING_CONFIGS="ramp 112 20 6 18" SWING_FEED=434,673,-1,-0.3 \
  SWING_FEED_DX=2.9,-3.1,0,-5.8,-2.7 SWING_TAG=_feed_urow_p448_truepull python3 cad/studies/bowden_swing_arm.py
```

Sources: [karasgit/INDX-for-Voron-2.4](https://github.com/karasgit/INDX-for-Voron-2.4),
[drakarah's StealthChanger build](https://github.com/drakarah/Drakarah3DPrinter/blob/main/journey-to-stealthchanger.md),
[StealthChanger cable management](https://stealthchanger.com/hardware/cable_management/).
