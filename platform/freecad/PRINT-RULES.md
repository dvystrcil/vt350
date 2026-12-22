# Rules for a printed part

How to shape a part so that it prints well and holds. They work for any FDM printer and need no AI: read the rule,
model the part, run the check. Every size comes from your printer's own data file, so change the numbers there, not here.

- **Your printer's numbers** are in one JSON file, the *print profile*. The VT350's is
  [`cad/data/print-profile.json`](../../cad/data/print-profile.json); copy it and put in your own.
- **The helpers** are FreeCAD Python: [`printchamfer.py`](printchamfer.py), [`teardrop.py`](teardrop.py) and
  [`floating.py`](floating.py).
- **The check** is one command, [`printcheck.sh`](printcheck.sh) (rule 9).

## 1. Choose the print direction first

Everything below depends on it. A print is weakest where one layer sits on the next, so a load must not pull the
layers apart.

1. List the loads on the part: what pulls, bends, snaps or clamps it.
2. For each load, find the direction in which it **stretches** the plastic. A bent arm stretches along its length, on
   the outside of the bend. A hook stretches along its shank.
3. Turn the part until each stretch runs **along** the layers, not across them.
4. If one load must cross the layers, keep it small. Make the section there thicker, or carry the load with a screw.
5. Then choose the direction with the fewest overhangs, among those that hold.

The **Print note** button of [Print Preflight](../freecad-workbench/README.md), our FreeCAD workbench, suggests a direction by these steps, and draws its
layers on the model. Check the suggestion: it only knows the loads you gave it.

Example: a clip that snaps over an edge is printed lying on its side. Its profile is then drawn in every layer, and the
jaw flexes along the layers. Printed standing up, the same jaw splits between two layers.

**Consider FEM for every part, and write down the answer**, also when it is no. FreeCAD brings the tools (gmsh and
CalculiX), and [`platform/fem/solid.py`](../fem/solid.py) runs them.

- **Run it** when a load must cross the layers, when two print directions both look possible, or when a break would
  damage something or hurt someone.
- **Skip it** when nothing much pushes on the part, or when every load clearly runs along the layers in a thick section.
- **What it tells you:** how hard a load pulls the layers apart, and which print direction is better for that load.
- **What it can't tell you:** whether you forgot a load, guessed its size wrong, or chose a bad fit. It also treats the
  part as solid plastic, so a part with infill is weaker than it says.
- **It can rank two directions, but not promise that a part holds**, until the layer strength of your own filament and
  settings has been measured ([#448](https://github.com/dvystrcil/vt350/issues/448), which also makes this one command).
  Until then, start from [the dock end bracket's script](../../cad/studies/dock_end_bracket/endbracket_fem_fc.py).

**See the rules in one finished part:** [the CYD desk stand](WORKED-EXAMPLE.md), with the reason for each shape.

## 2. First-layer edges: one small chamfer

- Chamfer the outside edges of the face on the bed by `chamfer.first_layer`. The first layer is squeezed and spreads
  (elephant's foot), and the chamfer gives it room.
- It is one tuned size. Don't step it, and don't round it to whole layers.
- Never put a fillet on a bed edge: its first layers are almost flat overhangs.
- Leave holes sharp, unless a flat-head screw needs its countersink.
- Leave an edge sharp where two printed halves are clamped face to face.
- An edge beside a face too narrow for the chamfer stays sharp. **Look at each one**: the helper skips it.

## 3. Top edges

Chamfer them by `chamfer.top`, or less on a narrow face, always in whole layers (`chamfer.top_step`).

## 4. Bores: never assume one prints round

The top of a bore lying flat is a bridge, and it sags.

- Draw the bore as a plain circle. Let `teardrop.py` add the point, at the size in the profile.
- **The point is shallow:** its tip stands only `teardrop.apex` above the circle. It gives the seam a place and breaks
  the bridge. It has no flat on top.
- **Never draw a point by hand, and never make it steeper to satisfy a slicer's support warning.** A steep 45° to 55°
  point leaves a tall notch over the hole. Look at how wide the gap is in that layer instead.
- A tilted bore gets the same point once its upper wall is flatter than `teardrop.overhang_deg`.
- An upright bore that ends in a roof gets a cone over it, at `teardrop.flank_deg`. That angle is for these cones only.
- Keep a bore round where its roundness locates something: a magnet, a bearing, a press fit. Write it down as an
  exception.

## 5. Walls: count lines, not millimetres

A nozzle lays lines of a fixed width. A wall between two whole counts gets gaps or thin filler.

- Make a thin wall a whole number of lines. Lines overlap a little, so with 0.42 outer lines, 0.45 inner lines and 0.2
  layers:

  | Lines | 2 | 3 | 4 | 6 |
  |---|---|---|---|---|
  | Wall, mm | 0.80 | 1.20 | 1.61 | 2.43 |

- `wall.min_lines` is the least that counts as a wall at all. A wall that carries a load needs more: start at 4 lines.
- Make floors, lips and pocket depths a whole number of layers. `wall.min_floor_layers` is the least.
- Look for thin places **after** the holes, chamfers and clearances are cut. They are what makes a wall thin.
- Leave no slivers, ledges or grooves without a purpose: each one breaks up the tool path. If nothing moves through a
  gap, fill it.

## 6. Clearances and fits

- Every place where the part touches something needs a number **and a reason**: slides, turns, presses, or just clears.
- Take the number from a printed test piece on your own printer. Print the fit alone first, in three sizes.
- Cut a clearance only where something moves. Clearing all round for a motion that goes one way wastes the wall.
- After you add a clearance, measure the wall that is left (rule 5).

## 7. Inside corners

A sharp inside corner is where a crack starts.

- Round it if nothing has to fit into it.
- If a square part has to fit, cut a small cylinder down the corner. It relieves the stress and clears the square edge.
- Then measure the wall behind the relief. Move or shrink the relief if the wall falls under rule 5.

## 8. The print note

A few lines beside the part, in `<part>.print.json`, that say what the geometry can't. `printcheck.sh --init <part.step>`
writes an empty one.

```json
{
  "up": [0, 0, 1],
  "why_up": "on its side: the jaw's profile is in every layer",
  "loads": [{"what": "the jaw flexes over the edge", "stretch": [0, 1, 0]}],
  "fits": [{"what": "M3 screw in its bore", "clearance": 0.4, "why": "free fit; the nut pulls it tight"}],
  "exceptions": [{"rule": "bore", "at": [12, 0, 4], "why": "a magnet is pressed in: it must stay round"}]
}
```

- `up`: the print direction, in the part file's own axes.
- `stretch`: the direction from rule 1. A stretch within 45° of `up` fails, unless `"accepted"` says why it holds.
- `loads` and `fits` can be a sentence when there are none: `"none: a cover, nothing pushes on it"`.
- `exceptions`: `rule` is `bed`, `bore` or `wall`; `at` is the place the check printed. It covers 1 mm round it, or
  `"within"`.

## 9. Before you print

1. Run the check: `platform/freecad/printcheck.sh <part.step>`. It fails on a missed bed chamfer, a bore with no point or
   a steep one, a thin wall or floor, and an incomplete note. It warns about edges with no room for the chamfer, and
   about sharp inside corners. **It can't tell whether your loads and fits are right, or all there.**
2. Slice the part in its print direction. [`slice-check.py`](../parts/slice-check.py) reports supports, bridges and time.
3. Look at the layers through each thin wall, bore and joint.
4. Check that a support can come out: room for pliers, something to grip, and a straight way out.
5. Check that the parts can be put together, one after another. Fitting in the final place isn't enough.
