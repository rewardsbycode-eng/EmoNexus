"""Canonical bytes and hashes. One way to serialise, so hashes re-run anywhere."""
import hashlib
import json


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(", ", ": "))


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return sha256_bytes(s.encode("utf-8"))


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def fmt_cp(cp: int) -> str:
    return f"U+{cp:04X}"


def parse_cp(s: str) -> int:
    t = s.strip().upper()
    if t.startswith("U+"):
        t = t[2:]
    elif t.startswith("0X"):
        t = t[2:]
    return int(t, 16)
