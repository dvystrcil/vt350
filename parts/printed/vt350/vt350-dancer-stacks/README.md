# Dancer stacks (lite-89)

**Our own design**, under this repo's GPL-3.0-or-later licence (see the root `LICENSE`). Cut from
`vt350-lite-89.FCStd` by `cad/scripts/derive_stls.py` (the `FLAT` rows) into `cad/derived/vt350-dancer-stacks/`. These
are copies of those files: re-run the derive and the refresh's `sync_printed` after a pass changes the stacks.

The two stacks carry the five Bowden dancers (lite-81, #312): **X −324.2** for T0–T2 (3 plates) and **X −167** for
T3–T4 (4 plates). Each stack is 3 sections tied by 2 M4 threaded rods. Every section **prints standing**, model +Z up,
in its file's orientation, with no bridge over 5 mm (`slice-check.py --max-bridge 5`; lite-89, #382).

| File | Section | Size (mm) | Volume |
|---|---|---|---|
| `Dancer stack X -324.2 section 1 of 3.stl` | foot: full width, rests on the backbone; the rods' nut pockets are coned | 80 × 46.2 × 157 | 139.1 cm³ |
| `Dancer stack X -324.2 section 2 of 3.stl` | middle: the axle grooves | 80 × 46.2 × 195 | 158.8 cm³ |
| `Dancer stack X -324.2 section 3 of 3.stl` | cap: 45° supports under it, the M5 head pocket with a cone seat, a web behind it to the bed face | 86 × 70.6 × 80 | 91.3 cm³ |
| `Dancer stack X -167 section 1 of 3.stl` | foot | 80 × 59.2 × 157 | 187.0 cm³ |
| `Dancer stack X -167 section 2 of 3.stl` | middle | 80 × 59.2 × 195 | 212.1 cm³ |
| `Dancer stack X -167 section 3 of 3.stl` | cap | 86 × 70.6 × 80 | 108.8 cm³ |

**Hardware per stack:**
- 2 × M4 threaded rod with nuts (lite-81).
- 1 × M5x16 SHCS (ISO 4762) and 1 × M5 drop-in T-nut, into the gantry 2020's bottom slot (lite-89). The head sits in the cap's pocket; a 4 mm ball-end driver reaches it from below.

**Material:** PET-GF (anything inside the chamber; owner 2026-11-20). The caps mesh at a coarser chord tolerance than the other sections (`derive_stls` picks the finest clean one,
#357): at 0.01 mm their mesh crossed itself at the support cones' blunted tips. Refinements follow the wear test
(owner, 2026-12-04).
