# Printed parts: every part this build prints

One folder holds every printed part, ready to slice (#63). The list of what to print is
[`bom/printed-parts.md`](../../bom/printed-parts.md) (#8 AC2): every "print" row there is a part here, or a link
when the part isn't copied. Parts that the bought Monolith CNC kit, Trident Backbone and kinematic bed mount replace
are left out.

- **`manifest.csv`**: one row per part: file, qty, **stage** (the stage issue #7–#15 where it's installed, read by the
  docs generator in #40), source repo, pinned commit, upstream path, sha256, licence.
- **`<source>/`**: unchanged upstream files, each folder with the upstream `LICENSE` and a `README.md` (repo, commit,
  upstream paths, "our changes: none").
- **`vt350/`**: our remixes, under the licence of the part each was made from ([`vt350/README.md`](vt350/README.md)
  says which `lite-N` each comes from).

`platform/parts/check-printed.py` checks all of this in CI (sha256s, files not in the manifest, rows without a file, "print"
rows without a part, stages, licences). The table below is generated from `manifest.csv` by
`platform/parts/check-printed.py --write-index`; edit the manifest, not the table.

## Design rules for the parts we design

The owner's rules (2026-11-18) for every printed part this repo designs (`vt350/`, and the edges our remixes add). The
numbers are in [`cad/data/print-profile.json`](../../cad/data/print-profile.json); the passes read them from there.

- **First-layer edges: a 0.5 mm chamfer.** The edges of the face that sits on the build plate, against elephant's foot.
  It is sized for the first layer's **squish**, which the slicer never sees: layers are sliced at their nominal
  heights (first 0.25, then 0.2), but the z offset is tuned per filament from how the first layer printed and sent at
  print start, not in the model's g-code, so the first layer really prints near 0.2 and the rest spreads sideways.
  0.5 covers the first two nominal layers (0.45); with the squish the third layer's outer wall starts just inside,
  with a slight under-pressure. So it is one tuned value, not a layer count: a face too narrow for it gets none, and
  the pass reports it. A filament study may change it.
- **Top edges: a 1.0 mm chamfer**, so the part isn't sharp. The top layers print at their nominal 0.2, and a 45 deg
  chamfer rises as much as it is wide, so the top chamfer and its step-downs on narrow faces are **whole 0.2 mm
  layers** (0.8, 0.6, 0.4, 0.2; under one layer, none): "the slicer will fight trying to make 0.25 work".
- **Bores: none**, unless it's a countersink for a flat-head screw (owner: "bores do not need chaphers unless its for
  a flathead screw of course"). A countersink is part of the design, not a chamfer added afterwards.
- **Style: a cast part** (owner, 2026-11-23). The printer's colours are those of old machine tools, and their parts
  were cast, so they have the curves a casting needs to release from its mould: no sharp outside corners and blended
  inside ones. Our own parts and our remixes carry that look, as the dock plates and the A4Tv2 parts already do:
  - outside corners of a part's outline rounded about **R3–R4** (dock plate R3/R4.3, standoff pads R4, A4Tv2 body
    R4), and thin walls' edges fully round;
  - **inside corners blended** (a fillet where a web or arm meets a wall), never a sharp notch;
  - the print rules above still win: **an edge on the print plate is never filleted, only chamfered** (0.5; owner,
    2026-11-23), the first-layer face stays flat, and nothing may hang (a rounded top edge replaces the 1.0 chamfer
    where it's used). Rounding the outline seen from above is fine: the bottom edge just follows the curve, chamfered.
  - **size the outline from the holes:** about 5 mm of wall outside a counterbore, then the R3–R4 corners on top of
    that (owner, 2026-11-30: 0.4 mm beside a Ø9.2 counterbore was "too close to the edge of the part");
  - **mating faces stay flat** for full contact (owner, 2026-11-23): a face that bears on another part (a bracket's
    face on an extrusion, a face something bolts against) is not rounded; its edges get only the 0.5 chamfer. The
    rounding goes on the other side.
- "First layer" and "top" follow the part's **print orientation**, so settle that first and write it in the pass and
  the part's README. A pass that builds a printed part makes and checks the chamfers with
  `fc-print-preflight/print_preflight/chain/printchamfer.py` (`chamfer()`, then `unchamfered()`; reduced and skipped edges are logged).
- **Bores get a slight teardrop** (owner, 2026-12-01 and 12-02, vt350#364): no bore is assumed round in print. A bore
  lying flat (or tilted past 45°) has a bridged apex: it gets a **shallow point** toward the top, its tip 0.2 above the
  circle, the flanks straight and tangent to the circle, **no flat on top** (a flat is itself a short bridge). Never draw
  one by hand or make it steeper: the owner turned down 50° to 55° points on 12-11 and again on 12-21. An upright bore
  that ends in a roof (blind from below, a counterbore's step) gets a 50° cone over the roof. Upright bores open at the
  top are left as they are. A pass makes and checks them with `fc-print-preflight/print_preflight/chain/teardrop.py` (`teardrop()`, then
  `missing()`), the sizes from `cad/data/print-profile.json` (`teardrop`). Bores that locate by their roundness (magnet
  pockets, press fits, upstream's parts) are excluded by name in the pass and go to the owner.
- **The rest, for any printer,** is in [the print rules](https://github.com/dvystrcil/fc-print-preflight/blob/main/PRINT-RULES.md): print
  direction and load, walls in whole lines, fits, inside corners. Which of our parts meet which rule:
  [`RULES-STATUS.md`](RULES-STATUS.md).
- **Exceptions:** a part's own go in as `force=` (a size for an edge the rules skip: a bearing pocket's lead-in, a thin rim
  the owner wants chamfered) and `leave=` (an edge kept sharp: a seat something runs on), written down in the pass.
  Example, the dancer sheave halves (lite-81, owner 2026-11-27): 0.5 on the plate face including the 1.2 rim's outer
  edge; a 0.5 lead-in at the 625's pocket ("if the edge which is part of the bearing plate cannot tolerate a 1.0, then
  do 0.5"); the groove's seat under the cable sharp; and the join sharp: two halves clamped face to face get no
  chamfer where they meet ("there is no reason to add a chamfer where the two halves join").

## Licences (#63 AC1)

Read from each upstream repository's `LICENSE` and `README.md` at the pinned commit on 2026-11-06. The repo is public
and non-commercial.

| Source | Pinned commit | Licence | Redistribute? | Attribution / conditions | Here |
|---|---|---|---|---|---|
| [Voron Trident](https://github.com/VoronDesign/Voron-Trident) | tag `VTr1` = [`86eae85`](https://github.com/VoronDesign/Voron-Trident/tree/86eae85057df4e3d1a07fe7eae44d6126724fe00) | GPL-3.0 | yes | licence text alongside, notices kept, source (upstream CAD) available | `voron-trident/` |
| [zruncho3d/madmax](https://github.com/zruncho3d/madmax) | [`6bf670d`](https://github.com/zruncho3d/madmax/tree/6bf670de9adcc5924e2fb552978161d7a9c7b1c8) | GPL-3.0 | yes | as above | `madmax/` |
| andrewmcgr's XOL-A4T-Cartographer (inside madmax, `User Mods/andrewmcgr/`) | same | GPL-3.0 (the repository's; the mod has no licence file of its own) | yes | as above; credit andrewmcgr | `madmax/andrewmcgr/`, remixes in `vt350/` |
| [DW-Tas/A4Tv2](https://github.com/DW-Tas/A4Tv2) (the build's toolhead since lite-15) | [`888755a`](https://github.com/DW-Tas/A4Tv2/tree/888755a97da9e1bd3062c35c914538342ef7d6f2) | CC BY-NC-SA 4.0 | yes, non-commercial | credit DW-Tas, link the licence, say what changed; adaptations under the same licence. README: NC means "A4Tv2 is the product", not printers that use it | `a4tv2/`, duct remix in `vt350/` |
| [Armchair-Heavy-Industries/A4T](https://github.com/Armchair-Heavy-Industries/A4T) (v1, replaced by A4Tv2) | [`d675d35`](https://github.com/Armchair-Heavy-Industries/A4T/tree/d675d3518c5a6213bb0d9dcc7380bbf9342066df) | CC BY-NC-SA 4.0 | yes, non-commercial | as A4Tv2 | not printed |
| [Monolith3D/LDO_Monolith_Gantry_Kits](https://github.com/Monolith3D/LDO_Monolith_Gantry_Kits) | [`95cb5fc`](https://github.com/Monolith3D/LDO_Monolith_Gantry_Kits/tree/95cb5fc3957369aeb1e631f4656880bdb69ea770) | CC BY-NC-SA 4.0 | yes, non-commercial | credit Monolith3D, link the licence, same licence for adaptations | `ldo-monolith/` |
| [Monolith3D/Toolheads_for_Monolith](https://github.com/Monolith3D/Toolheads_for_Monolith) | [`e205bff`](https://github.com/Monolith3D/Toolheads_for_Monolith/tree/e205bff37e405bfbeb40fe2d8f46dbeda45c7b73) | GPL-3.0; README: "Geometry and designs from other projects, including their derivatives, remain subject to their original licenses" | yes (check each part's origin) | as GPL-3.0 | not printed: its belt clamp is still "decide" |
| [DW-Tas/EMU](https://github.com/DW-Tas/EMU) | [`0e92ca2`](https://github.com/DW-Tas/EMU/tree/0e92ca241eb2627fab224660ef5925ee872ad0e3) | CC BY-NC-SA 4.0 | yes, non-commercial | as A4Tv2 | link only: its parts come from its own configurator, tracked separately |
| [LorinczElectronics/Orbiter-Toolboards](https://github.com/LorinczElectronics/Orbiter-Toolboards) (Orbitool O2S wire restraint) | [`52a5a33`](https://github.com/LorinczElectronics/Orbiter-Toolboards/tree/52a5a330e1c57ea71ecdc2192382872b0b254452) | CC0-1.0 | yes | none (public domain dedication); credited anyway | `orbiter-toolboards/` |
| [tanaes/whopping_Voron_mods](https://github.com/tanaes/whopping_Voron_mods) (Clicky-Clack door) | [`62268ed`](https://github.com/tanaes/whopping_Voron_mods/tree/62268ed817878e54d6a1186882060aa8368d4f0f) | GPL-3.0 | yes | as GPL-3.0 | `clicky-clack/` |
| this repo (the user's BTT 5160 base) | — | GPL-3.0-or-later (the root `LICENSE`) | yes | — | `vt350/btt5160-base-4-middle-screws/` |

Every source in `bom/printed-parts.md` allows redistribution, so nothing is link-only for licence reasons. The EMU is
link-only because its part list isn't chosen yet.

## Index (#63 AC5)

<!-- BEGIN GENERATED by platform/parts/check-printed.py --write-index: do not edit by hand -->

| Part | Qty | Stage | Source | Licence | Material / print notes | File |
|---|---|---|---|---|---|---|
| Door hinge, sleeve part | 3 | #9 | Clicky-Clack door | GPL-3.0 | PET-GF (owner 2026-11-17: door hinges sag; stiffest, creep-resistant grade the Neptune prints; notes/filaments-ambrosia.md); ×3 for 3 hinges (upstream ships ×2) | [`clicky-clack/Hinge-L-sleeve-2X.stl`](clicky-clack/Hinge-L-sleeve-2X.stl) |
| Door hinge, solid part | 3 | #9 | Clicky-Clack door | GPL-3.0 | PET-GF (owner 2026-11-17: door hinges sag; stiffest, creep-resistant grade the Neptune prints; notes/filaments-ambrosia.md); ×3 for 3 hinges (upstream ships ×2) | [`clicky-clack/Hinge-L-solid-2X.stl`](clicky-clack/Hinge-L-solid-2X.stl) |
| Extrusion drill guide, 10 mm | 1 | #9 | Voron Trident R1 | GPL-3.0 | any material (assembly jig) | [`voron-trident/10mm_extrusion_drill_guide.stl`](voron-trident/10mm_extrusion_drill_guide.stl) |
| Extrusion drill guide, 140 mm | 1 | #9 | Voron Trident R1 | GPL-3.0 | any material (assembly jig) | [`voron-trident/140mm_extrusion_drill_guide.stl`](voron-trident/140mm_extrusion_drill_guide.stl) |
| MGN9 rail guide (Z and Y rails) | 2 | #10 | Voron Trident R1 | GPL-3.0 | any material (assembly jig); also used for the Y rails in #11 | [`voron-trident/MGN9_rail_guide_x2.stl`](voron-trident/MGN9_rail_guide_x2.stl) |
| Z carriage cover, left | 1 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); accent colour | [`voron-trident/[a]_z_carriage_left.stl`](voron-trident/%5Ba%5D_z_carriage_left.stl) |
| Z carriage cover, right | 1 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); accent colour | [`voron-trident/[a]_z_carriage_right.stl`](voron-trident/%5Ba%5D_z_carriage_right.stl) |
| Z carriage, left | 1 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md) | [`voron-trident/z_carriage_left.stl`](voron-trident/z_carriage_left.stl) |
| Z carriage, rear (2-hole chain mount) | 1 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); pick 2-hole or 3-hole to match the Z chain (decide, #10 AC4); alternative: z-rear-carriage | [`voron-trident/z_carriage_rear_2hole.stl`](voron-trident/z_carriage_rear_2hole.stl) |
| Z carriage, rear (3-hole chain mount) | 1 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); pick 2-hole or 3-hole to match the Z chain (decide, #10 AC4); alternative: z-rear-carriage | [`voron-trident/z_carriage_rear_3hole.stl`](voron-trident/z_carriage_rear_3hole.stl) |
| Z carriage, right | 1 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md) | [`voron-trident/z_carriage_right.stl`](voron-trident/z_carriage_right.stl) |
| Z rail stop | 3 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); accent colour | [`voron-trident/[a]_z_rail_stop_x3.stl`](voron-trident/%5Ba%5D_z_rail_stop_x3.stl) |
| Z rear extrusion bracket, left | 1 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); Monolith FAQ: rotate 180° in Full Travel mode, or plain brackets in No Protrusion mode | [`voron-trident/z_rear_extrusionbracket_left.stl`](voron-trident/z_rear_extrusionbracket_left.stl) |
| Z rear extrusion bracket, right | 1 | #10 | Voron Trident R1 | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); Monolith FAQ: rotate 180° in Full Travel mode, or plain brackets in No Protrusion mode | [`voron-trident/z_rear_extrusionbracket_right.stl`](voron-trident/z_rear_extrusionbracket_right.stl) |
| Cable management clip, L | as-needed | #11 | LDO Monolith kit | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); quantity per the LDO manual (not stated in the repo) | [`ldo-monolith/Cable_management_clip_L.stl`](ldo-monolith/Cable_management_clip_L.stl) |
| Cable management clip, M | as-needed | #11 | LDO Monolith kit | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); quantity per the LDO manual (not stated in the repo) | [`ldo-monolith/Cable_management_clip_M.stl`](ldo-monolith/Cable_management_clip_M.stl) |
| Cable management clip, S | as-needed | #11 | LDO Monolith kit | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md); quantity per the LDO manual (not stated in the repo) | [`ldo-monolith/Cable_management_clip_S.stl`](ldo-monolith/Cable_management_clip_S.stl) |
| MadMax SpeedClip, 9 mm belts | 2 | #11 | MadMax | GPL-3.0 | PET-GF (owner 2026-11-20: kinematics parts; rigidity and heat; notes/filaments-ambrosia.md) | [`madmax/SpeedClip_4mm_Gap_9mm.stl`](madmax/SpeedClip_4mm_Gap_9mm.stl) |
| MGN12 rail guide (X rail) | 2 | #11 | Voron Trident R1 | GPL-3.0 | any material (assembly jig) | [`voron-trident/MGN12_rail_guide_x2.stl`](voron-trident/MGN12_rail_guide_x2.stl) |
| Beacon cord clip block (upper clip, on the carriage arm) | 1 | #11 | vt350 (this repo) | GPL-3.0-or-later | PET-GF (owner 2026-11-20: toolhead parts are PET-GF; notes/filaments-ambrosia.md); lite-91 (#357, #408): printed on its bottom face (model +Z up), no support; M3 x 16 SHCS from behind the arm into a CNC Kitchen M3x5x4 heat-set insert; cord bore 4.65, opening 3.6 (owner's test print); editable history cad/parts/beacon_cord_clip_block_fc.py | [`vt350/vt350-beacon-cord/Beacon cord clip block.stl`](vt350/vt350-beacon-cord/Beacon%20cord%20clip%20block.stl) |
| MadMax carriage, Beacon RevH pocket, 9 mm belts | 1 | #11 | vt350 remix | GPL-3.0 | PET-GF (owner 2026-11-20: the MadMax carriage prints with the toolhead; notes/filaments-ambrosia.md); lite-25 (#58, PR #62), Beacon pocket 0.30 deeper in lite-73 (#263); from andrewmcgr's MadMaxCarriage @6bf670d | [`vt350/madmax-andrewmcgr-carriage-beacon/MadMaxCarriage Beacon RevH pocket 9mm belts.stl`](vt350/madmax-andrewmcgr-carriage-beacon/MadMaxCarriage%20Beacon%20RevH%20pocket%209mm%20belts.stl) |
| A4Tv2 LED carrier | 2 | #12 | A4Tv2 | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md) | [`a4tv2/LED_Carrier.stl`](a4tv2/LED_Carrier.stl) |
| A4Tv2 LED diffuser | 2 | #12 | A4Tv2 | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md); transparent filament ([t]) | [`a4tv2/[t]_LED_diffuser.stl`](a4tv2/%5Bt%5D_LED_diffuser.stl) |
| A4Tv2 Orbiter Crossbow adapter | 2 | #12 | A4Tv2 | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md); accent colour | [`a4tv2/[a]_orbiter-crossbow-adapter_o2_xol.stl`](a4tv2/%5Ba%5D_orbiter-crossbow-adapter_o2_xol.stl) |
| A4Tv2 hotend-fan duct (Dragon UHF, 2510) | 2 | #12 | A4Tv2 | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md) | [`a4tv2/Duct-HEF-Dragon-UHF.stl`](a4tv2/Duct-HEF-Dragon-UHF.stl) |
| A4Tv2 main body, hex (Dragon ACE Volcano, Orbiter, XOL) | 2 | #12 | A4Tv2 | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md) | [`a4tv2/hex-main-body_DAV_o2_xol.stl`](a4tv2/hex-main-body_DAV_o2_xol.stl) |
| MadMax dock keyslot plate, one per dock | 0 | #12 | MadMax / andrewmcgr | GPL-3.0 | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF, docks included; #8 AC1); upstream spelling 'Asembly'; replaced by vt350/madmax-andrewmcgr-dock-keyslot-pads (lite-68, #59) | [`madmax/andrewmcgr/Dock Asembly.stl`](madmax/andrewmcgr/Dock%20Asembly.stl) |
| MadMax tool plate (XOL), one per head | 2 | #12 | MadMax / andrewmcgr | GPL-3.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md) | [`madmax/andrewmcgr/Plate Assembly.stl`](madmax/andrewmcgr/Plate%20Assembly.stl) |
| MadMax tool plate back, one per head | 2 | #12 | MadMax / andrewmcgr | GPL-3.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md) | [`madmax/andrewmcgr/Plate Back.stl`](madmax/andrewmcgr/Plate%20Back.stl) |
| Orbitool O2S wire restraint, body | 2 | #12 | Orbiter-Toolboards | CC0-1.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md); strain relief for the O2S cable (lite-35); one per tool | [`orbiter-toolboards/O2S-WirerestrainBody.stl`](orbiter-toolboards/O2S-WirerestrainBody.stl) |
| Orbitool O2S wire restraint, lock | 2 | #12 | Orbiter-Toolboards | CC0-1.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md); strain relief for the O2S cable (lite-35); one per tool | [`orbiter-toolboards/O2S-Wirestrain_Lock.stl`](orbiter-toolboards/O2S-Wirestrain_Lock.stl) |
| Dancer stack X -167 (T3-T4, 4 plates), section 1 of 3, foot | 1 | #12 | vt350 (this repo) | GPL-3.0-or-later | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF); lite-89 (#382): printed standing (model +Z up), no supports needed beyond Orca's 45-degree default, no bridge over 5 mm; 187.0 cm3; full-width foot, tie-rod nut pockets coned | [`vt350/vt350-dancer-stacks/Dancer stack X -167 section 1 of 3.stl`](vt350/vt350-dancer-stacks/Dancer%20stack%20X%20-167%20section%201%20of%203.stl) |
| Dancer stack X -167 (T3-T4, 4 plates), section 2 of 3, middle | 1 | #12 | vt350 (this repo) | GPL-3.0-or-later | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF); lite-89 (#382): printed standing (model +Z up), no supports needed beyond Orca's 45-degree default, no bridge over 5 mm; 212.1 cm3 | [`vt350/vt350-dancer-stacks/Dancer stack X -167 section 2 of 3.stl`](vt350/vt350-dancer-stacks/Dancer%20stack%20X%20-167%20section%202%20of%203.stl) |
| Dancer stack X -167 (T3-T4, 4 plates), section 3 of 3, cap | 1 | #12 | vt350 (this repo) | GPL-3.0-or-later | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF); lite-89 (#382): printed standing (model +Z up), no supports needed beyond Orca's 45-degree default, no bridge over 5 mm; 108.8 cm3; meshed at a coarser chord tolerance (derive_stls picks the finest clean one, up to 0.1 mm), as 0.01 mm crossed itself at the support cones' tips (#357) | [`vt350/vt350-dancer-stacks/Dancer stack X -167 section 3 of 3.stl`](vt350/vt350-dancer-stacks/Dancer%20stack%20X%20-167%20section%203%20of%203.stl) |
| Dancer stack X -324.2 (T0-T2, 3 plates), section 1 of 3, foot | 1 | #12 | vt350 (this repo) | GPL-3.0-or-later | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF); lite-89 (#382): printed standing (model +Z up), no supports needed beyond Orca's 45-degree default, no bridge over 5 mm; 139.1 cm3; full-width foot, tie-rod nut pockets coned | [`vt350/vt350-dancer-stacks/Dancer stack X -324.2 section 1 of 3.stl`](vt350/vt350-dancer-stacks/Dancer%20stack%20X%20-324.2%20section%201%20of%203.stl) |
| Dancer stack X -324.2 (T0-T2, 3 plates), section 2 of 3, middle | 1 | #12 | vt350 (this repo) | GPL-3.0-or-later | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF); lite-89 (#382): printed standing (model +Z up), no supports needed beyond Orca's 45-degree default, no bridge over 5 mm; 158.8 cm3 | [`vt350/vt350-dancer-stacks/Dancer stack X -324.2 section 2 of 3.stl`](vt350/vt350-dancer-stacks/Dancer%20stack%20X%20-324.2%20section%202%20of%203.stl) |
| Dancer stack X -324.2 (T0-T2, 3 plates), section 3 of 3, cap | 1 | #12 | vt350 (this repo) | GPL-3.0-or-later | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF); lite-89 (#382): printed standing (model +Z up), no supports needed beyond Orca's 45-degree default, no bridge over 5 mm; 91.3 cm3; meshed at a coarser chord tolerance (derive_stls picks the finest clean one, up to 0.1 mm), as 0.01 mm crossed itself at the support cones' tips (#357) | [`vt350/vt350-dancer-stacks/Dancer stack X -324.2 section 3 of 3.stl`](vt350/vt350-dancer-stacks/Dancer%20stack%20X%20-324.2%20section%203%20of%203.stl) |
| A4Tv2 4010 duct for the MadMax dock (3 inserts), left | 2 | #12 | vt350 remix | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md); lite-68 (#59): prints flat as DW-Tas's duct; 3 short M3 inserts in spot-faces; one per head | [`vt350/a4tv2-duct-4010-madmax-dock/A4Tv2 Duct-4010-left MadMax dock.stl`](vt350/a4tv2-duct-4010-madmax-dock/A4Tv2%20Duct-4010-left%20MadMax%20dock.stl) |
| A4Tv2 4010 duct for the MadMax dock (3 inserts), right | 2 | #12 | vt350 remix | CC BY-NC-SA 4.0 | PET-GF (owner 2026-11-17: toolhead parts; notes/filaments-ambrosia.md); lite-68 (#59): prints flat as DW-Tas's duct; 3 short M3 inserts in spot-faces; one per head | [`vt350/a4tv2-duct-4010-madmax-dock/A4Tv2 Duct-4010-right MadMax dock.stl`](vt350/a4tv2-duct-4010-madmax-dock/A4Tv2%20Duct-4010-right%20MadMax%20dock.stl) |
| MadMax dock arm, −9.06 mm | 4 | #12 | vt350 remix | GPL-3.0 | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF, docks included; #8 AC1); lite-23 (#53); a top and a bottom arm per dock, right dock = same part turned round | [`vt350/madmax-andrewmcgr-dock-arm/Dock Arm -9.06mm.stl`](vt350/madmax-andrewmcgr-dock-arm/Dock%20Arm%20-9.06mm.stl) |
| MadMax dock keyslot plate with standoff pads, left | 1 | #12 | vt350 remix | GPL-3.0 | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF, docks included; #8 AC1); lite-68 (#59): outer face down, pads up, no supports; one per dock | [`vt350/madmax-andrewmcgr-dock-keyslot-pads/Dock Asembly standoff pads left.stl`](vt350/madmax-andrewmcgr-dock-keyslot-pads/Dock%20Asembly%20standoff%20pads%20left.stl) |
| BTT TMC5160T Plus base (4 middle screws) | 1 | #13 | vt350 remix | GPL-3.0-or-later | Ambrosia ASA (owner 2026-11-20: every e-box part; Orca preset Ambrosia ASA - warmer); the user's own design (Fusion 360, 2026-05-16), not from a lite-N model; STEP source beside it; check how many drivers one base holds | [`vt350/btt5160-base-4-middle-screws/btt5160-base-4-middle-screws.stl`](vt350/btt5160-base-4-middle-screws/btt5160-base-4-middle-screws.stl) |
| Door handle | 1 | #14 | Clicky-Clack door | GPL-3.0 | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF; #8 AC1) | [`clicky-clack/Handle.stl`](clicky-clack/Handle.stl) |
| Door handle hinge, bottom | 1 | #14 | Clicky-Clack door | GPL-3.0 | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF; #8 AC1) | [`clicky-clack/Handle-Hinge_Bottom.stl`](clicky-clack/Handle-Hinge_Bottom.stl) |
| Door handle hinge, top | 1 | #14 | Clicky-Clack door | GPL-3.0 | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF; #8 AC1) | [`clicky-clack/Handle-Hinge_Top.stl`](clicky-clack/Handle-Hinge_Top.stl) |
| Door latch | 1 | #14 | Clicky-Clack door | GPL-3.0 | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF; #8 AC1) | [`clicky-clack/Latch.stl`](clicky-clack/Latch.stl) |
| Door panel clip | 1 | #14 | Clicky-Clack door | GPL-3.0 | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF; #8 AC1) | [`clicky-clack/Panel_Clip.stl`](clicky-clack/Panel_Clip.stl) |
| Chamber camera housing (front cover v4 + back cover v1) | 1 | #14 | Printables 305428 (lukeslabonline) | Public Domain (Creative Commons) | PET-GF (owner 2026-11-20: anything inside the chamber is PET-GF; #8 AC1); link only: Printables isn't a git source; print camera_front_cover-v4 and camera_case_back_cover-v1; M2.5x15+ screws; mount waits on #37 | link only: [upstream](https://www.printables.com/model/305428) |
| EMU (filament unit, per lane) | as-needed | #15 | EMU | CC BY-NC-SA 4.0 | link only: parts come from EMU's own configurator and are tracked separately (#8 AC2); stage not set by any stage issue yet | link only: [upstream](https://github.com/DW-Tas/EMU/tree/0e92ca241eb2627fab224660ef5925ee872ad0e3) |

**Full set:** 65 printed pieces from 46 files, plus 3 file(s) printed as needed. 2 part(s) are links only, not counted. Rows marked *alternative* are pick-one: one of each group is counted.

<!-- END GENERATED -->
