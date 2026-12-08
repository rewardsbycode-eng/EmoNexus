import json

import pytest

from emonexus import fusion, receipts
from emonexus.errors import Refusal
from emonexus.project import Project


def test_init_identity_is_genesis(house):
    book = receipts.verify_book(house.book_path)
    assert book[0]["kind"] == "registry_created"
    assert house.reg["identity"] == book[0]["entry_sha256"]
    assert house.reg["license"] == "Apache-2.0"


def test_every_download_its_own_house(tmp_path):
    a = Project.init(tmp_path / "a", "Same Name")
    b = Project.init(tmp_path / "b", "Same Name")
    assert a.reg["identity"] != b.reg["identity"]


def test_init_twice_refused(house):
    with pytest.raises(Refusal) as r:
        Project.init(house.root, "Again")
    assert r.value.code == "ALREADY_A_PROJECT"


def test_not_a_project(tmp_path):
    with pytest.raises(Refusal) as r:
        Project.open(tmp_path)
    assert r.value.code == "NOT_A_PROJECT"


def test_declare_assigns_next_free_address(house):
    e1 = fusion.declare(house, ["⚙", "🪛"], "Settings Mark", "m")
    e2 = fusion.declare(house, ["🔥", "❤"], "Ember Heart", "m")
    assert (e1["address"], e2["address"]) == ("U+E001", "U+E002")
    assert e1["glyph_name"] == "emoglyph0001"
    assert e1["recipe"][1] == {"char": "🪛", "code_point": "U+1FA9B", "unicode_name": "SCREWDRIVER"}
    assert e1["rung"] == 1


def test_explicit_address_and_gap_filling(house):
    fusion.declare(house, ["a", "b"], "Alpha", "m", address="U+E005")
    e = fusion.declare(house, ["c", "d"], "Gamma", "m")
    assert e["address"] == "U+E001"


@pytest.mark.parametrize("ingredients,name,addr,code", [
    (["⚙"], "One", None, "TOO_FEW_INGREDIENTS"),
    (["a", "b", "c", "d", "e"], "Five", None, "TOO_MANY_INGREDIENTS"),
    (["⚙", "U+E001"], "Pua", None, "INGREDIENT_IS_PRIVATE_USE"),
    (["⚙", "U+0378"], "Unassigned", None, "UNASSIGNED_CODE_POINT"),
    (["⚙", "ab"], "Two", None, "BAD_INGREDIENT"),
    (["⚙", "🪛"], "bad_name", None, "NAME_INVALID"),
    (["⚙", "🪛"], " Edge", None, "NAME_INVALID"),
    (["⚙", "🪛"], "Out", "U+0041", "ADDRESS_OUT_OF_RANGE"),
    (["⚙", "🪛"], "Zero", "U+E000", "ADDRESS_OUT_OF_RANGE"),
])
def test_named_refusals(house, ingredients, name, addr, code):
    with pytest.raises(Refusal) as r:
        fusion.declare(house, ingredients, name, "meaning", address=addr)
    assert r.value.code == code
    assert code in str(r.value)


def test_collisions_refused(house):
    fusion.declare(house, ["⚙", "🪛"], "Settings Mark", "m")
    for args, code in [((["🔥", "❤"], "settings MARK", "m"), "NAME_TAKEN"),
                       ((["⚙", "🪛"], "Other", "m"), "RECIPE_ALREADY_FUSED")]:
        with pytest.raises(Refusal) as r:
            fusion.declare(house, *args)
        assert r.value.code == code
    with pytest.raises(Refusal) as r:
        fusion.declare(house, ["🔥", "❤"], "Ember", "m", address="U+E001")
    assert r.value.code == "ADDRESS_TAKEN"


def test_names_in_any_script(house):
    e = fusion.declare(house, ["火", "心"], "Corazón de Brasa", "m", lang="es")
    assert e["labels"] == {"es": {"name": "Corazón de Brasa", "meaning": "m"}}
    fusion.declare(house, ["水", "心"], "水の心", "m", lang="ja")


def test_registry_written_sorted_and_reloads(house):
    fusion.declare(house, ["a", "b"], "Later", "m", address="U+E009")
    fusion.declare(house, ["c", "d"], "Earlier", "m", address="U+E002")
    data = json.load(open(house.registry_path, encoding="utf-8"))
    assert [e["address"] for e in data["entries"]] == ["U+E002", "U+E009"]
    assert Project.open(house.root).get("later")["address"] == "U+E009"


def test_label_and_bad_language(house):
    fusion.declare(house, ["⚙", "🪛"], "Settings Mark", "m")
    fusion.set_label(house, "U+E001", "pt-BR", "Marca de Configurações", "engrenagem e chave de fenda")
    assert house.get("U+E001")["labels"]["pt-BR"]["name"] == "Marca de Configurações"
    with pytest.raises(Refusal) as r:
        fusion.set_label(house, "U+E001", "Spanish", "x", "y")
    assert r.value.code == "BAD_LANGUAGE_TAG"


def test_assistance_is_receipted_and_changes_nothing(house):
    before = open(house.registry_path).read()
    r = fusion.record_assistance(house, "ADDRESS_TAKEN", "house assistant", "use U+E003", "person chose U+E003")
    assert r["kind"] == "assistance_used"
    assert open(house.registry_path).read() == before
    with pytest.raises(Refusal):
        fusion.record_assistance(house, "NOT_A_CODE", "a", "b", "c")
