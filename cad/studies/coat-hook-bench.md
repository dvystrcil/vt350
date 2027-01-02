# Study: a bench kit for the coat hook

> **Stopped 2027-01-01: don't print this.** On the printer, other tools' bundles would hit the hanger at 18–23 % of head positions. This kit has one dock, so it
> can't show that. See [With real parts in the way](no-arm-ideas.md#with-real-parts-in-the-way). The stiffness test at the end was dropped too: this bundle doesn't spring back, so the test doesn't suit it.

Idea 1 of [no-arm-ideas.md](no-arm-ideas.md): a collar on the bundle rides up two fixed rails as the head docks, so a parked bundle hangs near the
ceiling. The frame isn't built, so this kit copies **one dock** on an upright board: the lock, the rails and the rear entry sit at the printer's
own heights and distances. Your hand is the gantry. A weight on a string is the wheel behind it.

![The kit, docked](coat-hook-bench.png)

## What it should show

1. Does the collar find the rails every time, also when the bundle arrives curled or off centre?
2. Does it climb to the top, and stay there?
3. Does it slide back off when the head leaves?

It can't show whether bundles of *different* heads miss each other, heat, or speed.

## What the model says will happen

The collar flies free, lands on the rail, and is dragged up by the bundle, which can't stretch. It settles **8 mm short of the top**, at every stiffness.

| Bundle stiffness (EI) | Pull | The collar lands when the head still has | Push on the head |
|---|---|---|---|
| 700 | 0.42 N | 70–80 mm to go | 0.6 N |
| 2000 | 0.42 N | 50–60 mm | 0.6 N |
| 4000 | 0.84 N | 40–50 mm | 1.1 N |
| 6000 | 1.26 N | 30–40 mm | 1.6 N |

No friction and no curl in these numbers. The real push will be higher.

## Print

STLs are in `~/Documents/VT350/prints/coat-hook-bench/`, already the right way up. PETG, 0.2 mm layers, **supports off**. About 2 h 25 min and
120 g in all.

| File | What it is |
|---|---|
| `cheek_post` | back rail, with three posts |
| `cheek` | front rail |
| `collar` | goes on the bundle |
| `head_block` | the "head" you push |
| `ledge` | the head's path, with its docked stop |
| `guide` | the rear entry |
| `roller` | for the string |

Also needed:

- a flat board, about 750 × 300 mm and at least 18 mm thick, that can stand upright
- #8 (4.2 mm) wood screws: 3 × 50 mm, 4 × 19 mm, 1 × 32 mm
- small zip ties (2.5 mm), string, and a small bag of coins

## Build

![Screw places](coat-hook-bench-plan.png)

1. Mark the eight screw places. Measure from the board's left and bottom edges.

   | Screw | Part | From left | From bottom | Length |
   |---|---|---|---|---|
   | A | rails | 154 | 250 | 50 mm |
   | B | rails | 273 | 250 | 50 mm |
   | C | rails | 273 | 154 | 50 mm |
   | D | ledge | 45 | 55 | 19 mm |
   | E | ledge | 194 | 55 | 19 mm |
   | F | guide | 509 | 214 | 19 mm |
   | G | guide | 509 | 262 | 19 mm |
   | H | roller | 700 | 229 | 32 mm |

2. Drill 3 mm pilot holes.
3. Screw on the ledge and the guide.
4. Screw on the roller. Leave it loose enough to turn.
5. Stand the board upright.

Fit the bundle before the front rail goes on:

1. Lay the tube and the cable in the head block's channel. Put the tube in first, then the cable.
2. Tie them with two zip ties, through the block's two small tunnels.
3. Bend any spare cable and its plug out at the front, below the lower tie. Let the spare rest on the table.
4. Measure 168 mm along the bundle from the block's top. Mark it.
5. Put the collar's middle on the mark, with its pins on the underside.
6. Tie the collar with a zip tie in each pair of notches. Trim the tails. The heads go on top, not at the sides.
7. Stand the block on the ledge, against the stop.
8. Lay the collar in the back rail's slot, and the bundle between the guide's posts.
9. Put the front rail on. Drive screws A, B and C.
10. Tie the string to the bundle 50 mm behind the guide. Lead it over the roller and hang the weight on it.

| Bundle stiffness | Weight |
|---|---|
| up to 2000 | 43 g (9 US nickels) |
| 3000 | 64 g (13) |
| 4000 | 86 g (17) |
| 6000 | 128 g (26) |

## Test

1. Pull the block 120 mm away from the stop.
2. Push it back to the stop, slowly.
3. Look: did both pins land on the rails? Did the collar reach the top?
4. Pull the block away again. Did the collar come back down?
5. Do this 20 times. Count the misses.
6. Turn the bundle a quarter turn in the block, so its curl points sideways. Repeat.
7. Repeat with filament in the tube.

**It works if** there are no misses in 20, in each position. If it only misses with sideways curl, the rails need a wider mouth. If it stops halfway up,
add weight and write down how much.

## Measure the stiffness without the curl

The owner's first photos (2027-01-01) show the bundle bending through about 90° over the table's edge. Most of that is curl: the filament leaves the
tube in an arc of about 60 mm radius. Fitting both photos gives about 1,800–2,800 N mm² with filament, if the filament is 900–1,400 by itself.
Without allowing for the curl the same photos would say 400, and fit badly.

This test gives the number directly. Curl adds the same to both readings, so it drops out:

1. Put two equal blocks on a kitchen scale, with 150 mm between their inner top edges.
2. Lay the bundle across them.
3. Press down in the middle with a ruler until the bundle has dropped 5 mm. Read the grams.
4. Press 10 mm further. Read the grams again.
5. **Stiffness = 69 × the difference in grams.** For example, 30 g more is about 2,070.

Do it once with filament and once without.

## Files

```bash
python3 cad/studies/coat_hook_slide.py                     # where the collar goes; writes cad/data/coat_hook_slide.json, ~10 s
python3 cad/studies/test_coat_hook_slide.py
~/.claude/scripts/heavy-run.sh $APP freecadcmd $PWD/cad/studies/coat_hook_bench_fc.py     # the seven parts, ~15 s
python3 cad/studies/coat_hook_bench_fig.py                 # the screw plan
```

`coat_hook_bench.FCStd` holds each part as an editable history. Edit it, then run the script with `HOOKKIT_FROM=<file>`.

**Checks:** each part passes the print check and slices without supports. At 12 head positions and 4 stiffnesses the collar and the bundle clear the posts by
4 mm or more. Two notes from the print check: the collar's round pins stand on a small flat (an exception in its file), and its floor's two ends have no
bed chamfer. No FEM: the loads are under 2 N.
