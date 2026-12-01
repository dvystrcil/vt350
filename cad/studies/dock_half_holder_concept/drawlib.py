# vt350#330: drafting helpers for the dock concept sheets (SVG in mm, v up): sections, leaders, balloons, cut lines,
# dimensions, and a hidden-line view pipeline's drawing side. Used by onepiece_drawing.py; the pair's sheet can use it.
import math


def path(wires, f):
    return " ".join("M" + " L".join(f"{u:.3f},{-v:.3f}" for u, v in (f(p) for p in w)) + " Z" for w in wires)
def poly(w, f): return "M" + " L".join(f"{u:.3f},{-v:.3f}" for u, v in (f(p) for p in w))
class View:
    def __init__(s, u0, u1, v0, v1, scale=5.4): s.b = (u0, u1, v0, v1); s.el = []; s.k = scale
    def add(s, x): s.el.append(x)
    def svg(s, title, sub):
        u0, u1, v0, v1 = s.b
        return (f'<figure><svg viewBox="{u0:.1f} {-v1:.1f} {u1 - u0:.1f} {v1 - v0:.1f}" role="img" aria-label="{title}" style="width:{(u1 - u0) * s.k:.0f}px">'
                + "".join(s.el) + f'</svg><figcaption><b>{title}</b><span>{sub}</span></figcaption></figure>')
def sect(wires, f, cls): return f'<path class="{cls}" fill-rule="evenodd" d="{path(wires, f)}"/>' if wires else ""
def text(u, v, t, anchor="start", cls="lbl"): return f'<text class="{cls}" x="{u:.2f}" y="{-v:.2f}" text-anchor="{anchor}">{t}</text>'
def lead(u, v, tu, tv, t, anchor="start"):
    return (f'<path class="lead" d="M{tu:.2f},{-tv:.2f} L{u:.2f},{-v:.2f}"/><circle class="dot" cx="{u:.2f}" cy="{-v:.2f}" r="0.55"/>'
            + text(tu + (0.8 if anchor == "start" else -0.8), tv - 0.9, t, anchor))
def ball(u, v, tu, tv, n):
    return (f'<path class="lead" d="M{tu:.2f},{-tv:.2f} L{u:.2f},{-v:.2f}"/><circle class="dot" cx="{u:.2f}" cy="{-v:.2f}" r="0.55"/>'
            f'<circle class="ball" cx="{tu:.2f}" cy="{-tv:.2f}" r="3.2"/>' + text(tu, tv - 1.3, str(n), "middle", "bn"))
def cutline(a, b, name, arrow):
    (u0, v0), (u1, v1) = a, b; du, dv = arrow
    s = f'<path class="cut" d="M{u0:.2f},{-v0:.2f} L{u1:.2f},{-v1:.2f}"/>'
    for (u, v) in (a, b):
        s += f'<path class="cutend" d="M{u:.2f},{-v:.2f} L{u + du * 5:.2f},{-(v + dv * 5):.2f}"/>'
        s += f'<path class="arrow" d="M{u + du * 5:.2f},{-(v + dv * 5):.2f} l{-du * 2 - dv * 1:.2f},{dv * 2 - du * 1:.2f} l{dv * 2:.2f},{du * 2:.2f} Z"/>'
        s += text(u + du * 8.5, v + dv * 8.5 - 1.2, name, "middle", "cutname")
    return s
def dim(a, b, off, t, horiz=True):
    (ua, va), (ub, vb) = a, b
    if horiz:
        y = off; s = f'<path class="ext" d="M{ua:.2f},{-va:.2f} L{ua:.2f},{-y:.2f} M{ub:.2f},{-vb:.2f} L{ub:.2f},{-y:.2f}"/>'
        s += f'<path class="dimln" d="M{min(ua, ub) - 4:.2f},{-y:.2f} L{max(ua, ub) + 4:.2f},{-y:.2f}"/>'
        s += f'<path class="arrow" d="M{min(ua, ub):.2f},{-y:.2f} l-2,-0.6 l0,1.2 Z M{max(ua, ub):.2f},{-y:.2f} l2,-0.6 l0,1.2 Z"/>'
        return s + text(max(ua, ub) + 5, y - 1.1, t, "start", "dimtx")
    x = off; s = f'<path class="ext" d="M{ua:.2f},{-va:.2f} L{x:.2f},{-va:.2f} M{ub:.2f},{-vb:.2f} L{x:.2f},{-vb:.2f}"/>'
    s += f'<path class="dimln" d="M{x:.2f},{-va:.2f} L{x:.2f},{-vb:.2f}"/>'
    s += f'<path class="arrow" d="M{x:.2f},{-min(va, vb):.2f} l-0.6,2 l1.2,0 Z M{x:.2f},{-max(va, vb):.2f} l-0.6,-2 l1.2,0 Z"/>'
    return s + text(x + 1.5, (va + vb) / 2 - 1.1, t, "start", "dimtx")


def qdimv(u, va, vb, x, t):
    """vertical dimension from (u, va) to (u, vb), its line at x"""
    s_ = f'<path class="ext" d="M{u:.2f},{-va:.2f} L{x:.2f},{-va:.2f} M{u:.2f},{-vb:.2f} L{x:.2f},{-vb:.2f}"/>'
    s_ += f'<path class="dimln" d="M{x:.2f},{-va:.2f} L{x:.2f},{-vb:.2f}"/>'
    s_ += f'<path class="arrow" d="M{x:.2f},{-min(va, vb):.2f} l-0.6,-2 l1.2,0 Z M{x:.2f},{-max(va, vb):.2f} l-0.6,2 l1.2,0 Z"/>'
    return s_ + f'<text class="dimtx" transform="translate({x - 1.2:.2f},{-(va + vb) / 2:.2f}) rotate(-90)" text-anchor="middle">{t}</text>'




def bedmark(u0, v0, u1, v1):
    """the print bed: a heavy accent line with ticks on the bed face (owner's convention for vt350 drawings)"""
    n = max(2, int(math.hypot(u1 - u0, v1 - v0) / 3))
    s_ = f'<path class="bed" d="M{u0:.2f},{-v0:.2f} L{u1:.2f},{-v1:.2f}"/>'
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n; v = v0 + (v1 - v0) * k / n
        s_ += f'<path class="bedh" d="M{u:.2f},{-v:.2f} l-2.2,-2.2"/>'
    return s_
