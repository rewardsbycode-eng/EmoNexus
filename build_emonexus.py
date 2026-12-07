#!/usr/bin/env python3
"""EmoNexus prototype v0.1 — deterministic build.
Fuses U+2699 (gear) + U+1FA9B (screwdriver) into one emoglyph at U+E001
in a house font; writes the Registry entry and Receipt Book entry.
No AI anywhere in the mechanism: same input, same output, byte for byte.
"""
import json, hashlib, math, io, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

UPM = 1000
CX, CY = 500, 430          # glyph centre in font units (y up)
FIXED_TS = 3816000000      # fixed head timestamps -> reproducible bytes

def gear_contours():
    teeth, root_r, tip_r, hole_r = 8, 320, 415, 205
    outer = []
    for i in range(teeth):
        c = math.radians(i * 360.0 / teeth)
        for da, r in ((-0.30, root_r), (-0.14, tip_r), (0.14, tip_r), (0.30, root_r)):
            a = c + da
            outer.append((round(CX + r * math.cos(a)), round(CY + r * math.sin(a))))
    hole = []
    for i in range(28):
        a = math.radians(i * 360.0 / 28)
        hole.append((round(CX + hole_r * math.cos(a)), round(CY + hole_r * math.sin(a))))
    return [outer, list(reversed(hole))]   # hole wound opposite -> stays empty

def screwdriver_contours():
    # local frame: x along the shaft (tip at -x, handle at +x), y across.
    def rot(px, py):
        a = math.radians(45.0)
        return (round(CX + px * math.cos(a) - py * math.sin(a)),
                round(CY + px * math.sin(a) + py * math.cos(a)))
    def bar(x0, x1, w0, w1):
        return [rot(x0, -w0/2), rot(x1, -w1/2), rot(x1, w1/2), rot(x0, w0/2)]
    tip    = bar(-350, -255, 66, 34)                    # flathead blade
    shaft  = bar(-255,   45, 34, 34)                    # shaft
    handle = [rot(60, -36), rot(150, -50), rot(280, -48), rot(335, -26),
              rot(335, 26), rot(280, 48), rot(150, 50), rot(60, 36)]  # handle
    return [list(reversed(c)) for c in (tip, shaft, handle)]  # wound with the gear: fills, not a cutout

def draw_glyph():
    pen = TTGlyphPen(None)
    driver = screwdriver_contours()
    # driver contours are wound twice: inside the gear's hole their winding
    # must outvote the hole's counter-winding, so the driver fills there too.
    for contour in gear_contours() + driver + driver:
        pen.moveTo(contour[0])
        for pt in contour[1:]:
            pen.lineTo(pt)
        pen.closePath()
    return pen.glyph()

def build_font(path):
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder([".notdef", "emoglyph0001"])
    fb.setupCharacterMap({0xE001: "emoglyph0001"})
    fb.setupGlyf({".notdef": TTGlyphPen(None).glyph(), "emoglyph0001": draw_glyph()})
    fb.setupHorizontalMetrics({".notdef": (600, 0), "emoglyph0001": (1000, 0)})
    fb.setupHorizontalHeader(ascent=880, descent=-120)
    fb.setupNameTable({
        "familyName": "EmoNexus House Font",
        "styleName": "Regular",
        "uniqueFontIdentifier": "EmoNexus House Font v0.1 prototype",
        "fullName": "EmoNexus House Font Regular",
        "psName": "EmoNexusHouseFont-Regular",
        "version": "Version 0.1 (prototype)",
    })
    fb.setupOS2(sTypoAscender=880, sTypoDescender=-120)
    fb.setupPost()
    fb.font["head"].created = FIXED_TS
    fb.font["head"].modified = FIXED_TS
    fb.save(path)

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        h.update(f.read())
    return h.hexdigest()

def main(outdir):
    import os
    font_path = os.path.join(outdir, "emonexus-house-font-proto-v0.1-2026-12-06.ttf")
    build_font(font_path)
    font_hash = sha256_file(font_path)
    artwork_hash = "a40b73de4d504193a11dcfa1688d09282edf93f3889b266ba2e95f0dbf0b248a"  # emoji artwork of record (v1)
    registry = {
        "registry": "EmoNexus Registry — prototype (this download's own)",
        "version": "0.1-prototype",
        "license": "MIT",
        "entries": [{
            "address": "U+E001",
            "glyph_name": "emoglyph0001",
            "name": "Settings Mark",
            "meaning": "the house configuration mark — gear and screwdriver, fused",
            "recipe": [
                {"char": "\u2699", "code_point": "U+2699", "unicode_name": "GEAR"},
                {"char": "\U0001FA9B", "code_point": "U+1FA9B", "unicode_name": "SCREWDRIVER"},
            ],
            "artwork_of_record_sha256": artwork_hash,
            "font_file": "emonexus-house-font-proto-v0.1-2026-12-06.ttf",
            "font_sha256": font_hash,
            "rung": 3,
            "rung_note": "rung 3 at issue: read, diffed, triple-checked in the sandbox build; rungs 7/9 await the real-surface run on AVS's word",
            "status": "prototype — sandbox-proven, not yet landed on a house surface",
        }],
    }
    reg_path = os.path.join(outdir, "emonexus-registry-proto-v0.1-2026-12-06.json")
    with open(reg_path, "w") as f:
        json.dump(registry, f, indent=2, ensure_ascii=False, sort_keys=True)
    # Receipt book: hash-chained, deterministic content (no wall clock).
    receipt = {
        "n": 1,
        "kind": "fusion_registered",
        "address": "U+E001",
        "name": "Settings Mark",
        "recipe_code_points": ["U+2699", "U+1FA9B"],
        "artwork_of_record_sha256": artwork_hash,
        "font_sha256": font_hash,
        "registry_sha256": None,   # filled below (hash of the registry as written, before this field? no:)
        "prev": "GENESIS",
    }
    reg_hash = sha256_file(reg_path)
    receipt["registry_sha256"] = reg_hash
    line = json.dumps(receipt, sort_keys=True, ensure_ascii=False)
    receipt["entry_sha256"] = hashlib.sha256(line.encode()).hexdigest()
    book_path = os.path.join(outdir, "emonexus-receipt-book-proto-v0.1-2026-12-06.jsonl")
    with open(book_path, "w") as f:
        f.write(json.dumps(receipt, sort_keys=True, ensure_ascii=False) + "\n")
    print("font:", font_path)
    print("font sha256:", font_hash)
    print("registry sha256:", reg_hash)
    print("receipt entry sha256:", receipt["entry_sha256"])

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out")
