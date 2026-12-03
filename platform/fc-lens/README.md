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

## The instance

fc-lens runs in the homelab cluster, LAN only (https://github.com/dvystrcil/homelab/issues/2765):

| | |
|---|---|
| Web app | https://fc-lens.sirddail.net |
| API | https://fc-lens-api.sirddail.net |
| Account | the admin: email in the cluster Secret `fc-lens/fc-lens-app` (`DEFAULT_ADMIN_EMAIL`), password in `~/.config/fc-lens/password` |
| Deploy | images from [fc-lens-docker](https://github.com/dvystrcil/fc-lens-docker), manifests in [fc-lens](https://github.com/dvystrcil/fc-lens) |

The laptop instance (docker compose) that these tools were first written against is gone. The state files under
`~/Documents/VT350/lens/` hold ids from it and point at nothing: the cluster has its own state file.

## Running them by hand

```bash
APP=/home/dan/FreeCAD/FreeCAD_26.3rc2-Linux-x86_64.AppImage
export FC_LENS_URL=https://fc-lens-api.sirddail.net FC_LENS_WEB=https://fc-lens.sirddail.net \
       FC_LENS_EMAIL="$(kubectl -n fc-lens get secret fc-lens-app -o jsonpath='{.data.DEFAULT_ADMIN_EMAIL}' | base64 -d)" \
       FC_LENS_PASSWORD_FILE=$HOME/.config/fc-lens/password \
       FC_LENS_STATE=$HOME/.config/fc-lens/cluster-state.json

# 1. export a set (about 2 min for a 48 MB model)
FC_LENS_SRC=~/Documents/VT350/vt350-lite-87.FCStd FC_LENS_SETS=cad/data/fc-lens-sets.json \
  FC_LENS_SET=docks-1-2 FC_LENS_OUT=~/Documents/VT350/lens/docks-1-2.step \
  xvfb-run -a $APP platform/fc-lens/step_export.py              # "fc-lens-export: OK <n> parts -> ..."

# 2. push it: the first push of a name makes the model, each later one is its next revision
python3 platform/fc-lens/fclens.py push docks-1-2 ~/Documents/VT350/lens/docks-1-2.step -m "lite-87"
                                                                # "fc-lens: OK docks-1-2 revision 1: <link>"
python3 platform/fc-lens/fclens.py list                         # the names and their links
```

- `FC_LENS_WEB` is needed: without it the printed links assume the API host with port 3000 (the compose layout).
- `FC_LENS_STATE` is per instance. Reusing another instance's file sends revisions to model ids that don't exist.

## From inside the CAD app: the Ondsel Lens addon

The [Ondsel Lens addon](https://github.com/FreeCAD/Ondsel-Lens-Addon) is a client for opening and saving files on a
Lens server from the app's own window (its "Ondsel Lens" tab, Ctrl-L), with workspaces and version history. It
complements the tools above: they push exported STEP sets from scripts; the addon is for hands-on work on a file.

1. Addon Manager, install **Ondsel-Lens**, restart. It needs the Python packages `pyjwt`, `requests` and `tzlocal`
   (the Addon Manager installs them; note `pyjwt`, not `jwt`).
2. Main button, **Manage profiles**, add one named `homelab`: Lens URL `https://fc-lens.sirddail.net`, API URL
   `https://fc-lens-api.sirddail.net`, and the account's email.
3. Pick the profile, **Log in** with the password. The button turns orange; the workspace is "Default (Personal)".

Not yet checked against this instance from the GUI; see the vt350 issue that tracks trying it.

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
- **MongoDB 5.0+ needs a CPU with AVX.** In the cluster, mongod died with SIGILL (exit 132) on a Proxmox VM whose
  CPU type (`x86-64-v2-AES`) hides AVX; it is pinned to AVX nodes by the `homelab/cpu-avx` label.
- **Its KiCad library download is about 5 GB**: `KICAD_ENABLED=false` in its `.env` skips it.
- **Lens refuses two files of one name in a directory**, so a pushed file is named after its set (`docks-1-2.step`),
  not after the local STEP (which may carry a model number).
- **The admin password is generated once** and printed in the backend's log when the admin user is created (or
  set `DEFAULT_ADMIN_PASSWORD`).
