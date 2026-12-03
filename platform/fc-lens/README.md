# fc-lens: model previews in a self-hosted Ondsel Lens

**fc-lens** is our name for a self-hosted [Ondsel Lens](https://github.com/FreeCAD/Ondsel-Server) (AGPL-3.0), a web
app that shows CAD models in the browser: colours, the assembly tree (expand a group, hide or show any part with its
eye icon) and a version list per file. "fc-lens", not "lens": too many apps are called Lens.

We use it for two things:

- **Quick edits**: each change to a set of parts is pushed as the next revision of the same file, so its version list
  is the history (before, after, after again).
- **Assemblies**: how parts mount together, by expanding the tree and hiding parts one at a time.

It does not replace the render tables, drawings or the public pages: no exploded views, no sections, no
side-by-side. Nothing here is public: an instance is private to its accounts, and a set may hold parts we may not
share (the printer's licence rules), so never make a public share link of a pushed set.

## The tools

| File | What it does | Runs with |
|---|---|---|
| `step_export.py` | A named set of a model's parts (from the printer's sets file) as one coloured STEP, one App::Part per group | FreeCAD GUI, headless under `xvfb-run` |
| `fclens.py` | `push`: the STEP as a new file + model, or as the next revision of one pushed before under the same name; `list`: the names pushed, with links. The ids live in a state file per instance | `python3`, no packages |
| `test_fclens.py` | `fclens.py` against a fake backend | `python3` (CI) |

## Running them by hand

```bash
APP=/home/dan/FreeCAD/FreeCAD_26.3rc2-Linux-x86_64.AppImage
export FC_LENS_URL=http://localhost:3030 FC_LENS_EMAIL=admin@local.test \
       FC_LENS_PASSWORD_FILE=~/.local/share/ondsel-lens/admin-password.txt \
       FC_LENS_STATE=~/Documents/VT350/lens/fc-lens-state.json

# 1. export a set (about 2 min for a 48 MB model)
FC_LENS_SRC=~/Documents/VT350/vt350-lite-87.FCStd FC_LENS_SETS=cad/data/fc-lens-sets.json \
  FC_LENS_SET=docks-1-2 FC_LENS_OUT=~/Documents/VT350/lens/docks-1-2.step \
  xvfb-run -a $APP platform/fc-lens/step_export.py              # "fc-lens-export: OK <n> parts -> ..."

# 2. push it: the first push of a name makes the model, each later one is its next revision
python3 platform/fc-lens/fclens.py push docks-1-2 ~/Documents/VT350/lens/docks-1-2.step -m "lite-87"
                                                                # "fc-lens: OK docks-1-2 revision 1: <link>"
python3 platform/fc-lens/fclens.py list                         # the names and their links
```

## What we learned setting it up (2026-12-02)

- **Feed it STEP, not FCStd.** The Lens worker is FreeCAD 1.0.x in a container; our models are saved by 26.3, and
  an FCStd whose parts are App::Links into other documents needs Lens's paid tier. A STEP keeps colours and the
  object tree.
- **A STEP gets no server work: the browser meshes it.** The model is "ready" the moment it is uploaded, and the
  viewer converts the whole file in the visitor's browser. Keep sets small: a 9 MB dock set opens at once; a 110 MB
  set with a full toolhead (its boards and the Orbiter are most of it) is slow, and never drew in a headless browser
  with software WebGL.
- **A carriage copy hides inside slot 1's dock group** on the VT350 (an App::Part named "Carriage..."), 34k faces:
  `skip_containers` leaves it out.
- **Lens's pinned MongoDB 8.0.23 will not start on Linux kernels 6.19 and newer** (SERVER-121912). Run a later 8.0
  (8.0.38 works) with a compose override file.
- **Its KiCad library download is about 5 GB**: `KICAD_ENABLED=false` in its `.env` skips it.
- **Lens refuses two files of one name in a directory**, so a pushed file is named after its set (`docks-1-2.step`),
  not after the local STEP (which may carry a model number).
- **The admin password is generated once** and printed in the backend's log when the admin user is created (or
  set `DEFAULT_ADMIN_PASSWORD`).
