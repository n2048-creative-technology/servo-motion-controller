import pcbnew,sys,os
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
b=pcbnew.LoadBoard(R+"/servo-motion-controller.kicad_pcb")
f=b.FindFootprintByReference(sys.argv[1]); f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(float(sys.argv[2])),pcbnew.FromMM(float(sys.argv[3]))))
b.Save(R+"/servo-motion-controller.kicad_pcb"); print("moved")
