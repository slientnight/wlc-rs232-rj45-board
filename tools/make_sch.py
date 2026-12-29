"""Write the schematic (.kicad_sch) for one variant from design.py.
Every pin gets a net label at its end, so the drawing is wire-free but fully connected.
Symbol UUIDs are shared with the board (symbol_uuids.json) so DRC parity can match them.
Usage: python3 make_sch.py fab|diy OUTDIR"""
import json, os, sys, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

variant, outdir = sys.argv[1], sys.argv[2]
name = f"wlc_rs232_rj45_{variant}"
P = D.PARTS[variant]
UU = json.load(open(os.path.join(outdir, "symbol_uuids.json")))
ROOT = str(uuid.uuid5(uuid.NAMESPACE_URL, name + "-root"))


def U():
    return str(uuid.uuid4())


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


FONT = "(effects (font (size 1.27 1.27)))"
FONT_H = "(effects (font (size 1.27 1.27)) (hide yes))"


# ---------- symbol library (custom, drawn here) ----------
def pin(num, nm, x, y, ang, typ="passive", length=2.54):
    return (f'(pin {typ} line (at {x} {y} {ang}) (length {length}) '
            f'(name {q(nm)} {FONT}) (number {q(num)} {FONT}))')


def symdef(libname, ref, w, h, pins, extra=""):
    """pins: list of (num, name, side, slot) side in L R T B; slot index along side"""
    body = f'(rectangle (start {-w / 2} {h / 2}) (end {w / 2} {-h / 2}) (stroke (width 0.254) (type default)) (fill (type background)))'
    ps, ends = [], {}
    for num, nm, side, slot in pins:
        if side == "L":
            x, y, a = -w / 2 - 2.54, h / 2 - 2.54 * (slot + 1), 0
        elif side == "R":
            x, y, a = w / 2 + 2.54, h / 2 - 2.54 * (slot + 1), 180
        elif side == "T":
            x, y, a = (0 if slot < 0 else -w / 2 + 2.54 * (slot + 1)), h / 2 + 2.54, 270
        else:
            x, y, a = (0 if slot < 0 else -w / 2 + 2.54 * (slot + 1)), -h / 2 - 2.54, 90
        ps.append(pin(num, nm, x, y, a))
        ends[num] = (x, y)
    s = (f'(symbol {q("wlc:" + libname)} (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
         f'  (property "Reference" {q(ref)} (at 0 {h / 2 + 4} 0) {FONT})\n'
         f'  (property "Value" {q(libname)} (at 0 {-h / 2 - 4} 0) {FONT})\n'
         f'  (property "Footprint" "" (at 0 0 0) {FONT_H})\n'
         f'  (property "Datasheet" "" (at 0 0 0) {FONT_H})\n'
         f'  (property "Description" "" (at 0 0 0) {FONT_H})\n'
         f'  (symbol {q(libname + "_0_1")} {body} {extra})\n'
         f'  (symbol {q(libname + "_1_1")} {" ".join(ps)})\n)')
    return s, ends


SYMS = {}
SYMS["XCVR"] = symdef("SP3232E", "U", 20.32, 25.4, [
    ("1", "C1+", "L", 0), ("3", "C1-", "L", 1), ("4", "C2+", "L", 2), ("5", "C2-", "L", 3),
    ("11", "T1IN", "L", 5), ("12", "R1OUT", "L", 6), ("10", "T2IN", "L", 7), ("9", "R2OUT", "L", 8),
    ("2", "V+", "R", 0), ("6", "V-", "R", 1), ("14", "T1OUT", "R", 5), ("13", "R1IN", "R", 6),
    ("7", "T2OUT", "R", 7), ("8", "R2IN", "R", 8),
    ("16", "VCC", "T", 3), ("15", "GND", "B", 3)])
SYMS["RJ45"] = symdef("RJ45_Console", "J", 10.16, 25.4,
                      [(str(i), D.RJ_PIN_NAMES[str(i)], "L", i - 1) for i in range(1, 9)] + [("SH", "SHIELD", "B", 1)])
SYMS["CONN4"] = symdef("Conn_01x04", "J", 10.16, 12.7, [(str(i), f"Pin_{i}", "L", i - 1) for i in range(1, 5)])
SYMS["CONN6"] = symdef("Conn_02x03", "J", 10.16, 17.78, [(str(i), D.J5_PIN_NAMES[str(i)], "L", i - 1) for i in range(1, 7)])
SYMS["C"] = symdef("C", "C", 2.54, 5.08, [("1", "~", "T", -1), ("2", "~", "B", -1)],
                   extra='(polyline (pts (xy -1.27 0.5) (xy 1.27 0.5)) (stroke (width 0.3) (type default)) (fill (type none)))')
SYMS["HOLE"] = (f'(symbol "wlc:MountingHole" (pin_names (offset 1.016)) (exclude_from_sim yes) (in_bom no) (on_board yes)\n'
                f'  (property "Reference" "H" (at 0 3.5 0) {FONT})\n  (property "Value" "MountingHole" (at 0 -3.5 0) {FONT})\n'
                f'  (property "Footprint" "" (at 0 0 0) {FONT_H})\n  (property "Datasheet" "" (at 0 0 0) {FONT_H})\n'
                f'  (property "Description" "" (at 0 0 0) {FONT_H})\n'
                f'  (symbol "MountingHole_0_1" (circle (center 0 0) (radius 1.778) (stroke (width 0.254) (type default)) (fill (type none))))\n)', {})

out = []
labels = []
noconn = []


def place(ref, symkey, x, y, part, pinnets, value=None, desc="", in_bom=True, dnp=False):
    sdef, ends = SYMS[symkey]
    x, y = round(round(x / 2.54) * 2.54, 2), round(round(y / 2.54) * 2.54, 2)
    lib = "wlc:" + {"XCVR": "SP3232E", "RJ45": "RJ45_Console", "CONN4": "Conn_01x04", "CONN6": "Conn_02x03", "C": "C", "HOLE": "MountingHole"}[symkey]
    props = [("Reference", ref, x, y - 16), ("Value", part["value"], x, y + 16),
             ("Footprint", f'{part["lib"]}:{part["fp"]}', x, y, True), ("Datasheet", "", x, y, True),
             ("Description", desc, x, y + 19)]
    if part.get("lcsc"):
        props.append(("LCSC", part["lcsc"], x, y, True))
    if part.get("mfr"):
        props.append(("MPN", part["mfr"], x, y, True))
    pr = []
    for p_ in props:
        hide = len(p_) > 4 and p_[4]
        pr.append(f'  (property {q(p_[0])} {q(p_[1])} (at {p_[2]} {p_[3]} 0) {FONT_H if hide else FONT})')
    pins_s = " ".join(f'(pin {q(n)} (uuid {q(U())}))' for n in ends)
    out.append(f'(symbol (lib_id {q(lib)}) (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom {"yes" if in_bom else "no"}) (on_board yes) (dnp {"yes" if dnp else "no"})\n'
               f'  (uuid {q(UU[ref])})\n' + "\n".join(pr) + f'\n  {pins_s}\n'
               f'  (instances (project {q(name)} (path {q("/" + ROOT)} (reference {q(ref)}) (unit 1))))\n)')
    for num, (px, py) in ends.items():
        ax, ay = round(x + px, 2), round(y - py, 2)
        n = pinnets.get(num)
        if n:
            labels.append((n, ax, ay))
        else:
            noconn.append((ax, ay))


place("U1", "XCVR", 100, 90, P["U1"], D.U1_PINS, desc=D.DESC["U1"])
place("J3", "RJ45", 160, 70, P["RJ"], D.RJ_PINS_1, desc=D.DESC["J3"])
place("J4", "RJ45", 160, 120, P["RJ"], D.RJ_PINS_2, desc=D.DESC["J4"])
place("J1", "CONN4", 45, 70, P["J"], D.J1_PINS, desc=D.DESC["J1"])
place("J2", "CONN4", 45, 110, P["J"], D.J2_PINS, desc=D.DESC["J2"])
place("J5", "CONN6", 45, 145, D.J5_PART, D.J5_PINS, desc=D.DESC["J5"], in_bom=False, dnp=True)
for i, (ref, (a, b, why)) in enumerate(D.CAPS.items()):
    place(ref, "C", 70 + 15 * i, 140, P["C"], {"1": a, "2": b}, desc=D.DESC[ref])
for i in range(2):
    place(f"H{i + 1}", "HOLE", 140 + 12 * i, 150, dict(lib="MountingHole", fp="MountingHole_2.7mm_M2.5", value="M2.5"), {}, in_bom=False)

lab_s = "\n".join(f'(global_label {q(n)} (shape passive) (at {x} {y} 0) (fields_autoplaced yes) {FONT} (uuid {q(U())}) '
                  f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x} {y} 0) {FONT_H}))' for n, x, y in labels)
nc_s = "\n".join(f'(no_connect (at {x} {y}) (uuid {q(U())}))' for x, y in noconn)
notes = [
    "WLC RS232 RJ45 console board, " + ("JLCPCB assembled (SMD)" if variant == "fab" else "hand-solder (through-hole)") + " version",
    "RJ45 uses the switch console pinout: pin 3 = data in, pin 6 = data out, pins 4 and 5 = ground.",
    "Use a straight patch cable to a Cisco-style RJ45 console port. Not for Ethernet or PoE ports.",
    "J1 and J2: 1.25 mm 4-pin cables, pin 1 to pin 1, to the ES3C28P Expanded IO and I2C sockets.",
    "Firmware: CONSOLE 1 = ttyS1 (IO14 TX, IO21 RX), CONSOLE 2 = ttyS2 (IO2 TX, IO3 RX).",
    "Charge-pump and bypass capacitors 0.1 uF as in the SP3232E / MAX3232E datasheet for 3.0-3.6 V.",
]
txt = "\n".join(f'(text {q(t)} (exclude_from_sim no) (at 30 {170 + 5 * i} 0) (effects (font (size 1.5 1.5)) (justify left)) (uuid {q(U())}))' for i, t in enumerate(notes))
lib_s = "\n".join(s for s, _ in SYMS.values())
sch = f'''(kicad_sch (version 20250114) (generator "wlc_make_sch") (generator_version "1.0")
(uuid {q(ROOT)})
(paper "A4")
(title_block (title "WLC RS232 RJ45 console board ({variant})") (rev "1") (company "slientnight") (comment 1 "Two RS232 console ports for the WLAN Commander ES3C28P"))
(lib_symbols
{lib_s}
)
{chr(10).join(out)}
{lab_s}
{nc_s}
{txt}
(sheet_instances (path "/" (page "1")))
)
'''
open(os.path.join(outdir, f"{name}.kicad_sch"), "w").write(sch)
print("wrote", name + ".kicad_sch", "labels", len(labels), "no-connects", len(noconn))
