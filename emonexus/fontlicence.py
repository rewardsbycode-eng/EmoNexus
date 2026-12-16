"""Ingredient-font licences and the terms the house font must carry.

swirl-v1 artwork copies an ingredient's outline out of an installed font,
warps it and unions it into a new glyph. That glyph is a modified copy of the
source font's outline data, so the source font's licence follows it into the
house font (and into the UFO source that is made from the same outlines):

* SIL OFL 1.1 — a font made from OFL glyphs must itself be released under the
  OFL (OFL FAQ 3.2), with the copyright notices and the licence text.
* GNU GPL fonts (GNU FreeFont) — the font exception covers documents that
  embed *unaltered* portions; a font holding *altered* outlines is a modified
  version and must be released under the GPL.
* Bitstream Vera / Arev (DejaVu) — free to modify and ship if the notices go
  with every copy, the result is not named "Bitstream", "Vera", "Arev" or
  "Tavmjong Bah", and the font is not sold by itself.
* GNU Unifont — dual: OFL 1.1, or GPL 2+ with the font embedding exception.

This module reads each source font's own licence record (OpenType name IDs
0, 13 and 14), works out the one set of terms the house font can honestly
carry, and refuses when the mix has no settled answer. It is a rule of
thumb written into code, not legal advice: the owner decides before shipping.
"""
import os

from .errors import Refusal

LICENCE_DIR = os.path.join(os.path.dirname(__file__), "licences")

OFL = "OFL-1.1"
GPL3 = "GPL-3.0-or-later WITH Font-exception-2.0"
UNIFONT = "OFL-1.1 OR GPL-2.0-or-later WITH Font-exception-2.0"
VERA = "Bitstream-Vera"
APACHE = "Apache-2.0"
UNKNOWN = "UNKNOWN"

# Licence of the code and of hand-drawn artwork made with EmoNexus.
HOUSE_DEFAULT = APACHE

# Fallback by family name, used only when a font's own licence record cannot
# be read (e.g. re-building an old registry where the source font is absent).
KNOWN_FAMILIES = [
    ("DejaVu", VERA), ("Bitstream Vera", VERA),
    ("FreeSerif", GPL3), ("FreeSans", GPL3), ("FreeMono", GPL3),
    ("Unifont", UNIFONT),
    ("Noto", OFL),
]

# A house may choose the licence its font ships under (`emonexus init
# --font-licence`). Drawing then takes ingredients only from fonts whose
# licence lets a modified copy ship under that choice.
TARGETS = {"auto": None, "OFL-1.1": OFL, "GPL-3.0-or-later": GPL3, "Apache-2.0": APACHE}
ALLOWED = {
    OFL: {OFL, UNIFONT, VERA, APACHE},
    GPL3: {GPL3, "GPL-3.0-or-later", "GPL-2.0-or-later", "GPL-2.0-or-later WITH Font-exception-2.0", UNIFONT},
    APACHE: {APACHE, VERA},
}

LICENCE_TEXTS = {   # SPDX id -> files in emonexus/licences/
    OFL: ["OFL-1.1.txt"],
    GPL3: ["GPL-3.0.txt", "Font-exception-2.0.txt"],
    "GPL-2.0-or-later WITH Font-exception-2.0": ["GPL-2.0.txt", "Font-exception-2.0.txt"],
    VERA: ["Bitstream-Vera.txt", "Arev.txt", "DejaVu-changes.txt"],
}

VERA_NOTE = ("Shapes from Bitstream Vera / DejaVu: the Bitstream Vera and Arev notices travel with the font, "
             "its name must not contain Bitstream, Vera, Arev or Tavmjong Bah, and it may not be sold by itself.")

# Words a font holding Vera/Arev-derived outlines may not carry in its name.
VERA_RESERVED = ["Bitstream", "Vera", "Arev", "Tavmjong Bah"]


def classify_text(text: str) -> str:
    """SPDX-style licence id from a font's licence description (name ID 13)."""
    t = (text or "").lower()
    ofl = "open font license" in t or "scripts.sil.org/ofl" in t or "openfontlicense.org" in t
    gpl = "general public license" in t or "gnu gpl" in t
    if ofl and gpl:
        return UNIFONT
    if ofl:
        return OFL
    if gpl:
        if "version 2" in t and "version 3" not in t:
            return "GPL-2.0-or-later WITH Font-exception-2.0" if "exception" in t else "GPL-2.0-or-later"
        return GPL3 if "special exception" in t or "font exception" in t else "GPL-3.0-or-later"
    if "bitstream vera" in t or "arev fonts" in t:
        return VERA
    if "apache license" in t:
        return APACHE
    return UNKNOWN


def classify_font(path) -> dict:
    """Read a font file's own licence record."""
    from fontTools.ttLib import TTFont
    name = TTFont(path, lazy=True)["name"]
    desc = name.getDebugName(13) or ""
    lic = classify_text(desc)
    family = name.getDebugName(1) or os.path.basename(path)
    if lic == UNKNOWN:
        lic = by_family(family)
    return {"license": lic, "copyright": (name.getDebugName(0) or "").strip(),
            "license_url": (name.getDebugName(14) or "").strip()}


def by_family(family: str) -> str:
    for prefix, lic in KNOWN_FAMILIES:
        if (family or "").startswith(prefix):
            return lic
    return UNKNOWN


def source_licence(src: dict) -> str:
    """Licence of one recorded artwork source; old recipes lack the field."""
    return src.get("license") or by_family(src.get("font", ""))


def target_of(project):
    reg = getattr(project, "reg", None) or {}
    return reg.get("house_font_license_target")


def filter_sources(paths, target):
    """Keep only outline fonts whose licence fits the house's chosen font
    licence. Unifont (pixel-style outlines) goes last."""
    if not target:
        return list(paths)
    keep = []
    for p in paths:
        try:
            lic = classify_font(p)["license"]
        except Exception:
            continue
        if lic in ALLOWED[target]:
            keep.append((lic == UNIFONT, p))
    return [p for _, p in sorted(keep, key=lambda t: t[0])]


def _is_gpl(lic):
    return lic.startswith("GPL-")


def house_font_terms(project) -> dict:
    """The terms the house font (and its UFO source) must ship under.

    Returns {"license", "sources": {licence: [font, ...]}, "notes": [...]}.
    Refuses FONT_LICENCE_UNKNOWN or FONT_LICENCE_CONFLICT when no single set
    of terms satisfies every ingredient font."""
    used = {}
    copyrights = []
    for e in project.entries:
        art = e.get("artwork") or {}
        for s in art.get("sources", []):
            lic = source_licence(s)
            used.setdefault(lic, set()).add(s.get("font", s.get("file", "?")))
            if s.get("copyright") and s["copyright"] not in copyrights:
                copyrights.append(s["copyright"])
    lics = set(used)
    notes = []
    if UNKNOWN in lics:
        raise Refusal("FONT_LICENCE_UNKNOWN",
                      f"no licence could be read for {', '.join(sorted(used[UNKNOWN]))}; "
                      "draw those ingredients from a font whose licence is known")
    target = target_of(project)
    if target:
        bad = sorted(f for l in lics - ALLOWED[target] for f in used[l])
        if bad:
            raise Refusal("FONT_LICENCE_CONFLICT",
                          f"this house ships its font under {target}, but shapes from {', '.join(bad)} "
                          "do not allow that; redraw those emoglyphs")
        notes = []
        if target == GPL3 and UNIFONT in lics:
            notes.append("Unifont shapes taken under its GPL-2.0-or-later option, carried as GPL-3.0-or-later.")
        if target == OFL and UNIFONT in lics:
            notes.append("Unifont shapes taken under its OFL-1.1 option.")
        if VERA in lics:
            notes.append(VERA_NOTE)
        notes.append(f"The house chose {target} for its font and UFO source. EmoNexus's own code stays "
                     f"{HOUSE_DEFAULT}; documents and pages that only use the font are not covered by the font's "
                     "licence." + (" The font exception is extended to this font." if target == GPL3 else ""))
        return {"license": target, "sources": {l: sorted(f) for l, f in sorted(used.items())},
                "copyrights": copyrights, "notes": notes}
    gpl_only = {l for l in lics if _is_gpl(l)}
    ofl_only = {l for l in lics if l == OFL}
    if gpl_only and ofl_only:
        raise Refusal("FONT_LICENCE_CONFLICT",
                      f"OFL-only shapes ({', '.join(sorted(used[OFL]))}) and GPL-only shapes "
                      f"({', '.join(sorted(f for l in gpl_only for f in used[l]))}) cannot share one font")
    if gpl_only and VERA in lics:
        raise Refusal("FONT_LICENCE_CONFLICT",
                      f"Bitstream Vera shapes ({', '.join(sorted(used[VERA]))}) carry a no-sale-by-itself term "
                      "that the GPL does not allow as an added restriction; GPL-only shapes "
                      f"({', '.join(sorted(f for l in gpl_only for f in used[l]))}) cannot share a font with them")
    if gpl_only:
        house = GPL3
        if UNIFONT in lics:
            notes.append("Unifont shapes taken under its GPL-2.0-or-later option, carried as GPL-3.0-or-later.")
    elif OFL in lics or UNIFONT in lics:
        house = OFL
        if UNIFONT in lics:
            notes.append("Unifont shapes taken under its OFL-1.1 option.")
    else:
        house = HOUSE_DEFAULT
    if VERA in lics:
        notes.append(VERA_NOTE)
    if house != HOUSE_DEFAULT:
        notes.append(f"The house font and its UFO source are released under {house} because they hold modified "
                     f"outlines from those fonts. EmoNexus's own code stays {HOUSE_DEFAULT}; documents and pages "
                     "that only use the font are not covered by the font's licence.")
    return {"license": house, "sources": {l: sorted(f) for l, f in sorted(used.items())},
            "copyrights": copyrights, "notes": notes}


def licence_files(terms) -> list:
    """Licence text files that must travel with the house font."""
    need = []
    for lic in [terms["license"]] + list(terms["sources"]):
        for fn in LICENCE_TEXTS.get(lic, []):
            if lic == UNIFONT:
                continue
            if fn not in need:
                need.append(fn)
    if UNIFONT in terms["sources"]:
        for fn in LICENCE_TEXTS[OFL] + LICENCE_TEXTS["GPL-2.0-or-later WITH Font-exception-2.0"]:
            if fn not in need:
                need.append(fn)
    return [os.path.join(LICENCE_DIR, fn) for fn in need]


def check_font_name(name: str, terms) -> None:
    if VERA in terms["sources"]:
        for w in VERA_RESERVED:
            if w.lower() in (name or "").lower():
                raise Refusal("FONT_LICENCE_CONFLICT", f"font name {name!r} contains {w!r}, reserved by the Vera/Arev licence")
