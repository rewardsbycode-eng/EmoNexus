import json

import pytest

from .conftest import declare, set_label

from emonexus import fusion, receipts
from emonexus.errors import Refusal
from emonexus.project import Project


def test_init_identity_is_genesis(house):
    book = receipts.verify_book(house.book_path)
    assert book[0]["kind"] == "registry_created"
    assert house.reg["identity"] == book[0]["entry_sha256"]
    assert house.reg["license"] == "Apache-2.0"


def test_every_download_its_own_house(tmp_path):
    a = Project.init(tmp_path / "a", "Same Name", confirmed_by="AVS")
    b = Project.init(tmp_path / "b", "Same Name", confirmed_by="AVS")
    assert a.reg["identity"] != b.reg["identity"]


def test_init_twice_refused(house):
    with pytest.raises(Refusal) as r:
        Project.init(house.root, "Again", confirmed_by="AVS")
    assert r.value.code == "ALREADY_A_PROJECT"


def test_not_a_project(tmp_path):
    with pytest.raises(Refusal) as r:
        Project.open(tmp_path)
    assert r.value.code == "NOT_A_PROJECT"


def test_declare_assigns_next_free_address(house):
    e1 = declare(house, ["⚙", "🪛"], "Settings Mark", "m")
    e2 = declare(house, ["🔥", "❤"], "Ember Heart", "m")
    assert (e1["address"], e2["address"]) == ("U+E001", "U+E002")
    assert e1["glyph_name"] == "emoglyph0001"
    assert e1["recipe"][1] == {"char": "🪛", "code_point": "U+1FA9B", "unicode_name": "SCREWDRIVER"}
    assert e1["rung"] == 1


def test_explicit_address_and_gap_filling(house):
    declare(house, ["a", "b"], "Alpha", "m", address="U+E005")
    e = declare(house, ["c", "d"], "Gamma", "m")
    assert e["address"] == "U+E001"


@pytest.mark.parametrize("ingredients,name,addr,code", [
    (["⚙"], "One", None, "TOO_FEW_INGREDIENTS"),
    (["a", "b", "c", "d", "e"], "Five", None, "TOO_MANY_INGREDIENTS"),
    (["⚙", "U+E001"], "Pua", None, "INGREDIENT_IS_PRIVATE_USE"),
    (["⚙", "U+0378"], "Unassigned", None, "UNASSIGNED_CODE_POINT"),
    (["⚙", "ab"], "Two", None, "BAD_INGREDIENT"),
    (["⚙", "🪛"], "Bad [name]", None, "NAME_INVALID"),
    (["⚙", "🪛"], "Emonexus Mark", None, "HOUSE_NAME_MISSPELLED"),
    (["⚙", "🪛"], "Emo Nexus Mark", None, "HOUSE_NAME_MISSPELLED"),
    (["⚙", "🪛"], "Mathsphere Nexus Seal", None, "HOUSE_NAME_MISSPELLED"),
    (["⚙", "🪛"], "369 Task Ladder Mark", None, "HOUSE_NAME_MISSPELLED"),
    (["⚙", "🪛"], "ESTOIGNISFORGE Mark", None, "HOUSE_NAME_MISSPELLED"),
    (["⚙", "🪛"], " Edge", None, "NAME_INVALID"),
    (["⚙", "🪛"], "Out", "U+0041", "ADDRESS_OUT_OF_RANGE"),
    (["⚙", "🪛"], "Zero", "U+E000", "ADDRESS_OUT_OF_RANGE"),
])
def test_named_refusals(house, ingredients, name, addr, code):
    with pytest.raises(Refusal) as r:
        declare(house, ingredients, name, "meaning", address=addr)
    assert r.value.code == code
    assert code in str(r.value)


def test_collisions_refused(house):
    declare(house, ["⚙", "🪛"], "Settings Mark", "m")
    for args, code in [((["🔥", "❤"], "settings MARK", "m"), "NAME_TAKEN"),
                       ((["⚙", "🪛"], "Other", "m"), "RECIPE_ALREADY_FUSED")]:
        with pytest.raises(Refusal) as r:
            declare(house, *args)
        assert r.value.code == code
    with pytest.raises(Refusal) as r:
        declare(house, ["🔥", "❤"], "Ember", "m", address="U+E001")
    assert r.value.code == "ADDRESS_TAKEN"


def test_names_in_any_script(house):
    e = declare(house, ["火", "心"], "Corazón de Brasa", "m", lang="es")
    assert e["labels"] == {"es": {"name": "Corazón de Brasa", "meaning": "m", "confirmed_by": "AVS"}}
    assert e["name_confirmed_by"] == "AVS"
    declare(house, ["水", "心"], "水の心", "m", lang="ja")


def test_registry_written_sorted_and_reloads(house):
    declare(house, ["a", "b"], "Later", "m", address="U+E009")
    declare(house, ["c", "d"], "Earlier", "m", address="U+E002")
    data = json.load(open(house.registry_path, encoding="utf-8"))
    assert [e["address"] for e in data["entries"]] == ["U+E002", "U+E009"]
    assert Project.open(house.root).get("later")["address"] == "U+E009"


def test_label_and_bad_language(house):
    declare(house, ["⚙", "🪛"], "Settings Mark", "m")
    set_label(house, "U+E001", "pt-BR", "Marca de Configurações", "engrenagem e chave de fenda")
    assert house.get("U+E001")["labels"]["pt-BR"]["name"] == "Marca de Configurações"
    with pytest.raises(Refusal) as r:
        set_label(house, "U+E001", "Spanish", "x", "y")
    assert r.value.code == "BAD_LANGUAGE_TAG"


def test_assistance_is_receipted_and_changes_nothing(house):
    before = open(house.registry_path).read()
    r = fusion.record_assistance(house, "ADDRESS_TAKEN", "house assistant", "use U+E003", "person chose U+E003")
    assert r["kind"] == "assistance_used"
    assert open(house.registry_path).read() == before
    with pytest.raises(Refusal):
        fusion.record_assistance(house, "NOT_A_CODE", "a", "b", "c")


def test_house_names_in_settled_forms_pass(house):
    for i, n in enumerate(["EmoNexus Mark", "MathSphere Nexus Mark", "Math Sphere Nexus Mark",
                           "EstoIgnisForge Spark", "3.6.9 Task Ladder Rung", "OurDevSphereRecords MCP Mark"]):
        declare(house, [chr(0x41 + i), chr(0x61 + i)], n, "m")


def test_house_name_in_meaning_and_label_checked(house):
    with pytest.raises(Refusal) as r:
        declare(house, ["⚙", "🪛"], "Settings Mark", "the emonexus settings mark")
    assert r.value.code == "HOUSE_NAME_MISSPELLED"
    declare(house, ["⚙", "🪛"], "Settings Mark", "the EmoNexus settings mark")
    with pytest.raises(Refusal) as r:
        set_label(house, "U+E001", "es", "Marca de Emo-Nexus", "x")
    assert r.value.code == "HOUSE_NAME_MISSPELLED"


def test_coined_names_need_confirmation(house, tmp_path):
    declare(house, ["🔥", "❤"], "Ember Heart", "m")
    for call in (lambda: fusion.declare(house, ["⚙", "🪛"], "Settings Mark", "m"),
                 lambda: Project.init(tmp_path / "c", "Unconfirmed House"),
                 lambda: fusion.set_label(house, "U+E001", "es", "Marca", "m", confirmed_by=" ")):
        with pytest.raises(Refusal) as r:
            call()
        assert r.value.code == "NAME_NOT_CONFIRMED"
    assert receipts.verify_book(house.book_path)[0]["mark"] == "A product of MathSphere Nexus"


def test_repo_text_uses_settled_house_names():
    """Law section 3, applied to this repository's own prose and code."""
    import os, re
    from emonexus.house import _PATTERNS, SETTLED
    from .conftest import ROOT
    bad = []
    for dp, dns, fns in os.walk(ROOT):
        # tests/ is skipped: it holds deliberate misspellings to prove the refusal.
        dns[:] = [d for d in dns if d not in (".git", "__pycache__", ".pytest_cache", "node_modules", "tests")]
        for fn in fns:
            if not fn.endswith((".py", ".md", ".js", ".json", ".html", ".txt", ".toml", ".yml", ".sh")):
                continue
            text = open(os.path.join(dp, fn), encoding="utf-8", errors="replace").read()
            for canon, pat in _PATTERNS.items():
                for m in pat.finditer(text):
                    w = re.sub(r"\s+", " ", m.group(0))
                    # lower-case code identifiers (package, CLI, paths, env vars) are not names in prose
                    if w in SETTLED[canon] or w == w.lower() or w == w.upper() and "_" in text[m.end():m.end() + 1]:
                        continue
                    if fn.startswith("house-naming-law"):
                        continue   # the law quotes the seal's rim text as written
                    bad.append(f"{os.path.relpath(os.path.join(dp, fn), ROOT)}: {w!r}")
    assert not bad, bad
