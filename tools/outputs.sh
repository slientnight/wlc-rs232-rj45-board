#!/usr/bin/env bash
# Fabrication outputs for one variant (run after build.sh passes).
# fab: Gerbers + Excellon drill zip, BOM.csv, CPL.csv (JLCPCB assembly), schematic PDF, renders
# diy: Gerbers + drill zip (bare board), parts list, schematic PDF, renders
set -euo pipefail
v="$1"; B=/var/tmp/kicad/boards; d="$B/out_$v"; n="wlc_rs232_rj45_$v"; KX=/var/tmp/kicad/kx
o="$d/fabrication"; rm -rf "$o"; mkdir -p "$o/gerbers"
cd "$d"
# gate: no DRC errors, no unconnected items, no parity issues, no ERC errors
python3 - <<EOF
import json, sys
d = json.load(open("drc.json")); e = json.load(open("erc.json"))
errs = [x for x in d["violations"] if x["severity"] == "error"]
erc = [x for s in e.get("sheets", []) for x in s.get("violations", []) if x["severity"] == "error"]
bad = len(errs) + len(d.get("unconnected_items", [])) + len(d.get("schematic_parity", [])) + len(erc)
print("gate: drc errors", len(errs), "unconnected", len(d.get("unconnected_items", [])), "parity", len(d.get("schematic_parity", [])), "erc errors", len(erc))
sys.exit(1 if bad else 0)
EOF
q() { grep -v "schema file" | grep -v "^Plotted\|^Created" || true; }
$KX kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask --no-x2 -o "$o/gerbers/" "$n.kicad_pcb" 2>&1 | q
$KX kicad-cli pcb export drill --format excellon --excellon-units mm --excellon-separate-th \
  --generate-map --map-format gerberx2 -o "$o/gerbers/" "$n.kicad_pcb" 2>&1 | q
(cd "$o/gerbers" && python3 -c "
import zipfile, os
z = zipfile.ZipFile('../${n}_gerbers.zip', 'w', zipfile.ZIP_DEFLATED)
[z.write(f) for f in sorted(os.listdir('.'))]
z.close()")
$KX python3 "$B/jlc_files.py" "$n.kicad_pcb" "$o" "$v" 2>&1 | q
if [ "$v" = "diy" ]; then rm -f "$o/BOM.csv" "$o/CPL.csv"; mv "$o/parts_list_full.csv" "$o/parts_list.csv"; else mv "$o/parts_list_full.csv" "$o/parts_list.csv"; fi
python3 - "$o/parts_list.csv" "$v" <<'PEOF'
import csv, sys
p, v = sys.argv[1], sys.argv[2]
extra = [[2, "1.25 mm 4-pin cable, double-ended, pin 1 to pin 1 (same direction)", "-", "Molex PicoBlade / MX1.25 compatible, about 10 cm", "", "not on the board"],
         [2, "M2.5 x 5 screw", "-", "into the case heat-set inserts", "", "not on the board"]]
if v == "diy":
    extra.insert(0, [1, "16-pin DIP socket, 0.3 in", "U1 socket", "any 16-pin 7.62 mm DIP IC socket", "", "DIP-16_W7.62mm_Socket"])
with open(p, "a", newline="") as f:
    csv.writer(f).writerows(extra)
PEOF
$KX kicad-cli sch export pdf -o "$o/${n}_schematic.pdf" "$n.kicad_sch" 2>&1 | q
for side in top bottom; do
  $KX kicad-cli pcb render --side $side --width 1400 --height 1200 --quality basic -o "$o/render_$side.png" "$n.kicad_pcb" 2>&1 | q
done
cp "$n.kicad_pcb" "$n.kicad_sch" "$n.kicad_pro" drc.json erc.json "$o/"
ls -la "$o" "$o/gerbers" | sed 's/^/  /'
