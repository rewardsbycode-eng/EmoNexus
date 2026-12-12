import shutil

import pytest

from emonexus.engine_program import python_to_javascript, translate_program
from emonexus.errors import Refusal
from emonexus.phrasebook import Phrasebook

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="Node.js not installed")

PROGRAM = '''
def fib(n):
    a = 0
    b = 1
    for i in range(n):
        t = a + b
        a = b
        b = t
    return a

def is_prime(n):
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True

primes = []
for k in range(60):
    if is_prime(k):
        primes.append(k)
print(fib(90), fib(300))
print(primes, len(primes), sum(primes), max(primes), min(primes))
counts = {}
for ch in "emonexus fusion point":
    counts[ch] = counts.get(ch, 0) + 1
print(counts, "e" in counts, "z" not in counts)
print(-7 // 2, -7 % 2, 7 % -3, 2 ** 100, abs(-5))
name = "EmoNexus"
print(f"{name} has {len(name)} letters: {name[0]}{name[-1]} {name[1:4]!r}", name.upper(), "ab" * 3)
print(1 < 2 < 3, 3 > 2 > 2, None, True and 0, 0 or "fallback", not [], [1, [2, "it's"]])
words = "a fused point".split()
print(sorted(words), "-".join(words), words[1:], words[:-1])
x = [3, 1, 2]
x[0] += 10
x.insert(1, 7)
print(x, x.pop(), x, x.index(7), [1, 2] == [1, 2], True + 1)
'''


def test_translation_is_deterministic():
    assert python_to_javascript(PROGRAM) == python_to_javascript(PROGRAM)


@needs_node
def test_behaviour_proven_on_a_real_program():
    js, proof = translate_program(PROGRAM)
    assert proof["behaviour"].startswith("proven for this run")
    assert "both succeeded" in proof["behaviour"]


@needs_node
@pytest.mark.parametrize("src,kind", [("print(nope)", "NameError"), ("x = [1]\nprint(x[5])", "IndexError"),
                                      ('print({"a": 1}["b"])', "KeyError"), ("print(1 // 0)", "ZeroDivisionError")])
def test_failures_must_fail_the_same_way(src, kind):
    _, proof = translate_program(src)
    assert kind in proof["behaviour"]


@pytest.mark.parametrize("src,what", [("print(1/2)", "Div"), ("import os", "Import"), ("x = 1.5", "float"),
                                      ("a, b = 1, 2", "tuples"), ("print([i for i in range(3)])", "ListComp"),
                                      ("class A:\n    pass", "ClassDef"), ("def f(a=1):\n    return a", "default"),
                                      ("let = 1", "reserved")])
def test_outside_the_subset_is_refused_by_name(src, what):
    with pytest.raises(Refusal) as r:
        python_to_javascript(src)
    assert r.value.code == "UNSUPPORTED_CONSTRUCT" and what in r.value.detail


def test_unbuilt_program_routes_say_so():
    with pytest.raises(Refusal) as r:
        translate_program("print(1)", "python", "rust")
    assert r.value.code == "ENGINE_ROUTE_NOT_BUILT"


def test_phrasebook_road(house, tmp_path):
    pb = Phrasebook(house)
    pb.add("en", "es", "Open settings", "Abrir ajustes", "AVS")
    with pytest.raises(Refusal) as r:
        pb.translate("Open settings\nSave the stamp", "en", "es")
    assert r.value.code == "PHRASE_MISSING" and "Save the stamp" in r.value.detail
    # An outside proposer suggests; nothing is served until a person accepts.
    script = tmp_path / "proposer.py"
    script.write_text("import sys; print('Guardar el sello' if sys.stdin.read().strip() == 'Save the stamp' else '?')")
    import sys
    p = pb.propose("Save the stamp", "en", "es", command=f"{sys.executable} -I {script}", assistant="test proposer")
    assert p["status"] == "pending"
    with pytest.raises(Refusal):
        pb.translate("Save the stamp", "en", "es")
    with pytest.raises(Refusal) as r:
        pb.accept(p["n"], " ")
    assert r.value.code == "NAME_NOT_CONFIRMED"
    pb.accept(p["n"], "AVS")
    pb.add("es", "en", "Abrir ajustes", "Open settings", "AVS")
    out, proof = pb.translate("Open settings\n\nSave the stamp", "en", "es")
    assert out == "Abrir ajustes\n\nGuardar el sello"
    assert [s["round_trip"] for s in proof["segments"]] == ["proven", "one-way"]
    assert proof["segments"][1]["confirmed_by"] == "AVS"
    from emonexus import receipts
    kinds = [r["kind"] for r in receipts.verify_book(house.book_path)]
    assert "assistance_used" in kinds and kinds.count("phrase_accepted") == 3
    assert Phrasebook(house).translate("Open settings", "en", "es")[0] == "Abrir ajustes"   # persisted
