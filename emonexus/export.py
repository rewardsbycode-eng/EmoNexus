"""The Export and Plugin Road — a project's emoglyphs travel outward,
with their registry identity attached.

The bundle holds the house font (TTF, plus WOFF2 when `brotli` is
installed), the image set, the registry and receipt book as open JSON, the
web plugin (`emoglyph.js` + `emonexus.css`), a surface page (`index.html`),
and a `manifest.json` that names the home registry and hashes every file.
A `.zip` of the bundle is deterministic: fixed timestamps, sorted names.
"""
import json
import os
import shutil
import zipfile

from . import __version__
from .canon import canonical_json, sha256_file, sha256_text
from .errors import Refusal
from .web import component_js, font_css, surface_html

ZIP_TS = (2026, 12, 6, 0, 0, 0)


def export_bundle(project, out_dir, make_zip=False):
    hf = project.reg.get("house_font")
    if not hf:
        raise Refusal("FONT_MISMATCH", "no house font built yet; run `emonexus build`")
    if os.path.exists(out_dir) and os.listdir(out_dir):
        if not os.path.exists(os.path.join(out_dir, "manifest.json")):
            raise Refusal("ALREADY_A_PROJECT", f"{out_dir} is not empty and is not an EmoNexus export; choose an empty folder")
        shutil.rmtree(out_dir)
    os.makedirs(os.path.join(out_dir, "fonts"), exist_ok=True)
    font_src = os.path.join(project.dir, hf["file"])
    shutil.copyfile(font_src, os.path.join(out_dir, "fonts", "emonexus-house-font.ttf"))
    woff2 = None
    try:
        from fontTools.ttLib import TTFont
        import brotli  # noqa: F401
        f = TTFont(font_src)
        f.flavor = "woff2"
        f.save(os.path.join(out_dir, "fonts", "emonexus-house-font.woff2"))
        woff2 = "fonts/emonexus-house-font.woff2"
    except ImportError:
        pass
    for e in project.entries:
        for im in (e.get("images") or {}).values():
            src = os.path.join(project.dir, im["file"])
            dst = os.path.join(out_dir, "images", e["glyph_name"], os.path.basename(src))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
    shutil.copyfile(project.registry_path, os.path.join(out_dir, "registry.json"))
    shutil.copyfile(project.book_path, os.path.join(out_dir, "receipts.jsonl"))
    with open(os.path.join(out_dir, "emonexus.css"), "w", encoding="utf-8") as f:
        f.write(font_css("fonts/emonexus-house-font.ttf", woff2))
    with open(os.path.join(out_dir, "emoglyph.js"), "w", encoding="utf-8") as f:
        f.write(component_js())
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(surface_html(project.reg))
    files = {}
    for dp, _, fns in os.walk(out_dir):
        for fn in fns:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, out_dir).replace(os.sep, "/")
            if rel != "manifest.json":
                files[rel] = sha256_file(p)
    manifest = {
        "emonexus_export": 1,
        "made_with": f"EmoNexus {__version__}",
        "home_registry": {"name": project.reg.get("name"), "identity": project.reg["identity"]},
        "license": "Apache-2.0",
        "emoglyphs": [{"address": e["address"], "name": e["name"], "rung": e.get("rung"), "status": e["status"]}
                      for e in project.entries if e.get("artwork")],
        "files": dict(sorted(files.items())),
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    mhash = sha256_file(os.path.join(out_dir, "manifest.json"))
    zpath = None
    if make_zip:
        zpath = out_dir.rstrip("/\\") + ".zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for rel in sorted(list(files) + ["manifest.json"]):
                zi = zipfile.ZipInfo(rel, date_time=ZIP_TS)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                with open(os.path.join(out_dir, rel), "rb") as f:
                    z.writestr(zi, f.read())
    project.receipt("export_sent", manifest_sha256=mhash, files=len(files) + 1,
                    zip_sha256=sha256_file(zpath) if zpath else None)
    return out_dir, mhash, zpath
