"""The Receipt Book — what happened, hash-chained and checkable.

Separate from the Registry (which says what exists). Each line is one JSON
receipt. `entry_sha256` is the SHA-256 of the canonical JSON of the receipt
without that field; `prev` is the previous receipt's `entry_sha256`, or
"GENESIS" for the first. Same law as the v0.1 prototype's book, so the
prototype's book verifies with this code too.

No wall-clock time goes into a receipt: the order is the chain itself, so
the same actions always produce the same book.
"""
import json
import os

from .canon import canonical_json, sha256_text
from .errors import Refusal


def entry_hash(receipt: dict) -> str:
    body = {k: v for k, v in receipt.items() if k != "entry_sha256"}
    return sha256_text(canonical_json(body))


def read_book(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise Refusal("CHAIN_BROKEN", f"line {i} is not JSON ({e})")
    return out


def verify_book(path):
    """Return the list of receipts if the chain holds; refuse at the first break."""
    book = read_book(path)
    prev = "GENESIS"
    for i, r in enumerate(book, 1):
        if r.get("n") != i:
            raise Refusal("CHAIN_BROKEN", f"receipt {i} carries n={r.get('n')}")
        if r.get("prev") != prev:
            raise Refusal("CHAIN_BROKEN", f"receipt {i} points to prev={r.get('prev')}, expected {prev}")
        want = entry_hash(r)
        if r.get("entry_sha256") != want:
            raise Refusal("CHAIN_BROKEN", f"receipt {i} entry_sha256 does not match its content")
        prev = r["entry_sha256"]
    return book


def append(path, kind: str, **fields) -> dict:
    book = verify_book(path)
    receipt = dict(fields)
    receipt["kind"] = kind
    receipt["n"] = len(book) + 1
    receipt["prev"] = book[-1]["entry_sha256"] if book else "GENESIS"
    receipt["entry_sha256"] = entry_hash(receipt)
    with open(path, "a", encoding="utf-8") as f:
        f.write(canonical_json(receipt) + "\n")
    return receipt
