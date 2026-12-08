# EmoNexus for VS Code

*A product of MathSphere Nexus.*

Brings a project's emoglyphs into the editor. It reads the project's own
`.emonexus/registry.json` (walking up from each workspace folder).

- **EmoNexus: Insert Emoglyph** — pick by label, insert the real character.
- **Hover** any emoglyph to see its name, meaning, address, recipe, rung and image.
- **Inline labels** — each emoglyph shows its label beside it (the label road),
  because editor fonts rarely carry the house font. Turn off with
  `emonexus.showInlineLabels`.
- **EmoNexus: Copy Selection as Label Text** — copy text with every emoglyph
  written as `[its label]` in your label language (`emonexus.labelLanguage`).
- The status bar shows the activation mark: "A product of MathSphere Nexus".

To see the glyphs themselves in the editor, install the exported house font
(`fonts/emonexus-house-font.ttf`) and add it to `editor.fontFamily` after your
usual font, e.g. `"Fira Code, 'EmoNexus House Font'"`.

**Install from source:** copy this folder to `~/.vscode/extensions/emonexus`
and restart VS Code, or package it with `npx @vscode/vsce package` and install
the `.vsix` with *Extensions: Install from VSIX…*.

**Tested:** the logic in `lib.js` is tested with plain Node
(`node test/lib.test.js <project>`), run by the repository's test suite. The
editor wiring in `extension.js` has not been run inside VS Code here.

We are not Visual Studio Code. We are who we are. The house teaches VS Code
and plugs into it because it is useful to you; nothing of theirs is claimed
as ours.

Apache-2.0.
