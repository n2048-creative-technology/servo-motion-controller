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
# (rev E: R11 sits between the headers, so J3 is labelled on its left and J4 on its right)
for x0, side, name, xn, sz in ((88.5, -1, "X", 84.4, 0.8), (94.5, +1, "Y", 98.35, 0.7)):
    for i, s in enumerate(("-", "+", "S")): text(s, x0 + 2.4 * side, 2.9 + 2.54 * i, 0, 1.0)
    text("SERVO " + name, xn, 5.4, 90, sz)
# relay terminal J5: pin1 NO (y 51.1), pin2 COM (y 46.0)
text("NO", 106.0, 54.6, 0, 1.0); text("COM", 105.0, 41.6, 0, 1.0); text("RELAY 10A", 109.0, 36.8, 0, 0.9)
# USB-C
text("USB-C", 55.0, 71.8, 0, 1.0)
# pogo pads J7: GND 3V3 EN IO9 TX RX (TX = IO21, RX = IO20) -- labels to the right of each pad
for i, s in enumerate(("GND", "3V3", "EN", "IO9", "TX", "RX")): text(s, 25.6, 60.0 + 2.54 * i, 0, 0.9, just="l")
text("PROG", 27.5, 57.6, 0, 0.9)
# buttons
text("SW1 BOOT", 81.0, 59.8, 0, 0.9); text("SW2 RESET", 81.0, 67.8, 0, 0.9)
# DIP switch SW3
text("1 MOTOR X", 12.6, 49.5, 90, 0.8); text("2 MOTOR Y", 14.1, 49.5, 90, 0.8)
text("SW3 MAIN", 9.0, 57.0, 0, 0.9); text("ON  OFF", 9.0, 67.2, 0, 0.8)
# LEDs
for ref, s, dx, dy in (("D3", "SERVO", 0, 2.0), ("D7", "RELAY", 0, 2.0), ("D8", "3V3", 0, 2.0), ("D9", "D9 STATUS", 0, -2.0)):
    f = b.FindFootprintByReference(ref); p = f.GetPosition(); text(s, T(p.x) + dx, T(p.y) + dy, 0, 0.8)
# refs now carried by the labels above
for ref in ("SW1", "SW2", "SW3", "D9"): b.FindFootprintByReference(ref).Reference().SetVisible(False)
# SW4's own "ON" text sits on its pads (the switch body is marked ON anyway)
for g in b.FindFootprintByReference("SW4").GraphicalItems():
    if g.GetClass() == "PCB_TEXT" and g.GetLayer() == pcbnew.F_SilkS: g.SetText(" ")
# --- reference designators: move any that overlap pads, silkscreen, other text or the board edge
def rect(bb, m=0.0): return (T(bb.GetLeft()) - m, T(bb.GetTop()) - m, T(bb.GetRight()) + m, T(bb.GetBottom()) + m)
def hit(a, c): return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
eb = rect(b.GetBoardEdgesBoundingBox(), -0.6)          # silk keeps 0.6 mm inside the edge
obst = []                                              # (rect, owner ref or None)
for f in b.GetFootprints():
    for p in f.Pads(): obst.append((rect(p.GetBoundingBox(), 0.08), f.GetReference()))
    for g in f.GraphicalItems():
        if g.GetLayer() == pcbnew.F_SilkS:
            if g.GetClass() == "PCB_TEXT" and not g.GetShownText(False).strip(): continue
            if g.GetClass() == "PCB_SHAPE" and g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
                a, c = g.GetStart(), g.GetEnd(); w = T(g.GetWidth()) / 2 + 0.1
                obst.append(((min(T(a.x), T(c.x)) - w, min(T(a.y), T(c.y)) - w, max(T(a.x), T(c.x)) + w, max(T(a.y), T(c.y)) + w), f.GetReference()))
            else:
                obst.append((rect(g.GetBoundingBox(), 0.1), f.GetReference()))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.F_SilkS: obst.append((rect(d.GetBoundingBox(), 0.1), None))
for h in [f for f in b.GetFootprints() if f.GetReference().startswith("H")]:
    obst.append((rect(h.GetBoundingBox(False), 0.0), h.GetReference()))
refs = [f for f in b.GetFootprints() if f.Reference().IsVisible() and f.GetLayer() == pcbnew.F_Cu]
placed_refs = {}
def ok(ref, r, own=True):
    # own=False: ignore the part's own pads/outline (the library's default spot already clears them; a bounding box
    # is stricter than KiCad's glyph-level check)
    if not (eb[0] <= r[0] and r[2] <= eb[2] and eb[1] <= r[1] and r[3] <= eb[3]): return False
    if any(hit(r, o) for o, owner in obst if own or owner != ref): return False
    return not any(hit(r, q) for k, q in placed_refs.items() if k != ref)
moved = []
for f in sorted(refs, key=lambda f: f.GetReference()):
    fld = f.Reference(); ref = f.GetReference()
    if ok(ref, rect(fld.GetBoundingBox()), own=False): placed_refs[ref] = rect(fld.GetBoundingBox()); continue
    cb = f.GetCourtyard(pcbnew.F_CrtYd).BBox() if f.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else f.GetBoundingBox(False)
    l, t, r_, bt = rect(cb); cx, cy = (l + r_) / 2, (t + bt) / 2
    h = T(fld.GetTextHeight()); p0 = fld.GetPosition(); a0 = fld.GetTextAngleDegrees()
    cands = []
    for d in (0.0, 0.4, 0.8, 1.2, 1.6, 2.2, 2.8):
        cands += [(cx, t - h / 2 - 0.15 - d, 0), (cx, bt + h / 2 + 0.15 + d, 0),
                  (l - h / 2 - 0.15 - d, cy, 90), (r_ + h / 2 + 0.15 + d, cy, 90)]
        for sx in (-1.5, 1.5, -3.0, 3.0, -4.5, 4.5):
            cands += [(cx + sx, t - h / 2 - 0.15 - d, 0), (cx + sx, bt + h / 2 + 0.15 + d, 0)]
    for sz, (x, y, a) in [(sz, c) for sz in (h, 0.8) for c in cands]:    # crowded spots: retry at 0.8 mm text
        fld.SetTextSize(pcbnew.VECTOR2I(MM(sz), MM(sz))); fld.SetTextAngleDegrees(a); fld.SetPosition(V(x, y))
        if ok(ref, rect(fld.GetBoundingBox())): moved.append(ref + ("(0.8)" if sz != h else "")); break
    else:
        fld.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h)))
        fld.SetTextAngleDegrees(a0); fld.SetPosition(p0)
        if ok(ref, rect(fld.GetBoundingBox()), own=False):
            print("labels: no better spot for", ref, "(library position kept)")
        else:                                                  # would collide: leave it off the silkscreen (F.Fab keeps it)
            fld.SetVisible(False); print("labels: no free spot for", ref, "-> hidden on silkscreen")
    if fld.IsVisible(): placed_refs[ref] = rect(fld.GetBoundingBox())
print("labels: references moved:", " ".join(moved))

# credit on the bottom side (mirrored so it reads correctly from behind)
text("Servo Motion Controller rev D", 57.5, 33.0, 0, 1.2, pcbnew.B_SilkS)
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
# second pass: fill gaps in via coverage (1 mm search grid, a via wherever none is within 4 mm). This also ties
# pour pieces that signal tracks enclose on one layer to the plane on the other, so zone fill keeps them.
gvias = [(s[0], s[1]) for s in segs if s[5] == "GND" and s[0] == s[2] and s[1] == s[3]] + placed
gap = 0
y = y0 + 2.0
while y < y0 + H - 2.0:
    x = x0 + 2.0
    while x < x0 + W - 2.0:
        if all(math.hypot(x - gx, y - gy) > 4.0 for gx, gy in gvias) \
           and all(dseg(x, y, s) > (0.5 if s[5] in ("RLY_COM", "RLY_NO") else 0.2) + 0.3 + 0.25 for s in segs if s[5] != "GND") \
           and all(dseg(x, y, s) > 0.3 + 0.2 for s in segs if s[5] == "GND") \
           and all(dbox(x, y, p) > (0.5 if p[4] in ("RLY_COM", "RLY_NO") else 0.2) + 0.3 + 0.25 for p in pads if p[4] != "GND") \
           and all(dbox(x, y, p) > 0.3 + 0.3 for p in pads if p[4] == "GND") \
           and all(math.hypot(x - hx, y - hy) > 4.6 for hx, hy in holes):
            v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(gnd); b.Add(v)
            gvias.append((x, y)); gap += 1
        x += 1.0
    y += 1.0
print("labels done; stitching vias:", len(placed), "+ gap fill:", gap)
b.Save(P)
