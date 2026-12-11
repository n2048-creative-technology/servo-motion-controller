# Servo Motion Controller PCB (rev E, 115 x 84 mm, 2 layers, 2 oz Cu recommended)

A carrier board that turns the firmware in [`../firmware`](../firmware) into a finished, installation-ready unit:
one DC input powers an ESP32-C3 module, two hobby servos (pan / tilt) and a 10 A relay for a light.

![3D render, isometric](images/pcb-iso.png)

| Top | Bottom |
|---|---|
| ![Top view](images/pcb-top-flat.png) | ![Bottom view](images/pcb-bottom.png) |

Schematic: [PDF](images/schematic.pdf) · [SVG](images/servo-motion-controller.svg) · [PNG](images/schematic.png)

**Hardware design documentation** (block diagrams, every component explained): [`doc/README.md`](doc/README.md)

## What's on the board

| Block | Parts | Notes |
|---|---|---|
| **Power input** | J1 (5.08 mm screw terminal), F1 7 A fuse, Q8 AO4407A, D1 SMBJ12A | 5-12 V DC. Q8 is a P-FET reverse-polarity block: wrong polarity leaves the board off, nothing is damaged. TVS clamps input spikes. |
| **Main switch** | SW3 slide switch, Q1 AO4407A | SW3 only drives the gate of the high-side P-FET Q1, so it carries no load current. Slow turn-on (~7 ms) limits inrush into the bulk caps. |
| **Power pass-through** | J2 | Switched input voltage (after fuse and main switch), e.g. to chain a second board. Fixed polarity. |
| **Servo rail** | U2 TPS54560B buck, L1 7.2 µH, D2 SS54C, C8-C11, C22 | 5 A. **5.0 V default**; remove the 0 Ω jumper SJ1 for **6.0 V** (needs about 7 V at J1 at full load; recommended supply: regulated 9 V, see [doc/README.md](doc/README.md#recommended-input-voltage)) (only for 6 V-rated servos). D11 SMBJ6.5A clamps servo back-EMF. Red LED D3 = rail on. GPIO4 can switch the rail off via Q2 (pulled low = on by default). |
| **Servo outputs** | J3 (X / pan), J4 (Y / tilt), U5/U6 74AHCT1G125 buffers | 3-pin 2.54 mm headers, GND / V+ / signal (JR/Futaba order). The 3.3 V GPIO is buffered up to ~5 V logic for servos that need a higher logic-high. 10 kΩ pull-downs keep the signal low while the ESP32 boots. |
| **Motor power DIP** | SW4 (1 = X, 2 = Y), Q5/Q6 AO4407A | Cuts V+ per servo connector (e.g. to park one axis). The DIP switch only drives P-FET gates; motor current never passes through it. Signal lines stay connected. |
| **Logic rail** | U3 TPS54202 buck, Q4/Q7 AO3407A | 3.3 V, 2 A. Fed from PWR_IN *or* USB-C through two P-FET ideal diodes (no Schottky drop, no back-feed between sources). Green LED D8 = 3V3 present. |
| **MCU** | U1 ESP32-C3-WROOM-02U-N4 | 4 MB flash, **U.FL antenna connector**: an external 2.4 GHz antenna is required. BOOT (SW1) and RESET (SW2) buttons. Blue LED D9 on GPIO3 for firmware status. |
| **USB-C** | J6, U4 USBLC6-2SC6 | Native USB Serial/JTAG: flashing, serial monitor, and powering the logic for bench work (servos need PWR_IN). |
| **Programming pads** | J7 | Pogo-pin pads: GND, 3V3, EN, IO9 (BOOT), TX (IO21), RX (IO20). Power from the jig *or* from USB/PWR_IN, never both. |
| **Relay** | K1 Songle SRD-05VDC-SL-A, Q3 AO3400A, J5 | SPST-NO, 10 A at 28 VDC / 125-240 VAC resistive. The coil is fed from the **servo rail**, so the relay only works while that rail is on. Yellow-green LED D7 = coil energised. |
| **Test points / mech** | TP1-TP8, H1-H4 | 3V3, GND, V_SERVO, VIN, IO0, IO1, IO7, relay gate. Four M3 mounting holes in the corners. |

## GPIO map

| GPIO | Function | Firmware (`servo_pcb_c3` build) |
|---|---|---|
| IO10 | Servo X (pan) signal | ✅ `SERVO_X_PIN = 10` |
| IO5 | Servo Y (tilt) signal | ✅ `SERVO_Y_PIN = 5` |
| IO6 | Relay (active high) | ✅ `RELAY_PIN = 6`. Not IO20 (the XIAO wiring) because IO20 is the UART RX pad and would chatter the relay while flashing. Leave *Active low* unchecked. |
| IO4 | Servo-rail disable (high = off) | ✅ `SERVO_RAIL_OFF_PIN`, driven low (rail on) at boot |
| IO3 | Status LED (blue) | ✅ `STATUS_LED_PIN`, lit at boot |
| IO9 / IO8 / IO2 | Strapping (BOOT button / pull-ups) | — |
| IO18 / IO19 | USB D- / D+ | native USB CDC |
| IO20 / IO21 | UART0 RX / TX (J7 pads) | ROM download / log |
| IO0, IO1, IO7 | Spare, on TP5 / TP6 / TP7 | — |

## Power switches
- **SW3 (slide switch, MAIN):** general on/off for the whole board. It pulls the gate of the P-FET Q1 (high-side load switch) to GND.
- **SW4 (double DIP switch):** cuts the power line on the motor connectors. Switch 1 = servo connector J3 (X), switch 2 = J4 (Y).
  Each switch pulls the gate of its own P-FET (Q5 / Q6, AO4407A) to GND; the motor current runs through the FET, never through the DIP switch.
  Servo signal lines are unaffected; the relay coil follows the servo rail, not the DIP switches.

## Files
- `servo-motion-controller.kicad_sch/.kicad_pcb`: generated (KiCad 10). Edit the generators in `tools/`, not the files.
- `lib/`: project-local symbols, footprints and 3D models (JLCPCB/LCSC parts), so the project opens without extra libraries.
  `lib/servo_gen.kicad_sym` is written by `gen_sch.py` (symbols it renumbers or flattens); `local.pretty` holds a copy
  of the HRO USB-C footprint whose front silkscreen stops 1 mm inside the board edge.
- `production/`: Gerbers + drill (`gerbers.zip`), `BOM.csv` (LCSC numbers) and `CPL.csv` for JLCPCB, written by `tools/jlc_export.sh`.
  The CPL already carries JLC's rotation offsets (SOIC-8 / HSOP-8 +270°, SOT-23 / SOT-23-5 / SOT-23-6 +180°) and places
  pin-1-origin parts (J3, J4, K1) at their body centre. SOIC-8, U2 and Q2 were checked in JLC's placement viewer for rev D; for
  rev E the moved parts were checked again (D2 cathode on the SW side, pin 1 of Q5 / Q6 / Q8 / U2, C1 / C11 polarity).
  Still review every part there before ordering. THT parts (relay, screw terminals, headers, slide switch) are in the files for JLC's
  through-hole assembly; drop them from the CPL if you'd rather hand-solder them.
- `images/`: 3D renders (`kicad-cli pcb render`, see `tools/render.sh`), schematic PDF / SVG / PNG.
- `erc.json`, `drc.json`: latest check reports.

## Regenerate
Single source of truth: `tools/design.py` (parts, nets) and `tools/layout.py` (placement). Run from `kicad/`
(`KP` = `flatpak run --command=python3 --filesystem=home org.kicad.KiCad`; `gen_sch.py` needs host Python with `kiutils`):

```bash
PY=python3 bash tools/build.sh /path/to/freerouting-2.4.1.jar   # schematic -> board -> route -> zones -> ERC + DRC
bash tools/jlc_export.sh                     # gerbers.zip, BOM.csv, CPL.csv, schematic.pdf
bash tools/render.sh ...                     # 3D renders
```

`build.sh` runs, in order: `gen_sch.py` (schematic), `gen_pcb.py` (board, placement, USB escape copper),
`pre_route.py`, `prep.py` (net classes, `route.dsn`), Freerouting in Docker (2.x needs Java 25), `import_ses.py`,
`post_route.py` (removes dangling stubs), `labels.py` (silkscreen, reference de-overlap, GND stitching vias),
`add_zones.py`, then ERC and DRC with schematic parity. Freerouting is not deterministic: if DRC reports an unconnected
item, run it again.

`pre_route.py` lays down the copper that should not be left to an autorouter, as locked tracks that Freerouting treats
as fixed. Coordinates come from the pads, so a placement change in `layout.py` carries the copper with it:
- the whole input path J1 -> F1 -> Q8 -> Q1 -> C1/C3/C2 -> U2 VIN, 2 mm wide on the top layer (no via carries input current);
- the TPS54560B hot loop as TI's layout example shows it (datasheet sec. 10.1, fig. 57): input caps beside VIN,
  a topside ground strip from the caps to the catch-diode anode and the PowerPAD, SW -> D2 -> L1 short and wide,
  BOOT on the bottom layer so the topside ground stays whole;
- the servo rail L1 -> C8/C9/C10/C11 -> both load-switch sources, and MOT_X / MOT_Y from the drains to the headers, top layer only;
- the TPS54202 SW / VIN / GND connections (datasheet sec. 7.4), and 10 uF + 100 nF on the ESP32 module's 3V3 pin;
- the J6 -> U4 USB pair (it swaps sides once: D- hops under D+ between two vias) and U4's own GND via.
All vias are 0.3 mm drill or larger, so the board stays in JLC's standard via tier.

## Status
ERC: 0 errors, 0 warnings. DRC (with schematic parity): 0 errors, 0 warnings, 0 unconnected, 0 parity issues.
`labels.py` moves any reference designator that collides with another part, a label or the board edge; one with no
free spot is hidden on the silkscreen (it stays on the fab layer). Power paths, decoupling distances and buck loops were
measured on the routed board (all high-current nets top-layer only).
**Not bench tested. Not simulated.**

## Known limits
- Relay: 10 A at 28 VDC / 125-240 VAC resistive (Songle datasheet). **Not designed for mains (220-240 VAC): do not connect mains to J5**, see the [warning](doc/README.md). Contact clearances are too small. RLY_COM / RLY_NO traces are 3.0 mm wide on 2 oz copper (IPC-2221 asks 3.6 mm for 10 A / 10 C rise).
- Input: 5-12 V DC. Wrong polarity is blocked (board stays off), not corrected. From 5 V in the servo rail sags to about 4.3-4.5 V (the TPS54560B needs about 5.7 V in for a 5.0 V output); the 3.3 V logic rail is fine down to 4.5 V in.
- The servo buffers' behaviour while the servo rail is off (back-power) has not been checked. The relay contact pinout comes from the Songle drawing as read from the PDF, not verified on hardware.

## Revision history
- **rev E**: power layout reworked against the TI and Espressif layout guidance, power copper routed by hand
  (`pre_route.py`): every high-current net (input, servo rail, motor outputs, relay contacts) now stays on the top
  layer, where rev D sent the 7 A input through the bottom layer on single vias; the TPS54560B input caps sit at the
  VIN pin (rev D: 5-10 mm away), the catch diode and inductor next to SW, the feedback divider at FB (rev D: 15 mm away);
  the TPS54202 input cap and inductor at their pins; C18/C19 at the ESP32 module's 3V3 pin (rev D: 18 mm away);
  a GND stitching via within 4 mm of every point of the pour; servo header labels clear of R11.
- **rev D**: USB-C J6 turned 180° so the receptacle faces the board edge (rev C had it facing inward); all vias 0.3 mm drill
  or larger (rev C had 14 × 0.2 mm vias, a JLC surcharge); U3 = TPS54202DDCT (C2070672, in stock; never the TPS54202**H**,
  whose EN defaults to off); SW4 LCSC number C367376; schematic notes brought up to date; firmware env `servo_pcb_c3`.
- **rev C**: 5-12 V input with a P-FET reverse-polarity block, ideal-diode OR-ing for the logic rail.
