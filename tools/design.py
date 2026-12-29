"""Shared design data for the WLC RS232 RJ45 console board (two ports).

Two variants share one circuit and one outline:
  fab - SMD parts, made and assembled by JLCPCB (LCSC part numbers below)
  diy - through-hole parts, for hand soldering

Circuit: one dual-channel 3.3 V RS232 transceiver (SP3232E / MAX3232E, +/-15 kV ESD on
the RS232 pins). Channel 1 -> CONSOLE 1 (ESP32 ttyS1, IO14 TX / IO21 RX). Channel 2 ->
CONSOLE 2 (ttyS2, IO2 TX / IO3 RX). Each RJ45 uses the switch console pinout for a
straight patch cable: pin 3 = data in (from the switch), pin 6 = data out, pins 4 and 5 =
ground. J1 plugs into the ES3C28P "Expanded IO" socket, J2 into its I2C socket for 3.3 V
and GND, both with 1.25 mm 4-pin pin-1-to-pin-1 cables.
"""

BOARD_W = 42.0
BOARD_H = {"fab": 34.0, "diy": 43.0}     # the DIY board is deeper for the DIP socket and J5
HOLE_XY = {"fab": [(3.2, 21.0), (38.8, 21.0)], "diy": [(3.2, 23.5), (38.8, 23.5)]}  # M2.5 holes

# net names
N = dict(V="+3V3", G="GND", TX2="IO2_TX2", RX2="IO3_RX2", TX1="IO14_TX1", RX1="IO21_RX1",
         C1P="C1P", C1N="C1N", C2P="C2P", C2N="C2N", VP="VPOS", VN="VNEG",
         O1="RS1_OUT", I1="RS1_IN", O2="RS2_OUT", I2="RS2_IN")

# transceiver pin -> net (SP3232E / MAX3232 pinout, SOIC-16 and DIP-16 identical)
U1_PINS = {
    "1": N["C1P"], "2": N["VP"], "3": N["C1N"], "4": N["C2P"], "5": N["C2N"], "6": N["VN"],
    "7": N["O2"], "8": N["I2"], "9": N["RX2"], "10": N["TX2"], "11": N["TX1"], "12": N["RX1"],
    "13": N["I1"], "14": N["O1"], "15": N["G"], "16": N["V"],
}
U1_PIN_NAMES = {"1": "C1+", "2": "V+", "3": "C1-", "4": "C2+", "5": "C2-", "6": "V-",
                "7": "T2OUT", "8": "R2IN", "9": "R2OUT", "10": "T2IN", "11": "T1IN",
                "12": "R1OUT", "13": "R1IN", "14": "T1OUT", "15": "GND", "16": "VCC"}

RJ_PINS_1 = {"3": N["I1"], "6": N["O1"], "4": N["G"], "5": N["G"], "SH": N["G"]}
RJ_PINS_2 = {"3": N["I2"], "6": N["O2"], "4": N["G"], "5": N["G"], "SH": N["G"]}
RJ_PIN_NAMES = {"1": "NC", "2": "NC", "3": "RXD in", "4": "GND", "5": "GND", "6": "TXD out",
                "7": "NC", "8": "NC"}

J1_PINS = {"1": N["TX2"], "2": N["RX2"], "3": N["TX1"], "4": N["RX1"]}
J1_PIN_NAMES = {"1": "IO2", "2": "IO3", "3": "IO14", "4": "IO21"}
J2_PINS = {"1": N["V"], "2": N["G"]}
J2_PIN_NAMES = {"1": "3V3", "2": "GND", "3": "NC", "4": "NC"}

CAPS = {  # ref: (net a, net b, purpose)
    "C1": (N["C1P"], N["C1N"], "charge pump C1"),
    "C2": (N["C2P"], N["C2N"], "charge pump C2"),
    "C3": (N["VP"], N["G"], "V+ reservoir"),
    "C4": (N["VN"], N["G"], "V- reservoir"),
    "C5": (N["V"], N["G"], "VCC bypass"),
}

FP = "/var/tmp/kicad/rootfs/usr/share/kicad/footprints/"

PARTS = {
    "fab": {
        "U1": dict(lib="Package_SO", fp="SOIC-16_3.9x9.9mm_P1.27mm", value="SP3232EEN-L/TR",
                   lcsc="C9378", mfr="MaxLinear SP3232EEN-L/TR"),
        "C": dict(lib="Capacitor_SMD", fp="C_0603_1608Metric", value="100nF 50V X7R",
                  lcsc="C14663", mfr="Yageo CC0603KRX7R9BB104"),
        "RJ": dict(lib="Connector_RJ", fp="RJ45_Amphenol_RJHSE5380", value="RJ45 8P8C no LED",
                   lcsc="C599441", mfr="Amphenol RJHSE-5080"),
        "J": dict(lib="Connector_Molex", fp="Molex_PicoBlade_53261-0471_1x04-1MP_P1.25mm_Horizontal",
                  value="PicoBlade 1x4 1.25mm", lcsc="C696092", mfr="Molex 53261-0471"),
    },
    "diy": {
        "U1": dict(lib="Package_DIP", fp="DIP-16_W7.62mm_Socket", value="MAX3232EEPE+ (DIP-16, in socket)",
                   lcsc="C1544689", mfr="Analog Devices MAX3232EEPE+"),
        "C": dict(lib="Capacitor_THT", fp="C_Disc_D3.0mm_W1.6mm_P2.50mm", value="100nF ceramic 2.5mm",
                  lcsc="", mfr="any 0.1uF 50V ceramic, 2.5 mm lead pitch"),
        "RJ": dict(lib="Connector_RJ", fp="RJ45_Amphenol_RJHSE5380", value="RJ45 8P8C no LED",
                   lcsc="C599441", mfr="Amphenol RJHSE-5080"),
        "J": dict(lib="Connector_Molex", fp="Molex_PicoBlade_53048-0410_1x04_P1.25mm_Horizontal",
                  value="PicoBlade 1x4 1.25mm THT", lcsc="C588275", mfr="Molex 53048-0410"),
    },
}

DESC = {"J1": "To ESP32 Expanded IO: IO2 IO3 IO14 IO21", "J2": "To ESP32 I2C socket: 3V3 GND",
        "J3": "CONSOLE 1 (ttyS1)", "J4": "CONSOLE 2 (ttyS2)", "U1": "Dual RS232 transceiver, 3.3 V"}
DESC.update({ref: why for ref, (_, _, why) in CAPS.items()})
# symbol pin names for pins left unconnected (KiCad names their nets after them)
NC_PIN_NAMES = {"RJ": RJ_PIN_NAMES, "J2": {"3": "Pin_3", "4": "Pin_4"}}

# J5: optional wire pads in parallel with J1 + J2 (2x3, 2.54 mm, not populated)
J5_PINS = {"1": N["V"], "2": N["G"], "3": N["TX2"], "4": N["RX2"], "5": N["TX1"], "6": N["RX1"]}
J5_PIN_NAMES = {"1": "3V3", "2": "GND", "3": "IO2", "4": "IO3", "5": "IO14", "6": "IO21"}
J5_PART = dict(lib="Connector_PinHeader_2.54mm", fp="PinHeader_2x03_P2.54mm_Vertical",
               value="Wire pads 2x3 2.54mm (not fitted)", lcsc="", mfr="")
DESC["J5"] = "Optional solder pads: 3V3 GND IO2 IO3 IO14 IO21"
J5_XY = {"fab": (21.0, 30.7), "diy": (21.0, 38.4)}
