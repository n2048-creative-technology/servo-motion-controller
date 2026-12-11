"""
Single source of truth for the Servo Motion Controller PCB (rev A).
Parts, pin->net map, LCSC numbers and placement live here; gen_sch.py and
gen_pcb.py both read it, so schematic and board cannot drift apart.

Design decisions and the datasheets behind every value: ../DESIGN_SOURCES.md
"""
BOARD_W, BOARD_H = 115.0, 84.0

PARTS = []
def add(ref, sym, fp, value, lcsc=None, mpn=None, pins=None, pos=None, sec="", note="", dnp=False, renum=None):
    PARTS.append(dict(ref=ref, sym=sym, fp=fp, value=value, lcsc=lcsc, mpn=mpn,
                      pins=pins or {}, pos=pos, sec=sec, note=note, dnp=dnp, renum=renum))

# footprint shortcuts
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
CP63 = "Capacitor_SMD:CP_Elec_6.3x7.7"
L0603 = "LED_SMD:LED_0603_1608Metric"
SOD123 = "Diode_SMD:D_SOD-123"
JLC = "jlc_parts:"
JC = "Connector_Generic"

def res(ref, val, lcsc, a, b, pos, sec, note=""):
    add(ref, ("Device", "R"), R0603, val, lcsc, f"0603WAF-{val}", {"1": a, "2": b}, pos, sec, note)
def cap(ref, val, fp, lcsc, a, b, pos, sec, note=""):
    add(ref, ("Device", "C"), fp, val, lcsc, None, {"1": a, "2": b}, pos, sec, note)
def led(ref, color, lcsc, anode, cathode, pos, sec, note=""):
    add(ref, ("Device", "LED"), L0603, color, lcsc, None, {"2": anode, "1": cathode}, pos, sec, note)
def tp(ref, net, pos):
    add(ref, ("Connector", "TestPoint"), "TestPoint:TestPoint_Pad_D1.5mm", net, None, None, {"1": net}, pos, "TEST")

# ---------------------------------------------------------------- POWER INPUT
add("J1", (JC, "Conn_01x02"), JLC + "CONN-TH_P5.08_KF128-5.08-2P", "PWR_IN 5-12V DC",
    "C474952", "KF128-5.08-2P", {"1": "VIN_A", "2": "GND"}, (5.5, 20.0, 270), "POWER IN",
    "THT 2-pos 5.08 mm screw terminal. Pin1 = +, pin2 = GND. Reverse polarity is BLOCKED by P-FET Q8 (board stays unpowered, nothing is damaged)")
add("F1", ("Device", "Fuse"), "Fuse:Fuse_Littelfuse-NANO2-451_453", "7A fast", "C99548", "0451007.MRL",
    {"1": "VIN_A", "2": "VIN_AF"}, (16.0, 20.0, 0), "POWER IN",
    "Littelfuse NANO2 451 7 A 125 V, 2410. Protects the input path (servo buck 5 A + logic + relay coil)")
add("Q8", ("Transistor_FET", "IRF7404"), "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "AO4407A", "C16072", "AO4407A",
    {"1": "VIN_RP", "2": "VIN_RP", "3": "VIN_RP", "4": "Q8_G", "5": "VIN_AF", "6": "VIN_AF", "7": "VIN_AF", "8": "VIN_AF"},
    (27.0, 12.0, 0), "POWER IN",
    "REVERSE-POLARITY BLOCK: P-FET, drain = input side, source = load side, gate to GND. Correct polarity: body diode charges the source, Vgs = -(Vin-0.4 V), "
    "FET on (13 mOhm @ -10 V, < 17 mOhm @ -6 V; 25 V gate rating, AO4407A datasheet). Reversed: body diode and channel both block. Works from 5 V")
res("R38", "10k", "C25804", "Q8_G", "GND", (27.0, 17.0, 0), "POWER IN", "Q8 gate to GND (limits gate transients)")
add("Q1", ("Transistor_FET", "IRF7404"), "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "AO4407A", "C16072", "AO4407A",
    {"1": "VIN_RP", "2": "VIN_RP", "3": "VIN_RP", "4": "Q1_G", "5": "VIN_P", "6": "VIN_P", "7": "VIN_P", "8": "VIN_P"},
    (27.0, 20.0, 180), "POWER IN",
    "MAIN SWITCH: P-FET high-side load switch (source = bridge output, drain = board). 12 A / 13 mOhm @ Vgs -10 V, Vgs max +/-25 V (AO4407A datasheet)")
res("R1", "470k", "C23178", "Q1_G", "VIN_RP", (23.0, 26.5, 0), "POWER IN", "Gate pull-up to source: switch OFF by default")
res("R32", "47k", "C25819", "Q1_G", "SW_MAIN", (25.0, 30.0, 0), "POWER IN", "Gate pull-down through the general ON/OFF switch SW3. Divider 47k/(470k+47k): Vgs = -0.91 x Vin (-6.4 V @ 7 V in)")
cap("C25", "100nF 50V", C0603, "C14663", "Q1_G", "VIN_P", (27.0, 30.0, 0), "POWER IN", "Gate-drain cap + 47k = slow turn-on (~7 ms): limits inrush into ~900 uF of bulk")
add("SW3", ("Switch", "SW_SPDT"), JLC + "SW-TH_MSK12C02", "BOARD ON/OFF", "C431540", "MSK12C02",
    {"2": "SW_MAIN", "1": "GND"}, (9.0, 62.0, 0), "POWER IN",
    "GENERAL ON/OFF slide switch (MSK12C02, 12 V / 50 mA, signal only): common -> Q1 gate pull-down. Slide to pad 1 side = board ON (gate pulled to GND), pad 3 side = OFF")
add("SW4", ("Switch", "SW_DIP_x02"), JLC + "SW-SMD_4P_DSHP02TSGET", "MOTOR POWER: 1=X 2=Y", "C367376", "DSHP02TSGER",
    {"1": "GATE_X", "4": "GND", "2": "GATE_Y", "3": "GND"}, (8.0, 49.5, 0), "SERVO OUT",
    "Double DIP switch (25 mA / 24 V rating: signal only). Switch 1 ON = servo connector J3 powered, switch 2 ON = J4 powered. "
    "The switches pull the gates of the per-connector load switches Q5/Q6 to GND; the motor current never passes through the DIP switch")
add("D1", ("Device", "D_Zener"), "Diode_SMD:D_SMB", "SMBJ12A", "C113985", "SMBJ12A",
    {"1": "VIN_RP", "2": "GND"}, (33.5, 13.5, 0), "POWER IN", "Unidirectional TVS after the reverse-polarity FET (before the main switch), 12 V standoff, Vc 19.9 V")
add("C1", ("Device", "C_Polarized"), CP63, "100uF 25V", "C72477", "RVT1E101M0607",
    {"1": "VIN_P", "2": "GND"}, (35.0, 22.0, 0), "POWER IN", "Bulk at input")
cap("C2", "22uF 25V", C1206, "C12891", "VIN_P", "GND", (40.5, 24.0, 90), "POWER IN", "TPS54560B input cap")
cap("C3", "22uF 25V", C1206, "C12891", "VIN_P", "GND", (40.5, 29.0, 90), "POWER IN", "TPS54560B input cap")
cap("C4", "100nF 50V", C0603, "C14663", "VIN_P", "GND", (43.0, 34.5, 0), "POWER IN", "HF bypass at VIN pin")
add("J2", ("Connector_Generic", "Conn_01x02"), JLC + "CONN-TH_P5.08_KF128-5.08-2P", "PWR_OUT",
    "C474952", "KF128-5.08-2P", {"1": "VIN_P", "2": "GND"}, (5.5, 38.0, 270), "POWER IN",
    "Switched pass-through (main switch ON only), FIXED polarity: pin1 = +, pin2 = -. Input voltage (after reverse-polarity FET Q8, fuse F1 and main switch Q1)")

# ---------------------------------------------------------------- SERVO BUCK (TPS54560B, 6.0 V / 5 A)
add("U2", ("Regulator_Switching", "TPS54560BDDA"),
    "Package_SO:Texas_R-PDSO-G8_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias", "TPS54560BDDAR", "C1850354", "TPS54560BDDAR",
    {"1": "BOOT_SRV", "2": "VIN_P", "3": "EN_SRV", "4": "RT_SRV", "5": "FB_SRV", "6": "COMP_SRV",
     "7": "GND", "8": "SW_SRV", "9": "GND"}, (47.0, 29.5, 0), "SERVO BUCK", "60 V / 5 A buck, 400 kHz, Vout = 5.0 V (default) or 6.0 V")
cap("C5", "100nF 50V", C0603, "C14663", "BOOT_SRV", "SW_SRV", (47.0, 24.0, 0), "SERVO BUCK", "Bootstrap cap")
add("L1", ("Device", "L"), JLC + "IND-SMD_L10.2-W10.2_7447798720", "7.2uH 7.9A", "C105681", "7447798720",
    {"1": "SW_SRV", "2": "V_SERVO"}, (59.0, 24.0, 0), "SERVO BUCK", "Wurth WE-HCI 7447798720 (TI reference part)")
add("D2", ("Device", "D_Schottky"), "Diode_SMD:D_SMC", "SS54C", "C16103", "SS54C",
    {"1": "SW_SRV", "2": "GND"}, (54.0, 34.0, 90), "SERVO BUCK", "Catch diode, 5 A / 40 V")
res("R2", "53.6k", "C23074", "V_SERVO", "FB_TOP", (61.5, 25, 90), "SERVO BUCK", "FB divider top: with R28 fitted Vout = 0.8*(1+53.6/10.2) = 5.00 V (TI eq.42)")
res("R28", "13k", "C22797", "FB_TOP", "FB_SRV", (64.5, 25, 90), "SERVO BUCK", "Series trim: with SJ1 OPEN the top leg is 66.6k -> Vout = 6.03 V")
add("SJ1", ("Device", "R"), R0603, "0R (fit=5.0V)", "C21189", "0603WAF0000T5E", {"1": "FB_TOP", "2": "FB_SRV"}, (64.5, 30, 90), "SERVO BUCK",
    "Servo-voltage select: 0R FITTED = 5.0 V (default, safe for every hobby servo); remove it (or solder-bridge instead) = 6.0 V for 6 V-rated servos")
res("R3", "10.2k", "C22772", "FB_SRV", "GND", (52.5, 35.0, 90), "SERVO BUCK", "FB divider bottom")
res("R4", "243k", "C23351", "RT_SRV", "GND", (41.0, 34.5, 0), "SERVO BUCK", "RT -> 400 kHz")
res("R5", "16.9k", "C25954", "COMP_SRV", "COMP_RC", (50.5, 38.0, 0), "SERVO BUCK", "Compensation zero R: TI TPS54560B Fig.32 value for 5 V / 400 kHz")
cap("C6", "4700pF 50V", C0603, "C1621", "COMP_RC", "GND", (50.5, 41.0, 0), "SERVO BUCK", "Comp zero cap (TI Fig.32)")
cap("C7", "47pF 50V", C0603, "C1671", "COMP_SRV", "GND", (47.0, 41.0, 0), "SERVO BUCK", "Comp pole (TI Fig.32)")
cap("C8", "47uF 25V", C1210, "C7432791", "V_SERVO", "GND", (66.5, 18.0, 90), "SERVO BUCK", "Output ceramic")
cap("C9", "47uF 25V", C1210, "C7432791", "V_SERVO", "GND", (66.5, 24.0, 90), "SERVO BUCK", "Output ceramic")
cap("C10", "47uF 25V", C1210, "C7432791", "V_SERVO", "GND", (66.5, 30.0, 90), "SERVO BUCK", "Output ceramic")
add("C11", ("Device", "C_Polarized"), CP63, "470uF 16V", "C2977552", "RVT1C471M0607",
    {"1": "V_SERVO", "2": "GND"}, (73.0, 24.0, 0), "SERVO BUCK", "Servo-rail bulk (stall/inrush)")
cap("C12", "100nF 50V", C0603, "C14663", "V_SERVO", "GND", (60.0, 12.0, 0), "SERVO BUCK", "HF bypass at servo headers")
add("C22", ("Device", "C_Polarized"), CP63, "100uF 25V", "C72477", "RVT1E101M0607",
    {"1": "V_SERVO", "2": "GND"}, (86.0, 8.0, 0), "SERVO OUT", "Local bulk at the servo headers (servo current steps)")
add("Q2", ("Transistor_FET", "2N7002"), "Package_TO_SOT_SMD:SOT-23", "2N7002", "C8545", "2N7002",
    {"1": "SRV_DIS_G", "2": "GND", "3": "EN_SRV"}, (36.0, 40.0, 0), "SERVO BUCK", "Pulls TPS54560 EN low = servo rail off")
res("R6", "10k", "C25804", "SRV_DIS_G", "GND", (36.0, 44.0, 0), "SERVO BUCK", "Q2 gate pull-down (rail ON by default)")
res("R7", "100R", "C22775", "IO4", "SRV_DIS_G", (32.0, 40.0, 0), "SERVO BUCK", "Q2 gate series")
res("R8", "1k", "C21190", "V_SERVO", "LED_SRV_A", (62.0, 12.0, 0), "SERVO BUCK", "Servo-rail LED")
led("D3", "red", "C2286", "LED_SRV_A", "GND", (65.0, 12.0, 0), "SERVO BUCK", "Servo rail present")

# ---------------------------------------------------------------- SERVO OUTPUTS
add("J3", ("Connector_Generic", "Conn_01x03"), "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "SERVO X (pan)",
    "C2937625", "PZ254V-11-03P", {"1": "GND", "2": "MOT_X", "3": "SERVO_X_SIG"}, (46.0, 3.0, 180), "SERVO OUT",
    "THT vertical 3-pin; GND / V+ (switched by Q5 / DIP 1) / signal (JR/Futaba order)")
add("J4", ("Connector_Generic", "Conn_01x03"), "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "SERVO Y (tilt)",
    "C2937625", "PZ254V-11-03P", {"1": "GND", "2": "MOT_Y", "3": "SERVO_Y_SIG"}, (56.0, 3.0, 180), "SERVO OUT",
    "THT vertical 3-pin; GND / V+ (switched by Q6 / DIP 2) / signal")
for q, n, g, pos in (("Q5", "X", "GATE_X", (91.5, 28.5, 0)), ("Q6", "Y", "GATE_Y", (100.0, 28.5, 0))):
    add(q, ("Transistor_FET", "IRF7404"), "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "AO4407A", "C16072", "AO4407A",
        {"1": "V_SERVO", "2": "V_SERVO", "3": "V_SERVO", "4": g, "5": "MOT_" + n, "6": "MOT_" + n, "7": "MOT_" + n, "8": "MOT_" + n},
        pos, "SERVO OUT", f"Motor-power load switch for servo {n}: P-FET high side, source = servo rail, drain = connector V+. "
        "12 A, Rds(on) < 17 mOhm @ Vgs -6 V, Vgs max +/-25 V (AO4407A datasheet). Off when the gate is pulled up to the source")
for r, g, pos in (("R33", "GATE_X", (91.5, 33.5, 0)), ("R34", "GATE_Y", (100.0, 33.5, 0))):
    res(r, "100k", "C25803", g, "V_SERVO", pos, "SERVO OUT", "Gate pull-up to source: motor power OFF unless the DIP switch pulls the gate to GND (Vgs = -5 V / -6 V, ~50 uA)")
res("R9", "220R", "C22962", "SERVO_X_BUF", "SERVO_X_SIG", (47.0, 12.0, 0), "SERVO OUT", "Signal series R to the servo header (IO10 via U5)")
res("R10", "10k", "C25804", "IO10", "GND", (50.0, 12.0, 0), "SERVO OUT", "Hold signal low while GPIO floats at boot")
res("R11", "220R", "C22962", "SERVO_Y_BUF", "SERVO_Y_SIG", (53.0, 12.0, 0), "SERVO OUT", "Signal series R to the servo header (IO5 via U6)")
res("R12", "10k", "C25804", "IO5", "GND", (56.0, 12.0, 0), "SERVO OUT", "Hold signal low while GPIO floats at boot")


# --- 5 V-class signal buffers: ESP32 3.3 V is below the 3.5-4 V logic-high some servos want; AHCT has VIH = 2.0 V in, drives ~V_BUF out
add("U5", ("74xGxx", "74AHCT1G125"), "Package_TO_SOT_SMD:SOT-23-5", "SN74AHCT1G125", "C7484", "SN74AHCT1G125DBVR",
    {"1": "GND", "2": "IO10", "3": "GND", "4": "SERVO_X_BUF", "5": "V_BUF"}, (47.0, 6.0, 0), "SERVO OUT",
    "Level buffer, pan. OE (pin1) tied low = enabled. VCC 4.5-5.5 V; input VIH 2.0 V (TI SN74AHCT1G125 datasheet)")
add("U6", ("74xGxx", "74AHCT1G125"), "Package_TO_SOT_SMD:SOT-23-5", "SN74AHCT1G125", "C7484", "SN74AHCT1G125DBVR",
    {"1": "GND", "2": "IO5", "3": "GND", "4": "SERVO_Y_BUF", "5": "V_BUF"}, (53.0, 6.0, 0), "SERVO OUT",
    "Level buffer, tilt")
add("D10", ("Device", "D_Schottky"), SOD123, "B5819W", "C8598", "B5819W SL", {"1": "V_BUF", "2": "V_SERVO"}, (50.0, 6.0, 0), "SERVO OUT",
    "Drops ~0.3 V: buffer VCC = 4.7 V on the 5.0 V rail (>= 4.5 V min), 5.7 V on the 6.0 V rail (0.2 V over the 5.5 V recommended, 7 V abs max)")
cap("C23", "100nF 50V", C0603, "C14663", "V_BUF", "GND", (50.0, 9.0, 0), "SERVO OUT", "Buffer decoupling")
cap("C24", "1uF 50V", C0603, "C15849", "V_BUF", "GND", (56.0, 9.0, 0), "SERVO OUT", "Buffer bulk (holds VCC through servo-rail dips)")
add("D11", ("Device", "D_Zener"), "Diode_SMD:D_SMB", "SMBJ6.5A", "C10206", "SMBJ6.5A", {"1": "V_SERVO", "2": "GND"}, (78.0, 22.0, 0), "SERVO OUT",
    "Clamps servo regeneration / back-EMF spikes (buck cannot sink current). 6.5 V standoff, ~7.2 V breakdown")

# ---------------------------------------------------------------- 3V3 LOGIC SUPPLY (TPS54202, 28 V max)
add("Q7", ("Device", "Q_PMOS"), "Package_TO_SOT_SMD:SOT-23", "AO3407A", "C347478", "AO3407A",
    {"1": "VBUS", "2": "VIN_LOGIC", "3": "VIN_P"}, (20.0, 48.0, 0), "3V3 BUCK",
    "Ideal-diode OR-ing of PWR_IN into the logic rail (replaces a Schottky: its 0.3-0.4 V drop would leave the TPS54202 at ~4.4 V from a 5 V input, below its 4.5 V minimum). "
    "Gate on VBUS: on when USB is absent, off (blocks back-feed into PWR_IN) when USB alone powers the board.",
    renum={"G": "1", "S": "2", "D": "3"})
res("R35", "100k", "C25803", "VBUS", "GND", (23.5, 48.0, 0), "3V3 BUCK", "Q7 gate defined low when no USB is plugged in (ESD diode leakage would otherwise float it)")
add("Q4", ("Device", "Q_PMOS"), "Package_TO_SOT_SMD:SOT-23", "AO3407A", "C347478", "AO3407A",
    {"1": "VIN_P", "2": "VIN_LOGIC", "3": "VBUS"}, (20.0, 52.0, 0), "3V3 BUCK",
    "Ideal-diode OR-ing (AO3407A: Vgs max +/-20 V, so 12 V on the gate is safe) of USB VBUS (no 0.4 V Schottky drop; TPS54202 UVLO rising is up to 4.4 V). "
    "Gate on VIN_P: off when PWR_IN is present, on when USB is the only source.",
    renum={"G": "1", "S": "2", "D": "3"})
add("U3", ("Regulator_Switching", "TPS54202DDC"), "Package_TO_SOT_SMD:SOT-23-6", "TPS54202DDCT", "C2070672", "TPS54202DDCT",
    {"1": "GND", "2": "SW_3V3", "3": "VIN_LOGIC", "4": "FB_3V3", "6": "BST_3V3"},   # pin 5 EN floats: see NOCONNECT
    (30.0, 56.0, 0), "3V3 BUCK", "28 V / 2 A buck, 3.3 V. EN floating = enabled (datasheet Table 4-1). DDCT = 250-pc reel of the same die as DDCR. "
    "Do NOT substitute TPS54202H: its EN defaults to disabled, so the 3V3 rail would never start with EN floating")
cap("C13", "10uF 25V", C0603, "C96446", "VIN_LOGIC", "GND", (25.0, 58.0, 0), "3V3 BUCK", "Input cap: >10 uF ceramic, rated above Vin(max)")
cap("C14", "100nF 50V", C0603, "C14663", "VIN_LOGIC", "GND", (25.0, 61.0, 0), "3V3 BUCK", "Optional HF input cap (datasheet C2)")
cap("C15", "100nF 50V", C0603, "C14663", "BST_3V3", "SW_3V3", (30.0, 52.0, 0), "3V3 BUCK", "Bootstrap 0.1 uF")
add("L2", ("Device", "L"), JLC + "IND-SMD_L5.0-W5.0_FNR50XXS", "10uH 2.7A", "C167967", "FNR5040S100MT",
    {"1": "SW_3V3", "2": "3V3"}, (37.0, 56.0, 0), "3V3 BUCK", "Table 7-2: 10 uH for 3.3 V. Isat 2.7 A, Irms 2.35 A")
res("R13", "100k", "C25803", "3V3", "FB_3V3", (33.0, 60.5, 0), "3V3 BUCK", "Table 7-2: R2 = 100k (top)")
res("R14", "22.1k", "C25961", "FB_3V3", "GND", (30.0, 61.5, 0), "3V3 BUCK", "Table 7-2: R3 = 22.1k -> Vout = 0.596*(1+100/22.1) = 3.29 V")
cap("C21", "56pF C0G", C0603, "C39148", "3V3", "FB_3V3", (33.0, 64.0, 0), "3V3 BUCK", "Table 7-2: feed-forward C6 = 56 pF")
cap("C16", "22uF 25V", C0805, "C45783", "3V3", "GND", (42.0, 52.0, 0), "3V3 BUCK", "Output cap (Table 7-2: 44 uF total)")
cap("C17", "22uF 25V", C0805, "C45783", "3V3", "GND", (42.0, 56.0, 0), "3V3 BUCK", "Output cap")

res("R29", "100k", "C25803", "VIN_P", "GND", (22.0, 46.0, 0), "3V3 BUCK", "Q4 gate defined low when PWR_IN absent (USB-only operation)")

# ---------------------------------------------------------------- MCU
add("U1", ("RF_Module", "ESP32-C3-WROOM-02U"), "RF_Module:ESP32-C3-WROOM-02U", "ESP32-C3-WROOM-02U-N4",
    "C2926676", "ESP32-C3-WROOM-02U-N4",
    {"1": "3V3", "2": "EN", "3": "IO4", "4": "IO5", "5": "IO6", "6": "IO7", "7": "IO8", "8": "IO9", "9": "GND",
     "10": "IO10", "11": "IO20", "12": "IO21", "13": "USB_DN", "14": "USB_DP", "15": "IO3", "16": "IO2",
     "17": "IO1", "18": "IO0", "19": "GND"}, (72.0, 48.0, 270), "MCU", "ESP32-C3, 4 MB flash, U.FL antenna connector on module")
cap("C18", "10uF 25V", C0603, "C96446", "3V3", "GND", (62.0, 40.0, 0), "MCU", "Module supply (datasheet Fig 9-1: 10uF + 0.1uF)")
cap("C19", "100nF 50V", C0603, "C14663", "3V3", "GND", (62.0, 43.0, 0), "MCU", "Module supply")
res("R16", "10k", "C25804", "3V3", "EN", (80.0, 38.0, 0), "MCU", "EN RC delay: R = 10k (datasheet)")
cap("C20", "1uF 50V", C0603, "C15849", "EN", "GND", (83.0, 38.0, 0), "MCU", "EN RC delay: C = 1uF (datasheet)")
res("R17", "10k", "C25804", "3V3", "IO9", (80.0, 41.0, 0), "MCU", "GPIO9 pull-up (strapping, boot select)")
res("R18", "10k", "C25804", "3V3", "IO2", (83.0, 41.0, 0), "MCU", "GPIO2 pull-up (datasheet Fig 9-1)")
res("R19", "10k", "C25804", "3V3", "IO8", (86.0, 41.0, 0), "MCU", "GPIO8 high for joint-download boot (datasheet Table 4-3)")
add("SW1", ("Switch", "SW_Push"), "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "BOOT", "C318884", "TS-1187A-B-A-B",
    {"1": "IO9", "2": "GND"}, (86.0, 47.0, 0), "MCU", "Hold while pressing RESET to enter download mode")
add("SW2", ("Switch", "SW_Push"), "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "RESET", "C318884", "TS-1187A-B-A-B",
    {"1": "EN", "2": "GND"}, (86.0, 54.0, 0), "MCU", "Chip reset")
res("R23", "470R", "C23179", "3V3", "LED_PWR_A", (56.0, 63.0, 0), "LEDS", "3V3 LED, ~2.6 mA")
led("D8", "green", "C12624", "LED_PWR_A", "GND", (59.0, 63.0, 0), "LEDS", "3V3 present")
res("R24", "100R", "C22775", "IO3", "LED_STAT_A", (62.0, 63.0, 0), "LEDS", "Blue LED needs ~3 V: (3.3-2.9)/100 = 4 mA")
led("D9", "blue", "C2288", "LED_STAT_A", "GND", (65.0, 63.0, 0), "LEDS", "Firmware status (GPIO3, active high)")


# ---------------------------------------------------------------- POGO PROGRAMMING PADS
add("J7", ("Connector_Generic", "Conn_01x06"), "local:PogoPads_1x6_P2.54mm_D1.7", "POGO PROG",
    None, None, {"1": "GND", "2": "3V3", "3": "EN", "4": "IO9", "5": "IO21", "6": "IO20"}, (8.0, 52.0, 0), "MCU",
    "Bare pads for spring-pin jig: GND, 3V3, EN, IO9(BOOT), TX=IO21, RX=IO20 (ROM UART download). "
    "Pull EN low + IO9 low, release EN, then flash. 3V3 pad: power the board from the jig OR from USB/PWR_IN, never both.")

# ---------------------------------------------------------------- USB-C
add("J6", ("Connector", "USB_C_Receptacle_USB2.0_14P"), "local:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "USB-C",
    "C165948", "TYPE-C-31-M-12",
    {"A1": "GND", "A4": "VBUS", "A5": "CC1", "A6": "USB_DP_RAW", "A7": "USB_DN_RAW", "A9": "VBUS", "A12": "GND",
     "B1": "GND", "B4": "VBUS", "B5": "CC2", "B6": "USB_DP_RAW", "B7": "USB_DN_RAW", "B9": "VBUS", "B12": "GND",
     "SH": "GND"}, (50.0, 63.0, 180), "USB", "USB 2.0 data + 5 V sink; native USB Serial/JTAG upload")
res("R25", "5.1k", "C23186", "CC1", "GND", (43.0, 66.0, 0), "USB", "CC1 sink pull-down")
res("R26", "5.1k", "C23186", "CC2", "GND", (43.0, 63.5, 0), "USB", "CC2 sink pull-down")
add("U4", ("Power_Protection", "USBLC6-2SC6"), "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6", "C2827654", "USBLC6-2SC6",
    {"1": "USB_DP_RAW", "6": "USB_DP", "3": "USB_DN_RAW", "4": "USB_DN", "2": "GND", "5": "VBUS"},
    (58.0, 57.0, 0), "USB", "USB ESD protection")

# ---------------------------------------------------------------- RELAY (10 A)
# SRD-05VDC-SL-A: SPST-NO, contact rating per Songle datasheet sec.7 (FORM A): 10 A 28 VDC / 10 A 125 VAC / 10 A 240 VAC resistive.
# (FORM C is only 7 A DC, so it was rejected.)  5 V / 70 ohm coil (71 mA), pull-in <= 75 % = 3.75 V, max 120 % = 6.0 V.
# Coil is fed from V_SERVO (6.0 V regulated) through R27 so the coil sees ~5.2 V; at the dropout floor (V_SERVO ~4.4 V)
# it still gets >3.75 V pull-in.  Therefore the relay needs the servo rail ON (document in README).
add("K1", ("Relay", "SANYOU_SRD_Form_A"), "Relay_THT:Relay_SPST_SANYOU_SRD_Series_Form_A", "SRD-05VDC-SL-A", "C688861", "SRD-05VDC-SL-A",
    {"5": "V_RLY", "2": "RLY_SINK", "1": "RLY_COM", "3": "RLY_NO"}, (68, 44, 0), "RELAY",
    "THT SPST-NO 10 A. Coil pins 2/5, contacts 1 (COM) / 3 (NO). Coil non-polarised.")
add("R27", ("Device", "R"), "Resistor_SMD:R_1206_3216Metric", "4.7R 1/4W", "C102213", "CR1206F44R70G", {"1": "V_SERVO", "2": "V_RLY"}, (62.0, 33.5, 0), "RELAY",
    "Coil series R. Coil 70 ohm +/-10 %: 5.0 V rail -> 4.69 V (94 %), 6.0 V rail -> 5.62 V (112 %, max 120 %), dropout 4.4 V -> 4.12 V > 3.75 V pull-in")
add("Q3", ("Transistor_FET", "AO3400A"), "Package_TO_SOT_SMD:SOT-23", "AO3400A", "C20917", "AO3400A",
    {"1": "RLY_G", "2": "GND", "3": "RLY_SINK"}, (80.0, 50.0, 0), "RELAY", "Coil low-side switch: AO3400A Rds(on) 48 mohm @2.5 V, so full coil voltage reaches the relay (2N7002 drops ~0.4 V)")
res("R20", "100R", "C22775", "IO6", "RLY_G", (84.0, 50.0, 0), "RELAY", "Gate series. IO6 (not IO20: IO20 is the UART RX pogo pad and would chatter the relay while flashing)")
res("R21", "4.7k", "C23162", "RLY_G", "GND", (87.5, 50.0, 0), "RELAY", "Gate pull-down: a floating/pulled-up GPIO at reset -> gate = 0.3 V < Vgs(th,min) 0.65 V, relay stays OFF during boot")
add("D6", ("Device", "D"), SOD123, "1N4148W", "C81598", "1N4148W", {"1": "V_RLY", "2": "RLY_SINK"}, (76.0, 50.0, 0),
    "RELAY", "Coil flyback (clamps the inductive kick; cathode on the + side)")
res("R22", "1k", "C21190", "V_RLY", "LED_RLY_A", (70.0, 54.0, 0), "RELAY", "Relay LED, ~3 mA")
led("D7", "yellow-green", "C2289", "LED_RLY_A", "RLY_SINK", (74.0, 54.0, 0), "RELAY", "Lit while coil energised")
add("J5", ("Connector_Generic", "Conn_01x02"), JLC + "CONN-TH_P5.08_KF128-5.08-2P", "RELAY OUT NO/COM",
    "C474952", "KF128-5.08-2P", {"1": "RLY_NO", "2": "RLY_COM"}, (93.9, 46.54, 90), "RELAY",
    "KF128 24 A terminal: pin1 = NO (lower), pin2 = COM (upper). 10 A: use >= 1.5 mm2 (16 AWG) wire")

# ---------------------------------------------------------------- TEST POINTS / MECH
tp("TP1", "3V3", (30.0, 48.0, 0)); tp("TP2", "GND", (33.0, 48.0, 0)); tp("TP3", "V_SERVO", (70.0, 12.0, 0))
tp("TP4", "VIN_P", (30.0, 13.0, 0)); tp("TP5", "IO0", (62.0, 52.0, 0)); tp("TP6", "IO1", (62.0, 55.0, 0))
tp("TP7", "IO7", (80.0, 62.0, 0)); tp("TP8", "RLY_G", (84.0, 62.0, 0))
for i, (x, y) in enumerate([(3.5, 3.5), (BOARD_W - 3.5, 3.5), (3.5, BOARD_H - 3.5), (BOARD_W - 3.5, BOARD_H - 3.5)], 1):
    add(f"H{i}", ("Mechanical", "MountingHole"), "MountingHole:MountingHole_3.2mm_M3", "M3", None, None, {}, (x, y, 0), "MECH")

NOCONNECT = {("U3", "5"): "EN", ("SW3", "3"): "C"}   # (ref, pin) -> pin name, for the board net name; TPS54202 EN floats = enabled (datasheet Table 4-1); SW3 throw 3 = OFF position, unused
PWR_FLAG_NETS = ["GND", "VIN_RP", "VIN_P", "VBUS", "3V3", "V_SERVO", "VIN_LOGIC", "V_BUF", "V_RLY"]

# net classes for the PCB: name -> (track width, clearance, via dia, via drill, [nets])
NETCLASSES = {
    "PWR_HI": (2.0, 0.2, 1.0, 0.5, ["VIN_A", "VIN_AF", "VIN_RP", "VIN_P", "V_SERVO", "SW_SRV", "MOT_X", "MOT_Y"]),
    "PWR_MID": (0.6, 0.2, 0.8, 0.4, ["3V3", "VIN_LOGIC", "VBUS", "SW_3V3"]),
    "RELAY_10A": (3.0, 0.5, 1.0, 0.5, ["RLY_COM", "RLY_NO"]),
}
