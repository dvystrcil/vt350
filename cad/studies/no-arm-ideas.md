# Study: six ways to drop the bowden arms without a bigger printer

A study, not a design. Nothing in the model changed (lite-92, read-only). Follows [rear-docks.md](rear-docks.md) and #312.

**The question (owner, 2027-01-01):** four to six ideas, novel ones welcome; the printer is already large. So all six keep
today's gantry and front docks, and none goes outside today's outline (the EMU already stands 330 mm above the roof).

![The six ideas](no-arm-ideas.png)

## Answer

**Keep the arms.** Corrected a second time, 2027-01-01: the runway and the roof mouths clear the other tools, but **the bundle won't slide through them**.
A guide that forces a stiff bundle round a tight bend pinches it, and the weight behind the gantry can't pull the slack back. See [Drag with a stiff bundle](#drag-with-a-stiff-bundle).
None of the six ideas is recommended.

**First correction, the same day, after the owner asked how the other tools miss the hanger: they don't.** The table below counts bundles against *bundles*.
Against the other tools' *parts*, the coat hook fails and the runway clears, if its bell is small. See [With real parts in the way](#with-real-parts-in-the-way).

| | Idea | New parts per tool | Moving parts | Touches a parked bundle, soft / stiff bundle | Outside size |
|---|---|---|---|---|---|
| – | No arms, nothing else | 0 | – | 27 % / 37 % | same |
| – | Today's plan: swinging arms | 14 | arm, roller, chain | 2 % / 20 % (worst tool) | same |
| 1 | Coat hook: **fails**, 18–23 % hit another tool's hanger | collar + 2 rails, open hump | none | 0 % / 13 % with a heavier wheel (37 % without) | same |
| 2 | Runway, R 25 bell: **fails**, pinches the bundle | channel + bell | none | 0 % / 0 %; hits a bell: 0 % / 1 % | same |
| 3 | Ceiling drawer: **fails**, it has the runway's elbow | tray lane, sled, wheel, spring | sled | 0 % / 4 % (as 2) | same |
| 4 | Breathing loop | tray | none | 4 % / 7 % | same (25 mm, behind the EMU) |
| 5 | One tube (**dropped by the owner**) | joint and cutter, once | cutter | tube: 0 %, there is only one | same |
| 6 | Swap the roof round, R 35 bell: **fails as drawn**, pinches the bundle | bell, flat take-up | sled | 0 % / 0 %; hits a bell: 0 % / 0 % | 25–30 mm lid in front of the EMU |

"Soft" is EI 2000, "stiff" 6000 (arms: 7000). Ideas 1 and 2 keep the plan's U and weighted wheel behind the gantry.

**What is left without arms:** 4 (the breathing loop) was already weak on pull and hasn't been recalculated. 6 could work with a *wheel* at the bend instead of
a tunnel (R 53 or so, as on the old dancers), but that needs more height on the roof, and the EMU still has to move. Neither is worth it while the arms work.

## With real parts in the way

![What passes through tool 3's lane](no-arm-solids.png)

`no_arm_solids.py` measures the active bundle against the other tools' hangers, bells and channels. Heads are never the problem: nothing on them reaches
above Z 562, and the lowest of these parts is at Z 582.

| Part | EI 2000 | EI 2800 | EI 6000 | Closest at 2000 |
|---|---|---|---|---|
| Coat hook, as in the bench kit | **18–23 %** | – | – | 14–16 mm of overlap |
| Coat hook without its flare, or only a slim rail | 8–10 % | – | – | 7–11 mm of overlap |
| Runway, R 35 bell | 3–4 % | 6 % | 8 % | 5 mm of overlap |
| Runway, R 30 bell | 0 % | 0.6–1.6 % | 1.1–4.3 % | 1.1 mm of air |
| **Runway, R 25 bell** | **0 %** | **0 %** | 0.2–1.1 %, by 0.3 mm | 9.8 mm of air |
| Roof bell, R 35 (idea 6) | 0 % | 0 % | 0 % | 12.6 mm of air |

Percent of head positions; a range is from grids of 85 and 30 mm (hook: 85 and 50). All at a pull of 0.42 N.

- **Why the hook fails:** it hangs at Y 82–225, Z 582–700. A bundle going from a head at the front to its own rear entry climbs through exactly that space.
  The first study only compared it with two thin lines for the rails.
- **Why the bell's size matters:** every printing head is *behind* a mouth at Y 50, so the bundle comes down out of the channel and turns back under it.
  An elbow plus a bell of R 35 reach down to Z 603, where the other bundles pass. At R 25 they end at Z 623.
- **No bundle touches a bundle** in any bell case. The closest pair at EI 2000 has 16 mm of air or more.
- **Space:** in lite-92 only the arms (which go), today's bundles and the camera are in the way of the channels. The camera's top is Z 649, the channel's underside Z 661.

## Drag with a stiff bundle

The December work on #312 had a rule this study missed: **the sliding side may bend only where it is free or rolling.** The drag table further down counts a limp
cord, which presses on a bend with pull × angle only. `guide_drag.py` adds the stiffness.

| Guide, pull 0.42 N | Limp cord | EI 700 | EI 2000 | EI 2800 | EI 6000 |
|---|---|---|---|---|---|
| Arms: hump, open saddle, 107° | 0.8 N | 0.8 | 0.8 | 0.8 | 0.8 |
| Arms: chain at the tip, 150° | 1.1 N | 1.1 | 1.1 | 1.1 | 1.1 |
| **Runway: elbow R 25 and bell** | 0.8 N | 5.7 | **18** | **26** | 58 |
| **Roof mouth: elbow R 35 and bell** | 0.8 N | 3.2 | **10** | **15** | 33 |

That is how hard the bundle presses on the walls. Times the friction, it is the drag.

- **Why a tunnel is different:** left to itself, a pull of 0.42 N bends a bundle of EI 2000 no tighter than about R 49 in a quarter turn. Anything tighter has to be forced, by
  pushing on both walls. An open saddle has no outer wall, so stiffness adds nothing.
- **Going back is what fails.** The weight has 0.42 N. At a friction of only 0.1, the runway's elbow alone holds 1.8 N and the roof mouth 1.0 N. The slack would stay out.
- **Drawing out**, at friction 0.2 and EI 2000: runway 3.6 N on the head, roof mouth 2.2, arms 1.05.
- **More room in the elbow helps, but not enough:** 2 mm spare each side instead of 0.3 gives 5.6 N, so 0.6 N of drag at friction 0.1.
- **A wider tunnel isn't a way out either:** R 70 still presses with 4.7 N, R 100 with 3.0.
- **The arms aren't free of sliding.** The bundle slides over the hump and through the chain; only the wheels behind the gantry roll. They escape the pinch because the hump is open
  and the chain turns with the bundle. That last part is an assumption: joint friction and the grip of the chain's slit aren't counted.
- **If the bundle stays bent instead of springing back** (the owner says it isn't elastic), these numbers don't describe it well. It still has to be bent and straightened each time
  it passes a fixed bend, which also takes force. So that doesn't rescue the elbows.

## 1. Coat hook (fails)

**It hits the other tools' bundles; see the section above.** The rest of this section is about bundles against bundles, and still holds for that.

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

## 2. Runway (fails: it pinches)

**The bundle won't slide back through the elbow; see the section above.** What follows is about clearance, and still holds for that.

#312 tried fixed brackets up to 228 mm forward and still had 5 % touching. Nobody went all the way. A fixed channel under the
ceiling (Z 668) carries each bundle from today's rear entry to an elbow and a trumpet bell **above its own dock** (Y 50).

- With a real R 25 bell: nothing touches at EI 2000 or 2800. At 6000 it brushes a bell at 1 % of positions.
- The first numbers took the mouth as a point: 0 % touching at EI 2000 (12.5 mm between centres), 4 % at 6000. At Y 90: 2 %.
- The tightest bend in the free part is also about R 30.
- The ceiling is empty there. Only the LED channels are near, at the side walls and lower down.
- Cost: two plain bends, the hump and the mouth, so the most drag of the six even for a limp cord.

## 3. Ceiling drawer (fails with the runway)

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

## 6. Swap the roof round (fails as drawn)

**Its elbow pinches the bundle too, a little less; see [Drag with a stiff bundle](#drag-with-a-stiff-bundle).**

Way G of the last study, finished. Move the EMU back by 280 mm (Y 195–489), which frees the front of the roof. Put the mouths at Y 50
and a flat take-up (the drawer of idea 3) on the roof under a low lid.

- Clears everything with a full R 35 bell, at every stiffness tried, because the elbow is above the roof. Only one plain bend. Everything that slides is outside the heat.
- Costs: the spools move 280 mm further from the door side, behind a 25–30 mm step. The tubes from the EMU's rear must come forward again.
  The Hexa board and the cable exits at the rear have to be fitted around it.

## Drag, compared by hand (limp cord only)

**Too kind to 2, 3 and 6:** this counts no stiffness. Kept for the arms, the hook and the wheels.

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
  The scale test in [coat-hook-bench.md](coat-hook-bench.md) was dropped: the bundle doesn't spring back, so one stiffness number doesn't describe it well.
- **Curl isn't in any shape on this page.** The filament wants to lie in a circle of about 60 mm radius and can turn inside the tube.
- It still matters for the arms: they were accepted at 2000, where they touch at 2 % of positions. At 7000 it is 20 % (worst tool).

## Tried and dropped

- **Just let them rub:** the active bundle mostly passes under the parked ones, but changes sides 19 times over the walks. It could hook over one.
- **A fixed-length drag-chain fold, or a steel-tape spine:** on paper only. Parked folds would hang 200 mm out over the work, where the active bundle passes.
- **One weight shared by all five wheels:** on paper only. Lifting it for one tool spills slack from the other four.
- **A coiled bundle:** on paper only. Three turns multiply the filament's friction by about 7 at μ 0.1.

## What this doesn't show

- Static shapes, no friction in the shapes, no contact between bundles. "Touches" means centres closer than 9.2 mm.
- The bells and channels are simple shapes in `no_arm_solids.py`, not drawn parts. In `no_arm_ideas.py` the mouths are still points.
- Ideas 3 and 4 haven't had the real-parts check. The drawer (3) needs the same elbow and bell as 2.
- The collar was checked while docking straight in. Catching it at speed, or with a wobbling bundle, needs a real test.
- Ideas 3, 5 and 6 are worked out from sizes and idea 2's shapes; their mechanisms aren't modelled. Two layers of loops (4) aren't either.

## Next

**Print the arm (#312): the chain links first, then one arm**, and pull the real bundle through it. That tests the real thing, so the bench tests this page used to ask for
(stiffness on a scale, sliding round a 41 mm pipe) aren't needed. The owner pointed out that the stiffness test didn't suit this bundle anyway.
Don't print the coat hook's bench kit.

## Run it again

```bash
python3 cad/studies/test_no_arm_ideas.py; python3 cad/studies/test_no_arm_solids.py; python3 cad/studies/test_guide_drag.py
python3 cad/studies/guide_drag.py                   # the pinch in tunnels; about a minute
python3 cad/studies/no_arm_solids.py                # real parts in the way; about a minute. STEP=30 for a finer grid
python3 cad/studies/no_arm_solids_fig.py
python3 cad/studies/no_arm_ideas.py rub rub_ei4000_pull0.84 rub_ei6000_pull1.26     # any names in IDEAS; about 20 s each with 6 workers
SHAPES=shapes.json python3 cad/studies/no_arm_ideas.py rub runway_y50_z668
python3 cad/studies/no_arm_ideas_fig.py shapes.json
SWING_EI_INDEX=2 ... python3 cad/studies/bowden_swing_arm.py                        # the arms, stiff; the rest as in rear-docks.md
```

Sources: [Happy Hare parameters](https://github.com/moggieuk/Happy-Hare/wiki/Happy-Hare-Parameters),
[Bondtech INDX](https://github.com/BondtechAB/INDX), [PTFE handbook](http://www.rjchase.com/ptfe_handbook.pdf),
[O2S toolboard](https://ldomotion.com/products/16607023627221717). I found no build using ideas 1 or 4, but I didn't search widely.
