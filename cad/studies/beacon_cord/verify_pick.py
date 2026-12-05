"""vt350#54: verify one Beacon arm design (default: the left pick) at step 34 for both cord EIs, and dump the cord and
the active bundle at the worst poses for drawing (route_draw.py).
    python3 cad/studies/beacon_cord/verify_pick.py ["<design name from the outboard search>"]"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route as r
NAME = sys.argv[1] if len(sys.argv) > 1 else "loop X -450.0 left, Z 610, arm 240, clip Z 470"
OUT = os.path.join(r.CAD, "data", "logs", "beacon_cord_pick.log")
d = [x for x in r.designs("outboard") if x["name"] == NAME][0]
lines, dump = [f"pick: {d}"], {}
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
        if EI == r.EI_C[0]:
            for k in ("gap_active", "minR_clip", "minR_body"):
                slot, lock = v["at"][k][0], v["at"][k][-1]
                i = [j for j, c in enumerate(res[slot]) if c["ok"] and c["lock"][:2] == lock][0]
                dump[k] = dict(slot=slot, lock=res[slot][i]["lock"], cord=res[slot][i]["X"].tolist(),
                               bundle=b34[slot]["walk"][i]["X"].tolist() if b34[slot]["walk"][i].get("ok") else None)
            Ls = [(c["L"], s, c["lock"]) for s in res for c in res[s] if c["ok"]]
            for tag, (L, s, lock) in (("L_min", min(Ls)), ("L_max", max(Ls))):
                i = [j for j, c in enumerate(res[s]) if c["ok"] and c["lock"] == lock][0]
                dump[tag] = dict(slot=s, lock=lock, L=L, cord=res[s][i]["X"].tolist(), bundle=b34[s]["walk"][i]["X"].tolist())
            dump["parked"] = {s: b34[s]["parked"]["X"] for s in b34}
json.dump(dict(design=d, poses=dump), open(os.path.join(r.CAD, "data", "beacon_cord_pick.json"), "w"), default=lambda o: o.tolist())
open(OUT, "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
