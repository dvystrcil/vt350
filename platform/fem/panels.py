# SPDX-License-Identifier: GPL-3.0-or-later
"""Shear panels for the frame beam model (vt350#322, #331). Plain python3 (stdlib).

A flat sheet screwed to a rectangle of frame bars stops the rectangle racking (turning into a parallelogram). The
beam model takes that as two crossed diagonal braces per bay, with the axial stiffness that gives the bay the same
racking stiffness as the sheet and its screws together:

  - the sheet in shear: a bay w wide and h high (w along the racking force) moves F h / (G t w) under a force F at its
    top edge, so K_sheet = G t w / h;
  - the screws: the sheet's edges carry an even shear flow q = F / w; each screw (pitch p) takes q p and slips q p / k_s.
    The two edges along the force add 2 q p / k_s to the drift; the two edges across it slip the same and turn the
    sheet, adding 2 q p / k_s * h / w. So K_screws = w k_s / (2 p (1 + h / w));
  - in series: K = 1 / (1 / K_sheet + 1 / K_screws);
  - two diagonals of length L at angle theta to the force (cos theta = w / L), one in tension, one in compression:
    K = 2 (E A / L) cos^2 theta, so each diagonal's area is A = K L / (2 E cos^2 theta).

The screw stiffness k_s is Huth's fastener flexibility (H. Huth, "Influence of fastener flexibility on the prediction
of load transfer and fatigue life for multiple-row joints", ASTM STP 927, 1986): for two sheets t1, t2 joined in
single shear (n = 1) by a fastener of diameter d,
    C = ((t1 + t2) / (2 d))^a * (b / n) * (1/(t1 E1) + 1/(n t2 E2) + 1/(2 t1 E3) + 1/(2 n t2 E3)),  k_s = 1 / C,
with a = 2/3, b = 3.0 for bolted metal joints (E3: the fastener's modulus). Its constants are for metal sheets; for a
plastic sheet it's an estimate, and creep makes a plastic sheet's screws looser over time.
"""
import math


def huth_k(d, t1, E1, t2, E2, E3, n=1, a=2.0 / 3.0, b=3.0):
    """A fastener's shear stiffness, N/mm (Huth 1986). mm, MPa."""
    c = ((t1 + t2) / (2.0 * d)) ** a * (b / n) * (1 / (t1 * E1) + 1 / (n * t2 * E2) + 1 / (2 * t1 * E3)
                                                   + 1 / (2 * n * t2 * E3))
    return 1.0 / c


def sheet_k(G, t, w, h):
    """A bay's racking stiffness from the sheet's shear alone, N/mm."""
    return G * t * w / h


def screws_k(k_s, p, w, h):
    """A bay's racking stiffness from its edge screws' slip alone, N/mm (screws every p along all four edges)."""
    return w * k_s / (2.0 * p * (1.0 + h / w))


def bay_k(G, t, w, h, k_s, p):
    """The sheet and its screws in series, N/mm."""
    return 1.0 / (1.0 / sheet_k(G, t, w, h) + 1.0 / screws_k(k_s, p, w, h))


def brace_area(K, w, h, E):
    """Each of the two crossed diagonals' area (mm^2, in a material of modulus E) that gives a w x h bay racking
    stiffness K."""
    L = math.hypot(w, h)
    c = w / L
    return K * L / (2.0 * E * c * c)
