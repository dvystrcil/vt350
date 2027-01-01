# Study: six ways to drop the bowden arms without a bigger printer

A study, not a design. Nothing in the model changed (lite-92, read-only). Follows [rear-docks.md](rear-docks.md) and #312.

**The question (owner, 2027-01-01):** four to six ideas, novel ones welcome; the printer is already large. So all six keep
today's gantry and front docks, and none goes outside today's outline (the EMU already stands 330 mm above the roof).

![The six ideas](no-arm-ideas.png)

## Answer

| | Idea | New parts per tool | Moving parts | Touches a parked bundle, soft / stiff bundle | Outside size |
|---|---|---|---|---|---|
| – | No arms, nothing else | 0 | – | 27 % / 37 % | same |
| – | Today's plan: swinging arms | 14 | arm, roller, chain | 2 % / 20 % (worst tool) | same |
| **1** | **Coat hook** | collar + 2 rails, open hump | **none** | **0 % / 13 % with a heavier wheel** (37 % without) | same |
| 2 | Runway | channel + mouth | none | 0 % / 4 % | same |
| 3 | Ceiling drawer | tray lane, sled, wheel, spring | sled | 0 % / 4 % (as 2) | same |
| 4 | Breathing loop | tray | none | 4 % / 7 % | same (25 mm, behind the EMU) |
| 5 | One tube (**dropped by the owner**) | joint and cutter, once | cutter | tube: 0 %, there is only one | same |
| 6 | Swap the roof round | mouth, flat take-up | sled | 0 % / 4 % (as 2) | 25–30 mm lid in front of the EMU |

"Soft" is EI 2000, "stiff" 6000 (arms: 7000). Ideas 1 and 2 keep the plan's U and weighted wheel behind the gantry.

**I'd try 1 first.** It is the smallest change that removes the arms, and a hand test costs a zip tie and two bits of wire.
**2 is the safe second:** it cares least about the bundle's stiffness, which nobody has measured.

## 1. Coat hook

The arms' real job is to hold four *parked* bundles up at the ceiling. That needs no arm: it needs a hook.

- A small collar (about 20 mm wide) is fixed on each bundle, 168 mm above the O2S lock.
- Two fixed rails hang from the ceiling over each dock. They climb from Z 636 to Z 670 over about 90 mm, ending at Y 100.
- When a head docks, the collar comes in straight along its own lane (the model: 0 mm sideways), lands on the rails and rides up.
  The docking move does the lifting: about 0.02 J, a few tenths of a newton more push. Undocking slides it back off.
- The parked bundles then lie at the ceiling, and the active one always passes **under** them.

| Bundle stiffness | Pull | No hook | Hook at Y 100, Z 670 |
|---|---|---|---|
| EI 700 | 0.42 N | 28 % | **0 %**, 22 mm between centres |
| EI 2000 | 0.42 N | 27 % | **0 %**, 10.2 mm |
| EI 4000 | 0.42 N | 35 % | 35 %: **fails** |
| EI 4000 | 0.84 N | 25 % | 3 %, 8.7 mm |
| EI 6000 | 1.26 N | 25 % | 13 %, 7.2 mm (touch is 9.2) |

The rows at 2000 / 0.42, 4000 / 0.84 and 6000 / 1.26 are from the finer run (`FINE=2`, twice the points). The first run was 0.7 to 0.8 mm too kind.

- **The rule:** a stiff bundle bows up to the ceiling and meets the parked ones. Its shape depends on EI divided by pull, so the
  wheel's weight has to match: keep EI / pull **well** under 4,800 mm²: at that value it just works at EI 2000 and no longer at 4000. The cost is more drag on the head.
- Lowering the entry (Z 620, 640) or pointing it 45° down makes it worse, not better.
- **Tight spot:** passing bundles come within 5.0 mm (to their centre) of a neighbour's rails at EI 2000, so about 0.4 mm of air. The
  rails' low ends need flaring or thinning. Stiff bundles overlap them by 1 mm.
- **The collar must pass over the rear hump.** When a head works in the rear rows, its bundle is as short as 124 mm, so the collar
  goes into the entry: at 19 % of positions, up to 54 mm past it. The planned hump is an open saddle, so a low collar with two
  side pins can ride over it. A closed tube or ring there would jam.
- **Does the collar really climb?** Yes, in a model where it slides freely on the rail: [coat-hook-bench.md](coat-hook-bench.md). It stops 8 mm short
  of the top. That page also has a printable test kit.
- Different from the retired dock lever (#338): no lever, no cable, nothing to break and leave an arm down.

## 2. Runway

#312 tried fixed brackets up to 228 mm forward and still had 5 % touching. Nobody went all the way. A fixed channel under the
ceiling (Z 668) carries each bundle from today's rear entry to a rounded mouth **above its own dock** (Y 50).

- 0 % touching at EI 2000 (12.5 mm between centres), 4 % at 6000. At Y 90: 2 %. Lower mouths (Z 635) touch more: 4–8 %.
- The ceiling is empty there. Only the LED channels are near, at the side walls and lower down.
- Cost: two plain bends, the hump and the mouth, so the most drag of the six.

## 3. Ceiling drawer

The runway, with the slack stored **in** it. The bundle comes in from the rear exit, runs forward, goes back round a flat wheel
(R 30) on a sled, and forward again to the mouth. A light constant-force spring pulls the sled back: a badge reel, #218's idea.

- Two legs 60 mm apart, plus the bundle, are 69 mm wide; the lanes are 76 mm at the tightest. The third leg runs on a second layer.
  The tray is about 22–25 mm thick, under the ceiling.
- Sled travel: about 210 mm. The space is there (Y 90–440).
- It removes the arms **and** the wheels, weights and humps behind the gantry.
- Risks: the most parts of the six, in the hottest place of the chamber, and the most to take apart to change a tube.

## 4. Breathing loop

Like the clock spring behind a car's steering wheel. Each bundle lies as **one flat turn** in a shallow tray on the roof behind the
EMU, and comes in at Y 230. Head far away: the turn shrinks to R 32. Head home: it grows to about R 80. That takes up all 300 mm. The
bundle's own stiffness makes it grow again, so there is no wheel, weight or spring.

- Size: three loops side by side, two layers, about 25 mm high, in the EMU's shadow.
- Pull (EI / 2R²): 0.16 N parked, 1.0 N at the far corner. After friction, roughly 1.8 N on the head at worst and only 0.09 N to
  wind back. **That is the weak point.** At EI 6000 it pulls 2.9 N before friction: too much.
- The filament goes round one more full turn.
- With the coat hook and today's exits it would need 205 mm loops and roof holes the collar fits through: 2 % touching, no arms,
  no wheels, no weights.

## 5. One tube (dropped)

**Owner, 2027-01-01: no.** It works against the reasons for having several heads: fast colour changes, preheated heads, less waste.
Kept here for the record.

Don't route five bundles; route one. A single tube goes to the **carriage**. Parked heads keep a stub of their own filament. At a tool
change the filament is cut at a joint above the head, the EMU pulls it back and sends the next one.

- No purging, because each head keeps its own colour. It is halfway between a toolchanger and a filament changer.
- **Time:** about 22 s more per change at Happy Hare's normal 160 mm/s, 15 s at its 300 mm/s ceiling (1.3 m of tube, my estimate). 500
  changes: 2–3 hours. Bondtech quotes about 14 s for an INDX change.
- The five cables stay. Contacts can't simply replace them: the O2S is a USB board, and Klipper shuts down when a board
  disappears. But a cable alone is thinner, and probably softer, so it suits the coat hook.
- A tube alone is not enough to skip the hook: PTFE only, from today's exits, still touches at 21 %.
- The tool change gains a cutter and a filament joint, each a new way to fail. The biggest change of the six.

## 6. Swap the roof round

Way G of the last study, finished. Move the EMU back by 280 mm (Y 195–489), which frees the front of the roof. Put the mouths at Y 50
and a flat take-up (the drawer of idea 3) on the roof under a low lid.

- Same touching as 2, with only one plain bend: the least drag of the six. Everything that slides is outside the heat.
- Costs: the spools move 280 mm further from the door side, behind a 25–30 mm step. The tubes from the EMU's rear must come forward again.
  The Hexa board and the cable exits at the rear have to be fitted around it.

## Drag, compared by hand

Plain bends at μ 0.2, wheels at 0.03, both assumed. Source pull 0.42 N, except the loop. Worst position.

| | Plain bends | On the head, drawing out | Left over, going back |
|---|---|---|---|
| Arms | 257° | 1.1 N | 0.16 N |
| 1 Coat hook | up to 150° | 0.8 N | 0.23 N |
| 2 Runway | up to 277° | 1.2 N | 0.15 N |
| 3 Drawer | up to 170° | 0.8 N | 0.21 N |
| 4 Loop | up to 170° | 1.8 N | 0.09 N |
| 6 Roof swap | 80° | 0.6 N | 0.28 N |

With the heavier wheel for a stiff bundle, multiply by the pull: the hook at 1.26 N gives about 2.3 N.

## How stiff is the bundle?

**First look at the real one (owner's photos, 2027-01-01): about 1,800–2,800 N mm² with filament in it.** So it is near the 2000 we assumed. An
earlier version of this page expected more, from PTFE's data sheet (345–620 MPa). That was wrong or doesn't apply to this tube.

- The range is an estimate: the filament's stiffness and curl are assumed, and most of the bend in the photos is curl, not weight.
  [coat-hook-bench.md](coat-hook-bench.md) has a test that cancels the curl.
- **Curl isn't in any shape on this page.** The filament wants to lie in a circle of about 60 mm radius and can turn inside the tube.
- It still matters for the arms: they were accepted at 2000, where they touch at 2 % of positions. At 7000 it is 20 % (worst tool).

## Tried and dropped

- **Just let them rub:** the active bundle mostly passes under the parked ones, but changes sides 19 times over the walks. It could hook over one.
- **A fixed-length drag-chain fold, or a steel-tape spine:** on paper only. Parked folds would hang 200 mm out over the work, where the active bundle passes.
- **One weight shared by all five wheels:** on paper only. Lifting it for one tool spills slack from the other four.
- **A coiled bundle:** on paper only. Three turns multiply the filament's friction by about 7 at μ 0.1.

## What this doesn't show

- Static shapes, no friction in the shapes, no contact between bundles. "Touches" means centres closer than 9.2 mm.
- The mouths are points. A real one is about 80 mm wide at R 35 and the lanes are 76–92 mm apart.
- Nothing is drawn or checked against the model as solids: rails, trays and lids are sizes, not parts.
- The collar was checked while docking straight in. Catching it at speed, or with a wobbling bundle, needs a real test.
- Ideas 3, 5 and 6 are worked out from sizes and idea 2's shapes; their mechanisms aren't modelled. Two layers of loops (4) aren't either.

## Cheapest next test

1. Measure the bundle's stiffness on a kitchen scale, as in [coat-hook-bench.md](coat-hook-bench.md) (#3).
2. For the coat hook: print the bench kit from the same page.

## Run it again

```bash
python3 cad/studies/test_no_arm_ideas.py
python3 cad/studies/no_arm_ideas.py rub rub_ei4000_pull0.84 rub_ei6000_pull1.26     # any names in IDEAS; about 20 s each with 6 workers
SHAPES=shapes.json python3 cad/studies/no_arm_ideas.py rub runway_y50_z668
python3 cad/studies/no_arm_ideas_fig.py shapes.json
SWING_EI_INDEX=2 ... python3 cad/studies/bowden_swing_arm.py                        # the arms, stiff; the rest as in rear-docks.md
```

Sources: [Happy Hare parameters](https://github.com/moggieuk/Happy-Hare/wiki/Happy-Hare-Parameters),
[Bondtech INDX](https://github.com/BondtechAB/INDX), [PTFE handbook](http://www.rjchase.com/ptfe_handbook.pdf),
[O2S toolboard](https://ldomotion.com/products/16607023627221717). I found no build using ideas 1 or 4, but I didn't search widely.
