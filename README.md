# WLC RS232 RJ45 console board

A small two-port RS232 board for the [WLAN Commander](https://github.com/slientnight/wlan-commander-esp32) console on the Hosyond / LCDWiki ES3C28P 2.8" ESP32-S3 touch board. It replaces a DB9 MAX3232 module with two RJ45 console jacks, so a normal straight patch cable goes to a switch console port.

Status: designed and checked in KiCad 10.0.9. Not yet built or tested on hardware.

| Assembled by JLCPCB (`hardware/fab`) | Back side |
|---|---|
| ![fab top](hardware/fab/fabrication/render_top.png) | ![fab bottom](hardware/fab/fabrication/render_bottom.png) |

## What it does

- One dual-channel 3.3 V RS232 transceiver with ±15 kV ESD on the RS232 pins (SP3232EEN on the fab board, MAX3232EEPE+ on the DIY board).
- **CONSOLE 1** = ESP32 ttyS1 (IO14 TX, IO21 RX). **CONSOLE 2** = ttyS2 (IO2 TX, IO3 RX). These match the ES3C28P firmware.
- RJ45 pinout, switch-console style: **pin 3 = data in, pin 6 = data out, pins 4 and 5 = ground**, pins 1, 2, 7 and 8 not connected. Use a straight patch cable to a Cisco-style RJ45 console port.
- **Not for Ethernet or PoE ports.** A standard PoE switch only powers devices that identify as PoE, but a passive PoE injector could damage the transceiver.

## Connecting it to the ES3C28P

| Board connector | ES3C28P socket | Pins |
|---|---|---|
| J1 (1.25 mm 4-pin) | Expanded IO | 1 IO2, 2 IO3, 3 IO14, 4 IO21 |
| J2 (1.25 mm 4-pin) | I2C (used only for power) | 1 3V3, 2 GND, 3 and 4 not connected |
| J5 (2x3 pads, 2.54 mm, optional) | either, by wire | 1 3V3, 2 GND, 3 IO2, 4 IO3, 5 IO14, 6 IO21 |

The ES3C28P's Expanded IO socket has no power pins, so J2 borrows 3.3 V and ground from the I2C socket.

Cables: two **1.25 mm 4-pin double-ended cables wired pin 1 to pin 1** ("same direction", Molex PicoBlade / MX1.25 compatible, no latch). Reversed cables are common and would cross 3.3 V and the data lines, so check one with a meter first.

J5 is for people who would rather solder wires or a pin header than use cables. Seen from the front with the jacks at the top: bottom row (board edge) 3V3 (square pad), IO2, IO14; top row GND, IO3, IO21. JLCPCB leaves J5 empty.

## Two versions

| | `hardware/fab` | `hardware/diy` |
|---|---|---|
| Built by | JLCPCB, assembled | You, hand-soldered |
| Size | 42 x 34 mm | 42 x 43 mm |
| Transceiver | SP3232EEN-L/TR, SOIC-16 (LCSC C9378) | MAX3232EEPE+, DIP-16 in a socket |
| Capacitors | 5 x 100 nF 0603 X7R (C14663) | 5 x 100 nF ceramic, 2.5 mm leads |
| Cable sockets | Molex 53261-0471 SMD (C696092) | Molex 53048-0410 through-hole (C588275) |
| RJ45 jacks | 2 x Amphenol RJHSE-5080, no LEDs (C599441) | same |
| Mounting | 2 x M2.5 holes | 2 x M2.5 holes |

Each version's `fabrication/` folder has the Gerber zip (RS-274X plus Excellon drill), a parts list, the schematic PDF, renders, and the DRC/ERC reports. The fab version also has `BOM.csv` and `CPL.csv` in JLCPCB's format.

## Ordering from JLCPCB (fab version)

1. On the [JLCPCB quote page](https://jlcpcb.com/quote), upload `hardware/fab/fabrication/wlc_rs232_rj45_fab_gerbers.zip` as is.
2. 2 layers, 1.6 mm, quantity 5, any color (black looks good with the white labels), HASL lead-free or ENIG.
3. Turn on PCB Assembly (top side), then upload `BOM.csv` and `CPL.csv`.
4. Check the four parts match the LCSC numbers above. To save the hand-solder fee, deselect J3 and J4 and solder the jacks yourself.
5. Check the placement preview: the chip's pin-1 dot to the marked corner, the jacks on their holes, the socket openings toward the board edge. Rotate any part that is off by 90 degree steps.

The DIY version is ordered as a bare board: upload only its Gerber zip.

## Checks

Both versions, as committed:

- ERC: 0 violations.
- DRC: 0 errors, 0 unconnected nets, 0 schematic parity issues. 4 cosmetic warnings where the RJ45 outline meets the board edge.
- An independent Gerber reader (gerbonara) opens all 9 layers and the drill files: 42 x 34 mm with 43 holes (fab), 42 x 43 mm with 67 holes (diy).
- Rules used: 0.25 mm signal and 0.4 mm power tracks, 0.2 mm clearance, 0.6/0.3 mm vias, 0.3 mm copper to board edge, all inside JLCPCB's standard 2-layer limits.

Known assumptions to confirm before a big order:

- The RJHSE-5080 (unshielded) sits on KiCad's RJHSE-5380 footprint. Other projects use the two on the same footprint; check against the Amphenol drawing.
- The ES3C28P sockets are taken to be PicoBlade / MX1.25 (no latch), confirmed by eye on one board.
- JLCPCB part rotations are not yet confirmed in their preview.

## Rebuilding

`tools/` holds the scripts that generated everything: `design.py` (circuit and parts), `make_pcb.py` (placement, nets, labels, rules), `make_sch.py` (schematic), `route.sh` (Freerouting autorouter), `build.sh` (place, route, ERC, DRC with parity), `outputs.sh` (Gerbers, drill, BOM, CPL, PDF, renders, with a gate that stops on any error) and `check_gerbers.py` (independent Gerber check).

They were run with KiCad 10.0.9 unpacked from the `kicad/kicad:10.0.9-amd64-full` image without root (`tools/pull_image.py` and the `tools/kx` launcher), Freerouting 2.6.0 on Java 25, and gerbonara 1.6.3. The paths inside the scripts point at `/var/tmp/kicad`; change them for another machine. The KiCad files in `hardware/` also open normally in a regular KiCad 10 install.

```
tools/build.sh fab && tools/outputs.sh fab
tools/build.sh diy && tools/outputs.sh diy
```
