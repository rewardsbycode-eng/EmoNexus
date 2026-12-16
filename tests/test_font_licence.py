import json
import os
import types

import pytest
from fontTools.ttLib import TTFont

from emonexus import fontlicence as fl
from emonexus import fusion, verify
from emonexus.errors import Refusal
from emonexus.export import export_bundle

from .conftest import needs_fonts


def _proj(*sources):
    """A stand-in project whose one entry draws from the given (font, licence) pairs."""
    srcs = [{"font": f, "file": f + ".ttf", "font_sha256": "0" * 64, "code_point": "U+0041", "license": lic}
            for f, lic in sources]
    return types.SimpleNamespace(entries=[{"address": "U+E001", "artwork": {"sources": srcs}}])


def test_classify_real_licence_records():
    assert fl.classify_text("Dual license: SIL Open Font License version 1.1, and GNU GPL version 2 or later "
                            "with the GNU Font Embedding Exception.") == fl.UNIFONT
    assert fl.classify_text("This computer font is part of GNU FreeFont. ... GNU General Public License ... "
                            "version 3 of the License ... As a special exception, if you create a document") == fl.GPL3
    assert fl.classify_text("Fonts are (c) Bitstream (see below). Bitstream Vera Fonts Copyright") == fl.VERA
    assert fl.classify_text("This Font Software is licensed under the SIL Open Font License, Version 1.1.") == fl.OFL
    assert fl.classify_text("All rights reserved.") == fl.UNKNOWN


def test_terms_for_each_mix():
    assert fl.house_font_terms(_proj())["license"] == fl.APACHE                      # hand-drawn only
    assert fl.house_font_terms(_proj(("DejaVu Sans", fl.VERA)))["license"] == fl.APACHE
    assert fl.house_font_terms(_proj(("Noto Emoji", fl.OFL), ("DejaVu Sans", fl.VERA)))["license"] == fl.OFL
    assert fl.house_font_terms(_proj(("Unifont Upper", fl.UNIFONT)))["license"] == fl.OFL
    assert fl.house_font_terms(_proj(("FreeSerif", fl.GPL3), ("Unifont Upper", fl.UNIFONT)))["license"] == fl.GPL3
    for mix in [(("FreeSerif", fl.GPL3), ("Noto Emoji", fl.OFL)),
                (("FreeSerif", fl.GPL3), ("DejaVu Sans", fl.VERA))]:
        with pytest.raises(Refusal) as r:
            fl.house_font_terms(_proj(*mix))
        assert r.value.code == "FONT_LICENCE_CONFLICT"
    with pytest.raises(Refusal) as r:
        fl.house_font_terms(_proj(("Mystery Font", fl.UNKNOWN)))
    assert r.value.code == "FONT_LICENCE_UNKNOWN"


def test_old_recipes_fall_back_to_the_family():
    assert fl.source_licence({"font": "FreeSerif"}) == fl.GPL3
    assert fl.source_licence({"font": "DejaVu Sans"}) == fl.VERA
    assert fl.source_licence({"font": "Something Else"}) == fl.UNKNOWN


def test_licence_texts_are_shipped():
    for lic, files in fl.LICENCE_TEXTS.items():
        for fn in files:
            assert os.path.getsize(os.path.join(fl.LICENCE_DIR, fn)) > 0, fn


@needs_fonts
def test_recipe_records_each_source_licence(built):
    for s in built.get("U+E001")["artwork"]["sources"]:
        assert s["license"] != fl.UNKNOWN and s["copyright"]


@needs_fonts
def test_font_and_export_carry_the_true_terms(built, tmp_path):
    terms = fl.house_font_terms(built)
    name = TTFont(os.path.join(built.dir, built.reg["house_font"]["file"]))["name"]
    assert name.getDebugName(13).startswith(f"This font is licensed under {terms['license']}.")
    out = tmp_path / "out"
    export_bundle(built, str(out))
    man = json.load(open(out / "manifest.json"))
    assert man["license"]["house_font_and_ufo"] == terms["license"]
    assert man["license"]["code_and_tool"] == "Apache-2.0"
    for p in fl.licence_files(terms):
        assert (out / "LICENSES" / os.path.basename(p)).is_file()
    assert f"House font licence: {terms['license']}" in (out / "NOTICE.txt").read_text()


@needs_fonts
def test_verify_refuses_a_mislabelled_font(built):
    fp = os.path.join(built.dir, built.reg["house_font"]["file"])
    f = TTFont(fp)
    f["name"].setName("Apache-2.0", 13, 3, 1, 0x409)
    f.save(fp)
    from emonexus.canon import sha256_file
    built.reg["house_font"]["sha256"] = sha256_file(fp)
    built.save()
    with pytest.raises(Refusal) as r:
        verify.verify_local(built, grade=False)
    assert r.value.code == "FONT_LICENCE_CONFLICT"
    fusion.build(built)
    verify.verify_local(built, grade=False)


@needs_fonts
def test_house_that_chose_gpl_draws_only_gpl_compatible_shapes(tmp_path):
    from emonexus.project import Project
    from .conftest import declare
    h = Project.init(tmp_path / "gpl", "GPL House", confirmed_by="AVS", nonce="11" * 16,
                     font_license="GPL-3.0-or-later")
    declare(h, ["🔥", "❤"], "Ember Heart", "passion that keeps the forge lit")
    fusion.draw(h, "U+E001")
    for s in h.get("U+E001")["artwork"]["sources"]:
        assert s["license"] in fl.ALLOWED[fl.GPL3], s
    fusion.build(h)
    assert fl.house_font_terms(h)["license"] == fl.GPL3
    name = TTFont(os.path.join(h.dir, h.reg["house_font"]["file"]))["name"]
    assert name.getDebugName(13).startswith(f"This font is licensed under {fl.GPL3}.")


def test_chosen_licence_refuses_shapes_that_do_not_allow_it():
    p = _proj(("DejaVu Sans", fl.VERA))
    p.reg = {"house_font_license_target": fl.GPL3}
    with pytest.raises(Refusal) as r:
        fl.house_font_terms(p)
    assert r.value.code == "FONT_LICENCE_CONFLICT"
    p.entries = []
    assert fl.house_font_terms(p)["license"] == fl.GPL3


def test_unknown_licence_choice_refused(tmp_path):
    from emonexus.project import Project
    with pytest.raises(Refusal) as r:
        Project.init(tmp_path / "x", "X House", confirmed_by="AVS", font_license="WTFPL")
    assert r.value.code == "BAD_FONT_LICENCE"
