# Printed parts: first pass (#8 AC2)

**The files are in [`parts/printed/`](../parts/printed/)** (#63): every "print" row below, pinned to an upstream commit, with its licence and a sha256. `platform/parts/check-printed.py` fails if a "print" row here has no part or link there.

Source for stock parts: **Voron Trident R1** STLs at tag
[`VTr1`](https://github.com/VoronDesign/Voron-Trident/tree/VTr1/STLs) (last
updated 2026-05-31). `main` in the Voron repo is now **R2** (released
2026-06-13), and the Backbone isn't compatible with R2, so don't download
from `main`. In the file names, `_xN` is the quantity and `[a]` marks an
accent-colour part.

Status key:
- **print**: needed as-is.
- **replaced**: a bought part does this job.
- **decide**: waits on an open decision.
- **custom**: no stock part fits this build, so it needs its own design.
- **skip**: not used.

## Stock Trident R1 parts

| Folder / part | Status | Why |
|---|---|---|
| `Gantry/AB_Drive_Units/*` (a/b drive frames, wire cover, Y endstop) | replaced | Monolith CNC kit (rear motor mounts) |
| `Gantry/Front_Idlers/*` | replaced | Monolith CNC kit (front motorless mounts) |
| `Gantry/X_Axis/XY_Joints/*` (MGN12 joints, cable bridges, endstop pods) | replaced | Monolith milled XY joints. **Note: they use MGN9H Y-carriages**, so the Y rails are MGN9, not the model's MGN12. The endstop approach is still open: see [Toolheads for Monolith](https://github.com/Monolith3D/Toolheads_for_Monolith). |
| `Gantry/X_Axis/X_Carriage/*` | replaced | MadMax shuttle on the front X rail (#19). **Print the 9 mm-belt versions** (#58): carriage = `parts/printed/vt350/madmax-andrewmcgr-carriage-beacon/MadMaxCarriage Beacon RevH pocket 9mm belts.stl` (copied from `cad/derived/`; andrewmcgr's Beacon/Cartographer carriage with upstream's 9 mm belt pockets); Beacon cord clip block = `parts/printed/vt350/vt350-beacon-cord/Beacon cord clip block.stl` ×1 (lite-91, #357: on the carriage's arm; M3x16 SHCS + CNC Kitchen M3x5x4 heat-set insert; the lower cord holder is part of the carriage); belt clips = upstream [`STL/SpeedClip_4mm_Gap_9mm.stl`](https://github.com/zruncho3d/madmax/blob/6bf670de9adcc5924e2fb552978161d7a9c7b1c8/STL/SpeedClip_4mm_Gap_9mm.stl) ×2, unmodified (`parts/printed/madmax/`). The 6 mm-belt carriage and `SpeedClip_4mm_Gap` don't fit the 9 mm belts |
| `Gantry/chain_wire_anchor_*` | decide | Toolchanger cable routing: per-tool umbilicals or chains (#19) |
| `Z_Assembly/z_stepper_left/right/rear` | replaced | Trident Backbone plate |
| `Z_Assembly/z_cable_chain_mount_2hole/3hole` | decide | Collides with the Backbone (#7 comment). Needs a Backbone-compatible anchor. |
| `Z_Assembly/z_carriage_left/right`, `[a]_z_carriage_left/right` | print | |
| `Z_Assembly/z_carriage_rear_2hole` or `_3hole` | print (pick one) | Matches the Z chain choice |
| `Z_Assembly/z_bed_left/right/rear` | decide | The aluminium kinematic mount probably replaces these. Confirm against its kit contents. |
| `Z_Assembly/[a]_z_rail_stop_x3` | print | |
| `Z_Assembly/z_rear_extrusionbracket_left/right` | print | Monolith FAQ: rotate 180° in Full Travel mode, or use plain brackets in No Protrusion mode |
| `Z_Assembly/nozzle_probe.stl` | decide | Probe not chosen yet |
| `Z_Assembly/wago_221-412_mount.stl` | decide | Wiring plan (#13) |
| `ElectronicsBay/Controller_Mounts/Octopus_bracket_set.stl` | decide | Octopus Pro is owned; mount style depends on the pack location (#5) |
| `ElectronicsBay/raspberrypi_bracket.stl` | decide | Pi 5 + NVMe HAT. Check the stack height (#5). |
| `ElectronicsBay/` DIN mounts, PSU brackets, deck supports, cable anchors, WAGO mount | decide | Pack location and PSU model (#5) |
| `Exhaust_Filter/*` | decide | Chamber thermal design (#4) |
| `Panels/Front_Doors/*` (hinges, handles, latch) | replaced | The [Clicky-Clack fridge door](https://github.com/tanaes/whopping_Voron_mods/tree/main/clickyclacky_door) is used instead (see below) |
| `Panels/*panel_clip*` 4 mm / 6 mm | decide | Panel thickness (#4). The 4040's 6 mm slot takes the stock clips. |
| `Panels/bottom_panel_*`, `wire_cover_*` | decide | Pack location (#5) |
| `Skirt/350/*`, skirt corners, fan grills, keystone, power inlet | custom | The 4040 frame is 550 mm outside (stock 350 is 510), so stock skirts don't fit. Feet and skirt need a custom design. |
| `Skirt/mini12864_*`, `[a]_btt_knob_light_shield` | skip | The screen is the Pad 7 |
| `Spool_Management/*` | skip | Replaced by the EMU |
| `Tools/10mm_extrusion_drill_guide`, `140mm_extrusion_drill_guide` | print | For fixing any holes by hand ("a few holes we got wrong") |
| `Tools/MGN9_rail_guide_x2`, `MGN12_rail_guide_x2` | print | MGN9 for the Z and Y rails, MGN12 for the X rail |
| `Tools/110mm_Y_alignment_spacer_x2`, `pulley_jig` | decide | The Monolith has its own alignment helpers |

## Kit and mod printed parts

| Source | Parts | Qty | Status |
|---|---|---|---|
| [LDO Monolith kit STLs](https://github.com/Monolith3D/LDO_Monolith_Gantry_Kits/tree/main/STLs) | `Cable_management_clip_S/M/L` | per the manual | print |
| same | `LDO_9mm_VT_NP_spacer` | — | only if using No Protrusion mode |
| [Toolheads for Monolith](https://github.com/Monolith3D/Toolheads_for_Monolith) | belt clamp / belt alignment helper | 1 | decide: how the MadMax shuttle takes the belts |
| [MadMax](https://github.com/zruncho3d/madmax) | shuttle, docks, dock mounts. This build uses andrewmcgr's XOL-A4T-Cartographer mod: `Plate Assembly` + `Plate Back` (on each head) and `Dock Asembly` (the keyslot plate, per dock); the carriage and the 4 dock arms are our remixes (`parts/printed/vt350/`). The Dock Brackets are replaced by bosses on the A4Tv2 ducts (lite-23, #53) | shuttle ×1, dock **per tool** | print. Dock mount style waits on #19 (2WD, so not the AWD front support). |
| [A4Tv2](https://github.com/DW-Tas/A4Tv2) | toolhead body + Crossbow adapter. The model's heads are A4Tv2 since lite-15 (they replaced the [A4T](https://github.com/Armchair-Heavy-Industries/A4T) v1): the hex DAV (Dragon ACE Volcano, no spacer) / Orbiter (`o2`) / XOL main body (`hex-main-body_DAV_o2_xol`, since lite-73, #263; the Dragon Rapido UHF body before), `[a]_orbiter-crossbow-adapter_o2_xol`, `Duct-HEF-Dragon-UHF`, LED carrier + diffuser. The 4010 ducts are our remix with dock bosses (`parts/printed/vt350/`). The O2S / OSS have no A4Tv2 printed part | **per tool** | print |
| [Orbiter-Toolboards](https://github.com/LorinczElectronics/Orbiter-Toolboards) | Orbitool O2S wire restraint (`O2S WirerestrainBody` + `O2S Wirestrain_Lock`): the strain relief for the O2S cable, in the model since lite-35 (#19) | **per tool** | print |
| [EMU](https://github.com/DW-Tas/EMU) | separate unit; its own configurator | per lane | print, tracked separately |
| [Clicky-Clack fridge door](https://github.com/tanaes/whopping_Voron_mods/tree/main/clickyclacky_door) (tanaes) | `Hinge-L-solid`, `Hinge-L-sleeve` (each **×3**, one per hinge; upstream ships ×2), `Handle`, `Handle-Hinge_Top`, `Handle-Hinge_Bottom`, `Latch`, `Panel_Clip` | 3 hinges | print. The model's door already follows this design: `Bottom Hinge`, `Latch Handle`, `Panel_Clip` and M5×50 dowel pins are all in it. Upstream hardware for 2 hinges is 6 M5×7×8 split bushings, 4 M5 dowel pins (40–50 mm), 4 M3×20 SHCS, 12 M3×8 SHCS, 12 6×3 magnets, 1 M3×8 BHCS, 1 M3 heat-set insert, 4 M5×16 BHCS, the HSCPF3H-B-2000 retainer strip and a 3 mm acrylic panel. The third hinge adds 1 dowel pin and 2 bushings. **This build differs from upstream:** the door frame is 2040 at full frame height (in the frame order, #7), not upstream's 2020 at 470 × 500 mm, so the panel size and retainer length must come from the model. |
| [Printables 305428](https://www.printables.com/model/305428) (lukeslabonline, "USB Camera Housing") | Chamber camera housing for the Luke's Laboratory Nocturne camera: `camera_front_cover-v4` + `camera_case_back_cover-v1` (the two the model uses since lite-16). Needs M2.5×15 or longer screws (the author's note). Licence: Creative Commons **Public Domain** (read from the Printables page as saved in the model's download, 2026-11-17), so it could be copied; linked, since the checker re-downloads copies from git only. The mount (the upload's GoPro 2020 mount, or a custom one) waits on #37 | 1 each | print |
| vt350 (this repo) | BTT TMC5160T Plus base (`btt5160-base-4-middle-screws`, the user's own design, GPL-3.0-or-later) | 1 | print |
| vt350 (lite-89, `cad/passes/lite89_dancer_stacks.py`, #382; the stacks from lite-81, #312) | **Dancer stacks**: 2 stacks (X -324.2 for T0-T2, 3 plates; X -167 for T3-T4, 4 plates), each 3 sections printed standing (foot, middle, cap) and tied by M4 rods; the files are in `parts/printed/vt350/vt350-dancer-stacks/` | 6 sections (the same for 2 or 5 tools: the stacks carry all 5 dancers) | print. **Hardware per stack:** 2 × M4 threaded rod + nuts (lite-81), 1 × M5x16 SHCS (ISO 4762) + 1 × M5 drop-in T-nut into the gantry 2020's bottom slot (lite-89). Wear test first (owner 2026-12-04: refine after the wear rig prints) |
| vt350 (lite-36, `cad/passes/lite36_roof_exit.py`, #3 AC4) | **Roof exit clamp**, `base` + `cap`: holds a head's bowden tube and O2S USB cable where they leave through the roof | 1 per tool: **2** for the 2-tool build (5 in the model) | custom: designed in the model, no STL yet. **Hardware per clamp:** 2 × M5×25 SHCS + 2 × M5 T-nut (into the rear top 4040's slot, through the roof panel); 2 × M3×20 SHCS + 2 × M3 washer + 2 × M3 nyloc nut (front through-bolts: flange + felt + roof panel, nut inside); 2 × M3×12 SHCS + 2 × M3 heat-set insert (cap to base). **2-tool build total:** 4 × M5×25 SHCS, 4 × M5 T-nut, 4 × M3×20 SHCS, 4 × M3 washer, 4 × M3 nyloc, 4 × M3×12 SHCS, 4 × M3 heat-set insert. From `cad/data/logs/lite36_roof_exit.json` (`fasteners_added_per_exit`) |
| vt350 (lite-40, `cad/passes/lite40_o2s_cables.py`, #3 AC2/AC5) | **Cable channel** ("flat conduit"): `body` (white) + `cover` (accent orange) carrying the O2S USB cables from the roof exit clamps along the rear edge, down the rear-right corner to the side pack; open to the back, the cover clips over it; one lane per tool, stacked | **0** (removed in lite-82, #336: the Hexa moved behind the roof clamps, the cables no longer run to the side pack) | custom: designed in the model, no STL yet. ~510 mm along X + an R 60–86 corner + ~355 mm down: **prints in segments** (≤ 300 mm each, joints not designed yet) |
| vt350 (lite-40) | **Cable channel post** (on the roof over the rear top 4040, carries the channel's horizontal run) | **0** (removed in lite-82, #336: the Hexa moved behind the roof clamps, the cables no longer run to the side pack) | custom: no STL yet. **Hardware per post:** 1 × M5×25 SHCS + 1 × M5 T-nut (rear top 4040, rear slot, through the roof panel); fixings to the channel not designed |
| vt350 (lite-40) | **Cable channel arm** (rear-right upright's back face to the channel's vertical run) | **0** (removed in lite-82, #336: the Hexa moved behind the roof clamps, the cables no longer run to the side pack) | custom: no STL yet. **Hardware per arm:** 1 × M5×10 BHCS + 1 × M5 T-nut |
| vt350 (lite-82 + lite-83 cast, `cad/passes/lite82_hexa_rear.py`, `cad/passes/lite83_hexa_cast.py`, #336) | **Nitehawk Hexa holder** (one part, cast style): a plate (the board on 4 diamond bosses with M3 heat-set inserts, each pair built up from the bed by a rib, so no supports) and 2 arms, 14 wide (a foot on the rear top 4040's back face and a beam to the plate), all standing on one flat bottom, printed on it (owner 2026-11-29). Rounded rims, blended inside corners; the feet's backs and the boss seats flat with a 0.5 chamfer | 1 | custom: designed in the model, no STL yet. **Hardware:** 4 × M3×6 + 4 × M3 insert (board), 4 × M5×10 + 4 × M5 drop-in T-nut (the feet to the 4040's back slots, Z 660 / 680) |
| vt350 (lite-84, `cad/passes/lite84_ebox_ducts.py`, shapes from the study `cad/studies/ebox_ducts.py`, #5, #344) | **E-box wiring ducts**: 13 `body` (white U channels on the DIN rails' face, 4 mm finger slots every 10 mm; duct 1 with a divider, mains below and DC above), 13 `cover` (orange, snap-on: a 0.5 mm bead in a groove), 15 `hanger` (white: a tongue up into a TS35 rail's lip pocket; duct 3's on the inner top 2020). Print chamfers only, no cast rounding (owner 2026-11-27: "for the channels there is no need for the treatment") | 1 set: 41 pieces, each fits the 220 bed | custom: designed in the model, no STL yet (meshes from the study in `~/Documents/VT350/renders/ebox-ducts-study/parts/`). **Hardware:** 21 × M3×6 FHCS + 21 × M3 insert, 3 × M5×12 SHCS + 3 × M5 drop-in T-nut |
| — (lite-40, hardware, not printed) | **Zip ties, black, 2.5 mm wide** (~100 mm): tie each O2S cable to its bowden tube inside the chamber | 4 per tool: **8** for the 2-tool build (20 in the model) | buy. The cables themselves are the O2S kits' own (~3 m, user 2026-11-14) |
| vt350 (lite-41, `cad/passes/lite41_skirts.py`, #19) | **Bottom skirts**, Voron style: 4 `panel` (white ABS: front/rear 356 mm, left/right 441 mm), 4 `grille` (orange ABS), 4 `corner` (orange ABS, L, 100 × 100 mm) | 1 set (the same for 2 or 5 tools) | custom: designed in the model, no STL yet. The side panels at 441 mm may need splitting for the bed. **Hardware:** 2 × M5×10 BHCS + 2 × M5 T-nut per panel (flange into the bottom extrusion's bottom slot): **8 + 8**; corner-to-panel joint not designed |
| vt350 (lite-42, `cad/passes/lite42_skirts_v2.py`, #19) | **Bottom skirts v2** (replaces lite-41's; one of two heights, the user picks): 4 `panel` (white ABS, hex windows: front/rear 444 mm, left/right 529 mm), 8 `mesh` (orange ABS, 2 mm, fine hex, behind the windows), 1 `badge` (orange ABS, front), 4 `corner` (orange ABS, L, 56 × 56 mm). `band` 38 mm tall; `tall` 68 mm tall with the levelling feet's studs 30 mm longer | 1 set | custom: designed in the model, no STL yet. The 444/529 mm panels need splitting for the printer bed (at the mid rib). Mesh plates glue or clip behind the windows (not designed). **Hardware:** as lite-41 (2 × M5×10 BHCS + T-nut per panel) |
| custom | Pad 7 quick-release mount, feet, Z chain anchor for the Backbone | — | custom |

## Next steps
1. Confirm what the kinematic mount kit includes (does it replace `z_bed_*`?).
2. Work out how the MadMax shuttle and the Monolith belt clamps fit together, and its endstop or sensorless homing.
3. Door: get the acrylic panel size and retainer strip length from the model's 2040 door frame. Check that a 3 mm acrylic panel suits the 60/70 °C chamber (#4).
4. Get the per-tool A4T and MadMax file list for the chosen variants.
