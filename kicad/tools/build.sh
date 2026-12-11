#!/bin/bash
# Full regenerate: schematic -> board -> hand-routed power copper -> Freerouting -> cleanup -> labels -> zones -> DRC.
# usage: bash tools/build.sh [path/to/freerouting-2.4.1.jar]   (Freerouting 2.x needs Java 25: run via Docker)
set -euo pipefail
cd "$(dirname "$0")/.."
JAR=${1:-$HOME/.kicad-mcp/freerouting-2.4.1.jar}
PY=${PY:-python3}                                    # host python with kiutils, for gen_sch.py
KP="flatpak run --command=python3 --filesystem=home org.kicad.KiCad"
q() { grep -v -E 'Debug|assert|^\s*$|GetWidth' || true; }
$PY tools/gen_sch.py
$KP tools/gen_pcb.py 2>&1 | q
$KP tools/pre_route.py 2>&1 | q
$KP tools/prep.py 2>&1 | q
( cd .scratch && rm -f route.ses && docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/work -v "$JAR":/fr.jar:ro \
    -w /work eclipse-temurin:25-jre java -jar /fr.jar -de route.dsn -do route.ses -mp 100 --gui.enabled=false > freerouting.log 2>&1 )
grep -o 'final score.*' .scratch/freerouting.log | tail -1
$KP tools/import_ses.py 2>&1 | q
$KP tools/post_route.py 2>&1 | q
$KP tools/labels.py 2>&1 | q
python3 tools/add_zones.py
kicad-cli sch erc --format json -o erc.json servo-motion-controller.kicad_sch | grep -E 'Found' || true
kicad-cli pcb drc --refill-zones --save-board --schematic-parity --format json -o drc.json servo-motion-controller.kicad_pcb | grep -E 'Found' || true
