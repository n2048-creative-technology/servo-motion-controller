"""Insert GND zones (B.Cu solid plane + F.Cu pour) + silkscreen credit directly into the .kicad_pcb text
(pcbnew's Python zone save segfaults on this KiCad build)."""
import re, uuid, os, importlib.util
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
spec=importlib.util.spec_from_file_location("design",R+"/tools/design.py"); D=importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
P=R+"/servo-motion-controller.kicad_pcb"; t=open(P).read()
t=re.sub(r'\n\t\(zone\n.*?\n\t\)(?=\n\t\(embedded_fonts|\n\)|\n\t\(zone)','',t,flags=re.S)
W,H=D.BOARD_W,D.BOARD_H
def zone(layer,name,prio,conn=""):
    return f'''
\t(zone
\t\t(net "GND")
\t\t(layer "{layer}")
\t\t(name "{name}")
\t\t(uuid "{uuid.uuid4()}")
\t\t(hatch edge 0.5)
\t\t(priority {prio})
\t\t(connect_pads {conn}
\t\t\t(clearance 0.3)
\t\t)
\t\t(min_thickness 0.25)
\t\t(fill yes
\t\t\t(thermal_gap 0.3)
\t\t\t(thermal_bridge_width 0.6)
\t\t\t(island_removal_mode 0)
\t\t)
\t\t(polygon
\t\t\t(pts
\t\t\t\t(xy 0.3 0.3) (xy {W-0.3} 0.3) (xy {W-0.3} {H-0.3}) (xy 0.3 {H-0.3})
\t\t\t)
\t\t)
\t)'''
i=t.rindex("\n\t(embedded_fonts")+1
t=t[:i]+zone("B.Cu","GND_PLANE_BCU",2)+zone("F.Cu","GND_POUR_FCU",1,"yes")+"\n"+t[i:]
open(P,'w').write(t); print("zones inserted")
