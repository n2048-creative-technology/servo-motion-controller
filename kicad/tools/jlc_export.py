#!/usr/bin/env python3
"""JLCPCB production files: BOM.csv + CPL.csv (this script, inside KiCad's python) and Gerbers/drill (tools/jlc_export.sh).
flatpak run --command=python3 --filesystem=home org.kicad.KiCad tools/jlc_export.py

CPL notes
- Rotation: JLC's part models do not share KiCad's zero orientation for some packages. ROT_FIX is added to the KiCad
  rotation. Values marked "verified" were checked against JLC's placement viewer (Dec 2026); still review the viewer
  before ordering, and leave "Confirm Parts Placement" on.
- Position: JLC places at the part's body centre. Footprints whose origin is pin 1 (pin headers, the relay) are
  exported at the centre of their F.Fab outline instead of the footprint origin.
"""
import csv, os, re, math, collections, pcbnew
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(R, "production")
b = pcbnew.LoadBoard(os.path.join(R, "servo-motion-controller.kicad_pcb"))
T = pcbnew.ToMM

ROT_FIX = [                       # (footprint-name regex, degrees added to the KiCad rotation)
    (r"^SOIC-8_", 270),           # verified: AO4407A (Q1/Q5/Q6/Q8)
    (r"^Texas_R-PDSO-G8_EP", 270),  # verified: TPS54560B (U2)
    (r"^SOT-23$", 180),           # verified: 2N7002 (Q2); Q4/Q7 showed the same 180 deg offset
    (r"^SOT-23-5$", 180),         # verified: SN74AHCT1G125 (U5/U6)
    (r"^SOT-23-6$", 180),         # verified for U3 (TPS54202); U4 overridden below
    (r"^PinHeader_1x", 90),       # verified: JLC's header model lies across the pin column at 0 deg
]
# Per-part fixes where JLC's model for that LCSC number differs from others in the same package (checked in the viewer)
LCSC_ROT_FIX = {"C2827654": 270}  # USBLC6-2SC6 (U4): pins came out on the long sides at +180; +270 puts pin 1 top-left
# JLC's model for the HRO TYPE-C-31-M-12 (C165948) sits 1.1 mm further out than KiCad's: its leads ended past the pads.
# Offset in the footprint's own frame (mm, KiCad +y = towards the mating face).
POS_FIX = {r"^USB_C_Receptacle_HRO_TYPE-C-31-M-12": (0.0, -1.1)}
CENTRE_ON_PADS = (r"^PinHeader_", r"^Relay_")   # footprint origin = pin 1

os.makedirs(OUT, exist_ok=True)
rows, groups = [], collections.OrderedDict()
for f in sorted(b.GetFootprints(), key=lambda f: (re.sub(r"\d+", "", f.GetReference()), int(re.sub(r"\D", "", f.GetReference()) or 0))):
    ref = f.GetReference()
    fld = f.GetField("LCSC")
    lcsc = fld.GetText() if fld else ""
    if not lcsc or f.IsDNP() or f.IsExcludedFromBOM():
        continue
    fpname = f.GetFPID().GetLibItemName().wx_str()
    x, y = T(f.GetPosition().x), T(f.GetPosition().y)
    if any(re.match(p, fpname) for p in CENTRE_ON_PADS):
        px, py = [], []                       # body centre = centre of the F.Fab outline (fallback: pad centre)
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_Fab and g.Type() == pcbnew.PCB_SHAPE_T:
                for q in (g.GetStart(), g.GetEnd()): px.append(T(q.x)); py.append(T(q.y))
        if not px:
            px = [T(p.GetPosition().x) for p in f.Pads()]; py = [T(p.GetPosition().y) for p in f.Pads()]
        x, y = (min(px) + max(px)) / 2, (min(py) + max(py)) / 2
    rot = f.GetOrientationDegrees()
    for pat, (dx, dy) in POS_FIX.items():
        if re.match(pat, fpname):
            a = math.radians(rot)       # KiCad: CCW-positive with y down -> rotate the local offset accordingly
            x += dx * math.cos(a) + dy * math.sin(a)
            y += -dx * math.sin(a) + dy * math.cos(a)
    if lcsc in LCSC_ROT_FIX:
        rot += LCSC_ROT_FIX[lcsc]
    else:
        for pat, add in ROT_FIX:
            if re.match(pat, fpname):
                rot += add; break
    rot = rot % 360
    side = "Bottom" if f.IsFlipped() else "Top"
    rows.append([ref, f"{x:.4f}mm", f"{-y:.4f}mm", side, f"{rot:.1f}"])
    key = (fpname, lcsc)          # one line per LCSC part: JLC refuses several BOM lines that match the same part
    g = groups.setdefault(key, {"vals": [], "refs": []})
    g["refs"].append(ref)
    if f.GetValue() not in g["vals"]: g["vals"].append(f.GetValue())

with open(os.path.join(OUT, "CPL.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]); w.writerows(rows)
with open(os.path.join(OUT, "BOM.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (fp, lcsc), g in groups.items(): w.writerow([" / ".join(g["vals"]), ",".join(g["refs"]), fp, lcsc])
print(f"CPL: {len(rows)} placements, BOM: {len(groups)} lines -> {OUT}")
