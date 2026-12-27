# Scripts at your command: what to run, when, and how

The everyday commands for this build. Who can run each one, and what
needs a person. Per-script history (which lite-N each pass made, and what it found) is in
[`cad/README.md`](../cad/README.md). This page is the "what do I type" view.

```bash
APP=/home/dan/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage     # FreeCAD 26.3; used below
NV="env __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia"
cd ~/Code/vt350
```

## When to run what

```mermaid
flowchart TD
    A[About to change a model] --> B["cad/backup-models.sh --verify"]
    B --> C["lite-N pass (GUI script, saves a NEW file)"]
    C --> D["refresh.py N<br/>part index → derive → parts/printed → check → sweep → print area"]
    D --> E{refresh: OK?}
    E -- no --> F[fix the named step, then<br/>refresh.py N --from STEP]
    F --> E
    E -- yes --> G["git diff --stat, commit, PR"]
    G --> H["cad/backup-models.sh --verify"]
    D -.-> R["want a picture?<br/>export_pose.py → gpu-batch-submit.py"]
```

| Situation | Run | Time |
|---|---|---|
| Before any model edit, and after saving a new lite-N | `cad/backup-models.sh --verify` | minutes (restic) |
| **After every new lite-N or remix change** | `python3 cad/scripts/refresh.py N` | ~18 min |
| To update the dimensions page (outside size, print area and volume) by hand. The refresh's `dimensions` step already runs it, `--local` and in `--collect` (#323) | `python3 cad/studies/printer_dimensions.py N` ("printer-dimensions: OK"; writes `notes/reference/printer-dimensions.html` and `cad/data/printer_dimensions.json`; with no full render of lite-N yet, it uses the newest earlier one and says so) | seconds |
| To update the Z travel page (print height, Klipper position_max, mechanical top) by hand. The refresh's `z_travel` step already runs it (#323) | `python3 cad/studies/z_travel.py` ("z-travel: OK"; reads `cad/data/logs/z_sweep.log`, writes `notes/reference/z-travel.html` and `cad/data/z_travel.json`) | seconds |
| To update the toolhead reach page (each head's reach and dock, the print area) by hand. The refresh's `reach` step already runs it (#323) | `python3 cad/studies/toolhead_reach.py` ("toolhead-reach: OK"; reads `cad/data/logs/sweep_toolhead.log` and `cad/data/print-area.svg`, writes `notes/reference/toolhead-reach.html` and `cad/data/toolhead_reach.json`) | seconds |
| Only the reach changed (sweep re-run by hand) | `python3 cad/scripts/refresh.py N --from print_area` | seconds |
| Changed a file in `parts/printed/` or `manifest.csv` | `python3 platform/parts/check-printed.py` (add `--write-index` to rebuild the README table) | seconds |
| Will a part print without supports? (before any PETG test-fit) | `python3 platform/parts/slice-check.py <stl…>`: report + red-support preview; see `parts/slice/README.md` | ~1 s/part, up to ~1 min for big ones |
| Changed a printed part's STL, its qty or material, or `parts/slice/sets.json` (#217) | `python3 platform/parts/orca_projects.py parts/slice/sets.json`: regenerates the stale OrcaSlicer projects in `parts/slice/projects/` (one 3MF per work unit, a plate per material, MMU filament slots, Neptune presets selected); `--check` (CI, no Orca) names the stale ones; `--all` redoes all; see `parts/slice/README.md` | a few s per project |
| Tuned a preset in Orca and synced it to the preset store (#376) | `python3 platform/parts/import_presets.py --store <store> --sets parts/slice/orca/orca.json --sets parts/slice/sets.json` (`<store>`: your preset store's git URL or path; `--ref` for a branch or commit other than `main`): copies the five presets the sets files name into `parts/slice/orca/`, blanks the print-host fields (address, API key, passwords), rewrites only the ones that changed, "import-presets: OK 5 presets". Then regenerate the projects (row above) and open a PR. Its tests run in CI (`printed-parts`) | seconds |
| Changed `parts/printed/manifest.csv` or `bom/bom.csv`, or added an assembly page | `python3 platform/docs/step_parts.py`: rewrites each `docs/assembly/stage-N-*.md` page's Print and Buy tables; CI runs `--check` | instant |
| What has the build cost, and what's left to buy? (or after editing `bom/bom.csv`) | `python3 bom/totals.py [--heads N]`: spent / still to spend / grand total per currency for N toolheads (default 2; `per head` rows list one head's parts and are multiplied by N), unpriced and `decide` (undecided, not counted) rows listed; `--check` only validates the CSV (rules in the script's docstring) | instant |
| What do I buy first, if not everything at once? (or after editing `bom/bom.csv` / `bom/rounds.json`) | `python3 bom/totals.py --rounds --write-page [--heads N]`: rewrites `bom/buying-rounds.md`, the still-to-buy rows split into buying rounds in build order (`bom/rounds.json` puts each stage #7–#15 in one round), with each round's priced cost, unpriced count and the `decide` rows to settle first; `--rounds` alone prints it, `--check-page` fails if the page is stale (CI) | instant |
| Changed a pin or a heater in `cad/klipper/printer.cfg` (or a file it includes) | Nothing to regenerate: the virtual printer takes the config's own pins. `python3 platform/virtualprinter/prepare.py --check --source . --config cad/klipper/printer.cfg --sensors <Kalico's temperature_sensors.cfg>` ("virtual-printer: check OK"; CI runs it) says whether it still simulates every heater | instant |
| A CAD log changed the axis limits (a refresh's sweep or z_sweep) | `python3 cad/klipper/limits.py --cfg > cad/klipper/cad_values.cfg`, `python3 cad/klipper/limits.py --gcode > cad/klipper/envelope.gcode`, then `python3 cad/klipper/limits.py --check` ("limits: OK") | instant |
| Click through the Kalico macros in Fluidd, before the hardware exists (#224) | `bash cad/klipper/virtual-printer.sh start` ("virtual-printer: ready", Fluidd at http://127.0.0.1:8080/), `... smoke` ("bench: OK"; CI runs it), `... stop` ("virtual-printer: stopped"); below | ~20 s cached, ~2 min first build; smoke ~3 min |
| Repin the virtual printer's build (new Debian snapshot, apt versions, Moonraker's packages, hashes, `cad/tools.md`); CI does it monthly and on Renovate's PRs (#224) | `bash cad/klipper/repin.sh monthly` ("repin: monthly OK"); one step: `snapshot`, `moonraker`, `pip-lock`, `vmcu-tree`, `tools-page <ref>`, `build`; see `cad/klipper/README.md`, "Keeping pins current" | minutes (two image builds) |
| Checking pinned upstream STLs haven't drifted | `python3 platform/parts/check-printed.py --upstream` (network; CI doesn't run it) | ~1 min |
| See what refresh *would* do, writing nothing | `python3 cad/scripts/refresh.py N --dry-run` | seconds |
| `--local`: rerun a step even though its inputs are unchanged (#324) | `python3 cad/scripts/refresh.py N --local --fresh` (every step) or `--fresh STEP [STEP ...]` (those and everything after them); without it, `sweep`, `z_sweep`, `print_area` and `test_print_area` are reused when their code, config and the model's part boxes match their last successful run (`cad/data/logs/refresh_inputs.json`); `--dry-run` lists each step as run / reused / forced / always | seconds to decide |
| Full colour renders of the whole printer, here on the laptop | `cad/render/render_full.sh [N] [samples]` (below) | ~6 min; prints the image paths |
| Where is part X? What sits below/above Z? (no FreeCAD) | `jq` on `~/Documents/VT350/<model>.parts.json` (below; `part_index.py --check` first) | instant |
| A GLB of part of the printer for the 3D viewer (licence-checked) | `cad/viewer/export_glb.sh [N] [selection.json]` (below) | a few minutes; prints the GLB path, `glb-export: OK` |
| Show a quick edit or how parts mount, as one STEP | `platform/freecad/step_export.py` (a named set from `cad/data/step-sets.json` as a coloured STEP with its assembly tree; below) | ~2 min; open it in any STEP viewer or slicer |
| Turn an STL (a download, an old print file) into a solid you can measure, cut or send as STEP | `platform/freecad/stl2solid.sh part.stl [--push NAME]` (checked FCStd + STEP; below) | ~5 s for a few thousand triangles |
| A render of a sweep pose (clash in red) | `export_pose.py`, then `gpu-batch-submit.py` (below) | ~5 min, result posted to the issue |
| A new model change (lite-N) | a GUI pass script: Claude writes it, you click **Wait**; at the end a box says SAVED or NOT SAVED (#280; `PASS_GUI_NOTICE=report` for unattended runs) | 5–40 min |

## The everyday commands

### `cad/scripts/refresh.py`: after a model change

```bash
python3 cad/scripts/refresh.py 26                # all 7 steps
python3 cad/scripts/refresh.py 26 --from sweep   # start part-way
python3 cad/scripts/refresh.py 26 --dry-run      # plan + which parts/printed copies would change
```

- **What it runs, in order:** `part_index` (the model's box index and its companions', below; skipped if fresh) → `derive_stls` → `sync_printed` → `check_printed` → `print_rules` (every new or changed part of ours has a passing receipt from [the print chain](../platform/chain/README.md), #450) → `orca_projects` (regenerates the print projects whose STLs changed, #217) → `sweep` → `print_area` → `test_print_area` → `frame_fem` (the frame FEM on the model's part index, ~15 s, #322; needs ccx, below; `--no-fem` leaves it out). On the lane, `frame_fem` runs here in `--collect`, after the chain's part index is adopted. Like the other links it's reused when its inputs (the index's labels and boxes, its code, sections, masses, panels and printer.cfg) are unchanged.
- **When a step fails:** it stops and prints `refresh: FAILED: step X …`, naming the log to read. A missing completion line also counts as a failure.
- **On success:** it prints `refresh: OK` and a summary: STLs re-copied, reach vs the committed sweep, print area, and the frame FEM's Y-rail movement and first frequency vs the committed `frame_fem.json`. The summary is also saved to `cad/data/logs/refresh.log`.
- **On the batch lane (the default):** the chain runs the Z sweep first (~8 min), and its `z-guard` stops the chain when
  print height moved more than 5 mm from the committed `z_sweep.log`, before the 2 h toolhead sweep (#291). If the
  change is meant, add `--z-change-ok`. A step whose inputs match an earlier chain's succeeded step is reused (copied
  in seconds), so a resubmit only reruns what changed; `--fresh` reruns everything.
- **What it never does:** save a model or commit. Afterwards, `git diff --stat` shows what changed, and you commit it.
- **Who can run it:** you, opencode, or a CI runner with the models mounted. It needs no judgement until the summary.
- **What it can't do:**
  - create a manifest row for a brand-new printed part (add the row first);
  - add a `derive_stls.py` JOBS row for a newly remixed part.

### `cad/backup-models.sh`: the models aren't in git

```bash
cad/backup-models.sh            # back up ~/Documents/VT350 models (restic)
cad/backup-models.sh --verify   # back up, then restore the newest model and compare checksums
```

Run it before and after any model-writing pass. The target and password are in `~/.config/vt350/backup.env`, which
exists only on this machine. The password is escrowed in Infisical.

### `platform/parts/check-printed.py`: the printed-parts reference

```bash
python3 platform/parts/check-printed.py                  # what CI runs; must end "check-printed: OK"
python3 platform/parts/check-printed.py --write-index    # rewrite the generated table in parts/printed/README.md
python3 platform/parts/check-printed.py --upstream       # also re-download every upstream part at its pinned commit
```

It fails on:
- a missing file or a wrong sha256;
- a part that isn't in the manifest, or a BOM "print" row with no part;
- a remix copy that differs from `cad/derived/`. `refresh.py` fixes that one for you.

### `platform/docs/step_parts.py`: the parts for each assembly step (#40)

```bash
python3 platform/docs/step_parts.py            # rewrite the Print/Buy tables in docs/assembly/stage-N-*.md
python3 platform/docs/step_parts.py --check    # what CI runs; must end "step-parts: OK"
```

Each assembly page `docs/assembly/stage-N-<name>.md` lists the parts for stage N between
`<!-- step-parts:begin -->` and `<!-- step-parts:end -->`: what to **print** (from `parts/printed/manifest.csv`, linking
the committed file or the upstream one) and what to **buy** (from `bom/bom.csv`; a `per head` row's qty is for one
head). Don't edit the tables: fix the CSV and re-run. The two files spell the stage differently and both are accepted:
the manifest writes `12`, the BOM writes `#12`. A new page gets its tables once it has the two marker lines.

`--check` fails on a stale table, or on a page whose stage has parts but which has no markers. Stages with parts and
no page yet are only warnings.

### `platform/library/check_library.py`: the parts library (#268)

`cad/library/<category>/<part>/<variant>/` keeps each part's CAD with a `source.json` (source, licence, sha256 as
downloaded); [`cad/library/README.md`](../cad/library/README.md) explains the layout. After adding or changing an entry:

```bash
python3 platform/library/check_library.py --library cad/library --reuse REUSE.toml --projects cad/credits.json --manifest parts/printed/manifest.csv
# last line "library-check: OK"; each problem is a "library-check: FAIL ..." line
```

- A committed file also needs its `REUSE.toml` annotation (the check fails when the label differs from
  `source.json`), and a `credit` names its project in `cad/credits.json`; then regenerate `CREDITS.md` (below).
- `sha256sum FILE` gives the value for `source.json`. Never edit a committed file: the sha256 is of the download.

### `platform/webarchive/crawl.py`: offline copies of vendor sites (Beacon, Mellow)

Some sites we need refuse automated fetches. This crawls each site in `cad/data/web-sources.json` with a real
headless Chrome (browsertrix-crawler in docker) and keeps an offline copy outside git:

```bash
python3 platform/webarchive/crawl.py cad/data/web-sources.json --out ~/Documents/VT350/web             # every site
python3 platform/webarchive/crawl.py cad/data/web-sources.json --out ~/Documents/VT350/web --only beacon-docs
```

- `~/Documents/VT350/web/collections/<name>/text/*.md`: the text of each page, for reading or `grep`; `INDEX.md` lists them.
- `.../text/images/<page>/`: the images each page loaded (drawings, photos), listed largest first at the end of that
  page's `.md`. Vendors often put the key facts (dimensions, mounting) only in images.
- `~/Documents/VT350/web/collections/<name>/<name>.wacz`: the whole site, to browse offline in https://replayweb.page.
- Never commit the copies: they are other people's copyright (Beacon's docs are CC BY-NC-ND 4.0; the shop has no
  licence, so all rights reserved). Put facts in our notes in our own words, with a link. `--out` inside a git
  checkout is refused.
- A re-run replaces that site's copy. To keep another site, add a row to `cad/data/web-sources.json` (`scope`:
  `host` for a whole site, `prefix` for one section, `page` with a `urls` list for just those pages; `exclude`
  regexes for cart or login pages).

### Sweep and print area (run by refresh; you can also run them alone)

```bash
python3 cad/studies/sweep_toolhead.py           # ~11 min, 10 headless workers; VT350_MODEL=<.FCStd> to pick the model
python3 cad/motion/rig.py --check               # rig.json vs the CAD logs and toolchanger.cfg; "rig: OK" (vt350#135)
python3 platform/freecad/timeline.py --timeline cad/klipper/toolchange_timeline.jsonl --rig cad/motion/rig.json --moves   # frames, one per move
python3 cad/motion/play.py                       # FreeCAD GUI player: watch the tool-change timeline on lite-30 (play/pause/step/speed/stop)
python3 cad/motion/play.py --autotest out.json   # the same under xvfb: plays every frame, stops, checks every Placement is back; "play autotest: OK"
python3 cad/motion/render_frames.py prepare      # Blender frames of the timeline: ONE grouped mesh export + frames.json; then submit (batch lane), encode (MP4)
python3 cad/studies/print_area.py               # redraw cad/data/print-area.svg from the sweep log
python3 cad/studies/test_print_area.py          # CI fails if the drawing is stale: re-run print_area after EVERY sweep
```

### `cad/studies/frame_fem.py`: the frame FEM (#322)

```bash
python3 cad/studies/frame_fem.py 81     # ~16 s; Y-rail deflection per load case, joint style and panel set, first frequencies
tail -1 cad/data/logs/frame_fem.log      # "frame_fem: OK"; numbers in cad/data/frame_fem.json, page notes/reference/frame-fem.html
```

- Plain python plus CalculiX `ccx` (`CCX=`, default `~/.cache/vt350-ccx/bin/ccx.sh`). The FreeCAD AppImage bundles
  ccx 2.23; get it out once (through `heavy-run.sh`, which the hook enforces for the AppImage):
  ```bash
  mkdir -p ~/.cache/vt350-ccx/{bin,lib} && cd ~/.cache/vt350-ccx
  ~/.claude/scripts/heavy-run.sh $APP --appimage-extract 'usr/bin/ccx' 'usr/lib/libarpack*' 'usr/lib/liblapack*' \
      'usr/lib/libopenblas*' 'usr/lib/libgfortran*' 'usr/lib/libquadmath*' 'usr/lib/libgomp*' 'usr/lib/libgcc_s*'
  cp squashfs-root/usr/bin/ccx bin/ && cp -L squashfs-root/usr/lib/lib* lib/ && rm -rf squashfs-root
  ln -sf libopenblasp-r0.3.34.so lib/libblas.so.3
  printf '#!/bin/sh\nD=$(dirname "$(readlink -f "$0")")\nLD_LIBRARY_PATH="$D/../lib" exec "$D/ccx" "$@"\n' > bin/ccx.sh && chmod +x bin/ccx.sh
  CCX=~/.cache/vt350-ccx/bin/ccx.sh python3 -m pytest -q platform/fem/test_frame.py   # 24 passed, solver tests included
  ```
- The panel sets to compare (materials, screw pitch, the bays each panel is screwed to) are in
  `cad/data/frame_fem_panels.json`; add a line under `configs` to try another.
- The masses are in `cad/data/frame_fem_masses.json`: published figures and estimates, each with its source. Weigh a
  part and change its line; the results are linear in each mass, so the page's µm/N figures scale without a rerun.
- `cad/studies/frame_fem_volumes_fc.py` (FreeCAD, headless) writes `<model>.volumes.json`: each part's CAD volume and
  centroid, the source of the masses marked "CAD solid volume".

### `cad/studies/dock_half_holder_concept/onepiece_fem_fc.py`: the single dock's FEM (#330)

```bash
VT350_REPO=$PWD DWG_OUT=/tmp/dockfem $APP freecadcmd $PWD/cad/studies/dock_half_holder_concept/onepiece_fem_fc.py
cat /tmp/dockfem/fem/onepiece_fem.log     # "onepiece_fem: OK"; each part's stiffness per load case; numbers in onepiece_fem.json
```

- Solid FEM (gmsh + CalculiX, both inside the AppImage) of the one-piece single dock against the screwed one (lite-85's
  bracket fused to the keyslot plate). ~5 min at the default 1.5 mm mesh; `FEM_CLMAX=2.0` is ~2 min and good for
  ranking variants of one part, not for comparing the two (see LESSONS.md, "Meshing a printed part for a solid FEM").
- What-ifs without editing the part: `ONEPIECE_PARAMS='{"WEB_TOP": 90}'` overrides a constant of `onepiece_fc.py`;
  `FEM_CUTS='[[u0,u1,y0,y1,z0,z1]]'` takes boxes out (u from the outer face, y' back from the front face, z' up from the
  plate's foot). `FEM_ADDS` fuses boxes on the same way, clipped to the part's outlines (a 7th value of 1 skips the
  side outline, for material behind the bar). `FEM_VARIANTS=onepiece` runs one part only.
- `<out>/fem/<part>.energy.json`: every element's centroid, volume and strain energy per load case, for the energy maps.

### `cad/scripts/derive_stls.py`: printable STLs of remixed parts

```bash
$APP freecadcmd $PWD/cad/scripts/derive_stls.py                      # all JOBS, ~6 min (opens lite-22/23/24)
VT350_ONLY=MadMaxCarriage $APP freecadcmd $PWD/cad/scripts/derive_stls.py   # one job
```

Each remixed part is moved into its upstream part's print orientation. Its JOBS table pins which model each remix
comes from.

### `cad/viewer/export_glb.sh`: a GLB for the 3D viewer (#220)

```bash
cad/viewer/export_glb.sh                          # lite-62, cad/viewer/toolhead.json (the Left head on the gantry carriage)
cad/viewer/export_glb.sh 62 cad/viewer/toolhead.json -- --decimate 0.5   # a smaller file
```

- **What happens:** FreeCAD runs under `xvfb-run` (no window) and exports only the parts the selection file names,
  coloured as in the renders. Then every exported part is checked against `cad/viewer/licences.json`. An unknown or
  non-shareable licence stops the run before any GLB exists. Then Blender writes the GLB.
- **Output:** `~/Documents/VT350/renders/<model>-viewer-<UTC>/` with `export/`, `licences.log` (one line per part:
  its licence and where that was read) and the `.glb`. The last lines are `licence-check: OK`, the GLB's size and
  triangle count, and `glb-export: OK`. Never saves a model.
- **A new part in a selection?** Add its licence rule to `licences.json` first, with where you read it.
- **The page:** `cad/viewer/index.html` loads `toolhead.gltf.json` from beside it (export with `-- --decimate 0.5 --json 1`;
  an artifact holds at most 15 MB per file and won't serve `.glb`). It rebuilds the GLB in memory, because the artifact
  sandbox blocks three.js fetching the embedded `data:` buffer.
- **The AC2 comparison render:** `python3 platform/viewer/frame_view.py <export>` adds a camera framed on the export to
  its `scene.json`; then `blender -b -P platform/render/render.py -- <export> <out> 128` renders just that view. The page's
  `RENDER_CAM` is that camera (printed by `frame_view.py`); the page shows the render beside the live model.

### `cad/viewer/fcv.sh`: show a change in fc-viewer for approval (#383)

```bash
cad/viewer/fcv.sh end-brackets 87 -m "lite-87: before"      # a subject from a lite-N
cad/viewer/fcv.sh end-brackets ~/Documents/VT350/preview/vt350-lite-88-preview.FCStd -m "lite-88 preview"
python3 platform/fcviewer/fcvpush.py end-brackets --link 1..2 --side   # a compare link, side by side
cad/viewer/fcv.sh toolbar 88 -m "lite-88"                     # an assembly (toolbar, arms-dancers, ebox): no FreeCAD
cad/passes/after-save ~/Documents/VT350/vt350-lite-88.FCStd   # what a saved pass pushes: printer + the assemblies + links
cad/viewer/fcv.sh printer 88 --whole -m "lite-88"            # the whole printer + e-box + EMU, one bundle
```

- **What it is:** fc-viewer keeps one name per **subject** (`end-brackets`, later `docks`, `toolbar`, the e-box...) and
  every push as that name's next revision. Its compare (overlay or side by side) marks each part changed, moved,
  added, removed or the same, so the previous pass's revision is the "before".
- **What happens:** FreeCAD (GUI under `xvfb-run`, through the heavy-job queue) cuts out the parts
  `cad/viewer/fcv/<subject>.json` names, plus every part within its `near` mm, cut to its `clip` box, into a small
  FCStd with the model's colours and group tree. Then it's pushed, and the links are printed. Never saves a model.
- **Output:** `~/Documents/VT350/fcv/<subject>-<model>.FCStd` and `.log`; the last line is `fcvpush: compare rA -> rB: <link>`.
- **Server:** https://fc-viewer.sirddail.net, unless `FC_VIEWER_URL` (or the values file's `fc_viewer_url`) names another. It's LAN only: the links work at home, not
  from GitHub, so a PR keeps its render table and adds the compare link under it.
- **An assembly:** `cad/viewer/fcv.sh toolbar 88 -m "lite-88"`, also `arms-dancers` and `ebox`. A subject with a
  `"subset"` list is copied out of the model with **no FreeCAD** (`platform/fcviewer/fcv_subset.py`, a few seconds,
  ~200 MB): the groups whose labels start with its `include` prefixes, the containers above them (so the placements
  hold) and the targets of their links. `"source"` picks the file (`model`, or an extra such as `ebox`); `"whole":
  true` takes a file as it is. Several files go up as one bundle (`ebox` = the e-box file + the model's e-box door and
  panels). Part paths stay those of the model, so the next pass compares part by part. A link target outside the
  selection comes along in its own place (the toolbar has one: the carriage's `COMPOUND`, linked from a toolhead).
- **The whole printer:** `cad/viewer/fcv.sh printer 88 --whole -m "lite-88"`. No FreeCAD run: it pushes lite-88
  as it is plus the files its envelopes name (`vt350-ebox-6.FCStd`, `vt350-emu-4.FCStd`, from `<model>.parts.json`;
  `VT350_EXTRA` overrides) as one fc-viewer **bundle** (a .zip, ~80 MB; fc-viewer 1.3.0 or later), drawn in one
  tree. lite-88 alone loads in about a minute. Any files by hand: `fcvpush.py <name> <file> <file>... -m msg`.
  Never cut the whole printer out with a subject: copying all 4,196 parts in the GUI took 14.5 GB and was
  OOM-killed (`platform/freecad/LESSONS.md`); the extract refuses over 1,500 parts.
- **A new subject:** copy `end-brackets.json`, change the `include` matches (`platform/viewer/rules.py`) and the
  `clip` box (from the part index: `jq` on `<model>.parts.json`). Keep the box fixed between revisions, so a
  neighbour that didn't change cuts the same and shows as the same.

### `platform/freecad/step_export.py`: a set of parts as one STEP

```bash
STEP_EXPORT_SRC=~/Documents/VT350/vt350-lite-87.FCStd STEP_EXPORT_SETS=cad/data/step-sets.json \
  STEP_EXPORT_SET=docks-1-2 STEP_EXPORT_OUT=~/Documents/VT350/step/docks-1-2.step \
  xvfb-run -a $APP platform/freecad/step_export.py                       # "step-export: OK <n> parts -> ..."
```

- **What happens:** the export copies the set's parts (groups and single parts named in `cad/data/step-sets.json`)
  with their colours into one STEP, one assembly node per group.
- **Sets stay small** (a toolhead is ~110 MB of STEP; a browser viewer meshes it): one set per area, not the whole
  printer. The whole printer is the 3D viewer's job (above).
- **Private:** some sets hold parts we may not share (`cad/viewer/licences.json`); never publish these STEPs.

### `platform/freecad/stl2solid.sh`: an STL as a checked solid (FCStd + STEP)

```bash
platform/freecad/stl2solid.sh part.stl                     # part.FCStd + part.step next to it
platform/freecad/stl2solid.sh part.stl -o ~/Documents/VT350/step/part.step --repair
platform/freecad/stl2solid.sh part.stl --scale 1000 --fix     # written in metres; broken mesh: MeshFix first
FC_VIEWER_URL=https://fc-viewer.sirddail.net \
  platform/freecad/stl2solid.sh part.stl --push part-name -m "why"   # + the fc-viewer link
```

- **What happens:** FreeCAD (headless, through the heavy-job queue) reads the STL and refuses it unless it is a
  closed, manifold mesh that doesn't cross itself (`meshcheck.py`). Each triangle becomes a face, the faces are
  sewn into one solid, and coplanar triangles merge into one flat face each. The solid must be valid and match the
  mesh's volume to 0.1 %, and the file must read back the same, or nothing is written.
- **What you get:** flat sides you can pick and measure, booleans and overlap checks that work. Curved sides stay
  faceted: it does not rebuild real cylinders.
- **Several bodies in one STL** (an exporter that didn't join them, so the bodies overlap and the mesh crosses
  itself): each clean body becomes a solid and they are fused with a CAD boolean. Slivers (< 4 facets) are dropped.
  Nothing to set: it happens when the whole mesh fails and it has several pieces.
- **Units:** STL has none; numbers are read as mm. A part under 1 mm across is refused: it was almost surely
  written in metres. `--scale 1000` (metres) or `--scale 25.4` (inches); also `STL2SOLID_SCALE`.
- **`--repair`** (or `STL2SOLID_REPAIR=1`): FreeCAD's mesh repair, on each body alone: duplicate and crossing
  facets, inverted normals, holes of up to 10 edges. A body with many crossings (a fold in the CAD surface, #357)
  usually stays refused: fix the source, not the mesh.
- **`--fix`:** MeshFix first (`platform/mesh/stl_fix.sh`, its own pinned venv in `~/.cache/platform-mesh/`, made
  on first use). It joins open shells, removes self-crossings and fills holes, but it can also "close" a part by
  dropping a body or filling space that should be empty, so its result is **refused** if the surface area moves over
  10 %, a side of the box over 1 %, or (closed input) the volume over 5 %. The fixed STL is kept as
  `<out>.fixed.stl`. Look at the result before trusting it for fit.
- **`--push NAME`:** sends the STEP to fc-viewer as NAME's next revision. fc-viewer also takes a raw STL, but then
  it measures point to point only.
- **Licence:** check a downloaded part's licence before it goes into a model or a public page.

### The public toolhead / printer pages: rebuilt from a new lite-N (#220)

The reference site's turntable (36 angles × 7 heights of Cycles renders) and live 3D viewer (a GLB beside a Cycles
render with a matching camera) are rebuilt from a model by one command. One settings file per subject,
`cad/viewer/pages/<name>.json` (`toolhead`: both pages; `printer`: the turntable), holds every choice: what to
export, the render look, the cameras, the page text, the release the big files go to.

```bash
cad/viewer/pages.py release toolhead --model 64     # export, licence check, cameras, GLB, 253 renders here (~40 min),
                                                    # then preview folders RUN/page-turntable and RUN/page-viewer
python3 -m http.server -d <RUN>/page-viewer         # look at them (the release step prints RUN)
cad/viewer/pages.py publish toolhead                # upload the frames zip + GLB, rewrite notes/reference; then commit
                                                    # on a branch, draft PR; the site updates when it merges

cad/viewer/pages.py release printer --model 64 --lane   # the whole printer: renders on the GTX 970 lane (~18 s a frame)
cad/viewer/pages.py collect printer                     # after the lane's comment on the issue; then stage, publish
cad/viewer/pages.py check all                           # every settings file is complete (CI runs this)
```

- The steps can also run one at a time: `export`, `views`, `glb`, `render [--lane]`, `collect`, `stage`, `publish`.
- **Credits.** Every page's footer links to [`CREDITS.md`](../CREDITS.md) (`pages.py check` refuses a page without the
  link). It is generated: after a new licence rule (give it a `"credit"`: a project key in `cad/credits.json`, or
  `"own"`) or a new `REUSE.toml` entry, run
  `python3 platform/pages/credits.py --projects cad/credits.json --reuse REUSE.toml --licences cad/viewer/licences.json --licence-dir LICENSES --out CREDITS.md`
  and commit the result. CI (`viewer`) fails when it is stale.
  RUN is `~/Documents/VT350/renders/vt350-lite-<N>-<name>-pages-<UTC>/`; each step uses the newest, `--run DIR`
  picks another. Each ends with `<step>: OK`.
- **The look** (owner, 2026-11-17): AgX Punchy, plastic specular 0.2, −1.4 EV; the key light turns and tilts with each
  camera. `printer` hides the base board (`"hide": ["role_board_t0"]`).
- **publish refuses** unless every part's licence is cleared in `cad/viewer/licences.json`. `--upload 0` writes the
  pages but leaves the zip and GLB in RUN. A selection export (`toolhead`) is checked on its `scene.json` parts. A
  whole-model export (`printer`, no selection) is checked on the part indexes beside the model and each extra
  (`<model>.parts.json`, `platform/freecad/part_index.py`; the export writes them, and the check refuses a missing or
  stale one). An index lists hidden parts and stand-ins too, so it checks a little more than the export holds.
  `printer` uses the selection `cad/viewer/printer.json`: every part of the model and its extras, so its parts list is
  the export's own `scene.json`. The GrabCAD Pi 5 is shared under GrabCAD's terms, crediting Mateusz Zelek on the page.
- **The whole printer's licences, by hand** (plain python, a second): with lite-71 it ends `licence-check: OK`. A
  failure with licence `unknown` would be an open question, asked in its rule's `source`.
  ```bash
  D=~/Documents/VT350
  python3 platform/viewer/licence_check.py $D/vt350-lite-71.parts.json:$D/vt350-ebox-3.parts.json:$D/vt350-emu-4.parts.json \
      cad/viewer/licences.json /tmp/printer-licences.log     # one line per part; the log's last line is the verdict
  ```
- **Big files:** each lite-N gets its own release (`viewer-assets-lite-<N>`); files are named by their sha256 and
  recorded in `notes/reference/assets.json`, which the pages workflow fetches and checks. Old releases stay, so a
  page still on main keeps working until the new one merges.
- A new subject: copy a settings file, change it, `check all`, then `release`.

### `cad/render/render_full.sh`: full colour renders on this laptop (#38)

```bash
cad/render/render_full.sh                 # lite-26 + vt350-ebox.FCStd, 128 samples
cad/render/render_full.sh 27 256          # another lite-N, more samples
VT350_REUSE_EXPORT=<run>/export cad/render/render_full.sh   # changed only a role's colour: skip the export
```

- **What happens:** a FreeCAD window opens and closes by itself (click **Wait** if GNOME asks), then Blender renders on the RTX 2070.
- **Output:** the last lines are the full image paths, then `render_full: OK`. Each run gets `~/Documents/VT350/renders/<model>-<UTC>/` with `out/` (each view as a PNG master plus the quality-85 JPEG that `cad/renders/` and the README use), `export/` (meshes, `export.log`) and the raw logs.
- **Space:** a mesh that equals another run's is stored once (hard links; the `share:` line in `export.log` says how much
  that saved). Deleting a run folder is safe for the other runs. A shared mesh is read-only: copy it before you edit it.
- **Clean-up:** after a good run, `render_full.sh`, `export_glb.sh` and `pages.py export` remove the meshes of runs older
  than 14 days (`cad/render/prune_renders.sh`). Pictures, `scene.json`, logs and GLBs stay.
  - `cad/render/prune_renders.sh` only looks: it says what would go and how much space that frees. `--names` lists the runs.
  - Meshes stay when the model was saved again or is gone, for the newest run of each public page, and for exploded
    views, poses and studies. A run whose export you reuse stays for 14 more days.
  - To get the meshes of an old run back, export its model again.
  - `WARNING: the clean-up of old meshes failed` never fails the render. Run the script by hand to see why.
- **Colours** live in `cad/render/colours.json`: role colours plus ordered rules on label, group and material.
  - Changed only a role's hex? Re-run with `VT350_REUSE_EXPORT`.
  - Added or changed a rule? Run a full export.
  - `export.log` lists the parts no rule coloured. `colour-audit.txt` (beside it) leads with the count, the 8 largest
    unmatched sets (count, material, group) and the totals by material, so a report quoting its first 12 lines shows
    them (#149); each set's labels follow.
  - Fasteners, washers, nuts, pins, springs and magnets are the `hardware` role, any steel left over is too, and any
    aluminium left over is `stock_aluminium`; circuit boards are `electronics` (#149; their hexes are placeholders
    until the owner picks).
  - Photo references: #75.

### `cad/klipper/virtual-printer.sh`: the VT350 in Fluidd, on simulated boards (#224)

```bash
bash cad/klipper/virtual-printer.sh start    # builds the kalisim and virtual-printer images, starts, waits for klippy
                                             # "virtual-printer: ready"; Fluidd at http://127.0.0.1:8080/
bash cad/klipper/virtual-printer.sh status   # "virtual-printer: ready" (exit 1 otherwise)
bash cad/klipper/virtual-printer.sh smoke    # home, pick up T0, probe over the Zero, heat T0: "bench: OK" (exit 1 otherwise)
bash cad/klipper/virtual-printer.sh stop     # "virtual-printer: stopped"
```

- **What it is:** live Kalico with `printer.cfg`, each MCU a virtual MCU (Kalico's MCU code as a Linux process with
  simulated pins, in real time), plus Moonraker and Fluidd, in one container on this laptop or in CI. No registry, no
  cluster. Details and limits: `cad/klipper/README.md`, "The virtual printer".
- **What it writes:** nothing outside the container (repo mounted read-only, `docker run --rm`, no volume). Config
  edits made in Fluidd are lost on stop.
- **When it fails:** `start` prints the end of `klippy.log`. `docker logs virtual-printer` has every process's output.
- **Who can run it:** anyone with Docker. The first build compiles the virtual MCU (under a minute).

### `platform/freecad/part_index.py`: layout questions with `jq`, not FreeCAD (#90)

Each model has a per-part box index beside it, `~/Documents/VT350/<model>.parts.json`: label, group `path`,
`material`, `consumed`, and the global `optimalBoundingBox(True, False)` in mm. Answer "what sits where" from the index:

```bash
cd ~/Documents/VT350
python3 ~/Code/vt350/platform/freecad/part_index.py --check vt350-filter-3.FCStd    # fresh? (exit 0 = yes)
jq -r '.parts[] | select(.bbox.zmax < -60) | .label' vt350-filter-3.parts.json  # parts of the filter wholly below Z -60
jq -r '.parts[] | select(.bbox.zmin < -60) | .label' vt350-filter-3.parts.json  # ... or reaching below it
jq -r '.parts[] | select(.path | index("Electronics")) | .label' vt350-ebox.parts.json  # everything in a group
jq '.bbox' vt350-lite-29.parts.json                                             # which mode made the boxes
```

The first query answers (checked against FreeCAD's own boxes, 2026-11-09) `M_1a.0_Body_BPM`, `M_1a.1_AirExhaustWheel_BPM`,
`M_2.6a_PicoAccessLatch`, `M_2.7_IntakeSensorStackAccessLatch`, `M_2.8_BowdenTubeAccessLatch` (all `StealthMax ...`).

- **Writing or refreshing an index** (headless, never saves the model; skips a fresh one, `VT350_INDEX_FORCE=1` rewrites):
  `VT350_WORKERS=1 VT350_INDEX_MODELS=$HOME/Documents/VT350/vt350-lite-29.FCStd $APP freecadcmd $PWD/platform/freecad/part_index.py`.
  It takes ~2 min for lite-29 + filter-3 + ebox. The log is `cad/data/logs/part_index.log`, ending `part_index: done`.
- **Automatically:** `refresh.py N`'s first step indexes `vt350-lite-N` and every companion the same pass saved
  (another `.FCStd` saved within 10 min of it, e.g. `vt350-filter-3` with lite-29); the summary prints `part index: ... fresh`.
  `render_full.sh`'s export (`export_meshes.py`) also refreshes the index of every model it exports
  (`index: written|fresh ...` in `export.log`).
- **From the batch lane:** the `vt350-refresh` chain indexes lite-N + its companions on max-01 (headless), and the
  `vt350-render` chain's export does the same as `render_full.sh` (GUI under xvfb, so `bbox.mode` is `gui`). Both leave the
  index in the job's `out/index/`; copy it beside your model with
  `python3 ~/Code/vt350/platform/freecad/part_index.py --adopt /mnt/nfs/media/gpu-batch/<chain id>-*/out/index/*.parts.json`.
  It is copied only when your model still has the exact bytes (size + sha256) the pod indexed, and never over an index
  that is already fresh. Prints `adopted`, `fresh` or `skipped` + why for each one (exit 1 if any was skipped).
- **Stale index?** `--check` says `stale` when the model's bytes changed since the index was made; re-run the writer.
- **GUI vs headless:** `.bbox.mode` says which made the boxes; they differ by up to ~0.14 mm on STEP parts.

### Sweep-pose renders: `cad/render/export_pose.py`, `platform/render/` + the GPU batch lane (node-03)

```bash
VT350_POSE="Left:front-left, top" VT350_RENDER_OUT=/tmp/pose $APP freecadcmd $PWD/cad/render/export_pose.py
~/Code/homelab/bin/gpu-batch-submit.py blender --input /tmp/pose \
    --script ~/Code/vt350/platform/render/render.py --notify dvystrcil/vt350#<issue> -- 128
~/Code/homelab/bin/gpu-batch-submit.py status <job-id>        # once, later; the issue comment usually arrives first
```

- **How it reports:** fire and forget. n8n posts the outputs and their sha256 to the `--notify` issue.
- **Where the images land:** `/mnt/nfs/media/gpu-batch/<job>-render/out/`. The Desktop launcher "VT350 Renders" runs an installed copy of `platform/render/open-latest-render.sh`, which opens the newest finished one (`--print` shows the path instead). The copy keeps the launcher working whatever branch this clone is on. Install or update it with `install -m755 platform/render/open-latest-render.sh ~/.local/bin/vt350-open-latest-render`; the launcher has `Exec=/home/dan/.local/bin/vt350-open-latest-render`.
- **While Neptune is printing:** the job refuses to start. If Neptune is off but Obico still shows a print, add `--printer-off`.
- **Full model renders:** `export_meshes.py` (GUI) → `render.py` (`blender -b -P …`).

## Model-writing passes (lite-N): Claude writes, you supervise

```bash
$NV $APP $PWD/cad/passes/liteNN_<what>.py      # GUI mode: keeps colours; saves vt350-lite-NN.FCStd only if every check passes
$APP freecadcmd $PWD/cad/passes/liteNN_<what>.py   # headless = dry run: all checks, never saves
```

- **Each pass saves a NEW file.** It refuses to save if a check fails. Never save over `vt350-good.FCStd`. Hand edits go in a `-dan` copy (File → Save As).
- **A saved pass pushes itself to fc-viewer** (#383 AC5). After the SAVED lines, the pass starts `cad/passes/after-save`
  in the background, with no FreeCAD: the whole printer (`printer`) and the assemblies (`toolbar`, `arms-dancers`,
  `ebox`), each as its next revision. The links and their compares to the revision before go to
  `~/Documents/VT350/fcv/lite-NN-links.md`; **paste that file into the pass's PR**. An unchanged assembly says
  `(unchanged)` and makes no new revision. Its log: `cad/data/logs/<pass>.after-save.log`.
  - By hand (the push failed, say the server was down): `cad/passes/after-save ~/Documents/VT350/vt350-lite-NN.FCStd`
  - Off for one run: `PASS_AFTER_SAVE= $NV $APP $PWD/cad/passes/liteNN_<what>.py` (an empty setting = no hook)
- **"FreeCAD Not Responding"** during a pass means **click Wait**, not Force Quit.
- **Closing FreeCAD:** use File → Quit. A killed window leaves recovery files behind.
- **New passes are built on `platform/freecad/litelib.py`** (#93): a short spec of parts plus named checks. See "Writing a new lite-N pass" in `cad/README.md`.
- **Who writes them:** these are geometry and design work, so Claude writes them. Every `liteNN_*.py` already in
  `cad/passes/` is a historical record of how its model was made, not something to re-run.

## Handing work off (homelab lanes)

| Lane | Status | Use it for | Command |
|---|---|---|---|
| refresh chain | **live** (#69) | everything after a model change | `cad/scripts/refresh.py` (above) |
| GPU batch | **live** (homelab#1935) | Blender renders on node-03 | `~/Code/homelab/bin/gpu-batch-submit.py` |
| dmf edit | **live** (homelab#1856) | a small, bounded edit to one file by the local model. A guard decides if it lands, and you read only the diff | `~/Code/homelab/bin/dmf-edit.py FILE -i "instruction" --allow 40-55 [--expect TOKEN] [--write]` |
| dmf handoff | **live** | a one-shot text task from a prompt file, response saved | `cd ~/Code/homelab && DMF_MODEL=automation-tool-free bin/dmf-handoff.sh prompts/dmf-tasks/<task>.md` |
| slicer check | **live** (#70; Orca default since gpu-batch-docker#13) | supports, time, grams, cost, per-layer and per-feature estimates, warnings, keep-out boxes + preview of each printed part, headless | `python3 platform/parts/slice-check.py <stl…>` |
| dmf status drafter | planned: [homelab#1962](https://github.com/dvystrcil/homelab/issues/1962) | turn a run log into a guarded AC status comment draft | not yet |
| CAD batch lane | planned: [homelab#1961](https://github.com/dvystrcil/homelab/issues/1961) | sweeps/clash checks off the laptop, result posted to the issue | not yet |

**What to hand to whom:**
- **opencode or you:** anything deterministic with a pass/fail line (refresh, check-printed, backups, renders).
- **The local model through dmf:** text and small bounded edits, always behind a guard.
- **Claude:** geometry, lite-N passes, and reading a sweep's new clashes.

## In CI (runs on every PR; nothing to do)

| Workflow | Runs | Fails when |
|---|---|---|
| `printed-parts` | `platform/parts/test_check_printed.py`, `platform/parts/check-printed.py` | manifest, sha256 or BOM drift |
| `printed-parts` (Orca projects steps) | `platform/parts/test_orca_projects.py`, `platform/parts/orca_projects.py parts/slice/sets.json --check --reuse REUSE.toml` | a project in `parts/slice/projects/` is stale: an STL's sha256, a qty, a plate, a filament or a preset changed, or a manifest row has no project (#217). Fix: rerun the generator (the `--only …` line it prints). Or a project's REUSE label is wrong (#278): `ERROR REUSE <project>: … has no REUSE label of its own` (a renamed or new project) or `… lacks <licence>` (a part moved in). Fix: add or widen that project's `[[annotations]]` in `REUSE.toml` so its `SPDX-License-Identifier` names every licence in its `index.json` entry (`licenses`), then regenerate `CREDITS.md` (`platform/pages/credits.py`, the `viewer` row below) |
| `printed-parts` (step-parts steps) | `platform/docs/test_step_parts.py`, `platform/docs/step_parts.py --check` | an assembly page's Print/Buy tables are stale against the manifest or `bom/bom.csv` |
| `printed-parts` (library steps) | `platform/library/test_check_library.py`, `platform/library/check_library.py` | a `source.json` is invalid, a library file's sha256 differs, a no-file entry has a file, a file has no `source.json`, an entry's category is unknown or not its folder, a file's `REUSE.toml` label or an entry's credit disagrees, or a printed part's manifest row is gone |
| `print-area` | `cad/studies/test_print_area.py` | `print-area.svg` is stale against the sweep log |
| `slice-check` | `platform/parts/test_slice_check.py`, `keepout.json` validity, `orca/orca.json` naming real presets | the G-code parser (absolute or relative E, arcs), Orca's statistics, keep-out or report logic breaks |
| `refresh-chain` | `cad/scripts/test_refresh.py`, `cad/scripts/test_derive_stls.py`, `test_litepool.py`, `test_prove_parallel.py`, `test_part_index.py` | the chain's sync, step runner or markers break, `derive_stls` stops honouring `VT350_MODELS`, or the part index's schema/staleness check breaks |
| `render-colours` | `platform/render/test_colours.py`, `platform/render/test_sharemesh.py`, `platform/render/test_prune_meshes.py`, `cad/render/test_render_full.py` | the colour rules break, equal meshes of two runs are stored twice or different ones are shared, the clean-up removes more than old meshes, or `render_full.sh` misjudges the export (a real `FAILED` passes, or the index hook's `index: FAILED` fails it) |
| `secret-scan` | gitleaks | a secret in the diff |
| `viewer` (credits steps) | `platform/pages/test_credits.py`, `platform/pages/credits.py --check` | `CREDITS.md` is stale against `REUSE.toml` or `cad/viewer/licences.json`, a licence rule has no `credit`, or a REUSE holder has no project in `cad/credits.json` |

## One-off and investigation scripts

These were written for a single question. Their findings are in `cad/README.md` and the issues. Read them before
re-running one:

| Group | Scripts |
|---|---|
| model inspection | `analyze.py`, `tree.py`, `cats.py`, `fs_probe.py`, `frame_map.py` |
| fasteners | `extract_fasteners.py`, `fastener_review.py`, `rebuild_fasteners.py` |
| one-time studies | `ac9_head_envelope.py`, `bowden_study.py`, `belt_plate_gap.py`, `clash_lite18_repro.py`, `door_hinges.py` |
| model building blocks | `make_lite.py`, `frame_plus100.py`, `lite*.py`, `tanaes_dxf2json.py` |
| libraries (imported, not run) | `clashlib.py` (parallel clash checks), `reglib.py` (STL registration), `litelib.py` (lite-N pass skeleton + named checks, on parallel workers; tests: `test_litelib.py` under `freecadcmd`), `litepool.py` (worker pool + worker count, `VT350_WORKERS`; tests: `test_litepool.py`, in CI) |
