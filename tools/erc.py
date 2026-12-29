import json, sys
from collections import Counter
d = json.load(open(sys.argv[1]))
v = [x for s in d.get("sheets", []) for x in s.get("violations", [])]
print("erc", len(v), dict(Counter((x["type"], x["severity"]) for x in v)))
for x in v[:20]:
    print("  erc", x["type"], x["severity"], "|", x["description"][:70], "|", " / ".join(i["description"][:40] for i in x["items"][:2]))
