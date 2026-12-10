import pcbnew, sys
b=pcbnew.LoadBoard(sys.argv[1]); T=pcbnew.ToMM
for r in sys.argv[2:]:
    f=b.FindFootprintByReference(r); print(r,[(p.GetNumber(),p.GetNetname(),round(T(p.GetPosition().x),2),round(T(p.GetPosition().y),2)) for p in f.Pads() if p.GetNumber()][:20])
net=None
for t in b.GetTracks():
    if t.GetNetname() in ('IO3','USB_DP_RAW') or (t.GetNetname()=='VBUS' and T(t.GetStart().y)>68):
        k='via' if t.Type()==pcbnew.PCB_VIA_T else 'trk'
        print(k,t.GetNetname(),t.GetLayerName(),(round(T(t.GetStart().x),2),round(T(t.GetStart().y),2)),(round(T(t.GetEnd().x),2),round(T(t.GetEnd().y),2)),round(T(t.GetWidth()),2))
