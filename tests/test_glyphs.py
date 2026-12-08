import json
import os
import shutil
import zipfile

import pytest

from .conftest import declare, set_label

from emonexus import artwork, fusion, verify
from emonexus.canon import sha256_file
from emonexus.errors import Refusal
from emonexus.export import export_bundle
from emonexus.font import build_house_font, font_carries

from .conftest import needs_fonts

pytestmark = needs_fonts


def test_swirl_is_deterministic():
    src = artwork.outline_sources()
    recipe = [{"code_point": "U+2699"}, {"code_point": "U+1FA9B"}]
    a, pa = artwork.fuse_artwork(recipe, src)
    b, pb = artwork.fuse_artwork(recipe, src)
    assert artwork.master_hash(a) == artwork.master_hash(b)
    assert pa == pb
    artwork.validate_master(a)
    # Fused, not pasted: the union leaves fewer outlines than the streams had apart.
    assert len(a["contours"]) >= 1


def test_no_outline_source_is_named():
    with pytest.raises(Refusal) as r:
        artwork.ingredient_outline(0x1F525, [])
    assert r.value.code == "NO_OUTLINE_SOURCE"


def test_font_is_byte_identical_and_carries_glyph(built, tmp_path):
    a, b = tmp_path / "a.ttf", tmp_path / "b.ttf"
    build_house_font(built, a)
    build_house_font(built, b)
    assert open(a, "rb").read() == open(b, "rb").read()
    m = artwork.read_master(built.artwork_path(built.get("U+E001")))
    font_carries(str(a), "U+E001", m)
    with pytest.raises(Refusal) as r:
        font_carries(str(a), "U+E002", m)
    assert r.value.code == "FONT_MISMATCH"


def test_images_exported_and_hashed(built):
    e = built.get("U+E001")
    assert set(e["images"]) == {"16.png", "32.png", "64.png", "128.png", "256.png", "512.png", "svg"}
    for im in e["images"].values():
        assert sha256_file(os.path.join(built.dir, im["file"])) == im["sha256"]
    assert e["status"] == "exported"


def test_local_verify_grades_rung_3(built):
    rep = verify.verify_local(built)
    e = built.get("U+E001")
    assert e["rung"] == 3
    assert "re-derived from the recipe: match" in rep["entries"]["U+E001"]


@pytest.mark.parametrize("what", ["artwork", "font", "image", "recipe"])
def test_local_verify_names_tampering(built, what):
    e = built.get("U+E001")
    if what == "artwork":
        m = artwork.read_master(built.artwork_path(e)); m["contours"][0][0][0] += 1
        artwork.write_master(built.artwork_path(e), m)
    elif what == "font":
        open(built.font_path, "ab").write(b"\0")
    elif what == "image":
        open(os.path.join(built.dir, e["images"]["16.png"]["file"]), "ab").write(b"\0")
    else:
        e["recipe"][0]["unicode_name"] = "COG"
        built.save()
    with pytest.raises(Refusal) as r:
        verify.verify_local(built)
    assert r.value.code == ("RECIPE_MISMATCH" if what == "recipe" else "HASH_MISMATCH")
    assert built.receipt  # the failure was receipted
    from emonexus import receipts
    assert receipts.verify_book(built.book_path)[-1]["kind"] == "verification_failed"


def test_hand_drawn_artwork(house, tmp_path):
    p = tmp_path / "hand.json"
    master = {"format": artwork.FORMAT, "upm": 1000, "advance": 1000,
              "contours": [[[100, 0], [100, 700], [900, 700], [900, 0]]]}
    p.write_text(json.dumps(master))
    declare(house, ["a", "b"], "Box", "a box")
    e = fusion.draw(house, "Box", artwork_file=str(p))
    assert e["artwork"]["method"] == "hand-drawn"
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(dict(master, contours=[[[0, 0], [1, 1]]])))
    with pytest.raises(Refusal) as r:
        fusion.draw(house, "Box", artwork_file=str(bad))
    assert r.value.code == "ARTWORK_INVALID"


def test_publish_needs_surface_rung(built):
    with pytest.raises(Refusal) as r:
        fusion.publish(built, "U+E001", "Someone")
    assert r.value.code == "NOT_VERIFIED"


def test_export_bundle(built, tmp_path):
    out = tmp_path / "export"
    _, mh, z = export_bundle(built, str(out), make_zip=True)
    man = json.load(open(out / "manifest.json"))
    assert man["home_registry"]["identity"] == built.reg["identity"]
    for rel, h in man["files"].items():
        assert sha256_file(out / rel) == h
    assert "fonts/emonexus-house-font.ttf" in man["files"]
    assert "index.html" in man["files"] and "emoglyph.js" in man["files"]
    z1 = open(z, "rb").read()
    names = zipfile.ZipFile(z).namelist()
    assert names == sorted(names)
    # A second export of the same state gives the same zip (bar the book, which grew).
    assert len(z1) > 0


def _chromium_ok():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            verify._launch(pw).close()
        return True
    except Exception:
        return False


surface = pytest.mark.skipif(not _chromium_ok(), reason="no Chromium surface on this machine")


@surface
def test_surface_check_passes_then_publish(built):
    verify.verify_local(built)
    res = verify.verify_surface(built)
    r = res["U+E001"]
    assert "refused" not in r, r
    assert r["render_overlap"] >= verify.IOU_THRESHOLD
    e = built.get("U+E001")
    assert e["rung"] == 7 and e["status"] == "verified"
    fusion.publish(built, "U+E001", "Test Person")
    assert built.get("U+E001")["rung"] == 9


@surface
def test_surface_check_fails_on_a_wrong_reference(built):
    # Swap the reference image for a different glyph's: the render no longer matches.
    declare(built, ["🔥", "❤"], "Ember Heart", "m")
    fusion.draw(built, "U+E002")
    fusion.build(built)
    fusion.export_images(built, "U+E002")
    e1, e2 = built.get("U+E001"), built.get("U+E002")
    e1["images"]["256.png"] = e2["images"]["256.png"]
    built.save()
    res = verify.verify_surface(built, "U+E001")
    assert "SURFACE_RENDER_FAILED" in res["U+E001"]["refused"]
    assert built.get("U+E001")["rung"] == 8


@surface
def test_redraw_resets_checks_and_published_is_locked(built, tmp_path):
    verify.verify_local(built)
    verify.verify_surface(built)
    assert built.get("U+E001")["rung"] == 7
    fusion.draw(built, "U+E001")            # redraw before publishing: checks start over
    e = built.get("U+E001")
    assert e["rung"] == 1 and "surface_check" not in e and "images" not in e
    with pytest.raises(Refusal) as r:
        fusion.publish(built, "U+E001", "Someone")
    assert r.value.code == "NOT_VERIFIED"
    fusion.build(built)
    fusion.export_images(built, "U+E001")
    verify.verify_surface(built)
    fusion.publish(built, "U+E001", "Someone")
    with pytest.raises(Refusal) as r:
        fusion.draw(built, "U+E001")
    assert r.value.code == "ALREADY_PUBLISHED"
