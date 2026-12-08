# Bare-bundle U pull test (by hand)

vt350#312. The owner's idea (2026-12-08) is to replace the dancer sheaves with something simpler. The bundle hangs in
a U between two legs, in the same planes and on the same leg positions as the dancers (107.2 mm apart), with no wheel.

The pull at the arm has two parts:

- **The U's own tension (T_bot).** The bundle's stiffness tries to straighten the U, and that pulls on both legs. It
  depends on the bundle and the U's size, not on how deep the U hangs. Nobody has measured it: the bundle's stiffness
  is still open (#3).
- **The bundle's weight up the return leg.** That's the bundle's weight per mm times the height, which a scale gives.

The dancer gives 0.37–0.47 N at the arm. If T_bot plus the weight term comes out near that, the bundle alone can do the
dancer's job, with guides but no wheel and no chain. If it comes out much lower, the chain U (34 links) is the fallback.

## The jig

`cad/studies/dancer_u_pull_jig_fc.py` builds it; `jig.stl` is in `~/Documents/VT350/prints/dancer-u-pull-jig/`. 3D:
https://fc-viewer.sirddail.net/#/m/dancer-u-pull-jig/1

- One piece, 160 × 190 mm with a 60 mm foot, about 148 g. Print it lying on its back plate; it needs no support.
- Two legs 107.2 mm apart. An outer rail runs the full height beside each leg, as the outer guide bars would in the
  printer. Two tunnels per leg sit above the U's highest point, as the inner bars would.
- Three ticks on the plate mark where the bottom of the U sits at three depths: tick 1 (10 mm long, highest), tick 2
  (20 mm), tick 3 (30 mm, lowest).

## What you need

- The jig.
- A kitchen scale that reads to 0.1 g.
- About 600 mm of the real bundle: the PTFE tube and the O2S cable, held together the same way as on the printer.
- 1 zip tie.
- A piece of string, and something fixed above the scale to tie it to (a shelf, a clamp on a stand). It must not
  stand on the scale.
- A ruler.

## Steps

1. Weigh the jig alone. Record it as J.
2. Measure the bundle's length. Record it as Lb.
3. Weigh the bundle alone. Record it as B.
4. Push one end of the bundle down through both tunnels on the zip-tie side.
5. Put the zip tie tightly round the bundle just above the upper tunnel. The zip tie must stop the bundle from sliding
   down.
6. Bend the bundle into a U. Push the other end up through both tunnels on the other side, from below.
7. Tie the string to the very end of that leg, not partway along it.
8. Put the jig on the scale. Make sure the jig and the bundle touch only the scale.

CAUTION: Keep the string and its support clear of the scale and the jig. A touch changes the reading.

9. Tie the string to the fixed point above. Adjust the string until the bottom of the U is level with tick 1.
10. Make sure the leg above the jig hangs straight up.
11. Wait 10 seconds. Record the scale's reading as R, and the height of the bundle's end above the table.
12. Lift the end 20 mm, then lower it back to tick 1. Record the reading again (coming down).
13. Lower the end 20 mm, then lift it back to tick 1. Record the reading again (coming up).
14. Do steps 9 to 13 for tick 2 and tick 3.
15. Remove the bundle from the jig. Bend it by hand into a U of the same size and let it go. Record what it does: it
    springs open, it stays, or it closes.

## Results

Record them here (or in a comment on #312). Claude does the arithmetic: the pull at the string is J + B − R, less the
weight of the bundle up the return leg.

| Tick | String end height above the table | R (settled) | R (coming down) | R (coming up) |
| --- | --- | --- | --- | --- |
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

J = ____ g  B = ____ g  Lb = ____ mm

What the two readings at each tick tell us:

- **The same at all three ticks:** T_bot doesn't depend on the depth, as the estimate assumes.
- **Down and up differ:** that is friction in the tunnels. Half the difference is the friction.
