"""Closes the 3 nets Freerouting leaves open (hand-routed, verified by DRC). Idempotent per run: run once after import_ses."""
import pcbnew, os
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
MM=pcbnew.FromMM; V=lambda x,y: pcbnew.VECTOR2I(MM(x),MM(y))
FC,BC=pcbnew.F_Cu,pcbnew.B_Cu
def trk(net,layer,pts,w):
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(N[net]); b.Add(t)
def via(net,x,y,d=0.6,dr=0.3):
    v=pcbnew.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetWidth(MM(d)); v.SetDrill(MM(dr)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(N[net]); b.Add(v)


# ---- rev B closers (Freerouting leaves these two open): J1.2 -> VIN_B bridge node, IO5 buffer input -> its pull-down/MCU run
b=pcbnew.LoadBoard(R+"/servo-motion-controller.kicad_pcb"); N=b.GetNetInfo().NetsByName()
trk("VIN_B",FC,[(6.4,18.54),(25.0,18.54)],1.5); via("VIN_B",25.0,18.54,1.0,0.5)
trk("IO5",BC,[(65.56,7.77),(65.56,5.6),(93.0,5.6),(95.95,8.5),(95.95,10.17)],0.3)
b.Save(R+"/servo-motion-controller.kicad_pcb"); print("fix_route rev B done")
