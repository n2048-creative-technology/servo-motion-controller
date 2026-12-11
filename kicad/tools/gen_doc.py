"""Generates kicad/doc/*.svg|png block diagrams. Every drawing is checked against tools/design.py (see docdraw.verify)."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
import design as D
from docdraw import Dia, col
OUT = os.path.join(os.path.dirname(__file__), "..", "doc"); os.makedirs(OUT, exist_ok=True)

def stack(d, kind, ref, x, y, a, b, ftop=True, fbot=True, **kw):
    """vertical 2-terminal part with its two ends taken to net flags / ground (top = a, bottom = b)"""
    if kind == "R": d.R(ref, x, y, a, b, **kw)
    elif kind == "C": d.C(ref, x, y, a, b, **kw)
    elif kind == "L": d.L(ref, x, y, a, b, **kw)
    elif kind == "F": d.F(ref, x, y, a, b, **kw)
    if ftop:
        d.gnd(x, y - 25) if a == "GND" else d.flag(x, y - 25, a, "u", length=14)
    if fbot:
        d.gnd(x, y + 25) if b == "GND" else d.flag(x, y + 25, b, "d", length=14)

def mk(title): return Dia(D, title)
BLOCKS = {}
def block(name):
    def deco(fn): BLOCKS[name] = fn; return fn
    return deco

@block("01-power-input")
def power_input():
    d = Dia(D, "1  Power input: connector, fuse, reverse-polarity FET, TVS, main switch, bulk caps")
    Y = 110
    j1, _ = d.Conn("J1", 20, Y - 18, ["VIN_A (+)", "GND (-)"], side="r", manual=("1", "2"), w=110)
    x = j1["1"][0]; d.wire(j1["1"], (175, Y), net="VIN_A")
    d.gnd(j1["2"][0], j1["2"][1])
    d.F("F1", 200, Y, "VIN_A", "VIN_AF", rot="h", lab=(200, Y - 36, "middle"))
    d.wire((225, Y), (275, Y), net="VIN_AF")
    q8 = d.Fet("Q8", 300, Y, "p", "Q8_G", "VIN_RP", "VIN_AF", rot="l", flip=True, lab=(300, Y - 40, "middle"))
    d.R("R38", 300, 185, "Q8_G", "GND", lab=(314, 182, "start")); d.wire(q8["G"], (300, 160), net="Q8_G"); d.gnd(300, 210)
    d.wire((325, Y), (480, Y), net="VIN_RP"); d.junction(370, Y, "VIN_RP"); d.junction(440, Y, "VIN_RP")
    d.Dio("D1", 370, 165, "GND", "VIN_RP", kind="tvs", rot="u", lab=(384, 162, "start")); d.wire((370, Y), (370, 140), net="VIN_RP"); d.gnd(370, 190)
    d.R("R1", 440, 175, "VIN_RP", "Q1_G", lab=(454, 172, "start")); d.wire((440, Y), (440, 150), net="VIN_RP")
    q1 = d.Fet("Q1", 520, Y, "p", "Q1_G", "VIN_RP", "VIN_P", rot="h", lab=(520, Y - 40, "middle"))
    d.wire((480, Y), (495, Y), net="VIN_RP")
    GY = 240
    d.wire(q1["G"], (520, GY), net="Q1_G"); d.wire((440, 200), (440, GY), (680, GY), net="Q1_G"); d.junction(520, GY, "Q1_G")
    d.wire((545, Y), (1040, Y), net="VIN_P"); d.junction(600, Y, "VIN_P")
    d.C("C25", 600, 185, "VIN_P", "Q1_G", lab=(614, 182, "start")); d.wire((600, Y), (600, 160), net="VIN_P"); d.wire((600, 210), (600, GY), net="Q1_G"); d.junction(600, GY, "Q1_G")
    d.R("R32", 680, 275, "Q1_G", "SW_MAIN", lab=(694, 272, "start")); d.wire((680, GY), (680, 250), net="Q1_G")
    sw = d.Switch("SW3", 680, 345, "spdt", {"1": "GND", "2": "SW_MAIN", "3": None}, rot="u", lab=(710, 342, "start"))
    d.wire((680, 300), (680, 320), net="SW_MAIN"); d.gnd(sw["1"][0], sw["1"][1])
    xs = [680, 740, 800, 860]
    for ref, xx in zip(["C1", "C2", "C3", "C4"], [700, 760, 820, 880]):
        pass
    for ref, xx in zip(["C1", "C2", "C3", "C4"], [720, 810, 900, 990]):
        d.junction(xx, Y, "VIN_P"); d.wire((xx, Y), (xx, Y + 25), net="VIN_P")
        d.C(ref, xx, Y + 50, "VIN_P", "GND", lab=(xx + 12, Y + 46, "start")); d.gnd(xx, Y + 75)
    j2, _ = d.Conn("J2", 1080, Y - 18, ["VIN_P (+)", "GND (-)"], side="l", w=110, manual=("1", "2"))
    d.wire((1040, Y), j2["1"], net="VIN_P"); d.gnd(j2["2"][0], j2["2"][1])
    d.flag(895, Y - 0, "VIN_P", "u", length=0) if False else None
    d.text(760, Y - 22, "VIN_P: feeds the servo buck, the 3V3 buck and J2", 10.5, "middle", c="#c0392b")
    parts = ["J1", "F1", "Q8", "R38", "D1", "R1", "Q1", "C25", "R32", "SW3", "C1", "C2", "C3", "C4", "J2"]
    return d, parts

@block("02-servo-buck")
def servo_buck():
    d = mk("2  Servo rail: TPS54560B buck converter, 5.0 V / 5 A (V_SERVO)")
    u, _ = d.IC("U2", 60, 80, 150, left=[("2", "VIN"), ("3", "EN"), ("4", "RT/CLK"), ("5", "FB"), ("6", "COMP")],
                right=[("1", "BOOT"), ("8", "SW"), ("7", "GND"), ("9", "GND (pad)")], pitch=26, manual=("1", "8"))
    xr = u["8"][0]
    d.wire(u["1"], (xr + 50, u["1"][1]), net="BOOT_SRV")
    d.C("C5", xr + 25, u["1"][1] - 0, "BOOT_SRV", "SW_SRV", rot="h", lab=(xr + 25, u["1"][1] - 30, "middle")) if False else None
    # bootstrap cap drawn horizontally between BOOT and the SW node
    bx = xr + 40
    d.C("C5", bx + 25, u["1"][1], "BOOT_SRV", "SW_SRV", rot="h", lab=(bx + 25, u["1"][1] - 30, "middle"))
    d.wire(u["1"], (bx, u["1"][1]), net="BOOT_SRV")
    nx = bx + 50; ys = u["8"][1]
    d.wire((nx, u["1"][1]), (nx, ys), net="SW_SRV"); d.wire(u["8"], (nx, ys), (nx + 60, ys), net="SW_SRV"); d.junction(nx, ys, "SW_SRV")
    d.wire((nx, ys), (nx, ys + 35), net="SW_SRV")
    d.Dio("D2", nx, ys + 60, "GND", "SW_SRV", kind="schottky", rot="u", lab=(nx + 14, ys + 58, "start"))
    d.gnd(nx, ys + 85)
    d.L("L1", nx + 85, ys, "SW_SRV", "V_SERVO", rot="h", lab=(nx + 85, ys - 30, "middle"))
    ox = nx + 110; d.wire((ox, ys), (ox + 520, ys), net="V_SERVO")
    for i, (ref, kind) in enumerate([("C8", "C"), ("C9", "C"), ("C10", "C"), ("C11", "C"), ("C12", "C")]):
        x = ox + 40 + i * 70; d.junction(x, ys, "V_SERVO"); d.wire((x, ys), (x, ys + 25), net="V_SERVO")
        d.C(ref, x, ys + 50, "V_SERVO", "GND", lab=(x + 12, ys + 46, "start")); d.gnd(x, ys + 75)
    d.flag(ox + 520, ys, "V_SERVO", "r")
    d.text(ox + 190, ys - 22, "output filter: 3 x 47uF + 470uF + 100nF", 10.5, "middle", c="#8e44ad")
    # feedback divider
    fx = ox + 420; 
    d.junction(ox + 420, ys, "V_SERVO") if False else None
    # lower row: frequency / compensation / enable / indicator
    Y2 = 330
    d.box(20, Y2 - 85, 520, 200, "Loop settings: switching frequency, compensation, feedback")
    stack(d, "R", "R4", 60, Y2 + 20, "RT_SRV", "GND", lab=(74, Y2 + 17, "start"))
    d.R("R5", 180, Y2 + 10, "COMP_SRV", "COMP_RC", lab=(194, Y2 + 7, "start")); d.flag(180, Y2 - 15, "COMP_SRV", "u", length=14)
    d.C("C6", 180, Y2 + 70, "COMP_RC", "GND", lab=(194, Y2 + 66, "start")); d.wire((180, Y2 + 35), (180, Y2 + 45), net="COMP_RC"); d.gnd(180, Y2 + 95)
    stack(d, "C", "C7", 300, Y2 + 20, "COMP_SRV", "GND", lab=(314, Y2 + 17, "start"))
    stack(d, "R", "R3", 420, Y2 + 20, "FB_SRV", "GND", lab=(434, Y2 + 17, "start"))
    d.R("R28", 500, Y2 + 20, "FB_TOP", "FB_SRV", lab=(514, Y2 + 17, "start")) if False else None
    d.box(570, Y2 - 85, 300, 200, "Feedback top leg: sets 5.0 V / 6.0 V")
    stack(d, "R", "R2", 610, Y2 + 20, "V_SERVO", "FB_TOP", lab=(624, Y2 + 17, "start"))
    stack(d, "R", "R28", 720, Y2 + 20, "FB_TOP", "FB_SRV", lab=(734, Y2 + 17, "start"))
    stack(d, "R", "SJ1", 820, Y2 + 20, "FB_TOP", "FB_SRV", lab=(834, Y2 + 17, "start"))
    d.box(890, Y2 - 85, 420, 200, "Enable: IO4 high pulls EN low = servo rail off")
    q = d.Fet("Q2", 1130, Y2 + 20, "n", "SRV_DIS_G", "GND", "EN_SRV", rot="v", lab=(1154, Y2 + 17, "start"), bodydiode=False)
    d.flag(q["D"][0], q["D"][1], "EN_SRV", "u", length=14); d.gnd(*q["S"])
    d.R("R7", 1040, Y2 + 20, "IO4", "SRV_DIS_G", rot="h", lab=(1040, Y2 - 12, "middle")); d.flag(1015, Y2 + 20, "IO4", "l", length=10)
    d.wire((1065, Y2 + 20), q["G"], net="SRV_DIS_G"); d.junction(1085, Y2 + 20, "SRV_DIS_G")
    d.wire((1085, Y2 + 20), (1085, Y2 + 45), net="SRV_DIS_G"); d.R("R6", 1085, Y2 + 70, "SRV_DIS_G", "GND", lab=(1099, Y2 + 67, "start")); d.gnd(1085, Y2 + 95)
    d.box(1330, Y2 - 85, 190, 200, "Rail LED")
    stack(d, "R", "R8", 1370, Y2 + 10, "V_SERVO", "LED_SRV_A", ftop=True, fbot=False, lab=(1384, Y2 + 7, "start"))
    d.Dio("D3", 1370, Y2 + 70, "LED_SRV_A", "GND", kind="led", lab=(1394, Y2 + 67, "start")); d.wire((1370, Y2 + 35), (1370, Y2 + 45), net="LED_SRV_A"); d.gnd(1370, Y2 + 95)
    return d, ["U2", "C5", "D2", "L1", "C8", "C9", "C10", "C11", "C12", "R4", "R5", "C6", "C7", "R3", "R2", "R28", "SJ1", "Q2", "R7", "R6", "R8", "D3"]

@block("03-logic-3v3")
def logic_3v3():
    d = mk("3  Logic rail: USB / PWR_IN ideal-diode OR-ing and TPS54202 buck, 3.3 V / 2 A")
    x = 160
    q7 = d.Fet("Q7", x, 100, "p", "VBUS", "VIN_LOGIC", "VIN_P", rot="u", flip=False, lab=(x - 60, 96, "end"))
    q4 = d.Fet("Q4", x, 150, "p", "VIN_P", "VIN_LOGIC", "VBUS", rot="v", flip=True, lab=(x - 60, 146, "end"))
    d.flag(*q7["D"], "VIN_P", "u", length=14); d.flag(*q7["G"], "VBUS", "r"); d.flag(*q4["G"], "VIN_P", "r"); d.flag(*q4["D"], "VBUS", "d", length=14)
    d.wire(q7["S"], (x - 40, 125), net="VIN_LOGIC"); d.flag(x - 40, 125, "VIN_LOGIC", "l", length=10)
    d.text(x + 140, 80, "Q7: on when USB is absent, blocks back-feed into PWR_IN", 10, "start", c="#555")
    d.text(x + 140, 175, "Q4: on only when USB is the sole source", 10, "start", c="#555")
    d.R("R35", 330, 250, "VBUS", "GND", lab=(344, 247, "start")); d.flag(330, 225, "VBUS", "u", length=14); d.gnd(330, 275)
    d.R("R29", 410, 250, "VIN_P", "GND", lab=(424, 247, "start")); d.flag(410, 225, "VIN_P", "u", length=14); d.gnd(410, 275)
    d.text(370, 320, "gate pull-downs", 10, "middle", c="#555")
    ox, oy = 640, 70
    u, _ = d.IC("U3", ox, oy, 150, left=[("3", "VIN"), ("5", "EN"), ("4", "FB")], right=[("6", "BST"), ("2", "SW"), ("1", "GND")], pitch=28, manual=("6", "2"))
    d.text(ox - 22, oy + 82, "EN: not connected (floats = on)", 9.5, "end", c="#777") if False else None
    bx = u["6"][0] + 40; y0 = u["6"][1]; ys = u["2"][1]
    d.wire(u["6"], (bx, y0), net="BST_3V3"); d.C("C15", bx + 25, y0, "BST_3V3", "SW_3V3", rot="h", lab=(bx + 25, y0 - 30, "middle"))
    nx = bx + 80; d.wire((bx + 50, y0), (nx, y0), (nx, ys), net="SW_3V3"); d.wire(u["2"], (nx, ys), net="SW_3V3")
    d.L("L2", nx + 60, ys, "SW_3V3", "3V3", rot="h", lab=(nx + 60, ys - 30, "middle")); d.wire((nx, ys), (nx + 35, ys), net="SW_3V3")
    rx = nx + 85; d.wire((rx, ys), (rx + 220, ys), net="3V3")
    for i, ref in enumerate(["C16", "C17"]):
        cx = rx + 40 + i * 70; d.junction(cx, ys, "3V3"); d.wire((cx, ys), (cx, ys + 25), net="3V3")
        d.C(ref, cx, ys + 50, "3V3", "GND", lab=(cx + 12, ys + 46, "start")); d.gnd(cx, ys + 75)
    d.flag(rx + 220, ys, "3V3", "r")
    # input decoupling + feedback divider boxes
    Y2 = 410
    d.box(540, Y2 - 70, 240, 200, "Input caps (on VIN_LOGIC)")
    stack(d, "C", "C13", 590, Y2 + 20, "VIN_LOGIC", "GND", lab=(624, Y2 + 17, "start")); stack(d, "C", "C14", 690, Y2 + 20, "VIN_LOGIC", "GND", lab=(704, Y2 + 17, "start"))
    d.box(800, Y2 - 70, 340, 200, "Feedback divider: Vout = 0.596 x (1 + 100k / 22.1k) = 3.29 V")
    stack(d, "R", "R13", 850, Y2 + 20, "3V3", "FB_3V3", lab=(844, Y2 + 17, "start")); stack(d, "C", "C21", 960, Y2 + 20, "3V3", "FB_3V3", lab=(974, Y2 + 17, "start"))
    stack(d, "R", "R14", 1070, Y2 + 20, "FB_3V3", "GND", lab=(1084, Y2 + 17, "start"))
    return d, ["Q7", "Q4", "R35", "R29", "U3", "C15", "L2", "C16", "C17", "C13", "C14", "R13", "C21", "R14"]

@block("04-mcu")
def mcu():
    d = mk("4  MCU: ESP32-C3-WROOM-02U, reset / boot circuitry, decoupling, programming pads")
    u, _ = d.IC("U1", 360, 60, 330, pitch=24,
        left=[("1", "3V3"), ("2", "EN"), ("3", "IO4  servo rail off"), ("4", "IO5  servo Y signal"), ("5", "IO6  relay"), ("6", "IO7  spare (TP7)"), ("7", "IO8  strap, pulled up"), ("8", "IO9  BOOT button"), ("9", "GND")],
        right=[("10", "IO10  servo X signal"), ("11", "IO20  UART RX (J7)"), ("12", "IO21  UART TX (J7)"), ("13", "IO19  USB D-"), ("14", "IO18  USB D+"), ("15", "IO3  status LED"), ("16", "IO2  strap, pulled up"), ("17", "IO1  spare (TP6)"), ("18", "IO0  spare (TP5)"), ("19", "GND (pad)")])
    Y2 = 410
    d.box(20, Y2 - 70, 230, 190, "Supply decoupling"); stack(d, "C", "C18", 70, Y2 + 20, "3V3", "GND", lab=(84, Y2 + 17, "start")); stack(d, "C", "C19", 170, Y2 + 20, "3V3", "GND", lab=(184, Y2 + 17, "start"))
    d.box(270, Y2 - 70, 340, 190, "Reset: EN RC delay + RESET button")
    stack(d, "R", "R16", 320, Y2 + 20, "3V3", "EN", lab=(334, Y2 + 17, "start")); stack(d, "C", "C20", 420, Y2 + 20, "EN", "GND", lab=(434, Y2 + 17, "start"))
    sw2 = d.Switch("SW2", 540, Y2 + 20, "push", {"1": "EN", "2": "GND"}, lab=(554, Y2 + 17, "start")); d.flag(*sw2["1"], "EN", "u", length=14); d.gnd(*sw2["2"])
    d.box(630, Y2 - 70, 400, 190, "Strapping: BOOT button + pull-ups (IO9 low at reset = download mode)")
    stack(d, "R", "R17", 680, Y2 + 20, "3V3", "IO9", lab=(694, Y2 + 17, "start"))
    sw1 = d.Switch("SW1", 790, Y2 + 20, "push", {"1": "IO9", "2": "GND"}, lab=(804, Y2 + 17, "start")); d.flag(*sw1["1"], "IO9", "u", length=14); d.gnd(*sw1["2"])
    stack(d, "R", "R18", 890, Y2 + 20, "3V3", "IO2", lab=(904, Y2 + 17, "start")); stack(d, "R", "R19", 980, Y2 + 20, "3V3", "IO8", lab=(994, Y2 + 17, "start"))
    j7, _ = d.Conn("J7", 1130, Y2 - 60, ["GND", "3V3", "EN", "IO9 (BOOT)", "IO21 (TX)", "IO20 (RX)"], side="l", w=120, pitch=24)
    d.text(1190, Y2 + 112, "pogo-pin programming pads", 10, "middle", c="#555")
    return d, ["U1", "C18", "C19", "R16", "C20", "SW2", "R17", "SW1", "R18", "R19", "J7"]

@block("05-usb-c")
def usb():
    d = mk("5  USB-C: sink identification (CC), ESD protection, 5 V into the logic OR-ing")
    ox, oy, w, pitch = 40, 80, 190, 30
    rows = [(["A4", "A9", "B4", "B9"], "VBUS", "VBUS"), (["A5"], "CC1", "CC1"), (["B5"], "CC2", "CC2"), (["A6", "B6"], "D+", "USB_DP_RAW"), (["A7", "B7"], "D-", "USB_DN_RAW"), (["A1", "A12", "B1", "B12"], "GND", "GND"), (["SH"], "SHELL", "GND")]
    h = len(rows) * pitch + 14
    d.rect(ox, oy, w, h, c="#6b5b00", fill="#e4eef7", sw=1.8); d.text(ox + w / 2, oy - 8, "J6  USB-C receptacle (USB 2.0)", 12, "middle", "bold")
    ends = {}
    for i, (pins, name, net) in enumerate(rows):
        y = oy + 7 + pitch * (i + 0.5); a = (ox + w + 20, y)
        d.line([(ox + w, y), a], 1.6, c=col(net)); d.termn("J6", pins, a, net)
        d.text(ox + 8, y + 4, name, 11, "start", "bold", "#333"); d.text(ox + w - 6, y + 4, "/".join(pins), 8.5, "end", c="#777")
        if net == "GND": d._gnd_end(a, "r")
        else: d.flag(a[0], a[1], net, "r")
        ends[name] = a
    u, _ = d.IC("U4", 520, 120, 140, left=[("1", "I/O 1"), ("3", "I/O 2"), ("2", "GND")], right=[("6", "I/O 1"), ("4", "I/O 2"), ("5", "VBUS")], pitch=28)
    d.text(590, 245, "USBLC6-2SC6: clamps ESD on D+/D-,", 10, "middle", c="#555"); d.text(590, 259, "series-less, below 3.5 pF", 10, "middle", c="#555")
    d.box(40, 330, 330, 160, "Sink identification (5.1 kOhm on each CC pin = 5 V / default current)")
    stack(d, "R", "R25", 120, 410, "CC1", "GND", lab=(134, 407, "start")); stack(d, "R", "R26", 260, 410, "CC2", "GND", lab=(274, 407, "start"))
    d.text(520, 360, "USB_DP / USB_DN continue to the ESP32 (IO19 / IO18)", 10.5, "start", c="#1f5fa8")
    d.text(520, 380, "VBUS continues to Q4 / Q7 (logic-rail OR-ing)", 10.5, "start", c="#16a085")
    return d, ["J6", "U4", "R25", "R26"]

@block("06-servo-outputs")
def servo_out():
    d = mk("6  Servo outputs: level-shifted signal, switched power per connector, shared servo-rail protection")
    for ch, Yb, io, sig, buf, mot, gate, jr, ur, rs, rb, rp, qr, rg in (
            ("X", 240, "IO10", "SERVO_X_SIG", "SERVO_X_BUF", "MOT_X", "GATE_X", "J3", "U5", "R9", "R10", "R33", "Q5", None),
            ("Y", 520, "IO5", "SERVO_Y_SIG", "SERVO_Y_BUF", "MOT_Y", "GATE_Y", "J4", "U6", "R11", "R12", "R34", "Q6", None)):
        d.box(20, Yb - 190, 650, 250, f"Servo {ch}")
        u, _ = d.IC(ur, 200, Yb - 18, 100, left=[("2", "A"), ("1", "OE"), ("3", "GND")], right=[("4", "Y"), ("5", "VCC")], pitch=22, manual=("4",), title="SN74AHCT1G125")
        stack(d, "R", rb, 80, Yb + 20, io, "GND", lab=(94, Yb + 17, "start"))
        d.R(rs, 380, Yb, buf, sig, rot="h", lab=(380, Yb - 20, "middle")); d.wire(u["4"], (355, Yb), net=buf) if False else None
        d.wire((318, Yb), (355, Yb), net=buf)
        j, _ = d.Conn(jr, 510, Yb - 67, ["GND", "V+", "SIGNAL"], side="l", w=130, pitch=24, manual=("2", "3"))
        d.wire((405, Yb), j["3"], net=sig)
        q = d.Fet(qr, 450, Yb - 115, "p", gate, "V_SERVO", mot, rot="v", lab=(474, Yb - 118, "start"))
        d.flag(*q["S"], "V_SERVO", "u", length=14)
        d.wire(q["D"], (450, j["2"][1]), j["2"], net=mot)
        stack(d, "R", rp, 360, Yb - 140, "V_SERVO", gate, ftop=True, fbot=False, lab=(374, Yb - 143, "start"))
        d.wire((360, Yb - 115), q["G"], net=gate); d.flag(360, Yb - 115, gate, "l", length=10)
    d.box(700, 40, 560, 160, "Shared servo-rail protection and buffer supply")
    stack(d, "C", "C22", 750, 130, "V_SERVO", "GND", lab=(764, 127, "start")); 
    d.Dio("D11", 840, 130, "GND", "V_SERVO", kind="tvs", rot="u", lab=(854, 127, "start")); d.flag(840, 105, "V_SERVO", "u", length=14); d.gnd(840, 155)
    d.Dio("D10", 950, 130, "V_SERVO", "V_BUF", kind="schottky", lab=(964, 127, "start")); d.flag(950, 105, "V_SERVO", "u", length=14); d.flag(950, 155, "V_BUF", "d", length=14)
    stack(d, "C", "C23", 1060, 130, "V_BUF", "GND", lab=(1074, 127, "start")); stack(d, "C", "C24", 1150, 130, "V_BUF", "GND", lab=(1164, 127, "start"))
    d.box(700, 240, 300, 200, "Motor-power DIP switch SW4 (ON = servo powered)")
    sw = d.Switch("SW4", 850, 340, "dip2", {"1": "GATE_X", "2": "GATE_Y", "3": "GND", "4": "GND"}, lab=(886, 337, "start"))
    d.flag(*sw["1"], "GATE_X", "l", length=10); d.flag(*sw["2"], "GATE_Y", "r", length=10); d.gnd(*sw["4"]); d.gnd(*sw["3"])
    d.text(850, 405, "closed = gate pulled to GND = P-FET on", 10, "middle", c="#555")
    return d, ["U5", "R10", "R9", "J3", "Q5", "R33", "U6", "R12", "R11", "J4", "Q6", "R34", "C22", "D11", "D10", "C23", "C24", "SW4"]

@block("07-relay")
def relay():
    d = mk("7  Relay output: 10 A dry contact (NO / COM) driven from IO6")
    Y = 120
    d.R("R27", 210, Y, "V_SERVO", "V_RLY", rot="h", lab=(210, Y - 20, "middle")); d.flag(185, Y, "V_SERVO", "l", length=10)
    d.wire((235, Y), (686, Y), net="V_RLY")
    k = d.Relay("K1", 700, Y + 40, {"5": "V_RLY", "2": "RLY_SINK", "1": "RLY_COM", "3": "RLY_NO"}, lab=(730, Y + 36, "start"))
    d.junction(600, Y, "V_RLY"); d.junction(510, Y, "V_RLY")
    d.Dio("D6", 600, Y + 55, "RLY_SINK", "V_RLY", kind="d", rot="u", lab=(614, Y + 52, "start")); d.wire((600, Y), (600, Y + 30), net="V_RLY")
    stack(d, "R", "R22", 510, Y + 55, "V_RLY", "LED_RLY_A", ftop=False, fbot=False, lab=(524, Y + 52, "start")); d.wire((510, Y), (510, Y + 30), net="V_RLY")
    d.Dio("D7", 510, Y + 130, "LED_RLY_A", "RLY_SINK", kind="led", lab=(534, Y + 127, "start")); d.wire((510, Y + 80), (510, Y + 105), net="LED_RLY_A")
    S = Y + 180
    d.wire(k["2"], (686, S), (330, S), net="RLY_SINK"); d.wire((600, Y + 80), (600, S), net="RLY_SINK"); d.wire((510, Y + 155), (510, S), net="RLY_SINK")
    d.junction(600, S, "RLY_SINK"); d.junction(510, S, "RLY_SINK")
    q = d.Fet("Q3", 330, S + 25, "n", "RLY_G", "GND", "RLY_SINK", rot="v", lab=(354, S + 22, "start"), bodydiode=False)
    d.gnd(*q["S"])
    d.R("R20", 200, S + 25, "IO6", "RLY_G", rot="h", lab=(200, S + 5, "middle")); d.flag(175, S + 25, "IO6", "l", length=10)
    d.wire((225, S + 25), q["G"], net="RLY_G"); d.junction(265, S + 25, "RLY_G")
    d.wire((265, S + 25), (265, S + 50), net="RLY_G"); d.R("R21", 265, S + 75, "RLY_G", "GND", lab=(279, S + 72, "start")); d.gnd(265, S + 100)
    d.flag(*k["1"], "RLY_COM", "r", length=14); d.flag(*k["3"], "RLY_NO", "r", length=14)
    j, _ = d.Conn("J5", 940, Y + 20, ["NO", "COM"], side="l", w=110, pitch=26)
    d.text(780, Y + 230, "Contacts 10 A @ 28 VDC / 125-240 VAC resistive.", 10.5, "start", c="#a04000"); d.text(780, Y + 246, "Dry contact: wire J5 with >= 1.5 mm2.", 10.5, "start", c="#a04000")
    d.text(210, Y + 140, "R27 4.7R: coil gets 4.69 V on 5.0 V", 10, "start", c="#555")
    return d, ["R27", "K1", "D6", "R22", "D7", "Q3", "R20", "R21", "J5"]

@block("08-indicators-test")
def misc():
    d = mk("8  Indicators, test points and mounting holes")
    d.box(20, 30, 330, 190, "Power-present and status LEDs")
    stack(d, "R", "R23", 70, 100, "3V3", "LED_PWR_A", ftop=True, fbot=False, lab=(84, 97, "start")); d.wire((70, 125), (70, 135), net="LED_PWR_A")
    d.Dio("D8", 70, 160, "LED_PWR_A", "GND", kind="led", lab=(94, 157, "start")); d.gnd(70, 185)
    stack(d, "R", "R24", 200, 100, "IO3", "LED_STAT_A", ftop=True, fbot=False, lab=(214, 97, "start")); d.wire((200, 125), (200, 135), net="LED_STAT_A")
    d.Dio("D9", 200, 160, "LED_STAT_A", "GND", kind="led", lab=(224, 157, "start")); d.gnd(200, 185)
    d.box(380, 30, 700, 190, "Test points (single pad, one net each)")
    for i, (ref, net) in enumerate([("TP1", "3V3"), ("TP2", "GND"), ("TP3", "V_SERVO"), ("TP4", "VIN_P"), ("TP5", "IO0"), ("TP6", "IO1"), ("TP7", "IO7"), ("TP8", "RLY_G")]):
        x = 430 + (i % 4) * 160; y = 100 + (i // 4) * 70
        d.circ(x, y, 6, c="#b8860b", fill="#f5e6a8", sw=1.6); d.term(ref, "1", (x, y), net)
        d.text(x + 12, y - 4, ref, 11.5, "start", "bold"); 
        d.wire((x, y), (x, y + 6), net=net)
        if net == "GND": d.gnd(x, y + 6)
        else: d.flag(x, y + 6, net, "d", length=12)
    d.box(1100, 30, 220, 190, "Mounting")
    for i, ref in enumerate(["H1", "H2", "H3", "H4"]):
        x = 1150 + (i % 2) * 90; y = 100 + (i // 2) * 70; d.circ(x, y, 14, c="#444", fill="#fff", sw=2); d.circ(x, y, 7, c="#999", fill="#eee", sw=1); d.text(x, y + 30, ref, 10.5, "middle")
    d.text(1210, 205, "M3, 3.2 mm drill, unplated", 9.5, "middle", c="#555")
    return d, ["R23", "D8", "R24", "D9", "TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "TP7", "TP8"]

if __name__ == "__main__":
    import cairosvg
    only = sys.argv[1:] or list(BLOCKS)
    for n in only:
        d, parts = BLOCKS[n](); shown = d.verify(parts)
        w, h = d.save(f"{OUT}/{n}.svg"); cairosvg.svg2png(url=f"{OUT}/{n}.svg", write_to=f"{OUT}/{n}.png", scale=1.4)
        print("OK", n, w, h, len(shown), "parts")
