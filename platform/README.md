# platform/: the generic tools

These are the tools the VT350 uses that would work unchanged for another printer, given that printer's data. They
check the CAD, render it, simulate the firmware, and check the parts and pages. The VT350's own data, config, passes
and studies stay in `cad/`, `parts/` and `notes/`. The split, and the rule for placing a new file, are in
[#122](https://github.com/dvystrcil/vt350/issues/122).

A file belongs here if it would work unchanged for another printer. A file that holds this printer's data, config
or document content stays outside `platform/`. Code here may read the printer's data, but it never imports printer
code. The printer side imports from here, not the other way round.

## What's here

| Folder | What it does | Runs with |
|---|---|---|
| `freecad/` | The pass library (`litelib.py`: parts plus named checks, run on workers by `litepool.py`), clash checks (`clashlib.py`), boolean contact (`contact.py`), the per-part box index (`part_index.py`), copies found and turned into App::Links (`dupes.py`) and the link-aware geometry every walker uses (`linkgeo.py`), a named set of a model's parts as one coloured STEP with its assembly tree (`step_export.py`, GUI under `xvfb-run`), printable-mesh checks (`meshcheck.py`: is the written STL a closed, manifold solid; which faces fold), an STL as a checked solid, written as FCStd and STEP and optionally pushed to fc-viewer (`stl2solid.py`, `stl2solid.sh`), print-orientation edits (`printchamfer.py`: bed and top chamfers; `teardrop.py`: a slight point on every bore whose top bridges, #364), a printed part as an editable FreeCAD history (`paramdoc.py`: a parameter sheet, fully constrained sketches driven by it, PartDesign pads and pockets; print preparation stays out of the tree), fastener checks (`screwcheck.py`: a screw's grip, depth into a slot and clearance to its floor, and whether a straight hex key reaches the head), a part's layers, wall lines and hanging strands worked out without a slicer (`layers.py`; checked against G-code by `../parts/layers-vs-gcode.py`), break-off supports drawn as part of a printed part, for where a build-up won't do (`builtin_support.py`, PRINT-RULES.md rule 9), mesh registration (`reglib.py`, `register.py`), Bézier paths (`bezier.py`), FCStd inspectors (`analyze.py`, `cats.py`, `tree.py`), the motion player's core (`timeline.py`: a kalisim timeline + a rig file → frames of group translations, with the dock handover), and its FreeCAD GUI player (`player.py`, started by `player_gui.FCMacro`: plays the frames on a private copy of the model, play/pause/step/speed, restores every Placement on stop, never saves) | FreeCAD `freecadcmd`; the `test_*.py` files without `import FreeCAD` run in plain `python3` |
| `viewer/` | Part selection and licence rules (`rules.py`), the licence check of an export (`licence_check.py`), Blender export to GLB with the renders' materials (`glb.py`), turntable cameras (`frame_view.py`), the turntable and 3D viewer pages (`turntable_page.py`, `viewer_page.py`, templates `turntable.html`, `viewer.html`; shared release-asset helpers in `pages/sitepub.py`) | python3, then Blender |
| `fcviewer/` | Show a change in [fc-viewer](https://github.com/dvystrcil/fc-viewer) (a self-hosted CAD viewer with revisions and a two-revision compare, vt350#383): `fcv_extract.py` cuts a selection (`viewer/rules.py`'s format, plus `near`, `clip`, `standins`) and its neighbours out of a model into a small FCStd with colours and the group tree; `fcv_subset.py` copies an assembly (label-prefixed groups, their containers and link targets) out of a model with no FreeCAD, for fc-viewer only; `fcvpush.py` pushes it (or several files as one fc-viewer bundle, a .zip) as a name's next revision and prints the overlay-compare link. Server: `FC_VIEWER_URL` or the values file's `fc_viewer_url` | FreeCAD (GUI under `xvfb-run` for colours), then python3 |
| `render/` | FreeCAD mesh export (`export_meshes.py`), Blender render (`render.py`), the colour-map engine (`colours.py`), logo split (`logos.py`), and equal meshes of two runs stored once, as hard links (`sharemesh.py`), and the meshes of old runs removed, look-only by default (`prune_meshes.py`) | FreeCAD, then Blender |
| `kalisim/` | Kalico batch mode with no hardware: run G-code through the real firmware and check the moves. The image includes klipper-toolchanger (pinned), for printers whose config uses it. klippy runs with a sandbox `HOME` holding an empty `printer_data/config/`, for configs that keep a file there (`[save_variables]`); `home_files` / `--home-file REL=SRC` copies a file in first (e.g. a save file seeded from its template) | `docker` (Kalico's published image, pinned by digest) |
| `parts/` | `check-printed.py` (printed parts against their manifest and the BOM) and `slice-check.py` (supports, keep-outs and print estimates, via OrcaSlicer or `--slicer prusa`) and `orca_projects.py` (the parts as OrcaSlicer projects, one 3MF per work unit with a plate per material, from a sets file, with an index of each STL's sha256; `--check` needs no Orca) and the preset importer (OrcaSlicer presets from a git preset store, print-host fields blanked; its inputs are in the table below) | `python3`; the importer also needs `git`; slice-check also needs the Orca (or PrusaSlicer) flatpak |
| `klipper/` | The web front end's client config, Fluidd or Mainsail, vendored unchanged; `frontend.py` reports which one a printer's config includes and switches it. `cfgpins.py`: a config read as Kalico reads it, with its includes (later options win), the MCU pins it uses, and a copy of the config tree; used by the virtual printer, `cad/klipper/limits.py` and the studies that read the config (#224; was `pinmap.py`, whose simulavr pin map went with simulavr) | `python3` |
| `virtualprinter/` | A virtual printer (#224): an image FROM the kalisim image that runs klippy live, one virtual MCU per `[mcu]` (Kalico's MCU code as a Linux process with simulated pins, heaters and travel-based endstops, from pedrolamas/docker-kalico-virtual-mcu; `virtual-mcu.config`, `build_firmware.sh`), Moonraker and Fluidd (behind nginx) under supervisord. At start, `prepare.py` copies the printer's config unchanged (the virtual MCU takes its own pin names), points each `[mcu]` at its virtual MCU's pty, writes each board's axes (`-E`, from the steppers' endstops) and heaters (`-T`), sets the model's thermistor on each simulated heater, seeds `--home-file`s, and writes the Moonraker and supervisord configs. `virtualprinter.sh build/start/status/smoke/stop`; `smoke` runs `bench.py --check` (a G-code sequence and a heat-up, timed through klippy's socket: "bench: OK"); nothing is kept when it stops. `prepare.py --check` fails when the config has a pin the virtual MCU doesn't have or a heater it wouldn't simulate. Built from pins only: apt from snapshot.debian.org at exact versions (`apt_snapshot.sh`), pip with hashes (`pip_lock.py`), the virtual MCU by commit and tree sha256 | `docker` |
| `pages/` | `check_index.py`: the guard that runs before the reference pages are published; `fetch_assets.py`: puts the pages' large files (release assets, checked by sha256) in place; `credits.py`: a `CREDITS.md`, one row per upstream project, from `REUSE.toml`, the licence rules and a projects file (`--check` fails when it is stale) | `python3`, `gh` |
| `docs/` | `step_parts.py`: each assembly page's Print and Buy tables (the parts for that stage only), from the printed-parts manifest and the BOM, written between `<!-- step-parts:begin -->` / `<!-- step-parts:end -->` markers; `--check` fails on a stale block or a page with parts but no markers. `refindex.py`: a generated reference page rewrites its own entry in the reference index (`upsert`), so the index's summary numbers stay current | `python3` |
| `library/` | `check_library.py`: a parts library (`<library>/<category>/<part>/<variant>/source.json` plus the files; the category must be in the schema's list and match the folder): each `source.json` against the library's `schema.json`, each committed file's sha256, no file for a no-file entry, no file without a `source.json`; with `--reuse` / `--projects` / `--manifest`, each file's REUSE label, each entry's credit and each printed part's manifest row agree (#268) | `python3` |
| `webarchive/` | `crawl.py`: offline copies of the web sites a build reads (vendor docs, shops), from a sites file: each site crawled by browsertrix-crawler (headless Chrome in docker, pinned by digest; gets past sites that refuse plain HTTP clients), kept as a WACZ archive (open in replayweb.page) plus one Markdown file of text per page, each page's images (from the WARC, listed in its `.md`) and an `INDEX.md`; refuses an `--out` inside a git checkout; `--text-only` rebuilds the text without crawling | `docker`, `python3` |
| `freecad-workbench/` | **[Print Preflight](freecad-workbench/README.md), a FreeCAD workbench**: buttons for the printer's sizes, About Your Part, the layers, the check and the export (#453). **A fixed copy of a release:** its home is [fc-print-preflight](https://github.com/dvystrcil/fc-print-preflight). Change it there, then take the new release with `chain/preflight_release.sh <tag>` |
| `chain/` | **[The print chain](chain/README.md): `partchain.sh`, a FreeCAD project in, a checked part out** (`partchain.py`, `receipt.py`, an example project). Also: `fingerprint.py`: skip a chain link whose inputs haven't changed (#324). A link declares the files it reads (globs, with basename excludes such as `test_*`) and the part indexes it looks at (each part's label and box by default, so a recolour or hide changes nothing); its fingerprint is their sha256; a JSON record keeps each link's last successful fingerprint; `decide()` says run / reused / forced (`--fresh`, and everything downstream) / always | `python3` |
| `fem/` | `frame.py`: a beam model of an extrusion frame from a part index (each profile-labelled bar a beam with its section's values; touching bars joined by links, rigid or a rotational spring for bolted joints), written as a CalculiX deck (element U1, general section) and its `.dat` read back: static deflections and natural frequencies. The printer passes its section data, load cases and which parts are frame (#322). `solid.py`: one part as second-order tetrahedra (gmsh's `.inp`), its supports and load patches picked by position, one ccx static step per load case; reads back the loaded nodes' displacements, the elements' von Mises peaks and strain energies (#330) | `python3`; solving needs CalculiX `ccx` >= 2.20 (bundled in the FreeCAD AppImage). The tests check the deck in plain python, and against textbook beams when `CCX` names a ccx binary |
| `mesh/` | `stl_fix.py`: repair an STL with MeshFix (open shells, self-crossings, slivers, metres -> mm), refused if the repair changes the part (area, box, volume); `stl_fix.sh` runs it in its own pinned venv (`requirements.txt`, sha256-checked). `stl2solid.sh --fix` calls it | `python3`; MeshFix (`pymeshfix`, GPL-3.0) in the venv; the tests run without it |
| `testing/` | `check_test_tmp.sh`: every plain-python test must leave its `TMPDIR` empty | `bash` |

**What to run the tools on, and how long they take** (recommended hardware, measured run times, why memory sets the speed): [`HARDWARE.md`](HARDWARE.md).

**What we've learned about FreeCAD** (what makes a model slow to open, hidden parts, stand-ins, App::Links, and the gotchas that cost us time): [`freecad/LESSONS.md`](freecad/LESSONS.md). Add to it the day something is learned.

## Running them by hand

Every tool runs without Claude and without the cluster. Run these from the repo root:

```bash
APP=/home/dan/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage

python3 platform/parts/check-printed.py                         # "check-printed: OK"
python3 platform/parts/slice-check.py parts/printed/vt350/<part>/*.stl
python3 platform/parts/orca_projects.py parts/slice/sets.json   # regenerate stale OrcaSlicer projects; --check: "orca-projects: OK"
python3 platform/pages/check_index.py notes/reference           # "check-index: OK"
python3 platform/pages/fetch_assets.py notes/reference/assets.json   # "fetch-assets: OK"; --from-dir DIR to skip the download
python3 platform/pages/credits.py --projects cad/credits.json --reuse REUSE.toml --licences cad/viewer/licences.json --licence-dir LICENSES --out CREDITS.md   # "credits: OK"; --check in CI
python3 platform/library/check_library.py --library cad/library --reuse REUSE.toml --projects cad/credits.json --manifest parts/printed/manifest.csv   # "library-check: OK"
bash platform/testing/check_test_tmp.sh                         # "check-test-tmp: OK"
python3 platform/webarchive/crawl.py cad/data/web-sources.json --out ~/Documents/VT350/web   # offline copies of the sites; --only NAME; "webarchive: OK"
python3 platform/docs/step_parts.py                            # rewrite the Print/Buy tables in docs/assembly/stage-N-*.md; --check in CI ("step-parts: OK")
bash cad/klipper/virtual-printer.sh start                      # platform/virtualprinter with the VT350's config; "virtual-printer: ready" (stop: "virtual-printer: stopped")
bash cad/klipper/virtual-printer.sh smoke                      # home, T0, probe, heat on the running one; "bench: OK"
bash cad/klipper/test_in_container.sh                           # builds platform/kalisim with the VT350's MCU configs; "kalico-batch: OK"
cad/render/render_full.sh 30                                    # FreeCAD export + Blender render of vt350-lite-30
cad/viewer/export_glb.sh 62                                     # a licence-checked GLB of a selection, for the 3D viewer ("glb-export: OK")
FCV_SRC=<model> FCV_SELECT=<sel.json> FCV_OUT=<out.FCStd> xvfb-run -a $APP platform/fcviewer/fcv_extract.py   # a subject for fc-viewer ("fcv-extract: OK" in <out>.log)
python3 platform/fcviewer/fcvpush.py <name> <out.FCStd> -m "what changed"   # its next revision + the compare link ("fcvpush: OK")
python3 platform/fcviewer/fcvpush.py <name> <a.FCStd> <b.FCStd> -m "..."      # several files as one bundle (fc-viewer >= 1.3.0)
python3 platform/fcviewer/fcv_subset.py <subject.json> <model.FCStd> --out-dir D --name N   # an assembly, no FreeCAD (prints the files)
python3 platform/viewer/licence_check.py <export>/scene.json <licences.json>   # "licence-check: OK"
python3 platform/viewer/turntable_page.py stage <frames> <page.json> <out>    # a turntable preview folder ("turntable-page: OK")
python3 platform/viewer/viewer_page.py stage <model> <compare.jpg> <page.json> <out>   # a 3D viewer preview ("viewer-page: OK")
cad/viewer/pages.py release <name> --model N                  # the VT350's public pages from a lite-N (notes/scripts.md)
platform/freecad/printcheck.sh --init <part.step>               # an empty About Your Part file: print direction, loads, fits
platform/freecad/printcheck.sh <part.step>                      # is it ready to print? The rules in fc-print-preflight, PRINT-RULES.md ("printcheck: OK")
$APP freecadcmd $PWD/platform/freecad/part_index.py             # the per-part box index ($VT350_INDEX_MODELS)
TESS_COST_MODEL=<model> $APP freecadcmd $PWD/platform/freecad/tess_cost.py   # which parts make a model slow to open (freecad/LESSONS.md)
DUPES_MODEL=<model> $APP freecadcmd $PWD/platform/freecad/dupes.py          # which parts are copies, and what linking them saves in the file
```

The full list, with the VT350-side commands, is in [`notes/scripts.md`](../notes/scripts.md).

## Settings: the values file

A script that moved its laptop-specific constant to [`freecad/batchvalues.py`](freecad/batchvalues.py) takes that
setting from, in order: its own environment variable, then the `platform` section of the JSON file named by
`GPU_BATCH_VALUES` (the same file whose `print_guard` section the gpu-batch guard reads), then today's value in the
code. With no values file, nothing changes. A missing or non-JSON file, or an unknown `platform` key, is an error.

| Key | Env var | Default | Used by |
|---|---|---|---|
| `freecad_appimage` | `FREECAD_APPIMAGE` | `/home/dan/FreeCAD/FreeCAD_26.3-Linux-x86_64.AppImage` | `freecad/litelib.py`, `freecad/clashlib.py` |
| `fc_viewer_url` | `FC_VIEWER_URL` | `http://localhost:8642` (the VT350's `cad/viewer/fcv.sh` passes its own) | `fcviewer/fcvpush.py` |
| `pass_after_save` | `PASS_AFTER_SAVE` | an executable `after-save` next to the pass, else none; empty = none | `freecad/aftersave.py` (from `litelib.Pass.finish`) |

```json
{
  "platform": {
    "freecad_appimage": "/opt/FreeCAD/FreeCAD.AppImage"
  }
}
```

## Where the printer's data comes in

The printer passes its data to these tools by path or environment variable:

| Tool | The printer's data | Default |
|---|---|---|
| `render/colours.py` | the colour map | `$VT350_COLOURS`, else a `colours.json` beside `colours.py`, else `cad/render/colours.json` |
| `freecad/timeline.py` | the rig: XY mapping, bed Z, each head's dock and pickup offset | `--rig` (the VT350's: `cad/motion/rig.json`) |
| `freecad/player.py` | the model, the groups file ({group: [object Name]}), the timeline and the rig | `MOTION_*` environment variables (the VT350's launcher: `cad/motion/play.py`) |
| `klipper/frontend.py` | the config that includes the front end | `--config` (the VT350's: `cad/klipper/frontend.cfg`) |
| `kalisim/Dockerfile` | the MCU Kconfig fragments | the `kconfig` build context: `docker build --build-context kconfig=cad/klipper/kconfig platform/kalisim` |
| `virtualprinter/virtualprinter.sh` | the MCU Kconfig fragments, the printer's files, its top config, seeded home files, and smoke's G-code | `--kconfig`, `--source` (mounted read-only), `--config`, `--home-file REL=SRC`; `smoke`: `--allow-error TEXT`, `-- GCODE ...` (the VT350's launcher: `cad/klipper/virtual-printer.sh`) |
| `docs/step_parts.py` | the manifest, the BOM and the assembly pages | `--root` (default: this checkout), `--manifest` (`parts/printed/manifest.csv`), `--printed` (`parts/printed`), `--bom` (`bom/bom.csv`), `--pages` (`docs/assembly`) |
| `parts/check-printed.py` | the manifest and BOM | `--root` (default: this checkout), reads `parts/printed/manifest.csv` and `bom/printed-parts.md` |
| `parts/slice-check.py` | the slicer presets and keep-out boxes | `parts/slice/orca/orca.json` (the Neptune presets), `parts/slice/petg-0.4-0.2.ini` (`--slicer prusa`), `parts/slice/keepout.json` (`--orca`, `--profile`, `--keepout`) |
| `parts/import_presets.py` (#376) | the preset store (a git repo of `presets/<type>/<name>.json`), the sets files naming the presets, the folder they go to | `--store` (a git URL or a local path; the owner's own, never committed), `--ref` (default `main`), `--sets` (repeatable; the VT350's: `parts/slice/orca/orca.json` and `parts/slice/sets.json`), `--target` (default the first sets file's folder). Prints "import-presets: OK <n> presets"; blanks `print_host`, `print_host_webui`, every `printhost_*` key and `flashforge_serial_number` |
| `pages/check_index.py` | the pages folder | its argument (default `notes/reference`) |
| `pages/fetch_assets.py` | the manifest of release assets | its argument; `--repo` or `GITHUB_REPOSITORY` |
| `library/check_library.py` | the library folder (with its `schema.json`), REUSE.toml, the projects file | `--library`, `--schema`, `--reuse`, `--projects`, `--manifest` (the VT350's: `cad/library`, `cad/library/schema.json`, `REUSE.toml`, `cad/credits.json`, `parts/printed/manifest.csv`) |
| `pages/credits.py` | the projects file, REUSE.toml, the licence rules, the licence texts | `--projects`, `--reuse`, `--licences`, `--licence-dir`, `--out` (the VT350's: `cad/credits.json`, `REUSE.toml`, `cad/viewer/licences.json`, `LICENSES`, `CREDITS.md`) |

## Still VT350-specific (phase 3 of #122)

Moving the code here didn't make it generic yet. These VT350 assumptions are still in it:

- `freecad/litelib.py` holds VT350 constants (`BED_LOWEST_DZ`, `BED_FLOOR_DZ`, `BED_Z`), the default model and work
  paths, and `print_area()`, which reads the VT350's `cad/studies/print_area.py` and sweep log.
- `freecad/contact.py` has the VT350's floor margin (`FLOOR_MARGIN`). `freecad/part_index.py` has the VT350's model
  folder (`MODELS_DIR`) and a `vt350-` format name.
- Tools read their inputs from 16 `VT350_*` environment variables: `VT350_BLENDER`, `VT350_COLOURS`, `VT350_DOCS`,
  `VT350_EXTRA`, `VT350_GROUPS`, `VT350_HEAVY_FACES`, `VT350_INDEX_FORCE`, `VT350_INDEX_MODELS`, `VT350_MODEL`,
  `VT350_RENDER_OUT`, `VT350_REPO`, `VT350_RESERVE_MB`, `VT350_WORK`, `VT350_WORKER_DOC_MB`, `VT350_WORKER_MB`,
  `VT350_WORKERS`. **The rule for these (agreed 2026-11-16):** a platform input has a neutral name that says what
  it is (a model path, an output folder, a colour map), and the printer passes its own values in. The printer's
  names stay on the printer's side: its launchers, passes and values. New inputs follow the rule from the start
  (`RENDER_STANDINS`, `FREECAD_APPIMAGE`, `PASS_GUI_NOTICE`); these 16 get renamed with #125 and the values-file moves, not piecemeal.
- **A GUI pass shows its outcome** (`freecad/outcome.py`, vt350#280). When `litelib.Pass` ends a GUI run, it shows
  SAVED (each file and its size) or NOT SAVED (the first 5 failed checks) in a message box and the Report view, with
  the log's path. The box waits for a click. For an unattended GUI run (an agent, a script) set
  `PASS_GUI_NOTICE=report` (Report view only) or `none` (the log only). Headless runs are unchanged. The log's lines
  are the same as before.
- **A saved pass runs the printer's after-save hook** (`freecad/aftersave.py`, vt350#383 AC5). After the SAVED
  lines, `litelib.Pass.finish` starts `pass_after_save` (above), or else an executable file named `after-save` next to
  the pass script, with the saved files' paths as arguments. It runs detached, in its own session, with its output in
  `<work>/logs/<pass>.after-save.log`, so FreeCAD ends when the pass does and a failing hook never touches the saved
  model. No hook: the log is as before. The VT350's hook is `cad/passes/after-save` (it pushes to fc-viewer). By
  hand: run the hook with the saved model's path.
- `parts/check-printed.py` names this repository (`THIS_REPO`) and its licence.
- The default paths in the tables above are the VT350's folders.

Phase 3 replaces these with one printer description file that each tool reads.
