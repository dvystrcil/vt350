# Batch-lane self-test, run daily by the homelab lane canary (homelab#2012): proves a `gpu-batch-submit.py freecad`
# job runs, sizes and reports. Runs under freecadcmd (or plain python3); touches no model. Env:
#   LANE_ALLOC_MB  memory to allocate and touch (default 0); past the job's --memory the job is OOM-killed
#   LANE_SLEEP_S   seconds to hold it before finishing (default 0), so two jobs can be seen Running at once
# Writes $GPU_BATCH_OUT/selftest.txt and prints "lane-selftest: OK" last.
import os, socket, sys, time

out = os.environ.get("GPU_BATCH_OUT", ".")
mb = int(os.environ.get("LANE_ALLOC_MB", "0"))
secs = int(os.environ.get("LANE_SLEEP_S", "0"))


def cgroup_max():
    try:
        return open("/sys/fs/cgroup/memory.max").read().strip()
    except OSError:
        return "unknown"


started = time.time()
held = []
for _ in range(mb // 64):
    held.append(b"\x01" * (64 << 20))          # bytes of 1s: every page is touched, so it counts against the limit
print(f"lane-selftest: holding {len(held) * 64} MB, cgroup memory.max {cgroup_max()}", flush=True)
time.sleep(secs)
with open(os.path.join(out, "selftest.txt"), "w") as f:
    f.write(f"host {socket.gethostname()}\nheld_mb {len(held) * 64}\nmemory_max {cgroup_max()}\n"
            f"started {started:.0f}\nfinished {time.time():.0f}\n")
print("lane-selftest: OK", flush=True)
sys.stdout.flush()
os._exit(0)
