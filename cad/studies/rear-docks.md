# Study: the gantry turned 180°, heads docked at the rear, no arms

A study, not a design. Nothing in the model changed. Model: lite-92 (read-only). Related: #312 (arms), #3, #218.

**The question (owner, 2027-01-01):** turn the Monolith gantry 180° so the carriage picks up heads from a rear bar. Drop
the bowden arms and let piano wire hold the bundle's shape. How does that work with the A4Tv2?

## Answer

1. **The turn fits the frame and works with the A4Tv2.** Five heads still fit, and the docks leave the door opening.
2. **With rear docks the arms aren't needed.** With no arm, a bundle that slides under a light pull touches a parked one
   at 20–37 % of positions with today's front docks, and at 0 % with rear docks. It stays under today's roof.
3. **Piano wire alone (fixed length, no take-up) needs about 200 mm more roof height,** and the loops still touch at
   11 % of positions at best. The loops also sweep through the space where the EMU stands.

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
| **B. Sliding, 0.42 N pull, no wire** | **today's** | Z 660 | R 38 (**24 at EI 700**) | – | 0.8 N | **0 %**, 26 mm clear |
| B2. Sliding, 0.42 N pull, 0.8 wire | today's | Z 660 | R 53 (52 at EI 700) | 1,524 MPa | 0.9 N | **0 %**, 42 mm clear |
| Front docks, sliding, no arm (#312, "fixed 0") | today's | – | R 38 | – | – | 20–37 % |

- **Why rear docks fix the crossing.** A parked bundle is now 70 mm long behind the work, not 500 mm across the ceiling.
- **Why a fixed length needs height.** The bundle must be about 680 mm to reach the far corner. Parked, its ends are 70 mm
  apart, so all of it stands up as a loop. Shorter than 680, the far corner pulls hard (620: R 31, 3.5 N).
- **1.0 mm wire is worse than 0.8:** the shapes hardly change; force and stress go up.
- **What B costs:** 480–495 mm of take-up per tool, so about 245 mm of dancer travel (lite-81's have 161), and the
  dancers need a new home, such as behind the back panel. The wire could do this job outside: a stiffened loop
  behind the printer, in place of the dancer. **Not studied.**
- StealthChanger builders use the fixed loop with a raised top: one settled on 60 cm after 70 cm loops caught under
  each other, and found flat spring steel (3 × 0.3) better sideways than round wire.

## What this doesn't show

- The bundle's own stiffness (EI) has never been measured (#3). B without wire fails the bend limit if it's 700.
- Static shapes only: no acceleration, wobble, friction in the gland, or natural curl in the wire.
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
```

Sources: [karasgit/INDX-for-Voron-2.4](https://github.com/karasgit/INDX-for-Voron-2.4),
[drakarah's StealthChanger build](https://github.com/drakarah/Drakarah3DPrinter/blob/main/journey-to-stealthchanger.md),
[StealthChanger cable management](https://stealthchanger.com/hardware/cable_management/).
