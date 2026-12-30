# The print chain: a FreeCAD project in, a checked part out

You draw a part in FreeCAD. The chain gets it ready to print, checks it against the [print rules](https://github.com/dvystrcil/fc-print-preflight/blob/main/PRINT-RULES.md),
and writes the STL. It works for any part and any FDM printer, on your own computer, and needs no AI.

```mermaid
flowchart LR
  A[FreeCAD project<br/>sketches] --> B[rebuild] --> C[About Your Part<br/>direction, loads, fits] --> D[add teardrops<br/>and chamfers] --> E[check] --> F[STL, STEP<br/>and a receipt]
```

**Rather click than type?** [Print Preflight](https://github.com/dvystrcil/fc-print-preflight#readme), a FreeCAD workbench, has buttons for About Your Part, the layers, the check and the export.

The code is in [fc-print-preflight](https://github.com/dvystrcil/fc-print-preflight). Clone it beside this repository: `git clone https://github.com/dvystrcil/fc-print-preflight`. Somewhere else works too: name
the folder in `PRINT_PREFLIGHT`. `platform/chain/preflight-release.json` says which release this repository expects. `platform/chain/partchain.sh` starts it with
this repository's settings: the VT350's printer, unless you say otherwise.

## Try it on the example

You need FreeCAD 26.3 as an AppImage, bash and Python 3.

1. The chain looks for your FreeCAD, and says which one it took. If it finds none, or the wrong one:
   `export FREECAD_APPIMAGE=/path/to/FreeCAD.AppImage`
2. Run the example, and compare it with the result beside it:

   ```bash
   platform/chain/partchain.sh ../fc-print-preflight/example/wall-hook.FCStd --out /tmp/wall-hook --expect ../fc-print-preflight/example/wall-hook.receipt.json
   ```

3. Look for two lines: `same part as the expected receipt` and `partchain: OK`.

## Your own part

1. **Draw it.** Use one Body per printed part. Constrain every sketch fully. Draw round bores as plain circles.
2. **Leave out the print preparation.** No teardrops and no print chamfers: the chain adds them, in your printer's sizes. To have
   them in the project as well, use the workbench's [Add Printing Treatments](https://github.com/dvystrcil/fc-print-preflight#readme): the chain then gives the same files.
   Do draw the shape itself in the project, with its fillets and build-ups. The chain can't know about those.
3. **Give it your printer's numbers.** `python3 ../fc-print-preflight/print_preflight/printer.py my-printer.json` makes the file
   (`--help` shows the numbers it takes). Pass it with `--profile`.
4. **Make the About Your Part file:** `partchain.sh --init my-part.FCStd` writes `my-part.print.json`. Fill it in. It says how your
   part will be printed and used, and the chain checks the part against it.
   `up` is the direction that points up while it prints, in the project's own axes.
5. **Run it:** `partchain.sh my-part.FCStd`. Everything goes to `my-part-print/`. Your project is never changed.
6. **Fix what it reports, in the sketches**, and run it again until the last line is `partchain: OK`.

Two or more bodies in one project? Each gets its own file: `--init my-part.FCStd --body LABEL`.

## What it finds

| It says | What it means |
|---|---|
| `rebuild` | A feature has an error. Open the project and repair it there |
| `note` | The About Your Part file is incomplete, or a load pulls the layers apart and nothing says why that holds |
| `bed`, `bore`, `wall` | A first-layer edge, a bore's point, or a wall breaks a rule. The place is in the project's own axes |
| `air` | A piece starts in mid-air. Build the part up to it. If it has a break-off support, say so under `exceptions` |
| `wall` as a warning | The wall isn't a whole number of printed lines, so a thin strip of filler goes in. It names the widths that are |
| `layer` | (A warning) A flat face lies between two layers, so it prints higher or lower than drawn |
| `air` as a warning | A strand of wall longer than the profile's `air.max_strand` has nothing under it. Build the part up to it |
| `size` | (A warning) The part doesn't fit on your bed, straight or turned |
| `source` | Its curves are flat facets, or (a warning) it has no sketches, or a sketch isn't fully constrained |

A **warning** doesn't stop the part. Look at each one.

## The receipt

`<part>.receipt.json` says what went in, what came out, and every finding. With `--expect`, a second person can check that
they got the same part. It compares the size, volume, area and findings, not the file's checksum: another FreeCAD version may cut
the same surface into other triangles.

In this repo, every new or changed part of ours needs a passing receipt beside its STL.
[`print-rules.py`](../parts/print-rules.py) checks that in CI and in the refresh chain.

## I only have an STL or a STEP

The chain has one way in, a FreeCAD project, so the model has to become one first. **Today that means drawing it again**, with
the STL or STEP open beside it to measure from. [`stl2solid.sh`](../freecad/stl2solid.sh) turns an STL into a solid inside a FreeCAD
file, which is good to measure on. But its curves stay flat facets, so the chain refuses it: no helper could see its bores.

## What it can't tell you

- Whether your loads and fits are true, or whether one is missing.
- Whether the part holds. See rule 1 for when to run FEM.
- How it slices. Slice it, and look at the preview.
