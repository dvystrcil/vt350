#!/usr/bin/env python3
"""A Klipper/Kalico config read as Kalico reads it, with its includes, and the MCU pins it uses (vt350#224).

    import cfgpins
    cfg = cfgpins.load("cad/klipper/printer.cfg")      # cfg.files (include order), cfg.sections (later wins)
    cfgpins.pin_uses(cfg)                              # [PinUse(mcu, pin, where)]
    cfgpins.copy_tree("cad/klipper/printer.cfg", out)  # the config and its includes, same layout, under out

`load` follows every [include] (globs and relative paths as Kalico resolves them), a repeated section's later option
winning. `pin_uses` lists each pin on an [mcu] the config declares; pins on a chip that isn't an MCU
(probe:z_virtual_endstop, a [multi_pin]), macro variables and macro bodies are not pins. [board_pins] aliases are
refused rather than guessed.

Was pinmap.py, which also mapped every pin onto a simulavr atmega644p for the virtual printer. The virtual MCU
(platform/virtualprinter) takes the config's own pin names, so the map went and the loader stayed.

Generic: no printer knowledge. Plain python3, standard library only.
"""
import collections
import glob
import os
import re

PinUse = collections.namedtuple("PinUse", "mcu pin where")

SECTION = re.compile(r"^\[([^\]]+)\]\s*(?:[#;].*)?$")
OPTION = re.compile(r"^([^\s:=#;][^:=]*?)\s*[:=](.*)$")
INLINE_COMMENT = re.compile(r"\s[#;]")


class Config:
    """A config and its includes: files in the order read, and every section's options, later ones winning."""

    def __init__(self):
        self.files = []                  # paths, in include order
        self.sections = {}               # name -> {option: value}


def _strip_comment(value):
    m = INLINE_COMMENT.search(value)
    return value[:m.start()] if m else value


def _read(path, cfg, stack):
    path = os.path.abspath(path)
    if path in stack:
        raise ValueError(f"include loop at {path}")
    cfg.files.append(path)
    section, option = None, None
    with open(path) as f:
        for raw in f.read().splitlines():
            if not raw.strip() or raw.lstrip()[0] in "#;":
                continue
            if raw[0].isspace():         # a continuation line of a multi-line option
                if section is not None and option is not None:
                    cfg.sections[section][option] += "\n" + _strip_comment(raw).strip()
                continue
            m = SECTION.match(raw)
            if m:
                name = m.group(1).strip()
                option = None
                if name.lower().startswith("include "):
                    pattern = os.path.join(os.path.dirname(path), name[len("include "):].strip())
                    found = sorted(glob.glob(pattern))
                    if not found and not glob.has_magic(pattern):
                        raise ValueError(f"{path}: include file {pattern} does not exist")
                    for inc in found:
                        _read(inc, cfg, stack | {path})
                    section = None
                    continue
                section = name
                cfg.sections.setdefault(section, {})
                continue
            m = OPTION.match(raw)
            if m and section is not None:
                option = m.group(1).strip().lower()
                cfg.sections[section][option] = _strip_comment(m.group(2)).strip()


def load(path):
    """The config at path, with its includes."""
    cfg = Config()
    _read(path, cfg, frozenset())
    return cfg


def is_pin_option(option):
    return (option in ("pin", "pins") or option.endswith("_pin") or option.endswith("_pins")) \
        and not option.startswith("variable_")


def split_pin(desc):
    """'^!o2s:PB3' -> ('^!', 'o2s', 'PB3'); no chip -> 'mcu'."""
    desc = desc.strip()
    mods = ""
    while desc and desc[0] in "^~!":
        mods += desc[0]
        desc = desc[1:].strip()
    chip, sep, pin = desc.partition(":")
    if not sep:
        chip, pin = "mcu", chip
    return mods, chip.strip(), "".join(pin.split())


def mcu_names(cfg):
    out = set()
    for name in cfg.sections:
        parts = name.split()
        if parts[0].lower() == "mcu" and len(parts) <= 2:
            out.add(parts[1] if len(parts) == 2 else "mcu")
    return out


def pin_uses(cfg):
    """Every MCU pin the config uses: [PinUse(mcu, pin, where)]."""
    mcus = mcu_names(cfg)
    out = []
    for section, opts in cfg.sections.items():
        if section.split()[0].lower() == "board_pins":
            raise ValueError(f"[{section}]: board_pins aliases aren't supported; write the pins out")
        for option, value in opts.items():
            if not is_pin_option(option) or not value:
                continue
            for desc in value.split(","):
                if not desc.strip():
                    continue
                _, chip, pin = split_pin(desc)
                if chip in mcus:
                    out.append(PinUse(chip, pin, f"[{section}] {option}"))
    return out


def copy_tree(config, out):
    """Copy the config and its includes under out (same layout below their common folder). Returns the copy of
    config."""
    files = load(config).files
    root = os.path.commonpath([os.path.dirname(f) for f in files])
    for path in files:
        dst = os.path.join(out, os.path.relpath(path, root))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(path) as f, open(dst, "w") as g:
            g.write(f.read())
    return os.path.join(out, os.path.relpath(os.path.abspath(config), root))
