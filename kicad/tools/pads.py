import pcbnew, sys
b=pcbnew.LoadBoard(sys.argv[1])
for r in sys.argv[2:]:
    f=b.FindFootprintByReference(r)
    print(r, 'at', round(pcbnew.ToMM(f.GetPosition().x),2), round(pcbnew.ToMM(f.GetPosition().y),2), 'rot', f.GetOrientationDegrees())
    print('   ', ' '.join(f"{p.GetNumber()}:{pcbnew.ToMM(p.GetPosition().x):.2f},{pcbnew.ToMM(p.GetPosition().y):.2f}" for p in f.Pads() if p.GetNumber()!=''))
