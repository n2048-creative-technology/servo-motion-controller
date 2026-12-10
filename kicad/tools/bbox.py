import pcbnew, os, sys
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
b=pcbnew.LoadBoard(R+"/servo-motion-controller.kicad_pcb")
T=pcbnew.ToMM; rects=[]
for f in b.GetFootprints():
    bb=f.GetBoundingBox(False)
    rects.append((f.GetReference(),T(bb.GetLeft()),T(bb.GetTop()),T(bb.GetRight()),T(bb.GetBottom())))
# occupancy grid 2mm
import json
json.dump(rects,open(R+"/.scratch/rects.json","w"))
