import pcbnew, sys, glob, os
d=sys.argv[1]
for f in sorted(glob.glob(d+'/*.kicad_mod')):
    name=os.path.basename(f)[:-10]
    fp=pcbnew.FootprintLoad(d,name)
    cy=fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    bb=fp.GetBoundingBox(False)
    print("==",name,"bbox x[%.2f,%.2f] y[%.2f,%.2f]"%(pcbnew.ToMM(bb.GetLeft()),pcbnew.ToMM(bb.GetRight()),pcbnew.ToMM(bb.GetTop()),pcbnew.ToMM(bb.GetBottom())),"cy",cy.GetWidth()>0)
    pads=[(p.GetNumber(),round(pcbnew.ToMM(p.GetPosition().x),2),round(pcbnew.ToMM(p.GetPosition().y),2),round(pcbnew.ToMM(p.GetSizeX()),2),round(pcbnew.ToMM(p.GetSizeY()),2),round(pcbnew.ToMM(p.GetDrillSizeX()),2),p.GetAttribute()) for p in fp.Pads()]
    print("   ",pads[:42])
    print("   models:",[m.m_Filename for m in fp.Models()])
