"""The Engine — the character-code road, with proof on every run.

What is built (deterministic, round-trip proven on every run):
    text, codepoints, utf8, utf16, python, javascript, rust, json, html,
    and label:<lang> (an emoglyph's label in a language, needs a registry).

Every translation carries its proof: the source fingerprint (SHA-256 of
the decoded text), the output, and a round trip — the output is decoded
back and must equal the source exactly, or the run is refused.

What is NOT built, and why (stated, never faked):
    * program translation (Python -> Node -> Rust): keeping a program's
      behaviour across languages needs a compiler-grade translator per pair
      plus a test harness to prove it; none is built here.
    * human-language translation (English -> Spanish): no deterministic
      method exists; labels are written by people and recorded with
      `emonexus label`, never machine-translated by EmoNexus.
"""
import ast
import html as _html
import json
import re
import unicodedata

from .canon import fmt_cp, parse_cp, sha256_text
from .errors import Refusal

FORMS = ["text", "codepoints", "utf8", "utf16", "python", "javascript", "rust", "json", "html"]
NOT_BUILT = {
    "program": "program translation (e.g. python -> rust) is not built: it needs a per-pair translator and a test harness to prove behaviour",
    "human": "human-language translation is not built: labels are written by people (`emonexus label`), never machine-translated",
}

_SIMPLE = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def _lit(text, style):
    out = []
    for ch in text:
        cp = ord(ch)
        if ch in _SIMPLE:
            out.append(_SIMPLE[ch])
        elif 0x20 <= cp < 0x7F:
            out.append(ch)
        elif style == "python":
            out.append(f"\\x{cp:02x}" if cp < 0x100 else f"\\u{cp:04x}" if cp < 0x10000 else f"\\U{cp:08x}")
        else:   # javascript and rust both take \u{...}
            out.append(f"\\u{{{cp:x}}}")
    return '"' + "".join(out) + '"'


_ESC = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"', "'": "'", "0": "\0"}


def _parse_brace_lit(s, style):
    s = s.strip()
    q = s[:1]
    if len(s) < 2 or q not in ('"', "'") or s[-1] != q or (style == "rust" and q != '"'):
        raise Refusal("PARSE_FAILED", f"not a {style} string literal")
    body, out, i = s[1:-1], [], 0
    while i < len(body):
        c = body[i]
        if c == q:
            raise Refusal("PARSE_FAILED", f"unescaped quote at {i}")
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= len(body):
            raise Refusal("PARSE_FAILED", "dangling backslash")
        e = body[i]
        if e in _ESC:
            out.append(_ESC[e])
            i += 1
        elif e == "x":
            h = body[i + 1:i + 3]
            if not re.fullmatch(r"[0-9a-fA-F]{2}", h) or (style == "rust" and int(h, 16) > 0x7F):
                raise Refusal("PARSE_FAILED", f"bad \\x escape at {i}")
            out.append(chr(int(h, 16)))
            i += 3
        elif e == "u" and body[i + 1:i + 2] == "{":
            j = body.find("}", i)
            h = body[i + 2:j] if j > 0 else ""
            if not re.fullmatch(r"[0-9a-fA-F]{1,6}", h) or int(h, 16) > 0x10FFFF:
                raise Refusal("PARSE_FAILED", f"bad \\u{{}} escape at {i}")
            out.append(chr(int(h, 16)))
            i = j + 1
        elif e == "u" and style == "javascript":
            h = body[i + 1:i + 5]
            if not re.fullmatch(r"[0-9a-fA-F]{4}", h):
                raise Refusal("PARSE_FAILED", f"bad \\u escape at {i}")
            out.append(chr(int(h, 16)))
            i += 5
        else:
            raise Refusal("PARSE_FAILED", f"unknown escape \\{e} at {i}")
    text = "".join(out)
    # JavaScript strings are UTF-16: join surrogate pairs written as 🔥.
    if style == "javascript":
        text = text.encode("utf-16-le", "surrogatepass").decode("utf-16-le")
    return text


def encode(text, form, labels=None):
    if form == "text":
        return text
    if form == "codepoints":
        return " ".join(fmt_cp(ord(c)) for c in text)
    if form == "utf8":
        return " ".join(f"{b:02X}" for b in text.encode("utf-8"))
    if form == "utf16":
        b = text.encode("utf-16-be")
        return " ".join(b[i:i + 2].hex().upper() for i in range(0, len(b), 2))
    if form in ("python", "javascript", "rust"):
        return _lit(text, form)
    if form == "json":
        return json.dumps(text, ensure_ascii=True)
    if form == "html":
        return "".join(_html.escape(c, quote=True) if ord(c) < 0x80 else f"&#x{ord(c):X};" for c in text)
    if form.startswith("label:"):
        return "".join(f"[{labels[c]}]" if c in labels else c for c in text)
    raise Refusal("BAD_FORM", form)


def decode(s, form, labels=None):
    try:
        if form == "text":
            return s
        if form == "codepoints":
            return "".join(chr(parse_cp(t)) for t in s.split()) if s.strip() else ""
        if form == "utf8":
            return bytes(int(t, 16) for t in s.split()).decode("utf-8")
        if form == "utf16":
            return b"".join(bytes.fromhex(t.zfill(4)) for t in s.split()).decode("utf-16-be")
        if form == "python":
            v = ast.literal_eval(s.strip())
            if not isinstance(v, str):
                raise Refusal("PARSE_FAILED", "not a Python str literal")
            return v
        if form in ("javascript", "rust"):
            return _parse_brace_lit(s, form)
        if form == "json":
            v = json.loads(s)
            if not isinstance(v, str):
                raise Refusal("PARSE_FAILED", "not a JSON string")
            return v
        if form == "html":
            return _html.unescape(s)
        if form.startswith("label:"):
            back = {v: k for k, v in labels.items()}
            return re.sub(r"\[([^\[\]]+)\]", lambda m: back.get(m.group(1), m.group(0)), s)
    except Refusal:
        raise
    except (ValueError, SyntaxError, UnicodeError, OverflowError) as e:
        raise Refusal("PARSE_FAILED", f"{form}: {e}")
    raise Refusal("BAD_FORM", form)


def _labels_for(form, project):
    if not form.startswith("label:"):
        return None
    lang = form.split(":", 1)[1]
    from .fusion import check_lang
    check_lang(lang)
    if project is None:
        raise Refusal("NOT_A_PROJECT", "label forms need a registry")
    labels = {}
    for e in project.entries:
        lb = e.get("labels", {}).get(lang)
        if lb:
            labels[e["char"]] = lb["name"]
    names = list(labels.values())
    if len(set(names)) != len(names):
        raise Refusal("NAME_TAKEN", f"two emoglyphs share a {lang} label; the label road would be ambiguous")
    return labels


def check_form(form):
    if form in FORMS or (form.startswith("label:") and len(form) > 6):
        return form
    if form in NOT_BUILT or form in ("rust-program", "python-program", "node-program"):
        raise Refusal("ENGINE_ROUTE_NOT_BUILT", NOT_BUILT.get(form, NOT_BUILT["program"]))
    raise Refusal("BAD_FORM", f"{form!r}; built forms: {', '.join(FORMS)}, label:<lang>")


def translate(source, src_form, dst_form, project=None, receipt=True):
    check_form(src_form)
    check_form(dst_form)
    src_labels, dst_labels = _labels_for(src_form, project), _labels_for(dst_form, project)
    text = decode(source, src_form, src_labels)
    out = encode(text, dst_form, dst_labels)
    back = decode(out, dst_form, dst_labels)
    if back != text:
        raise Refusal("ROUND_TRIP_FAILED", f"{src_form} -> {dst_form} -> {src_form} changed the text")
    if dst_form.startswith("label:"):
        missing = sorted({fmt_cp(ord(c)) for c in out if c in {e["char"] for e in project.entries}})
        if missing:
            raise Refusal("ROUND_TRIP_FAILED", f"no {dst_form[6:]} label for {', '.join(missing)}; the label road would drop it")
    proof = {
        "route": f"{src_form} -> {dst_form}",
        "source_sha256": sha256_text(text),
        "output_sha256": sha256_text(out),
        "round_trip": "proven: output decodes back to the exact source text",
        "characters": len(text),
        "standing": 7,
    }
    if project is not None and receipt:
        project.receipt("translation_run", route=proof["route"], source_sha256=proof["source_sha256"],
                        output_sha256=proof["output_sha256"], round_trip="proven")
    return out, proof


def describe(text):
    """One line per character: code point, name, category — the ingredient view."""
    rows = []
    for c in text:
        cp = ord(c)
        rows.append(f"{fmt_cp(cp):>9}  {unicodedata.category(c)}  {unicodedata.name(c, '<private use or unnamed>')}")
    return "\n".join(rows)
