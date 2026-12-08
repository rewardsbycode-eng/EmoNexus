import json
import os
import shutil
import subprocess
import sys

import pytest

from emonexus import receipts
from emonexus.errors import Refusal

from .conftest import ROOT

PROTO = os.path.join(ROOT, "prototype")


def test_chain_appends_and_verifies(tmp_path):
    p = tmp_path / "book.jsonl"
    receipts.append(p, "a", x=1)
    receipts.append(p, "b", y="é")
    book = receipts.verify_book(p)
    assert [r["n"] for r in book] == [1, 2]
    assert book[1]["prev"] == book[0]["entry_sha256"]


@pytest.mark.parametrize("tamper", ["content", "drop", "reorder"])
def test_tampering_is_named(tmp_path, tamper):
    p = tmp_path / "book.jsonl"
    for i in range(3):
        receipts.append(p, "k", i=i)
    lines = open(p).read().splitlines()
    if tamper == "content":
        r = json.loads(lines[1]); r["i"] = 99; lines[1] = json.dumps(r)
    elif tamper == "drop":
        del lines[1]
    else:
        lines[0], lines[1] = lines[1], lines[0]
    open(p, "w").write("\n".join(lines) + "\n")
    with pytest.raises(Refusal) as e:
        receipts.verify_book(p)
    assert e.value.code == "CHAIN_BROKEN"


def test_prototype_book_verifies_with_the_same_law():
    book = receipts.verify_book(os.path.join(PROTO, "emonexus-receipt-book-proto-v0.1-2026-12-06.jsonl"))
    assert book[0]["entry_sha256"] == "1a07852e96751e28907d71a23cfdaaf2c661fbdbcc2926ac5c7641e26afceb09"


def test_prototype_build_is_byte_identical(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    subprocess.run([sys.executable, os.path.join(ROOT, "build_emonexus.py"), str(out)], check=True,
                   capture_output=True)
    for name in os.listdir(PROTO):
        if name.endswith(".png"):
            continue
        assert open(out / name, "rb").read() == open(os.path.join(PROTO, name), "rb").read(), name
