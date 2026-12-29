import pcbnew, sys
L = "/var/tmp/kicad/rootfs/usr/share/kicad/footprints/"
for spec in sys.argv[1:]:
    lib, name = spec.split(":")
    fp = pcbnew.FootprintLoad(L + lib + ".pretty", name)
    print("==", spec)
    for p in fp.Pads():
        pos = p.GetPosition(); sz = p.GetSize()
        print(f"  pad {p.GetNumber():>3} at ({pcbnew.ToMM(pos.x):7.2f},{pcbnew.ToMM(pos.y):7.2f}) size {pcbnew.ToMM(sz.x):.2f}x{pcbnew.ToMM(sz.y):.2f} drill {pcbnew.ToMM(p.GetDrillSize().x):.2f} {'SMD' if p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD else 'THT'}")
    bb = fp.GetCourtyard(pcbnew.F_Cu).BBox() if fp.GetCourtyard(pcbnew.F_Cu).OutlineCount() else fp.GetBoundingBox()
    print(f"  courtyard x {pcbnew.ToMM(bb.GetLeft()):.2f}..{pcbnew.ToMM(bb.GetRight()):.2f} y {pcbnew.ToMM(bb.GetTop()):.2f}..{pcbnew.ToMM(bb.GetBottom()):.2f}")
