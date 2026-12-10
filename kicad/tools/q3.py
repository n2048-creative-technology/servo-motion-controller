import pcbnew
b=pcbnew.LoadBoard("servo-motion-controller.kicad_pcb"); T=lambda v: round(pcbnew.ToMM(v),2)
for t in b.GetTracks():
    s,e=t.GetStart(),t.GetEnd()
    if t.Type()==pcbnew.PCB_VIA_T:
        if T(s.x)<30 and T(s.y)<32: print('via',t.GetNetname(),T(s.x),T(s.y))
    elif T(s.x)<30 and T(e.x)<30 and T(s.y)<32 and T(e.y)<32 and t.GetNetname()!='GND': print('trk',t.GetNetname(),t.GetLayerName(),(T(s.x),T(s.y)),(T(e.x),T(e.y)),T(t.GetWidth()))
