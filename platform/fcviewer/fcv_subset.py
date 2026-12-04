#!/usr/bin/env python3
"""Copy one assembly out of an .FCStd for fc-viewer, with no FreeCAD (vt350#383 AC3).

  fcv_subset.py <subject.json> <model.FCStd> --out-dir DIR --name NAME [--extra a.FCStd:b.FCStd]
      prints the files it wrote, one per line; several make one fc-viewer bundle (fcvpush.py <name> <files>...)

A subject (cad/viewer/fcv/<name>.json) with a "subset" list says what to take from which file:
  {"about": "...", "subset": [
     {"source": "model", "include": ["Left Toolhead", "Dock slot "], "exclude": ["Ebox envelope"]},
     {"source": "ebox", "whole": true}]}
  source   "model" = the lite-N; anything else = the one extra file (the e-box, the EMU) whose name contains it
  include  label prefixes: every object whose Label starts with one is taken, with everything under it
  exclude  label prefixes left out, even under an included group
  whole    the file as it is

What comes along, so fc-viewer draws the parts where they are in the model: the containers above a taken object
(their Group lists cut down to what's taken), an App::Link's target with everything under it (in its own place),
and only the shape and colour files of what's kept. Part paths stay those of the model, so one pass compares with
the next part by part.

This writes a file for fc-viewer, not for FreeCAD: it keeps Document.xml, GuiDocument.xml and the files the kept
objects name, and drops the rest (the thumbnail, the dropped objects' files). It never changes the model, and
reads it with the standard library only: about 25 MB of XML for the printer, a few seconds, no GUI.
"""
import argparse, json, os, shutil, sys, zipfile
import xml.etree.ElementTree as ET

FIXED_DATE = (1980, 1, 1, 0, 0, 0)   # every entry's date: see subset()


def label_of(obj):
    s = obj.find("./Properties/Property[@name='Label']/String")
    return s.get("value", "") if s is not None else ""


def group_of(obj):
    p = obj.find("./Properties/Property[@name='Group']")
    return [l.get("value") for l in p.iter("Link")] if p is not None else []


def link_target(obj):
    """an App::Link's target in this file: <Link value>, <LinkSub value>, or <XLink(Sub) file="" name>"""
    p = obj.find("./Properties/Property[@name='LinkedObject']")
    if p is None: return None
    for el in p.iter():
        if el.tag in ("Link", "LinkSub") and el.get("value"): return el.get("value")
        if el.tag in ("XLink", "XLinkSub") and not el.get("file") and el.get("name"): return el.get("name")
    return None


def subset(src, include, exclude, out):
    """Write out: src cut down to the objects whose Label starts with an include prefix (None: the whole file).
    Returns {"selected": n | "all", "kept": n, "files": n}."""
    if include is None:
        shutil.copyfile(src, out)
        return {"selected": "all", "kept": None, "files": None}
    z = zipfile.ZipFile(src)
    doc = ET.fromstring(z.read("Document.xml"))
    objects, data = doc.find("Objects"), doc.find("ObjectData")
    by_name = {o.get("name"): o for o in data}
    parent = {}
    for o in data:
        for c in group_of(o):
            parent.setdefault(c, o.get("name"))
    excluded = {n for n, o in by_name.items() if any(label_of(o).startswith(p) for p in exclude)}
    picked = [n for n, o in by_name.items() if n not in excluded and any(label_of(o).startswith(p) for p in include)]
    if not picked:
        raise SystemExit(f"fcv-subset: nothing in {os.path.basename(src)} has a label starting with {include}")

    keep = set()
    def take(n):
        if n in keep or n in excluded or n not in by_name: return
        keep.add(n)
        for c in group_of(by_name[n]): take(c)
        t = link_target(by_name[n])
        if t: take(t)
    for n in picked: take(n)
    for n in list(keep):                     # the containers above, for their placements
        p = parent.get(n)
        while p and p not in keep:
            keep.add(p); p = parent.get(p)

    for o in list(objects):
        if o.get("name") not in keep: objects.remove(o)
    for o in list(data):
        if o.get("name") not in keep: data.remove(o); continue
        g = o.find("./Properties/Property[@name='Group']/LinkList")
        if g is not None:
            for l in list(g):
                if l.get("value") not in keep: g.remove(l)
            g.set("count", str(len(g)))
    objects.set("Count", str(len(objects))); data.set("Count", str(len(data)))

    names = set(z.namelist())
    files = {el.get("file") for o in data for el in o.iter() if el.get("file")}
    gui = None
    if "GuiDocument.xml" in names:
        gui = ET.fromstring(z.read("GuiDocument.xml"))
        vpd = gui.find("ViewProviderData")
        if vpd is not None:
            for vp in list(vpd):
                if vp.get("name") not in keep: vpd.remove(vp)
            vpd.set("Count", str(len(vpd)))
            files |= {el.get("file") for vp in vpd for el in vp.iter() if el.get("file")}
    files &= names
    def put(w, name, data):                  # a fixed date: the same cut is the same bytes, so fc-viewer sees no change
        w.writestr(zipfile.ZipInfo(name, date_time=FIXED_DATE), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out, "w") as w:
        put(w, "Document.xml", ET.tostring(doc, encoding="utf-8", xml_declaration=True))
        if gui is not None: put(w, "GuiDocument.xml", ET.tostring(gui, encoding="utf-8", xml_declaration=True))
        for f in sorted(files): put(w, f, z.read(f))
    return {"selected": len(picked), "kept": len(keep), "files": len(files)}


def load_subject(path):
    with open(path) as f:
        parts = json.load(f)["subset"]
    if not isinstance(parts, list) or not parts: raise SystemExit(f"fcv-subset: {path}: \"subset\" must be a list")
    for p in parts:
        if not p.get("source"): raise SystemExit(f"fcv-subset: {path}: every subset entry needs a \"source\"")
        p.setdefault("include", []); p.setdefault("exclude", [])
    return parts


def resolve(source, model, extras):
    if source == "model": return model
    hits = [e for e in extras if source in os.path.basename(e)]
    if len(hits) != 1:
        raise SystemExit(f"fcv-subset: source {source!r} matches {len(hits)} of the extra files {[os.path.basename(e) for e in extras]}")
    return hits[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("subject"); ap.add_argument("model")
    ap.add_argument("--extra", default="", help="':'-separated extra files (the e-box, the EMU)")
    ap.add_argument("--out-dir", required=True); ap.add_argument("--name", required=True)
    a = ap.parse_args(argv)
    extras = [e for e in a.extra.split(":") if e]
    os.makedirs(a.out_dir, exist_ok=True)
    for i, p in enumerate(load_subject(a.subject), 1):
        src = resolve(p["source"], a.model, extras)
        # "model", not lite-N: the names are in a bundle's bytes, and an assembly unchanged by a pass must stay unchanged
        stem = "model" if p["source"] == "model" else os.path.basename(src).removesuffix(".FCStd").removeprefix("vt350-")
        out = os.path.join(a.out_dir, f"{a.name}-{i}-{stem}.FCStd")
        r = subset(src, None if p.get("whole") else p["include"], p["exclude"], out)
        what = "the whole file" if r["selected"] == "all" else f"{r['selected']} picked, {r['kept']} objects"
        print(f"fcv-subset: {os.path.basename(src)}: {what}, {os.path.getsize(out) / 1e6:.1f} MB -> {out}", file=sys.stderr)
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
