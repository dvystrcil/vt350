# MadMax carriage with a deeper Beacon RevH pocket (derived from MadMax / andrewmcgr)

**Print `MadMaxCarriage Beacon RevH pocket 9mm belts.stl`.** This build runs 9 mm belts (#58). The older file without
"9mm belts" in its name has andrewmcgr's stock **6 mm**-belt clip pockets, and it's kept only as the lite-24 record.

| 9 mm-belt version | |
|---|---|
| Made | 2026-11-06, by Daniel Vystrcil (with Claude Code), `cad/passes/lite25_carriage_9mm.py` |
| Change | Same as below, plus: **both belt-clip pockets replaced with upstream's 9 mm ones**, taken from [`STL/Carriage_MGN12H_9mm.stl`](https://github.com/zruncho3d/madmax/blob/6bf670de9adcc5924e2fb552978161d7a9c7b1c8/STL/Carriage_MGN12H_9mm.stl) @ `6bf670d` (GPL-3.0). The pockets are 26 mm tall instead of 20, on the same centre line, with the same depth. Swap boxes (STL frame, from the bounding-box minimum): X −1…12.5 and 41.9…55.4, height 1.5…31 from the top, full depth. They hold every 6-vs-9 mm difference and none of andrewmcgr's changes (checked by vertex sets). 18 150.9 → 16 885.0 mm³ |
| Trim (lite-62) | 2026-11-17, `cad/passes/lite62_trim_beacon_pads.py` (#114): the two pads at the bottom of the Beacon pocket's side walls are cut back 1.335 mm, so nothing on the carriage sits lower than the Beacon's coil face (the carriage underside is now 3.0 mm above the nozzle tip, the Beacon face 2.6). 16 885.0 → 16 779.8 mm³; the part is 62.17 mm tall instead of 63.5, in the same frame |
| Clips | upstream `STL/SpeedClip_4mm_Gap_9mm.stl`, unmodified (not in this folder) |
| lite-73 (#263, 2026-11-20) | **Beacon pocket ceiling 0.30 mm deeper** over the board's footprint, so the Beacon sits 0.30 higher: its coil face is **2.80** above the carried nozzle tip with the Dragon ACE Volcano + MZE + TC Undertaker (heat-sink top → tip 59.40, owner-measured). Owner, 2026-11-20: 2.80 so a hot-tighten's 0.1–0.2 still leaves ≥ 2.6. The end ledges the board bears on keep 1.55 mm (≥ 1.5); their sloped outer edges get 0.30 shorter, nothing new thin. The M3 pilot holes lose 0.30 of depth (5.36 → 5.06). 25.08 mm³ removed. Made by `cad/passes/lite73_dav.py` (written back in this file's frame, as lite-25) |
| lite-90 (#357, 2026-12-06) | **Rebuilt with real faces; the mesh is now a clean solid** (closed, manifold, no self-intersections; it had 971 open edges since lite-25). lite-25's swap is redone from lite-24 with a B-rep donor instead of STL triangles: a STEP export of upstream's `CAD/MadMax_Core_Configured_v11.f3z` (row `MGN12H-DB-9mm`, exported by the owner from Fusion; not in this repo), plus the belt-pocket corner steps, ramps and one diagonal that the export dropped, taken from `Carriage_MGN12H_9mm.stl` (every STL cross-section point in the pockets within 0.08 mm). lite-62's trim and lite-73's ceiling cut are redone. Same shape as before: 0 of 2,000 sample points differ from lite-89's, 16 754.5 mm³ (was 16 754.7). Made by `cad/passes/lite90_carriage_rebuild.py`, written back in this file's frame |
| Frame | the original `MadMaxCarriage.stl`'s frame (same print orientation) |

## 6 mm-belt version (lite-24)

**This folder is licensed GPL-3.0 (see `LICENSE` here), the licence of the part it was made from (the rest of this repo is GPL-3.0-or-later).**
It's a modified version of a GPL-3.0 part.

| | |
|---|---|
| Original | `MadMaxCarriage` from andrewmcgr's [XOL-A4T-Cartographer](https://github.com/zruncho3d/madmax/tree/main/User%20Mods/andrewmcgr/XOL-A4T-Cartographer) mod in [zruncho3d/madmax](https://github.com/zruncho3d/madmax) |
| Original licence | GPL-3.0 (the madmax repository's `LICENSE`; the mod folder has no separate licence) |
| Original files | [`STL/MadMaxCarriage.stl`](https://github.com/zruncho3d/madmax/blob/6bf670de9adcc5924e2fb552978161d7a9c7b1c8/User%20Mods/andrewmcgr/XOL-A4T-Cartographer/STL/MadMaxCarriage.stl) at commit [`6bf670d`](https://github.com/zruncho3d/madmax/commit/6bf670de9adcc5924e2fb552978161d7a9c7b1c8) |
| Modified | 2026-11-06, by Daniel Vystrcil (with Claude Code) |
| Change | **Probe pocket ceiling raised 2.145 mm** over the Beacon RevH board's footprint (+0.5 mm clearance), so the board top sits 2.145 mm higher. Nothing else changes; the two M3 pilot holes at ±15.8 mm keep 5.36 mm of depth above the new ceiling. 274.8 mm³ removed (18 425.7 → 18 150.9 mm³) |
| Why | With the board against the original ceiling, Beacon's coil face would be only **0.46 mm** above the nozzle tip. Beacon's docs give "nominally 2.6mm recessed from the nozzle in Z" ([quickstart](https://docs.beacon3d.com/quickstart/)) and "only around 3mm higher than the nozzle tip" ([Contact](https://docs.beacon3d.com/contact/)). With the change it's **2.60 mm**. Based on this printer's A4Tv2 heads (nozzle tip 1.67 mm below the carriage underside when carried); a different hotend stack changes the number. See `cad/passes/lite24_beacon.py` and issue #54 |
| How it was made | `cad/passes/lite24_beacon.py` cuts the pocket on the carriage as placed in the printer model; `cad/scripts/derive_stls.py` puts it back in the original STL's frame (registered to the original, max vertex error 0.0155 mm) |

**Mounting:** Beacon RevH **Normal** (vertical connector), connector to the **rear** (toward the X beam, away from the bowdens), on two M3 screws through its mounting slots. In this model that gives Klipper `[beacon]` `x_offset: 0`, `y_offset: 27.4` for both heads (a check, not a calibration: measure on the printer).

**Source:** the original STL linked above plus the pocket cut in `lite24_beacon.py` (a box over the board footprint from the old ceiling up by `DZ`).
