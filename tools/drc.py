import json, sys
from collections import Counter
d = json.load(open(sys.argv[1]))
v = d.get("violations", [])
print("violations", len(v), dict(Counter((x["type"], x["severity"]) for x in v)))
print("unconnected", len(d.get("unconnected_items", [])), "schematic parity", len(d.get("schematic_parity", [])))
for x in v:
    print(" ", x["type"], x["severity"], "|", x["description"][:70], "|", " / ".join(i["description"][:45] for i in x["items"][:2]))
for x in d.get("schematic_parity", [])[:20]:
    print("  parity", x["type"], x["description"][:80], [i["description"][:40] for i in x["items"][:2]])
