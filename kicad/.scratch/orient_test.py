import pcbnew, os
P="/home/mauricio/projects/servo-motion-controller/kicad"
FP="/app/extensions/Library/Footprints/footprints"
MM=pcbnew.FromMM
V=lambda x,y: pcbnew.VECTOR2I(MM(x),MM(y))
b=pcbnew.CreateEmptyBoard()
def load(path,name,ref,x,y,rot=0):
    fp=pcbnew.FootprintLoad(path,name); fp.SetReference(ref); fp.SetPosition(V(x,y)); fp.SetOrientationDegrees(rot)
    for m in fp.Models():
        f=m.m_Filename
        if f.startswith('lib/'): m.m_Filename="${KIPRJMOD}/"+f.replace('.wrl','.step')
    b.Add(fp)
L=P+"/lib/jlc_parts.pretty"
load(L,"CONN-TH_P5.08_KF128-5.08-2P","J1",15,15)
load(L,"CONN-TH_3P-P5.08_KF128-5.08-3P","J5",40,15)
load(L,"HDR-TH_3P-P2.54-H-M-W10.4","J3",65,15)
load(FP+"/RF_Module.pretty","ESP32-C3-WROOM-02U","U1",20,45)
load(FP+"/Connector_USB.pretty","USB_C_Receptacle_HRO_TYPE-C-31-M-12","J7",50,45)
load(L,"IND-SMD_L10.2-W10.2_7447798720","L1",70,45)
r=pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(pcbnew.Edge_Cuts); r.SetStart(V(0,0)); r.SetEnd(V(85,62)); b.Add(r)
b.Save(P+"/.scratch/orient.kicad_pcb")
