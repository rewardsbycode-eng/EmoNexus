"""Principle 3: if it fails, it says why. Every failure is a named refusal."""


class Refusal(Exception):
    """A named refusal. `code` is a stable, machine-readable name."""

    CODES = {
        "NOT_A_PROJECT": "no EmoNexus registry here; run `emonexus init` first",
        "ALREADY_A_PROJECT": "this folder already has its own registry",
        "BAD_INGREDIENT": "an ingredient could not be read as a character or code point",
        "UNASSIGNED_CODE_POINT": "an ingredient is not an assigned Unicode character",
        "INGREDIENT_IS_PRIVATE_USE": "Private Use code points mean different things in different registries; they cannot be ingredients",
        "TOO_FEW_INGREDIENTS": "a fusion needs at least two ingredients",
        "TOO_MANY_INGREDIENTS": "a fusion takes at most four ingredients",
        "RECIPE_ALREADY_FUSED": "this exact recipe is already fused in this registry",
        "NAME_INVALID": "the name breaks the naming rule",
        "HOUSE_NAME_MISSPELLED": "a house name must be written exactly as the House Naming Law settles it",
        "NAME_NOT_CONFIRMED": "a coined name is recorded only once its exact spelling is confirmed by the owner",
        "NAME_TAKEN": "another emoglyph in this registry already has this name",
        "ADDRESS_TAKEN": "the address is already assigned in this registry",
        "ADDRESS_OUT_OF_RANGE": "addresses must sit in the Private Use Area U+E000–U+F8FF",
        "ADDRESS_SPACE_FULL": "every Private Use address in this registry is assigned",
        "UNKNOWN_GLYPH": "no emoglyph with that address or name in this registry",
        "NO_OUTLINE_SOURCE": "no outline font available here carries this ingredient",
        "ARTWORK_INVALID": "the artwork master is malformed",
        "ARTWORK_MISSING": "the emoglyph has no artwork yet",
        "HASH_MISMATCH": "a file's hash does not match the registry",
        "RECIPE_MISMATCH": "a recipe entry does not match the Unicode database",
        "CHAIN_BROKEN": "the receipt book's hash chain is broken",
        "BAD_FONT_LICENCE": "unknown house font licence",
        "FONT_LICENCE_UNKNOWN": "an ingredient font's licence could not be read, so the house font's terms cannot be settled",
        "FONT_LICENCE_CONFLICT": "the ingredient fonts' licences cannot all be met by one house font",
        "FONT_MISMATCH": "the house font does not carry the glyph the registry says",
        "NOT_VERIFIED": "the emoglyph has not passed verification (rung 7)",
        "ALREADY_PUBLISHED": "a published emoglyph is a stamp of record; its artwork cannot change",
        "NOT_EXPORTED": "the image set has not been exported",
        "SURFACE_UNAVAILABLE": "no browser surface is available to run the real entry-point check",
        "SURFACE_RENDER_FAILED": "the character did not render from the house font on the surface",
        "BAD_LANGUAGE_TAG": "language tags must be BCP 47 shaped, like en, es, pt-BR",
        "BAD_FORM": "unknown character-code form",
        "PARSE_FAILED": "the input could not be read in the stated form",
        "ROUND_TRIP_FAILED": "the translation did not survive the round trip back to its source",
        "ENGINE_ROUTE_NOT_BUILT": "that Engine route is not built",
        "EXPORT_DIR_NOT_EMPTY": "the export folder holds something other than an earlier EmoNexus export",
        "EXPORT_DIR_IS_CURRENT": "the export folder is the current folder or holds it; name a separate folder",
        "UNSUPPORTED_CONSTRUCT": "the program uses something outside the Engine's supported subset",
        "BEHAVIOUR_MISMATCH": "the translated program did not behave like the source",
        "RUNTIME_UNAVAILABLE": "a runtime needed to prove the translation is not installed",
        "PHRASE_MISSING": "the phrasebook has no accepted translation for this text",
        "UNKNOWN_PROPOSAL": "no pending proposal with that number",
        "REGISTRY_INVALID": "the registry file is malformed",
    }

    def __init__(self, code: str, detail: str = ""):
        if code not in self.CODES:
            raise ValueError(f"unknown refusal code {code}")
        self.code = code
        self.detail = detail
        msg = f"REFUSED {code}: {self.CODES[code]}"
        if detail:
            msg += f" — {detail}"
        super().__init__(msg)
