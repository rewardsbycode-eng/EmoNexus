#!/usr/bin/env sh
# Builds the demo house from scratch and exports it to examples/demo-export/.
# Every step below is a plain `emonexus` command; nothing is hidden.
set -e
# House Naming Law, section 3: coined names are recorded only once the owner
# has confirmed their exact spelling. Say who confirmed the names below:
: "${CONFIRMED_BY:?set CONFIRMED_BY to the person who confirmed these names, e.g. CONFIRMED_BY=AVS}"
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=$(mktemp -d)
cd "$WORK"
# The owner chose GPL-3.0-or-later (with the font exception) for the demo's
# house font on 2026-12-16, so its shapes come from GNU FreeFont and Unifont.
emonexus init --name "Demo House" --confirmed-by "$CONFIRMED_BY" --font-licence GPL-3.0-or-later
emonexus fuse ⚙ U+1FA9B --name "Settings Mark" \
  --meaning "the house configuration mark — gear and screwdriver, fused" --confirmed-by "$CONFIRMED_BY"
emonexus fuse 🔥 ❤ --name "Ember Heart" --meaning "passion that keeps the forge lit" --confirmed-by "$CONFIRMED_BY"
emonexus label "Settings Mark" --lang es --name "Marca de Ajustes" \
  --meaning "la marca de configuración de la casa: engranaje y destornillador, fusionados" \
  --confirmed-by "$CONFIRMED_BY"
emonexus label "Ember Heart" --lang es --name "Corazón de Brasa" \
  --meaning "la pasión que mantiene encendida la forja" --confirmed-by "$CONFIRMED_BY"
emonexus verify --surface
emonexus show
rm -rf "$HERE/demo-export"
emonexus export "$HERE/demo-export"
echo "Open $HERE/demo-export/index.html"
