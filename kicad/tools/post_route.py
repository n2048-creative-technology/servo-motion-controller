#!/usr/bin/env python3
"""Post-route cleanup, after import_ses.py:  flatpak run --command=python3 --filesystem=home org.kicad.KiCad tools/post_route.py
Freerouting leaves the odd stub that goes nowhere (DRC track_dangling). Remove unlocked track segments with a free end
(not on a pad, a via, or any other segment of the same net and layer), repeatedly. Locked copper (pre_route.py) is kept."""
import os, pcbnew
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
P = R + "/servo-motion-controller.kicad_pcb"
b = pcbnew.LoadBoard(P)
allpads = [pd for f in b.GetFootprints() for pd in f.Pads()]
segs = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
removed = 0
while True:
    def free(t, q):
        if any(o is not t and o.GetNetCode() == t.GetNetCode() and o.GetLayer() == t.GetLayer() and o.HitTest(q) for o in segs): return False
        if any(v.GetNetCode() == t.GetNetCode() and v.HitTest(q) for v in vias): return False
        return not any(pd.GetNetCode() == t.GetNetCode() and pd.IsOnLayer(t.GetLayer()) and pd.HitTest(q) for pd in allpads)
    dead = [t for t in segs if not t.IsLocked() and (free(t, t.GetStart()) or free(t, t.GetEnd()))]
    if not dead: break
    for t in dead: segs.remove(t); b.Remove(t); removed += 1
b.Save(P)
print(f"post_route: removed {removed} dangling segment(s)")
