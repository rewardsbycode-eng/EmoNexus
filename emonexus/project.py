"""The Local Registry and its Receipt Book — every download its own house.

A host project gets one `.emonexus/` folder:

    .emonexus/registry.json   the Registry: what exists (state)
    .emonexus/receipts.jsonl  the Receipt Book: what happened (history)
    .emonexus/artwork/        vector masters, one JSON per emoglyph
    .emonexus/build/          house font, SVGs, image sets (rebuildable)

State and history never mix: the registry is rewritten as state changes; the
book is only ever appended to.
"""
import json
import os
import re
import unicodedata

from . import receipts
from .canon import canonical_json, fmt_cp, parse_cp
from .errors import Refusal
from .house import ACTIVATION_MARK, check_confirmed_by, check_house_names

DIRNAME = ".emonexus"
FORMAT = "emonexus-registry/1"
LICENSE = "Apache-2.0"
PUA_FIRST, PUA_LAST = 0xE001, 0xF8FF   # U+E000 is left unassigned on purpose

# Rungs of the 3.6.9 Task Ladder, as used on a registry entry.
RUNG_TEXT = {
    1: "read one file", 2: "diff the two files", 3: "triple check the work at hand",
    4: "ask a model for help with 1-3", 5: "retry", 6: "redo steps 1-4",
    7: "pass", 8: "fail, due to error or syntax", 9: "task complete",
}

STATUSES = ["declared", "drawn", "built", "exported", "verified", "published"]



def find_root(start="."):
    p = os.path.abspath(start)
    while True:
        if os.path.isfile(os.path.join(p, DIRNAME, "registry.json")):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            raise Refusal("NOT_A_PROJECT", os.path.abspath(start))
        p = parent


class Project:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.dir = os.path.join(self.root, DIRNAME)
        self.registry_path = os.path.join(self.dir, "registry.json")
        self.book_path = os.path.join(self.dir, "receipts.jsonl")
        self.artwork_dir = os.path.join(self.dir, "artwork")
        self.build_dir = os.path.join(self.dir, "build")
        self._reg = None

    # ---- birth -------------------------------------------------------
    @classmethod
    def init(cls, root, name, confirmed_by=None, nonce=None, font_license="auto"):
        p = cls(root)
        if os.path.exists(p.registry_path):
            raise Refusal("ALREADY_A_PROJECT", p.dir)
        name = check_name(name, label="registry name")
        confirmed_by = check_confirmed_by(confirmed_by, f"registry name {name!r}")
        os.makedirs(p.artwork_dir, exist_ok=True)
        os.makedirs(p.build_dir, exist_ok=True)
        # The one deliberate unpredictable value: a birth nonce, so that two
        # downloads given the same name are still two different houses. It is
        # written into the genesis receipt, so the identity can be re-checked.
        from .fontlicence import TARGETS
        if font_license not in TARGETS:
            raise Refusal("BAD_FONT_LICENCE", f"{font_license!r}; choose one of {', '.join(TARGETS)}")
        target = TARGETS[font_license]
        nonce = nonce or os.urandom(16).hex()
        genesis = receipts.append(p.book_path, "registry_created",
                                  registry_name=name, name_confirmed_by=confirmed_by, format=FORMAT,
                                  nonce=nonce, license=LICENSE, mark=ACTIVATION_MARK,
                                  **({"house_font_license": target} if target else {}))
        p._reg = {
            "registry": "EmoNexus Registry (this download's own)",
            "format": FORMAT,
            "name": name,
            "name_confirmed_by": confirmed_by,
            "mark": ACTIVATION_MARK,
            "identity": genesis["entry_sha256"],
            "license": LICENSE,
            "entries": [],
        }
        if target:
            p._reg["house_font_license_target"] = target
        p.save()
        return p

    @classmethod
    def open(cls, start="."):
        return cls(find_root(start))

    # ---- state -------------------------------------------------------
    @property
    def reg(self):
        if self._reg is None:
            try:
                with open(self.registry_path, encoding="utf-8") as f:
                    self._reg = json.load(f)
            except (OSError, json.JSONDecodeError) as e:
                raise Refusal("REGISTRY_INVALID", str(e))
            for k in ("format", "identity", "entries"):
                if k not in self._reg:
                    raise Refusal("REGISTRY_INVALID", f"missing {k!r}")
        return self._reg

    def save(self):
        self.reg["entries"].sort(key=lambda e: parse_cp(e["address"]))
        tmp = self.registry_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.reg, f, indent=2, ensure_ascii=False, sort_keys=True)
            f.write("\n")
        os.replace(tmp, self.registry_path)

    def receipt(self, kind, **fields):
        return receipts.append(self.book_path, kind, **fields)

    @property
    def entries(self):
        return self.reg["entries"]

    def get(self, key) -> dict:
        """Find an entry by address (U+E001), char, glyph name or name."""
        k = key.strip()
        for e in self.entries:
            if k in (e["address"], e["glyph_name"]) or k.casefold() == e["name"].casefold():
                return e
        try:
            cp = parse_cp(k) if k.upper().startswith(("U+", "0X")) else (ord(k) if len(k) == 1 else None)
        except ValueError:
            cp = None
        if cp is not None:
            for e in self.entries:
                if parse_cp(e["address"]) == cp:
                    return e
        raise Refusal("UNKNOWN_GLYPH", key)

    def next_free_address(self) -> int:
        used = {parse_cp(e["address"]) for e in self.entries}
        for cp in range(PUA_FIRST, PUA_LAST + 1):
            if cp not in used:
                return cp
        raise Refusal("ADDRESS_SPACE_FULL")

    def artwork_path(self, entry):
        return os.path.join(self.artwork_dir, entry["glyph_name"] + ".json")

    @property
    def emblem_dir(self):
        return os.path.join(self.dir, "emblem")

    @property
    def font_path(self):
        return os.path.join(self.build_dir, "emonexus-house-font.ttf")


def glyph_name_for(cp: int) -> str:
    return f"emoglyph{cp - 0xE000:04X}"


def check_name(name: str, label="name") -> str:
    """The Naming Rule — the House Naming Law (docs/house-naming-law-v1-2026-12-07.md)
    plus the structural limits the tool itself needs.

    Law §3: house names only in their settled forms (HOUSE_NAME_MISSPELLED).
    The name is kept exactly as given (NFC only); nothing is re-cased or
    re-spaced. Structural limits: 1-64 characters, no control characters,
    no edge or doubled spaces, no square brackets (the label road uses them).
    Collisions are checked by the caller, by casefold (component 12).
    """
    if not isinstance(name, str):
        raise Refusal("NAME_INVALID", f"{label} must be text")
    n = unicodedata.normalize("NFC", name)
    if not n or len(n) > 64:
        raise Refusal("NAME_INVALID", f"{label} must be 1-64 characters")
    if n != n.strip() or "  " in n:
        raise Refusal("NAME_INVALID", f"{label} {name!r} has edge or doubled spaces")
    if any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") for c in n) or "[" in n or "]" in n:
        raise Refusal("NAME_INVALID", f"{label} {name!r} has a control character or a square bracket")
    check_house_names(n, label)
    return n


def check_address(cp: int):
    if not (0xE000 <= cp <= 0xF8FF):
        raise Refusal("ADDRESS_OUT_OF_RANGE", fmt_cp(cp))
