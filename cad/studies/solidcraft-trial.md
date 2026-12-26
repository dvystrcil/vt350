# SolidCraft against FreeCAD: a trial (2026-12-26)

**Stay on FreeCAD.** SolidCraft matched it on small, clean parts, but damaged 32 of the 262 bodies in the A4Tv2 assembly and failed
every fillet and chamfer we tried on the A4Tv2 main body. Look again around June 2027, starting with the A4Tv2 import.

This is a study: no model, script or tool here was changed, and SolidCraft isn't installed.

[SolidCraft](https://github.com/tangency-labs/solidcraft) is an open-source parametric CAD program in Rust with its own geometry
kernel, a command line, a Python client and an MCP server. Its repository dates from 2026-10-07 and it releases almost daily.
Tested: **SolidCraft CLI 0.73.0** against **FreeCAD 26.3**, on Linux.

| Kind of work | Use | Why |
| --- | --- | --- |
| The VT350, toolheads, other people's STEP files | FreeCAD | Damaged bodies, failed fillets, about 6 times the memory |
| Existing parts with a `Params` sheet | FreeCAD | The import drops every link to the sheet without a warning |
| Small new parts drawn from scratch | Either | Same shapes; SolidCraft managed a few more large fillets. It means keeping two CAD systems |

Switching would also mean porting or replacing about 230 Python files here that import FreeCAD, and Print Preflight.

## Traps

1. **An imported part can look right and break on the first edit.** The wall hook's sheet links became plain numbers (`d1` to `d16`).
   Changing the reach from 30 to 40 gave a lip 16 mm thick instead of 6, with no error.
2. **`App::Link` parts disappear.** The magnet press assembly lost all six of its linked parts. The warning only says
   "FreeCAD feature (place) is not rebuilt yet".
3. **A tapered pad arrives as a finished solid**, not as history. This one does warn.
4. **A misspelt parameter is ignored.** `taper_angle` built a straight cylinder; the name is `taper`. Use `--param-check strict`.
5. **SolidCraft reads `.FCStd` but can't write it**, and our print chain refuses a bare STEP. The solid has to be wrapped in an
   `.FCStd` first, and then gets a "no sketches" warning.

## Results

### Wall hook (`platform/freecad-workbench/example/wall-hook.FCStd`)

| Test | Result |
| --- | --- |
| Import | Same as FreeCAD: 7742.954 mm³, 14 faces. Sketches, pad and pocket stay editable |
| Reach 30 to 40, straight after import | **Wrong part**, 1280 mm³ too much, no error |
| The same after linking 9 parameters to 15 dimensions again by hand | No difference from FreeCAD |
| SolidCraft, STEP, wrapped in `.FCStd`, print chain | Passes at 30 and 40. `--expect` fails, only on the extra "no sketches" warning |

### Magnet press ([3d-models](https://github.com/dvystrcil/3d-models), `models/magnet-press`)

- **Shapes:** press 25757.300, plug 342.023 and anvil 17187.025 mm³, all with no difference from FreeCAD.
- **History:** press and plug stay editable. The anvil doesn't (trap 3), though SolidCraft builds that taper correctly itself.
- **Fillets and chamfers:** every edge, at 0.3 and 1.0 mm, 264 tries:

| Same result in both | SolidCraft only | FreeCAD only | Neither (seams and similar) |
| --- | --- | --- | --- |
| 204 | 6 | 0 | 54 |

### A4Tv2 ([DW-Tas/A4Tv2](https://github.com/DW-Tas/A4Tv2) at `25490aea`)

| Test | FreeCAD | SolidCraft |
| --- | --- | --- |
| Main body STEP (2.1 MB, 13 solids) | 1.0 s | 12.2 s, 756 MB |
| Full assembly STEP (112 MB) | 96 s, about 0.9 GB | 165 s, 6.1 GB, 482 warnings |
| Bodies in the assembly | 262, all valid | 262, **32 of them open, with a face missing** |
| Two box cuts, a hole and a joined block on the main body | Valid | Valid, volumes within 0.01 % |
| 0.3 mm fillets and chamfers on the main body, 16 tries | 6 worked | **0 worked** |
| Mesh of the main body | Not watertight | Not watertight |

- **The 32 open bodies** are 16 main-body variants, twice each: Chube compact, Dragon standard, Revo Voron and Bambu Lab.
- **Our variant** (`main-body_dragon-rapido-UHF_o2_xol`) came in closed, but flagged "needs repair before it can be modelled".
- **The 230 closed bodies:** 215 match FreeCAD (volume within 0.1 %, centre within 0.01 mm). 15 differ, among them screws by about 2.4 %.
  We didn't find out which program is right.
- **Export:** SolidCraft's STEP of the main body file reads back into FreeCAD as 13 solids, with a valid main body.
- **The source is imperfect too:** FreeCAD's deeper check finds self-intersections in the main body. FreeCAD copes with it better.

## How far to trust this

- **Times are rough.** Jobs overlapped. FreeCAD read the bare shapes, without names or a tree, which is less work than SolidCraft's import.
- **Don't compare the edit times.** SolidCraft took 6 to 11 s for each cut or join, including opening the file, with four running at once.
  FreeCAD's 0.5 to 0.7 s is the operation alone.
- **The A4Tv2 fillet sample is small.** In 2 of the 6 that only FreeCAD managed, the picked point touched two bodies and SolidCraft asked
  which one. That leaves 4 real failures; the other 10 tries failed in both.
- **Not tested:** drawing by hand, agents over MCP, the VT350 model, SolidCraft's repair tools, slicing.

## Repeat it

The trial's files and scripts were deleted. These are the commands it used. Work in an empty folder, on copies.

1. Download the CLI and `SHA256SUMS.txt` from the [releases](https://github.com/tangency-labs/solidcraft/releases). Check the sum.
2. Keep its settings in the folder: `export XDG_CONFIG_HOME=$PWD/xdg XDG_CACHE_HOME=$PWD/xdgc XDG_DATA_HOME=$PWD/xdgd`
   (`gh` loses its login in that shell).
3. Get `CAD/A4Tv2_assembly.zip` and `CAD/main_bodies/hex-main-body_DAV_o2_xol.step` from the A4Tv2 commit above.
4. Write `import.json`. The same command imports STEP and `.FCStd`:

   ```json
   {"commands":[{"command":"file.insert_step","params":{"path":"/full/path/asm.step"}}]}
   ```

5. Import it. Allow 10 minutes and 14 GB:
   `solidcraft-cli run import.json --results --json-out result.json --save asm.sc`
6. Measure it: `solidcraft-cli eval asm.sc --json-out eval.json --quiet`
7. Count the bodies with `"closed": false` in `eval.json`. **32 was the result to beat.**
8. If that is 0, import the main body file the same way, saved as `body.sc`. Then try a fillet. Replace `[0,0,0]` with a point
   on the edge you want:

   ```json
   {"commands":[{"command":"component.activate","params":{"component":"hex-main-body_DAV_o2_xol"}},
                {"command":"solid.fillet","params":{"edges":[[0,0,0]],"radius":0.3}}]}
   ```

   `solidcraft-cli eval fillet.json --in body.sc`
9. In FreeCAD, read the same file with `Part.Shape().read(...)` and compare `Volume`, `isValid()` and `makeFillet(0.3, [edge])`.

If both pass, import `wall-hook.FCStd` and see whether `REACH` is still a parameter.
