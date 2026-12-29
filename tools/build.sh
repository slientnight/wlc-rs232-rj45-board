#!/usr/bin/env bash
# Build one variant end to end: place, schematic, route, rules, ERC, DRC with schematic
# parity. Usage: build.sh fab|diy
set -euo pipefail
v="$1"; B=/var/tmp/kicad/boards; d="$B/out_$v"; n="wlc_rs232_rj45_$v"
KX=/var/tmp/kicad/kx
mkdir -p "$d"
rm -f "$d/$n.kicad_pcb" "$d/$n.dsn" "$d/$n.ses"
$KX python3 "$B/make_pcb.py" "$v" "$d" 2>&1 | grep -v "schema file" | head -1
python3 "$B/make_sch.py" "$v" "$d"
"$B/route.sh" "$v" | tail -1
[ -f "$d/$n.kicad_pro" ] || echo '{}' > "$d/$n.kicad_pro"
python3 "$B/pro_rules.py" "$d/$n.kicad_pro" >/dev/null
# custom rule: a ground pad needs at least 2 thermal spokes (the board draws a few mA; the
# other copper layer also connects every through-hole ground pad)
printf '(version 1)\n(rule "ground thermal spokes"\n  (constraint min_resolved_spokes 2))\n' > "$d/$n.kicad_dru"
cd "$d"
$KX kicad-cli sch erc --format json -o erc.json "$n.kicad_sch" 2>&1 | grep -v "schema file" | grep -i "found" || true
python3 "$B/erc.py" erc.json
$KX kicad-cli pcb drc --format json --severity-all --schematic-parity --units mm -o drc.json "$n.kicad_pcb" 2>&1 | grep -v "schema file" | grep -i "found" || true
python3 "$B/drc.py" drc.json
