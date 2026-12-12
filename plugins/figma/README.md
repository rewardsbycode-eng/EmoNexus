# EmoNexus for Figma

*A product of MathSphere Nexus.*

Places emoglyphs from an EmoNexus export into a Figma or FigJam file as
vector frames. Each placed frame carries its address, artwork hash and home
registry identity as plugin data, so what arrives in Figma still names its
home registry and address.

**Use:** run `emonexus export out/`, then in Figma choose *Plugins →
Development → Import plugin from manifest…* and pick this folder's
`manifest.json`. Open the plugin, choose `out/design-tools/emoglyphs.json`,
pick a label language and size, and click a glyph.

**Tested:** `emoglyphs.json` is produced and checked by the repository's test
suite. The plugin itself has not been run inside Figma here (Figma is not
available in this build environment).

We are not Figma. We are who we are. The house teaches Figma and plugs into
it because it is useful to you; nothing of theirs is claimed as ours.

Apache-2.0.
