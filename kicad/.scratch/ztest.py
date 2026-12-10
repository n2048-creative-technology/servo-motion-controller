import pcbnew, sys
MM=pcbnew.FromMM
b=pcbnew.LoadBoard("/home/mauricio/projects/servo-motion-controller/kicad/.scratch/unrouted.kicad_pcb")
gnd=b.GetNetInfo().NetsByName()["GND"]
step=sys.argv[1]
z=pcbnew.ZONE(b); z.SetLayer(pcbnew.B_Cu); z.SetNet(gnd)
o=pcbnew.SHAPE_POLY_SET(); o.NewOutline()
for x,y in [(0.3,0.3),(99.7,0.3),(99.7,79.7),(0.3,79.7)]: o.Append(MM(x),MM(y))
z.SetOutline(o); z.SetMinThickness(MM(0.25)); z.SetLocalClearance(MM(0.3))
if 'p' in step: z.SetAssignedPriority(1)
if 'n' in step: z.SetZoneName("GND_BCU")
if 'c' in step: z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
if 't' in step: z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.6))
b.Add(z)
if 'f' in step:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save("/home/mauricio/projects/servo-motion-controller/kicad/.scratch/zt_%s.kicad_pcb"%step); print("ok",step)
