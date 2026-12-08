#!/usr/bin/env sh
# Builds the demo house from scratch and exports it to examples/demo-export/.
# Every step below is a plain `emonexus` command; nothing is hidden.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=$(mktemp -d)
cd "$WORK"
emonexus init --name "Demo House"
emonexus fuse ⚙ U+1FA9B --name "Settings Mark" \
  --meaning "the house configuration mark — gear and screwdriver, fused"
emonexus fuse 🔥 ❤ --name "Ember Heart" --meaning "passion that keeps the forge lit"
emonexus label "Settings Mark" --lang es --name "Marca de Ajustes" \
  --meaning "la marca de configuración de la casa: engranaje y destornillador, fusionados"
emonexus label "Ember Heart" --lang es --name "Corazón de Brasa" \
  --meaning "la pasión que mantiene encendida la forja"
emonexus verify --surface
emonexus show
rm -rf "$HERE/demo-export"
emonexus export "$HERE/demo-export"
echo "Open $HERE/demo-export/index.html"
