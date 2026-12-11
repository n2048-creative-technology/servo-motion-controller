#!/bin/bash
# usage: render.sh <out.png> [rotate] [side]   — 3D render via kicad-cli (flatpak)
# rotate angles must be 0..360 (kicad-cli rejects a leading minus, e.g. iso view = 315,0,335)
cd "$(dirname "$0")/.."
flatpak run --command=kicad-cli --filesystem=home org.kicad.KiCad pcb render servo-motion-controller.kicad_pcb -o "$1" --side ${3:-top} --quality ${Q:-basic} -w ${W:-1800} -h ${H:-1200} --background opaque --rotate="${2:-0,0,0}" ${EXTRA} 2>&1 | grep -v "^F:" | tail -1
