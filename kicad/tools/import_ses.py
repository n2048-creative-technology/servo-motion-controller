import pcbnew, os
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
b=pcbnew.LoadBoard(R+"/servo-motion-controller.kicad_pcb")
print("import",pcbnew.ImportSpecctraSES(b,R+"/.scratch/route.ses"))
b.Save(R+"/servo-motion-controller.kicad_pcb")
