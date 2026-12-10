import pcbnew, os, math
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
b=pcbnew.LoadBoard(R+"/servo-motion-controller.kicad_pcb"); T=pcbnew.ToMM
holes=[f for f in b.GetFootprints() if f.GetReference().startswith("H")]
KEEP=3.2/2+0.5+1.0   # M3 clearance hole + 0.5 mm copper clearance + 1.0 mm for a screw head/washer margin ~ r 3.1
for h in holes:
    hx,hy=T(h.GetPosition().x),T(h.GetPosition().y); bad=[]
    for f in b.GetFootprints():
        if f.GetReference()==h.GetReference(): continue
        for p in f.Pads():
            px,py=T(p.GetPosition().x),T(p.GetPosition().y); sz=max(T(p.GetSizeX()),T(p.GetSizeY()))/2
            d=math.hypot(px-hx,py-hy)-sz
            if d<KEEP: bad.append((f.GetReference(),p.GetNumber(),round(d,2)))
    print(h.GetReference(),(round(hx,1),round(hy,1)),"conflicts:",bad or "none")
