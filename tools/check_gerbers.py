"""Independent check of a Gerber zip with gerbonara (not KiCad): open every layer and drill
file, report the board size from Edge.Cuts, count drills, and render top/bottom SVGs."""
import sys, zipfile, tempfile, os
from gerbonara import LayerStack
zp, outpre = sys.argv[1], sys.argv[2]
tmp = tempfile.mkdtemp()
zipfile.ZipFile(zp).extractall(tmp)
st = LayerStack.open(tmp)
print("layers:", sorted(f"{s} {u}" for (s, u) in st.graphic_layers.keys()))
dl = list(st.drill_layers)
print("drill files:", len(dl), "holes:", sum(len(d.objects) for d in dl))
(x0, y0), (x1, y1) = st.outline.bounding_box(unit=None) if st.outline else ((0, 0), (0, 0))
print(f"outline: {x1 - x0:.2f} x {y1 - y0:.2f} mm")
for side in ("top", "bottom"):
    open(f"{outpre}_{side}.svg", "w").write(str(st.to_pretty_svg(side=side)))
print("rendered", outpre + "_top.svg")
