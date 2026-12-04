#!/usr/bin/env python3
"""Tests for platform/render/colours.py (#38). Run: python3 platform/render/test_colours.py"""
import importlib.util
import json
import shutil
import tempfile
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PRINTER_RENDER = os.path.join(ROOT, "cad", "render")      # the VT350's colour map + its own exports (vt350#122)
spec = importlib.util.spec_from_file_location("colours", os.path.join(HERE, "colours.py"))
co = importlib.util.module_from_spec(spec)
spec.loader.exec_module(co)

MAP = {
    "roles": {"frame": {"hex": "#8FD5B9", "kind": "paint", "roughness": 0.45},
              "accent": {"hex": "#E8682A", "kind": "plastic", "roughness": 0.65},
              "printed": {"hex": "#ECEAE4", "kind": "plastic", "roughness": 0.65}},
    "rules": [{"role": "frame", "group": "VT Frame|Door Frame", "material": "Alumin"},
              {"role": "accent", "label": r"^\[a\]_"},
              {"role": "printed", "material": "ABS"}],
}


class Match(unittest.TestCase):
    def test_frame_needs_group_and_material(self):
        self.assertEqual(co.role_of(MAP, "2040 (2)", "Trident / 4040-350 VT Frame v12 / Horizontals", "Aluminum-6061-T6"), "frame")
        # a steel screw inside the frame group is not the frame
        self.assertIsNone(co.role_of(MAP, "M5x16", "Trident / 4040-350 VT Frame v12 / Horizontals", "Steel-Generic"))

    def test_first_rule_wins(self):
        # an [a]_ part made of ABS is accent, not printed
        self.assertEqual(co.role_of(MAP, "[a]_Duct-4010-left", "Left Toolhead", "ABS-Generic"), "accent")
        self.assertEqual(co.role_of(MAP, "Top Cap", "Gantry", "ABS-Generic"), "printed")

    def test_no_rule_keeps_the_model_colour(self):
        self.assertIsNone(co.role_of(MAP, "Motor", "Z", "Default"))

    def test_unknown_role_in_a_rule_is_rejected(self):
        bad = dict(MAP, rules=[{"role": "nope", "label": "x"}])
        with self.assertRaises(ValueError):
            co.validate(bad)

    def test_rule_without_a_matcher_is_rejected(self):
        bad = dict(MAP, rules=[{"role": "frame"}])
        with self.assertRaises(ValueError):
            co.validate(bad)


class Colour(unittest.TestCase):
    def test_srgb_hex_to_linear(self):
        self.assertEqual(co.linear("#FFFFFF"), (1.0, 1.0, 1.0))
        self.assertEqual(co.linear("#000000"), (0.0, 0.0, 0.0))
        r, g, b = co.linear("#808080")          # sRGB 0.502 -> linear ~0.216
        self.assertAlmostEqual(r, 0.2158, places=3)

    def test_bad_hex_is_rejected(self):
        with self.assertRaises(ValueError):
            co.linear("8FD5B9")


class TheCommittedMap(unittest.TestCase):
    def test_colours_json_is_valid_and_has_the_chosen_roles(self):
        m = json.load(open(os.path.join(PRINTER_RENDER, "colours.json")))
        co.validate(m)
        self.assertTrue({"frame", "printed", "accent"} <= set(m["roles"]))

    def test_frame_is_the_tentative_ral_6011_render(self):
        # vt350#101: the user chose Prismatic RAL 6011 (Dull Green), product photo #6E8C5B (2026-11-14). The hex is
        # the render albedo that makes the lit front bar render as that photo (#27461F; the scene lightens colours,
        # notes/reference/frame-colour.html); the paint colour stays in the note. Tentative until #102 (AC4).
        frame = json.load(open(os.path.join(PRINTER_RENDER, "colours.json")))["roles"]["frame"]
        self.assertEqual(frame["hex"], "#27461F")
        self.assertIn("#6E8C5B", frame["note"])
        self.assertIn("render albedo", frame["note"])
        self.assertIn("frame-colour.html", frame["note"])
        self.assertIn("Dull Green", frame["note"])
        self.assertIn("Prismatic", frame["note"])
        self.assertIn("TENTATIVE", frame["note"])
        self.assertIn("RAL 6011", frame["note"])
        self.assertIn("issues/102", frame["note"])

    def test_committed_rules_on_real_lite26_labels(self):
        m = co.load()
        frame = "4040-350x350x250 Voron Trident v4 v33 / 4040-350 VT Frame v12 / Horizontals"
        self.assertEqual(co.role_of(m, "2040 (2) (new front)", frame, "Aluminum-6061-T6"), "frame")
        self.assertNotEqual(co.role_of(m, "Dock", frame, "Aluminum-6061-T6"), "frame")  # milled dock, not extrusion
        self.assertEqual(co.role_of(m, "Dock crossbar (placeholder, 2040)", frame, "Aluminum-6061-T6"), "frame")  # user, 2026-11-08
        self.assertEqual(co.role_of(m, "[a]_Duct-4010-left MadMax dock bosses (remix, CC BY-NC-SA 4.0)",
                                    "Left Toolhead", "ABS-Generic"), "accent")
        self.assertEqual(co.role_of(m, "Camera housing front (Printables 305428, public domain)",
                                    "Enclosure extras (lite-16)", "Default"), "accent")       # orange: owner, 2026-11-24
        self.assertEqual(co.role_of(m, "Nozzle offset probe bracket (low, lite-78) (printed ABS, vt350, GPL-3.0-or-later)",
                                    "Nozzle offset probe (lite-78)", "ABS-Generic"), "accent")  # orange: owner, 2026-11-24
        self.assertIsNone(co.role_of(m, "Nocturne lens", "Enclosure extras (lite-16)", "Default"))
        self.assertEqual(co.role_of(m, "GT2 9mm belt, lower (Monolith 2WD)", "4040-350x350x250 Voron Trident v4 v33", "Default"), "belt")
        for lab in ("VC9-JLA", "VT9-RRB", "VT9-FIA001"):
            self.assertEqual(co.role_of(m, lab, "4040-350x350x250 Voron Trident v4 v33 / XY left: _XY_left", "Aluminum-6061-T6"), "monolith")
        for lab in ("695 W5 bearing005", "F695 flanged bearing022", "_MR148ZZ Outer Ring (1)", "_MR148ZZ Ball013"):
            self.assertEqual(co.role_of(m, lab, "x", "Steel-Generic"), "bearing", lab)
        self.assertEqual(co.role_of(m, "D5x36mm pin001", "x", "Steel-Generic"), "hardware")      # #149
        self.assertEqual(co.role_of(m, "backbone-350 v2", "4040-350x350x250 Voron Trident v4 v33", "Steel-Generic"), "backbone")

    def test_committed_rules_on_lite32_toolhead(self):
        # vt350#19 (user, 2026-11-14): the Orbiter is black metal; the filament sensor and the O2S toolboard are black
        # plastic; the Dragon hotend's heat sink is blue anodised aluminium. Labels as in vt350-lite-32.parts.json.
        m = co.load()
        th = "4040-350x350x250 Voron Trident v4 v33 / Left Toolhead"
        orb = th + " / Orbiter 2.5 / Orbiter V2.0 Mockup (1) v1"
        for lab, grp in (("HubHousing V5 With Logo (1)", orb), ("Latch (1) (1)", orb),
                         ("Molded Gear Housing (65 teeth) v1 (1)", orb + " / Gearset (1)"),
                         ("Component19", orb + " / LDO_36STH17-1004AHG v6 (1)")):
            self.assertEqual(co.role_of(m, lab, grp, "Default"), "orbiter", lab)
        self.assertIsNone(co.role_of(m, "Bowden Left", orb + " / BrassCouplerRing 4mm PFTE v1", "Default"))  # PTFE tube
        self.assertEqual(co.role_of(m, "Orbiter Spider Shaft v4 (1)", orb, "Steel-Generic"), "brushed_steel")  # steel (#149)
        self.assertEqual(co.role_of(m, "_MR148ZZ Ball017", orb + " / Orbiter 8MM bearing", "Steel-Generic"), "bearing")
        for lab in ("Orbiter Smart Sensor v4.2 Left (Orbiter-Toolboards 52a5a33, CC0-1.0)",
                    "Orbitool O2S v3.3 toolboard Right (Orbiter-Toolboards 52a5a33, CC0-1.0)"):
            self.assertEqual(co.role_of(m, lab, th, "Default"), "black_plastic", lab)
        a4t = th + " / A4Tv2 (DW-Tas, CC BY-NC-SA 4.0) v1"
        # GBK names read as Latin-1 in the model: TL-dragon-外框-矮 (outer frame, short) = the Dragon heat sink, which is
        # orange-red; the BLUE heat sink is the O2S board's (user, 2026-11-14: split out of the board by lite-34)
        for lab in ("TL-dragon-\u00cd\u00e2\u00bf\u00f2-\u00b0\u00ab", "TL-dragon-\u00cd\u00e2\u00bf\u00f2-\u00b0\u00ab004"):
            self.assertEqual(co.role_of(m, lab, a4t, "Default"), "dragon_heatsink", lab)
        # The Dragon ACE Volcano as the user owns it (photo on #19, 2026-11-14): black finned outer heat sink, a copper
        # core in its window, an orange ring under the core, a black silicone sock. The model names the outer sink and
        # the core alike (外框-矮), and the big and small sleeves alike (硅胶套); FreeCAD's suffixes alternate between
        # them in every head (lite-32 parts index: sink 22.3 mm wide, core 11.0; sock 19.0, ring 11.0).
        sink, sleeve = "TL-dragon-\u00cd\u00e2\u00bf\u00f2-\u00b0\u00ab", "TL-dragon-\u00b9\u00e8\u00bd\u00ba\u00cc\u00d7"
        for suf, role in (("", "dragon_heatsink"), ("001", "copper"), ("002", "dragon_heatsink"), ("003", "copper"),
                          ("004", "dragon_heatsink"), ("005", "copper"), ("006", "dragon_heatsink"), ("007", "copper"),
                          ("008", "dragon_heatsink"), ("009", "copper")):
            self.assertEqual(co.role_of(m, sink + suf, a4t, "Default"), role, sink + suf)
        for suf, role in (("", "rubber"), ("3", "dragon_orange"), ("001", "rubber"), ("002", "dragon_orange"),
                          ("003", "rubber"), ("004", "dragon_orange"), ("005", "rubber"), ("006", "dragon_orange"),
                          ("007", "rubber"), ("008", "dragon_orange")):
            self.assertEqual(co.role_of(m, sleeve + suf, a4t, "Default"), role, sleeve + suf)
        # lite-73 (#263) renames the hotend parts "... (stand-in)" (no Volcano CAD): same colours
        for lab, role in ((sink, "dragon_heatsink"), (sink + "001", "copper"), (sink + "008", "dragon_heatsink"),
                          (sleeve, "rubber"), (sleeve + "3", "dragon_orange"), (sleeve + "007", "rubber"),
                          (sleeve + "008", "dragon_orange")):
            self.assertEqual(co.role_of(m, lab + " (stand-in)", a4t, "Default"), role, lab + " (stand-in)")
        # lite-73 (#263): the Trianglelab MZE assembly's nozzle and sock (FreeCAD numbers repeats)
        for lab, role in (("TL-dragon-ace-MZE nozzle (brass V6)", "brass"), ("TL-dragon-ace-MZE nozzle (brass V6)004", "brass"),
                          ("TL-dragon-ace-MZE sock", "rubber"), ("TL-dragon-ace-MZE sock003", "rubber")):
            self.assertEqual(co.role_of(m, lab, a4t, "Default"), role, lab)
        for lab in ("Orbitool O2S heat sink Left (Orbiter-Toolboards 52a5a33, CC0-1.0)",
                    "Orbitool O2S heat sink Right (Orbiter-Toolboards 52a5a33, CC0-1.0)"):
            self.assertEqual(co.role_of(m, lab, th, "Default"), "o2s_heatsink", lab)
        self.assertEqual(co.role_of(m, "[a]_orbiter-crossbow-adapter_o2_xol", a4t, "ABS-Generic"), "accent")
        # the fans are black (user, 2026-11-14, from the LH Stinger head photo on #19): the hotend's 2510 in each head
        for lab in ("2510 Fan", "2510 Fan001"):
            self.assertEqual(co.role_of(m, lab, a4t, "Default"), "black_plastic", lab)
        self.assertEqual(co.role_of(m, "[a]_Duct-4010-right", a4t, "ABS-Generic"), "accent")   # a duct, not a fan
        # the O2S wire restraint (lite-35) is printed in the accent orange (user, 2026-11-14, #19): its ABS
        # material would otherwise make it `printed` white
        for lab in ("Orbitool O2S wire restraint body Left (Orbiter-Toolboards 52a5a33, CC0-1.0)",
                    "Orbitool O2S wire restraint lock Right (Orbiter-Toolboards 52a5a33, CC0-1.0)001"):
            self.assertEqual(co.role_of(m, lab, th, "ABS-Generic"), "accent", lab)
        # lite-37: the part-cooling blowers, 2 per head (Vindr Berserker 4010B, modelled from the user's measurements,
        # #19), in the A4Tv2 group beside the ducts they feed: a fan, so coloured like the 2510
        for lab in ("Vindr Berserker 4010B blower L Left Toolhead (modelled from measurements)",
                    "Vindr Berserker 4010B blower R Toolhead slot 3 (R) (modelled from measurements)"):
            self.assertEqual(co.role_of(m, lab, a4t, "Default"), "black_plastic", lab)

    def test_orbiter_stays_black_metal_with_its_lite63_material(self):
        # vt350#220 (user, 2026-11-17: "the orbiter is no longer black its gray"): lite-63 (#60) gave the Orbiter the
        # material "Bought LDO Orbiter v2.5 with motor"; the orbiter rule must match it as it matched "Default".
        m = co.load()
        orb = "4040-350x350x250 Voron Trident v4 v33 / Left Toolhead / Orbiter 2.5 / Orbiter V2.0 Mockup (1) v1"
        mat = "Bought LDO Orbiter v2.5 with motor"
        for lab, grp in (("HubHousing V5 With Logo (1)", orb), ("Latch (1) (1)", orb),
                         ("Component19", orb + " / LDO_36STH17-1004AHG v6 (1) / LDO Stepper (1) (1)")):
            self.assertEqual(co.role_of(m, lab, grp, mat), "orbiter", lab)
        self.assertIsNone(co.role_of(m, "Bowden Left", orb + " / BrassCouplerRing 4mm PFTE v1", mat))   # PTFE tube
        self.assertEqual(co.role_of(m, "Orbiter Spider Shaft v4 (1)", orb, "Steel-Generic"), "brushed_steel")  # steel stays steel (#149)

    def test_stepper_motors_are_black(self):
        # vt350#220 (owner, 2026-11-18: "We need to give the stepper motors their proper color, they are white"):
        # black body; the silver end caps are their own parts from lite-76 (#237).
        m = co.load()
        top = "4040-350x350x250 Voron Trident v4 v33"
        for lab, grp in (("_Stepper_stator", top + " / Rear right: _Rear_right / NEMA17 with 45mm long shaft"),
                         ("_Stepper_stator001", top + " / Rear left: _Rear_left / NEMA17 with 45mm long shaft001"),
                         ("Motor_Body", top + " / Z_Motor_Left / NEMA17 Leadscrew 400mm"),
                         ("Motor_Body002", top + " / Z_Motor_Rear / NEMA17 Leadscrew 400mm (2)")):
            self.assertEqual(co.role_of(m, lab, grp, "Default"), "stepper", lab)
        for lab, grp in (("_Stepper_stator front cap", top + " / Rear right: _Rear_right / NEMA17 with 45mm long shaft"),
                         ("_Stepper_stator001 rear cap", top + " / Rear left: _Rear_left / NEMA17 with 45mm long shaft001"),
                         ("Motor_Body front cap", top + " / Z_Motor_Left / NEMA17 Leadscrew 400mm"),
                         ("Motor_Body002 rear cap", top + " / Z_Motor_Rear / NEMA17 Leadscrew 400mm (2)")):
            self.assertEqual(co.role_of(m, lab, grp, "Default"), "brushed_aluminium", lab)       # #237, lite-76
        self.assertEqual(co.role_of(m, "_Stepper_shaft_S45R", top + " / Rear right: _Rear_right / NEMA17 with 45mm long shaft",
                                    "Default"), "brushed_steel")
        self.assertEqual(co.role_of(m, "Leadscrew (rod)", top + " / Z_Motor_Left / NEMA17 Leadscrew 400mm", "Steel-Generic"),
                         "brushed_steel")                                                            # #149

    def test_committed_rules_on_lite27_stand_and_filter(self):
        m = co.load()
        stand = "4040-350x350x250 Voron Trident v4 v33 / Stand: levelling feet + base board (#83, placeholders)"
        self.assertEqual(co.role_of(m, "Base board (18 mm, plywood/MDF, placeholder)", stand, "Default"), "board")
        self.assertEqual(co.role_of(m, "Levelling foot pad 3 (rubber, placeholder D50)", stand, "Default"), "rubber")
        self.assertEqual(co.role_of(m, "Levelling foot 1 T-slot bracket (4040, placeholder)", stand, "Default"), "brushed_steel")
        self.assertEqual(co.role_of(m, "Levelling foot 4 M8 stud (placeholder)", stand, "Default"), "brushed_steel")
        sm = "StealthMax 300 (nevermore3d a3451c5, GPL-3.0), recessed concept"
        for lab in ("StealthMax M_2.0_Body", "StealthMax M_3.0_Body", "StealthMax M_1a.0_Body_BPM", "StealthMax M_2.1_CarbonBasket"):
            self.assertEqual(co.role_of(m, lab, sm, "Default"), "printed", lab)
        for lab in ("StealthMax 3.3_LidLatch001", "StealthMax M_2.5a_LogoCap", "StealthMax 3.2_LidFrontHinge"):
            self.assertEqual(co.role_of(m, lab, sm, "Default"), "accent", lab)
        self.assertEqual(co.role_of(m, "StealthMax hanger lip, left (remix concept)", sm, "Default"), "accent")
        self.assertEqual(co.role_of(m, "StealthMax cradle half, right (remix concept)", sm, "Default"), "accent")  # lite-29
        self.assertIsNone(co.role_of(m, "StealthMax Acrylic Panel", sm, "Default"))
        self.assertIsNone(co.role_of(m, "StealthMax fan (Delta BFB0712HF)", sm, "Default"))

    def test_dk08_feet_brushed_steel_din_rails_brushed_aluminium(self):
        """User, 2026-11-16: the feet "look white, they should be brushed steel"; "din rails are brushed aluminium".
        lite-44's DK-08 labels matched no rule, so they kept the model's light grey."""
        m = co.load()
        stand = "4040-350x350x250 Voron Trident v4 v33 / Stand: levelling feet + base board (#83, placeholders)"
        d = "Levelling foot 2 Asmith DK-0808035A"
        for lab in (d + " base (D40, zinc-plated steel)", d + " bolt (M8x1.25, cut 35 -> 19.5)", d + " jam nut (M8, 13 AF)",
                    "Levelling foot 3 T-slot bracket (4040, placeholder, tapped M8)",
                    "Levelling foot 1 M5x16 screw 2 (DIN 912)", "Levelling foot 4 M5 lock washer 3 (DIN 127)"):
            self.assertEqual(co.role_of(m, lab, stand, "Default"), "brushed_steel", lab)
        self.assertEqual(co.role_of(m, d + " NBR cushion (D40, est. 4 thick)", stand, "Default"), "rubber")
        r = m["roles"]["brushed_steel"]
        self.assertEqual(r["kind"], "steel")
        self.assertGreaterEqual(r["roughness"], 0.25)            # brushed, not polished like the bearings (0.12)
        for lab in ("DIN3 Rail", "DIN3 Rail001"):
            self.assertEqual(co.role_of(m, lab, "Electronics", "Default"), "brushed_aluminium", lab)
        self.assertIsNone(co.role_of(m, "Din_Mount Foam Tape (1mm)", "Electronics / DIN_Mount", "Default"))

    def test_drag_chains_are_orange(self):
        """User, 2026-11-08: all drag chains, the Z chain included, in the orange accent; their screws are not."""
        m = co.load()
        z = "4040-350x350x250 Voron Trident v4 v33 / Z Assembly (1) / 10x11 Chain Z"
        for lab in ("10x11 Chain Link", "10x11 Chain Link017", "10x11 Fixed End", "10x11 Unfixed End"):
            self.assertEqual(co.role_of(m, lab, z, "Default"), "accent", lab)
        self.assertEqual(co.role_of(m, "M3x8-Screw034", z, "Default"), "hardware")              # not the accent (#149)

    def test_lite38_brass_felt_paint_door(self):
        """User, 2026-11-14 (#19): the O2S standoffs are brass (their screws in the same part may be brass too);
        the carbon felt is sealed in aluminium, so the liners are foil and the felt black, not the model's white;
        the panels are spray-painted outside in the frame colour (slightly off), white inside; the door gets a
        clear window on a black gasket."""
        m = co.load()
        th = "4040-350x350x250 Voron Trident v4 v33 / Left Toolhead"
        self.assertEqual(co.role_of(m, "Orbitool O2S standoffs + screws Left (Orbiter-Toolboards 52a5a33, CC0-1.0)", th, "Default"), "brass")
        self.assertEqual(m["roles"]["brass"]["kind"], "brass")
        ins = "Enclosure extras (lite-16) / Insulation: carbon felt sealed in aluminium"
        for lab in ("Roof felt liner, inner", "Back felt liner, outer", "Right wall felt liner, inner", "Roof felt strip liner, outer"):
            self.assertEqual(co.role_of(m, lab, ins, "Default"), "foil", lab)
        for lab in ("Roof felt (pad 1)", "Roof felt strip (pad 3)", "Back felt (pad 2)", "Right wall felt (pad 3)",
                    "Right wall front felt (pad 3)", "Right wall upper felt (pad 3)"):       # lite-85's pads inside the chamber
            self.assertEqual(co.role_of(m, lab, ins, "Default"), "carbon_felt", lab)
        for lab in ("Right wall front felt liner, inner", "Right wall upper felt liner, outer"):
            self.assertEqual(co.role_of(m, lab, ins, "Default"), "foil", lab)
        self.assertEqual(m["roles"]["foil"]["kind"], "aluminium")
        ex = "Enclosure extras (lite-16)"
        for lab, grp in (("Right side panel (3 mm) paint, outside", ex), ("Left side panel (3 mm) paint, outside", ex),
                         ("Roof panel (3 mm) paint, outside", ex), ("Left side panel (5 mm 5052 aluminium) paint, outside", ex),
                         ("Back panel (5 mm 5052 aluminium) paint, outside", "4040-350x350x250 Voron Trident v4 v33 / 4040-350 VT Frame v12"),
                         ("Back Panel001 paint, outside", "4040-350x350x250 Voron Trident v4 v33 / 4040-350 VT Frame v12")):
            self.assertEqual(co.role_of(m, lab, grp, "Default"), "panel_paint", lab)
        self.assertEqual(m["roles"]["panel_paint"]["kind"], "paint")
        self.assertNotEqual(m["roles"]["panel_paint"]["hex"], m["roles"]["frame"]["hex"])     # slightly off: a spray can
        self.assertIsNone(co.role_of(m, "Right side panel (3 mm)", ex, "Default"))           # the inside keeps the model's white
        door = "4040-350x350x250 Voron Trident v4 v33 / Door (1) (1)"
        self.assertEqual(co.role_of(m, "Door window gasket (EPDM foam, black)", door, "Default"), "rubber")
        self.assertEqual(co.role_of(m, "Door window (3 mm clear sheet, acrylic or polycarbonate per #4)", door, "Default"), "glass_clear")
        self.assertEqual(m["roles"]["glass_clear"]["kind"], "glass")

    def test_lite41_skirts(self):
        """User, 2026-11-14 (#19): "voron type bottom skirts in ABS white with orange accents"."""
        m = co.load()
        g = "Enclosure extras (lite-16) / Bottom skirts (lite-41)"
        self.assertEqual(co.role_of(m, "Skirt panel front (printed ABS, vt350, GPL-3.0-or-later)", g, "Default"), "printed")
        self.assertEqual(co.role_of(m, "Skirt grille left (printed ABS, vt350, GPL-3.0-or-later)", g, "Default"), "accent")
        self.assertEqual(co.role_of(m, "Skirt corner rear-right (printed ABS, vt350, GPL-3.0-or-later)", g, "Default"), "accent")

    def test_lite42_skirts_v2(self):
        """User, 2026-11-15 (#19): the skirts again, Voron look (hex windows over a two-colour mesh), in two heights."""
        m = co.load()
        g = "Enclosure extras (lite-16) / Bottom skirts v2 (lite-42 band)"
        self.assertEqual(co.role_of(m, "Skirt panel left (printed ABS, vt350, GPL-3.0-or-later)", g, "Default"), "printed")
        self.assertEqual(co.role_of(m, "Skirt mesh left 2 (printed ABS, vt350, GPL-3.0-or-later)", g, "Default"), "accent")
        self.assertEqual(co.role_of(m, "Skirt badge front (printed ABS, vt350, GPL-3.0-or-later)", g, "Default"), "accent")
        self.assertEqual(co.role_of(m, "Skirt corner front-left (printed ABS, vt350, GPL-3.0-or-later)", g, "Default"), "accent")

    def test_lite40_cables_ties_channel(self):
        """User, 2026-11-14 (#3, #19): the O2S cables zip-tied to the bowdens with BLACK zip ties, routed to the side
        pack in a printed channel with a cover (white body, the accent on the cover: Voron style)."""
        m = co.load()
        g = "Enclosure extras (lite-16) / O2S cables + channel (lite-40)"
        self.assertEqual(co.role_of(m, "O2S USB cable slot 3 (Ø5.1, ~3 m; modelled lock to the side pack)", g, "Default"), "black_plastic")
        self.assertEqual(co.role_of(m, "Zip tie, black (2.5 mm) slot 1 at 120 mm", g, "Default"), "black_plastic")
        for lab in ("Cable channel body, roof to side pack (printed, vt350, GPL-3.0-or-later)",
                    "Cable channel post 2 (printed, M5 to the rear 4040)", "Cable channel arm 1 (printed, M5 to the rear-right upright)"):
            self.assertEqual(co.role_of(m, lab, g, "Default"), "printed", lab)
        self.assertEqual(co.role_of(m, "Cable channel cover, roof to side pack (printed, vt350, GPL-3.0-or-later)", g, "Default"), "accent")

    def test_crossbow_brushed_aluminium(self):
        """User, 2026-11-14 (#19): the Crossbow (each head's CNC aluminium Crossbow: main body, top cap, lever, blade
        caddy) is brushed aluminium. Unmatched, it kept the model's colour; the printed adapter stays accent."""
        m = co.load()
        for th, n in (("Left Toolhead", ""), ("Right Toolhead", "001"), ("Toolhead slot 3 (R)", "003")):
            g = f"4040-350x350x250 Voron Trident v4 v33 / {th} / A4Tv2 (DW-Tas, CC BY-NC-SA 4.0) v{n or 1}"
            for part in ("Main Body", "Top Cap", "Lever", "Blade caddy"):
                self.assertEqual(co.role_of(m, f"Crossbow - {part}{n}", g, "Aluminum-Generic"), "brushed_aluminium", part + n)
        r = m["roles"]["brushed_aluminium"]
        self.assertEqual(r["kind"], "aluminium")
        self.assertGreaterEqual(r["roughness"], 0.25)            # brushed, not polished: the foil (0.22) is the shiny one
        self.assertEqual(co.role_of(m, "[a]_orbiter-crossbow-adapter_o2_xol", "x / Left Toolhead", "ABS-Generic"), "accent")



    def test_hardware_on_real_lite71_labels(self):
        """vt350#149 AC3: fasteners, washers, nuts, T-nuts, springs, pins and magnets are the hardware role, whatever
        their material (Steel-Generic in the Trident frame, Default in the e-box door and the EMU). Labels and groups
        as in vt350-lite-71.parts.json, vt350-ebox-3.parts.json and vt350-emu-3.parts.json; these were the largest
        unmatched sets of the lite-71 audit."""
        m = co.load()
        top = "4040-350x350x250 Voron Trident v4 v33"
        fr = top + " / 4040-350 VT Frame v12"
        z = top + " / Z Assembly (1) / Z_Left"
        emu = "EMU 5-lane (DW-Tas) / Full Assembly - Left <1> / EMU - Single Lane <1>"
        for lab, grp, mat in (
                ("M3x8-Screw", fr + " / Horizontals", "Steel-Generic"),
                ("M3x8-Screw034", top + " / Z Assembly (1) / 10x11 Chain Z", "Default"),
                ("M5-Washer", fr, "Steel-Generic"),
                ("M5x50-Screw", fr, "Steel-Generic"),
                ("M5x16-Screw", fr, "Steel-Generic"),
                ("M3x12-Screw", fr, "Steel-Generic"),
                ("M5x10 LP SHCS", fr, "Steel-Generic"),
                ("M3x8 FHCS", fr, "Steel-Generic"),
                ("M5 2020 drop-in T-nut", fr, "Steel-Generic"),
                ("M3 Hammerhead T-Nut", fr, "Steel-Generic"),
                ("M5 disc spring", z, "Steel-Generic"),
                ("M5x0.5mm shim", z, "Steel-Generic"),
                ("M3 Locknut", z, "Steel-Generic"),
                ("Leadscrew Nut", z, "Default"),
                ("_M4x4 set screw", z, "Steel-Generic"),
                ("D5x36mm pin001", z, "Steel-Generic"),
                ("M5x50 Dowel Pin (1)", top + " / Door (1) (1)", "Steel-Generic"),
                ("E-box door: M3x8-Screw", "E-box door", "Default"),
                ("E-box door: M5-Washer", "E-box door", "Default"),
                ("M5x30-Screw e-box joint 4040 (2) Y490 Z-40 (DIN 912, lite-47)", "E-box joints", "Default"),
                ("Hex socket countersunk head screw M3x0.5 x 8", emu, "Default"),
                ("Socket button head screw M3x0.5 x 6", emu, "Steel-Generic"),
                ("Square thin nut grade B M3x0.5", emu, "Default"),
                ("Plain washer normal grade C M3", emu, "Default"),
                ("Magnet 6x3", emu, "Default"),
                ("MadMax magnet 6x3 N52 (plate Plate) 1", top + " / Left Dock", "Default"),
                ("Trident kinematic 9 mm M3 sphere nut, rear", top + " / kinematic bed mount", "Steel-Generic"),
                ("92125A138 (1)", top + " / Left Toolhead / Orbiter 2.5", "Steel-Generic")):   # McMaster: steel
            self.assertEqual(co.role_of(m, lab, grp, mat), "hardware", lab)
        r = m["roles"]["hardware"]
        self.assertEqual(r["kind"], "steel")
        self.assertIn("PLACEHOLDER", r["note"])               # the owner picks the hex (#101 rule: no silent colour)

    def test_hardware_does_not_take_earlier_roles(self):
        # the rules before it still win: the feet's M5 screws are brushed steel (#83), the O2S standoffs + screws brass
        m = co.load()
        stand = "4040-350x350x250 Voron Trident v4 v33 / Stand: levelling feet + base board (#83, placeholders)"
        self.assertEqual(co.role_of(m, "Levelling foot 1 M5x16 screw 2 (DIN 912)", stand, "Default"), "brushed_steel")
        self.assertEqual(co.role_of(m, "Orbitool O2S standoffs + screws (x)", "x / Left Toolhead", "Default"), "brass")

    def test_inserts_brass_rails_and_shafts_steel_bearings_motors(self):
        """vt350#149: heat-set inserts are brass; linear rails, shafts and the Z leadscrews brushed steel; the EMU's
        688 and the MR825 bearings bearings; the EMU's stepper motors black like the printer's (#220)."""
        m = co.load()
        top = "4040-350x350x250 Voron Trident v4 v33"
        emu = "EMU 5-lane (DW-Tas) / Full Assembly - Left <1> / EMU - Single Lane <1>"
        for lab in ("M3 Threaded Insert", "M3 Threaded Insert017", "M3x5.74-Insert"):
            self.assertEqual(co.role_of(m, lab, emu, "Default"), "brass", lab)
        for lab, grp, mat in (("Leadscrew (rod)", top + " / Z_Motor_Left / NEMA17 Leadscrew 400mm", "Steel-Generic"),
                              ("Leadscrew001 (rod)", top + " / Z_Motor_Left / NEMA17 Leadscrew 400mm", "Steel-Generic"),
                              ("MGN9-400mm Y rail (L) - owned Berserker, steel", top, "Steel-Generic"),
                              ("MGN12-400mm v1", top, "Steel-Generic"),
                              ("MGN9H - Carriage_body (1)", top, "Steel-Generic"),
                              ("_MGN9H", top, "Steel-Generic"),
                              ("Orbiter Spider Shaft v4 (1)", top + " / Left Toolhead / Orbiter 2.5", "Steel-Generic"),
                              ("_LDO 5 mm shaft", top, "Steel-Generic")):
            self.assertEqual(co.role_of(m, lab, grp, mat), "brushed_steel", lab)
        self.assertEqual(co.role_of(m, "MGN9H - Carriage_end_cap_screw (1)", top, "Steel-Generic"), "hardware")
        for lab in ("688_Bearing", "688_Bearing (1)", "688_Bearing (1)012", "MR825 Ballbearing 5x8x2(Mirror) (1)",
                    "1-Way_Bearing"):
            self.assertEqual(co.role_of(m, lab, emu, "Default"), "bearing", lab)
        for lab in ("Chassis_L_688_Bearing", "688_Bearing_Bushing"):     # printed parts named after their bearing
            self.assertNotEqual(co.role_of(m, lab, emu, "Default"), "bearing", lab)
        for lab in ("17HE08-1004S", "Stepper_Main_Body"):
            self.assertEqual(co.role_of(m, lab, emu, "Default"), "stepper", lab)

    def test_electronics_and_stock_aluminium(self):
        """vt350#149: circuit boards are the electronics role; aluminium no earlier rule claims (the kinematic bed
        mount's plates, the build plate) is stock aluminium, still never the frame."""
        m = co.load()
        top = "4040-350x350x250 Voron Trident v4 v33"
        emu = "EMU 5-lane (DW-Tas) / Full Assembly - Left <1> / EMU - Single Lane <1>"
        for lab in ("Board~W3QO", "Neopixel Mini Button PCB",
                    "Nocturne USB camera board (Luke's Laboratory, 96 deg FOV)"):
            self.assertEqual(co.role_of(m, lab, emu, "Default"), "electronics", lab)
        kin = top + " / kinematic bed mount"
        for lab in ("Trident kinematic A left bearing plate (3 mm)", "Trident kinematic H back top (2 mm)",
                    "LDO 350 build plate (real: 355 sq x 10, 3.4 + 6.5x4.9 cbore)"):
            self.assertEqual(co.role_of(m, lab, kin, "Aluminum-Generic"), "stock_aluminium", lab)
        frame = top + " / 4040-350 VT Frame v12 / Horizontals"
        self.assertEqual(co.role_of(m, "Dock", frame, "Aluminum-6061-T6"), "stock_aluminium")   # milled, not the frame
        self.assertEqual(co.role_of(m, "2040 (2) (new front)", frame, "Aluminum-6061-T6"), "frame")
        for name in ("electronics", "stock_aluminium"):
            self.assertIn("PLACEHOLDER", m["roles"][name]["note"], name)

    def test_emu_printed_white_accents_orange(self):
        """Owner, 2026-11-19 (#149): the EMU's printed parts are white and orange, the printer's printed and accent
        roles. Its accent parts carry the Voron [a]_ marker (the accent rule already takes them); the primary parts
        have no marker, so they are named. Labels and groups as in vt350-emu-3.parts.json."""
        m = co.load()
        lane = "EMU 5-lane (DW-Tas) / Full Assembly - Left <1> / EMU - Single Lane <1>"
        box, fil = lane + " / EMU Box Assembly <1>", lane + " / EMU Filamentalist Assembly <1>"
        for lab, grp in (("Box_Base", box + " / Box-Base <1>"), ("Box_Latch", box + " / Box-Latch <1>"),
                         ("Desiccant_Box_Base", box + " / Desiccant Box <1>"), ("border_inset", box + " / Box-Lid <1>"),
                         ("Logo_Head", box + " / Box-Lid <1> / EMU head assembly <1>"),
                         ("Chassis_L_688_Bearing", fil), ("Chassis_R_688_Bearing001", fil),
                         ("EMU_Tensioner_Mount_with_Sensor", fil), ("LED_holder", fil), ("688_Bearing_Bushing", fil),
                         ("Box_Mnt_Front_L", fil + " / Stepper Assembly <1>"),
                         ("Multi_Lane_Base-Left", "EMU 5-lane (DW-Tas) / Full Assembly - Left <1>"),
                         ("Multi_Lane_Base-Expander001", "EMU 5-lane (DW-Tas) / Full Assembly - Extender <2>"),
                         ("Button_Front", "EMU 5-lane (DW-Tas) / Full Assembly - Left <1> / Front Button Assembly <1>")):
            self.assertEqual(co.role_of(m, lab, grp, "Default"), "printed", lab)
        for lab in ("[a]_Box_Lid_left", "[a]_Tensioner_Arm", "[a]_Idler_Roller_x001"):
            self.assertEqual(co.role_of(m, lab, fil, "Default"), "accent", lab)
        # bought parts stay out: the ECAS4 coupler, the switch, the clear diffuser
        for lab in ("Main body", "Release clip", "Switch Body", "[t]_Button_Diffuser"):
            self.assertIsNone(co.role_of(m, lab, box, "Default"), lab)
        self.assertIsNone(co.role_of(m, "Box_Base", "Some other assembly", "Default"))     # only inside the EMU

    def test_existing_role_colours_are_unchanged(self):
        # vt350#149: reorganising by role adds roles; it never recolours one the owner already chose
        m = co.load()
        for name, hexv in (("frame", "#27461F"), ("accent", "#E2662A"), ("printed", "#E6E4DE"), ("bearing", "#E4E6EA"),
                           ("brushed_steel", "#A7ABAF"), ("brushed_aluminium", "#BFC3C7"), ("stepper", "#161616"),
                           ("brass", "#C9A44C"), ("monolith", "#161616"), ("backbone", "#1A1A1A")):
            self.assertEqual(m["roles"][name]["hex"], hexv, name)


class Audit(unittest.TestCase):
    """vt350#91: the parts no colour rule matched, grouped by group path and material, with counts. The export
    writes it to out/colour-audit.txt. The fixture is a parts list as export_meshes.py sees each part, because
    scene.json keeps at most 40 labels per bucket and no group per part."""
    FIXTURE = os.path.join(HERE, "fixtures", "colour-audit-parts.json")
    FRAME = "4040-350x350x250 Voron Trident v4 v33 / 4040-350 VT Frame v12 / Horizontals"
    CROSSBAR = "Dock crossbar (placeholder, 2040)"

    def parts(self):
        return [tuple(p) for p in json.load(open(self.FIXTURE))["parts"]]

    def without_the_pr88_rule(self):
        m = co.load()
        frame = [r for r in m["rules"] if r["role"] == "frame" and "Dock crossbar" in r.get("label", "")]
        self.assertEqual(len(frame), 1)   # the main frame rule (lite-56 added a second frame rule, for the e-box door)
        before = frame[0]["label"]
        frame[0]["label"] = before.replace("|^Dock crossbar", "")
        self.assertNotEqual(frame[0]["label"], before, "the vt350#88 crossbar rule is no longer written this way")
        m["rules"] = [r for r in m["rules"] if not (r.get("material") == "^Alumin" and not r.get("label"))]  # #149 catch-all
        return m

    def listed(self, groups):
        return {lab for g in groups for lab in g["labels"]}

    def test_the_crossbar_is_listed_without_the_pr88_rule(self):
        groups = co.audit(self.without_the_pr88_rule(), self.parts())
        self.assertIn(self.CROSSBAR, self.listed(groups))
        g = next(g for g in groups if self.CROSSBAR in g["labels"])
        self.assertEqual((g["group"], g["material"]), (self.FRAME, "Aluminum-6061-T6"))
        self.assertIn(self.CROSSBAR, co.audit_text(groups, len(self.parts())))

    def test_the_crossbar_is_not_listed_with_it(self):
        groups = co.audit(co.load(), self.parts())
        self.assertNotIn(self.CROSSBAR, self.listed(groups))
        self.assertNotIn(self.CROSSBAR, co.audit_text(groups, len(self.parts())))

    def test_groups_by_group_and_material_with_counts(self):
        groups = co.audit(co.load(), self.parts())
        got = [(g["n"], g["group"], g["material"], g["labels"]) for g in groups]
        sm = "StealthMax 300 (nevermore3d a3451c5, GPL-3.0), recessed concept"
        self.assertEqual(got, [                       # most parts first, then group, then material
            (2, sm, "Default", {"StealthMax Acrylic Panel": 1, "StealthMax fan (Delta BFB0712HF)": 1}),
            (1, "Enclosure extras (lite-16)", "Default", {"Nocturne lens": 1}),
        ])                                            # the screws and the milled dock have roles since #149

    def test_a_label_twice_and_the_order(self):
        parts = [("Bolt thing", "A", "Default"), ("Bolt thing", "A", "Default"), ("Lens", "B", "Default"),
                 ("Plate", "A", "Unobtainium")]
        groups = co.audit(MAP, parts)
        self.assertEqual([(g["n"], g["group"], g["material"], g["labels"]) for g in groups],
                         [(2, "A", "Default", {"Bolt thing": 2}), (1, "A", "Unobtainium", {"Plate": 1}),
                          (1, "B", "Default", {"Lens": 1})])
        self.assertIn("       Bolt thing  x2", co.audit_text(groups, 4).splitlines())

    def test_text_first_line_is_the_count(self):
        text = co.audit_text(co.audit(co.load(), self.parts()), len(self.parts()))
        lines = text.splitlines()
        self.assertEqual(lines[0], "unmatched: 3 of 12 parts, in 2 group/material sets")
        self.assertIn("  2  Default  StealthMax 300 (nevermore3d a3451c5, GPL-3.0), recessed concept", lines)
        self.assertTrue(text.endswith("\n"))

    def test_the_largest_sets_lead(self):
        """vt350#149 AC2: the batch notify comment quotes the audit's first 12 lines (homelab bin/gpu-batch-submit.py,
        COLOUR_AUDIT_LINES). Those lines are the count, then the largest sets one line each (count, material, group),
        then the totals by material; each set's labels come after."""
        parts = ([("M3x8-Screw", "Frame", "Steel-Generic")] * 50 + [("Part 1", "EMU / Lane", "Default")] * 30
                 + [("Plate", "Bed", "Aluminum-Generic")] * 20 + [(f"Odd {i}", f"G{i:02d}", "Default") for i in range(12)])
        empty = {"roles": MAP["roles"], "rules": [{"role": "frame", "label": "^never$"}]}
        lines = co.audit_text(co.audit(empty, parts), len(parts)).splitlines()
        self.assertEqual(lines[0], "unmatched: 112 of 112 parts, in 15 group/material sets")
        self.assertEqual(lines[1:4], [" 50  Steel-Generic  Frame", " 30  Default  EMU / Lane", " 20  Aluminum-Generic  Bed"])
        head = lines[:12]
        self.assertIn("by material: Steel-Generic 50, Default 42, Aluminum-Generic 20", head)
        self.assertNotIn("       M3x8-Screw  x50", head)       # the labels wait until every summary line is out
        self.assertIn("       M3x8-Screw  x50", lines)
        self.assertEqual(sum(1 for l in head if l[:3].strip().isdigit()), co.AUDIT_TOP)   # the top N sets, no more

    def test_a_part_in_no_group(self):
        text = co.audit_text(co.audit(co.load(), [("loose", "", "Default")]), 1)
        self.assertIn("  1  Default  (no group)", text.splitlines())

    def test_nothing_unmatched(self):
        self.assertEqual(co.audit_text([], 3), "unmatched: 0 of 3 parts\n")

    def test_colour_map_off(self):
        self.assertEqual(co.audit_text(None, 3), "unmatched: n/a (colour map off: every part keeps the model's colour)\n")

    def test_export_writes_the_audit_from_every_part(self):
        # the export's own grouping is colours.audit over every part it gave the map, not a dict of Default ones
        src = open(os.path.join(HERE, "export_meshes.py")).read()
        self.assertIn("colours.audit(CMAP, ", src)
        self.assertIn('"colour-audit.txt"', src)
        self.assertNotIn("uncoloured", src)


class MapFile(unittest.TestCase):
    """Which colours.json load() reads by default (vt350#122): the map is the printer's data, the code is generic.
    $VT350_COLOURS, else one beside colours.py (a gpu-batch pod stages everything flat), else the checkout's
    cad/render/colours.json."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="colours-test-"); self.addCleanup(shutil.rmtree, self.tmp, True)
        self.env = os.environ.pop("VT350_COLOURS", None)
        self.addCleanup(lambda: self.env is None or os.environ.__setitem__("VT350_COLOURS", self.env))
        self.addCleanup(os.environ.pop, "VT350_COLOURS", None)

    def test_the_checkout_map_by_default(self):
        self.assertEqual(co.map_file(), os.path.join(PRINTER_RENDER, "colours.json"))
        self.assertEqual(co.MAP_FILE, co.map_file())

    def test_a_map_beside_the_code_wins_over_the_checkout(self):
        open(os.path.join(self.tmp, "colours.json"), "w").write("{}")
        self.assertEqual(co.map_file(here=self.tmp, root=ROOT), os.path.join(self.tmp, "colours.json"))

    def test_the_environment_wins_over_both(self):
        open(os.path.join(self.tmp, "colours.json"), "w").write("{}")
        os.environ["VT350_COLOURS"] = "/some/where/map.json"
        self.assertEqual(co.map_file(here=self.tmp, root=ROOT), "/some/where/map.json")

    def test_none_is_not_a_path(self):
        os.environ["VT350_COLOURS"] = "none"           # export_meshes.py's "model's own colours" switch
        self.assertEqual(co.map_file(), os.path.join(PRINTER_RENDER, "colours.json"))

    def test_no_map_anywhere_names_where_it_looked(self):
        with self.assertRaisesRegex(FileNotFoundError, "colours.json not found: .*" + self.tmp):
            co.map_file(here=self.tmp, root=self.tmp)


class Portable(unittest.TestCase):
    """The render scripts run in the gpu-batch pods (homelab#1961 AC5) as well as
    on this laptop: they find colours.py next to themselves, never at a home path."""
    def test_scripts_import_colours_from_their_own_dir(self):
        for name in ("export_meshes.py", "render.py"):
            src = open(os.path.join(HERE, name)).read()
            self.assertNotIn("/home/dan/Code", src.split("import colours")[0], name)
            self.assertIn("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", src, name)

class Aligned(unittest.TestCase):
    """Every view of the printer looks the same (user, 2026-11-09): each export colours parts from the ONE colour map
    (colours.role_of) and the ONE logo split (logos.split), never its own copy. A diagnostic view that colours by a
    different scheme on purpose is listed in DIAGNOSTIC. A new export_*.py on neither list fails here, so it can't
    drift unnoticed."""
    SHARED = {"export_meshes.py", "export_exploded.py"}
    DIAGNOSTIC = {"export_pose.py": "colours by sweep role (head, plate, clash volumes), not the printer's look",
                  "export_hanger_exploded.py": "colours by assembly piece (bar, hanger, plates, fasteners) so an "
                                               "exploded view reads, not the printer's look",
                  "export_single_dock_exploded.py": "colours by assembly piece (bar, one-piece dock, M5s, T-nuts), as "
                                                    "export_hanger_exploded.py does"}

    def exports(self):
        return sorted(f for d in (HERE, PRINTER_RENDER) for f in os.listdir(d) if f.startswith("export_") and f.endswith(".py"))

    def src(self, f):
        return open(next(p for p in (os.path.join(d, f) for d in (HERE, PRINTER_RENDER)) if os.path.exists(p))).read()

    def test_every_export_is_classified(self):
        for f in self.exports():
            self.assertIn(f, self.SHARED | set(self.DIAGNOSTIC), f"{f}: add it to SHARED (uses colours + logos) "
                          "or DIAGNOSTIC (with the reason) in test_colours.Aligned")

    def test_shared_exports_use_the_colour_map_and_the_logo_split(self):
        for f in self.SHARED:
            src = self.src(f)
            for call in ("import colours", "import logos", "colours.role_of(", "logos.split("):
                self.assertIn(call, src, f"{f} must use {call}")

    def test_no_export_keeps_its_own_logo_table(self):
        for f in self.exports():
            src = self.src(f)
            self.assertNotIn("LidFrontHinge", src, f"{f}: logo parts belong in logos.LOGOS")
            self.assertNotIn("LogoCap", src, f"{f}: logo parts belong in logos.LOGOS")

    def test_lists_name_real_files(self):
        for f in self.SHARED | set(self.DIAGNOSTIC):
            self.assertTrue(any(os.path.exists(os.path.join(d, f)) for d in (HERE, PRINTER_RENDER)), f)


VIS = {"roles": {}, "rules": [], "visibility": [
    {"tag": "dock_carriage_copy", "group": "(Left|Right) Dock / [^/]+ / Carriage(\\(Mirror\\))?( / |$)", "hide": "all"},
    {"tag": "left_panel", "label": "^Left side panel \\((3 mm|5 mm 5052 aluminium)\\)", "hide": ["low_side"]}]}


class Visibility(unittest.TestCase):
    """Render visibility flags (user 2026-11-15): the carriage copies inside the MadMax docks, hidden in every view, and
    the left side panel, hidden in the side view it blocks."""

    def test_a_docks_carriage_copy_is_tagged(self):
        g = "Trident v4 v33 / Left Dock / MadMax 4 XOL v11 v1 / Carriage"
        self.assertEqual(co.vis_tag(VIS, "COMPOUND003", g), "dock_carriage_copy")
        g = "Trident v4 v33 / Right Dock / MadMax 4 XOL v11 v1(Mirror) / Carriage(Mirror)"
        self.assertEqual(co.vis_tag(VIS, "SpeedClip 4mm Gap 9mm (MadMax, GPL-3.0)004", g), "dock_carriage_copy")

    def test_the_real_paths_go_below_the_carriage(self):
        # the exporter's path for these parts, read from vt350-lite-42-none.FCStd (2026-11-15): the carriage is a group
        # of groups, so a rule anchored at "Carriage$" matched nothing
        m = co.load(os.path.join(PRINTER_RENDER, "colours.json"))
        for g in ("4040-350x350x250 Voron Trident v4 v33 / Right Dock / MadMax 4 XOL v11 v1(Mirror) / Carriage(Mirror) / MadMaxCarriage(Mirror)",
                  "4040-350x350x250 Voron Trident v4 v33 / Right Dock / MadMax 4 XOL v11 v1(Mirror) / Carriage(Mirror) / MadMaxCarriage(Mirror) / Belt Clips(Mirror) / 4mm Gap 6mm Belt v1(Mirror)",
                  "4040-350x350x250 Voron Trident v4 v33 / Left Dock / MadMax 4 XOL v11 v1 / Carriage / MadMaxCarriage"):
            self.assertEqual(co.vis_tag(m, "COMPOUND004", g), "dock_carriage_copy", g)
        self.assertIsNone(co.vis_tag(m, "COMPOUND", "4040-350x350x250 Voron Trident v4 v33 / Carriage (1) / MadMaxCarriage (1)"))
        self.assertIsNone(co.vis_tag(m, "SpeedClip 4mm Gap 9mm (MadMax, GPL-3.0)",
                                     "4040-350x350x250 Voron Trident v4 v33 / Carriage (1) / MadMaxCarriage (1) / Belt Clips (1) / 4mm Gap 6mm Belt v1 (2)"))

    def test_the_gantry_carriage_is_not(self):
        self.assertIsNone(co.vis_tag(VIS, "Beacon RevH Normal (Beacon CAD, MIT)", "Trident v4 v33 / Carriage (1) / MadMaxCarriage (1)"))

    def test_the_left_panel_and_its_paint_are_tagged(self):
        for lab in ("Left side panel (3 mm)", "Left side panel (3 mm) paint, outside",
                    "Left side panel (5 mm 5052 aluminium)", "Left side panel (5 mm 5052 aluminium) paint, outside"):  # lite-85
            self.assertEqual(co.vis_tag(VIS, lab, "Enclosure extras (lite-16)"), "left_panel")
        self.assertIsNone(co.vis_tag(VIS, "Right side panel (3 mm)", "Enclosure extras (lite-16)"))
        self.assertIsNone(co.vis_tag(VIS, "Right side panel (5 mm 5052 aluminium)", "Enclosure extras (lite-16)"))
        self.assertIsNone(co.vis_tag(VIS, "Left side panel M5x10 FHCS 3 (ISO 10642)",
                                     "Enclosure extras (lite-16) / Structural side panels' fixings (lite-85, #331)"))

    def test_hidden_in_follows_the_rule(self):
        self.assertTrue(co.hidden_in(VIS, "dock_carriage_copy", "outside"))
        self.assertTrue(co.hidden_in(VIS, "left_panel", "low_side"))
        self.assertFalse(co.hidden_in(VIS, "left_panel", "outside"))
        self.assertFalse(co.hidden_in(VIS, None, "low_side"))

    def test_a_rule_needs_a_tag_a_matcher_and_a_hide(self):
        for bad in ({"group": "x", "hide": "all"}, {"tag": "t", "hide": "all"}, {"tag": "t", "label": "x"},
                    {"tag": "t", "label": "x", "hide": "some"}):
            with self.assertRaises(ValueError): co.validate({"roles": {}, "rules": [], "visibility": [bad]})

    def test_the_printer_map_hides_the_dock_copies_and_the_left_panel_for_low_side(self):
        m = co.load(os.path.join(PRINTER_RENDER, "colours.json"))
        tags = {r["tag"]: r["hide"] for r in m["visibility"]}
        self.assertEqual(tags.get("dock_carriage_copy"), "all")
        self.assertIn("low_side", tags.get("left_panel", []))


class StandIns(unittest.TestCase):
    """vt350#195 AC3: a stand-in (a cheap shape or mesh the GUI shows, its StandInFor naming the real part) and its
    real part (hidden, so the GUI never tessellates it). The export always walks the real part (its bucket, role and
    motion group), never the stand-in; RENDER_STANDINS=1 only swaps where the real part's geometry comes from."""
    REAL = {"Spring1"}

    def skip(self, name, visible, standin_for=""):
        return co.standin_skip(name, visible, standin_for, self.REAL)

    def test_ordinary_parts_follow_their_visibility(self):
        self.assertFalse(self.skip("Bolt", True))
        self.assertTrue(self.skip("Bolt", False))

    def test_the_hidden_real_part_is_exported(self):
        self.assertFalse(self.skip("Spring1", False))
        self.assertFalse(self.skip("Spring1", True))

    def test_a_stand_in_is_never_exported_as_a_part(self):
        self.assertTrue(self.skip("Spring1_standin", True, standin_for="Spring1"))
        self.assertTrue(self.skip("Spring1_standin", False, standin_for="Spring1"))

    def test_the_geometry_comes_from_the_stand_in_only_when_asked(self):
        by_real = {"Spring1": "Spring1_standin"}
        self.assertIsNone(co.standin_source("Spring1", by_real, False))
        self.assertEqual(co.standin_source("Spring1", by_real, True), "Spring1_standin")
        self.assertIsNone(co.standin_source("Bolt", by_real, True))

if __name__ == "__main__":
    unittest.main(verbosity=2)
