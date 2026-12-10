import pcbnew
b=pcbnew.LoadBoard("servo-motion-controller.kicad_pcb"); T=lambda v: round(pcbnew.ToMM(v),2)
for t in b.GetTracks():
    if t.GetNetname()=='USB_DP_RAW':
        s,e=t.GetStart(),t.GetEnd()
        print('via' if t.Type()==pcbnew.PCB_VIA_T else 'trk',t.GetLayerName() if t.Type()!=pcbnew.PCB_VIA_T else '',(T(s.x),T(s.y)),(T(e.x),T(e.y)),T(t.GetWidth(pcbnew.F_Cu)) if t.Type()==pcbnew.PCB_VIA_T else T(t.GetWidth()))
for r in ('U4',):
    f=b.FindFootprintByReference(r); print(r,[(p.GetNumber(),p.GetNetname(),T(p.GetPosition().x),T(p.GetPosition().y)) for p in f.Pads()])
