import pcbnew, sys
b=pcbnew.LoadBoard("servo-motion-controller.kicad_pcb"); T=lambda v: round(pcbnew.ToMM(v),2)
for r in sys.argv[1:]:
    f=b.FindFootprintByReference(r); print(r,[(p.GetNumber(),p.GetNetname(),T(p.GetPosition().x),T(p.GetPosition().y)) for p in f.Pads() if p.GetNumber()][:8])
for t in b.GetTracks():
    if t.GetNetname() in ('IO5','VIN_B'):
        s,e=t.GetStart(),t.GetEnd()
        if t.Type()==pcbnew.PCB_VIA_T: print('via',t.GetNetname(),T(s.x),T(s.y))
        elif (T(e.x)-T(s.x))**2+(T(e.y)-T(s.y))**2>0: print('trk',t.GetNetname(),t.GetLayerName(),(T(s.x),T(s.y)),(T(e.x),T(e.y)),T(t.GetWidth()))
