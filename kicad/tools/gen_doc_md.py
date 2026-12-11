"""Builds kicad/doc/README.md: block diagrams + one row per component (value, LCSC, what it is there for).
Part table rows come from tools/design.py, so the documentation cannot list a part that is not on the board.
Run after gen_doc.py (which draws and checks the diagrams)."""
import sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
import design as D
OUT = os.path.join(os.path.dirname(__file__), "..", "doc", "README.md")
P = {p["ref"]: p for p in D.PARTS}

BLOCKS = [
 ("01-power-input", "1. Power input, protection and main switch",
  "Takes 5-12 V DC on screw terminal J1 and turns it into the switched, protected rail **VIN_P** that feeds everything else.\n\n"
  "Signal path: J1 -> F1 fuse -> Q8 (reverse-polarity block) -> Q1 (main switch) -> VIN_P -> bulk capacitors, the servo buck, the 3.3 V buck and the pass-through J2. "
  "D1 clamps voltage spikes between Q8 and Q1.\n\n"
  "- **Reverse polarity:** Q8 is a P-FET wired backwards on purpose. With correct polarity its body diode charges the source and the gate (held at GND by R38) sees about -(Vin - 0.4 V), so the channel turns on at a few milliohms. "
  "With reversed polarity the body diode and the channel both block, so the board stays off and nothing is damaged. Polarity is blocked, not corrected.\n"
  "- **Main switch:** Q1 is a P-FET high-side switch. R1 pulls its gate up to the source (off). SW3 connects the gate through R32 to GND (on). The switch only moves a gate, so it carries no load current. "
  "R32 with C25 slows the turn-on to about 7 ms, which limits the inrush current into the bulk capacitors.\n"
  "- **Why 5 V works:** two series FETs drop only about 25-30 mV at 1 A. A bridge rectifier would drop 1.5-2 V and break a 5 V input.\n",
  ["J1", "F1", "Q8", "R38", "D1", "Q1", "R1", "R32", "C25", "SW3", "C1", "C2", "C3", "C4", "J2"]),
 ("02-servo-buck", "2. Servo rail: 5.0 V / 5 A buck (V_SERVO)",
  "A TI TPS54560B step-down converter makes the **V_SERVO** rail for the servos and the relay coil. Switching frequency 400 kHz, default 5.0 V, 6.0 V when SJ1 is removed.\n\n"
  "- **Power stage:** U2 switches VIN_P into the node SW_SRV. L1 and the output capacitors filter it. D2 is the catch diode that carries the inductor current while U2 is off. C5 charges the high-side gate drive (bootstrap).\n"
  "- **Output voltage:** the feedback divider R2 (top) and R3 (bottom) sets Vout = 0.8 x (1 + 53.6k / 10.2k) = 5.0 V. R28 is in series with the top leg, and SJ1 (a 0 ohm link) shorts it. Remove SJ1 and the top leg becomes 66.6k, so Vout = 6.0 V.\n"
  "- **Frequency and loop:** R4 on the RT pin sets 400 kHz. R5, C6 and C7 are the compensation network from TI's reference design.\n"
  "- **Enable:** Q2 pulls EN low when IO4 is high, which switches the rail off from firmware. R7 limits the gate current, R6 keeps the rail on when the GPIO is floating.\n"
  "- **Indicator:** R8 and D3 light a red LED while the rail is present.\n"
  "- **Minimum input (TI dropout equation 1, datasheet values at 5 A):** 5.0 V setting needs about 5.7 V at the buck input, about 6.0 V at J1. 6.0 V setting (SJ1 removed) needs about 6.75 V at the buck, about 7.0 V at J1 (about 6.3 V at J1 for 1 A). Below that the rail sags under load. Calculated, not simulated or measured. See the recommended input voltage section.\n",
  ["U2", "C5", "L1", "D2", "R2", "R28", "SJ1", "R3", "R4", "R5", "C6", "C7", "C8", "C9", "C10", "C11", "C12", "Q2", "R6", "R7", "R8", "D3"]),
 ("03-logic-3v3", "3. Logic rail: 3.3 V from PWR_IN or USB",
  "A TI TPS54202 step-down converter makes **3V3** for the ESP32. It is powered from **VIN_LOGIC**, which comes from either the main input or USB-C.\n\n"
  "- **Source selection (ideal diodes):** Q7 and Q4 are P-FETs used as diodes. Q7 passes VIN_P (main input) to VIN_LOGIC; its gate is on VBUS, so it conducts while USB is absent and blocks when USB alone powers the board, which stops USB from back-feeding the power input. "
  "Q4 passes USB VBUS to VIN_LOGIC; its gate is on VIN_P, so it is off while the main input is present and on only when USB is the sole source. They are FETs instead of Schottky diodes because a 0.3-0.4 V diode drop would leave the converter at about 4.4 V from a 5 V input, below its 4.5 V minimum.\n"
  "- **Gate pull-downs:** R29 and R35 define the gates when their source is absent (otherwise ESD-diode leakage would let them float).\n"
  "- **Buck:** U3 with L2 = 10 uH, bootstrap C15, output capacitors C16 + C17 (44 uF), and feed-forward capacitor C21 per the datasheet's table of recommended values.\n"
  "- **Output voltage:** 0.596 x (1 + 100k / 22.1k) = 3.29 V (R13 on top, R14 on the bottom).\n"
  "- **EN pin:** left floating, which enables the TPS54202 (the -H variant would not start, do not substitute it).\n",
  ["Q7", "R35", "Q4", "R29", "U3", "C13", "C14", "C15", "L2", "R13", "R14", "C21", "C16", "C17"]),
 ("04-mcu", "4. Microcontroller",
  "An ESP32-C3-WROOM-02U-N4 (RISC-V, Wi-Fi + BLE, 4 MB flash) with a U.FL antenna connector. **An external 2.4 GHz antenna must be connected.**\n\n"
  "- **Reset:** R16 (10k to 3V3) and C20 (1 uF to GND) hold EN low for a moment at power-up. SW2 shorts EN to GND for a manual reset.\n"
  "- **Boot mode:** IO9 is pulled up by R17. SW1 pulls it low; holding it while resetting starts the serial bootloader. IO8 (R19) and IO2 (R18) are pulled high as the datasheet requires for download boot.\n"
  "- **Supply decoupling:** C18 (10 uF) and C19 (100 nF) at the module.\n"
  "- **J7:** six bare pads for a spring-pin programming jig: GND, 3V3, EN, IO9, TX (IO21), RX (IO20). Power the board from the jig or from USB/PWR_IN, never both.\n\n"
  "GPIO map: IO10 servo X, IO5 servo Y, IO6 relay, IO4 servo-rail off, IO3 status LED, IO18/IO19 USB, IO20/IO21 UART pads. IO0, IO1, IO7 are spare and go to test points.\n",
  ["U1", "C18", "C19", "R16", "C20", "SW2", "R17", "SW1", "R18", "R19", "J7"]),
 ("05-usb-c", "5. USB-C",
  "USB-C connector J6 is used as a USB 2.0 device: it carries data to the ESP32's native USB (serial + JTAG, so no separate USB-serial chip) and can supply 5 V for the logic rail.\n\n"
  "- **R25 / R26:** 5.1 kohm from CC1 and CC2 to GND tell the host that this is a sink that wants 5 V.\n"
  "- **U4 USBLC6-2SC6:** ESD protection on D+ and D-.\n"
  "- **VBUS** goes to Q4/Q7 (logic rail). The servo rail is not powered from USB.\n"
  "- **Shell and GND pins** are tied to GND.\n",
  ["J6", "R25", "R26", "U4"]),
 ("06-servo-outputs", "6. Servo outputs",
  "Two identical channels: X (pan) on J3 and Y (tilt) on J4, both with pin order GND / V+ / signal.\n\n"
  "- **Signal:** the ESP32's 3.3 V PWM goes through a 74AHCT1G125 buffer (U5/U6), which restores a full 5 V logic level for servos that need it, then through a 220 ohm series resistor (R9/R11) to the header. "
  "R10/R12 hold the buffer input low while the GPIO floats at boot, so servos do not twitch.\n"
  "- **Buffer supply:** D10 drops about 0.3 V from V_SERVO to V_BUF so the buffer stays within its 5.5 V maximum on the 6 V setting. C23 and C24 decouple it.\n"
  "- **Power switch per connector:** Q5 (X) and Q6 (Y) are high-side P-FETs between V_SERVO and the connector's V+ pin. R33/R34 pull the gates up (off). "
  "A switch of the 2-position DIP switch SW4 pulls its gate to GND (on). SW4 is rated 24 V / 25 mA and only moves gates, so servo current never flows through it.\n"
  "- **Protection:** D11 (SMBJ6.5A) clamps back-EMF and regeneration spikes, which the buck converter cannot absorb. C22 is local bulk capacitance for stall and inrush current.\n"
  "- **Not verified:** whether the signal buffer back-powers a servo through its signal pin while its V+ is switched off. Needs a bench measurement.\n",
  ["U5", "R10", "R9", "J3", "Q5", "R33", "U6", "R12", "R11", "J4", "Q6", "R34", "SW4", "D10", "C23", "C24", "D11", "C22"]),
 ("07-relay", "7. Relay output",
  "K1 is a Songle SRD-05VDC-SL-A (5 V coil, one normally-open contact, 10 A at 28 VDC / 125-240 VAC resistive). J5 exposes the contact as NO and COM, a dry contact that carries none of the board's power.\n\n"
  "- **Drive:** IO6 drives Q3 (AO3400A) through R20. Q3 is a low-side switch that connects the coil to GND. A 2N7002 would drop about 0.4 V, so a logic-level FET with low Rds(on) at 2.5 V is used. R21 holds the gate low at boot, so the relay stays off.\n"
  "- **Coil supply:** from V_SERVO through R27 (4.7 ohm), which gives the 70 ohm coil 4.69 V on the 5 V rail. The relay therefore only works while the servo rail is on.\n"
  "- **Flyback:** D6 (1N4148W) across the coil absorbs the voltage spike when the coil turns off.\n"
  "- **Indicator:** R22 and D7 light a yellow-green LED while the coil is energised.\n"
  "- **Limits:** this relay output is for low-voltage DC loads (up to 28 V, 10 A). **Do not connect mains (220-240 VAC) to J5.** See the mains warning at the top of this page.\n",
  ["R27", "K1", "D6", "R22", "D7", "Q3", "R20", "R21", "J5"]),
 ("08-indicators-test", "8. Indicators, test points and mounting",
  "- **D8 (green) with R23:** lit when 3V3 is present. About 2.6 mA.\n"
  "- **D9 (blue) with R24:** firmware status on IO3, active high. The blue LED needs about 3 V, so the resistor is 100 ohm (about 4 mA).\n"
  "- **TP1-TP8:** single-pad test points for 3V3, GND, V_SERVO, VIN_P, IO0, IO1, IO7 and the relay gate.\n"
  "- **H1-H4:** M3 mounting holes in the corners (3.2 mm plain drills, no plating).\n",
  ["R23", "D8", "R24", "D9", "TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "TP7", "TP8", "H1", "H2", "H3", "H4"]),
]
EXTRA = {"H1": "M3 mounting hole (corner)", "H2": "M3 mounting hole (corner)", "H3": "M3 mounting hole (corner)", "H4": "M3 mounting hole (corner)",
         "TP1": "Test point: 3.3 V rail", "TP2": "Test point: ground", "TP3": "Test point: servo rail", "TP4": "Test point: switched input",
         "TP5": "Test point: spare GPIO IO0", "TP6": "Test point: spare GPIO IO1", "TP7": "Test point: spare GPIO IO7", "TP8": "Test point: relay gate (Q3)"}

RECOMMENDED = """## Recommended input voltage

**Use a regulated 9 V DC supply (8-10 V is fine), rated for at least 3 A (4 A or more for 6 V servos under full load).** Calculated from the datasheets, not bench-tested.

| Input at J1 | Result |
|---|---|
| below about 6 V | 5.0 V servo rail sags under heavy load; 6.0 V setting not reachable |
| about 6-7 V | 5.0 V setting holds; 6.0 V setting only at light load (about 6.3 V needed at 1 A) |
| **8-10 V (9 V ideal)** | **everything in regulation with margin: 5.0 V or 6.0 V servo rail, 3.3 V logic, relay coil, buffers** |
| 12 V | works, but equals the TVS D1 standoff (12 V; it conducts above about 13.3 V), so a supply reading 12.6 V or more leaves D1 in leakage; servo buck runs hotter |
| above about 13 V | D1 clamps; do not use |

Why 9 V:
- **Servo rail:** 5 A at 5.0 V needs about 6.0 V at J1; at the 6.0 V setting about 7.0 V. At 9 V both have about 2 V of margin.
- **3.3 V logic:** the TPS54202 needs 4.5 V or more.
- **Main switch Q1:** gate drive is about 0.91 x Vin, so about -8.2 V at 9 V, close to the -10 V point where the AO4407A datasheet gives 13 mOhm (gate limit 25 V).
- **Input TVS D1 (SMBJ12A):** about 3 V of margin below its conduction point.
- **Heat and current:** a lower input means a smaller buck loss; 5 A out draws about 3 A from 9 V.
- **Avoid unregulated "9 V" adapters:** they can read well above 12 V without load and trip D1.
- **USB-C alone** powers only the ESP32 and the 3.3 V logic; the servo rail and relay stay off.

Voltages on each part at 9 V in: servo headers 5.0 V (6.0 V without SJ1), servo signal buffers about 4.7 V (5.7 V in 6 V mode), relay coil about 4.69 V (about 5.6 V in 6 V mode), ESP32 and logic 3.3 V.
"""

WARNING = """> ## ⚠ WARNING: do not switch mains (220-240 VAC) with this board
>
> The relay part itself (Songle SRD-05VDC-SL-A) is rated 10 A at 240 VAC resistive (TUV), 10 A at 125 VAC and 28 VDC (UL), 250 VAC maximum. **The board is not designed for mains.**
>
> - **Clearance and creepage:** the layout uses normal DC spacing. Mains needs about 2.5 mm between live copper and low-voltage copper (basic insulation), 5 mm or more for reinforced insulation, and slots under the relay. None of that is implemented, and the real gaps between the relay pads and the coil/logic copper were not measured.
> - **Insulation:** the relay gives 1500 VAC between coil and contacts and 1000 VAC across open contacts (datasheet). That is basic insulation, not reinforced.
> - **Tracks:** the relay tracks are 3.0 mm on 2 oz copper; IPC-2221 asks for about 3.6 mm at 10 A with a 10 C rise.
> - **Terminal J5:** its mains rating and pitch for 230 V were not checked.
> - **Same board as the logic side:** the ESP32, USB-C port (and any PC plugged into it) and your hands share the board. A creepage or contact fault would put mains on the logic side.
> - **Inductive loads** (motors, transformers, lamp drivers, inrush): the datasheet allows only 3 A at 120 VAC at cos phi 0.4. Derate heavily.
> - **No mains safety test, enclosure or certification.**
>
> **Use J5 only for low-voltage DC loads (up to 28 V, 10 A).** To switch 220 V, let J5 drive the coil of an external mains-rated contactor or relay module, or a mains SSR in a separate enclosure, so mains never touches this PCB. A mains-capable version needs a redesign: reinforced-insulation relay, slots, 6 mm or wider clearances and thicker copper.
"""

listed = [r for _, _, _, refs in BLOCKS for r in refs]
dup = [r for r, c in collections.Counter(listed).items() if c > 1]
missing = sorted(set(P) - set(listed)); extra = sorted(set(listed) - set(P))
assert not dup and not missing and not extra, (dup, missing, extra)

def natkey(r):
    import re
    m = re.match(r"([A-Z]+)(\d+)", r); assert m; return (m.group(1), int(m.group(2)))

L = ["# Hardware design documentation", "",
     "Servo Motion Controller, rev E. Everything on this page is generated from `tools/design.py` (the same source that produces the schematic and the board).",
     "Each diagram is checked automatically against that netlist while it is drawn (`tools/gen_doc.py`): a wrong net or a missing pin stops the build, so the drawings cannot disagree with the board.", "",
     "The KiCad schematic [`../servo-motion-controller.kicad_sch`](../servo-motion-controller.kicad_sch) is grouped the same way: ten framed, numbered blocks with no overlapping symbols. ([PDF](../images/schematic.pdf))", "",
     WARNING, "",
     "## Overview", "",
     "```", "                      +--> [2] servo buck 5.0 V --+--> [6] servo outputs X / Y (switched per connector)",
     "                      |                            +--> [7] relay coil",
     "J1 5-12 V --> [1] input protection --> VIN_P --+", "                      |",
     "                      +--> [3] 3.3 V buck --> [4] ESP32-C3 <--> [5] USB-C (also powers [3] alone)", "```", "",
     "## Contents", ""]
for fn, title, _p, _r in BLOCKS: L.append(f"- [{title}](#{title.lower().replace(' ', '-').replace(':', '').replace('.', '').replace(',', '').replace('(', '').replace(')', '').replace('/', '')})")
L.append("- [Recommended input voltage](#recommended-input-voltage)"); L.append("- [Net colour key](#net-colour-key)"); L.append("")
for fn, title, prose, refs in BLOCKS:
    L += [f"## {title}", "", f"![{title}]({fn}.svg)", "", f"[PNG]({fn}.png) · [SVG]({fn}.svg)", "", prose, "", "| Ref | Part | LCSC | Why it is there |", "|---|---|---|---|"]
    for r in sorted(refs, key=natkey):
        p = P[r]; note = (p["note"] or EXTRA.get(r, "")).replace("|", "/").replace("\n", " ")
        L.append(f"| {r} | {p['value']} | {p['lcsc'] or ''} | {note} |")
    L.append("")
L += [RECOMMENDED, "## Net colour key", "", "Wires and net names in the diagrams: red = input supply (VIN_*), purple = servo rail and its switched outputs, orange = 3.3 V, teal = USB / VBUS, blue = GPIO and signals, black = ground.", "",
      f"Parts documented: {len(listed)} of {len(P)} on the board (every reference in `design.py` appears exactly once).", ""]
open(OUT, "w").write("\n".join(L))
print("wrote", OUT, len(L), "lines;", len(listed), "parts")
