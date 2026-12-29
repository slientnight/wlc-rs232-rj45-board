"""Import the Freerouting session, add GND pours on both layers, fill and save."""
import sys, os
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

pcb, ses = sys.argv[1], sys.argv[2]
variant = 'diy' if pcb.endswith('_diy.kicad_pcb') else 'fab'
BH = D.BOARD_H[variant]
board = pcbnew.LoadBoard(pcb)
if ses and os.path.exists(ses):
    print("import ses:", pcbnew.ImportSpecctraSES(board, ses))
MM = pcbnew.FromMM
OX, OY = 100.0, 100.0
gnd = board.FindNet(D.N["G"])
for z in list(board.Zones()):
    if not z.GetIsRuleArea():
        board.Remove(z)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetLocalClearance(MM(0.25))
    z.SetMinThickness(MM(0.2))
    # DIY board: front tracks split the front pour, so through-hole ground pads take their
    # ground from the back pour only (no thermal spokes to isolated front islands)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_NONE if (variant == "diy" and layer == pcbnew.F_Cu)
                       else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.3))
    z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0, 0), (D.BOARD_W, 0), (D.BOARD_W, BH), (0, BH)):
        ol.Append(MM(OX + x), MM(OY + y))
    board.Add(z)
board.BuildConnectivity()
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(pcb, board)
tracks = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
print("tracks", len(tracks), "vias", len(vias), "unconnected", board.GetConnectivity().GetUnconnectedCount(True))
