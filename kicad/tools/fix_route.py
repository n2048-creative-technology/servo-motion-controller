"""Closes the 3 nets Freerouting leaves open (hand-routed, verified by DRC). Idempotent per run: run once after import_ses."""
import pcbnew, os
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
MM=pcbnew.FromMM; V=lambda x,y: pcbnew.VECTOR2I(MM(x),MM(y))
b=pcbnew.LoadBoard(R+"/servo-motion-controller.kicad_pcb"); N=b.GetNetInfo().NetsByName()
FC,BC=pcbnew.F_Cu,pcbnew.B_Cu
def trk(net,layer,pts,w):
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(N[net]); b.Add(t)
def via(net,x,y,d=0.6,dr=0.3):
    v=pcbnew.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetWidth(MM(d)); v.SetDrill(MM(dr)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(N[net]); b.Add(v)
# USB D+ : J6 A6/B6 tie -> via -> B.Cu -> existing via near U4
via("USB_DP_RAW",40.25,76.09,0.45,0.2); trk("USB_DP_RAW",BC,[(40.25,76.09),(40.25,73.8),(43.61,70.4),(43.61,69.79)],0.2)
# VBUS: U4.5 -> B.Cu -> J6 VBUS pair
trk("VBUS",FC,[(51.14,70.0),(52.3,70.0)],0.4); via("VBUS",52.3,70.0)
trk("VBUS",BC,[(52.3,70.0),(52.3,78.59),(42.45,78.59)],0.4)
b.Save(R+"/servo-motion-controller.kicad_pcb"); print("fix_route done")
