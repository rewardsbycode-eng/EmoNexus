"""The Export and Plugin Road — a project's emoglyphs travel outward,
with their registry identity attached.

The bundle holds the house font (TTF, plus WOFF2 when `brotli` is
installed), a UFO 3 source for font editors, `design-tools/emoglyphs.json`
for the Figma plugin and other design tools, the image set, the registry and receipt book as open JSON, the
web plugin (`emoglyph.js` + `emonexus.css`), a surface page (`index.html`),
and a `manifest.json` that names the home registry and hashes every file.
A `.zip` of the bundle is deterministic: fixed timestamps, sorted names.
"""
import json
import os
import shutil
import tempfile
import zipfile

from . import __version__
from .canon import canonical_json, sha256_file, sha256_text
from .errors import Refusal
from .house import ACTIVATION_MARK, EMBLEM_FILES, credits, find_emblems, notice_text
from .web import component_js, font_css, surface_html

ZIP_TS = (2026, 12, 6, 0, 0, 0)


def export_bundle(project, out_dir, make_zip=False):
    """Build the bundle in a side folder, then move it into place, so a
    failed export never leaves a half-written folder behind."""
    final = out_dir.rstrip("/\\") or out_dir
    here = os.path.abspath(os.getcwd())
    if here == os.path.abspath(final) or here.startswith(os.path.join(os.path.abspath(final), "")):
        raise Refusal("EXPORT_DIR_IS_CURRENT", final)
    if os.path.exists(final) and os.listdir(final) and not _is_earlier_export(final):
        raise Refusal("EXPORT_DIR_NOT_EMPTY", f"{final}; choose an empty folder")
    # A fresh side folder with a unique name, so a folder the user already
    # has (say "out.partial") is never deleted.
    parent = os.path.dirname(os.path.abspath(final))
    os.makedirs(parent, exist_ok=True)
    work = tempfile.mkdtemp(prefix=os.path.basename(os.path.abspath(final)) + ".partial-", dir=parent)
    os.chmod(work, 0o755)
    try:
        mh, zpath = _export(project, work, make_zip, zip_path=final + ".zip")
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    # Swap the new bundle in, then remove the earlier one; if the swap fails,
    # the earlier export is put back rather than lost.
    old = None
    if os.path.exists(final):
        old = tempfile.mkdtemp(prefix=os.path.basename(os.path.abspath(final)) + ".old-", dir=parent)
        os.rmdir(old)
        os.replace(final, old)
    try:
        os.replace(work, final)
    except BaseException:
        if old:
            os.replace(old, final)
        shutil.rmtree(work, ignore_errors=True)
        raise
    if old:
        shutil.rmtree(old, ignore_errors=True)
    return final, mh, zpath


def _is_earlier_export(folder):
    """True only when `folder` holds an earlier EmoNexus export and nothing
    else: its manifest.json is ours (export version and house mark) and every
    file in the folder is one that manifest lists. Any other file, such as a
    web app's own manifest.json or the project's .emonexus folder, means the
    folder is not ours to replace."""
    try:
        with open(os.path.join(folder, "manifest.json"), encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        return False
    if not (isinstance(m, dict) and m.get("emonexus_export") == 1 and m.get("mark") == ACTIVATION_MARK
            and isinstance(m.get("files"), dict)):
        return False
    listed = set(m["files"]) | {"manifest.json"}
    for dp, dns, fns in os.walk(folder, followlinks=False):
        if any(os.path.islink(os.path.join(dp, d)) for d in dns):
            return False
        for fn in fns:
            if os.path.relpath(os.path.join(dp, fn), folder).replace(os.sep, "/") not in listed:
                return False
    return True


def _export(project, out_dir, make_zip, zip_path):
    hf = project.reg.get("house_font")
    if not hf:
        raise Refusal("FONT_MISMATCH", "no house font built yet; run `emonexus build`")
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
    from .plugins import write_design_json, write_ufo
    write_ufo(project, os.path.join(out_dir, "font-editors", "EmoNexusHouseFont.ufo"))
    os.makedirs(os.path.join(out_dir, "design-tools"), exist_ok=True)
    write_design_json(project, os.path.join(out_dir, "design-tools", "emoglyphs.json"))
    shutil.copyfile(project.registry_path, os.path.join(out_dir, "registry.json"))
    shutil.copyfile(project.book_path, os.path.join(out_dir, "receipts.jsonl"))
    with open(os.path.join(out_dir, "emonexus.css"), "w", encoding="utf-8") as f:
        f.write(font_css("fonts/emonexus-house-font.ttf", woff2))
    with open(os.path.join(out_dir, "emoglyph.js"), "w", encoding="utf-8") as f:
        f.write(component_js())
    emblems = find_emblems(project.emblem_dir)
    for reg, src in emblems.items():
        os.makedirs(os.path.join(out_dir, "emblem"), exist_ok=True)
        shutil.copyfile(src, os.path.join(out_dir, "emblem", EMBLEM_FILES[reg]))
    cr = credits(project)
    from .fontlicence import licence_files
    os.makedirs(os.path.join(out_dir, "LICENSES"), exist_ok=True)
    for src in [os.path.join(os.path.dirname(__file__), "licences", "Apache-2.0.txt")] + licence_files(
            cr["house_font_license"]):
        shutil.copyfile(src, os.path.join(out_dir, "LICENSES", os.path.basename(src)))
    with open(os.path.join(out_dir, "NOTICE.txt"), "w", encoding="utf-8") as f:
        f.write(notice_text(project))
    credit_lines = [f"{p['name']} — {p['authors']} ({p['license']})" for p in cr["open_source_parts"]]
    credit_lines += [f"Ingredient shapes from {x['font']} ({x['file']}): {', '.join(x['used_for'])}"
                     for x in cr["ingredient_outline_fonts"]]
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(surface_html(project.reg,
                             emblem_href=f"emblem/{EMBLEM_FILES['public_face']}" if "public_face" in emblems else None,
                             claim_scope=cr["claim_scope"], credit_lines=credit_lines))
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
        "license": {"code_and_tool": "Apache-2.0", "house_font_and_ufo": cr["house_font_license"]["license"]},
        "mark": ACTIVATION_MARK,
        "emblem": sorted(emblems) or "not supplied (the emblem image files are not in this registry's .emonexus/emblem/)",
        "credits": cr,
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
        zpath = zip_path
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for rel in sorted(list(files) + ["manifest.json"]):
                zi = zipfile.ZipInfo(rel, date_time=ZIP_TS)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                with open(os.path.join(out_dir, rel), "rb") as f:
                    z.writestr(zi, f.read())
    project.receipt("export_sent", manifest_sha256=mhash, files=len(files) + 1,
                    zip_sha256=sha256_file(zpath) if zpath else None)
    return mhash, zpath
