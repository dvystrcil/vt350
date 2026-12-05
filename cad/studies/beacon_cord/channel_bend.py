"""vt350#54/#357: tightest bend along a path json (3-point circle over 1, 2 and 3 mm chords)."""
import json, sys, numpy as np
for f in sys.argv[1:]:
    Q = np.array(json.load(open(f))["path"])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.arange(0, s[-1], 0.5)
    Q = np.array([np.interp(t, s, Q[:, i]) for i in range(3)]).T
    out = []
    for span in (2, 4, 6):   # chord half-length span*0.5 mm
        Rs = []
        for i in range(span, len(Q) - span):
            a, b, c = Q[i - span], Q[i], Q[i + span]
            A, B, C = np.linalg.norm(b - c), np.linalg.norm(a - c), np.linalg.norm(a - b)
            ar = np.linalg.norm(np.cross(b - a, c - a)) / 2
            Rs.append(A * B * C / (4 * ar) if ar > 1e-9 else 1e9)
        Rs = np.array(Rs); i = Rs.argmin() + span
        out.append(f"over {span}mm: R {Rs.min():.1f} at Z {Q[i, 2]:.1f} X {Q[i, 0]:.1f}")
    print(f.split("/")[-1], "|", " ; ".join(out))
