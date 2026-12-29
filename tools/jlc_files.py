"""Write JLCPCB BOM.csv and CPL.csv from the board (run with the KiCad Python).
BOM columns: Comment, Designator, Footprint, LCSC Part #   (designators listed one by one)
CPL columns: Designator, Mid X, Mid Y, Layer, Rotation     (mm; DNP and no-BOM parts left out)
Stops with an error if a part that gets placed has no LCSC number (fab variant)."""
import csv, os, sys
import pcbnew

pcb, outdir, variant = sys.argv[1], sys.argv[2], sys.argv[3]
b = pcbnew.LoadBoard(pcb)
rows, cpl, missing = {}, [], []
origin = b.GetDesignSettings().GetAuxOrigin()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
ox, oy = pcbnew.FromMM(100.0), pcbnew.FromMM(100.0 + D.BOARD_H[variant])   # board bottom-left = 0,0, Y up
for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    ref = fp.GetReference()
    if ref.startswith("H") or fp.IsDNP() or fp.IsExcludedFromBOM():
        continue
    lcsc = fp.GetField("LCSC").GetText() if fp.HasField("LCSC") else ""
    if not lcsc:
        missing.append(ref)
    fpname = fp.GetFPID().GetLibItemName().wx_str()
    mpn = fp.GetField("MPN").GetText() if fp.HasField("MPN") else ""
    key = (fp.GetValue(), fpname, lcsc, mpn)
    rows.setdefault(key, []).append(ref)
    # part centre: courtyard centre (the footprint origin of the jacks and sockets is pin 1)
    cy_ = fp.GetCourtyard(pcbnew.F_Cu)
    pos = cy_.BBox().GetCenter() if cy_.OutlineCount() else fp.GetPosition()
    cpl.append([ref, f"{pcbnew.ToMM(pos.x - ox):.3f}mm", f"{pcbnew.ToMM(oy - pos.y):.3f}mm",
                "Bottom" if fp.IsFlipped() else "Top", f"{fp.GetOrientationDegrees() % 360:.1f}"])

if variant == "fab" and missing:
    sys.exit("ERROR: no LCSC part number for " + ", ".join(missing))
with open(os.path.join(outdir, "BOM.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (val, fpn, lcsc, mpn), refs in rows.items():
        w.writerow([val, ",".join(refs), fpn, lcsc])
with open(os.path.join(outdir, "parts_list_full.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Qty", "Value", "Designators", "Part (manufacturer part number)", "LCSC", "Footprint"])
    for (val, fpn, lcsc, mpn), refs in rows.items():
        w.writerow([len(refs), val, ",".join(refs), mpn, lcsc, fpn])
with open(os.path.join(outdir, "CPL.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    w.writerows(cpl)
print("BOM lines", len(rows), "CPL parts", len(cpl), "missing LCSC", missing)
