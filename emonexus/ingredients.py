"""The Ingredients — any assigned Unicode character, named by code point.

One pool: emoji, letters of any script, symbols, numbers and marks are all
read the same way. An ingredient can be given as the character itself
(`⚙`) or as a code point (`U+2699` or `0x2699`). A bare `2699` is refused:
it is ambiguous (is `cafe` a word or U+CAFE?).
"""
import unicodedata

from .canon import fmt_cp, parse_cp
from .errors import Refusal

MIN_INGREDIENTS = 2
MAX_INGREDIENTS = 4


def is_private_use(cp: int) -> bool:
    return 0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0xFFFFD or 0x100000 <= cp <= 0x10FFFD


def unicode_name(cp: int) -> str:
    name = unicodedata.name(chr(cp), "")
    if name:
        return name
    # Hangul syllables and CJK ideographs have algorithmic names in Python;
    # anything still nameless is unassigned (or a control/format char).
    cat = unicodedata.category(chr(cp))
    if cat == "Cc":
        return f"<control-{cp:04X}>"
    return ""


def read_ingredient(token: str) -> dict:
    t = token.strip()
    if not t:
        raise Refusal("BAD_INGREDIENT", "empty ingredient")
    cp = None
    up = t.upper()
    if up.startswith("U+") or up.startswith("0X"):
        try:
            cp = parse_cp(t)
        except ValueError:
            raise Refusal("BAD_INGREDIENT", repr(token))
    elif len(t) == 1:
        cp = ord(t)
    elif len(t) == 2 and ord(t[1]) == 0xFE0F:
        cp = ord(t[0])  # emoji presentation selector: the ingredient is the base
    else:
        raise Refusal("BAD_INGREDIENT", f"{token!r} is more than one character; give one character, or a code point as U+XXXX")
    if not (0 <= cp <= 0x10FFFF):
        raise Refusal("BAD_INGREDIENT", f"{token!r} is outside Unicode")
    if is_private_use(cp):
        raise Refusal("INGREDIENT_IS_PRIVATE_USE", fmt_cp(cp))
    name = unicode_name(cp)
    if not name or unicodedata.category(chr(cp)) == "Cn":
        raise Refusal("UNASSIGNED_CODE_POINT", f"{fmt_cp(cp)} (Unicode {unicodedata.unidata_version})")
    return {"char": chr(cp), "code_point": fmt_cp(cp), "unicode_name": name}


def read_recipe(tokens) -> list:
    items = [read_ingredient(t) for t in tokens]
    if len(items) < MIN_INGREDIENTS:
        raise Refusal("TOO_FEW_INGREDIENTS", f"got {len(items)}")
    if len(items) > MAX_INGREDIENTS:
        raise Refusal("TOO_MANY_INGREDIENTS", f"got {len(items)}")
    return items


def check_recipe_entry(entry: dict):
    """Re-derive an ingredient from its code point and compare (Verification)."""
    cp = parse_cp(entry["code_point"])
    want = {"char": chr(cp), "code_point": fmt_cp(cp), "unicode_name": unicode_name(cp)}
    for k, v in want.items():
        if entry.get(k) != v:
            raise Refusal("RECIPE_MISMATCH", f"{entry.get('code_point')}: {k} is {entry.get(k)!r}, Unicode says {v!r}")
