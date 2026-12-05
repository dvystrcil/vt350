# vt350#54/#357: STLs for a Blender look at the channel: the carriage with the bare-core channel (Ø3.5) cut, the bundle, the jacket
# above the clip, and the parts around (head carried). Writes three part sets (solid carriage / ghost carriage / head on).
import FreeCAD, Part, Mesh, MeshPart, json, os
V = FreeCAD.Vector; S = os.environ.get("BEACON_CORD_OUT", os.path.expanduser("~/.cache/vt350/beacon_cord"))
P = [V(*p) for p in json.load(open(S + "/band_bare.json"))["path"]]
def tube(pts, r):
    segs = []
    for a, b in zip(pts[:-1], pts[1:]):
        L = (b - a).Length
        if L < 1e-6: continue
        segs.append(Part.makeCylinder(r, L, a, b - a)); segs.append(Part.makeSphere(r, b))
    return Part.makeCompound(segs)
pts = P[::2] + [P[-1]]
chan = tube(pts, 1.75); cord = tube(pts, 1.5)
clip = V(-282.0, 252.0, 470.0)
jacket = Part.makeCylinder(2.55, 45, clip, V(0, 0, 1))
clipbody = Part.makeCylinder(4.5, 8, clip + V(0, 0, -2), V(0, 0, 1)).cut(Part.makeCylinder(2.6, 8, clip + V(0, 0, -2), V(0, 0, 1)))
loc = Part.Shape(); loc.read(S + "/local.brep"); J = json.load(open(S + "/local.json"))
bea = Part.Shape(); bea.read(S + "/beacon.brep")
T = V(3.42, 277.72, -0.315)
hd = Part.Shape(); hd.read(S + "/head3.brep"); H = json.load(open(S + "/head3.json"))
heads = []
for s, l in zip(hd.childShapes(), H["labels"]):
    if any(k in l for k in ("Dock", "slot 3+4 pair", "pair hanger")): continue
    s = s.copy(); s.translate(T); heads.append(s)
head = Part.makeCompound(heads)
ROLE = {"COMPOUND": "printed", "MGN_12_H_CARRAGE v1": "brushed_steel", "MGN12-400mm v002": "brushed_steel",
        "Carbonara CF X beam 20x20 430": "black_plastic", "GT2": "belt", "MadMax": "copper"}
def role(l):
    for k, v in ROLE.items():
        if l.startswith(k): return v
    return "hardware"
def save(sh, d, name, label, r, items):
    if sh.isNull() or not sh.Solids and sh.Volume < 1e-3: print("EXPORT skip", label); return
    m = MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.05, AngularDeflection=0.25)
    m.write(os.path.join(d, name + ".stl")); items.append({"file": name + ".stl", "label": label, "role": r})
car = [s for s, l in zip(loc.childShapes(), J["labels"]) if l == "COMPOUND"][0]
car_cut = car.cut(chan)
print("EXPORT channel cut from carriage:", round(car.Volume - car_cut.Volume, 1), "mm3")
for setname, carrole, with_head in (("solid", "printed", False), ("ghost", "before", False), ("head", "printed", True)):
    d = S + "/r3d_" + setname; os.makedirs(d, exist_ok=True); items = []
    for i, (s, l) in enumerate(zip(loc.childShapes(), J["labels"])):
        if l == "COMPOUND": save(car_cut, d, "carriage", "carriage (channel cut)", carrole, items)
        elif l.startswith(("Carbonara", "MGN12-400")):
            box = Part.makeBox(90, 40, 40, V(-300, 260, 425)); save(s.common(box), d, f"p{i}", l, role(l), items)
        elif l.startswith("GT2"):
            box = Part.makeBox(30, 40, 40, V(-305, 245, 425)); c = s.common(box)
            if c.Volume > 1: save(c, d, f"p{i}", l, role(l), items)
        else: save(s, d, f"p{i}", l, role(l), items)
    save(bea, d, "beacon", "Beacon", "board", items)
    save(cord, d, "cord", "bare-core bundle", "cord", items)
    save(jacket, d, "jacket", "cord jacket", "jacket", items)
    save(clipbody, d, "clip", "clip (stand-in)", "accent", items)
    if with_head: save(head, d, "head", "carried head", "before", items)
    json.dump(items, open(d + "/parts.json", "w"), indent=1)
print("EXPORT done")
