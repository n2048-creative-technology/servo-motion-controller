#!/usr/bin/env python3
"""Stage 2: net classes (current-sized widths), ground zones, DSN export for Freerouting.
flatpak run --command=python3 --filesystem=home org.kicad.KiCad tools/prep.py"""
import os, importlib.util, pcbnew
HERE = "/home/mauricio/projects/servo-motion-controller/kicad/tools"; ROOT = os.path.abspath(os.path.join(HERE, ".."))
spec = importlib.util.spec_from_file_location("design", os.path.join(HERE, "design.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
PCB = os.path.join(ROOT, ".scratch/t_nozone.kicad_pcb")
MM = pcbnew.FromMM
W, H = D.BOARD_W, D.BOARD_H

b = pcbnew.LoadBoard(PCB)
ns = b.GetDesignSettings().m_NetSettings

# ---- net classes. Widths from IPC-2221 external layer, 2 oz (70 um) copper, dT = 10 C:
#   10 A -> 3.6 mm (4.0 used) | 5 A -> 1.4 mm (2.0 used) | 2 A -> 0.4 mm (0.6 used)
default = ns.GetDefaultNetclass()
default.SetTrackWidth(MM(0.3)); default.SetClearance(MM(0.25)); default.SetViaDiameter(MM(0.8)); default.SetViaDrill(MM(0.4))
for name, (w, clr, vd, vdr, nets) in D.NETCLASSES.items():
    nc = pcbnew.NETCLASS(name)
    nc.SetTrackWidth(MM(w)); nc.SetClearance(MM(clr)); nc.SetViaDiameter(MM(vd)); nc.SetViaDrill(MM(vdr))
    ns.SetNetclass(name, nc)
    for n in nets: ns.SetNetclassPatternAssignment(n, name)
# sensitive: feedback / compensation nodes thin & short, handled by router + manual check
fb = pcbnew.NETCLASS("SENSE"); fb.SetTrackWidth(MM(0.25)); fb.SetClearance(MM(0.3)); fb.SetViaDiameter(MM(0.6)); fb.SetViaDrill(MM(0.3))
ns.SetNetclass("SENSE", fb)
for n in ("FB_SRV", "FB_TOP", "COMP_SRV", "COMP_RC", "RT_SRV", "FB_3V3", "EN_SRV"): ns.SetNetclassPatternAssignment(n, "SENSE")
b.SynchronizeNetsAndNetClasses(False)

nets = b.GetNetInfo().NetsByName()
gnd = nets["GND"]

def zone(layer, prio, name):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer); z.SetNet(gnd); z.SetAssignedPriority(prio); z.SetZoneName(name)
    o = pcbnew.SHAPE_POLY_SET(); o.NewOutline()
    for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]: o.Append(MM(x), MM(y))
    z.SetOutline(o)
    z.SetMinThickness(MM(0.25)); z.SetLocalClearance(MM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.6))
    b.Add(z); return z
#zb = zone(pcbnew.B_Cu, 1, "GND_PLANE_BCU")
#zf = zone(pcbnew.F_Cu, 0, "GND_POUR_FCU")
b.Save(PCB)
print("netclasses + zones written")

import sys; sys.exit(0)
dsn = os.path.join(ROOT, ".scratch", "route.dsn")
os.makedirs(os.path.dirname(dsn), exist_ok=True)
b = pcbnew.LoadBoard(PCB)
print("DSN export:", pcbnew.ExportSpecctraDSN(b, dsn), dsn)
