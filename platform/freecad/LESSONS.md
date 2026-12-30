# What we've learned about FreeCAD

Things that cost us time, measured on the VT350 model (FreeCAD 26.3rc2 AppImage, one laptop), but true of FreeCAD in general. Each entry says how
we know it. **Keep this current while working:** add a finding the day it's measured, not in a later docs pass.

## Why the printer is slow to open: tessellation, not file size

- When the GUI opens a file it turns every visible solid into triangles (tessellation) before it can draw it.
  That, not reading the file, is most of the open time. Headless (no view) lite-48 opens in 8.5 s; the GUI takes ~125 s.
- **File size doesn't predict the cost.** lite-48 halved the file (214 → 110 MB, the frame extrusions rebuilt) and
  the GUI open only went 133 → 123 s. Timing each of the 1390 parts (131 s of tessellation in all):

  | Part | Each | Tessellation (all of them) | Why |
  |---|---|---|---|
  | 5 "Spring v1" | 0.1 MB, 3 faces | 19 s | one helical B-spline surface, ~144k triangles |
  | 5 bowden tubes | 0.02 MB, 4 faces | ~9 s | a 520 mm swept B-spline tube |
  | 5 O2S toolboards | 14.5 MB, 11,584 faces | 10.5 s | a populated PCB, 224 solids |
  | 90 `_MR` bearing parts | small | 8.6 s | toroidal raceways and balls |
  | 6 SpeedClips | **90 MB** raw (29 MB in the zip) | only 2.9 s | big file, cheap to draw |

- How to measure: `cad/studies/open_time.py` (GUI open + first draw, appended to `cad/data/logs/open_time.log`).
  Run it several times, alternating the models: one run varies by ±10 s; medians of 5–6 runs agree within ~1 s.
  For a single part, put 5 copies in a small test document and time that; it predicted the lite-49 saving exactly.
- **Finding the expensive parts:** `platform/freecad/tess_cost.py` (headless) times `Shape.tessellate()` part by part
  at 0.5 % of each part's box diagonal and ranks families and parts. It's a **ranking proxy**, checked against GUI
  opens of six families (each within about 2×). Don't trust its absolute seconds, and confirm any fix with GUI opens.
  - **`MeshPart.meshFromShape` with the GUI's own Deviation and angular defaults is NOT a usable proxy.** On lite-48
    it gave 44 s in all and missed the springs and bowdens, the GUI's two worst families (measured 2026-11-16). So
    the GUI's cost on those swept B-spline surfaces isn't just meshing at its default settings; why is still open.
- **After lite-50 the cost is spread thin** (`tess_cost.py`, 2026-11-16): 72 s across 1,280 visible parts, the
  biggest family 4.2 s (53 M3×8 screws), then SpeedClips, hub housings and 2510 fans at ~3 s each. More stand-ins
  give less and less back from here.

## Hidden parts are not tessellated (measured 2026-11-16)

Test documents with the 5 real springs, GUI open:

| The springs | Open |
|---|---|
| visible | 14.1 / 14.7 s |
| **hidden** (each spring's own Visibility off) | **0.3 / 0.2 s** |
| visible, but each inside a hidden App::Part | 15.5 / 14.8 s |
| hidden, then shown after the open | 0.6 s, then 14.7 s+ when shown |

- A hidden part's geometry is loaded, but its triangles aren't built until it's shown.
- **It's the part's own visibility that counts.** Hiding a parent assembly hides its children on screen, but they
  are still tessellated. Hiding a whole toolhead from the top of the tree saves nothing.
- The cost isn't gone, only deferred: showing the part later pays it then.

## Stand-ins: cheap in the GUI, the real part in renders

A stand-in is a cheap shape shown in place of an expensive part. The real part stays in the model, **hidden**, so it
costs nothing on open (above) and is there for renders.

- **How it's wired:** the stand-in sits beside the real part in the same App::Part, at its placement, in its colour,
  with a `StandInFor` property naming the real part.
  - The stand-in can be a shape (`Part::Feature`, the springs' tubes) or a coarse mesh (`Mesh::Feature`).
  - The render export (`platform/render/export_meshes.py`, rule `colours.standin_skip`) always walks the real part,
    though hidden, so it keeps its own bucket, colour role and motion group. It never exports the stand-in.
  - `RENDER_STANDINS=1` is a quick preview: it draws each real part with its stand-in's geometry instead of meshing
    the real shape (`colours.standin_source`).
  - A `Mesh::Feature` isn't a `Part::Feature`, so the passes, clash checks and part index, which walk
    Part::Features, don't see mesh stand-ins at all.
- **To see a real part in the GUI:** select it in the tree and press Space. That pays its tessellation then.
- **Springs (lite-49):** a plain tube fitted to the coil (`platform/freecad/standins.py`). Printer open: median 125.6 → 111.5 s.
- **Choosing a stand-in shape** (5 copies each, GUI open; the real parts as they are vs two generic stand-ins):

  | Part ×5 | Real | Coarse mesh (0.1 mm) | One box per solid |
  |---|---|---|---|
  | Spring | 14.4 s | – | tube 0.2 s, ring stack 2.3 s |
  | Bowden tube | 13.0–13.5 s | 0.3–0.6 s | – |
  | O2S toolboard | 12.6–13.1 s | 0.9–1.0 s | 0.9–1.0 s |
  | Smart Sensor | 8.0–9.4 s | 0.7 s | 0.5–0.6 s |
  | Heat block | 5.4 s | 0.3 s | – |
  | Bearing (18 parts) | 4.2–4.4 s | 0.3 s | 0.2 s |

  A coarse **mesh** (`Mesh::Feature`, already triangles, so nothing to tessellate) is about as fast as boxes and
  still looks like the part, so it works as one generic stand-in for any part.
- **lite-50:** mesh stand-ins for those five families (110 parts). Printer open, 3 alternating pairs: median
  120.7 → **83.6 s** (the test documents predicted ~40 s off; it was 37). The file grew 110 → 125 MB with the
  meshes stored. Since lite-47 the open went 133.5 → 83.6 s, and file size explained almost none of it.

## Linked objects (App::Link): tessellated once (measured 2026-11-16)

Five copies of a part as separate Part::Features vs one part plus `App::Link`s to it, GUI open (two runs each):

| 5 copies of | Separate copies | 1 part + links (part visible) | 1 part hidden + 5 links |
|---|---|---|---|
| O2S toolboard | 14.5 / 13.2 s, 16 MB | 3.1 / 3.1 s, 3 MB | 3.0 / 3.1 s |
| Bowden tube | 14.7 / 13.7 s | 3.2 / 3.1 s | 3.3 / 3.1 s |

- **Links share the original's triangles:** five links cost about what one copy does, and the file stores the
  shape once.
- **A hidden original is still tessellated if a visible link shows it.** Hiding saves nothing then: the links
  need its triangles. So stand-ins and links don't combine. To skip a linked part's cost, hide the links too.
- **Used from lite-51 (vt350#195):** 22 copies became links (SpeedClips, O2S boards, Smart Sensors and their mesh
  stand-ins, one carriage compound), found and made by `platform/freecad/dupes.py`. On a scratch copy of lite-50:
  file 124 → 67.7 MB, save 19.2 → 9.5 s, headless open 9.7 → 4.5 s, and the part index of all 1,395 parts identical.
  `dupes.py` finds 89 MB of copies in lite-50 in all; most of the rest are the ×5 toolhead parts.
- **What a link is to code that walks parts** (each found the hard way, 2026-11-16). `platform/freecad/linkgeo.py`
  handles all of it; walk parts through it:
  - A link is **not a Part::Feature**, so `isDerivedFrom('Part::Feature')` filters drop it silently.
  - A link has **no `getGlobalPlacement`**. Its global placement is its parents' times its own Placement
    (`linkgeo.gplace`). FreeCAD 26.3 deprecates `getGlobalPlacement` anyway (removed in 27.2, "does not handle Links").
  - A link **has `.Shape`** (and `.Mesh` for a link to a mesh): the target's raw geometry. Placed at `gplace(link)` it
    is exactly the copy it replaced. That Shape is a **Compound wrapper**: it has `.Solids` but no `.CenterOfMass`.
  - A link has **no `ShapeMaterial`**: it shows its target's. Read material and colour from
    `linkgeo.link_target(o)`.
  - **A link's view provider can carry a `ShapeAppearance` that isn't drawn.** The GUI draws the target's colours
    unless the link sets `OverrideMaterial` or `OverrideMaterialList`. lite-52's first GUI run read the link's own
    appearance and failed its colour check on all 1,001 links, which were in fact correct (2026-11-16). To check what
    a link shows: no override, then compare the target's appearance.
  - **A link shows its master's colour, so group copies by colour before linking** (`dupes.find(split=...)`). In
    lite-51, 32 copies were coloured unlike their master (some `Component21`s, the MR148ZZ shields, two extrusions).
  - **A fit within tolerance can still land microns off.** lite-51's zip ties fit their master but their links would
    have landed up to 3 µm away. `dupes.landing(group)` predicts each landing without changing the document; keep
    those copies real (`Group.drop`).
  - **Moving a master doesn't move its links**: each link places the target's raw shape by its own Placement
    (`test_links_fc.MovingMaster`). The motion player can move a head whose parts are masters of the other heads'.
    But editing a master's *shape* changes every link: unlink a copy before editing it alone.
  - A link appears in its target's **`InList`**: a check like "consumed by a leaf in its InList" must skip links.
  - **Names can be kept.** Remove the copy, then `addObject("App::Link", same_name)` gets that Name back, so motion
    groups and clash lists that name parts keep working.
- **Fitting a copy to its master** (`dupes.fit`), measured on lite-50:
  - Parts' raw geometry is often baked where it was imported (each SpeedClip's STL at its own spot, turned), so a
    copy is master × some rigid move, not master at the copy's Placement.
  - **FreeCAD's principal axes aren't always right-handed**: build the third from the cross product, or every
    candidate rotation comes out a reflection.
  - **A box-corner offset or principal-axes rotation is only near** (0.4 µm off on the SpeedClips). Refine with a
    least-squares fit on the matched vertices (Kabsch): the residual drops to ~1e-12 mm.
  - **An open mesh's `Volume` isn't stable**: lite-50's board stand-ins fit each other exactly, yet their volumes
    were 6431.0–6435.7 (areas within 3e-6). Group meshes by area and box size.
  - **A mesh's `BoundBox` includes its Placement** (a shape's raw copy doesn't): compare raw meshes.
  - **An L-shape is not a test of reflection**: it has a mirror plane, so its mirror image is a rotation of it. Use
    three unequal arms from a corner.

## File size: measure the zip, find the copies (measured 2026-11-16, lite-50)

- **An `.FCStd` is a zip; size it by the compressed entries** (`unzip -v`, column 3), not by raw `.brp` sizes. B-rep
  text compresses 3–7×: lite-50's SpeedClips are 90 MB raw but 29 MB of the 125 MB file. Of lite-50's 124 MB
  compressed, 106 MB is `.brp` shapes and 14.5 MB the lite-50 mesh stand-ins (`.bms`). It's a long tail:
  19 shapes over 1 MB hold 57 MB, and 440 between 10 kB and 1 MB hold 45 MB.
- **Each Part::Feature's shape is stored in full**, even when another object has the same shape. Equal zip CRCs
  find only byte-identical copies (23.7 MB in lite-50). A copy that has been moved differs in bytes. To find
  congruent copies, group solids by (volume, area, face count): in lite-50 that's 184 groups, and storing each
  once would save **80 MB**, 45 MB of it in the ×5 toolhead parts.
- **An STL turned into a solid is easy to spot:** every face is a planar triangle (the SpeedClips: 14,712 faces,
  all triangles, 4.9 MB compressed each). `removeSplitter()` doesn't rescue one: 14,712 → 10,085 faces, 30 s,
  and the result is **invalid**. Replace it with real geometry or a link.

## Materials: a model stores the UUID, the card lives outside (measured 2026-11-17)

- **A part's `ShapeMaterial` is saved as the material's UUID only** (`<Material uuid="..."/>` in `Document.xml`).
  Opened where no registered library has that card, the part silently comes back as `Default` (1e-9 kg/mm³): no
  error, no warning. Measured on FreeCAD 26.3 and the Flatpak 1.1.4.
- **A material made in a script and never saved to a library doesn't survive a reopen**, for the same reason.
  Make it as the editor's "Inherit New" does: `Materials.Material()`, `addPhysicalModel()` for each of the parent's
  models (else `setPhysicalValue("Density", ...)` raises "Property not found"), then
  `MaterialManager().save(library, material, "<Name>.FCMat", True)`.
- **Register the card folder before opening a model**: Preferences > Material > "Use materials from user defined
  directory", or `matlib.use_dir(path)` in a script (sets `Mod/Material/Resources/CustomMaterialsDir` and calls
  `refresh()`). The library then shows as "Custom". The setting is saved in `user.cfg` on exit, per install: the
  AppImage (`~/.config/FreeCAD/v26-3`) and the Flatpak (`~/.var/app/org.freecad.FreeCAD/config/FreeCAD/v1-1`)
  each need it.
- **The Flatpak has its own private `/tmp`**: a script under `/tmp` on the host isn't there. Pass it inline (`-c`).

## Gotchas

- **An object can sit in two Groups: walk up from the innermost one** (found 2026-11-19, lite-72, vt350#220). A part
  inside a group inside an `App::Part` is listed in the group's `Group` **and** the App::Part's. A walk that takes the
  first container it meets in `doc.Objects` (`par.setdefault(child, container)`) often gets the App::Part, and the
  path loses the groups in between: `export_meshes.py` wrote `Voron Trident v4 / Front right` where the part index had
  `Voron Trident v4 / Monolith gantry (…) / Front right`, so 510 parts' paths differed and the licence rules written on
  the index's paths missed 267 of them. Use `linkgeo.group_parents()` + `group_path()` (the innermost container),
  which both now share; tested in `test_group_parents.py`. Renders didn't change (no colour or selection rule names
  the dropped groups), only the paths.
- **Changing a linked part's shape: keep its Placement.** An `App::Link` applies its own placement to its target's
  geometry under the target's Placement. Setting `o.Shape` to a global-frame result (the usual `loc.Placement =
  container.inverse() * loc.Placement`) also rewrites `o.Placement`. The target still looks right, but every link to
  it moves: lite-62's first save shifted a dock's carriage copy (a link) 4.78 mm in Y. `transformShape(m)` with the
  default `copy=False` doesn't help: for a rigid `m` it only sets the shape's location, and the object's Placement
  replaces that. What works: rebuild the shape as a compound of its solids, each moved into the object's own frame
  (`solid.Placement = (container * P0).inverse() * solid.Placement`), with `P0` on top; or, simpler (measured
  2026-11-17, lite-67), with `copy=True`, which bakes the transform into the geometry and keeps cylinders and planes
  analytic (`transformGeometry` turns every face into a B-spline): `s.transformShape(P0.inverse().toMatrix(), True,
  False); s.Placement = P0; o.Shape = s`. That moved the target and its link 0.000 mm; `copy=False`, and "set
  `Placement`, then reset it", both put them 425 mm out. Then check every link's global shape (centroid and box), not
  just its volume (`cad/passes/lite62_trim_beacon_pads.py`, `cad/passes/lite67_dock_spacer.py`).
- **…but `copy=True` breaks a solid with offset-curve edges** (measured 2026-11-18, lite-68). `face.makeOffset2D(r)`
  gives `OffsetCurve` edges. A solid built from that face is valid, and so is a fuse with it, but after
  `transformShape(m, True, False)` it isn't (`isValid()` False). Changing only the location keeps it valid, but that
  doesn't survive the write (above). Fix: `face.makeOffset2D(r).toNurbs()` before extruding, so the edges are
  B-splines. `shape.fix(1e-7, 1e-7, 1e-7)` after the transform also repairs it. Check `isValid()` after the write,
  not only before it (`cad/passes/lite68_dock_pads.py`).
- **A model can hold more copies of a part than its main assembly shows** (lite-68). The dock keyslot plate had five
  copies: the Left / Right docks' own, two Part::Feature copies in the slot docks, and one App::Link. A pass that
  changes a part must find every copy by its target and shape (`linkgeo.link_target`, matching placement), not only
  by the label under the group it's working on. The "every other solid's box unchanged" check is what found the link.
- **A GUI script named `build.py` never runs.** FreeCAD runs a `.py` argument by importing it by its module name,
  and another module called `build` is found first. The GUI just sits there. Give scripts distinctive names.
- **A crash-recovery dialog blocks scripted GUI runs.** A document left open when FreeCAD was killed leaves an
  autosave in `~/.cache/FreeCAD/v26-3/Cache/FreeCAD_Doc_*/fc_recovery_file.*`, and every GUI start offers it.
  A scripted run waits behind that dialog forever. Move the folder aside.
- **Neither box is always tight on B-spline surfaces.** `Shape.BoundBox` follows the control polygon: a spring's
  box was 7.65 mm across, the coil 6.905. `optimalBoundingBox` (`litelib.obb`) can overshoot instead: 1.4 mm on the
  heat blocks' threaded ends, where `BoundBox`, the mesh and points along every edge all agreed. Both contain the
  shape, so take their overlap (`tight()` in `cad/passes/lite50_mesh_standins.py`).
- **`distToShape` is slow on a big multi-solid shape.** 60 points against the 224-solid O2S board took ~5 minutes.
  Check a point only against the faces whose box (enlarged by the tolerance) contains it.
- **A trimmed face's parameter range is the rectangle round it.** Sampling a grid over `ParameterRange` lands
  points off the face, for example on a plane face round a circular wire end. Sample edges instead, or check `isInside`.
- **`removeSplitter()` changes the shape it's called on.** If the result is invalid, the original is broken too.
  Call it on a copy.
- **A Part::Feature's `Placement` *is* its shape's placement.** Setting `o.Shape` (in the parent's frame) and then
  resetting `o.Placement` throws the offset away. It's only right under an identity parent; the door frame landed
  78 mm out. Check each part's position in the document after a pass, and diff the post-save part index.
- **Fasteners-workbench screws are `Part::FeaturePython`:** they regenerate from their properties. Move them by
  `Placement` only.
- **Imported extrusions break booleans** (94-pole B-spline edges, 0.005 mm gaps, a profile 0.002 out of flat), and
  their end faces carry the tapped bore. To rebuild one, take the profile from a slice in the middle
  (`platform/freecad/profile_lib.py`).
- **Headless `freecadcmd` has no `ViewObject`**, so no colours (an object's own `Visibility` property does exist).
  Our passes dry-run headless and save only from a GUI run.
- **A handed copy needs a mirror, not a turn** (lite-56). Copying a door onto another face with its hinges on the
  other edge: `shape.mirror(base, normal)` (one mirror across x + y = 0 both turned the front door onto the side face
  and put its hinges at the rear). The copies are reflected, so they can't be App::Links (`dupes.py` reports them
  as reflected); handles and latches become mirrored prints.
- **A `PartDesign::Mirrored` made with `body.newObject` doesn't become the Tip** (FreeCAD 26.3, 2026-12-15, a part
  rebuilt from an STL). Pads and Pockets made the same way do. Every feature added after it went in *before* it, and
  `body.Shape` (the Tip's) left out the mirrored pocket: 65,530 mm3 instead of 31,143, with every check green. Set
  `body.Tip = m` after making a Mirrored, and check each feature's volume in tree order once.
- **A mesh becomes a solid in two calls** (lite-57): `sh = Part.Shape(); sh.makeShapeFromMesh(mesh.Topology, 0.05)`,
  then `Part.makeSolid(sh)`. Check `isValid()` and that its volume matches the mesh's: then the usual `common()`
  overlap checks work on it. A 2,200-facet printed part is cheap enough to keep as a solid.
- **Mesh repair can't undo a fold** (`stl2solid.py`, 2026-12-15). A mesh that is closed and manifold can still cross
  itself: r6's `loop_arm_bracket.stl` had 712 crossings. `Mesh.fixSelfIntersections()` deletes the crossing facets,
  and `fillupHoles(10)` can't close what is left: the mesh came out open with 117 crossings. Fix the folded face in
  the CAD shape (`meshcheck.folded_faces`), then write the STL again. After `makeShapeFromMesh` + `makeSolid`,
  `removeSplitter()` merges coplanar triangles into flat faces (a box mesh becomes 6 faces) and keeps the volume.
- **A mesh repair must prove it kept the part** (`platform/mesh/stl_fix.py`, 2026-12-15). MeshFix "repaired" a
  downloaded holder into one closed shell with +603 % volume and two blocks gone, and r6's bracket into 13 % of
  itself: it keeps one component and fills what it thinks is a hole. Compare area and box before and after, and the
  volume only when the input was closed: an open mesh's volume is a number with no meaning (a box missing one
  triangle reads 5,000 of 6,000). Check the units first: an STL in metres reads as a part 0.2 mm long, and FreeCAD's
  mm-sized repair tolerances then merge real points.
- **FreeCAD's mesh fixes segfault on an empty mesh** (`fixIndices` after `fixDegenerations` emptied a 2-facet sliver,
  2026-12-15): check `CountFacets` before each fix, and drop pieces under 4 facets (no solid has fewer) first.
- **Several bodies in one STL: fuse solids, don't repair the mesh.** Overlapping closed bodies make the whole mesh
  "self-intersecting", and a mesh repair deletes the overlap's facets. `getSeparateComponents()`, one solid per clean
  body, then `multiFuse` (stl2solid.py). Repair each body alone if needed.
- **An overlap check is how to prove a part sits in a slot** (lite-57 holder keys, lite-58 door sheets): put it where
  the slot should be and check it against the profile. 0 overlap means open slot, so the check guards the design,
  not just the pass.
- **Sweeping a round tube along a 3D spline** (emu3_bowdens, 2026-11-17, PTFE 4.12 OD, ~470 mm routes with arcs and
  straights): `Wire.makePipeShell([circle], True, True)` (Frenet) made a valid solid of only 57 % of pi r^2 L: the
  frame twists on the straights. `makePipeShell(.., True, False)` (corrected Frenet) failed in `MakeSolid`.
  `Wire.makePipe(face)` **segfaulted** freecadcmd. A loft through circles was 10 % short. What works:
  `ps = Part.BRepOffsetAPI.MakePipeShell(wire); ps.setBiNormalMode(V(1, 0, 0)); ps.add(circle); ps.build();
  ps.makeSolid()` with the binormal along the axis the route is (nearly) flat across: within 0.8 % of pi r^2 L.
  Check a sweep's volume against pi r^2 L: `isValid()` passed on the twisted one. A sweep can also come out inside
  out (negative volume); `shape.reverse()` fixes that.
- **`BSplineCurve.interpolate(..., FinalTangent=t)` can curl at the end** (emu4_lower, 2026-11-18). Interpolating the
  roof-to-EMU bowden routes (~480 mm, points every 3 mm, the last 25 mm a straight run) with a unit `FinalTangent` left
  a cusp in the last ~3 mm (radius ~0). emu-3's pass checked curvature at 2,000 samples and stepped over it; 4,000
  found it on every route. Dropping `FinalTangent` (the straight points already set the end direction) gave radius
  >= 83.6 mm and an end angle of 0.00 deg. Sample curvature densely, and check a fit near its ends.
- **Booleans on swept tubes can't be trusted for overlap checks** (emu4_lower, 2026-11-18). emu-3's five roof-exit
  bowdens cut 1.25 mm into their roof clamp caps (the first arc began inside the clamp's bore), yet
  `tube.common(cap).Volume` was 0; a re-routed tube gave 24.8 mm3 with a result box reaching 20 mm outside the cap.
  `distToShape` between the solids just says 0 (touching or inside). What works: the distance from the tube's
  **centre line** (the sweep's spine edge) to each part near it, against the tube's radius.
- **A segfault in `freecadcmd` loses everything the script printed** (stdout is buffered): the run ends with no
  output at all. When a call might crash, write to a file of your own and flush before each risky call, so the log
  shows where it died. (A syntax error shows only as "Exception while processing file: ... [message]".)
  - **`os._exit(0)` loses it too** (2026-11-27): it skips the flush, so a probe that ends that way (to dodge the
    GUI's exit handler, as `litelib.Pass.run` does) prints nothing at all. Write results to a file and flush.
  - **In a GUI run, `print(..., flush=True)` before `os._exit` is lost too, or cut off mid-line** (2026-12-02,
    STEP export): `print` goes to FreeCAD's console, not the process's stdout, and that buffer is never flushed. A line
    the caller must see (an "OK" marker): `os.write(1, (line + "\n").encode())`, straight to file descriptor 1
    (`platform/freecad/step_export.py`, `say()`).
  - **"Exception while processing file: <path> [Unknown file: <path>]"** means the script isn't there: check the
    path (a heredoc that wrote it may have been blocked), not the code.
- **Notch a panel round what the overlap check finds** (lite-59): build the plain slab, list the parts it overlaps
  (`common().Volume`), and cut each one's box + clearance through the panel. Then no part is missed or hard-coded,
  but gate every hit with a predicate ("only in the latch band", "only the cable arms"): an unexpected hit fails
  the pass instead of quietly becoming a hole.
- **A big chamfer can quietly leave edges out** (lite70_roof_exit_low, 2026-11-18). A `Part::Chamfer` with ~70 edges
  on the cable channel came back valid, one solid, smaller in volume, and dozens of its edges were still sharp
  (whole 350 mm rims among them). No error, no warning. Check the result against the input: an edge that was due a
  chamfer and still has an edge lying on its line afterwards was missed (`printchamfer.unchamfered`). Then chamfer
  the missed ones one at a time on the result (`shape.makeChamfer(d, [edge])`). That's what `printchamfer.chamfer`
  does. Re-find each edge by geometry each time: a neighbour's chamfer trims its ends, so test "on the same line"
  rather than "same midpoint and length".
- **Bed and top faces: compare with a tolerance of ~0.01 mm, not 1e-3**: a face's `CenterOfMass` along a tilted
  print direction (a cap printed on its 45 deg split face) came out 0.001 above the lowest vertex.
- **Matching parts across two STEP files by size: a part's box is in world axes** (vt350#220, 2026-11-19). After
  `Import.insert`, `Shape.BoundBox` includes the part's placement, so a part turned by anything but 90° (a T-nut
  on a slanted clip) gets a bigger box than the same part upright in the other file, and a name + size match
  misses it. Compare sorted box sizes, and also measure each STEP product in its own frame: walk the STEP text from
  `PRODUCT` to its shape representation and take the box of its `VERTEX_POINT`s (plain python, no FreeCAD). That
  box is short on curved faces (it holds no arc bulge), so accept a match when either measure agrees.
- **A flat face after a boolean isn't always a `Plane`** (lite-72, 2026-11-19): lite-68's pad faces, made by
  extruding, cutting and `removeSplitter()`, include flat faces whose `Surface` is not `Part.Plane`, so a filter on
  `f.Surface.__class__.__name__ == "Plane"` found no top face on a 0.16 mm pad and `max()` raised. The STL showed the
  face at once. To find a face at a height, test its vertices' heights (every vertex within ~1e-4 of it), not its
  surface type.
- **A designer's variant STEPs often share one frame: fit the variant you have, place the one you want** (lite-73,
  vt350#263, 2026-11-19). DW-Tas's `main-body_<hotend>_*.step` files all have the same box and differ only round the
  hotend pocket, so `dupes.fit(uhf_step_shape, model_body)` (a rigid move, checked vertex by vertex) gives the move that
  puts `hex-main-body_DAV_*.step` exactly where the UHF body was, with no hole matching. Check the shared frame first
  (equal boxes, the faces that differ all in one region).
- **An assembly's parts can look mounted and not touch** (lite-73). lite-15 took the Dragon ACE stand-in, spacer and
  screws from DW-Tas's `A4Tv2_assembly.step` as placed there; the spacer's top was 8.5 mm below the UHF body's pocket
  ceiling, and every nozzle figure since was measured off a floating hotend. Box overlaps can't show a gap. Probe it:
  vertical lines (`Part.makeLine(...).common(shape).Edges`) round the axis give each part's material along Z, so
  "what is directly above the heat sink" is one number per line. Keep the lines off holes (at radius 8 on the
  diagonals they ran down the screw holes and found nothing).

## A pass that writes a derived file must accept that file in its post-merge state (2026-11-20, lite-73)

A pass that re-exports a printed STL writes it even in a dry run, and the PR commits it. The owner's GUI save runs
*after* the merge, so it sees the new STL, not the one the pass was written against. lite-73's precheck ("the
committed carriage STL is today's carriage") passed in every dry run and failed the real save: NOT SAVED. Make such
checks accept both states (before and already-done), and don't rewrite a derived file that's already current, so its
sha256 keeps matching the manifest and the print projects. Also: passes read `VT350_REPO`, default `~/Code/vt350`. A
dry run from a worktree reads and writes the **main checkout** unless you set `VT350_REPO=$PWD`.

## A mirror by `transformGeometry` makes B-splines, and BoundBox lies about them (2026-11-20, lite-73 → lite-74)

lite-73 cut the carriage's Beacon pocket deeper, then cut the Right Dock's copy of the carriage (`COMPOUND004`) with
the same cut tool mirrored in X by `shape.transformGeometry(matrix)`. The cut landed in the right place, but
`transformGeometry` turns planes into **B-spline faces**, and `BoundBox` overshoots on B-splines: the copy's box grew
7.8 mm in Y with its volume unchanged. `sweep_toolhead.py` compares boxes, so it refused lite-73 ("dock carriage copy
isn't the gantry carriage part"). `optimalBoundingBox` (`litelib.obb`) still agreed to 0.014. Four more things this
fix taught us:

- **Move rigidly with `transformShape`, `translate`, `rotate` or `mirror`, never `transformGeometry`**, which is for
  scaling. `Shape.mirror(base, normal)` keeps exact planes; a mirror through `transformGeometry` also made each
  `distToShape` take minutes.
- **`Shape.translate` only changes `Shape.Placement`** (and `linkgeo.gshape` puts the global placement there too). Code
  that then sets the shape's Placement, as every pass's "write in the object's own frame" step does, silently drops the
  move. Bake first: `pl = s.Placement; s.Placement = FreeCAD.Placement(); s.transformShape(pl.toMatrix(), True, False)`.
- **Booleans between near-coincident copies are useless** (`lite72_carriage.cut(lite73_carriage)` gave 16,600 mm³ for
  a 25 mm³ cut). Compare such shapes by sample vertices and `distToShape` instead.
- **A box check can't tell a mirror from a translation** of a part that's symmetric in X, as this carriage is. lite-74
  checks the copy point by point against the carriage moved by the pickup offset.

## A standoff's "top" depends on where you probe it: measure a ring (2026-11-21, lite-75)

Placing the Pi 5 on its bracket, the first probe took the standoff top 1.3 mm from each pilot hole's axis: X 108.05.
That point is on the chamfer round the hole. The flat top is X 108.100, from r 1.5 to 2.0, and the edge rounds off
again at r 2.5 (107.7). Placed on 108.05, the board overlapped all four standoffs (1.98 mm³). Before seating a part on a
boss, probe lines at several radii and angles round it (lite75_pi5.py: r 1.0..2.5, every 30°). Check that the radii you
seat on are one plane on every boss, and that nothing is higher. The same probe showed the GrabCAD board it replaces sat
0.75 mm inside those standoffs.

## A STEP's colours: ImportGui keeps them, Import drops them, and the render takes one per object (2026-11-21, lite-75)

- `Import.insert` (App only) imports a STEP's shapes without colours. In a GUI run, `ImportGui.insert` gives the part a
  per-face `ShapeAppearance` (12,882 entries for the simplified Pi 5).
- The render export (`platform/render/export_meshes.py`) colours each object by its first `ShapeAppearance` entry. One
  25-solid feature rendered all one colour, so give each solid its own Part::Feature.
- A solid's first face is not its colour: every first face of the Pi 5 was the STEP's light grey. Use the solid's most
  common face colour.
- Set the appearance **after** `doc.recompute()` and `Gui.updateGui()`. Before that, the new feature's first redraw
  resets it to the default grey.
- FreeCAD reads this STEP's PCB as grey and blue, not the green the file names (`COLOUR_RGB('Opaque(0,140,73)')`). A
  `colours.json` role (by label, "PCB") is the dependable way to colour it.

## Assigning `o.Shape` also sets `o.Placement` from the shape (2026-11-21, lite-76)

`feature.Shape = g` copies `g.Placement` into `feature.Placement`. A shape moved into the object's frame (for example
with `transformShape(gplace(o).inverse())`) has an identity Placement, so assigning it wipes the feature's own
Placement. lite-76's first dry run put the A/B stepper 50 mm low that way. The Z motor came out right only because its
Placement happened to be identity. Set `g.Placement = o.Placement` before assigning, with the geometry expressed in
the frame of `o.Placement`.

## Memory, not cores, sets a sweep's speed (2026-11-22, lite-77)

The batch lane's refresh sweep took 1 h 58 min – 2 h 01 min for lite-75, 76 and 77 on a 32-thread server that was
about 1% busy. Its log said `clashlib: 5 workers`. The pool sizes itself as
`min(CPUs − 2, (free MB − reserve) ÷ MB per worker)`, and each worker opens its own copy of the model (2.8 GB budgeted
per worker, 1 GB reserve), so the job's 16 GiB memory limit allowed 5 workers, half the CPU cap of 10. Adding CPUs
would have changed nothing. The fix is memory: 30 GiB fits 10 (dvystrcil/gpu-batch#55). The laptop is the same:
32 GB runs 4 workers on 12 threads.

- When a long run feels slow, read the `N workers` line before anything else, and compare it with the cores.
- In a container the limit that counts is the cgroup's (`memory.max`), not the host's `/proc/meminfo`.
- Run times and recommended hardware for outside users: [`../HARDWARE.md`](../HARDWARE.md).

## `import FreeCAD` works only in the AppImage's own Python (2026-11-22)

`python3 platform/freecad/test_litelib.py` fails with `ModuleNotFoundError: No module named 'FreeCAD'` even with
FreeCAD installed: the module lives inside the AppImage. Run any test that imports FreeCAD as
`$APP freecadcmd $PWD/<test>` (test_litelib: 68 tests, test_logos: 10, both OK). A plain-python test that imports
numpy/scipy (`cad/studies/flap_guide/test_rod.py`) is the opposite case: it needs the system's `python3-numpy` and
`python3-scipy`, and under `freecadcmd` it exits 0 without running anything, because `unittest.main()` sits behind
`if __name__ == "__main__"`. Don't read either failure as "needs an environment we don't have" until it has been
tried in the right interpreter.


## A swept tube's own Volume can be several % off; check a splice against its cut pieces

vt350-lite-78 (vt350#291) lengthened lite-36's Bowden tubes (a B-spline sweep plus a short cylinder end, one closed
shell, `isValid()` True) by cutting them across and filling the gap. The check "new volume = old volume + section x 17"
failed by ~300 mm3 on an 8458 mm3 tube: `Shape.Volume` of the original was ~4 % high. The two cut pieces
(`common()` with a box on each side of the cut) summed to 8137, and the result to that plus the fill, give or take
~0.3 % (B-spline volume integration; a compound of the same pieces gave yet another figure, 8395).

- Check a splice of a swept part against the sum of the pieces it was cut into, not against its original `Volume`,
  and allow ~0.5 %.
- Exact-volume checks (1e-5) still hold for prism-like parts (extrusions, boxes, panels): keep them there.

## Rebuilding a part from the pass that made it loses every later retrofit (2026-11-23, lite-78)

vt350-lite-78 (vt350#291) moved the nozzle-offset probe bracket by deleting it and rebuilding it with lite-61's code.
That brought back lite-61's shape, which needs supports. lite-71 had already fixed it at the owner's request: the arm
was carried down so the part prints on one flat face. The owner caught it in the preview STL.

- Before rebuilding a part from its original pass, search the later passes for its label (`grep -l "<label>"
  cad/passes/*.py`), and carry their changes into the rebuild. Better still, move the model's current part when the
  change is a plain move.
- Keep the later pass's check in the rebuild too (here: lite-71's "no face hangs" test), so the fix can't be lost again.

## Rounding a printed part: build order, and the first-layer chamfer as a taper (2026-11-23, lite-78)

The Mellow bracket (two plates and an arm, vt350#291) in the cast style (`parts/printed/README.md`): rounded, blended,
mating faces flat, a 0.5 chamfer on the bed. What OCC (FreeCAD 26.3) would and wouldn't do:

- **Order matters.** Fillet the arm's joins with the plates while the plates are still sharp prisms (with their outline
  corners drawn in the 2D profile). Once a plate's rim is rounded, the same join fillets fail at every radius.
- **A plate's rim as one tangent chain** (both sides, the R4 corner arcs and the top) rounds cleanly in one `makeFillet`.
  Rounding the outline by intersecting rounded extrusions (side view x plan x front view) gives a crease at each
  corner instead.
- **The first-layer chamfer can't be an edge chamfer where a rim round runs down to the bed:** `makeChamfer` on those
  bottom edges fails (4 of 24 per edge), and chamfering first makes the rim fillet invalid. Instead cut the bottom
  0.5 mm off and fuse back the footprint face extruded 0.5 down with `Part::Extrusion` `TaperAngle = -45`: same result,
  no edge operations.
- **`Shape.BoundBox` is loose on fillet (B-spline) surfaces:** a "stays inside the box" test on it fails for nothing.
  Use `optimalBoundingBox()`.
- Pick edges by plane and position, never by index: every fillet renumbers them.

## A pass's new group name must reach every list that sorts parts by group (2026-11-23, lite-78)

lite-78 rebuilt the Mellow Zero and its bracket in a new group, "Nozzle offset probe, low on the bed edge (lite-78,
#291)". The pass's own "bed-side" check used litelib's Z band and passed, but `sweep_toolhead.py` picks what rides
with the bed from an exact set of group names, which still named lite-61's group. So the Z sweep took the Zero for a
fixed part: the heater pad "landed" on it 8 mm down and print height fell from 334 to 100 mm. Found only at the
refresh. Now the bed set also matches the prefix "Nozzle offset probe" (and so does `cad/viewer/licences.json`).
Now there's one rule, `sweep_toolhead.rides_with_bed()`, and lite-78's pass checks its new parts with it, so the dry
run catches this in minutes. A pass that adds bed parts should do the same. When a pass renames or regroups a part, grep the repo for the old group's label (`grep -rn "<old label>" --include=*.py
--include=*.json`) and update each list in the same pass.

## A GUI pass with no window, and a fair "before" render (2026-11-24, lite-79)

- **A pass that needs the GUI (colours) can run without a window:** `PASS_GUI_NOTICE=none xvfb-run -a $APP <pass>.py`.
  `xvfb-run` gives FreeCAD a virtual display, so `ViewObject` exists and colours are set and checked; `PASS_GUI_NOTICE=none`
  skips the message box nobody would see to click (the outcome is still in the log). The process exits by itself.
- **A render takes its colours from the checkout it runs in** (`VT350_REPO`: its `cad/render/colours.json`), not from the
  model. Rendering the "before" model from the branch that changes `colours.json` shows the new colours on the old model.
  For a fair before, export the old lite-N from main. lite-79's first "before" showed both parts already orange that way.
- A part's colour in the FreeCAD file and in the renders can differ: the renders go by `colours.json` roles. lite-79's
  camera housing was dark grey in the file and white in the renders.

## A pass that reshapes a part it has already moved must carry the move into the new shape (2026-11-25, lite-80)

lite-80 moved the front uprights −3 in Y (by Placement), then re-drilled their gantry-joint holes from the shape it
had read at the start, and assigned it back with `o.Shape = ...`. Assigning a shape sets the Placement from it (see
"Assigning `o.Shape` also sets `o.Placement`"), so the uprights went back to their old Y and the dry run found 28
new collisions with the gantry bars. Its box check passed because it compared against the *old* box. Fix: when a
part is reshaped after a step has moved it, build the new shape from the moved one (or translate it by the move), and
check its box against the box the plan expects, never "unchanged".

## `Wire.makePipe` can segfault; sweep with `makePipeShell` (2026-11-25, lite-81)

Sweeping a circle along a long approximated B-spline (a bowden route, ~400 points smoothed and fitted) with
`path.makePipe(face)` crashed FreeCAD with SIGSEGV inside `BRepFill_Pipe::MakeShape`: the process dies, no exception,
and a pass's `try` can't catch it (the log just stops after the last check). `path.makePipeShell([profile], True, True)`
on the same path raises `Part.OCCError` instead, which a pass can catch and fall back from (lite-81 falls back to a
chain of cylinders and spheres along the resampled points). If a headless run's log stops with no `FAILED` line, run
it again with stdout kept: the crash trace names the OCC call.

## A clip round two touching runs: fuse the bodies first, then cut every bore (2026-11-26, lite-81)

- **Bore each sleeve for its own run, fuse the sleeves, and the walls sit inside the neighbour.** The PTFE tube and the
  O2S cable touch, so the tube sleeve's 1.6 mm wall ran through the cable. Dry run 10 found 80–140 mm³ per clip.
  Build it this way instead: fuse the outer cylinders into one body, fuse the bores, then `body.cut(bores)` once.
- **Cutting the swept runs out of the clip fails silently.** `clip.cut(run_solid)` on the chain-of-cylinders runs left
  two of the five clips unchanged, and dry run 11 still found the overlaps. Don't rely on a boolean with a sweep for a
  part's shape.
- **Many small spheres and cylinders fused into one part make OCC fail:** `multiFuse` then `cut` returned a Null shape
  or an invalid solid on 3 of 5 tools. A straight 12 mm clip on a run with R > 50 sags only ~0.2 mm, so it needs no
  curve. Keep a part's solid simple.
- **Check one part fast before the full pass.** A probe that imports the pass (`LITE81_AS_LIB=1`), builds one bundle
  and reports `common` volumes takes 45 s. A dry run takes ~40 min.

## Replacing a Link by a solid copy: carry ShapeMaterial over too (2026-11-26, lite-81)

lite-78's `unlink()` swapped five frame bars (App::Links made by `dupes.py`) for `Part::Feature` copies so they could be
spliced longer. It copied the label and the colour (`ShapeAppearance`) but not `ShapeMaterial`, so the copies came out
`Default`. Nothing failed: the pass's checks were all geometry. Three lites later the owner saw two frame bars render
grey (the render's frame rule wants an aluminium material), and their density was gone from the mass numbers too.

- When a pass replaces an object, copy everything that isn't geometry: `Label`, `ShapeMaterial`, the view's
  `ShapeAppearance`/`Transparency`/`Visibility`, and its group.
- Setting `ShapeMaterial` can repaint the part: save `ShapeAppearance` first and put it back (as `lite12_materials.py`).
- A cheap guard: compare `part_index`'s `material` column before and after a pass (no label should turn `Default`).
  lite-81 checks that every frame extrusion is aluminium.

## makePipeShell: try Frenet off before giving up on a pipe (2026-11-26, lite-81)

The dock lever's cable housing (#312) is a 700-point route that climbs and turns about 600 mm in 3D. On it,
`Wire.makePipeShell([profile], True, True)` (Frenet on) throws `BRepOffsetAPI_MakePipeShell::MakeSolid`, and the
pass fell back to a chain of 231 cylinders and spheres per housing. The same call with Frenet **off**
(`makePipeShell([profile], True, False)`) makes one valid solid with the right volume. The pass's `sweep()` tries
Frenet first and then, **for the housing only** (`frenet_off=True`), without it, before the chain.

Not everywhere: with Frenet off for every run, the tubes and cables whose Frenet pipe failed became no-Frenet pipes
instead of chains. Dry run 16 then found 8 overlaps (0.7-70 mm³) with the split clips, a sheave groove, an arm loop and a
leg guide, all sized round the chain with 0.4-0.6 mm of clearance. Every overlap involved a no-Frenet pipe, and the tool
whose runs were both chains had none. A fallback that changes a shape changes what the checks see: re-run every
check, not only the one the fallback was for.

Don't fuse the chain instead: `multiFuse` of those 231 pieces returned one valid solid of 4743 mm³ where the pipe is
about 12300. It reported success and quietly lost most of the volume. Always check a fused result's volume against
what it should be.

## A long diagonal sweep's bounding box meets everything: filter on its spine (2026-11-26, lite-81)

Dry run 13 of the lite-81 pass sat 5.5 h in its collision check with no output, and the parent process was at 10 cores. The
dock lever's cable housings are 695 mm pipes running diagonally up and back, so each one's bounding box met thousands
of parts it never comes near: 9346 pairs, each a full `common()`, some taking 60 s. Two fixes, both in the pass's
`solid_overlaps()`:

- Keep each pipe's spine (its points and radius) and skip a part whose box no spine point comes within r plus a margin
  of (the spline's tolerance + half the sample step). That's conservative, and it cut 9346 pairs to 780.
- Name each pair in `<log>.progress` before it starts, and log any pair over 20 s. A silent hour then becomes one line
  naming the pair.

Two more traps from the same runs: a common that is a zero-thickness sheet (a block screwed flush under a bar) can
report a small non-zero volume, so treat a result under 0.01 mm thick as touching. And `common()` can throw "Null
shape" on a pair that's 16 mm apart: fall back to `distToShape()` before calling it an overlap.

## A section drawing: `Shape.slice` gives the cut outlines, no GUI or TechDraw needed (2026-11-27, lite-81)

The dancer's hatched section drawing (`cad/render/dancer_section_fc.py` then `dancer_section.py`) cuts each part with
`shape.slice(normal, d)`. It returns the closed wires where the plane meets the solid: one per loop, holes as their
own wires. A plane that misses the part returns `[]` and doesn't throw. Map each wire's `discretize(Deflection=0.02)`
points to the plane's 2D axes, write them to JSON, and draw in plain python: an even-odd fill puts the holes back.
That beats TechDraw's section view here because it runs headless under `freecadcmd`, needs no model file (the pass's
own builders give the parts), and the drawing step can be tested in CI against a saved export.

## Run a worktree's pass with `VT350_REPO=$PWD`, or it logs into the main checkout (2026-11-27, lite-81)

A pass finds its repo through `VT350_REPO`, defaulting to `~/Code/vt350`. Run from a git worktree without it, the pass
imports `platform/` from the main checkout (whatever branch that has out) and writes its log and JSON there. The
worktree's own `cad/data/logs/` keeps the old run's log, so reading it after the run shows the previous result: here
the same timing to a tenth of a second gave it away, and the real run's one failure was only in the other checkout.
Start every worktree run as `VT350_REPO=$PWD $APP freecadcmd $PWD/cad/passes/<pass>.py`.

## Two 45-degree windows meeting at a wall can leave a floating corner: check with `floating.py` (2026-11-27, lite-81)

A window with a 45-degree chevron top prints without support, but its top comes down to a corner (half its width
below the peak) at each end. That corner must land on solid wall. In the dancer stacks, the plates' windows (chevrons
in X) ended at the post, and the post had its own window there (a chevron in Y) between the tie rods. So in the middle
plate's band the rung ended in a corner with air under it. Orca warned "It seems object rig_1 has floating regions",
and the 45-degree support check didn't show it, because the faces were all at 45. Two overlapping chevrons are no fix
either: their union leaves a V-notch tooth hanging from the ceiling. Give each band one window: there, the plates'
chevron runs on through the post.

`fc-print-preflight/print_preflight/chain/floating.py` finds these in a mesh in plain python. A floating start is a vertex, edge or flat patch
above the bed that is lower than everything it touches and has a downward face. Pits and hole floors don't count. Give
it a shape's `tessellate(0.05)` or an STL (`stl_triangles`). The lite-81 pass checks every stack section with it, and
the wear rig checks its STLs.

## A slow sweep: trace the pairs before guessing which part is slow (2026-11-28, lite-81)

lite-81's Z sweep timed out (1 h step limit on the lane; the "bed down" search had taken 3.5 min on lite-80). I first
blamed the new dancer sheave halves (spline spokes) and gave each a sweep stand-in. The next lane run timed out the
same way. A trace (each `_t_contact` pair's start and end, with both parts' boxes and face counts, written to a file by
the workers) found the real cost in 15 minutes: the bed against the Bowden tubes and O2S cables, whose boxes now cover
the bed's travel (see "Narrow each contact scan" below). Trace first, then fix.

The stand-in pattern itself stays, as a tool for a part whose booleans are truly slow: in the pass, beside the part, a
plain envelope (here an annulus) with `StandInFor` (renders draw the real part) and `SweepStandIn = True`;
`sweep_toolhead.plan` excludes the real part and keeps the envelope, so the Z sweep and clashlib check the envelope.
The pass checks that the envelope holds the part whole (`part.cut(envelope).Volume < 1e-3`), so any contact it
reports comes no later than the real part's. Don't use a prism `common()` as a pre-filter: on a mesh-made solid
([a]_Duct-4010-right) it came back empty where the real probe found a contact.


## Sweep stand-ins for spline pipes: a cylinder chain; and a worker's caches never reach the parent (2026-11-28, lite-81)

With the Z sweep fixed, lite-81's toolhead sweep still timed out on the lane (3.5 h; lite-80's took 1 h 45 min): every
`common()` against the new Bowden and O2S pipes (`makePipeShell` along a B-spline) failed with `Null shape`, 1883
times in the first 15 poses, and slowly. A failed boolean is also an unchecked pair. The pass now gives each run a
sweep stand-in (`SweepStandIn`): its old kept pieces plus straight cylinders (radius r + 0.5) and joint spheres along
the spline, each cylinder as long as the spline stays within 0.25 mm of its axis (62-68 per run). The pass checks
that the spline, sampled every 0.25 mm, stays within 0.45 mm of the chain's axis.

The first dry run "passed" with 0 cylinders: the pass builds the runs in litepool workers, and the splines were
cached in a module dict there, which the parent never sees. The parent fell back to the real pipe and the check had
nothing to fail on. Send what the parent needs back in the worker's return value, and make a check fail when the
thing it checks is missing (`n > 0`), not only when it's wrong.
## Narrow each contact scan to where the fixed part's mesh really is (2026-11-28, #312)

`contact.window` works from bounding boxes. A long flexible run (a Bowden tube or a USB cable, a ~1000-face swept
pipe) that drops from the gantry down to the bed's level has a box covering the bed's whole Z travel, so every bed
part got a 20–60 mm scan against it in 0.5 mm steps, and each probe (a `common()` with that pipe) took 4–6 s. lite-81's
runs drop to the dancers (Z ~230; lite-80's stayed above Z 380), and the Z sweep no longer finished in an hour.
`litelib._t_contact` now narrows the scan first (`contact.narrow`): the Z range of the fixed part's tessellation
triangles whose XY box meets the moving part's footprint bounds where any contact can be. It's found without a
boolean, because a `common()` with a big box can come back empty on a mesh-made solid and so can't prove "clear".
On lite-80 the Z sweep's results are identical to main's.
Keep that cache small: the first version kept every triangle as a Python tuple at 0.05 mm, and `tessellate()` stores
its mesh on the shape, which a worker keeps for its whole life. The lane's sweep pod was OOMKilled at 30 GiB within
5 minutes. Now each worker tessellates a copy (the mesh goes with it), at 0.1 mm, keeps the triangles' boxes as numpy
arrays, and drops the least recently used beyond 4 M triangles (~190 MB).

## A compound's one bounding box hides its solids: box-test them one by one (2026-11-28, lite-81)

lite-81's sweep stand-ins for the Bowden and O2S runs are compounds of about 130 cylinders and spheres, each about 3 m
long. The toolhead sweep timed out at clashlib's 7200 s (lite-80's whole sweep took 6250 s). A one-pose probe timed every
box-hit `common()`: 770 of 771 s went to pairs with a stand-in, and every one of them came back empty. The compound's
single box covers half the printer, so every head and carriage part passed the box test.

`clashlib` now keeps each solid's own box for a shape with more than `SOLIDS_SPLIT` solids. It runs `common()` only on
the solids that meet the other part's box, and when none do, the pair counts as a box miss. That's exact (a solid whose box
misses can't add volume) and generic. The same trap applies to any walker that box-tests a compound as one thing.
Before adding a box prefilter, check how many solids the shape holds.

## Cutting a compound whose solids overlap: cut each solid on its own (2026-11-29, lite-82)

lite-81 stored each O2S cable as a compound of the old run's kept pieces and its new run, and two of those pieces
overlap (the "above the ceiling" piece and the "behind the frame" piece both hold the channel's corner). OCC's booleans
assume an argument's own sub-shapes don't interfere, so `compound.common(half_space)` on such a compound isn't to be
trusted. lite-82 cuts each solid of the compound by itself (`cut_run`): a solid wholly on one side is kept or dropped
from its box corners without a boolean, only the ones the plane crosses get a `common()`, and the pieces are filtered by
where they must be (in front of the frame's back). Then check the result has the one end face you expect at the cut
(lite-82: one planar face, normal along the clamp axis, centred within 0.05 mm of the clamp's end).

## A boss that pokes past a plate's edge breaks that edge's chamfer (2026-11-29, lite-82)

The Hexa holder's plate ended at the board's top edge (by 31) while the top bosses (centre by 28, radius 3.5) stood 0.5
past it. `printchamfer.chamfer` came back valid with the plate's whole top front edge still sharp, in three pieces:
the bosses split that edge, and the pieces between them were never chamfered. `printchamfer.unchamfered` found it (the
pass's "none missed" check). Fix in the design, not the chamfer: take the plate's edge 4 mm past the bosses (by 35).
Keep a plate's outline clear of what stands on it before chamfering.

## `Pass.on_face` misses a U-shaped bottom (2026-11-29, lite-82)

`on_face` keeps a face only if the face's own centre of mass is inside it. For a U-shaped bottom face (the Hexa
holder: a plate plus two arm beams on one plane), the centre of mass falls in the gap, so it finds no face and the check
fails on a good part. For a part like that, check the faces at that Z yourself: exactly one face, with the area you expect.

## A rim fillet runs on along tangent blends (2026-11-29, lite-83)

The Hexa holder's plate rim (R 1.95, the edges of the plate's back face) was filleted *after* the R 2 blends where the
arms' beams meet the plate and the feet. `makeFillet` rounds the whole tangent chain an edge belongs to, so that one
call also rounded the beams' top edges and the feet's front rims. Two later steps meant for those edges then failed
with "There are no suitable edges for chamfer or fillet": the edges they picked were already the seams of fillets.
Before adding a rounding step, list the faces (`Surface` type and box) to see what an earlier fillet already did.
Pick edges by plane and position (as LESSONS says above), and expect a blend to carry the next rim fillet along with it.

## A diamond boss meets its plate square (2026-11-29, lite-83)

A boss whose section is a diamond (45 degree faces, so it prints standing) is still a prism standing *out of* the
plate: its faces meet the plate at 90 degrees, an unblended inside corner. Blend it like any other web (lite-83: R 1,
the edges on the plate's face round each boss). A pass can catch these with a check over every straight edge where
two planes meet: report the angle between their normals (`acos |n1·n2|`) and flag 60 degrees or more. Chamfers and
tapers come out at 45 degrees; a 90 degree edge left anywhere is a miss.

## Booleans against a compound of overlapping solids can return a null shape (2026-11-29, lite-83)

`Pass.no_overlap` of the cast holder against an O2S cable (lite-82 stores each one as a compound of its kept run and
its new tail, and those overlap) logged "boolean failed: Null shape" and counted the cable as a hit. The cable was
9.6 mm away. For such a compound, check `distToShape` instead (or cut it one solid at a time, as in the entry above on
cutting such a compound).

lite-85 hit it again (five cables, the same "Null shape") and redoes a failed pair solid by solid: each of the
compound's solids whose box meets the part, `common()` summed. That is a volume check like the others, so a real
overlap still fails; `collisions()` in `cad/passes/lite85_structural_sides.py`.

## A diamond boss on a wall still needs building up from the bed (2026-11-29, lite-83)

A diamond boss (45 degree faces) standing out of a vertical plate looks self-supporting, but its lowest edge is a
horizontal line cantilevered off the plate. Rounded R 1 for the cast look, it faces straight down, so a slicer puts
supports under it. The owner caught it on a side render. lite-83 now builds each pair of bosses up from the bed with
a rib, 6 wide, with a fully round front, stopping 0.5 short of the board's back. The 0.5 equals the seat's chamfer,
so the boss's lowest edge sits on the rib its whole length. A pass can catch this: sample each face's normals on a
grid and flag any point facing down steeper than 45 degrees above the first-layer band. Leave out small round holes
on a horizontal axis: they print as bridged arcs, and a hole's face faces its axis while a round's faces away. Don't
leave out small rounds. Ignore slivers under about 0.25 mm2. Test the check on the shape without the fix (red)
before trusting it: the first version excluded the boss's R 1 round as if it were a hole, and passed the bad part.
Where the rib's round front meets the diamond, `makeFillet` failed at R 1 and R 0.5. That seam stays unblended
(it sits behind the board).

## A deleted object can't be read, even for its Name (2026-11-29, lite-84)

lite-84 removed the five duct stand-ins with `doc.removeObject(o.Name)` and then checked they were gone with
`{o.Name for o in standins}`. The Python wrappers outlive the objects, but any attribute read raises
`ReferenceError: Cannot access attribute 'Name' of deleted object`. The pass had run 22 minutes to get there (the
chamfers on 41 pieces), all its checks before the edit green. Take the names you need (`names = {o.Name for o in
objs}`) before removing anything, and use only those afterwards. When a pass spends that long building shapes before
it edits the model, cache them: lite-84's `LITE84_CACHE=<dir>` writes each piece as a BREP under a key of the
builder's source and its inputs, so the next dry run or GUI save reuses them.

## A sheet lying on a bar's face reads as a sliver of overlap (2026-11-30, lite-85)

A 5 mm panel modelled as a box whose inside face is exactly the 4040's outside face (X -520) overlapped the bar by
0.016 mm³ in `common()` (the bar's face sits a hair proud over its 570 mm), and a 1e-3 tolerance failed it as a
collision. Contact between parts that are meant to touch over a large face needs a tolerance scaled to that face
(lite-85 uses 0.05 mm³, `CONTACT_TOL`), and a check that a real overlap still fails it: lite-85's red run pushes a
felt pad 5 mm into the Z post and reads 10,631 mm³.

## Booleans between a part and its own near-copy come back whole or empty (2026-11-30, lite-86)

lite-86 checks that each cast dock part gains nothing outside its old self but its inside blends: `new.cut(old)`.
For two of the six parts it returned 9,942 mm³, the whole part, and `new.common(old)` returned 0; a fuzzy cut
(`new.cut(old, 1e-4)`) did the same. The two solids share most of their faces exactly (the milled faces don't move),
and OCC's general fuse gives up on that. Moving the old part 1e-5 mm off the shared faces (`old.translated(V(d, d,
d))`) makes the boolean work (2.8 mm³); lite-86's `grown()` takes the smaller of two opposite shifts, each off by about
area × 1e-5. Any check that compares a reworked part with its old self needs this.

## A rigid move with transformGeometry turns planes into B-splines (2026-11-30, lite-86)

`shape.transformGeometry(m)` rebuilds the surfaces as NURBS even for a pure rotation, so every
`isinstance(f.Surface, Part.Plane)` test after it is False (lite-86's first harness found no mating, bed or downward
face on any part). For a rotation or move, copy and `transformShape(m, True, False)`: the planes stay planes.

## A coplanar Face.common can come back empty; sample instead (2026-11-30, lite-86)

lite-86 checks that each screw head's seat (a ring round the clearance hole) is still flat: `face.common(disc)` with
the disc on the face's plane gave 0.0 on faces where it plainly lies. The ring's centre came from the hole's
cylinder and sat 0.0004 mm off the face's plane: enough for `common` and for `Face.isInside(p, 1e-4, True)`. Project
each sample point onto the face's plane first, then `isInside`; lite-86's `seat_flat()` samples 24 × 4 points on the
ring. Its red run (`LITE86_RED=seat`: the rounds ignore the seats) reads 75 % and 84 % and fails.

## A tapered extrusion drafts the holes too: bores close at the bed (2026-11-30, lite-86/87)

The first-layer taper (lite-78's, reused in lite-86) cuts off the bottom 0.5 mm and puts back each bed face as a
`Part::Extrusion` with `TaperAngle = -45`. When the bed face has holes, the extrusion drafts its inner wires as well,
in the same direction, so every bore that opens on the bed gets narrower by the band's height: an M5 clearance hole
(D5.5) became D4.5 in the first layer. Nothing visible flagged it. The parts were valid, the renders looked right, and
the casting checks don't measure holes. It turned up when lite-87 modelled its screws: the M5 shanks overlapped the
hanger by 0.475 mm3 each, which is a 45° ring at the hole's mouth.

- Taper only `Part.Face(face.OuterWire)`, then cut each inner wire straight through the band (`Part.Face(wire)`
  extruded past both ends).
- Check it: for each vertical bore whose face starts within the band, a probe 0.05 under its radius, from below the bed
  into the bore, must meet nothing (`bed_bores_open` in `cad/passes/lite86_dock_cast.py`; red run `LITE86_RED=taper`).
- Model the fasteners when you can. A screw is the cheapest check that a hole still is one.

## A valid shape can still write a broken STL (2026-11-30, vt350#357)

`Shape.isValid()` says nothing about the mesh. lite-86's side brackets are valid, closed solids, but each has one
0.32 mm² B-spline blend (from the cast routine's edge rounds) that folds back over itself. Meshed, that face crosses
itself: the STL is open and non-manifold, and its volume swings ±1.7 % with the mesher. No mesher setting fixed it
(standard at 0.005–0.05 mm, Netgen, Mefisto, `Part.tessellate`), and neither did mesh repair. 5 of the 15 committed
derived STLs weren't closed solids, and nothing noticed because slicers repair quietly.

- Check the **STL as written**, read back with `Mesh.Mesh(path)`: `isSolid()`, `hasNonManifolds()`,
  `hasSelfIntersections()` (`fc-print-preflight/print_preflight/chain/meshcheck.py`). The in-memory mesh from `MeshPart.meshFromShape` keeps
  duplicate points along face seams, so it can read as open where the written file is closed.
- To find the face at fault, mesh each face alone and ask whether that face's mesh intersects itself
  (`meshcheck.folded_faces`). My first try compared each triangle's winding with `Face.normalAt` at its centre's
  projection. It only worked by luck: on a fold, `Surface.parameter()` can project onto either sheet.
- Where two machines' meshes of one part differ in facet count but not in point count or surface distance, suspect
  a defect like this before blaming tessellation noise (the lane's standing "1 STL changed" right duct).
- **But most broken STLs were the mesher, not the part** (lite-90, vt350#357, 2026-12-04). 9 parts were closed
  B-reps with self-crossing meshes and no folded face. Every crossing sat beside a sliver face a boolean left: a
  0.001 mm² disc at a blunted cone tip, a 0.002 mm² plane, a 0.3 mm² blend. At 0.01 mm chord tolerance the mesher
  packs needle triangles against the sliver, and they cross their neighbours. At 0.05 mm / 0.2 rad (worst case
  0.1 / 0.3) the same parts mesh clean, within a few mm³. `meshcheck.clean_mesh` walks that ladder, finest first, and
  `derive_stls` keeps the first clean setting: 17 of 18 parts clean.
- What didn't work on those slivers: `Shape.defeaturing(<faces under 0.01 mm²>)` (left 5 of 9 invalid or open),
  `removeSplitter()` (no change), and every mesh repair (`fixSelfIntersections`, `removeFoldsOnSurface`, `fillupHoles`):
  they "fix" a crossing by deleting facets, up to 50 000 mm³ of the part. Never ship a repaired mesh without
  comparing its volume with the CAD's.
- A coarser setting can't close a real B-rep gap: the right A4Tv2 duct's mesh stayed open at every setting. Its
  seam ran beside a **0.00055 mm² plane** between two cylinders. `Shape.defeaturing([that face])` took it out
  (−0.004 mm³) and the mesh closed; at 0.1 / 0.3 it is clean. `meshcheck.without_slivers` does this when the ladder
  finds nothing clean: faces under 0.002 mm², smallest first, as many as keep one valid solid within 0.01 mm³. Removing
  all three under 0.002 mm² there "healed" 1.3 mm³ of real recess, so the guard and the smallest-first order matter.
- When nothing is clean, write the **best** mesh tried, not the finest: closed first, then manifold, then fewest
  crossings (`meshcheck._rank`).

## Making an added block flush with a face that's already there (vt350#330, 2026-12-01)

- If you fuse a block whose face lies exactly in the plane of an existing face, the fuse can silently drop material.
  Here a lobe blend made flush with a pad face lost about 490 mm³ of the lobe, and the result was still a valid
  solid. Build the block 1 mm proud instead, fuse it, then cut it back with a box whose face lies in that plane.
- Keep the trim box clear of other faces. A stepped trim prism (stepping out to the keel's face) and two touching
  trim boxes both left an invalid solid. The script then failed later with `Geom_TrimmedCurve::U1 == U2`.
  Start the added block on the neighbouring face instead, so the trim never has to reach past it.
- A `common` with a box whose face lies in a face's plane did the same thing. Cut the excess away after the fuse.
- Check the volume, not only `isValid()`. The dropped material shows up only as a volume change.
- A flat face from an imported STEP can be a `BSplineSurface`, not a `Plane`. `removeSplitter()` then never merges it
  with a true plane face beside it, and the shared edges stay in every drawing. Check `type(face.Surface)`.
  To fix it, rebuild the face as `Part.Face(Part.Plane(...), f.Wires)` (flip it to the old face's normal),
  swap it in with `shape.replaceShape([(old, new)])`, then `removeSplitter()`.
  Fusing a slab over the face instead failed: with the slab's walls lying on the lobe's walls, `fuse` silently
  returned the slab alone (241 mm³ for a 43 900 mm³ part), and `isValid()` said True.
- Building proud and trimming back is only needed against a non-plane face. When both faces are true planes,
  a flush fuse merged cleanly, and the proud version poked out of a neighbouring curved face (the front plate's R12
  sweep) that the trim box didn't reach.
- Keep a profile's edges well clear of a neighbour's tangent line. An edge 0.02 mm from it left a zero-area face,
  and the mesh came out open, even though `isValid()` said True.

## Meshing a printed part for a solid FEM (vt350#330, 2026-12-01)

The FreeCAD AppImage bundles `gmsh` and `ccx`; both are on the PATH inside a `freecadcmd` run, so a study can call
them with `subprocess` (`cad/studies/dock_half_holder_concept/onepiece_fem_fc.py`, `platform/fem/solid.py`). Outside
the AppImage, `gmsh` needs OCC's libraries, so extracting it like ccx isn't worth it.

- **gmsh straight from a B-rep** (`gmsh part.brep -3 -order 2 -format inp`) is fast (seconds) and accurate, but:
  - it leaves **zero-volume slivers** (1e-14 mm³) at tiny CAD faces, and ccx stops on them ("nonpositive jacobian").
    One or two per part: drop every tet under 1e-9 mm³ (`Mesh.drop_slivers`); they carry nothing.
  - with mid-side nodes snapped onto curved faces, elements at small fillets can turn inside out: use
    `-setnumber Mesh.SecondOrderLinear 1`.
  - it **fails on a face that folds over itself** (lite-86's cast blends, see "A valid shape can still write a broken
    STL"), and on a 0.04 mm edge beside it: "Impossible to mesh periodic surface", at any element size. Healing
    options, `defeaturing`, a filled patch sewn in, FreeCAD's mesh repair and box patches (booleans against a near-copy,
    see lite-86's lesson) all failed. What worked: **rebuild the part with the pass's own routine** (lite-86's `cast()`,
    `LITE86_AS_LIB=1`, from its lite-85 source and the same neighbours), which reproduces the model's part to the mm³,
    then once more **skipping the edge treatments within 2 mm of the folded face**: one corner stays square (8 mm³).
    `cast()` works in the print frame, so convert the fold's position with `to_print()` first.
  - a face the fuse cuts into a sliver can't be meshed either: here the plate's heat-set chamfer cones under the
    bracket's tongue. Fill what the hardware fills (the heat-set holes) before fusing.
  - it can **hang** on a B-rep (one boolean-cut variant: 18 min at 100 % CPU); give it a timeout.
- **The fallback:** FreeCAD's Mefisto skin (`MeshPart.meshFromShape(Shape=s, MaxLength=1.5)`) written as STL, then a
  `.geo` with `Merge "x.stl"; Coherence Mesh; Surface Loop(1) = {1}; Volume(1) = {1};`. Coherence merges the skin's
  duplicate seam points. It worked on the one piece, but on the screwed dock Mefisto's skin didn't close ("No
  tetrahedra in region 1"), and gmsh's 3D step from it was slow (18 min). So: B-rep first, skin second.
- **Check every mesh's volume against the CAD's** (within 1 %): a mesh that lost a region still solves.
- **Check the mesh size.** At 2.0 mm the (lite-85) screwed dock read 848 N/mm; at 1.5 and 1.0 mm, 1014 and 980. 2.0 mm is fine
  for ranking one part's variants, not for comparing two different parts. The peak von Mises grows without bound as
  the mesh refines (45, then 280 MPa at a sharp corner): report a percentile, not the max.
- Check the solver on a textbook beam first: a 100 × 10 × 10 cantilever, C3D10, tip deflection 0.995 vs 1.008 mm
  (`platform/fem/test_solid.py` builds its own tet mesh, so it needs no gmsh).

## A pass can run a study script on its own open model (2026-12-02, lite-88)
- `FreeCAD.openDocument(path)` on a file that's already open returns **the same document** (checked on lite-87:
  `a is b`, one document listed). So lite-88 runs `onepiece_fc.py` (which opens `VT350_MODEL` itself, through
  `sections_fc`) with `runpy.run_path` inside the pass, on the pass's own model, once per slot, and the pass and the
  drawing build the part from the same code. Build every part before the pass changes the model.

## removeSplitter can make a valid solid invalid (2026-12-02, lite-88)
- Slot 5's one piece (upstream's right-hand keyslot plate, a different part from the left, not its mirror): every fuse
  and cut was valid, then `removeSplitter()` returned an invalid solid. Check `isValid()` after it and keep the
  unmerged shape when it fails (`onepiece_fc.py`). The cost: faces you wanted merged stay separate edges.
- Even then, test the result by points, not only by booleans: on that part, `probe.common(part)` read 0 where
  `part.cut(probe)` removed 112 mm³, and `isInside` showed a magnet pocket filled at its mouth (a cone face), which a
  cylinder-only cut-back had missed. A wider cut-back over the pocket's cone made slot 1 worse, so the fix is still open.

## A fillet or chamfer can come back valid with a 2 mm tolerance (2026-12-02, lite-88)
- lite-86's 0.5 edge breaks (`makeChamfer`) returned solids that pass `isValid()` but carry a **1.96 mm** tolerance on
  some edge. Their `BoundBox` grows with it: lite-86's three side brackets read 22.5 × 49.5 × 41.5 for a 20 × 40.3 ×
  41 part (`optimalBoundingBox()` gives the true size), and a drawing framed on `BoundBox` put every view and
  dimension off. Booleans and meshes on such a shape aren't to be trusted.
- So accept a fillet/chamfer result only if `getTolerance(1)` is small too (`lite86_dock_cast.good()`, 0.05 mm;
  upstream's keyslot plates carry 0.0103 of their own), and fall back as for an invalid one. With that, lite-88's end
  brackets come out at 0.0001.
- Check a model's own parts with `shape.getTolerance(1)` and `BoundBox` against `optimalBoundingBox()`.

## removeSplitter can loosen a vertex by 10 mm, in the original shape too (2026-12-02, lite-88 slot 5)
- On slot 5's one piece (upstream's right-hand keyslot plate, whose pad face is a flat B-spline), `removeSplitter()`
  returned a solid that passes `isValid()` with one vertex at a **6.1 mm** tolerance (9.85 after the next cuts). The
  part looked fine and had the right volume, but `isInside(p, tol, True)` counts every point within 9.85 mm of that
  vertex's faces as inside, so the empty magnet bore read as filled, and booleans against the plate gave nonsense
  (-490 mm3, the whole plate "missing" at slot 1). I first reported it as the blend filling the pocket: it wasn't.
- **The merge loosens the shape it was called on as well**: OCC shares sub-shapes between a shape and its results, so
  refusing the merged result still left the original at 6.1 mm. Merge a deep copy: `sh.copy(True).removeSplitter()`,
  and keep it only if valid and `getTolerance(1)` is small (`onepiece_fc.merged()`, 0.05 mm).
- Find the step: print `getTolerance(1)` (and `getTolerance(1, Part.Vertex)`) after each step; check a suspicious
  "inside" with the common of a 0.2 mm box, not `isInside`.

## isValid() is not enough: check(True) finds what makes booleans lie (2026-12-02, lite-88)
- lite-88's cast one pieces pass `isValid()`, yet `piece.cut(plate)` came back as the whole piece in 22 bits,
  `piece.common(plate)` as 0 (the right answer is ~14 cm3), and a box cut as nothing at all, fuzzy or not. `s.check(True)`
  (OCC's boolean check) names why: self-intersecting vertices, too-small edges, invalid curves on surface. Upstream's
  MadMax keyslot plates already fail it, and so do lite-86's cast side brackets; only the pair hanger is clean.
- So a `common().Volume` of 0 on such parts proves nothing. For a clash check use distances, then sample the touching
  pairs' surface points with `isInside` (lite-88's `_depth`), which still works on them.

## A cast's `keep` must lie inside the shape (2026-12-02, lite-88)
- lite-86's `taper(keep=...)` puts keep's first layer back after the 45° band. lite-88 passed upstream's whole keyslot
  plate as keep, but the one piece fills its heat-set holes and trims it to the owner's outline: the cast put a 0.5 mm
  skin of the plate back where the outline had cut it away (5 mm off the foot, a corner under the bar), with the holes'
  mouths in it. The owner saw it in a render ("what are these artifacts?"). `taper` now refuses a keep whose first
  layer isn't inside the shape; lite-88 passes the plate as the part has it (holes filled, cut to the outline prisms).
- A 20³ grid of isInside points over the box missed the 0.5 mm skin. Check growth from the cast's surface points
  instead, by distance outside the raw part: inside blends add ≤ R(1 − 1/√2) (0.88 at R 3), the skin stood out 6.3 mm.
- A shape's `BoundBox` uses its triangulation once it has one: `tessellate()` on its faces (a surface-sampling check)
  moved a cast part's box centre 0.332 mm, while its untessellated copy kept the loose box from the B-spline poles.
  Compare `CenterOfMass` (exact) when a check asks "is this the same shape?" (lite-88, 2026-12-02).

## A coplanar split makes OCC refuse a round at every radius (2026-12-02, lite-88 slot 5)
- Slot 5's leg-back corner would not take `makeFillet` at R3, 2.5, 2, 1.5, 1 or 0.6: each result came back invalid.
  Its foot ended at a vertex with five edges, two of them stubs (0.27 and 2.0 mm) from a face split the build never
  merged. After `removeSplitter()` the same edge rounds at R2.975, and 8 of the part's other 9 refused rounds go too.
- When a round fails everywhere, look at the edge's end vertices (how many edges, how long) before trying radii.
  Merge first only if the result stays good (valid, one solid, tolerance tight): on this same plate an earlier
  `removeSplitter()` left a vertex 6.1 mm out of tolerance, so check it every time.
- The fallback hid it: the print rule's 1.0 top chamfer took the edge, so the part looked "finished" and passed
  every check. The owner saw a flat bevel among R3 rounds in a render.

## A fuse came back valid and empty (2026-12-03, lite-88 slot 2)
- `part.fuse(leg)` returned a shape with no solids, `isValid()` True, volume 0. Just before, a block had been fused
  into the part: upstream's plate moved 1.2 mm along X, cut to a box. The reversed fuse, a fuzzy fuse (1e-4) and
  fusing deep copies all came back empty too. `check(True)` on the part showed BOPAlgo SelfIntersect at vertices.
- The empty part went on through three more steps before a BoundBox call raised "Invalid bounding box argument", far
  from the cause. Guard each fuse by volume: the result is at least the larger input and at most their sum
  (`fuse_checked` in `onepiece_fc.py`), and raise there.
- Not the cause, though it looked like it: the leg's face 0.03 mm from the block's end (moving the end 2.5 mm away
  changed nothing). What worked: build the block as a `common` of the known-good block (the section extruded) with
  the moved plate, so it adds nothing the good one didn't. The moved plate alone added 2.4 mm³ of stray bits.

## slice() can come back empty through solid material (2026-12-03, lite-88 slot 5)
- On slot 5's cast, `sh.slice(V(1,0,0), x)` returned no wires anywhere in the first 0.5 mm above the bed (the first
  layer chamfer's band), though a thin-box `common` there held 4,400 mm² of material. Slot 1 and 2, the same part
  mirrored, sliced fine. The pass logged the band's hex walls as `[]` and nothing failed.
- An empty slice is not "no material": fall back to a 0.002 mm slab's `common` and take its faces on the plane
  (`_hex_walls` in `lite88_single_docks.py`). It gave slot 5 the same walls as slot 2 (1.42 mm at 0.1, 2.02 at 0.3).

## A straight chamfer refused next to a blend: cut a wedge instead (2026-12-03, lite-88)
- `makeChamfer(1.0, [edge])` on the dock cap's back bottom edge (a 9.5 mm line between two planes) raised
  `StdFail_NotDone` on all three slots, at 1.0 and 1.5 mm. The edge ends in an inside blend at one end and a cone at
  the other; that is the likely cause, not checked.
- A 45° triangular prism along the edge, `cut` from the part, gave the chamfer cleanly (one valid solid, tolerance
  unchanged at 0.03). Make the triangle overshoot both faces by 0.5 mm so no sliver is left. Check the removed volume
  against c²/2 per mm of edge (`cap_chamfer` in `lite88_single_docks.py`), since a cut can lie silently. The chamfer
  then stops square where the prism ends; run it out through any free end of the part.

## A chamfer bigger than its edge can crash FreeCAD outright (2026-12-02, lite-88 slot 5)
- `makeChamfer(1.0, [e])` on a 0.5 mm edge, whose end an earlier 0.5 edge break had already cut, killed FreeCAD with
  SIGSEGV in OCC's `ChFi3d_Builder::PerformIntersectionAtEnd`: no Python exception, so no `try` saves the run, and a
  pass would die mid-way. `printchamfer.py` now never asks for a chamfer longer than half its edge (`STUB_FRAC`), in
  its selection and in its one-edge retries (on the edge as it is then).
- To find which call crashes: write each call to a file and flush before making it (`CAST_TRACE=<file>` in
  `printchamfer.py` and `lite86_dock_cast.py`); the file's last line is the culprit.

## A chevron end hung between two supports: neither floating-region check nor Orca's support check finds it (2026-12-03, dancer wear rig)
- The owner saw the wear rig's middle chevrons "printing in mid air" in Orca's preview. The middle window ran through
  the post between the tie rods, wider than the outer windows, so each middle chevron's lower end was a 10.6 mm edge
  across the post, held only by the post's side columns at its ends.
- `floating.floating_starts` misses it: the edge's ends touch faces that go on down, so it isn't lower than
  everything it touches. Orca's support check at 45 or 44 degrees places nothing there, and its CLI prints no warning.
  A `slice()` layer-by-layer scan was no help either (it flagged whole layers of both versions).
- What finds it: `floating.hanging_edges(shape, bed_z)`, an edge off the bed with no material within 0.6 mm around the
  point 0.3 mm below its middle. 2 on the old rig (Z 219.5 and 311.5, the owner's two spots), 0 on the fixed one.
- Orca bridges every 45-degree roof's apex with ~1.6 mm lines (`slice-check.py` now lists exposed bridges, mapped
  back through the 90-degree turn Orca's Arrange gives a long part on the Neptune): that's normal, not the fault.

## The same shape writes a different brep in a headless run and a GUI run (2026-12-03, lite-88's cache)
- lite-88 caches each slot's cast part, keyed by `raw.exportBrepToString()` plus the code's hash. The headless dry
  run and the GUI save read the same lite-87 and build the same parts, but got different keys for all three slots
  (headless `5b47…`, `9d7d…`, `cfd7…`; GUI `4976…`, `e453…`, `af16…`, the same in every GUI run). So the dry run
  didn't warm the cache for the save, which cast everything again (49 min, not 26).
- Two GUI runs agree, and two headless runs should too, so the cache works within one mode. To share it across
  modes, key on something mode-free (rounded vertices and face count, volume) instead of the brep text.
- `derive_stls.py` names, on each row, the lite-N model it reads that part from. When a pass rebuilds a part that
  already has a row, move the row to the new lite-N; when it removes a part, drop the row and `git rm` its STL.
  lite-88's end brackets still came from lite-86 until we did (the refresh logged the old 6.10 cm3 volume).

## Copying a whole printer into a new document in a GUI run took ~15 GB and the kernel killed the session (2026-12-03, vt350#383)
- `fcv_extract.py` with the `printer` subject (every part of lite-87 + ebox-6 + emu-4: 4,196 parts) opened the three
  files fine, then grew to 14.5 GB of anonymous memory while it made a `Part::Feature` per part in a new document under
  `xvfb-run`. The kernel's OOM killer killed it after ~7 min, and the owner's terminal went down with it (the kill
  landed in the terminal's process group).
- `heavy-run.sh` checks free memory only **when a job starts** (it began with 15 GB available), so it can't stop a job
  that grows. Copying a part into a new document in the GUI tessellates and draws it again; the source documents stay
  open too, so a whole-printer copy costs far more than opening the model.
- The small subjects are fine (end brackets: 31 parts, 0.6 MB, ~2 min). The whole printer needs no copy at all:
  fc-viewer opens the model file as it is (lite-88, 48 MB, 227 MB unzipped, loaded in the owner's browser in
  "not too bad" time), so a whole model is pushed straight, with no FreeCAD run.
- Re-run under a cap (2026-12-03 23:16 PST, homelab#2797): `heavy-run.sh` now runs each job in its own systemd scope
  with `MemoryMax` (default 16G). The same whole-printer copy from lite-88 (4,219 parts) reached the 16 GB cap after
  8.5 min and the kernel killed only `freecad` (`CONSTRAINT_MEMCG`). The terminal and desktop stayed up, and the next
  queued job started 15 s later. So the copy needs **more than 16 GB**: it won't fit on the 30 GB laptop at all. The
  14.5 GB of the first run was only where the machine ran out. That run exited 143, not 137, but
  not because of `xvfb-run`: systemd's default `OOMPolicy=stop` sent SIGTERM to the rest of the scope after the kill,
  and `xvfb-run` died before it could remove its `/tmp/xvfb-run.*` dir. homelab#2804 sets `OOMPolicy=continue` in heavy-run, so
  `xvfb-run` cleans up after itself and exits 137. Look for `OOM-KILLED` in the heavy-run log either way.

## A detached child of the AppImage outlives its mount (2026-12-04, lite-89's after-save)
- The after-save hook (`aftersave.start`, #383 AC5) is started detached from a GUI pass run from FreeCAD's AppImage.
  It inherited `PATH`, `LD_LIBRARY_PATH`, `PYTHONHOME` and `PYTHONPATH` pointing into the AppImage's mount (`$APPDIR`).
  FreeCAD exits a few seconds later, the mount goes, and every `python3` the hook ran died with "Failed to import
  encodings module". All four fc-viewer pushes failed. `aftersave.outside_env()` now drops every entry under
  `$APPDIR` before starting it; anything else a pass starts and leaves running needs the same.

## multiFuse changes its inputs: a valid piece came out of a fuse invalid (2026-12-04, lite-89 cap)
- The cap supports for `lite89_dancer_stacks.py` are many wedges and cones, each cut to a region, then fused. One
  region's piece was valid (4,110 mm³) when built; after a `multiFuse` attempt that used it, the same Python object
  was invalid, and `fix()` cut it to 3,642 mm³. `shape.copy()` before the fuse didn't help when the copy was made once
  and reused: the next attempt used the damaged copy.
- So every attempt gets **fresh copies** of the pieces, and the result is checked: `isValid()`, and each piece all inside
  it (`r.common(piece).Volume` within 0.1 % of the piece's). `safe_fuse()` in the pass tries a plain fuse, then a fuzzy
  one (1e-3), then one at a time, and raises if every way loses a piece.
- The same fuses, with every piece's top on the cap's underside (coplanar), dropped whole pieces outright: a 1.4 x 12.5 mm
  strip of one channel roof went missing and Orca bridged it with 16 mm lines. Fusing the raw wedges first and cutting
  the result to the region **once** fixed that one.

## BoundBox is loose round a cone (2026-12-04, lite-89 cap)
- `shape.BoundBox` of a cone cut to a region reported the whole cone's box, 2.5 mm outside the region, though the cut
  was right (its volume was 300 of the cone's 765 mm³). A check "the support stays inside its region" built on it raised
  for nothing. Use `shape.optimalBoundingBox(False, False)` when the box has to be tight.

## A flat ceiling between two slopes hangs no edge (2026-12-04, lite-89 cap)
- `floating.hanging_edges` passed a cap whose support left a flat patch at Z 418 between two 45° faces: every edge of the
  patch meets a slope, so none hangs. Orca bridged it. The pass now also lists every plane face that looks straight down
  above the part's lowest point (`flat_ceilings()`) and fails any over 1 mm². Orca lays bridge lines the long way, so a
  narrow strip fails too: a 1.4 mm-wide one got 16 mm lines.
- The slice check can't run with `--out` in the session scratchpad: the Orca flatpak can't write there, and every part
  "fails" in under a second (`slicing failed (253)`). Write under `~/Documents`.

## An App::Link has no ShapeColor, and the dry run can't tell you (2026-12-04, lite-89)
- lite-89 adds a screw and a T-nut and copies their colour from a T-nut already in the model. That T-nut is an
  `App::Link` (dupes.py turned the copies into links), and `link.ViewObject.ShapeColor` raises `AttributeError`. The
  headless dry run passed, because `FreeCAD.GuiUp` is false there and the line never ran; the GUI run failed after
  10 min of checks (nothing saved). Take colour and material from `obj.getLinkedObject(True)`, and treat every
  `if FreeCAD.GuiUp:` line as untested until a GUI run has passed it.

## A part as a history: what the Sketcher and Spreadsheet refuse from a script (2026-12-04, paramdoc.py)
- **A spreadsheet alias can't be a unit symbol or look like a cell.** `setAlias` refuses `W`, `T`, `H`, `L`, `A`
  (watt, tesla, henry, litre, ampere: "name conflicts with a reserved unit token") and `R1` (a cell address: "Invalid
  alias"). Use longer names (`LEG_W`, `RAD_A`); `paramdoc.params()` says which name and why.
- **An edge its two rounds take whole is a redundant constraint set.** A 3 mm end with two R1.5 rounds: the edge's
  length and both radii must agree exactly, so the solver reports DoF 1 *and* a redundant constraint, and one of the
  three dimensions can't drive the sketch. `paramdoc.outline()` refuses it; leave a straight (the CYD mount's foot went
  1.5 -> 1.45).
- **`Pocket.Midplane` is deprecated in 26.3** ("replaced by the 'SideType' property"): `SideType = "Symmetric"`.
- **Headless works:** Sketcher, Spreadsheet expressions (`sketch.setExpression("Constraints[i]", "Params.X")`) and
  PartDesign recompute under `freecadcmd`, and `sketch.FullyConstrained`, `DoF`, `ConflictingConstraints`,
  `RedundantConstraints` read straight off the object. A saved file reopened with a changed cell rebuilds (tested).

## A sketch's frame can follow the sheet too (2026-12-05, picture-frame-stand)

A part whose profile tilts (a frame's backing leaning back, a stand at the angle that lands its foot) needs its sketches'
*placements* driven by the sheet, not just their dimensions. Measured in FreeCAD 26.3, headless
(`~/Code/picture-frame-stand/cad/frame_stand_fc.py`, its `history:` checks):

- **Derived cells are plain formulas:** `sheet.set("B20", "=atan2(HINGE_Y - FOOT_TOP; HINGE_X - FOOT_X)")`, then an
  alias. Inside a cell, other rows are named by alias alone. Trig functions take and give **degrees**; the arguments
  are separated by `;`.
- **A Deactivated sketch's placement binds like a constraint:** `sk.setExpression(".Placement.Base.x", "Params.X0")`,
  `".Placement.Base.y"`, `".Placement.Rotation.Angle"` (degrees). After a cell edit and a recompute the sketch's angle
  equals the cell to 1e-4 deg, and the body rebuilds (lean 15 -> 20 deg, joint 140 -> 125: one valid solid).
- Binding `Rotation.Angle` keeps the rotation's axis, so give the sketch a frame turned about +Z only (its normal +Z) and
  choose its x so the angle stays in 0..180. (Not tested: a negative angle may leave the axis at -Z.)

## A flat bore's shallow teardrop still gets Orca support when the bore is long or wide (2026-12-04, cyd-media-remote kbmount)
- The CYD keyboard mount's leg prints on its side, so its vertical holes lie flat: four 8.5 mm pad recesses (1 mm deep),
  two 6 mm hex-key holes (3 mm) and two 3.4 mm screw bores (8 mm long). With `teardrop.teardrop()`'s profile point
  (apex 0.2 over the circle) Orca put support in all eight (0.18 cm³ in all, then 0.04 cm³ in the 3.4 mm bores alone):
  over r 1.7-4.25 an apex that low leaves the flanks far flatter than 45°. A steep point fixed it, 0 support:
  `td.point(c, axis, up, r, L, apex=r / sin(90° - 50°) - r)`, flanks 50° from horizontal (`cyd-media-remote/cad/kbmount_fc.py`,
  `pointed()`). The shallow point is for giving the seam a place on a short bore; where the slice shows support, steepen it.
- `floating.hanging_edges` flags those same shallow points' ridge and flank edges (20 of them here): its docstring says a
  teardrop's apex has material within r below it, which holds for small bores but not for r 3-4.25. The mount's script
  drops edges that lie on a bore `teardrop()` reported as pointed and logs how many; the slice is the real test.

## makeFillet on a 12-corner extruded profile: draw the arcs into the 2D outline instead (2026-12-04, kbmount)
- Rounding a C-clip profile (extruded 50 mm) corner group by corner group with `makeFillet` (0.8-3 mm, convex and
  concave) failed with `StdFail_NotDone` on a profile that had worked as a 6 mm gauge slice. Building the outline with
  each corner's arc already in it (`Part.Arc` through the tangent points + `LineSegment`s, one `Part.Wire`, then
  `Part.Face(...).extrude`) gives the same shape with no 3D fillet to fail. The leg is now a sketch with the rounds in
  it (`paramdoc.outline()`, corners given a radius), which is the same idea with a history.

## Fasteners-workbench parts from a script: their frames, their labels (2026-12-05, cyd-media-remote kbmount)
- `FastenersCmd.FSScrewObject(o, "ISO7380-1", None)` on a `Part::FeaturePython`, then `Diameter`, `Length` (a table
  value, else `"Custom"` + `LengthCustom`) and `Thread = False` (as `cad/passes/rebuild_fasteners.py`). Headless needs
  `~/.local/share/FreeCAD/v26-3/Mod/fasteners` on `sys.path`.
- **Frames:** a screw's origin is the underside of its head, its shank down **-Z**; a nut sits on z = 0 and goes **+Z**.
  So a screw seated at P pointing along d is `Placement(P, Rotation(Z, -d))`. A hex nut's corners are at some angle
  about Z: read it off the shape (the vertex farthest from the axis) and turn the nut to its pocket's corners, or it
  clashes with a pocket that fits it.
- **Fasteners rewrites `Label` on every recompute** ("M3x12-Screw", then "M3x12-Screw007" for FreeCAD's uniqueness), so a
  label you set is gone after the next recompute or reopen. Put your own name in `Label2` or a custom property
  (`Role`), and make the tree say what each one is by grouping (a `DocumentObjectGroup` "Board fastening 1" holding a
  screw and its nut).
- A check that a fastener is "clear of the printed parts" passes for a fastener floating in the wrong place. Also check
  it is where it belongs: reopen the file and measure each nut's centre against its screw's axis (0.000 off, 10.2 mm
  along a 12 mm shank here).

## `Shape.extrude()` of a solid raises "Solids are not Processed" (2026-12-05)
- To ask whether a nut can travel out of its pocket along its axis, sweeping the nut (`nut.extrude(v)`) fails: extrude
  takes faces, wires and edges, not solids. Step it instead: `plate.common(nut.translated(v * t)).Volume` for t in
  0.25 mm steps. It found that the CYD mount's lower nuts leave their pockets cleanly and clip the flange only from
  11.5 mm out, so the build guide's explode moves them 9.

## slice() along X through the carried head kills FreeCAD (rc 139); run one plane per process (2026-12-05, #54)
- `so.slice(V(1, 0, 0), x)` over the slot-3 head's solids (O2S, Hexa, plate; moved onto the carriage) ended
  `freecadcmd` with a segfault, rc 139, at X −264 and X −245. No Python exception, so `try/except` round each slice
  is no help. Z and Y planes through the same solids sliced fine, and so did X planes through the carriage alone.
- A run that slices several planes loses all of them to one bad plane. Run each plane in its own process, with the
  plane named in an env var, and merge the JSONs afterwards (`cad/studies/beacon_cord/channel_sections_fc.py`).
  Which solid crashes it was not traced.
- Also: heavy-run printed `rc=0` for a script that died with an `Exception while processing file`. FreeCAD reports
  that and exits 0, so grep the run's output for `Exception`, not only the rc.

## A flat insert hole wants a steep point, not the profile's shallow one (2026-12-05, #54 clip test print)

`teardrop.teardrop()` with the print profile's `apex 0.2` gives a flat bore just enough of a point for the seam. For a
Ø4 heat-set insert hole lying flat, that wasn't enough: Orca's support check (slice-check forces supports on at 45°)
filled all four holes with support, which nobody can dig out of a blind 4 mm hole. A point with 45° flanks still got
support (the flank sits right on the threshold). **50° flanks** (apex r / cos 50° above the centre, ~1.1 mm over a Ø4
circle; `td.point(c, axis, up, r, length, r * (1 / cos(50°) - 1))` fused to the cylinder before the cut) sliced with
none. The point is ~1.1 mm taller than the hole, so give it cover: the clip block had to grow from 7 to 10 tall.
Slice-check the part before calling a flat hole done.

## A Fusion configuration's STEP export can drop features; check it against the published STL (2026-12-06, #357)
- The owner's Fusion export of `MadMax_Core_Configured_v11.f3z`, row `MGN12H-DB-9mm`, is one valid B-rep solid, and
  every one of its surfaces lies within 0.03 mm of upstream's `Carriage_MGN12H_9mm.stl`. Even so, it **lacks
  features** the STL has: a 0.85 mm step and a ramp at three of the four belt-pocket corners (the fourth has the step
  in the wrong place), and a diagonal on one side only. A feature that fails to rebuild in one configuration row is
  dropped from the export without an error in the file.
- The tell is **asymmetry**: the part is symmetric, the STL is symmetric, the export isn't. A third anchor settled
  it: upstream's own 6 mm STEP has the same step and ramp as its STL.
- Compare by cross-sections, not booleans alone: `mesh.crossSections()` of the STL against `solid.slice()` of the
  STEP at a dozen heights, per region. A plane exactly on a flat face (here z −12.0) slices with edges missing, so
  step off it by 0.05.
- To fill the gaps, `stl_solid.common(box).cut(step_solid)` against the STL's refined solid returned **nothing** for
  one corner and only part of another: the faces coincide within 0.03. A **fuzzy** cut, `.cut(step_solid, 0.005)`,
  gave all four corners, symmetric. The STEP plus those pieces passed the section test (every STL point within
  0.08 mm), and its mesh is clean.
- Frame a part's own swap boxes on `optimalBoundingBox()`. On the carriage, `BoundBox` was 1.7 mm loose in X, which
  moved the boxes and cut a 39.49 mm³ piece loose. The same loose box put study #407's lower cord standoff 1.7 mm
  off the carriage's left face, so the study never saw the two bores that open on that face. Run to the true face,
  the standoff covers them. Measure a face you build against by probing it (`isInside` along a line), not from a box.
- A fuzzy cut can also return one large piece made of coincident faces that adds no volume when fused. Fused anyway,
  it spoiled the donor's faces (40 section points off). Keep only the pieces in the size range you expect, and check
  that the fused volume equals the base plus those pieces.

## A GUI pass with the default workers outgrew heavy-run's 14 GB cap (2026-12-06, lite-90)
- lite-90's GUI save ran out of memory at `HEAVY_RUN_MEMORY_MAX=14G` (rc 137, nothing saved): the GUI holds the whole
  model tessellated, and litelib started 4 workers. The headless dry run of the same pass peaked near 11 GB.
- With `VT350_WORKERS=2` and a 16 GB cap it saved (peak 14.9 GB). Set both for a GUI pass that opens two models.
- heavy-run stops what a job leaves running when its scope ends, and that includes the after-save hook that
  `Pass.finish` starts detached: its log stopped after one line. Run it by hand afterwards:
  `cad/passes/after-save ~/Documents/VT350/vt350-lite-N.FCStd`.

## Adding material to an upstream part: footings and checks (2026-12-06, lite-91)
- A new part that "stands on" an upstream face may land on a rounded edge. The carriage's top-left edge is an R ~2
  round, so a riser embedded 0.5 mm below the top met air on one side. Start the addition under the round, then
  check that a thin slab just under it is full material (`common` volume ≈ slab volume).
- `car_new.cut(car_old)` to get "the new material" leaves slivers on old faces after refine, chamfer and teardrop.
  Take `car_new.common(<the zones you built in>)` instead.
- A link to the part you change is the part, not a neighbour: leave it out of the overlap list, or it shows as a
  full-volume "new overlap".
- Compare two print-pose meshes for mid-air starts in ONE fixed frame (the old part's tight box), never each re-zeroed
  on its own box: the new material moves the box, and every old start then looks new.
- A start 0.03 mm above the bed, where a fillet meets a bed chamfer, is a tessellation artefact inside the first
  layer. Log starts under 0.1 mm as on the bed.
- With `VT350_WORKERS=2` and `HEAVY_RUN_MEMORY_MAX=16G` the GUI save peaked at 9.9 GB (lite-91, one model open).

## paramdoc parts: pocket direction and a slice from inside FreeCAD (2026-12-06, clip block)
- `pd.pocket(body, sk, depth=...)` cuts against the sketch's normal. A sketch framed on a back face with
  `frame(origin, X, Z)` has normal X × Z = −Y, so the pocket cut outward into air (the hole was missing, the volume
  87 mm³ too large). Check a pocket's direction with `isInside` at a point it should have removed, and use `reversed=True`.
- The same features made as a PartDesign history and as plain solids give the same shape (symmetric difference 0)
  but not the same edges, so `printchamfer` can refuse a 1.0 top chamfer on one and take it on the other. Compare
  the two before print preparation, and log the difference after it.
- `subprocess.run(["python3", ...])` from freecadcmd inherits the AppImage's `PYTHONHOME`, so the child Python fails
  at start. Strip `PYTHON*`, `APPDIR`, `APPIMAGE` and `LD_*` from the environment, and call `/usr/bin/python3`.

## A 45° point on a flat hole still gets support; teardrop.py skips half bores (2026-12-10, #312 roof clamp)

- A horizontal Ø4 insert hole with a steep point whose flanks are 45° from horizontal still got support in Orca:
  its threshold is 45°, and the circle's wall reaches 45° where the flank meets it. Flanks at 55° (tip
  r / cos 55° over the centre) keep every wall within 35° of vertical: no support. The profile's shallow point
  (apex 0.2) is for big holes' seams; on a 4 mm hole `floating.hanging_edges` flags its ridge as hanging.
- `teardrop.teardrop` doesn't classify a half bore (a groove open on a face, 180°): printed with the groove on the
  bed, it bridged 5.5 mm with no point. Print such a part with the grooves opening upward.
- An R3 round on a vertical edge becomes a bed edge when the part prints on its side: it overhangs the bed and Orca
  supports it. Leave those corners sharp (the first-layer chamfer does the rest).

## Face.tessellate() triangles already point outward: don't flip Reversed faces (2026-12-11, #312 loop arm)

- `Face.tessellate()` winds each triangle with the face's outward normal, `Reversed` faces included: checked on a
  fused T against `Face.normalAt`. Flipping the triangle normal again for `Face.Orientation == "Reversed"` turns
  every reversed face's normal inward, so an overhang score built that way reads up as down. It told us a bracket
  had no support-free print face; it had one (404 mm² of small holes, which points and teardrops handle).
- For an orientation score, mesh the shape (`MeshPart.meshFromShape`) and use each facet's `Normal`: a closed
  mesh's facets point outward, after a mirror too. Test the score on a shape whose answer you know (a T: up +Z
  overhangs the cap's two undersides, up -Z nothing) before trusting it.
- `Mesh.MeshPoint` isn't iterable: use `V(p.x, p.y, p.z)`. A facet's `Points` are tuples.

## Print prep for parts with designed support; what the Orca check supports (2026-12-11, #312 loop arm)

- The check preset (`parts/slice/orca/orca.json`) slices with `bridge_no_support = 0`, so Orca supports flat ceilings
  too, not only slopes under 45°. A 2.7 mm flat at the tip of a bore's point made it support the whole Ø16 bore, and
  so did a 3.3 mm flat pocket roof. A 45° roof is supported (the threshold is inclusive). What it leaves alone: flanks
  of 50° or more, and flats under about 1 mm. For a capped point, 50° flanks leave a much shorter flat than 55° at the
  same height (Ø16 bore capped at r 12: 0.7 mm at 50°, 2.7 mm at 55°).
- A part that carries its own designed-in support (ribs one layer, 0.2, under the overhang, on the bed) must be sliced
  with Orca's support off (`orca-designed-support.json`), as the owner prints by default. With support on, Orca still
  supports over the ribs, since it doesn't know about them. With support off it warns of "floating regions" (the
  overhang's first layer over the gap), and slice-check's longest bridge line runs across the ribs. Both are expected.
  Measure the rib gap along the print's up (lift the ribs 0.19 and check they don't touch), not with `distToShape`:
  under a slope the square-on distance is smaller (0.14 at 44°).
- `printchamfer.chamfer` crashed FreeCAD (OCC SIGSEGV, no traceback) on a bed face with the ribs' 0.2 mm slits through
  it. Pass `leave=` for the edges near the support (a chamfer there would close the gap anyway).
- A bore finder that walks `Part.Cylinder` faces misses a bore that continues through a loft (the ring's bore above
  its cylindrical base). Cut that bore's point in the model, up the whole bore.
- Fusing a revolved ring end-to-end onto a ruled loft whose end section matches it exactly gave "Bnd_Box is void" one
  step later, and overlapping by 1° didn't help. One closed loft (`makeLoft(secs, True, True, True)`), with sparse
  sections where the profile is constant, worked.
- A probe for the wall above a bore must first check that the bore's top is solid. When it isn't (an open cradle, or
  a bore already pointed), the wall reads 0 and a capped point cuts below its own tangent points, into the walls.

## What a part's own checks don't ask: can it be put together? (2026-12-21, #312 loop arm r7)

- Overlap checks compare parts in their final places, so they can't see whether a part can get there: r6's cable plug
  (as modelled) is wider than the closed loop it had to pass. Extrude each pin, screw, plug and key along the path it takes
  and require nothing of the part in it (`loop_arm_r7_fc.py`, "it goes together").
- **Try every way in before calling a part impossible to assemble.** The first r7 said r6's roller pin couldn't go in, because
  the front was solid, and drilled a hole through the bar for it. The pin goes in from the other side, before the
  yoke; the owner saw it at once. The needless hole then weakened the part.
- Measure the thinnest wall round every bore and groove, as well as clearances: the same arm passed all its checks with a
  0.2 mm edge under the loaded pin and a groove breaking out through the front wall. A map of the whole surface (from points
  all over the STL, straight in to the far side) then found legs, wire covers and ridges of 0.3 to 0.5 nobody had looked at.
- A clearance cut all the way round for a motion that goes one way wastes wall: legs splayed for the arm's tilt were 0.4 thick,
  though it tilts only front to back. Cutting the obstacle itself, tilted, left them 2.07.
- Don't draw a bore's point by hand. The owner's spec is the print profile's (0.2 over the circle, `teardrop.py`); 50 deg points
  were turned down on r6 and drawn again on r7. On a very small bore the slicer may still flag a bridge over it: look at how
  wide the gap is in that layer before steepening anything.
- `Shape.BoundBox` is loose round tilted or curved faces: "flat on the bed" failed on a flat part. Use
  `optimalBoundingBox(False, False)` where the number decides something.
- Look for stand-ins before trusting a clearance or a weight: r6's chain links were plain boxes, and were 72 % of the
  moment the ramp has to lift.
- A PartDesign pocket "through all, both ways" (`pd.pocket` without a depth) cuts the whole body along that line: two wire
  bores meant for the arm's tip also ran through its connector, 80 mm away. No geometry check failed; the slice's
  bridge report ("bridge at Z 6.6") showed it. Give a pocket a depth unless it really crosses everything.
- `slice-check.py` reported this arm's bridges turned 180° in the STL's coordinates (a spot at Y +54 came out as Y −54):
  its map only looks for 90° turns. Check one known spot before hunting for a reported one.

## A faster sweep with the same answer (2026-12-21, #312 loop arm r7)

- Smallest distance between two sets of parts over many poses: give each part its bounding box in its **own** frame, posed with it. The
  distance between two such boxes is never more than the parts' own, so sort pairs by it and stop at the first that is further
  than the smallest found so far. Same 0.83 mm as the full run, about 80 s where it took 220 to 250 (world-axis boxes alone
  barely helped: a swung arm's box is mostly air).
- Stages that need nothing from each other can run as separate `freecadcmd` processes inside **one** heavy-run job
  (`loop_arm_r7_run.sh`): one memory cap, one place in the queue. A slot went from 6.5 min to 1.5.

## Shape faces for the tool path: one surface per wall, and look at the layers (2026-12-21, #312 loop arm r7)

- Two cuts that meet at a few degrees (a groove's cone roof, and the same roof tilted by 10) leave sliver faces and a kink in
  the outer wall on every layer they cross. The owner marks these: "optimized so the tool path is coherent". First ask
  whether both cuts are needed. Here the upright roof cleared the tilted ring already, so the tilted cut now stops at it.
- To stop one cut at another's surface, give the cutter its own body, trim it with that surface, then cut it from the part:
  `paramdoc.revolve()`, `groove()`, `boolean(body, [tool])`. Editing the sheet still rebuilds it.
- Slicer totals don't show it (gap fill 121.3 against 121.4 mm). Draw the walls of the layers through the spot, before and
  after, and check you drew the right end of the part.
- A V left between two features (a sloped roof beside an ear) is a groove to fill unless something moves through it. Work
  out what sweeps there before leaving it open, and say so in the script.
- Show the owner the parts as printed. An assembly built from the history's bodies has no teardrops or chamfers, since those are
  baked afterwards: it looks as if they were forgotten.
- `teardrop.py` stopped a point where the bore's wall ends. On a face leaning 7 deg out over the bore that left a 0.025 mm skin
  across the point; only `missing()`, run on the finished part, saw it. The point now runs out through open ends. Run
  `missing()` after `teardrop()` on every part, and believe it: a "bore" of length 0 in its list was the real skin.
- Check the assembly that ships, not just the shapes that went into it: swapping in as-printed parts lost the move to the pivot, and
  the arm lay 450 mm away while every clearance check passed. Read the finished document back (each part against the
  next one it joins), and look at a picture of the whole before sending the link.

## Designed-in print support, and a cam as one face (2026-12-21, #312)

- **A support has to come out by hand.** The owner's rule: nothing smaller than needle-nose pliers can get at. r6's
  bracket had three 1.2 ribs in slits, flush with the back face: nothing to hold. r7's is one block with a solid tail
  outside the part, 5 mm free on both sides of it, and a straight way out. Check all three on the solids: the tail's size,
  a box either side of it for the jaws, and the block moved out 1 mm at a time against the part.
- **Look for the volume the moving part really sweeps before leaving a gap.** Walls, ledges and gaps that "clear the arm"
  were nowhere near it: the arm's mesh turned through every swing and marked in a 1 mm grid takes 20 s and shows what is
  free.
- **A cam surface: two interpolated closed curves and `Part.makeRuledSurface`, not a loft with a section every half
  degree.** r6's ring had 2477 faces; the same ramp as one face gives 43 for the whole bracket and an identical height
  (checked at 189 points). Give the curves a parameter range about as long as the face is wide.
- **`Mesh.hasSelfIntersections()` also flags neighbours that only touch.** ~170 pairs on a good mesh, none deeper than
  0.002. Measure how far each flagged pair reaches through the other before chasing it.
- **A bore that ends on a wavy face** (the ring's, on the ramp) can need its teardrop run out past the highest spot:
  `teardrop.point()` with your own length, before `teardrop()`.

## A slot copied by extruding one section loses its undercut; mesh booleans for checks (2026-12-21, #59 docks)

- lite-68 rebuilt MadMax's keyslot on a pad by extruding the section taken 1 mm down. Upstream's slot is a dovetail, so
  the copy had straight walls and held nothing, through every later pass. The model's checks looked at outlines and
  clearances. Test the function: put the screw head in and pull it out, on the original part as well.
- OCC booleans on these remixed solids left a cut out without an error, or returned a null shape. manifold3d on the
  exported meshes built and tested five docks in under a minute (`cad/studies/dock_print_fixes.py`). After any cut,
  measure what is left inside the cutter.

## Size a printed wall in lines, not in round numbers (owner 2026-12-22, #59 docks)

- The owner refused a proposal whose clearances were right and whose walls ignored the printer. With classic walls, 0.42
  outer, 0.45 inner and 0.2 layers, whole lines come to 0.80 (2), 1.61 (4) and 2.43 mm (6): n lines overlap by 0.2146 x the
  layer height each. A "thicker" 1.38 was 2 lines and a filler strip. Put the line widths and the layer height on the
  parameter sheet, derive the walls from them, and count the lines in the G-code afterwards.
- Heights that matter (a lip, a press fit, a recess) are whole layers. A 0.35 lip can come out as one layer.
- An inside corner that seats a square part gets a small cylinder (radius 1.0, 0.5 past each face): no bulge in the corner to
  hold the part off, and no sharp corner for a crack to start.
- Automatic supports fill a blind magnet hole. Look where the support is, not only how much there is.
- A round cut exactly through a hexagon's corners is tangent to six edges, and the exported mesh came out self-crossing with a valid
  solid. Make it 0.05 bigger.

## Built-in supports, and slicing them (2026-12-22, #59 docks)

- **A one-line fin can vanish from the print without a warning** (2026-12-22). With classic walls and thin-wall detection
  off, Orca laid nothing for a 0.40 fin, only part of a 0.42 one, and the same line twice at 0.44. Two lines (0.80) print.
  Built-in supports (`builtin_support.py`, PRINT-RULES.md rule 9) take their fin from the profile for this reason.
- **`slice-check.py` kept its presets in the `--out` folder** and used the first ones again for a later run with another
  `--orca` file, so a "supports off" slice had them on. Fixed 2026-12-22. The proof is in the G-code: `; enable_support =`.
- **"Bridge" lines aren't what hangs.** On the docks the longest bridge line (5.4 mm) lay on a wall, while the lip's curved edge
  hung 7.9 mm in air as an "overhang wall" that no check looked at. `slice-check.py --max-air` measures every strand.
- Before a break-off support, ask if a build-up would do (owner 2026-12-22: "breakoff supports should be last choice"; "the
  line is where it interfers with functionality"). The hanger's M5 recesses already had one, a floor closing in steps.

## A slicer's wall lines can be worked out from the solid (2026-12-22)

- `layers.py` cuts the solid at each layer's middle and offsets the outline as classic walls do. On five parts (480 m of wall)
  98 to 99 % lay within 0.1 mm of Orca's. `platform/parts/layers-vs-gcode.py` measures it: run it for a new print profile.
- Orca's Arrange turns a part by odd angles (0.45° and 2.9° here), not only by 90. Before comparing its G-code with a model, fit
  the outer walls to the outer walls: fitted on all walls, it settles exactly one line over and looks half right.

## Adding Part Design features from a script, so that a person can go on with them (2026-12-22)

- **A feature that says it is valid can still be damaged in the Body.** On a real part a 0.6 mm chamfer was valid, with the right
  volume, and the Body's copy of it crossed itself (2525 mm³ too much). Compare `body.Shape` with `body.Tip.Shape`, not only `isValid()`.
- **A failed chamfer leaves the Body on its old shape.** After `body.removeObject` + `doc.removeObject`, call `body.touch()` and recompute.
- **A chamfer keeps its edges** through a changed size, a save, and other features switched off and on (`Suppressed`). FreeCAD renames
  the edges in `Base` itself, so another list of names doesn't mean that a person picked other edges.
- `App::DocumentObjectGroup` takes a feature out of its Body. To mark your own features, give them a text property.
- The sketch solver differs in the last digit from run to run. FreeCAD's PartDesign example gave two different STLs in 10 runs without an edit
  (5 of each: the same 1074 corners, 63 of 2144 triangles split a flat area the other way). So the same project can give other STL bytes: compare
  volume, area and size (`print_preflight/chain/receipt.py` in fc-print-preflight), and moments of inertia against their own scale.
