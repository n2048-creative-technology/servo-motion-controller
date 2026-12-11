#!/usr/bin/env python3
"""Build servo-motion-controller.kicad_pcb from design.py + layout.py.
Runs inside KiCad's python:  flatpak run --command=python3 --filesystem=home org.kicad.KiCad tools/gen_pcb.py
Stages: place -> outline/keepouts -> nets -> netclasses -> save. (route.py does routing, finish.py zones/silk.)"""
import os, sys, importlib.util, math
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, ".."))
def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
D = load("design"); LAY = load("layout")

FP_ROOT = "/app/extensions/Library/Footprints/footprints"
JLC = os.path.join(ROOT, "lib", "jlc_parts.pretty")
PCB = os.path.join(ROOT, "servo-motion-controller.kicad_pcb")
MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
W, H = D.BOARD_W, D.BOARD_H

board = pcbnew.CreateEmptyBoard()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
ds.m_MinThroughDrill = MM(0.2)
ds.m_CopperEdgeClearance = MM(0.3)
ds.m_TrackMinWidth = MM(0.15)
ds.m_ViasMinSize = MM(0.45)
ds.m_MinSilkTextHeight = MM(0.6)
ds.m_MinSilkTextThickness = MM(0.1)
ds.m_SilkClearance = MM(0.0)
ds.SetCopperLayerCount(2)

# outline with rounded corners (r = 2 mm)
R = 2.0
def seg(a, b):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetWidth(MM(0.15)); board.Add(s)
def arc(c, a0, a1, mid):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetArcGeometry(V(*a0), V(*mid), V(*a1)); s.SetWidth(MM(0.15)); board.Add(s)
k = R * (1 - math.sqrt(0.5))
seg((R, 0), (W - R, 0)); seg((W, R), (W, H - R)); seg((W - R, H), (R, H)); seg((0, H - R), (0, R))
arc(None, (W - R, 0), (W, R), (W - k, k)); arc(None, (W, H - R), (W - R, H), (W - k, H - k))
arc(None, (R, H), (0, H - R), (k, H - k)); arc(None, (0, R), (R, 0), (k, k))

MODEL_FIX = {
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12": "lib/3dmodels/USB_C_Receptacle_HRO_TYPE-C-31-M-12.step",
    "Texas_R-PDSO-G8_EP2.95x4.9mm_Mask2.4x3.1mm": "lib/jlc_parts.3dshapes/POWERPAD-SO-8_L4.9-W3.9-P1.27-LS6.0-BL-EP.step",
    "SW_Push_1P1T_XKB_TS-1187A": "lib/jlc_parts.3dshapes/SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5.step",
    "Fuse_Littelfuse-NANO2-451_453": "lib/jlc_parts.3dshapes/FUSE-SMD_L6.1-W2.7-H2.7.step",
}
def load_fp(spec):
    lib, name = spec.split(":")
    path = JLC if lib == "jlc_parts" else (os.path.join(ROOT, "lib", "local.pretty") if lib == "local" else f"{FP_ROOT}/{lib}.pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None: raise RuntimeError("footprint not found " + spec)
    for m in fp.Models():                      # point 3D models at project-relative STEP files (the flatpak 3D library lacks several)
        f = m.m_Filename
        if f.startswith("lib/"): m.m_Filename = "${KIPRJMOD}/" + f.replace(".wrl", ".step")
        for key, repl in MODEL_FIX.items():
            if key in f: m.m_Filename = "${KIPRJMOD}/" + repl
    return fp

placed = {}
for p in D.PARTS:
    x, y, rot = LAY.place(p["ref"], p["pos"])
    fp = load_fp(p["fp"])
    fp.SetReference(p["ref"]); fp.SetValue(p["value"])
    fp.SetFPID(pcbnew.LIB_ID(*p["fp"].split(":")))          # keep the library nickname (schematic parity)
    fp.SetExcludedFromBOM(not p["lcsc"])                       # same rule as gen_sch.py: no LCSC = test pad / hole
    fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(rot)
    mpn = p["mpn"] or (p["value"] if p["lcsc"] else None)    # same fallback as gen_sch.py
    for key, val in (("LCSC", p["lcsc"]), ("MPN", mpn), ("Note", p["note"])):
        if val:
            fp.SetField(key, val)
            try: fp.GetField(key).SetVisible(False)
            except Exception: pass
    board.Add(fp); placed[p["ref"]] = (fp, p)

# nets from design.py (names exactly as the schematic labels)
nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]
for ref, (fp, p) in placed.items():
    pads = {}
    for pad in fp.Pads(): pads.setdefault(pad.GetNumber(), []).append(pad)
    for pin, nm in p["pins"].items():
        # USB-C: A1/B12 style pins are physically merged in some footprints; match by number list
        for pad in pads.get(pin, []): pad.SetNet(net(nm))
    # footprint-specific pad->pin remaps (easyeda parts merge pin numbers)
    for pad in fp.Pads():
        if pad.GetNet().GetNetname() == "":
            alias = LAY.PAD_ALIAS.get((ref, pad.GetNumber()))
            if alias: pad.SetNet(net(alias))

# no-connect pins: KiCad's schematic gives each one a net "unconnected-(REF-PIN-PadN)"; use the same so parity is clean
for (ref, pin), pname in D.NOCONNECT.items():
    for pad in placed[ref][0].Pads():
        if pad.GetNumber() == pin: pad.SetNet(net(f"unconnected-({ref}-{pname}-Pad{pin})"))

# mounting-hole + shield pads of USB: tie to GND already via pins SH. Nothing else.
board.Save(PCB)
unconn = [(r, pad.GetNumber()) for r, (fp, p) in placed.items() for pad in fp.Pads()
          if pad.GetNet().GetNetname() == "" and pad.GetNumber() not in ("",) and (r, pad.GetNumber()) not in LAY.PAD_IGNORE]
print("saved", PCB, "footprints", len(placed), "nets", len(nets))
print("pads without a net:", unconn)

# ---- quick placement sanity: courtyard overlaps and off-board parts
def cy(fp): return fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else fp.GetBoundingBox(False)
items = []
for ref, (fp, p) in placed.items():
    if ref.startswith(("H", "TP")): continue
    items.append((ref, cy(fp)))
over = []
for i in range(len(items)):
    for j in range(i + 1, len(items)):
        a, b = items[i][1], items[j][1]
        if a.Intersects(b): over.append((items[i][0], items[j][0]))
print("courtyard overlaps:", len(over)); print(over)
off = []
for ref, bb in items:
    l, r, t, b_ = [pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetRight(), bb.GetTop(), bb.GetBottom())]
    if l < 0.3 or t < -9.0 or r > W - 0.3 or b_ > H - 0.3: off.append((ref, round(l, 1), round(t, 1), round(r, 1), round(b_, 1)))
print("outside board (courtyard):", off)

# ---- hand-routed USB-C escape (0.5 mm pitch pads defeat the autorouter): D+/D- cross-tie, VBUS/CC stubs
b2 = pcbnew.LoadBoard(PCB)
def trk(net, layer, pts, w):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b2); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(b2.GetNetInfo().NetsByName()[net]); b2.Add(t)
def via(net, x, y, d=0.6, dr=0.3):
    v = pcbnew.PCB_VIA(b2); v.SetPosition(V(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(dr)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetNet(b2.GetNetInfo().NetsByName()[net]); b2.Add(v)
FC, BC = pcbnew.F_Cu, pcbnew.B_Cu
j6 = b2.FindFootprintByReference("J6")
assert int(round(j6.GetOrientationDegrees())) % 360 == 0, "USB escape below assumes J6 at 0 deg (mating face on the bottom edge)"
pads = {p.GetNumber(): p for p in j6.Pads() if p.GetNumber()}
pp = {k: (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for k, p in pads.items()}
bb = pads["A6"].GetBoundingBox()
top, bot = pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetBottom())     # inner (board side) / outer (under the shell) pad ends
yi = top - 0.2 - 0.075 - 0.05       # 0.15 mm track, 0.2 mm clearance to the pad row, 0.05 margin
yo = bot + 0.2 + 0.075 + 0.05
dp, dn = "USB_DP_RAW", "USB_DN_RAW"
# pad order along x: B7(D-) A6(D+) A7(D-) B6(D+). No vias (rev C used 0.45/0.2 mm vias: JLC high-precision surcharge).
# D- : B7 <-> A7 tied on F.Cu just inboard of the pad row (passes over A6's pad end); exits upward from A7.
trk(dn, FC, [pp["B7"], (pp["B7"][0], yi), (pp["A7"][0], yi), pp["A7"]], 0.15)
# D+ : A6 <-> B6 tied on F.Cu just outboard of the pad row, under the receptacle body; exits upward from B6.
trk(dp, FC, [pp["A6"], (pp["A6"][0], yo), (pp["B6"][0], yo), pp["B6"]], 0.15)
# VBUS: A4/B9 (left) and B4/A9 (right) are separate pads of one net -> 0.6/0.3 mm via above each, tie on B.Cu
yv = top - 0.38
for k in ("A4", "B4"):
    via("VBUS", pp[k][0], yv, 0.6, 0.3)
    trk("VBUS", FC, [(pp[k][0], yv), pp[k]], 0.5)
trk("VBUS", BC, [(pp["A4"][0], yv), (pp["B4"][0], yv)], 0.5)
b2.Save(PCB); print("USB escape tracks added")
