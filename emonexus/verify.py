"""The Verification — proof that each character is what the registry says.

Local checks (no browser):
  * the Receipt Book's hash chain holds, and the registry's identity is its genesis
  * no two entries share an address or a name; every address is Private Use
  * every recipe entry matches the Unicode database
  * every artwork master hashes to its recorded hash
  * the house font hashes to its recorded hash and carries each glyph exactly
  * every exported image hashes to its recorded hash
  * where the swirl-v1 source fonts are present with the same hashes, the
    artwork is re-derived from the recipe and must match (otherwise this is
    reported as "not re-derivable here", never as a pass)

Surface check (a real browser, through the real entry point):
  * the character is typed into a text field styled with the house font
  * the field's value must be exactly that one code point
  * the rendered ink must match the glyph's own image (overlap >= 0.80)
  * with the font withheld, the display rule must fall back to the image
"""
import base64
import json
import os

from . import artwork as art
from . import receipts
from .canon import parse_cp, sha256_file
from .errors import Refusal
from .font import font_carries
from .fusion import set_rung
from .ingredients import check_recipe_entry

IOU_THRESHOLD = 0.80


def _rederive(entry):
    a = entry["artwork"]
    if a.get("method") != art.METHOD:
        return "hand-drawn: nothing to re-derive"
    want = {s["code_point"]: s for s in a["sources"]}
    found = {}
    for path in art.outline_sources():
        h = sha256_file(path)
        for cp, s in want.items():
            if cp not in found and s["font_sha256"] == h:
                found[cp] = path
    if len(found) < len(want):
        return "not re-derivable here (source fonts with the recorded hashes are not installed)"
    # Re-derive using exactly the recorded font for each ingredient.
    master, _ = art.fuse_artwork(entry["recipe"], [], pinned=found)
    if art.master_hash(master) != a["sha256"]:
        raise Refusal("HASH_MISMATCH", f"{entry['address']}: re-derived artwork differs from the recorded master")
    return "re-derived from the recipe: match"


def verify_local(project, grade=True):
    """Run every local check. Returns a report dict; raises the first refusal.
    A refusal is itself receipted (when the book's own chain still holds)."""
    try:
        return _verify_local(project, grade)
    except Refusal as r:
        if grade and r.code != "CHAIN_BROKEN":
            project.receipt("verification_failed", scope="local", refusal=r.code, detail=r.detail)
        raise


def _verify_local(project, grade):
    report = {"registry": project.reg.get("name"), "identity": project.reg["identity"], "checks": [], "entries": {}}
    book = receipts.verify_book(project.book_path)
    if not book or book[0].get("kind") != "registry_created" or book[0]["entry_sha256"] != project.reg["identity"]:
        raise Refusal("CHAIN_BROKEN", "the registry identity is not the genesis receipt of this book")
    report["checks"].append(f"receipt book: {len(book)} receipts, chain holds")
    seen_a, seen_n = {}, {}
    for e in project.entries:
        cp = parse_cp(e["address"])
        if not (0xE000 <= cp <= 0xF8FF):
            raise Refusal("ADDRESS_OUT_OF_RANGE", e["address"])
        if cp in seen_a:
            raise Refusal("ADDRESS_TAKEN", f"{e['address']} is held twice")
        if e["name"].casefold() in seen_n:
            raise Refusal("NAME_TAKEN", f"{e['name']!r} is held twice")
        seen_a[cp] = seen_n[e["name"].casefold()] = e
        for ing in e["recipe"]:
            check_recipe_entry(ing)
    report["checks"].append(f"registry: {len(project.entries)} entries, addresses and names unique, recipes match Unicode")
    hf = project.reg.get("house_font")
    if hf:
        fp = os.path.join(project.dir, hf["file"])
        if not os.path.exists(fp) or sha256_file(fp) != hf["sha256"]:
            raise Refusal("HASH_MISMATCH", f"house font {hf['file']}")
        report["checks"].append("house font: hash matches")
        from fontTools.ttLib import TTFont
        from .fontlicence import house_font_terms
        terms = house_font_terms(project)
        said = TTFont(fp, lazy=True)["name"].getDebugName(13) or ""
        if not said.startswith(f"This font is licensed under {terms['license']}."):
            raise Refusal("FONT_LICENCE_CONFLICT",
                          f"the house font says {said[:80]!r}, but its ingredient fonts require {terms['license']}; "
                          "rebuild it with `emonexus build`")
        report["checks"].append(f"house font: licence {terms['license']} matches its ingredient fonts")
    for e in project.entries:
        lines = []
        if e.get("artwork"):
            m = art.read_master(os.path.join(project.dir, e["artwork"]["file"]))
            if art.master_hash(m) != e["artwork"]["sha256"]:
                raise Refusal("HASH_MISMATCH", f"{e['address']} artwork master")
            lines.append("artwork hash matches")
            lines.append(_rederive(e))
            if hf and e["address"] in hf["addresses"]:
                font_carries(os.path.join(project.dir, hf["file"]), e["address"], m)
                lines.append("house font carries the glyph exactly as drawn")
            else:
                lines.append("not yet in the house font")
        else:
            lines.append("no artwork yet")
        for k, im in sorted((e.get("images") or {}).items()):
            p = os.path.join(project.dir, im["file"])
            if not os.path.exists(p) or sha256_file(p) != im["sha256"]:
                raise Refusal("HASH_MISMATCH", f"{e['address']} image {k}")
        if e.get("images"):
            lines.append(f"{len(e['images'])} exported images: hashes match")
        report["entries"][e["address"]] = lines
    if grade:
        changed = False
        for e in project.entries:
            if e.get("artwork") and e["address"] in (hf or {}).get("addresses", []) and e.get("rung", 0) < 3:
                set_rung(e, 3, "local checks passed: hashes, recipe, font outline; the surface check is still to run")
                changed = True
        if changed:
            project.save()
        project.receipt("verification_passed", scope="local",
                        addresses=sorted(report["entries"]), checks=len(report["checks"]))
    return report


# ------------------------------------------------------------------ surface
def _launch(pw):
    exe = os.environ.get("EMONEXUS_CHROMIUM")
    tries = [dict(executable_path=exe)] if exe else []
    tries += [dict(), dict(executable_path="/opt/pw-browsers/chromium")]
    last = None
    for kw in tries:
        if kw.get("executable_path") and not os.path.exists(kw["executable_path"]):
            continue
        try:
            return pw.chromium.launch(args=["--no-sandbox"], **kw)
        except Exception as e:   # try the next browser
            last = e
    raise Refusal("SURFACE_UNAVAILABLE", f"no Chromium could be launched ({last})")


def _ink_mask(png_bytes, size):
    from io import BytesIO
    from PIL import Image
    img = Image.open(BytesIO(png_bytes)).convert("RGBA").resize((size, size))
    px = img.load()
    out = set()
    for y in range(size):
        for x in range(size):
            r, g, b, a = px[x, y]
            # ink = dark pixel on the white field, or opaque pixel on transparency
            if a > 128 and (r + g + b) / 3 < 128:
                out.add((x, y))
    return out


def _iou(a, b):
    if not a and not b:
        return 0.0
    return len(a & b) / max(1, len(a | b))


SURFACE_HTML = """<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:"EmoNexusHouseUnderTest";src:url(data:font/ttf;base64,%(font)s) format("truetype");}
body{margin:0;background:#fff}
textarea{font-family:"EmoNexusHouseUnderTest";font-size:%(px)dpx;line-height:%(px)dpx;width:%(px)dpx;height:%(px)dpx;
padding:0;margin:0;border:0;outline:0;resize:none;overflow:hidden;color:#1b1b1f;background:#fff;caret-color:transparent;display:block}
</style><textarea id="entry" spellcheck="false"></textarea>"""


def verify_surface(project, key=None):
    """Type each emoglyph into a real browser text field and check the render."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise Refusal("SURFACE_UNAVAILABLE", "install the surface extra: pip install 'emonexus[surface]'")
    hf = project.reg.get("house_font")
    if not hf:
        raise Refusal("FONT_MISMATCH", "no house font built yet; run `emonexus build`")
    verify_local(project, grade=False)
    font_b64 = base64.b64encode(open(os.path.join(project.dir, hf["file"]), "rb").read()).decode()
    from .web import component_js
    entries = [project.get(key)] if key else [e for e in project.entries if e["address"] in hf["addresses"]]
    results = {}
    px = 256
    with sync_playwright() as pw:
        browser = _launch(pw)
        try:
            page = browser.new_page(viewport={"width": 600, "height": 600})
            for e in entries:
                res = {"browser": f"Chromium {browser.version}"}
                try:
                    if not e.get("images"):
                        raise Refusal("NOT_EXPORTED", f"{e['address']}: export images first; the fallback is part of the check")
                    page.set_content(SURFACE_HTML % {"font": font_b64, "px": px})
                    page.evaluate("document.fonts.load('16px EmoNexusHouseUnderTest')")
                    page.wait_for_function("document.fonts.status === 'loaded'")
                    page.click("#entry")
                    page.keyboard.insert_text(e["char"])          # the real entry point: text input
                    value = page.eval_on_selector("#entry", "el => el.value")
                    if [hex(ord(c)) for c in value] != [hex(parse_cp(e["address"]))]:
                        raise Refusal("SURFACE_RENDER_FAILED", f"field holds {value!r}, expected one {e['address']}")
                    shot = page.locator("#entry").screenshot()
                    ref = open(os.path.join(project.dir, e["images"]["256.png"]["file"]), "rb").read()
                    iou = _iou(_ink_mask(shot, 64), _ink_mask(ref, 64))
                    res["typed_value"] = e["address"]
                    res["render_overlap"] = round(iou, 3)
                    if iou < IOU_THRESHOLD:
                        raise Refusal("SURFACE_RENDER_FAILED",
                                      f"{e['address']}: rendered ink overlaps the glyph's image by {iou:.2f} (< {IOU_THRESHOLD})")
                    # Display rule fallback: font withheld, the image must stand in.
                    img_b64 = base64.b64encode(open(os.path.join(project.dir, e["images"]["64.png"]["file"]), "rb").read()).decode()
                    page.set_content('<!doctype html><meta charset="utf-8"><body><emo-glyph id="g" address="%s" '
                                     'font-family="EmoNexusNotLoaded" src="data:image/png;base64,%s" label="%s"></emo-glyph>'
                                     '<script>%s</script>' % (e["address"], img_b64, e["name"], component_js()))
                    page.wait_for_function("document.querySelector('#g').dataset.mode")
                    mode = page.eval_on_selector("#g", "el => el.dataset.mode")
                    loaded = page.evaluate("() => { const i = document.querySelector('#g').shadowRoot.querySelector('img');"
                                           " return !!i && i.complete && i.naturalWidth > 0; }")
                    if mode != "image" or not loaded:
                        raise Refusal("SURFACE_RENDER_FAILED", f"{e['address']}: fallback mode={mode}, image loaded={loaded}")
                    res["fallback"] = "image stands in when the font is absent"
                    e["surface_check"] = res
                    if e["status"] in ("built", "exported"):
                        e["status"] = "verified"
                    if e.get("rung") != 9:
                        set_rung(e, 7, f"surface check passed in {res['browser']}: typed, rendered (overlap {res['render_overlap']}), fallback shown")
                    project.save()
                    project.receipt("verification_passed", scope="surface", address=e["address"],
                                    render_overlap=res["render_overlap"], browser=res["browser"])
                    results[e["address"]] = res
                except Refusal as r:
                    e.pop("surface_check", None)
                    set_rung(e, 8, f"surface check failed: {r.code} — {r.detail}")
                    project.save()
                    project.receipt("verification_failed", scope="surface", address=e["address"],
                                    refusal=r.code, detail=r.detail)
                    results[e["address"]] = {"refused": str(r)}
        finally:
            browser.close()
    return results
