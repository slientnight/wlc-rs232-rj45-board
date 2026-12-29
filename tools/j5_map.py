import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
fp = b.FindFootprintByReference("J5")
for p in sorted(fp.Pads(), key=lambda p: int(p.GetNumber())):
    q = p.GetPosition()
    print(p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(q.x) - 100, 2), round(pcbnew.ToMM(q.y) - 100, 2))
