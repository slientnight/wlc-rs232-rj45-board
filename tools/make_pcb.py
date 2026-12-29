"""Build the board for one variant: place parts, assign nets, outline, labels, rules.
Run with the KiCad Python:  kx python3 make_pcb.py fab|diy OUTDIR
Writes OUTDIR/wlc_rs232_rj45_<variant>.kicad_pcb (unrouted) and .dsn for Freerouting."""
import os, sys, uuid, json
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

variant, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
P = D.PARTS[variant]
name = f"wlc_rs232_rj45_{variant}"
OX, OY = 100.0, 100.0          # board origin on the page
MM = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


board = pcbnew.BOARD()
nets = {}


def net(n):
    if n not in nets:
        ni = pcbnew.NETINFO_ITEM(board, n)
        board.Add(ni)
        nets[n] = ni
    return nets[n]


for n in D.N.values():
    net(n)

UUIDS = {}   # ref -> symbol uuid (shared with the schematic generator)
uuid_file = os.path.join(outdir, "symbol_uuids.json")
if os.path.exists(uuid_file):
    UUIDS = json.load(open(uuid_file))


def sym_uuid(ref):
    if ref not in UUIDS:
        UUIDS[ref] = str(uuid.uuid4())
    return UUIDS[ref]


def add_fp(ref, part, x, y, rot=0.0, pins=None, by="origin", value=None):
    fp = pcbnew.FootprintLoad(D.FP + part["lib"] + ".pretty", part["fp"])
    fp.SetReference(ref)
    fp.SetValue(value or part["value"])
    fp.SetFPIDAsString(f'{part["lib"]}:{part["fp"]}')
    board.Add(fp)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(V(x, y))
    if by == "center":
        bb = fp.GetBoundingBox(False)
        c = bb.GetCenter()
        fp.Move(pcbnew.VECTOR2I(MM(OX + x) - c.x, MM(OY + y) - c.y))
    # references go on the fab layer: the assembler does not need them on the silkscreen,
    # and the board labels say what each connector is for
    if variant == "fab" or ref.startswith("H"):
        fp.Reference().SetLayer(pcbnew.F_Fab)
    else:
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.9), MM(0.9)))   # DIY: refs help hand assembly
    fp.SetPath(pcbnew.KIID_PATH("/" + sym_uuid(ref)))
    fp.SetSheetname("Root")
    fp.SetSheetfile(f"{name}.kicad_sch")
    if variant == "diy" and ref.startswith("C"):
        bb = fp.GetBoundingBox(False, False)
        fp.Reference().SetPosition(pcbnew.VECTOR2I(bb.GetCenter().x, bb.GetBottom() + MM(0.9)))
        fp.Reference().SetTextAngleDegrees(0)
    if variant == "diy" and ref in ("J1", "J2"):
        fp.Reference().SetLayer(pcbnew.F_Fab)
    if part.get("lcsc"):
        fp.SetField("LCSC", part["lcsc"])
        f = fp.GetField("LCSC")
        if f:
            f.SetVisible(False); f.SetLayer(pcbnew.F_Fab)
    if part.get("mfr"):
        fp.SetField("MPN", part["mfr"])
        fp.GetField("MPN").SetVisible(False); fp.GetField("MPN").SetLayer(pcbnew.F_Fab)
    if ref in D.DESC:
        fp.SetField("Description", D.DESC[ref])
        fp.GetField("Description").SetVisible(False)
    ncn = D.NC_PIN_NAMES["RJ"] if ref in ("J3", "J4") else D.NC_PIN_NAMES.get(ref, {})
    for p in fp.Pads():
        num = p.GetNumber()
        if pins and num in pins:
            p.SetNet(net(pins[num]))
        elif num in ncn:
            p.SetNet(net(f"unconnected-({ref}-{ncn[num]}-Pad{num})"))
    return fp


# --- placement -------------------------------------------------------------------
# RJ45 mouths at the top board edge (y = 0): footprint body front is 8.0 mm ahead of pin 1.
rj_y = 8.0
add_fp("J3", P["RJ"], 6.8, rj_y, 0, D.RJ_PINS_1)          # CONSOLE 1
add_fp("J4", P["RJ"], 27.0, rj_y, 0, D.RJ_PINS_2)         # CONSOLE 2

if variant == "fab":
    add_fp("J1", P["J"], 10.0, 31.0, 0, D.J1_PINS)          # to ESP32 Expanded IO
    add_fp("J2", P["J"], 32.0, 31.0, 0, D.J2_PINS)          # to ESP32 I2C (3V3, GND)
    add_fp("U1", P["U1"], 21.0, 22.0, 0, D.U1_PINS, by="center")
    cap_xy = {"C1": (15.6, 19.0, 90), "C2": (15.6, 23.0, 90), "C3": (12.6, 19.0, 90),
              "C4": (12.6, 23.0, 90), "C5": (26.4, 19.0, 90)}
else:
    # 53048 THT: pins in a row, body toward +y (mating face at the bottom edge)
    add_fp("J1", P["J"], 4.2, 38.0, 0, D.J1_PINS)
    add_fp("J2", P["J"], 34.05, 38.0, 0, D.J2_PINS)
    add_fp("U1", P["U1"], 21.0, 23.5, 90, D.U1_PINS, by="center")
    cap_xy = {"C1": (13.0, 31.8, 90), "C2": (16.5, 31.8, 90), "C3": (20.0, 31.8, 90),
              "C4": (23.5, 31.8, 90), "C5": (27.0, 31.8, 90)}
for ref, (a, b, _) in D.CAPS.items():
    x, y, r = cap_xy[ref]
    add_fp(ref, P["C"], x, y, r, {"1": a, "2": b}, by="center")

j5 = add_fp("J5", D.J5_PART, *D.J5_XY[variant], 90, D.J5_PINS, by="center")
j5.SetDNP(True); j5.SetExcludedFromBOM(True); j5.SetExcludedFromPosFiles(True)
j5.Reference().SetLayer(pcbnew.F_Fab)

for i, (x, y) in enumerate(D.HOLE_XY[variant]):
    add_fp(f"H{i + 1}", dict(lib="MountingHole", fp="MountingHole_2.7mm_M2.5", value="M2.5"), x, y)

# --- outline (rounded rectangle) ---------------------------------------------------
r = 1.5
W, H = D.BOARD_W, D.BOARD_H[variant]


def seg(x0, y0, x1, y1):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    board.Add(s)


def arc(cx, cy, sx, sy, ex, ey):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    import math
    mx = cx + r * math.cos(math.atan2((sy + ey) / 2 - cy, (sx + ex) / 2 - cx))
    my = cy + r * math.sin(math.atan2((sy + ey) / 2 - cy, (sx + ex) / 2 - cx))
    s.SetArcGeometry(V(sx, sy), V(mx, my), V(ex, ey)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    board.Add(s)


seg(r, 0, W - r, 0); seg(W, r, W, H - r); seg(W - r, H, r, H); seg(0, H - r, 0, r)
arc(W - r, r, W - r, 0, W, r); arc(W - r, H - r, W, H - r, W - r, H)
arc(r, H - r, r, H, 0, H - r); arc(r, r, 0, r, r, 0)

# --- labels -------------------------------------------------------------------------
def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, bold=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * (0.2 if bold else 0.15)))
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


# back: port names and the notes, in the clear band behind the jack pins
text("CONSOLE 1", 10.3, 11.4, 1.2, pcbnew.B_SilkS, True)
text("CONSOLE 2", 30.7, 11.4, 1.2, pcbnew.B_SilkS, True)
text("RJ45: 3 IN  6 OUT  4,5 GND - STRAIGHT CABLE", W / 2, 13.2, 0.8, pcbnew.B_SilkS)
text("TO SWITCH CONSOLE. NOT FOR ETHERNET OR POE", W / 2, 14.7, 0.8, pcbnew.B_SilkS)
text("WLAN COMMANDER RS232 CONSOLE V1" + (" DIY" if variant == "diy" else ""), W / 2, 16.3, 1.0, pcbnew.B_SilkS, True)
text("2X RJ45 CONSOLE PORTS FOR ESP32-S3 ES3C28P", W / 2, 17.9, 0.8, pcbnew.B_SilkS)
# wire pads legend (J5), on the back
lg_y = 20.6 if variant == "fab" else 22.6
text("WIRE PADS J5 (SQUARE = 1): 1 3V3  2 GND", W / 2, lg_y, 0.8, pcbnew.B_SilkS)
text("3 IO2  4 IO3  5 IO14  6 IO21", W / 2, lg_y + 1.4, 0.8, pcbnew.B_SilkS)
# front: big port numbers (on the jack bodies) and the cable sockets
text("1", 10.3, 4.0, 2.0, pcbnew.F_SilkS, True)
text("2", 30.7, 4.0, 2.0, pcbnew.F_SilkS, True)
if variant == "fab":
    text("TO ESP EXPANDED IO", 10.0, 25.0, 0.8)
    text("IO2 IO3 IO14 IO21", 10.0, 26.2, 0.8)
    text("TO ESP I2C (POWER)", 32.0, 25.0, 0.8)
    text("3V3 GND -- --", 32.0, 26.2, 0.8)
    text("CABLES: 1.25MM 4P, PIN 1 TO PIN 1", W / 2, 24.6, 0.8, pcbnew.B_SilkS)
else:
    text("ESP IO", 6.1, 34.2, 0.8)
    text("2 3 14 21", 6.1, 35.4, 0.8)
    text("ESP PWR", 35.9, 34.2, 0.8)
    text("3V3 GND", 35.9, 35.4, 0.8)
    text("CABLES: 1.25MM 4P, PIN 1 TO PIN 1", W / 2, 29.0, 0.8, pcbnew.B_SilkS)

# --- rules (JLCPCB 2-layer standard, with margin) ---------------------------------
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = MM(0.15)
ds.m_MinClearance = MM(0.15)
ds.m_ViasMinSize = MM(0.6)
ds.m_MinThroughDrill = MM(0.3)
ds.m_ViasMinAnnularWidth = MM(0.15)
ds.m_CopperEdgeClearance = MM(0.3)
ds.m_HoleToHoleMin = MM(0.5)
ds.m_HoleClearance = MM(0.25)
ds.m_SilkClearance = MM(0.0)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(MM(0.2)); nc.SetTrackWidth(MM(0.25)); nc.SetViaDiameter(MM(0.6)); nc.SetViaDrill(MM(0.3))
pwr = pcbnew.NETCLASS("Power")
pwr.SetClearance(MM(0.2)); pwr.SetTrackWidth(MM(0.4)); pwr.SetViaDiameter(MM(0.7)); pwr.SetViaDrill(MM(0.35))
ds.m_NetSettings.SetNetclass("Power", pwr)
for n in (D.N["V"], D.N["G"]):
    ds.m_NetSettings.SetNetclassPatternAssignment(n, "Power")
ds.SetCopperLayerCount(2)

for (x0, y0, x1, y1) in ((0, 0, W, 0.6), (0, H - 0.6, W, H), (0, 0, 0.6, H), (W - 0.6, 0, W, H)):
    ka = pcbnew.ZONE(board)
    ka.SetIsRuleArea(True); ka.SetDoNotAllowTracks(True); ka.SetDoNotAllowVias(True)
    ka.SetDoNotAllowPads(False); ka.SetDoNotAllowFootprints(False); ka.SetDoNotAllowZoneFills(False)
    ka.SetLayerSet(pcbnew.LSET.AllCuMask())
    o = ka.Outline(); o.NewOutline()
    for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(MM(OX + px), MM(OY + py))
    board.Add(ka)

board.BuildConnectivity()
pcb_path = os.path.join(outdir, f"{name}.kicad_pcb")
pcbnew.SaveBoard(pcb_path, board)
json.dump(UUIDS, open(uuid_file, "w"), indent=1)
ok = pcbnew.ExportSpecctraDSN(board, os.path.join(outdir, f"{name}.dsn"))
print("saved", pcb_path, "dsn", ok)
for fp in board.GetFootprints():
    bb = fp.GetCourtyard(pcbnew.F_Cu).BBox() if fp.GetCourtyard(pcbnew.F_Cu).OutlineCount() else fp.GetBoundingBox(False)
    print(f"  {fp.GetReference():3} {pcbnew.ToMM(bb.GetLeft()) - OX:6.2f}..{pcbnew.ToMM(bb.GetRight()) - OX:6.2f}  y {pcbnew.ToMM(bb.GetTop()) - OY:6.2f}..{pcbnew.ToMM(bb.GetBottom()) - OY:6.2f}")
