import json, sys, urllib.parse, urllib.request
for q in sys.argv[1:]:
    url = "https://jlcsearch.tscircuit.com/components/list.json?limit=12&search=" + urllib.parse.quote(q)
    d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=30))
    print("==", q)
    for c in d.get("components", [])[:12]:
        print(f"  C{c['lcsc']} | {c['mfr']} | {c['package']} | stock {c['stock']} | basic={c['is_basic']} pref={c['is_preferred']} | {c['description'][:90]}")
