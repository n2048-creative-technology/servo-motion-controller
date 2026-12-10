import pcbnew, sys
FP="/app/extensions/Library/Footprints/footprints"
items=[l.strip() for l in open(sys.argv[1]) if l.strip()]
for it in items:
    lib,name=it.split(':')
    fp=pcbnew.FootprintLoad(f"{FP}/{lib}.pretty",name)
    if fp is None: print(it,"NOT FOUND"); continue
    cy=fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    bb=fp.GetBoundingBox(False)
    pads=[(p.GetNumber(),round(pcbnew.ToMM(p.GetPosition().x),2),round(pcbnew.ToMM(p.GetPosition().y),2),round(pcbnew.ToMM(p.GetSizeX()),2),round(pcbnew.ToMM(p.GetSizeY()),2),round(pcbnew.ToMM(p.GetDrillSizeX()),2)) for p in fp.Pads()]
    print(it,"courtyard x[%.2f,%.2f] y[%.2f,%.2f]"%(pcbnew.ToMM(cy.GetLeft()),pcbnew.ToMM(cy.GetRight()),pcbnew.ToMM(cy.GetTop()),pcbnew.ToMM(cy.GetBottom())),"npads",len(pads))
    if len(pads)<=22 and '-v' in sys.argv: print("   ",pads)
