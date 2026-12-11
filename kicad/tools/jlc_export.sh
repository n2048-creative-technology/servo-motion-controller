#!/bin/bash
# JLCPCB production package: Gerbers + Excellon drill (zipped), BOM + CPL, schematic PDF/SVG.
# Run from anywhere after the board passes DRC:  bash tools/jlc_export.sh
set -euo pipefail
cd "$(dirname "$0")/.."
B=servo-motion-controller
G=production/gerbers
rm -rf "$G" && mkdir -p "$G"
kicad-cli pcb export gerbers --no-protel-ext -l F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts -o "$G/" "$B.kicad_pcb"
kicad-cli pcb export drill --format excellon --excellon-separate-th -o "$G/" "$B.kicad_pcb" 2>/dev/null \
  || kicad-cli pcb export drill --format excellon -o "$G/" "$B.kicad_pcb"
(cd production && rm -f gerbers.zip && zip -qr gerbers.zip gerbers)
flatpak run --command=python3 --filesystem=home org.kicad.KiCad tools/jlc_export.py 2>&1 | grep -v -E '^F:|Debug'
kicad-cli sch export pdf -o images/schematic.pdf "$B.kicad_sch" | grep -v "^F:" | tail -1
echo "production files written"
