"""The House Font — every emoglyph at its address, as real text.

Built from the stored vector masters only, with fixed timestamps, so the
same registry and masters always give a byte-identical font.
"""
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from .artwork import ADVANCE, ASCENT, DESCENT, UPM, read_master
from .canon import parse_cp
from .errors import Refusal
from .fontlicence import check_font_name, house_font_terms

FIXED_TS = 3816000000          # same fixed head timestamps as prototype v0.1


def _notdef():
    """The missing-glyph box: what a reader sees for an address this font lacks."""
    pen = TTGlyphPen(None)
    for c in ([(80, -40), (80, 760), (520, 760), (520, -40)],      # outer, clockwise
              [(130, 10), (470, 10), (470, 710), (130, 710)]):      # inner, counter
        pen.moveTo(c[0])
        for p in c[1:]:
            pen.lineTo(p)
        pen.closePath()
    return pen.glyph()


def glyph_from_master(master):
    pen = TTGlyphPen(None)
    for c in master["contours"]:
        pen.moveTo(tuple(c[0]))
        for p in c[1:]:
            pen.lineTo(tuple(p))
        pen.closePath()
    return pen.glyph()


LICENCE_URLS = {"OFL-1.1": "https://openfontlicense.org",
                "GPL-3.0-or-later WITH Font-exception-2.0": "https://www.gnu.org/licenses/gpl-3.0.html",
                "Apache-2.0": "https://www.apache.org/licenses/LICENSE-2.0"}


def font_copyright(terms) -> str:
    return "; ".join(["EmoNexus house glyphs: the registry's owner"] + terms["copyrights"])


def font_licence_description(terms) -> str:
    """The text of name ID 13: the terms and why, so the font file says it itself."""
    parts = [f"This font is licensed under {terms['license']}."]
    for lic, fonts in terms["sources"].items():
        parts.append(f"It holds modified outlines from {', '.join(fonts)} ({lic}).")
    return " ".join(parts + terms["notes"])


def build_house_font(project, path=None):
    path = path or project.font_path
    drawn = [e for e in project.entries if e.get("artwork")]
    if not drawn:
        raise Refusal("ARTWORK_MISSING", "no emoglyph in this registry has artwork yet")
    order = [".notdef"] + [e["glyph_name"] for e in drawn]
    glyphs = {".notdef": _notdef()}
    metrics = {".notdef": (600, 80)}
    cmap = {}
    for e in drawn:
        m = read_master(project.artwork_path(e))
        glyphs[e["glyph_name"]] = glyph_from_master(m)
        metrics[e["glyph_name"]] = (ADVANCE, min(p[0] for c in m["contours"] for p in c))
        cmap[parse_cp(e["address"])] = e["glyph_name"]
    reg = project.reg
    terms = house_font_terms(project)
    check_font_name("EmoNexus House Font", terms)
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT)
    fb.setupNameTable({
        "familyName": "EmoNexus House Font",
        "styleName": "Regular",
        "uniqueFontIdentifier": f"EmoNexus House Font; registry {reg['identity']}",
        "fullName": "EmoNexus House Font Regular",
        "psName": "EmoNexusHouseFont-Regular",
        "version": f"Version 0.2; {len(drawn)} emoglyphs",
        "description": f"Registry: {reg.get('name')} ({reg['identity']}). Made with EmoNexus.",
        "copyright": font_copyright(terms),
        "licenseDescription": font_licence_description(terms),
        "licenseInfoURL": LICENCE_URLS.get(terms["license"], ""),
    })
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=DESCENT, usWinAscent=ASCENT, usWinDescent=-DESCENT)
    fb.setupPost()
    fb.font["head"].created = FIXED_TS
    fb.font["head"].modified = FIXED_TS
    fb.save(path)
    return path


def font_carries(font_path, address: str, master) -> None:
    """Verification: the font maps the address to a glyph drawn exactly as the master."""
    f = TTFont(font_path)
    gname = f.getBestCmap().get(parse_cp(address))
    if not gname:
        raise Refusal("FONT_MISMATCH", f"{address} is not in the font's character map")
    rec = RecordingPen()
    f.getGlyphSet()[gname].draw(rec)
    got, cur = [], None
    for op, args in rec.value:
        if op == "moveTo":
            cur = [list(args[0])]
        elif op == "lineTo":
            cur.append(list(args[0]))
        elif op in ("closePath", "endPath"):
            got.append(cur)
        else:
            raise Refusal("FONT_MISMATCH", f"{address}: unexpected {op} in glyph")
    want = [[list(p) for p in c] for c in master["contours"]]
    if got != want:
        raise Refusal("FONT_MISMATCH", f"{address}: glyph outline differs from the artwork master")
