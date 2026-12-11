#!/usr/bin/env python3
"""Hand-routed power copper, laid down BEFORE Freerouting and locked (exported to the DSN as protected wiring).
Run after gen_pcb.py, before prep.py:  flatpak run --command=python3 --filesystem=home org.kicad.KiCad tools/pre_route.py

Why by hand: the autorouter optimises connectivity, not current or loop area. These paths follow the datasheet
layout rules (TI TPS54560B sec.10.1 / fig.57, TI TPS54202 sec.7.4, Espressif ESP32-C3-WROOM-02U fig.9-1):
  - 7 A input path J1 -> F1 -> Q8 -> Q1 -> Cin on F.Cu only (no via carries input current)
  - TPS54560B hot loop: Cin -> VIN pin -> SW -> catch diode -> diode anode -> Cin GND, all on F.Cu, minimum area;
    BOOT trace on B.Cu so the topside ground strip stays whole (TI fig.57); GND pin tied to the PowerPAD
  - servo rail: L1 -> output cap -> one bus to both load-switch sources; MOT_X/MOT_Y drains straight to the headers
  - TPS54202: SW pin -> inductor, VIN pin -> Cin, GND pin -> output-cap GND, all direct
  - ESP32 module: 0.1 uF + 10 uF on the 3V3 pin
Positions come from the pads (layout.py places the parts), so a placement change moves the copper with it."""
import os, pcbnew

R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
P = R + "/servo-motion-controller.kicad_pcb"
b = pcbnew.LoadBoard(P)
MM = pcbnew.FromMM; T = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
FC, BC = pcbnew.F_Cu, pcbnew.B_Cu

# idempotent: drop earlier hand-routed copper (locked tracks/vias)
old = [t for t in b.GetTracks() if t.IsLocked()]
if old:                                   # pcbnew handles go stale after Remove(): save and reload before using the board
    for t in old: b.Remove(t)
    b.Save(P); b = pcbnew.LoadBoard(P)
N = b.GetNetInfo().NetsByName()

def pad(ref, num):
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNumber() == num: return (T(p.GetPosition().x), T(p.GetPosition().y))
    raise KeyError(ref + "." + num)

def trk(net, pts, w, layer=FC):
    pts = [pad(*p.split(".")) if isinstance(p, str) else p for p in pts]
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(layer)
        t.SetNet(N[net]); t.SetLocked(True); b.Add(t)

def via(net, x, y, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(N[net]); v.SetLocked(True); b.Add(v)

def bar(net, ref, nums, w, dx=0.0, dy=0.0):
    """tie a row of pins (SOIC drains/sources) with a track through/near their centres"""
    pts = [pad(ref, n) for n in nums]
    pts = sorted(pts); trk(net, [(pts[0][0] + dx, pts[0][1] + dy), (pts[-1][0] + dx, pts[-1][1] + dy)], w)
    return pts

# ---------------------------------------------------------------- input path (7 A fuse)
j1, f1a, f1b = pad("J1", "1"), pad("F1", "1"), pad("F1", "2")
trk("VIN_A", [j1, (f1a[0], j1[1] - (f1a[0] - j1[0])), f1a], 2.0)          # 45 deg up to the fuse
q8af = bar("VIN_AF", "Q8", ["5", "6", "7", "8"], 1.2, dy=0)               # drains (input side) column
q8af = sorted(q8af, key=lambda p: p[1])
xaf = q8af[0][0] - 0.5
trk("VIN_AF", [(xaf, q8af[0][1]), (xaf, q8af[-1][1])], 1.2)
trk("VIN_AF", [f1b, (xaf - 1.0, f1b[1]), (xaf, q8af[0][1])], 2.0)
q8rp = sorted([pad("Q8", n) for n in "123"], key=lambda p: p[1])
q1rp = sorted([pad("Q1", n) for n in "123"], key=lambda p: p[1])
x8, x1 = q8rp[0][0] + 0.5, q1rp[0][0] - 0.5
trk("VIN_RP", [(x8, q8rp[0][1]), (x8, q8rp[-1][1])], 1.2)
trk("VIN_RP", [(x1, q1rp[0][1]), (x1, q1rp[-1][1])], 1.2)
ym = q8rp[1][1]
trk("VIN_RP", [(x8, ym), (x1, ym)], 2.0)
q1p = sorted([pad("Q1", n) for n in "5678"], key=lambda p: p[1])
xp = q1p[0][0] + 0.5
trk("VIN_P", [(xp, q1p[0][1]), (xp, q1p[-1][1])], 1.2)

# ---------------------------------------------------------------- TPS54560B (U2) power stage
c3v, c2v, c4v, u2vin = pad("C3", "1"), pad("C2", "1"), pad("C4", "1"), pad("U2", "2")
xj = c3v[0] - 2.4                                                          # VIN_P drop beside Cin
trk("VIN_P", [(xp, q1p[-1][1]), (xj, q1p[-1][1] + (xj - xp)), (xj, c3v[1]), c3v, c2v], 2.0)
trk("VIN_P", [c2v, (c2v[0] + 0.9, u2vin[1]), u2vin], 1.2)                 # passes over C4's VIN pad
c1v = pad("C1", "1")                                                      # 100 uF input bulk -> Cin strip, top layer
trk("VIN_P", [c1v, (c1v[0], c1v[1] - 1.6), (c1v[0] + 3.1, c1v[1] - 4.7), (xj - 0.8, c1v[1] - 4.7), (xj, c3v[1])], 2.0)
# topside ground strip: Cin GND -> C4 GND -> catch-diode anode (the hot-loop return)
c3g, c2g, c4g, d2a = pad("C3", "2"), pad("C2", "2"), pad("C4", "2"), pad("D2", "2")
trk("GND", [c3g, c2g, (c4g[0], c2g[1]), (c4g[0] + 1.7, d2a[1]), d2a], 2.0)
trk("GND", [c4g, (c4g[0], c2g[1])], 0.8)
via("GND", (c3g[0] + c2g[0]) / 2, c2g[1]); via("GND", c4g[0] + 2.6, d2a[1]); via("GND", c4g[0] + 3.8, d2a[1])
trk("GND", ["U2.7", (pad("U2", "7")[0] - 2.6, pad("U2", "7")[1])], 0.6)  # GND pin straight onto the PowerPAD
u2c = b.FindFootprintByReference("U2").GetPosition()                     # PowerPAD -> topside ground strip (heat + TI fig.57)
trk("GND", [(d2a[0] - 0.5, T(u2c.y) - 1.5), (d2a[0] - 0.5, d2a[1])], 1.0)
# SW node: pin 8 -> BOOT cap -> diode cathode -> inductor
u2sw, c5sw, d2k, l1a = pad("U2", "8"), pad("C5", "2"), pad("D2", "1"), pad("L1", "1")
trk("SW_SRV", [u2sw, c5sw], 1.2)
trk("SW_SRV", [c5sw, (d2k[0], c5sw[1] - (d2k[0] - c5sw[0])), d2k], 1.6)
trk("SW_SRV", [d2k, (l1a[0], d2k[1] + (l1a[0] - d2k[0])), l1a], 2.0)
# BOOT on B.Cu (TI fig.57: keeps the topside ground area unbroken)
u2bt, c5bt = pad("U2", "1"), pad("C5", "1")
v1 = (u2bt[0] + 0.8, u2bt[1] - 1.7); v2 = (c5bt[0] + 1.4, c5bt[1] + 0.2)
via("BOOT_SRV", *v1); via("BOOT_SRV", *v2)
trk("BOOT_SRV", [u2bt, v1], 0.4); trk("BOOT_SRV", [c5bt, v2], 0.4)
trk("BOOT_SRV", [v1, (v2[0], v1[1]), v2], 0.4, BC)

# ---------------------------------------------------------------- servo rail and load switches
l1b, c8v = pad("L1", "2"), pad("C8", "1")
src = sorted([pad("Q5", n) for n in "123"] + [pad("Q6", n) for n in "123"])
ybus = src[0][1] + 2.4
r33v, r34v = pad("R33", "2"), pad("R34", "2")
xs = sorted([x for x, _ in src] + [r33v[0], r34v[0]])
trk("V_SERVO", [l1b, (l1b[0] + 1.0, c8v[1]), c8v, (c8v[0] + 0.8, ybus), (xs[0], ybus)], 1.6)
trk("V_SERVO", [(a, ybus) for a in xs], 1.6)                              # bus split at every tap (no T-junctions)
for s in src: trk("V_SERVO", [s, (s[0], ybus)], 0.6)
for r in (r33v, r34v): trk("V_SERVO", [r, (r[0], ybus)], 0.6)             # gate pull-ups to the source rail
# output ceramics C9/C10 and bulk C11 on the same top-layer rail as C8, left of their GND pads; GND via beside each
c9v, c10v, c11v = pad("C9", "1"), pad("C10", "1"), pad("C11", "1")
xo = c8v[0] - 2.4
trk("V_SERVO", [c8v, (xo, c8v[1]), (xo, c9v[1]), (xo, c10v[1])], 1.6)
trk("V_SERVO", [(xo, c9v[1]), c9v], 1.6)
trk("V_SERVO", [(xo, c10v[1]), c10v, (c11v[0] - 1.5, c10v[1]), (c11v[0], c10v[1] - 1.5), c11v], 1.6)
for c in ("C9", "C10"):
    g = pad(c, "2"); via("GND", g[0] + 2.1, g[1]); trk("GND", [g, (g[0] + 2.1, g[1])], 0.8)
c8g = pad("C8", "2"); via("GND", c8g[0], c8g[1] - 1.5); trk("GND", [c8g, (c8g[0], c8g[1] - 1.5)], 0.6)
for q, j, side in (("Q5", "J3", -1), ("Q6", "J4", +1)):
    net = "MOT_X" if q == "Q5" else "MOT_Y"
    dr = sorted([pad(q, n) for n in "5678"]); yd = dr[0][1]
    trk(net, [dr[0], dr[-1]], 1.2)
    jp = pad(j, "2"); xr = (dr[0][0] - 1.1) if side < 0 else (dr[-1][0] + 0.3)
    end = dr[0] if side < 0 else dr[-1]
    trk(net, [end, (xr, yd), (xr, jp[1]), jp], 1.6)                       # around the header's signal pin

# ---------------------------------------------------------------- TPS54202 (U3)
trk("SW_3V3", ["U3.2", "L2.1"], 0.6)                                   # 0.95 mm pin pitch limits the width at the pin
u3vin, c14v, c13v = pad("U3", "3"), pad("C14", "1"), pad("C13", "1")
trk("VIN_LOGIC", [u3vin, (u3vin[0], c14v[1]), c13v], 0.6)
u3g, c16g, c17g = pad("U3", "1"), pad("C16", "2"), pad("C17", "2")
trk("GND", [u3g, (u3g[0] - 0.8, u3g[1] - 0.8), (c16g[0], c16g[1] + 0.0)], 0.8)
trk("GND", [c16g, c17g], 0.8)
via("GND", c16g[0] + 1.3, (c16g[1] + c17g[1]) / 2); trk("GND", [c16g, (c16g[0] + 1.3, (c16g[1] + c17g[1]) / 2), c17g], 0.5)
c14g, c13g = pad("C14", "2"), pad("C13", "2")
via("GND", c14g[0] + 1.0, (c14g[1] + c13g[1]) / 2); trk("GND", [c14g, (c14g[0] + 1.0, (c14g[1] + c13g[1]) / 2), c13g], 0.5)
trk("3V3", ["L2.2", "C16.1", "C17.1"], 0.8)

# ---------------------------------------------------------------- ESP32-C3 module supply
trk("3V3", ["U1.1", "C19.1", "C18.1"], 0.8)
c19g, c18g = pad("C19", "2"), pad("C18", "2")
via("GND", (c19g[0] + c18g[0]) / 2, c19g[1] + 1.2); trk("GND", [c19g, ((c19g[0] + c18g[0]) / 2, c19g[1] + 1.2), c18g], 0.5)

# ---------------------------------------------------------------- 74AHCT1G125 decoupling GND vias
for c in ("C23", "C24"):
    g = pad(c, "2"); via("GND", g[0], g[1] - 1.4); trk("GND", [g, (g[0], g[1] - 1.4)], 0.5)

# ---------------------------------------------------------------- USB-C J6 -> USBLC6 U4 (D+/D- swap once)
# At J6 the pair leaves as D- (left, A7/B7 tie) / D+ (right, B6); U4 takes D+ on pin 1 (top), D- on pin 3 (bottom).
# D+ stays on F.Cu; D- hops under D+ on B.Cu between two 0.6/0.3 mm vias. U4.2 gets its own GND via.
pb6 = [p for p in b.FindFootprintByReference("J6").Pads() if p.GetNumber() == "B6"][0]
top = T(pb6.GetBoundingBox().GetTop())
a7, b7, b6 = pad("J6", "A7"), pad("J6", "B7"), pad("J6", "B6")
u4a, u4g, u4c = pad("U4", "1"), pad("U4", "2"), pad("U4", "3")
gx = u4g[0] - 1.66
via("GND", gx, u4g[1]); trk("GND", [(gx, u4g[1]), u4g], 0.3)
yk = top - 2.385; dxk = yk - u4a[1]
trk("USB_DP_RAW", [b6, (b6[0], yk), (b6[0] + dxk, u4a[1]), u4a], 0.2)
ytie = a7[1] - 1.055                                                      # tie row drawn by gen_pcb.py
w1 = (b7[0], ytie - 0.955); w2 = (b6[0] + 1.25, w1[1])
trk("USB_DN_RAW", [(b7[0], ytie), w1], 0.15); via("USB_DN_RAW", *w1)
trk("USB_DN_RAW", [w1, w2], 0.2, BC); via("USB_DN_RAW", *w2)
kx = w2[0] + (w2[1] - u4c[1])
trk("USB_DN_RAW", [w2, (kx, u4c[1]), u4c], 0.2)

b.Save(P)
print("pre_route: locked tracks", sum(1 for t in b.GetTracks() if t.IsLocked()))
