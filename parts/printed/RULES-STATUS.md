# Which of our parts meet the print rules

The list for bringing the parts we designed before the rules up to them ([#364](https://github.com/dvystrcil/vt350/issues/364)).
The rules: [`PRINT-RULES.md`](https://github.com/dvystrcil/fc-print-preflight/blob/main/PRINT-RULES.md) and [the VT350's own](README.md#design-rules-for-the-parts-we-design).
Upstream parts (Voron, MadMax, A4Tv2, LDO...) aren't here: they stay as their authors made them.

**Where the columns come from** (2026-12-22). Nothing here was measured on a new print.

- **Print direction:** *settled* = written in the part's pass or in `cad/scripts/derive_stls.py`. *Guessed* = nobody
  wrote it down; the bore audit assumed the largest flat face goes on the bed.
- **Points:** bores that bridge and have no point, from the audit of lite-89 (`cad/data/logs/teardrop_audit.log`,
  2026-12-05). It can't see a point that is too steep.
- **Bed chamfer:** whether the part's script makes one. "Made" doesn't prove that every edge got it: `printchamfer.py`
  skips an edge beside a narrow face.
- **Load, walls, fits:** no part has its loads or fits written down in one place, and no part's walls have been checked
  against the line width. So these are open for **every** row and have no column.

| Part | Newest pass | Print direction | Bridging bores without a point | Bed chamfer |
|---|---|---|---|---|
| Dock pair hanger, slots 3+4 | lite-92 | settled (+Y up) | 0 | made (lite-86's cast) |
| Dock plates, slots 3 and 4 | lite-92 | settled (outer face down) | 0 | made |
| One-piece docks, slots 1, 2, 5 | lite-92 | settled (outer face down) | 0 | made |
| Dock bar end brackets, left and right | lite-88 | settled (on the upright's face) | 0 | made |
| Dancer stacks, 2 × 3 sections | lite-89 | settled (standing) | 0 | **not in its script** |
| Dancer sheaves T0–T4, half 1 | lite-81 | settled (outer face down) | **3 each** | made |
| Dancer sheaves T0–T4, half 2 | lite-81 | settled (outer face down) | 0 | made |
| Dancer leg guides and guide bridges | lite-81 | guessed | 0 | **not in its script** (lite-81 chamfers only the sheaves) |
| Bowden arms T0–T4 and hinge brackets | lite-81 | guessed | **4 each on T0 and T2**; T1 and T3 read 0, a known false reading | **not in its script** |
| Bundle split clips T0–T4 | lite-81 | guessed | 0 | **not in its script** |
| Roof exit clamp bases, slots 1–5 | lite-70 | settled (flange down, +Z up) | **2 each** | made |
| Roof exit clamp caps, slots 1–5 | lite-70 | settled (on the split face) | 0 | made |
| E-box grille panels 1, 2, 3 | lite-60 | guessed | **3, 2, 2** | **not in its script** |
| E-box grille meshes and badge | lite-60 | guessed | 0 | **not in its script** |
| Nozzle offset probe bracket | lite-78 | settled (+Z up, one flat face) | unknown: the audit assumed +Y up | made |
| Nitehawk Hexa holder | lite-83 | settled (its flat face) | 0 | made |
| Beacon cord holders on the carriage | lite-91 | settled | after the audit | made |
| Beacon cord clip block | lite-91 | settled (+Z up) | after the audit | made |

**Being redesigned, so not on the list:** the bowden arms ([#430](https://github.com/dvystrcil/vt350/pull/430),
[#440](https://github.com/dvystrcil/vt350/pull/440)).

**The docks and the hanger** are rebuilt in lite-92 with their walls and fits written down
([the review](../../cad/studies/dock-as-printed-review.md)). Their committed STLs are still the old ones, until a dock has been printed and has held a head.
They go through the rules in those PRs, not here.

## How a part gets brought up to the rules

One part per PR, so each can be judged and undone by itself.

1. Write down its loads, print direction and fits first. Ask the owner where they aren't known.
2. Run `platform/freecad/printcheck.sh` on the part as it is, and keep the output.
3. Fix what fails. Leave everything else alone.
4. Give a reason for every changed face, with a before/after picture and an fc-viewer compare link.
5. Don't change a fit or a mating face without the owner's yes. Something may already be printed to it.
6. Send its FreeCAD project through [the print chain](../../platform/chain/README.md). Commit the STL and its receipt
   (`<part>.receipt.json`, beside the STL), and take the part off `rules-known.json`. CI checks both.
7. Compare the two outputs, slice it, and update its row.
