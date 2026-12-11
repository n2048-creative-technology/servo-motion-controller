#!/bin/bash
# ERC + netlist-vs-design.py check + SVG/PNG render of the generated schematic. Run from kicad/.
set -e
cd "$(dirname "$0")/.."
K="flatpak run --command=kicad-cli --filesystem=home org.kicad.KiCad"
mkdir -p .scratch/sch
$K sch erc servo-motion-controller.kicad_sch --format json -o .scratch/erc_new.json >/dev/null 2>&1
$K sch export netlist servo-motion-controller.kicad_sch --format kicadxml -o .scratch/n2.xml >/dev/null 2>&1
python3 - <<'EOF'
import json, sys, xml.etree.ElementTree as ET
n = json.load(open('.scratch/erc_new.json'))
print('ERC violations:', sum(len(s['violations']) for s in n['sheets']))
sys.path.insert(0, 'tools'); import design as D
t = ET.parse('.scratch/n2.xml').getroot(); pn = {}
for net in t.find('nets'):
    for nd in net: pn[(nd.get('ref'), nd.get('pin'))] = net.get('name').lstrip('/')
print('pin/net mismatches vs design.py:', sum(1 for p in D.PARTS for k, v in p['pins'].items() if v and pn.get((p['ref'], k)) != v))
EOF
$K sch export svg servo-motion-controller.kicad_sch -o .scratch/sch >/dev/null 2>&1
