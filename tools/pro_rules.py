"""Set DRC severities in the project file: library-table warnings do not apply (footprints are
embedded in the board and the build machine has no global library table)."""
import json, sys
p = sys.argv[1]
d = json.load(open(p))
ds = d.setdefault("board", {}).setdefault("design_settings", {})
sev = ds.setdefault("rule_severities", {})
sev["lib_footprint_issues"] = "ignore"
sev["lib_footprint_mismatch"] = "ignore"
d.setdefault("schematic", {}).setdefault("erc_settings", {}).setdefault("rule_severities", {})["lib_symbol_issues"] = "ignore"
d["schematic"]["erc_settings"]["rule_severities"]["footprint_link_issues"] = "ignore"
e = d.setdefault("erc", {}).setdefault("rule_severities", {})
e["lib_symbol_issues"] = "ignore"
e["footprint_link_issues"] = "ignore"
json.dump(d, open(p, "w"), indent=2)
print("rules set in", p)
