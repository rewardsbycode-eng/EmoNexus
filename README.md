# EmoNexus

**EmoNexus — the fusion point.** A multi-language, Unicode-inspired code-fusion
system: it takes existing symbols and emoji as code, fuses them at a single code
point inside the house's own software, and renders the result as one character —
a symbol built from pictures, not words. The picture is the same everywhere;
the label beside it carries the meaning in each reader's language. One
condition, stated plainly: a fused glyph shows only where the house font is
loaded — a surface without the font shows a missing-glyph box, and there the
label is what travels.

Short form: **EmoNexus — where symbols fuse into one.**

*A product of MathSphere Nexus.*

## Why it exists

EmoNexus is built to be **included into any project — the house's, or the
world's — as an add-on in any creation or canvas system.** That road is the
core of the design, not an afterthought: every download creates its own
Registry and its own Receipt Book, so the tool drops into any host project
cleanly — no central server, no account.

Its hallmark use: fused glyphs (**emoglyphs**) serve as unique identifying
stamps — a maker's-mark system whose stamps are unique because they are
verifiable, link by link: ingredients → recipe → hash → rung.

## Where it lives

EmoNexus's first home is the tool chest of **EstoIgnisForge**, the house's
creation studio, where it serves as an add-on on the creation side. The two
are separate projects under separate terms: EmoNexus is Apache 2.0 (see
License, below); EstoIgnisForge is private while in development, its
licensing ruled at opening by its owner. EmoNexus also travels on its own
road — into any project that takes it, as its add-on design intends.

## The principles

1. **Deterministic only** — no AI inside the mechanism.
2. **Determinism is the security** — a stamp is unique because it is verifiable.
3. **If it fails, it says why** — every failure is a named refusal, never a
   silent pass or a vague error.
4. **Every download its own Registry and its own Receipt Book** — two separate
   things, living with the project itself.
5. **The swirl law** — a fused character's visual nature is swirls: two streams
   swirling into one.
6. **Rungs are the standing language** — work is graded on the nine-rung
   scale of the **3.6.9 Task Ladder** (the Novenioux Scale): 1 read one file ·
   2 diff the two files · 3 triple check the work at hand · 4 ask a model for
   help with 1–3 · 5 retry · 6 redo steps 1–4 · 7 pass · 8 fail, due to error
   or syntax · 9 task complete. The rungs are verdicts, not a sequence: a
   passed check stands at 7, a failed one at 8, a completed task at 9 — which
   is why 8 is named among the verdicts at the top.
7. **Pictures travel, labels translate** — a fused glyph is one fixed picture;
   translation lives in the label beside it.
8. **Assistance advises; determinism decides** — where the hosting house has
   AI, it may assist at clash points only: naming the clash, proposing a
   resolution. It never assigns an address, never passes a verification, never
   strikes a stamp.

## Status — v0.2 (2026-12-08): the tool is built

The prototype of 2026-12-06 proved one glyph by hand. v0.2 is the working
tool: a Python package and `emonexus` command that runs all nine steps for
any recipe, in any host project.

```sh
pip install -e ".[surface,woff2]"      # fonttools, skia-pathops, Pillow (+ Playwright, brotli)
cd your-project
emonexus init --name "My House" --confirmed-by "AVS"   # own Registry + Receipt Book; shows the activation mark
emonexus fuse ⚙ U+1FA9B --name "Settings Mark" --meaning "gear and screwdriver, fused" --confirmed-by "AVS"
emonexus label "Settings Mark" --lang es --name "Marca de Ajustes" --meaning "engranaje y destornillador" --confirmed-by "AVS"
emonexus verify --surface              # local checks (rung 3), then a real browser (rung 7)
emonexus publish U+E001 --by "AVS"     # step 9, on a person's word (rung 9)
emonexus export out/ --zip             # font, UFO, images, registry, receipts, web + editor plugins
emonexus translate "$(printf '\uE001')" --to label:es   # Engine: character-code and label road
emonexus program fib.py -o fib.js      # Engine: Python -> JavaScript, behaviour proven by running both
emonexus phrase add "Open settings" "Abrir ajustes" --confirmed-by "AVS"   # Engine: human-language road
emonexus phrase translate "Open settings" --from en --to es
```

`examples/make_demo.sh` builds a demo house and exports it to
`examples/demo-export/`. It needs `CONFIRMED_BY` set, because the demo's
names ("Demo House", "Settings Mark", "Ember Heart", and the Spanish labels)
must be confirmed by the owner before they are recorded or shipped (House
Naming Law, section 3). Alexander Sanchez confirmed them as spelled on
2026-12-08, and the built demo is committed with that confirmation recorded.
`python -m pytest tests` runs 88 tests, including the browser surface check,
the Engine's behaviour proofs under Node, the VS Code extension's logic, and a
check that `build_emonexus.py` still reproduces the v0.1 prototype byte for
byte. CI runs them on GitHub Actions. We are not GitHub. We are who we are.

### The 18 components — what is built

| # | Component | Where | State |
|---|-----------|-------|-------|
| 1 | Ingredients | `ingredients.py` | Built. Any assigned Unicode character, one pool; given as the character or `U+XXXX`. Private Use and unassigned code points are refused by name. 2–4 per recipe. |
| 2 | Fusion Point | `fusion.declare` | Built. The only way an entry enters the registry. |
| 3 | Emoglyph | registry entry | Built. One address, one name, one meaning. |
| 4 | Glyph Artwork | `artwork.py` | Built. `swirl-v1`: ingredient outlines from installed outline fonts, placed as streams, swirl-warped, unioned into one outline. Hand-drawn masters also accepted. |
| 5 | Address | `project.py` | Built. Next free Private Use code point from U+E001 (U+E000 is left unassigned, as in v0.1); explicit addresses checked. |
| 6 | Registry | `.emonexus/registry.json` | Built. Address, name, meaning, recipe, artwork hash and provenance, labels, rung, status. |
| 7 | Recipe | registry entry | Built. Code points, Unicode names, and for swirl art the source font and its SHA-256 per ingredient, so it can be re-derived. |
| 8 | House Font | `font.py` | Built. Byte-identical rebuilds (fixed timestamps); TTF, plus WOFF2 on export. |
| 9 | Display Rule | `web/emoglyph.js` | Built. `<emo-glyph>`: font first, image if the font is absent, label text if neither. |
| 10 | Image Road | `images.py` | Built. PNG 16–512 px rendered from the house font itself, plus SVG from the master. |
| 11 | Label | `emonexus label` | Built. Per-language name and meaning (BCP 47 tags). Written by people, not machine-translated. |
| 12 | Naming Rule | `house.py`, `project.check_name` | Built from the House Naming Law (`docs/house-naming-law-v1-2026-12-07.md`): house names only in their settled forms (`HOUSE_NAME_MISSPELLED`), every coined name and label recorded with who confirmed its exact spelling (`--confirmed-by`, else `NAME_NOT_CONFIRMED`), names kept exactly as given. The repo's own text is tested against the law too. |
| 13 | Verification | `verify.py` | Built. Chain, uniqueness, recipe vs Unicode, artwork/font/image hashes, font outline equals master, re-derivation where the source fonts are present, and the surface check: the character is typed into a real Chromium text field, must render the glyph (ink overlap ≥ 0.80 with its own image) and must fall back to the image when the font is withheld. |
| 14 | Open Terms | `LICENSE`, `fontlicence.py` | Apache 2.0 for the code; the house font carries the terms its ingredient fonts require (see Open items). |
| 15 | Engine | `engine.py`, `engine_program.py`, `phrasebook.py` | Built, three roads, all deterministic. **Character code:** text ⇄ code points, UTF-8, UTF-16, Python, JavaScript, Rust, JSON, HTML, `label:<lang>`, round-trip proven. **Programs:** Python → JavaScript (Node) for a stated subset (exact integers, strings, lists, dicts, functions, loops; no floats, classes, imports, exceptions, comprehensions); the source runs under Python and the translation under Node, and stdout plus exit (and error kind) must match or it is refused. **Human languages:** the phrasebook serves only person-accepted entries; any outside translator, AI included, may *propose* through `phrase propose --with <command>`, receipted as assistance, and nothing is used until a person accepts it. Not built: Rust as a program target, and the reverse program directions. |
| 16 | Local Registry | `emonexus init` | Built. Identity = SHA-256 of the genesis receipt (which carries a birth nonce), so two downloads are always two houses. |
| 17 | Receipt Book | `.emonexus/receipts.jsonl` | Built. Hash-chained, same law as the v0.1 book (which verifies with this code). Records declarations, drawings, builds, exports, labels, verifications passed *and failed*, publications, translations, and AI assistance. |
| 18 | Export and Plugin Road | `export.py`, `plugins.py`, `plugins/` | Built. Bundle with `manifest.json` naming the home registry and hashing every file, deterministic zip, `NOTICE.txt` credits. **Web:** `emoglyph.js` + `emonexus.css` + surface page. **Font editors:** a UFO 3 source (FontForge, Glyphs, FontLab, RoboFont) with address, recipe and registry in each glyph's lib. **Text editors:** VS Code extension (`plugins/vscode/`: insert, hover, inline labels, copy as labels). **Design tools:** Figma plugin (`plugins/figma/`) placing glyphs as vectors tagged with address and registry; any SVG tool takes `design-tools/emoglyphs.json` or the SVGs. |

Principle 8 is built as `emonexus assist`: it receipts assistance used at a
clash point and changes no registry state.

### Rungs as the tool grades them

1 at declaration (recipe read) · 3 when the local checks pass · 7 when the
surface check passes · 8 when a check fails (with the refusal named in the
note) · 9 on `publish`, which needs rung 7 and a person's name.

### The House Naming Law in the tool

- **Activation mark:** `emonexus init`, the surface page, the VS Code status
  bar and the Figma plugin all say "A product of MathSphere Nexus". The
  emblem of record is shown where its file is supplied: put the MN logo at
  `.emonexus/emblem/mathsphere-nexus-logo.png` (public face) and the seal at
  `.emonexus/emblem/mathsphere-nexus-seal.png` (legal weight). **The emblem
  image files are not in this repository and were not supplied**, so nothing
  shows an emblem yet; the tool never draws a stand-in.
- **Claim scope:** every export carries `NOTICE.txt` and a page footer: the
  mark claims the product; open-source parts (fontTools, skia-pathops,
  Pillow, Playwright, Brotli) and the outline fonts each glyph's shapes came
  from keep their own authorship. See also `NOTICE` in this repository.
- **Names as settled:** enforced on registry names, glyph names, meanings,
  labels and phrasebook entries; the repository's own text is checked too.
  Lower-case code identifiers (the `emonexus` package and command, the
  `.emonexus/` folder) are machine names, not the product name.
- **Identity line:** in the VS Code and Figma plugin READMEs and UI, and here
  for GitHub.

### Open items — stated plainly

- **Emblem files** are not in the repo (see above).
- **Engine:** Rust as a program target and the reverse program directions
  are not built; the program road covers a stated Python subset only.
- **Editor plugins are tested by logic, not inside the editors:** the VS
  Code extension's logic runs under Node in the test suite and the UFO is
  read back with fontTools, but neither plugin has been run inside VS Code
  or Figma here, and no `.vsix` package has been built.
- **Outline-font licences (checked 2026-12-15, not legal advice):** swirl
  artwork copies and warps outlines from installed fonts, so the house font
  holds modified copies of those fonts' outline data and must carry their
  terms. `emonexus/fontlicence.py` reads each source font's own licence
  record, stores it in the recipe, and sets the house font's licence from it:
  OFL-1.1 when any shape comes from an OFL font (Noto, or Unifont under its
  OFL option), GPL-3.0-or-later with the font exception when a GPL-only font
  (GNU FreeFont) is used, Apache-2.0 only for hand-drawn or permissive
  shapes. It refuses mixes with no settled answer (OFL-only with GPL-only;
  GPL-only with Bitstream Vera/DejaVu) and fonts whose licence it cannot
  read. Every export ships `LICENSES/` with the full texts and the ingredient
  fonts' copyright lines in `NOTICE.txt`. A house can choose its font's
  licence with `emonexus init --font-licence OFL-1.1|GPL-3.0-or-later|Apache-2.0`;
  drawing then uses only fonts that allow it. Before this, the demo font said
  "Apache-2.0" while it held a modified FreeSerif shape, which was wrong.
- **The demo's house font is GPL-3.0-or-later with the font exception**
  (the owner's choice, 2026-12-16): its shapes come from GNU FreeFont
  (FreeSerif) and Unifont under its GPL option, with no DejaVu shapes. The
  font exception is extended, so documents and pages that embed the font are
  not made GPL by it. The UFO source in every export is the font's
  corresponding source. EmoNexus's code stays Apache-2.0.
- **Stage B on a house surface.** The surface check runs in EmoNexus's own
  browser surface, not inside EstoIgnisForge (private, not in this repo).
- **Swirl art quality depends on the outline fonts installed.** Where only
  Unifont carries an ingredient (e.g. U+1FA9B SCREWDRIVER), its outline is
  pixel-style. Add better fonts with `--source-font`, or supply a hand-drawn
  master with `--artwork`.
- **Emoji colour.** The house font is monochrome outlines; colour emoji
  ingredients contribute their shape only.
- **Order of steps 7 and 8.** Images are rendered before the surface check,
  because step 7 checks the image fallback and needs the image to exist.
- **MIT mentions.** `docs/` (drafts awaiting adoption) and the v0.1
  prototype registry still say MIT. The docs are left for their owner to
  amend; the prototype registry is hash-locked by its receipt, so it stays
  as the historical record. Everything new is Apache 2.0.

### The v0.1 prototype

- `build_emonexus.py` — the deterministic build script (fonttools).
  Two independent builds produce a **byte-identical** font.
- `prototype/` — the first fused glyph, the **Settings Mark** (GEAR U+2699 +
  SCREWDRIVER U+1FA9B) at **U+E001**, its Registry entry (rung 3), its
  hash-chained Receipt Book, and a rendered proof image. Kept as the record.

## License

Apache 2.0 — see `LICENSE`. EmoNexus is an add-on, and Apache's road lets
it travel into any project — while its patent grant keeps the fusion
mechanism free for everyone who builds on it, and its trademark clause
keeps the EmoNexus name meaning genuine. (The founding commit of
2026-12-06 carried MIT; the license was switched to Apache 2.0 by the
owner's ruling the same night, before any outside copy existed.)
