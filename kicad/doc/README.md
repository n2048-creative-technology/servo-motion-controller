# Hardware design documentation

Servo Motion Controller, rev E. Everything on this page is generated from `tools/design.py` (the same source that produces the schematic and the board).
Each diagram is checked automatically against that netlist while it is drawn (`tools/gen_doc.py`): a wrong net or a missing pin stops the build, so the drawings cannot disagree with the board.

The KiCad schematic [`../servo-motion-controller.kicad_sch`](../servo-motion-controller.kicad_sch) is grouped the same way: ten framed, numbered blocks with no overlapping symbols. ([PDF](../images/schematic.pdf))

> ## ⚠ WARNING: do not switch mains (220-240 VAC) with this board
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


## Overview

```
                      +--> [2] servo buck 5.0 V --+--> [6] servo outputs X / Y (switched per connector)
                      |                            +--> [7] relay coil
J1 5-12 V --> [1] input protection --> VIN_P --+
                      |
                      +--> [3] 3.3 V buck --> [4] ESP32-C3 <--> [5] USB-C (also powers [3] alone)
```

## Contents

- [1. Power input, protection and main switch](#1-power-input-protection-and-main-switch)
- [2. Servo rail: 5.0 V / 5 A buck (V_SERVO)](#2-servo-rail-50-v--5-a-buck-v_servo)
- [3. Logic rail: 3.3 V from PWR_IN or USB](#3-logic-rail-33-v-from-pwr_in-or-usb)
- [4. Microcontroller](#4-microcontroller)
- [5. USB-C](#5-usb-c)
- [6. Servo outputs](#6-servo-outputs)
- [7. Relay output](#7-relay-output)
- [8. Indicators, test points and mounting](#8-indicators-test-points-and-mounting)
- [Recommended input voltage](#recommended-input-voltage)
- [Net colour key](#net-colour-key)

## 1. Power input, protection and main switch

![1. Power input, protection and main switch](01-power-input.svg)

[PNG](01-power-input.png) · [SVG](01-power-input.svg)

Takes 5-12 V DC on screw terminal J1 and turns it into the switched, protected rail **VIN_P** that feeds everything else.

Signal path: J1 -> F1 fuse -> Q8 (reverse-polarity block) -> Q1 (main switch) -> VIN_P -> bulk capacitors, the servo buck, the 3.3 V buck and the pass-through J2. D1 clamps voltage spikes between Q8 and Q1.

- **Reverse polarity:** Q8 is a P-FET wired backwards on purpose. With correct polarity its body diode charges the source and the gate (held at GND by R38) sees about -(Vin - 0.4 V), so the channel turns on at a few milliohms. With reversed polarity the body diode and the channel both block, so the board stays off and nothing is damaged. Polarity is blocked, not corrected.
- **Main switch:** Q1 is a P-FET high-side switch. R1 pulls its gate up to the source (off). SW3 connects the gate through R32 to GND (on). The switch only moves a gate, so it carries no load current. R32 with C25 slows the turn-on to about 7 ms, which limits the inrush current into the bulk capacitors.
- **Why 5 V works:** two series FETs drop only about 25-30 mV at 1 A. A bridge rectifier would drop 1.5-2 V and break a 5 V input.


| Ref | Part | LCSC | Why it is there |
|---|---|---|---|
| C1 | 100uF 25V | C72477 | Bulk at input |
| C2 | 22uF 25V | C12891 | TPS54560B input cap |
| C3 | 22uF 25V | C12891 | TPS54560B input cap |
| C4 | 100nF 50V | C14663 | HF bypass at VIN pin |
| C25 | 100nF 50V | C14663 | Gate-drain cap + 47k = slow turn-on (~7 ms): limits inrush into ~900 uF of bulk |
| D1 | SMBJ12A | C113985 | Unidirectional TVS after the reverse-polarity FET (before the main switch), 12 V standoff, Vc 19.9 V |
| F1 | 7A fast | C99548 | Littelfuse NANO2 451 7 A 125 V, 2410. Protects the input path (servo buck 5 A + logic + relay coil) |
| J1 | PWR_IN 5-12V DC | C474952 | THT 2-pos 5.08 mm screw terminal. Pin1 = +, pin2 = GND. Reverse polarity is BLOCKED by P-FET Q8 (board stays unpowered, nothing is damaged) |
| J2 | PWR_OUT | C474952 | Switched pass-through (main switch ON only), FIXED polarity: pin1 = +, pin2 = -. Input voltage (after reverse-polarity FET Q8, fuse F1 and main switch Q1) |
| Q1 | AO4407A | C16072 | MAIN SWITCH: P-FET high-side load switch (source = bridge output, drain = board). 12 A / 13 mOhm @ Vgs -10 V, Vgs max +/-25 V (AO4407A datasheet) |
| Q8 | AO4407A | C16072 | REVERSE-POLARITY BLOCK: P-FET, drain = input side, source = load side, gate to GND. Correct polarity: body diode charges the source, Vgs = -(Vin-0.4 V), FET on (13 mOhm @ -10 V, < 17 mOhm @ -6 V; 25 V gate rating, AO4407A datasheet). Reversed: body diode and channel both block. Works from 5 V |
| R1 | 470k | C23178 | Gate pull-up to source: switch OFF by default |
| R32 | 47k | C25819 | Gate pull-down through the general ON/OFF switch SW3. Divider 47k/(470k+47k): Vgs = -0.91 x Vin (-6.4 V @ 7 V in) |
| R38 | 10k | C25804 | Q8 gate to GND (limits gate transients) |
| SW3 | BOARD ON/OFF | C431540 | GENERAL ON/OFF slide switch (MSK12C02, 12 V / 50 mA, signal only): common -> Q1 gate pull-down. Slide to pad 1 side = board ON (gate pulled to GND), pad 3 side = OFF |

## 2. Servo rail: 5.0 V / 5 A buck (V_SERVO)

![2. Servo rail: 5.0 V / 5 A buck (V_SERVO)](02-servo-buck.svg)

[PNG](02-servo-buck.png) · [SVG](02-servo-buck.svg)

A TI TPS54560B step-down converter makes the **V_SERVO** rail for the servos and the relay coil. Switching frequency 400 kHz, default 5.0 V, 6.0 V when SJ1 is removed.

- **Power stage:** U2 switches VIN_P into the node SW_SRV. L1 and the output capacitors filter it. D2 is the catch diode that carries the inductor current while U2 is off. C5 charges the high-side gate drive (bootstrap).
- **Output voltage:** the feedback divider R2 (top) and R3 (bottom) sets Vout = 0.8 x (1 + 53.6k / 10.2k) = 5.0 V. R28 is in series with the top leg, and SJ1 (a 0 ohm link) shorts it. Remove SJ1 and the top leg becomes 66.6k, so Vout = 6.0 V.
- **Frequency and loop:** R4 on the RT pin sets 400 kHz. R5, C6 and C7 are the compensation network from TI's reference design.
- **Enable:** Q2 pulls EN low when IO4 is high, which switches the rail off from firmware. R7 limits the gate current, R6 keeps the rail on when the GPIO is floating.
- **Indicator:** R8 and D3 light a red LED while the rail is present.
- **Minimum input (TI dropout equation 1, datasheet values at 5 A):** 5.0 V setting needs about 5.7 V at the buck input, about 6.0 V at J1. 6.0 V setting (SJ1 removed) needs about 6.75 V at the buck, about 7.0 V at J1 (about 6.3 V at J1 for 1 A). Below that the rail sags under load. Calculated, not simulated or measured. See the recommended input voltage section.


| Ref | Part | LCSC | Why it is there |
|---|---|---|---|
| C5 | 100nF 50V | C14663 | Bootstrap cap |
| C6 | 4700pF 50V | C1621 | Comp zero cap (TI Fig.32) |
| C7 | 47pF 50V | C1671 | Comp pole (TI Fig.32) |
| C8 | 47uF 25V | C7432791 | Output ceramic |
| C9 | 47uF 25V | C7432791 | Output ceramic |
| C10 | 47uF 25V | C7432791 | Output ceramic |
| C11 | 470uF 16V | C2977552 | Servo-rail bulk (stall/inrush) |
| C12 | 100nF 50V | C14663 | HF bypass at servo headers |
| D2 | SS54C | C16103 | Catch diode, 5 A / 40 V |
| D3 | red | C2286 | Servo rail present |
| L1 | 7.2uH 7.9A | C105681 | Wurth WE-HCI 7447798720 (TI reference part) |
| Q2 | 2N7002 | C8545 | Pulls TPS54560 EN low = servo rail off |
| R2 | 53.6k | C23074 | FB divider top: with R28 fitted Vout = 0.8*(1+53.6/10.2) = 5.00 V (TI eq.42) |
| R3 | 10.2k | C22772 | FB divider bottom |
| R4 | 243k | C23351 | RT -> 400 kHz |
| R5 | 16.9k | C25954 | Compensation zero R: TI TPS54560B Fig.32 value for 5 V / 400 kHz |
| R6 | 10k | C25804 | Q2 gate pull-down (rail ON by default) |
| R7 | 100R | C22775 | Q2 gate series |
| R8 | 1k | C21190 | Servo-rail LED |
| R28 | 13k | C22797 | Series trim: with SJ1 OPEN the top leg is 66.6k -> Vout = 6.03 V |
| SJ1 | 0R (fit=5.0V) | C21189 | Servo-voltage select: 0R FITTED = 5.0 V (default, safe for every hobby servo); remove it (or solder-bridge instead) = 6.0 V for 6 V-rated servos |
| U2 | TPS54560BDDAR | C1850354 | 60 V / 5 A buck, 400 kHz, Vout = 5.0 V (default) or 6.0 V |

## 3. Logic rail: 3.3 V from PWR_IN or USB

![3. Logic rail: 3.3 V from PWR_IN or USB](03-logic-3v3.svg)

[PNG](03-logic-3v3.png) · [SVG](03-logic-3v3.svg)

A TI TPS54202 step-down converter makes **3V3** for the ESP32. It is powered from **VIN_LOGIC**, which comes from either the main input or USB-C.

- **Source selection (ideal diodes):** Q7 and Q4 are P-FETs used as diodes. Q7 passes VIN_P (main input) to VIN_LOGIC; its gate is on VBUS, so it conducts while USB is absent and blocks when USB alone powers the board, which stops USB from back-feeding the power input. Q4 passes USB VBUS to VIN_LOGIC; its gate is on VIN_P, so it is off while the main input is present and on only when USB is the sole source. They are FETs instead of Schottky diodes because a 0.3-0.4 V diode drop would leave the converter at about 4.4 V from a 5 V input, below its 4.5 V minimum.
- **Gate pull-downs:** R29 and R35 define the gates when their source is absent (otherwise ESD-diode leakage would let them float).
- **Buck:** U3 with L2 = 10 uH, bootstrap C15, output capacitors C16 + C17 (44 uF), and feed-forward capacitor C21 per the datasheet's table of recommended values.
- **Output voltage:** 0.596 x (1 + 100k / 22.1k) = 3.29 V (R13 on top, R14 on the bottom).
- **EN pin:** left floating, which enables the TPS54202 (the -H variant would not start, do not substitute it).


| Ref | Part | LCSC | Why it is there |
|---|---|---|---|
| C13 | 10uF 25V | C96446 | Input cap: >10 uF ceramic, rated above Vin(max) |
| C14 | 100nF 50V | C14663 | Optional HF input cap (datasheet C2) |
| C15 | 100nF 50V | C14663 | Bootstrap 0.1 uF |
| C16 | 22uF 25V | C45783 | Output cap (Table 7-2: 44 uF total) |
| C17 | 22uF 25V | C45783 | Output cap |
| C21 | 56pF C0G | C39148 | Table 7-2: feed-forward C6 = 56 pF |
| L2 | 10uH 2.7A | C167967 | Table 7-2: 10 uH for 3.3 V. Isat 2.7 A, Irms 2.35 A |
| Q4 | AO3407A | C347478 | Ideal-diode OR-ing (AO3407A: Vgs max +/-20 V, so 12 V on the gate is safe) of USB VBUS (no 0.4 V Schottky drop; TPS54202 UVLO rising is up to 4.4 V). Gate on VIN_P: off when PWR_IN is present, on when USB is the only source. |
| Q7 | AO3407A | C347478 | Ideal-diode OR-ing of PWR_IN into the logic rail (replaces a Schottky: its 0.3-0.4 V drop would leave the TPS54202 at ~4.4 V from a 5 V input, below its 4.5 V minimum). Gate on VBUS: on when USB is absent, off (blocks back-feed into PWR_IN) when USB alone powers the board. |
| R13 | 100k | C25803 | Table 7-2: R2 = 100k (top) |
| R14 | 22.1k | C25961 | Table 7-2: R3 = 22.1k -> Vout = 0.596*(1+100/22.1) = 3.29 V |
| R29 | 100k | C25803 | Q4 gate defined low when PWR_IN absent (USB-only operation) |
| R35 | 100k | C25803 | Q7 gate defined low when no USB is plugged in (ESD diode leakage would otherwise float it) |
| U3 | TPS54202DDCT | C2070672 | 28 V / 2 A buck, 3.3 V. EN floating = enabled (datasheet Table 4-1). DDCT = 250-pc reel of the same die as DDCR. Do NOT substitute TPS54202H: its EN defaults to disabled, so the 3V3 rail would never start with EN floating |

## 4. Microcontroller

![4. Microcontroller](04-mcu.svg)

[PNG](04-mcu.png) · [SVG](04-mcu.svg)

An ESP32-C3-WROOM-02U-N4 (RISC-V, Wi-Fi + BLE, 4 MB flash) with a U.FL antenna connector. **An external 2.4 GHz antenna must be connected.**

- **Reset:** R16 (10k to 3V3) and C20 (1 uF to GND) hold EN low for a moment at power-up. SW2 shorts EN to GND for a manual reset.
- **Boot mode:** IO9 is pulled up by R17. SW1 pulls it low; holding it while resetting starts the serial bootloader. IO8 (R19) and IO2 (R18) are pulled high as the datasheet requires for download boot.
- **Supply decoupling:** C18 (10 uF) and C19 (100 nF) at the module.
- **J7:** six bare pads for a spring-pin programming jig: GND, 3V3, EN, IO9, TX (IO21), RX (IO20). Power the board from the jig or from USB/PWR_IN, never both.

GPIO map: IO10 servo X, IO5 servo Y, IO6 relay, IO4 servo-rail off, IO3 status LED, IO18/IO19 USB, IO20/IO21 UART pads. IO0, IO1, IO7 are spare and go to test points.


| Ref | Part | LCSC | Why it is there |
|---|---|---|---|
| C18 | 10uF 25V | C96446 | Module supply (datasheet Fig 9-1: 10uF + 0.1uF) |
| C19 | 100nF 50V | C14663 | Module supply |
| C20 | 1uF 50V | C15849 | EN RC delay: C = 1uF (datasheet) |
| J7 | POGO PROG |  | Bare pads for spring-pin jig: GND, 3V3, EN, IO9(BOOT), TX=IO21, RX=IO20 (ROM UART download). Pull EN low + IO9 low, release EN, then flash. 3V3 pad: power the board from the jig OR from USB/PWR_IN, never both. |
| R16 | 10k | C25804 | EN RC delay: R = 10k (datasheet) |
| R17 | 10k | C25804 | GPIO9 pull-up (strapping, boot select) |
| R18 | 10k | C25804 | GPIO2 pull-up (datasheet Fig 9-1) |
| R19 | 10k | C25804 | GPIO8 high for joint-download boot (datasheet Table 4-3) |
| SW1 | BOOT | C318884 | Hold while pressing RESET to enter download mode |
| SW2 | RESET | C318884 | Chip reset |
| U1 | ESP32-C3-WROOM-02U-N4 | C2926676 | ESP32-C3, 4 MB flash, U.FL antenna connector on module |

## 5. USB-C

![5. USB-C](05-usb-c.svg)

[PNG](05-usb-c.png) · [SVG](05-usb-c.svg)

USB-C connector J6 is used as a USB 2.0 device: it carries data to the ESP32's native USB (serial + JTAG, so no separate USB-serial chip) and can supply 5 V for the logic rail.

- **R25 / R26:** 5.1 kohm from CC1 and CC2 to GND tell the host that this is a sink that wants 5 V.
- **U4 USBLC6-2SC6:** ESD protection on D+ and D-.
- **VBUS** goes to Q4/Q7 (logic rail). The servo rail is not powered from USB.
- **Shell and GND pins** are tied to GND.


| Ref | Part | LCSC | Why it is there |
|---|---|---|---|
| J6 | USB-C | C165948 | USB 2.0 data + 5 V sink; native USB Serial/JTAG upload |
| R25 | 5.1k | C23186 | CC1 sink pull-down |
| R26 | 5.1k | C23186 | CC2 sink pull-down |
| U4 | USBLC6-2SC6 | C2827654 | USB ESD protection |

## 6. Servo outputs

![6. Servo outputs](06-servo-outputs.svg)

[PNG](06-servo-outputs.png) · [SVG](06-servo-outputs.svg)

Two identical channels: X (pan) on J3 and Y (tilt) on J4, both with pin order GND / V+ / signal.

- **Signal:** the ESP32's 3.3 V PWM goes through a 74AHCT1G125 buffer (U5/U6), which restores a full 5 V logic level for servos that need it, then through a 220 ohm series resistor (R9/R11) to the header. R10/R12 hold the buffer input low while the GPIO floats at boot, so servos do not twitch.
- **Buffer supply:** D10 drops about 0.3 V from V_SERVO to V_BUF so the buffer stays within its 5.5 V maximum on the 6 V setting. C23 and C24 decouple it.
- **Power switch per connector:** Q5 (X) and Q6 (Y) are high-side P-FETs between V_SERVO and the connector's V+ pin. R33/R34 pull the gates up (off). A switch of the 2-position DIP switch SW4 pulls its gate to GND (on). SW4 is rated 24 V / 25 mA and only moves gates, so servo current never flows through it.
- **Protection:** D11 (SMBJ6.5A) clamps back-EMF and regeneration spikes, which the buck converter cannot absorb. C22 is local bulk capacitance for stall and inrush current.
- **Not verified:** whether the signal buffer back-powers a servo through its signal pin while its V+ is switched off. Needs a bench measurement.


| Ref | Part | LCSC | Why it is there |
|---|---|---|---|
| C22 | 100uF 25V | C72477 | Local bulk at the servo headers (servo current steps) |
| C23 | 100nF 50V | C14663 | Buffer decoupling |
| C24 | 1uF 50V | C15849 | Buffer bulk (holds VCC through servo-rail dips) |
| D10 | B5819W | C8598 | Drops ~0.3 V: buffer VCC = 4.7 V on the 5.0 V rail (>= 4.5 V min), 5.7 V on the 6.0 V rail (0.2 V over the 5.5 V recommended, 7 V abs max) |
| D11 | SMBJ6.5A | C10206 | Clamps servo regeneration / back-EMF spikes (buck cannot sink current). 6.5 V standoff, ~7.2 V breakdown |
| J3 | SERVO X (pan) | C2937625 | THT vertical 3-pin; GND / V+ (switched by Q5 / DIP 1) / signal (JR/Futaba order) |
| J4 | SERVO Y (tilt) | C2937625 | THT vertical 3-pin; GND / V+ (switched by Q6 / DIP 2) / signal |
| Q5 | AO4407A | C16072 | Motor-power load switch for servo X: P-FET high side, source = servo rail, drain = connector V+. 12 A, Rds(on) < 17 mOhm @ Vgs -6 V, Vgs max +/-25 V (AO4407A datasheet). Off when the gate is pulled up to the source |
| Q6 | AO4407A | C16072 | Motor-power load switch for servo Y: P-FET high side, source = servo rail, drain = connector V+. 12 A, Rds(on) < 17 mOhm @ Vgs -6 V, Vgs max +/-25 V (AO4407A datasheet). Off when the gate is pulled up to the source |
| R9 | 220R | C22962 | Signal series R to the servo header (IO10 via U5) |
| R10 | 10k | C25804 | Hold signal low while GPIO floats at boot |
| R11 | 220R | C22962 | Signal series R to the servo header (IO5 via U6) |
| R12 | 10k | C25804 | Hold signal low while GPIO floats at boot |
| R33 | 100k | C25803 | Gate pull-up to source: motor power OFF unless the DIP switch pulls the gate to GND (Vgs = -5 V / -6 V, ~50 uA) |
| R34 | 100k | C25803 | Gate pull-up to source: motor power OFF unless the DIP switch pulls the gate to GND (Vgs = -5 V / -6 V, ~50 uA) |
| SW4 | MOTOR POWER: 1=X 2=Y | C367376 | Double DIP switch (25 mA / 24 V rating: signal only). Switch 1 ON = servo connector J3 powered, switch 2 ON = J4 powered. The switches pull the gates of the per-connector load switches Q5/Q6 to GND; the motor current never passes through the DIP switch |
| U5 | SN74AHCT1G125 | C7484 | Level buffer, pan. OE (pin1) tied low = enabled. VCC 4.5-5.5 V; input VIH 2.0 V (TI SN74AHCT1G125 datasheet) |
| U6 | SN74AHCT1G125 | C7484 | Level buffer, tilt |

## 7. Relay output

![7. Relay output](07-relay.svg)

[PNG](07-relay.png) · [SVG](07-relay.svg)

K1 is a Songle SRD-05VDC-SL-A (5 V coil, one normally-open contact, 10 A at 28 VDC / 125-240 VAC resistive). J5 exposes the contact as NO and COM, a dry contact that carries none of the board's power.

- **Drive:** IO6 drives Q3 (AO3400A) through R20. Q3 is a low-side switch that connects the coil to GND. A 2N7002 would drop about 0.4 V, so a logic-level FET with low Rds(on) at 2.5 V is used. R21 holds the gate low at boot, so the relay stays off.
- **Coil supply:** from V_SERVO through R27 (4.7 ohm), which gives the 70 ohm coil 4.69 V on the 5 V rail. The relay therefore only works while the servo rail is on.
- **Flyback:** D6 (1N4148W) across the coil absorbs the voltage spike when the coil turns off.
- **Indicator:** R22 and D7 light a yellow-green LED while the coil is energised.
- **Limits:** this relay output is for low-voltage DC loads (up to 28 V, 10 A). **Do not connect mains (220-240 VAC) to J5.** See the mains warning at the top of this page.


| Ref | Part | LCSC | Why it is there |
|---|---|---|---|
| D6 | 1N4148W | C81598 | Coil flyback (clamps the inductive kick; cathode on the + side) |
| D7 | yellow-green | C2289 | Lit while coil energised |
| J5 | RELAY OUT NO/COM | C474952 | KF128 24 A terminal: pin1 = NO (lower), pin2 = COM (upper). 10 A: use >= 1.5 mm2 (16 AWG) wire |
| K1 | SRD-05VDC-SL-A | C688861 | THT SPST-NO 10 A. Coil pins 2/5, contacts 1 (COM) / 3 (NO). Coil non-polarised. |
| Q3 | AO3400A | C20917 | Coil low-side switch: AO3400A Rds(on) 48 mohm @2.5 V, so full coil voltage reaches the relay (2N7002 drops ~0.4 V) |
| R20 | 100R | C22775 | Gate series. IO6 (not IO20: IO20 is the UART RX pogo pad and would chatter the relay while flashing) |
| R21 | 4.7k | C23162 | Gate pull-down: a floating/pulled-up GPIO at reset -> gate = 0.3 V < Vgs(th,min) 0.65 V, relay stays OFF during boot |
| R22 | 1k | C21190 | Relay LED, ~3 mA |
| R27 | 4.7R 1/4W | C102213 | Coil series R. Coil 70 ohm +/-10 %: 5.0 V rail -> 4.69 V (94 %), 6.0 V rail -> 5.62 V (112 %, max 120 %), dropout 4.4 V -> 4.12 V > 3.75 V pull-in |

## 8. Indicators, test points and mounting

![8. Indicators, test points and mounting](08-indicators-test.svg)

[PNG](08-indicators-test.png) · [SVG](08-indicators-test.svg)

- **D8 (green) with R23:** lit when 3V3 is present. About 2.6 mA.
- **D9 (blue) with R24:** firmware status on IO3, active high. The blue LED needs about 3 V, so the resistor is 100 ohm (about 4 mA).
- **TP1-TP8:** single-pad test points for 3V3, GND, V_SERVO, VIN_P, IO0, IO1, IO7 and the relay gate.
- **H1-H4:** M3 mounting holes in the corners (3.2 mm plain drills, no plating).


| Ref | Part | LCSC | Why it is there |
|---|---|---|---|
| D8 | green | C12624 | 3V3 present |
| D9 | blue | C2288 | Firmware status (GPIO3, active high) |
| H1 | M3 |  | M3 mounting hole (corner) |
| H2 | M3 |  | M3 mounting hole (corner) |
| H3 | M3 |  | M3 mounting hole (corner) |
| H4 | M3 |  | M3 mounting hole (corner) |
| R23 | 470R | C23179 | 3V3 LED, ~2.6 mA |
| R24 | 100R | C22775 | Blue LED needs ~3 V: (3.3-2.9)/100 = 4 mA |
| TP1 | 3V3 |  | Test point: 3.3 V rail |
| TP2 | GND |  | Test point: ground |
| TP3 | V_SERVO |  | Test point: servo rail |
| TP4 | VIN_P |  | Test point: switched input |
| TP5 | IO0 |  | Test point: spare GPIO IO0 |
| TP6 | IO1 |  | Test point: spare GPIO IO1 |
| TP7 | IO7 |  | Test point: spare GPIO IO7 |
| TP8 | RLY_G |  | Test point: relay gate (Q3) |

## Recommended input voltage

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

## Net colour key

Wires and net names in the diagrams: red = input supply (VIN_*), purple = servo rail and its switched outputs, orange = 3.3 V, teal = USB / VBUS, blue = GPIO and signals, black = ground.

Parts documented: 109 of 109 on the board (every reference in `design.py` appears exactly once).
