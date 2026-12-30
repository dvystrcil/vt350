# AGENTS.md: notes for AI coding tools working in this repo

Read by Claude Code (through `CLAUDE.md`), opencode, Cursor, Codex and others. Everything here also works by hand:
the owner must be able to run every tool without an AI (#122, the manual-run contract). This file points to the docs;
it doesn't repeat them, so they can't drift apart.

## What's where

- **Two kinds of code live here (#122).** `platform/` is the generic tooling: it would work unchanged for another
  printer, given that printer's data. Everything else is the VT350's own data, passes and documents. Put anything
  new deliberately on one side. Platform code reads printer data; it never imports printer code.
- **Platform inputs get neutral names** (`RENDER_STANDINS`, `FREECAD_APPIMAGE`), and the printer passes its values
  in. Don't add a `VT350_*` input to `platform/`. The 16 that remain are listed in `platform/README.md`.
- **Where to look first:**
  - `notes/scripts.md`: what to run, when, and how (the "what do I type" page).
  - `cad/README.md`: the model files and every `lite-N` pass, what it changed and what it found.
  - `platform/README.md`: the generic tools and how to run them by hand.
  - `platform/freecad/LESSONS.md`: what we've learned about FreeCAD. **Read it before FreeCAD work**, and add to it
    the day you learn something, in the same branch.
  - `notes/status.md`: the current state of the build.

- **The print chain is in [fc-print-preflight](https://github.com/dvystrcil/fc-print-preflight), checked out beside this repository.** A script puts
  `platform/freecad` on its path and says `import preflight` before the first module of the chain (`teardrop`, `meshcheck`, `print_preflight.chain`...).
  `platform/chain/preflight-release.json` names the release we expect (`expects`). Need a newer one? Change it there.
- **Nothing of Print Preflight is kept here,** not even one file of it: `platform/freecad/test_preflight.py` fails if it is. Change the code in its own repository.

## The model

- The FreeCAD models are **not in git** (100+ MB). They live in `~/Documents/VT350/`. The newest `vt350-lite-N.FCStd`
  is the working copy. `vt350-good.FCStd` is the untouched original: never save over it.
- **Every model change is a pass:** a script in `cad/passes/` that reads `lite-N` and saves a new `lite-(N+1)`,
  and **refuses to save** if any of its checks fails. Model it on the newest pass, using `platform/freecad/litelib.py`.
  - Run it headless first (`$APP freecadcmd <pass>`): that's a **dry run** and never saves.
  - Only a GUI run saves (`$APP <pass>`), because colours and visibility live in the GUI.
  - Back up before (`cad/backup-models.sh --verify`), and run `python3 cad/scripts/refresh.py N` after.
  - Add the pass's row to `cad/README.md`, and a sentence to `notes/status.md`.
  - A saved pass pushes itself to fc-viewer (`cad/passes/after-save`): paste `~/Documents/VT350/fcv/lite-N-links.md`
    (each name's link and its compare to the revision before) into the pass's PR.
  - If the pass changed parts the public pages show (`cad/viewer/pages/`), offer to refresh them (skill `public-pages`).
- Show a design change to the owner (renders under `~/Documents/VT350/renders/`) before treating it as final.

## Printed parts

- **Read [the print rules](https://github.com/dvystrcil/fc-print-preflight/blob/main/PRINT-RULES.md) before you shape a part**, and `parts/printed/README.md` for the VT350's own
  rules. Print direction against load, bed chamfers, shallow teardrops, walls in whole lines, fits.
- **Bringing an older part up to those rules** goes one part at a time, from `parts/printed/RULES-STATUS.md`. Every
  changed face gets a reason. Fits and mating faces stay as they are unless the owner approves. Upstream parts stay
  untouched.
- **A new printed part is built as an editable history** (owner 2026-12-04): a parameter sheet, fully constrained
  sketches driven by it and PartDesign pads/pockets, with `fc-print-preflight/print_preflight/chain/paramdoc.py`; print preparation
  (teardrops, print chamfers, the cast rounds) is baked onto the result outside the tree. The saved `.FCStd` is then
  something the owner can edit by hand, and the part's script re-checks an edited file. An existing part built as
  plain solids (`cad/studies/*_fc.py`, `parts/printed/`) is converted when it is next changed. The printer model's
  passes (`cad/passes/`) are not parts and stay as they are.
- **Every print support must come out safely by hand** (owner 2026-12-21): nothing smaller than needle-nose pliers can
  get at. A solid grip outside the part, room for a jaw on both sides, a straight way out; check it in the script
  (`cad/parts/loop_arm_r7_bracket_fc.py`).

## Working rules

- Branch, then open a **draft** PR. Mark it ready (`gh pr ready`) only when it's finished and every check is green.
  Never merge your own PR.
- Tests: the plain-python `test_*.py` files run in CI (`.github/workflows/`). The `*_fc.py` tests need FreeCAD:
  `$APP freecadcmd $PWD/<test>`.
- `result.json` at the repo root is a local slicer leftover: never commit it.
- Licensing is REUSE (`REUSE.toml`): our own work is GPL-3.0-or-later; third-party folders keep their own licences.
- Give FreeCAD scripts distinctive file names (a GUI script named `build.py` never runs; see `LESSONS.md`).

## Skills

Task recipes for Claude Code are in `.claude/skills/`. They point to the docs above; any tool or person can follow
them by reading the file.

- `freecad-standins`: make a FreeCAD model faster to open with stand-ins, and keep renders showing the real parts;
  make it smaller by turning copies into App::Links (`platform/freecad/dupes.py`).
- `public-pages`: rebuild the public toolhead / printer pages (turntable of Cycles renders, live 3D viewer) from a new
  lite-N, preview privately, publish with the big files as release assets (`cad/viewer/pages.py release <name>`).
