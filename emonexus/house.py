"""The House Naming Law, as the tool applies it.

Text of record: docs/house-naming-law-v1-2026-12-07.md (ruled by AVS,
recorded by MS). What the tool does with each part:

1. Activation mark — every activation (`emonexus init`, the surface page,
   the editor plugins) says "A product of MathSphere Nexus" and shows the
   emblem of record where the emblem file is supplied. The emblem images are
   not in this repository; the tool never draws a stand-in for them.
2. Claim scope — the mark claims the product, not every component in it;
   open-source parts keep their own authorship (see NOTICE, and the
   ingredient-font credits written into every export).
3. Names as settled — house names must appear exactly as ruled; a
   compressed, flattened or re-spaced form is refused as
   HOUSE_NAME_MISSPELLED. A coined name is recorded only with the name of
   the person who confirmed its exact spelling.
4. Identity line — surfaces that plug into another tool carry
   "We are not <tool>. We are who we are." in the law's general form.
"""
import os
import re

from .errors import Refusal

ACTIVATION_MARK = "A product of MathSphere Nexus"

# Settled forms (law §3). Each key lists every spelling the law allows.
SETTLED = {
    "MathSphere Nexus": ["MathSphere Nexus", "Math Sphere Nexus"],   # umbrella; spaced wordmark
    "EmoNexus": ["EmoNexus"],
    "EstoIgnisForge": ["EstoIgnisForge"],
    "SymDevLab": ["SymDevLab"],
    "NexuShell": ["NexuShell"],
    "OurDevSphereRecords MCP": ["OurDevSphereRecords MCP"],
    "Wizard Central": ["Wizard Central"],
    "3.6.9 Task Ladder": ["3.6.9 Task Ladder"],
}

# Emblem of record (law §1). File names the tool looks for; never invented.
EMBLEM_FILES = {
    "public_face": "mathsphere-nexus-logo.png",       # blue and purple MN logo
    "legal_weight": "mathsphere-nexus-seal.png",      # red and white corporate seal
}

IDENTITY_FORM = ("We are not {tool}. We are who we are. The house teaches {tool} and plugs into it "
                 "because it is useful to you; nothing of theirs is claimed as ours.")


def identity_line(tool: str) -> str:
    return IDENTITY_FORM.format(tool=tool)


def _pattern(name):
    letters = [c for c in name if c.isalnum()]
    sep = r"[\s\-_.·']*"
    return re.compile(r"(?<![0-9A-Za-z])" + sep.join(re.escape(c) for c in letters) + r"(?![0-9A-Za-z])", re.IGNORECASE)


_PATTERNS = {k: _pattern(k) for k in SETTLED}


def check_house_names(text: str, where="name"):
    """Refuse any house name that is not in a settled form (law §3)."""
    if not text:
        return text
    for canon, pat in _PATTERNS.items():
        for m in pat.finditer(text):
            if re.sub(r"\s+", " ", m.group(0)) not in SETTLED[canon]:   # a line wrap reads as a space
                raise Refusal("HOUSE_NAME_MISSPELLED",
                              f"{where} has {m.group(0)!r}; the settled form is {' or '.join(repr(s) for s in SETTLED[canon])}")
    return text


def check_confirmed_by(confirmed_by, what):
    """Law §3: a coined name is confirmed in its exact spelling by the owner
    before it is recorded or shipped."""
    if not confirmed_by or not str(confirmed_by).strip():
        raise Refusal("NAME_NOT_CONFIRMED", f"{what}: give the person who confirmed its exact spelling (--confirmed-by)")
    return str(confirmed_by).strip()


def find_emblems(*dirs):
    """Return {register: path} for emblem files supplied in any of dirs."""
    found = {}
    for d in dirs:
        for reg, fn in EMBLEM_FILES.items():
            p = os.path.join(d, fn)
            if reg not in found and os.path.isfile(p):
                found[reg] = p
    return found


def activation_text(emblems=None) -> str:
    emblems = emblems or {}
    if "public_face" in emblems:
        shown = f"[emblem of record: {os.path.basename(emblems['public_face'])}]"
    else:
        shown = ("[emblem not supplied: place the MN logo at .emonexus/emblem/"
                 f"{EMBLEM_FILES['public_face']} to show it]")
    return f"{ACTIVATION_MARK}  {shown}"


CLAIM_SCOPE = ("\"A product of MathSphere Nexus\" claims the product: the house engineered it, created it, "
               "and stands behind it. It does not claim authorship of the open-source parts inside it, "
               "which keep their own authorship.")

OPEN_SOURCE_PARTS = [
    ("fontTools", "the fontTools authors", "MIT"),
    ("skia-pathops", "the skia-pathops authors and Google (Skia)", "BSD-3-Clause"),
    ("Pillow", "Jeffrey A. Clark and contributors", "MIT-CMU"),
    ("Playwright (optional, surface check)", "Microsoft", "Apache-2.0"),
    ("Brotli (optional, WOFF2)", "Google", "MIT"),
]


def credits(project):
    """Open-source parts and the outline fonts each emoglyph's shapes came from."""
    from .fontlicence import house_font_terms, source_licence
    fonts = {}
    for e in project.entries:
        for s in (e.get("artwork") or {}).get("sources", []):
            fonts.setdefault((s["font"], s["file"], s["font_sha256"], source_licence(s)), []).append(
                f"{s['code_point']} in {e['address']}")
    terms = house_font_terms(project)
    return {
        "house_font_license": terms,
        "claim_scope": CLAIM_SCOPE,
        "open_source_parts": [{"name": n, "authors": a, "license": l} for n, a, l in OPEN_SOURCE_PARTS],
        "ingredient_outline_fonts": [
            {"font": f, "file": fn, "sha256": h, "license": lic, "used_for": sorted(u),
             "note": "outline shapes keep their font's own authorship and license"}
            for (f, fn, h, lic), u in sorted(fonts.items())],
    }


def notice_text(project) -> str:
    c = credits(project)
    lines = [ACTIVATION_MARK, "", c["claim_scope"], "", "Open-source parts:"]
    lines += [f"  - {p['name']} — {p['authors']} ({p['license']})" for p in c["open_source_parts"]]
    lines += ["", "Ingredient outline fonts (shapes drawn from them keep their own authorship and license):"]
    if c["ingredient_outline_fonts"]:
        lines += [f"  - {f['font']} ({f['file']}, sha256 {f['sha256'][:16]}…, {f['license']}): "
                  f"{', '.join(f['used_for'])}"
                  for f in c["ingredient_outline_fonts"]]
    else:
        lines.append("  - none (hand-drawn artwork only)")
    t = c["house_font_license"]
    lines += ["", f"House font licence: {t['license']}"]
    lines += [f"  {n}" for n in t["notes"]]
    if t["copyrights"]:
        lines += ["", "Copyright notices of the ingredient fonts:"] + [f"  - {' / '.join(x.splitlines())}" for x in t["copyrights"]]
    lines += ["", "Full licence texts are in LICENSES/ beside this file."]
    return "\n".join(lines) + "\n"
