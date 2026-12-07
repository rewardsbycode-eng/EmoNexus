# EmoNexus — Components and Steps (v3 DRAFT, 2026-12-06)

Status: DRAFT for AVS's adoption. EmoNexus is a feature inside the house
(MathSphere Nexus), open source — not a separate app (AVS, 2026-12-06).
The definition draft of 2026-12-06 stands untouched beside this document;
this document lays out the parts and the steps so nothing is missed.

## The components — every part, and what it is for

1. **The Ingredients** — any Unicode character: emoji, letters of any
   script, symbols, numbers. *Use:* the raw material of a fusion. Each
   ingredient is named by its code point and Unicode name, so a recipe
   is exact, never a guess from a picture.
2. **The Fusion Point** — the single place where ingredients are
   declared fused into one character. *Use:* the one doorway every
   emoglyph passes through; nothing fuses ad hoc anywhere else.
3. **The Emoglyph** — the fused character itself: one character with
   one meaning. *Use:* what the user sees and types; a symbol that
   reads the same in every language because it is a picture, not words.
4. **The Glyph Artwork** — the drawing of the emoglyph: a vector master
   plus rendered sizes. *Use:* the character's face. House law for the
   face: it looks fused, not pasted — the fusion character is like
   swirls (AVS, 2026-12-06).
5. **The Address** — one Private Use code point (Unicode's reserved
   U+E000–U+F8FF range) per emoglyph. *Use:* the character's number
   inside house systems; how software refers to it without ambiguity.
6. **The Registry** — the EmoNexus book of record: for each emoglyph,
   its address, name, artwork hash, recipe, meaning, and status.
   *Use:* the single source of truth; no two glyphs ever share one
   address; the house's receipts discipline applied to characters.
7. **The Recipe** — the fusion record: the ingredient list (code points
   and names) and how they combine. *Use:* reproducibility and
   provenance — anyone can re-derive the glyph and check it is the
   fusion it claims to be.
8. **The House Font** — a font file carrying every emoglyph at its
   address. *Use:* makes emoglyphs real text inside house software —
   typeable, copyable, searchable as characters, not pictures.
9. **The Display Rule** — how house surfaces render emoglyphs: the
   house font first; where the font is absent, the image stands in.
   *Use:* no blank boxes inside the house; a graceful face everywhere.
10. **The Image Road** — rendered image exports of each emoglyph
    (emoji sizes). *Use:* everywhere a font cannot go — custom emoji
    in Discord, Slack, Telegram; other people's systems; print.
11. **The Label** — the text that sits beside an emoglyph: its name and
    meaning, per language. *Use:* the part that translates. The glyph
    is one fixed picture and cannot translate itself; the label
    carries what the picture cannot.
12. **The Naming Rule** — how emoglyphs receive their names, under the
    house naming law. *Use:* names stay consistent and findable; no
    name collisions in the registry.
13. **The Verification** — artwork hashed; registry entries checked
    against the artwork; the font tested through the real entry point
    (the character typed and rendered in a real house surface).
    *Use:* proof that each character is what the registry says it is.
14. **The Open Terms** — the feature is open source; the method and the
    registry discipline travel free, per house law. *Use:* anyone may
    build on the system; the standard is the discipline, not a gate.

15. **The Engine** — the translator at the system's heart (AVS,
    2026-12-06). It translates any code into any code: programming
    languages (Python to Node to Rust and back) and human languages
    alike — in EmoNexus, "code" spans all three kinds: character code,
    human language, and machine language, and the Engine treats them
    as equals. *Use:* the fusion's living half — glyphs are its fixed
    characters; the Engine is how meaning moves between languages of
    every kind. Its seam, stated plainly: translation carries meaning,
    not perfection — a translated program keeps its behavior only
    where verification (tests, round-trips) proves it, and a translated
    sentence likewise. The Engine's claims are therefore always paired
    with a check.

16. **The Local Registry** (AVS, 2026-12-06) — every download of the
    feature creates a NEW registry, its own, living with the project
    itself. *Use:* each house, each project, keeps its own address
    book — its emoglyphs, its Private Use assignments, its recipes.
    The same law as the Fleet House: every copy its own house.
    Consequence stated plainly: an address means what its registry
    says it means; two registries may hold different glyphs at the
    same address, and the registry's identity is what disambiguates.
17. **The Receipt Book** (AVS, 2026-12-06) — every download ALSO
    creates a new receipt book, a SEPARATE thing from the Registry.
    The Registry says what exists; the Receipt Book records what
    happened — fusions made, translations run, verifications passed
    or failed, exports sent — as a chained, checkable history.
    *Use:* state and history never mix; the book is how a registry
    answers for its own past.
18. **The Export and Plugin Road** (AVS, 2026-12-06) — a project's
    emoglyphs travel outward: export (the font, the image set, the
    registry itself in an open format) and plugins for editors, so a
    fused character can be used where people actually work — font
    editors, text editors, design tools. *Use:* the house's characters
    are not prisoners of the house's own surfaces; they go out with
    their registry identity attached, so what arrives elsewhere still
    names its home registry and address.

## The steps — making one emoglyph, in order

1. Choose the ingredients, by code point.
2. Declare the fusion at the Fusion Point: name it, state its meaning.
3. Draw the glyph artwork (the swirl law: fused, not pasted).
4. Assign the address: the next free Private Use code point.
5. Record the recipe in the Registry; hash the artwork.
6. Build the glyph into the House Font at its address.
7. Verify through the real entry point: type it in a house surface;
   check the render and the image fallback.
8. Export the image set for the Image Road.
9. Publish the registry entry. The emoglyph now exists.

## The limits — stated in the same breath

- EmoNexus borrows Unicode's method; it is not Unicode and changes
  nothing in Unicode.
- Outside house systems, an emoglyph renders only where the house font
  or its image travels; elsewhere its address is a blank.
- A glyph is one fixed picture: ingredients from every language, yes;
  a glyph that changes with the reader's language, no — that is the
  Label's work, or a sister glyph's.

— Drafted by MS at AVS's direction, 2026-12-06. Adoption is AVS's.
