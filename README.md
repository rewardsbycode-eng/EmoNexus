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

## Status — prototype v0.1 (2026-12-06)

What stands today is a **proven prototype**, not a finished tool:

- `build_emonexus.py` — the deterministic build script (fonttools + Pillow).
  Two independent builds produce a **byte-identical** font.
- `prototype/` — the first fused glyph, the **Settings Mark** (GEAR U+2699 +
  SCREWDRIVER U+1FA9B) at Private Use address **U+E001**, carried in a working
  TrueType house font; its Registry entry (standing: rung 3, with rungs 7/9
  awaiting a real house-surface run); its hash-chained Receipt Book; and a
  rendered proof image.
- `docs/` — the intro & blueprint, and the components-and-steps record
  (18 components, 9 steps, the Engine, and the stated limits).

Proven in the sandbox (Stage A). The house-surface run (Stage B) is future
work, as is the Engine — the proof-carrying translation half of the design.

## License

Apache 2.0 — see `LICENSE`. EmoNexus is an add-on, and Apache's road lets
it travel into any project — while its patent grant keeps the fusion
mechanism free for everyone who builds on it, and its trademark clause
keeps the EmoNexus name meaning genuine. (The founding commit of
2026-12-06 carried MIT; the license was switched to Apache 2.0 by the
owner's ruling the same night, before any outside copy existed.)
