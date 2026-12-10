#!/usr/bin/env python3
"""After routing: GND zones (B.Cu solid plane, F.Cu pour), stitching vias, silkscreen credit, refill.
Zones are added with the (stable) ZONE API, filled with ZONE_FILLER."""
import pcbnew, os, importlib.util
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
spec=importlib.util.spec_from_file_location("design",R+"/tools/design.py"); D=importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
MM=pcbnew.FromMM; V=lambda x,y: pcbnew.VECTOR2I(MM(x),MM(y))
b=pcbnew.LoadBoard(R+"/servo-motion-controller.kicad_pcb")
W,H=D.BOARD_W,D.BOARD_H
gnd=b.GetNetInfo().NetsByName()["GND"]
def zone(layer,name,prio):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd); z.SetZoneName(name); z.SetAssignedPriority(prio)
    o=pcbnew.SHAPE_POLY_SET(); o.NewOutline()
    for x,y in [(0.3,0.3),(W-0.3,0.3),(W-0.3,H-0.3),(0.3,H-0.3)]: o.Append(MM(x),MM(y))
    z.SetOutline(o); z.SetMinThickness(MM(0.25)); z.SetLocalClearance(MM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.6))
    b.Add(z); return z
for z in list(b.Zones()): b.Remove(z)
zone(pcbnew.B_Cu,"GND_PLANE_BCU",1); zone(pcbnew.F_Cu,"GND_POUR_FCU",0)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(R+"/servo-motion-controller.kicad_pcb"); print("zones",len(b.Zones()))
