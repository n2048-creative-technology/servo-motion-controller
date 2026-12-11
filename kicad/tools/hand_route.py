#!/usr/bin/env python3
"""Hand route J6 (USB-C) -> U4 (USBLC6) for D+/D-. Run after import_ses.py, before fix_usb.py.
flatpak run --command=python3 --filesystem=home org.kicad.KiCad tools/hand_route.py

Why by hand: at J6 the pair leaves as D- (left, A7/B7 tie) / D+ (right, B6), but U4 takes D+ on pin 1 (top) and D- on
pin 3 (bottom), so the pair must swap once. Freerouting leaves both open. D+ stays on F.Cu; D- hops under D+ on B.Cu
between two 0.6/0.3 mm vias (JLC standard-tier hole). Freerouting's F.Cu GND track from U4.2 runs through this
corridor: it is removed and U4.2 gets its own GND via (J6's GND pads stay tied to the shell pins).
Coordinates are derived from the pads, so this survives small placement changes; clearances were checked for J6 at 0 deg."""
import os, pcbnew
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
P = R + "/servo-motion-controller.kicad_pcb"
b = pcbnew.LoadBoard(P)
MM, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
N = b.GetNetInfo().NetsByName()
FC, BC = pcbnew.F_Cu, pcbnew.B_Cu

def pad(ref, num):
    f = b.FindFootprintByReference(ref)
    p = [p for p in f.Pads() if p.GetNumber() == num][0]
    return p, (T(p.GetPosition().x), T(p.GetPosition().y))
def trk(net, layer, pts, w):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(N[net]); b.Add(t)
def via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetNet(N[net]); b.Add(v)

_, a7 = pad("J6", "A7"); _, b7 = pad("J6", "B7"); pb6, b6 = pad("J6", "B6")
_, u1 = pad("U4", "1"); _, u2 = pad("U4", "2"); _, u3 = pad("U4", "3")
top = T(pb6.GetBoundingBox().GetTop())      # read before any b.Remove(): SWIG handles go stale afterwards
if any(t.GetNetname() == "USB_DP_RAW" and t.GetLayer() == FC and abs(T(t.GetEnd().y) - u1[1]) < 1e-3 and T(t.GetEnd().x) > u1[0] - 1
       for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T):
    print("hand_route: already applied"); raise SystemExit

# 1. drop Freerouting's F.Cu GND tracks inside the J6 -> U4 corridor, then any GND stub left dangling by that
x0, x1 = b7[0] - 3.2, u2[0]
y0, y1 = u1[1] - 0.2, a7[1] - 0.9
tracks = [t for t in b.GetTracks()]
gnd_f = [t for t in tracks if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == "GND" and t.GetLayer() == FC]
gnd_vias = [t for t in tracks if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
gnd_pads = [pd for f in b.GetFootprints() for pd in f.Pads() if pd.GetNetname() == "GND"]
pts = lambda t: [(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]
drop = [t for t in gnd_f if any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts(t))]
keep = [t for t in gnd_f if t not in drop]
while True:
    cnt = {}
    for t in keep:
        for q in (t.GetStart(), t.GetEnd()): cnt[(q.x, q.y)] = cnt.get((q.x, q.y), 0) + 1
    dang = [t for t in keep for q in (t.GetStart(), t.GetEnd())
            if cnt[(q.x, q.y)] == 1 and not any(pd.HitTest(q) for pd in gnd_pads) and not any(v.HitTest(q) for v in gnd_vias)
            and abs(T(q.x) - b7[0]) < 6 and abs(T(q.y) - a7[1]) < 3]
    if not dang: break
    for t in dang:
        if t in keep: keep.remove(t); drop.append(t)
for t in drop: b.Remove(t)
removed = len(drop)

# 1b. Freerouting leaves the odd stub that goes nowhere (DRC "track_dangling"): remove track segments with a free end
#     (not on a pad, via, or another segment of the same net/layer), repeatedly, on every net.
allpads = [pd for f in b.GetFootprints() for pd in f.Pads()]
segs = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t not in drop]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
while True:
    cnt = {}
    for t in segs:
        for q in (t.GetStart(), t.GetEnd()): cnt[(t.GetNetCode(), t.GetLayer(), q.x, q.y)] = cnt.get((t.GetNetCode(), t.GetLayer(), q.x, q.y), 0) + 1
    def free(t, q):
        if cnt[(t.GetNetCode(), t.GetLayer(), q.x, q.y)] > 1: return False
        if any(v.GetNetCode() == t.GetNetCode() and v.HitTest(q) for v in vias): return False
        return not any(pd.GetNetCode() == t.GetNetCode() and pd.IsOnLayer(t.GetLayer()) and pd.HitTest(q) for pd in allpads)
    dead = [t for t in segs if free(t, t.GetStart()) or free(t, t.GetEnd())]
    if not dead: break
    for t in dead: segs.remove(t); b.Remove(t); removed += 1

# 2. U4.2 (GND) -> own via to the B.Cu plane
gx = u2[0] - 1.66
via("GND", gx, u2[1]); trk("GND", FC, [(gx, u2[1]), u2], 0.3)

# 3. D+ : J6.B6 up, diagonal, into U4.1 (F.Cu)
yk = top - 2.385                                  # knee: clear of the D- via and the J6 pad row
dx = yk - u1[1]                                   # 45 deg up to U4.1's row
trk("USB_DP_RAW", FC, [b6, (b6[0], yk), (b6[0] + dx, u1[1]), u1], 0.2)

# 4. D- : from the B7 end of the A7/B7 tie, up to via 1, B.Cu hop under D+, via 2, then F.Cu into U4.3
ytie = a7[1] - 1.055                              # tie row drawn by gen_pcb.py (yi)
v1 = (b7[0], ytie - 0.955); v2 = (b6[0] + 1.25, v1[1])
trk("USB_DN_RAW", FC, [(b7[0], ytie), v1], 0.15); via("USB_DN_RAW", *v1)
trk("USB_DN_RAW", BC, [v1, v2], 0.2); via("USB_DN_RAW", *v2)
kx = v2[0] + (v2[1] - u3[1])                      # 45 deg up to U4.3's row
trk("USB_DN_RAW", FC, [v2, (kx, u3[1]), u3], 0.2)

b.Save(P)
print(f"hand_route: removed {removed} GND F.Cu segment(s); D+/D- J6->U4 routed; U4.2 GND via at ({gx:.2f}, {u2[1]:.2f})")
