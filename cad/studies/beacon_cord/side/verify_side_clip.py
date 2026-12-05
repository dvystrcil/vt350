"""vt350#54: the left arm pick re-checked with the clip where the side-standoff route puts it (X -283, Y 239.5, Z 468;
was X -282, Y 252, Z 470). Same rod model and poses as verify_pick.py; writes logs/beacon_cord_pick_sideclip.log."""
import os, sys
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import route as r
r.CLIP_XY[:] = [-283.0, 239.5]
NAME = "loop X -450.0 left, Z 610, arm 240, clip Z 470"
d = dict([x for x in r.designs("outboard") if x["name"] == NAME][0]); d["clip_x"] = -283.0; d["clip_z"] = 468.0
OUT = os.path.join(r.CAD, "data", "logs", "beacon_cord_pick_sideclip.log")
if __name__ == "__main__":
    lines = [f"pick, side-standoff clip (X -283, Y 239.5, Z 468): {d}"]
    with Pool(10) as p:
        b34 = dict(p.map(r.bundle_walk, [(s, 34.0) for s in range(1, 6)]))
        for s in b34:
            for w in b34[s]["walk"]:
                if w.get("ok"): w["X"] = np.array(w["X"])
        for EI in r.EI_C:
            res = dict((s, w) for (_, s, _), w in p.map(r.cord_walk, [(d, s, 34.0, EI) for s in range(1, 6)]))
            v = r.score(d, res, b34)
            lines.append(f"EI {EI:.0f}: {'PASS' if v['passes'] else 'fail'}  R body {v['minR_body']:.1f}  clip {v['minR_clip']:.1f}  "
                         f"gap active {v['gap_active']:.1f}  parked {v['gap_parked']:.1f}  L {v['L'][0]:.0f}..{v['L'][1]:.0f}  at {v['at']}")
    open(OUT, "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
