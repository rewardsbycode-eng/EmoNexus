"""Web road: the <emo-glyph> component, the @font-face sheet, and the surface page."""
import html
import json
import os

_HERE = os.path.join(os.path.dirname(__file__), "web")


def component_js() -> str:
    with open(os.path.join(_HERE, "emoglyph.js"), encoding="utf-8") as f:
        return f.read()


def font_css(font_url, woff2_url=None, family="EmoNexus House Font") -> str:
    srcs = []
    if woff2_url:
        srcs.append(f'url("{woff2_url}") format("woff2")')
    srcs.append(f'url("{font_url}") format("truetype")')
    return ("/* EmoNexus house font. Apache-2.0. */\n"
            f'@font-face {{ font-family: "{family}"; src: {", ".join(srcs)}; '
            "unicode-range: U+E000-F8FF; font-display: block; }\n"
            f'.emonexus {{ font-family: "{family}", system-ui, sans-serif; }}\n')


def _script_json(data) -> str:
    """JSON that is safe to place inside a <script> element: `<`, `>` and `&`
    are written as \\u escapes, so no value (a name, meaning or label) can
    close the script tag or open an HTML comment. The parsed value is unchanged."""
    return (json.dumps(data, ensure_ascii=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def surface_html(registry: dict, image_dir="images", font_css_href="emonexus.css", js_src="emoglyph.js",
                 emblem_href=None, claim_scope="", credit_lines=()) -> str:
    """A house surface: the registry shown through the display rule, with labels
    in every recorded language and a field to type emoglyphs as real text."""
    entries = [e for e in registry["entries"] if e.get("artwork")]
    data = {"name": registry.get("name"), "identity": registry["identity"], "entries": [
        {"address": e["address"], "char": e["char"], "glyph_name": e["glyph_name"], "rung": e.get("rung"),
         "status": e["status"], "labels": e.get("labels", {}),
         "recipe": [{"char": i["char"], "code_point": i["code_point"], "unicode_name": i["unicode_name"]} for i in e["recipe"]],
         "image": f"{image_dir}/{e['glyph_name']}/{e['glyph_name']}-64.png" if e.get("images") else None}
        for e in entries]}
    langs = sorted({l for e in entries for l in e.get("labels", {})}) or ["en"]
    title = html.escape(f"EmoNexus — {registry.get('name')}")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="{font_css_href}">
<style>
:root{{--ink:#1b1b1f;--muted:#5d5d66;--line:#e3e3e8;--bg:#fbfbfc;--accent:#5b3fd6}}
*{{box-sizing:border-box}} body{{margin:0;font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg)}}
header{{padding:28px 32px 8px}} h1{{margin:0;font-size:22px}} .sub{{color:var(--muted);font-size:13px;word-break:break-all}}
main{{padding:8px 32px 40px;max-width:1100px}}
.bar{{display:flex;gap:12px;align-items:center;margin:16px 0}} select,button{{font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:8px;background:#fff}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px}}
.card emo-glyph{{font-size:72px}} .name{{font-weight:600;margin-top:8px}} .meaning{{color:var(--muted);font-size:13px}}
.meta{{font-size:12px;color:var(--muted);margin-top:8px}} .chip{{display:inline-block;padding:1px 8px;border-radius:99px;background:#f0edff;color:var(--accent);font-size:12px}}
textarea{{width:100%;min-height:90px;font-size:40px;padding:10px;border:1px solid var(--line);border-radius:12px}}
.labeled{{margin-top:8px;font-size:14px;color:var(--muted)}}
.mark{{display:flex;align-items:center;gap:10px;padding:14px 32px 0;font-size:13px;font-weight:600;color:var(--accent)}}
footer{{padding:8px 32px 32px;max-width:1100px;font-size:12px;color:var(--muted)}} footer ul{{padding-left:18px;margin:4px 0}}
</style></head><body>
<div class="mark">{f'<img src="{html.escape(emblem_href)}" alt="MathSphere Nexus emblem" height="40">' if emblem_href else ''}<span>A product of MathSphere Nexus</span></div>
<header><h1>{title}</h1><div class="sub">Registry identity {html.escape(registry['identity'])}</div></header>
<main>
<div class="bar"><label for="lang">Label language</label><select id="lang">{''.join(f'<option>{html.escape(l)}</option>' for l in langs)}</select>
<span class="sub">Pictures travel, labels translate.</span></div>
<div class="grid" id="grid"></div>
<h2 style="font-size:16px;margin-top:28px">Type with the house font</h2>
<p class="sub">Click a glyph to insert it, or paste. The text below is real text: copy it into any surface that loads the house font.</p>
<textarea id="field" class="emonexus" spellcheck="false"></textarea>
<div class="labeled" id="labeled"></div>
</main>
<footer><p>{html.escape(claim_scope)}</p><ul>{''.join(f'<li>{html.escape(l)}</li>' for l in credit_lines)}</ul></footer>
<script src="{js_src}"></script>
<script>
const DATA = {_script_json(data)};
const grid = document.getElementById('grid'), lang = document.getElementById('lang');
const field = document.getElementById('field'), labeled = document.getElementById('labeled');
function label(e, l) {{ return e.labels[l] || e.labels.en || Object.values(e.labels)[0] || {{name: e.address, meaning: ''}}; }}
function esc(s) {{ return String(s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}})[c]); }}
function draw() {{
  const l = lang.value; grid.innerHTML = '';
  for (const e of DATA.entries) {{
    const lb = label(e, l), card = document.createElement('div'); card.className = 'card';
    card.innerHTML = `<emo-glyph address="${{esc(e.address)}}" ${{e.image ? `src="${{esc(e.image)}}"` : ''}} label="${{esc(lb.name)}}"></emo-glyph>
      <div class="name">${{esc(lb.name)}}</div><div class="meaning">${{esc(lb.meaning)}}</div>
      <div class="meta">${{esc(e.address)}} · ${{e.recipe.map(i => esc(i.char) + ' ' + esc(i.code_point)).join(' + ')}}</div>
      <div class="meta"><span class="chip">rung ${{esc(e.rung)}}</span> <span class="chip">${{esc(e.status)}}</span></div>`;
    card.onclick = () => {{ field.setRangeText(e.char, field.selectionStart, field.selectionEnd, 'end'); field.focus(); relabel(); }};
    grid.appendChild(card);
  }}
  relabel();
}}
function relabel() {{
  const l = lang.value, by = Object.fromEntries(DATA.entries.map(e => [e.char, e]));
  labeled.textContent = 'Label road (' + l + '): ' + [...field.value].map(c => by[c] ? '[' + label(by[c], l).name + ']' : c).join('');
}}
lang.onchange = draw; field.oninput = relabel; draw();
</script></body></html>
"""
