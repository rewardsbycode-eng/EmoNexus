"""Export and Plugin Road, part two: what the editors take in.

* Font editors (FontForge, Glyphs, FontLab, RoboFont, and any UFO-reading
  editor): a UFO 3 source of the house font, every glyph carrying its
  address, name, recipe, artwork hash and home registry in its lib.
* Design tools: `emoglyphs.json` (SVG + labels per emoglyph) for the
  Figma plugin in plugins/figma/, and for any tool that takes SVG.
* Text editors: the VS Code extension in plugins/vscode/ reads a project's
  .emonexus/registry.json directly; nothing extra needs exporting.
"""
import json
import os
import shutil

from fontTools.ufoLib import UFOWriter
from fontTools.ufoLib.glifLib import GlyphSet  # noqa: F401  (documented dependency)

from .artwork import ADVANCE, ASCENT, DESCENT, UPM, read_master, to_svg
from .canon import parse_cp
from .house import ACTIVATION_MARK

LIB_KEY = "com.mathspherenexus.emonexus"


class _G:
    def __init__(self, width, unicodes, lib):
        self.width, self.unicodes, self.lib = width, unicodes, lib


def write_ufo(project, path):
    if os.path.exists(path):
        shutil.rmtree(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    reg = project.reg
    from .font import LICENCE_URLS, font_copyright, font_licence_description
    from .fontlicence import house_font_terms
    terms = house_font_terms(project)
    w = UFOWriter(path, formatVersion=3)
    w.writeInfo(type("Info", (), dict(
        familyName="EmoNexus House Font", styleName="Regular", unitsPerEm=UPM,
        ascender=ASCENT, descender=DESCENT, versionMajor=0, versionMinor=2,
        copyright=font_copyright(terms), openTypeNameLicense=font_licence_description(terms),
        openTypeNameLicenseURL=LICENCE_URLS.get(terms["license"], ""),
        note=f"Home registry: {reg.get('name')} ({reg['identity']}). {ACTIVATION_MARK}.",
    ))())
    gs = w.getGlyphSet()
    order = []
    for e in project.entries:
        if not e.get("artwork"):
            continue
        m = read_master(project.artwork_path(e))

        def draw(pen, m=m):
            for c in m["contours"]:
                pen.beginPath()
                for x, y in c:
                    pen.addPoint((x, y), segmentType="line")
                pen.endPath()

        lib = {f"{LIB_KEY}.address": e["address"], f"{LIB_KEY}.name": e["name"],
               f"{LIB_KEY}.meaning": e["meaning"], f"{LIB_KEY}.artwork_sha256": e["artwork"]["sha256"],
               f"{LIB_KEY}.recipe": [i["code_point"] for i in e["recipe"]],
               f"{LIB_KEY}.registry": reg["identity"], f"{LIB_KEY}.rung": e.get("rung")}
        gs.writeGlyph(e["glyph_name"], _G(ADVANCE, [parse_cp(e["address"])], lib), draw)
        order.append(e["glyph_name"])
    gs.writeContents()
    w.writeLayerContents()
    w.writeLib({"public.glyphOrder": order, f"{LIB_KEY}.registry": reg["identity"],
                f"{LIB_KEY}.registry_name": reg.get("name"), f"{LIB_KEY}.mark": ACTIVATION_MARK})
    w.close()
    return path


def design_json(project) -> dict:
    reg = project.reg
    out = []
    for e in project.entries:
        if not e.get("artwork"):
            continue
        out.append({"address": e["address"], "char": e["char"], "glyph_name": e["glyph_name"],
                    "name": e["name"], "meaning": e["meaning"], "labels": e.get("labels", {}),
                    "recipe": [i["code_point"] for i in e["recipe"]], "rung": e.get("rung"),
                    "artwork_sha256": e["artwork"]["sha256"],
                    "svg": to_svg(read_master(project.artwork_path(e)))})
    return {"emonexus_design": 1, "mark": ACTIVATION_MARK,
            "home_registry": {"name": reg.get("name"), "identity": reg["identity"]}, "emoglyphs": out}


def write_design_json(project, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(design_json(project), f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    return path
