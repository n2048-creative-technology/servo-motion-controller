"""Hand route for USB D+ (J6.A6/B6 -> U4.1): Freerouting leaves it open every run. Run after import_ses.py, before labels.py."""
import pcbnew, os
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
MM=pcbnew.FromMM; V=lambda x,y: pcbnew.VECTOR2I(MM(x),MM(y))
b=pcbnew.LoadBoard(R+"/servo-motion-controller.kicad_pcb"); N=b.GetNetInfo().NetsByName()
conn=b.GetConnectivity(); conn.RecalculateRatsnest()
if conn.GetUnconnectedCount(False) == 0:
    print("fix_usb done (nothing to fix: D+ already routed)"); raise SystemExit
def trk(layer,pts,w):
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(N["USB_DP_RAW"]); b.Add(t)
def via(x,y):
    v=pcbnew.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetWidth(MM(0.45)); v.SetDrill(MM(0.2)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(N["USB_DP_RAW"]); b.Add(v)
via(54.75, 79.59)
trk(pcbnew.F_Cu,[(54.25,79.59),(55.25,79.59)],0.15)
trk(pcbnew.B_Cu,[(54.75,79.59),(54.75,76.0),(58.84,71.83)],0.2)
b.Save(R+"/servo-motion-controller.kicad_pcb"); print("fix_usb done")
