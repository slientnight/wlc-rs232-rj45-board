#!/usr/bin/env bash
# Autoroute one variant with Freerouting, then import the result, fill zones and save.
set -euo pipefail
v="$1"; d="/var/tmp/kicad/boards/out_$v"; n="wlc_rs232_rj45_$v"
cd "$d"
timeout 600 /var/tmp/kicad/jre/bin/java -Djava.awt.headless=true -jar /var/tmp/kicad/freerouting.jar \
  -de "$n.dsn" -do "$n.ses" -mp 30 --gui.enabled=false > freerouting.log 2>&1 || { tail -20 freerouting.log; exit 1; }
tail -3 freerouting.log
/var/tmp/kicad/kx python3 /var/tmp/kicad/boards/finish_pcb.py "$d/$n.kicad_pcb" "$d/$n.ses" 2>&1 | grep -v "schema file"
