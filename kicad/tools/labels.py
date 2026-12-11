#!/usr/bin/env python3
"""Silkscreen labels (connectors, switches, LEDs, credit) + GND stitching vias + silk text thickness fix.
Run AFTER import_ses.py and BEFORE add_zones.py:  flatpak run --command=python3 --filesystem=home org.kicad.KiCad tools/labels.py"""
import pcbnew, os, math
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
P = R + "/servo-motion-controller.kicad_pcb"
b = pcbnew.LoadBoard(P)
MM = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y)); T = pcbnew.ToMM
N = b.GetNetInfo().NetsByName()

for t in [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]:
    b.Remove(t)                                    # idempotent re-runs
def text(s, x, y, ang=0, size=1.0, layer=pcbnew.F_SilkS, bold=0.15, just="c"):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(bold)); t.SetTextAngleDegrees(ang)
    if just == "l": t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    b.Add(t)

# --- footprint-owned silkscreen text: make thickness legal (min 0.1 mm)
for f in b.GetFootprints():
    for g in f.GraphicalItems():
        if g.GetClass() == "PCB_TEXT" and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            if g.GetTextThickness() < MM(0.12): g.SetTextThickness(MM(0.15))
    for fld in (f.Reference(), f.Value()):
        if fld.GetTextThickness() < MM(0.12): fld.SetTextThickness(MM(0.15))

# --- J7's footprint already prints pad names: delete those, we print our own (with TX/RX meaning)
for f in b.GetFootprints():
    if f.GetReference() == "J7":
        for g in list(f.GraphicalItems()):
            if g.GetClass() == "PCB_TEXT" and g.GetLayer() == pcbnew.F_SilkS: g.SetText(" ")

# --- connector / control labels
# J1 power in (left edge): terminal opening faces the left edge, pins 1/2 at y 13.5 / 18.5
text("+", 13.4, 13.46, 0, 1.4); text("-", 13.4, 18.54, 0, 1.4); text("PWR IN", 15.6, 16.0, 90, 1.0); text("5-12V DC", 17.1, 16.0, 90, 0.9)
# J2 power out: pin1 = +, pin2 = -
text("+", 13.4, 32.5, 0, 1.4); text("-", 13.4, 37.5, 0, 1.4); text("PWR OUT", 15.2, 35.0, 90, 1.0)
# servo headers (vertical): 1 GND, 2 V+, 3 signal; labels left of each pin
for x0, name in ((88.5, "X"), (94.5, "Y")):
    for i, s in enumerate(("-", "+", "S")): text(s, x0 - 2.4, 2.9 + 2.54 * i, 0, 1.0)
    text("SERVO " + name, x0 + 2.6, 5.4, 90, 0.8)
# relay terminal J5: pin1 NO (y 51.1), pin2 COM (y 46.0)
text("NO", 105.0, 54.6, 0, 1.0); text("COM", 105.0, 41.6, 0, 1.0); text("RELAY 10A", 109.0, 36.8, 0, 0.9)
# USB-C
text("USB-C", 55.0, 71.8, 0, 1.0)
# pogo pads J7: GND 3V3 EN IO9 TX RX (TX = IO21, RX = IO20) -- labels to the right of each pad
for i, s in enumerate(("GND", "3V3", "EN", "IO9", "TX", "RX")): text(s, 25.6, 60.0 + 2.54 * i, 0, 0.9, just="l")
text("PROG", 27.5, 57.6, 0, 0.9)
# buttons
text("BOOT", 81.0, 59.8, 0, 0.9); text("RESET", 81.0, 67.8, 0, 0.9)
# DIP switch SW3
text("1 MOTOR X", 12.6, 49.5, 90, 0.8); text("2 MOTOR Y", 14.1, 49.5, 90, 0.8)
text("MAIN", 9.0, 57.0, 0, 0.9); text("ON  OFF", 9.0, 67.2, 0, 0.8)
# LEDs
for ref, s, dx, dy in (("D3", "SERVO", 0, 2.0), ("D7", "RELAY", 0, 2.0), ("D8", "3V3", 0, 2.0), ("D9", "STATUS", 0, -2.0)):
    f = b.FindFootprintByReference(ref); p = f.GetPosition(); text(s, T(p.x) + dx, T(p.y) + dy, 0, 0.8)
# credit on the bottom side (mirrored so it reads correctly from behind)
text("Servo Motion Controller rev B", 57.5, 33.0, 0, 1.2, pcbnew.B_SilkS)
text("designed by Mauricio van der Maesen de Sombreff, 2026", 57.5, 35.2, 0, 1.0, pcbnew.B_SilkS)
text("github.com/n2048-creative-technology/servo-motion-controller", 57.5, 37.0, 0, 0.8, pcbnew.B_SilkS)

# --- GND stitching vias: 6 mm grid, only where >= 0.75 mm from every non-GND copper object and not near holes/edge
gnd = N["GND"]
segs = []   # (x1,y1,x2,y2,half_width,net)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T: segs.append((T(t.GetPosition().x), T(t.GetPosition().y), T(t.GetPosition().x), T(t.GetPosition().y), T(t.GetWidth()) / 2, t.GetNetname()))
    else: segs.append((T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y), T(t.GetWidth()) / 2, t.GetNetname()))
pads = []
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox(); drill = T(p.GetDrillSize().x) if p.GetDrillSize().x else 0
        pads.append((T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()), p.GetNetname(), drill, f.GetReference()))
holes = [(T(f.GetPosition().x), T(f.GetPosition().y)) for f in b.GetFootprints() if f.GetReference().startswith("H")]
def dseg(px, py, s):
    x1, y1, x2, y2, hw, _ = s; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + u * dx), py - (y1 + u * dy)) - hw
def dbox(px, py, p):
    cx = max(p[0] - px, 0, px - p[2]); cy = max(p[1] - py, 0, py - p[3]); return math.hypot(cx, cy)
W, H = T(b.GetBoardEdgesBoundingBox().GetWidth()), T(b.GetBoardEdgesBoundingBox().GetHeight())
x0, y0 = T(b.GetBoardEdgesBoundingBox().GetLeft()), T(b.GetBoardEdgesBoundingBox().GetTop())
placed = []
y = y0 + 3.0
while y < y0 + H - 2.5:
    x = x0 + 3.0
    while x < x0 + W - 2.5:
        ok = all(dseg(x, y, s) > (0.5 if s[5] in ("RLY_COM", "RLY_NO") else 0.2) + 0.3 + 0.25 for s in segs if s[5] != "GND") and all(dseg(x, y, s) > 0.3 + 0.2 for s in segs if s[5] == "GND") \
            and all(dbox(x, y, p) > (0.5 if p[4] in ("RLY_COM", "RLY_NO") else 0.2) + 0.3 + 0.25 for p in pads if p[4] != "GND") and all(dbox(x, y, p) > 0.3 + 0.3 for p in pads if p[4] == "GND") \
            and all(math.hypot(x - hx, y - hy) > 4.6 for hx, hy in holes)
        if ok:
            v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(gnd); b.Add(v); placed.append((x, y))
        x += 6.0
    y += 6.0
print("labels done; stitching vias:", len(placed))
b.Save(P)
