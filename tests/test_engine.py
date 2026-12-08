import pytest

from emonexus import engine, fusion
from emonexus.errors import Refusal

from .conftest import declare, set_label

SAMPLE = 'Hi "⚙🪛"\n\\ é 🔥 \t\x01 水'


@pytest.mark.parametrize("form", engine.FORMS)
def test_round_trip_every_form(form):
    out, proof = engine.translate(SAMPLE, "text", form)
    assert engine.decode(out, form) == SAMPLE
    back, _ = engine.translate(out, form, "text")
    assert back == SAMPLE
    assert proof["round_trip"].startswith("proven")


def test_known_outputs():
    assert engine.translate("🔥", "text", "codepoints")[0] == "U+1F525"
    assert engine.translate("🔥", "text", "utf8")[0] == "F0 9F 94 A5"
    assert engine.translate("🔥", "text", "utf16")[0] == "D83D DD25"
    assert engine.translate("🔥", "text", "rust")[0] == '"\\u{1f525}"'
    assert engine.translate("🔥", "text", "python")[0] == '"\\U0001f525"'
    assert engine.translate('"\\uD83D\\uDD25"', "javascript", "text")[0] == "🔥"
    assert engine.translate("U+2699 U+1FA9B", "codepoints", "python")[0] == '"\\u2699\\U0001fa9b"'


@pytest.mark.parametrize("src,form", [('"\\q"', "rust"), ("'x'", "rust"), ("1+1", "python"),
                                      ("ZZ", "utf8"), ('"\\u{110000}"', "javascript")])
def test_parse_refusals(src, form):
    with pytest.raises(Refusal) as r:
        engine.translate(src, form, "text")
    assert r.value.code == "PARSE_FAILED"


def test_unbuilt_routes_say_so():
    for form in ("program", "human", "python-program"):
        with pytest.raises(Refusal) as r:
            engine.translate("x", "text", form)
        assert r.value.code == "ENGINE_ROUTE_NOT_BUILT"
    with pytest.raises(Refusal) as r:
        engine.translate("x", "text", "klingon")
    assert r.value.code == "BAD_FORM"


def test_label_road(house):
    declare(house, ["⚙", "🪛"], "Settings Mark", "m")
    set_label(house, "U+E001", "es", "Marca de Ajustes", "m")
    out, proof = engine.translate("Open  now", "text", "label:es", project=house)
    assert out == "Open [Marca de Ajustes] now"
    back, _ = engine.translate(out, "label:es", "text", project=house)
    assert back == "Open  now"
    with pytest.raises(Refusal) as r:
        engine.translate("", "text", "label:fr", project=house)
    assert r.value.code == "ROUND_TRIP_FAILED"
    # A literal bracketed label that is not an emoglyph cannot survive the round trip.
    with pytest.raises(Refusal):
        engine.translate("[Marca de Ajustes]", "text", "label:es", project=house)
