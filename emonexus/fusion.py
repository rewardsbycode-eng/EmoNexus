"""The Fusion Point — the one doorway every emoglyph passes through,
and the nine steps of making one.

    1. choose ingredients        -> declare()
    2. declare name and meaning  -> declare()
    3. draw the glyph            -> draw()
    4. assign the address        -> declare()
    5. record recipe, receipt    -> declare() / draw()
    6. build the house font      -> build()
    7. verify                    -> verify.verify_local / verify.verify_surface
    8. export the image set      -> export_images()

Order note: the image set is rendered *before* the surface check, because
step 7 checks the image fallback too (components doc, step 7), and it cannot
check an image that does not exist yet.
    9. publish                   -> publish()
"""
import json
import os
import re
import unicodedata

from . import artwork as art
from .canon import canonical_json, fmt_cp, parse_cp, sha256_file
from .errors import Refusal
from .font import build_house_font
from .images import export_images as _export_images
from .ingredients import read_recipe
from .house import check_confirmed_by, check_house_names
from .project import RUNG_TEXT, check_address, check_name, glyph_name_for

_LANG = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")


def _recipe_key(recipe):
    return tuple(i["code_point"] for i in recipe)


def set_rung(entry, rung, note):
    entry["rung"] = rung
    entry["rung_note"] = f"rung {rung} ({RUNG_TEXT[rung]}): {note}"


def declare(project, ingredients, name, meaning, address=None, lang="en", confirmed_by=None):
    recipe = read_recipe(ingredients)
    name = check_name(name)
    confirmed_by = check_confirmed_by(confirmed_by, f"name {name!r}")
    if not isinstance(meaning, str) or not meaning.strip():
        raise Refusal("NAME_INVALID", "a fusion must state its meaning")
    meaning = check_house_names(unicodedata.normalize("NFC", meaning.strip()), "meaning")
    check_lang(lang)
    for e in project.entries:
        if e["name"].casefold() == name.casefold():
            raise Refusal("NAME_TAKEN", f"{name!r} is {e['address']}")
        if _recipe_key(e["recipe"]) == _recipe_key(recipe):
            raise Refusal("RECIPE_ALREADY_FUSED", f"{' + '.join(_recipe_key(recipe))} is {e['address']} {e['name']!r}")
    if address is None:
        cp = project.next_free_address()
    else:
        cp = parse_cp(address) if isinstance(address, str) else int(address)
        check_address(cp)
        if cp == 0xE000:
            raise Refusal("ADDRESS_OUT_OF_RANGE", "U+E000 is left unassigned by this registry")
        for e in project.entries:
            if parse_cp(e["address"]) == cp:
                raise Refusal("ADDRESS_TAKEN", f"{fmt_cp(cp)} is {e['name']!r}")
    entry = {
        "address": fmt_cp(cp),
        "char": chr(cp),
        "glyph_name": glyph_name_for(cp),
        "name": name,
        "meaning": meaning,
        "recipe": recipe,
        "labels": {lang: {"name": name, "meaning": meaning, "confirmed_by": confirmed_by}},
        "name_confirmed_by": confirmed_by,
        "status": "declared",
    }
    set_rung(entry, 1, "recipe read and checked against the Unicode database")
    project.entries.append(entry)
    project.save()
    project.receipt("fusion_declared", address=entry["address"], name=name, name_confirmed_by=confirmed_by,
                    recipe_code_points=list(_recipe_key(recipe)), unicode_version=unicodedata.unidata_version)
    return entry


def draw(project, key, source_fonts=None, artwork_file=None):
    entry = project.get(key)
    if entry["status"] == "published":
        raise Refusal("ALREADY_PUBLISHED", f"{entry['address']} {entry['name']!r}; fuse a new emoglyph instead")
    if artwork_file:
        master = art.read_master(artwork_file)
        how = {"method": "hand-drawn", "source_file": os.path.basename(artwork_file)}
    else:
        from .fontlicence import filter_sources, target_of
        master, prov = art.fuse_artwork(entry["recipe"],
                                        filter_sources(art.outline_sources(source_fonts), target_of(project)))
        how = {"method": art.METHOD, "sources": prov,
               "parameters": {"stream_box": art.STREAM_BOX, "stream_offset": art.STREAM_OFFSET,
                              "swirl_radius": art.SWIRL_RADIUS, "swirl_strength": art.SWIRL_STRENGTH,
                              "step": art.STEP, "curve_steps": art.CURVE_STEPS}}
    path = project.artwork_path(entry)
    art.write_master(path, master)
    h = art.master_hash(master)
    entry["artwork"] = dict(how, file=os.path.relpath(path, project.dir), sha256=h)
    entry["status"] = "drawn"
    entry.pop("images", None)
    if entry.pop("surface_check", None) is not None or entry.get("rung", 1) > 1:
        # New artwork: earlier checks no longer speak for it.
        set_rung(entry, 1, "artwork redrawn; every check must run again")
    project.save()
    project.receipt("artwork_drawn", address=entry["address"], artwork_sha256=h, method=how["method"])
    return entry


def build(project):
    path = build_house_font(project)
    h = sha256_file(path)
    project.reg["house_font"] = {"file": os.path.relpath(path, project.dir), "sha256": h,
                                 "addresses": [e["address"] for e in project.entries if e.get("artwork")]}
    for e in project.entries:
        if e.get("artwork") and e["status"] == "drawn":
            e["status"] = "built"
    project.save()
    project.receipt("font_built", font_sha256=h, addresses=project.reg["house_font"]["addresses"])
    return path, h


def export_images(project, key):
    entry = project.get(key)
    if not entry.get("artwork"):
        raise Refusal("ARTWORK_MISSING", entry["address"])
    if entry["address"] not in project.reg.get("house_font", {}).get("addresses", []):
        raise Refusal("FONT_MISMATCH", f"{entry['address']} is not in the built font; run `emonexus build`")
    files = _export_images(project, entry)
    entry["images"] = files
    if entry["status"] == "built":
        entry["status"] = "exported"
    project.save()
    project.receipt("images_exported", address=entry["address"],
                    images={k: v["sha256"] for k, v in sorted(files.items())})
    return files


def check_lang(lang):
    if not isinstance(lang, str) or not _LANG.match(lang):
        raise Refusal("BAD_LANGUAGE_TAG", repr(lang))


def set_label(project, key, lang, name, meaning, confirmed_by=None):
    """The Label: the part that translates. Labels are written by people;
    EmoNexus records them, it does not machine-translate them."""
    entry = project.get(key)
    check_lang(lang)
    name = unicodedata.normalize("NFC", (name or "").strip())
    meaning = unicodedata.normalize("NFC", (meaning or "").strip())
    if not name or not meaning:
        raise Refusal("NAME_INVALID", "a label needs both a name and a meaning")
    name = check_name(name, label=f"{lang} label")
    check_house_names(meaning, f"{lang} meaning")
    confirmed_by = check_confirmed_by(confirmed_by, f"{lang} label {name!r}")
    entry.setdefault("labels", {})[lang] = {"name": name, "meaning": meaning, "confirmed_by": confirmed_by}
    project.save()
    project.receipt("label_set", address=entry["address"], lang=lang, name=name, meaning=meaning,
                    confirmed_by=confirmed_by)
    return entry


def publish(project, key, by):
    """Step 9, on a person's word: the entry is published and the task
    stands complete (rung 9). Requires a passed surface verification (rung 7)
    and an exported image set."""
    entry = project.get(key)
    if entry.get("rung") not in (7, 9) or not entry.get("surface_check"):
        raise Refusal("NOT_VERIFIED", f"{entry['address']} stands at rung {entry.get('rung')}; run `emonexus verify --surface`")
    if not entry.get("images"):
        raise Refusal("NOT_EXPORTED", entry["address"])
    if not by or not by.strip():
        raise Refusal("NAME_INVALID", "publishing is a person's word; give --by")
    entry["status"] = "published"
    entry["published_by"] = by.strip()
    set_rung(entry, 9, f"published on {by.strip()}'s word after the surface check passed")
    project.save()
    project.receipt("published", address=entry["address"], by=by.strip(),
                    artwork_sha256=entry["artwork"]["sha256"], font_sha256=project.reg["house_font"]["sha256"])
    return entry


def record_assistance(project, clash, assistant, proposal, outcome):
    """Principle 8: assistance advises; determinism decides. Recording only —
    this changes no registry state. Any proposal must still go through the
    same deterministic commands and pass the same checks."""
    if clash not in Refusal.CODES:
        raise Refusal("BAD_FORM", f"clash must be a refusal code, got {clash!r}")
    for label, v in (("assistant", assistant), ("proposal", proposal), ("outcome", outcome)):
        if not v or not v.strip():
            raise Refusal("NAME_INVALID", f"{label} is required")
    return project.receipt("assistance_used", clash=clash, assistant=assistant.strip(),
                           proposal=proposal.strip(), outcome=outcome.strip())
