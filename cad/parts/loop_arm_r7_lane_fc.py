# SPDX-FileCopyrightText: 2026 Daniel Vystrcil
# SPDX-License-Identifier: GPL-3.0-or-later
# vt350#312: loop_arm_r7_run.sh on the cluster's batch lane, all five slots in one job (nothing runs on the laptop):
#   cad/parts/loop_arm_r7_lane.sh dvystrcil/vt350#<n>       # submits HEAD; the result comes back as a comment there
# The lane runs one script under freecadcmd and puts its inputs in one flat folder, so this lays r6's STEPs out per slot
# again, runs loop_arm_r7_run.sh there and leaves r7/slot<N>/ and the logs in the job's out/. Ends "loop_arm_r7 lane: OK".
import glob, os, shutil, subprocess, sys, tempfile

repo, src, out = (os.environ[k] for k in ("VT350_REPO", "GPU_BATCH_IN", "GPU_BATCH_OUT"))
tmp = tempfile.mkdtemp(); base = os.path.join(tmp, "base"); slots = set()
for f in glob.glob(os.path.join(src, "slot*_loop_arm_*.step")):
    s, n = os.path.basename(f).split("_", 1); slots.add(s[4:]); d = os.path.join(base, "r6", s)
    os.makedirs(d, exist_ok=True); os.symlink(f, os.path.join(d, n))
os.makedirs(os.path.join(out, "r7"), exist_ok=True); os.symlink(os.path.join(out, "r7"), os.path.join(base, "r7"))
app = os.path.join(tmp, "app")                                   # loop_arm_r7_run.sh calls "<AppImage> freecadcmd <script>"
with open(app, "w") as f: f.write('#!/bin/bash\nexec "$@"\n')
os.chmod(app, 0o755)
env = dict(os.environ, LOOP_ARM_BASE=base, FREECAD_APPIMAGE=app, JOBS=os.environ.get("VT350_WORKERS", "6"))
rc = subprocess.run(["bash", os.path.join(repo, "cad/parts/loop_arm_r7_run.sh"), *sorted(slots)], env=env).returncode if slots else 2
for f in glob.glob(os.path.join(repo, "cad/data/logs/loop_arm_r7_slot*.log")):
    shutil.copy(f, out)
    for l in open(f):
        if l.startswith(("FAIL", "Traceback")) or "Error" in l: print(os.path.basename(f), l.rstrip())
print("loop_arm_r7 lane: " + ("OK" if rc == 0 and len(slots) == 5 else f"FAILED (rc {rc}, slots {sorted(slots)})"))
shutil.rmtree(tmp)                                                # its r7 is a link: the results in out/ stay
sys.stdout.flush(); os._exit(rc)
