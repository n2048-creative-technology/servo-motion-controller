# Servo Motion Controller PCB (rev B, 115 x 84 mm, 2 layers, 2 oz Cu recommended)

ESP32-C3-WROOM-02U, 2 hobby-servo outputs (5.0 V default / 6.0 V via SJ1) with a per-connector motor-power switch,
10 A relay (Songle SRD-05VDC-SL-A), 5-12 V DC input (P-FET reverse-polarity block, 7 A fuse), USB-C (native USB),
UART pogo pads (J7), BOOT / RESET buttons, general ON/OFF slide switch.

## Power switches
- **SW3 (slide switch, MAIN):** general on/off for the whole board. It pulls the gate of the P-FET Q1 (high-side load switch) to GND.
- **SW4 (double DIP switch):** cuts the power line on the motor connectors. Switch 1 = servo connector J3 (X), switch 2 = J4 (Y).
  Each switch pulls the gate of its own P-FET (Q5 / Q6, AO4407A) to GND; the motor current runs through the FET, never through the DIP switch.
  Servo signal lines are unaffected; the relay coil follows the servo rail, not the DIP switches.

## Files
- `servo-motion-controller.kicad_sch/.kicad_pcb`: generated. Edit the generators in `tools/`, not the files.
- `production/`: Gerbers (`gerbers.zip`), `BOM.csv` (LCSC numbers), `CPL.csv`. THT parts (relay, terminals, headers, GBU806, slide switch, bulk caps) are hand-soldered; drop them from the CPL for SMT-only assembly.
- `images/`: renders, schematic PDF.

## Regenerate
`tools/gen_sch.py` -> `tools/gen_pcb.py` -> `tools/prep.py` -> Freerouting (about 8 min) -> `tools/import_ses.py` -> `tools/fix_usb.py` -> `tools/labels.py` -> `tools/add_zones.py` -> DRC.
Single source of truth: `tools/design.py` (parts, nets) and `tools/layout.py` (placement).

## Status
ERC 0 errors. DRC 0 electrical errors, 0 unconnected. About 25 cosmetic silkscreen warnings remain.
**Not bench tested. Not simulated.**

## Known limits
- Relay: 10 A at 28 VDC / 125-240 VAC resistive (Songle datasheet). Not designed for mains: contact clearances are too small. RLY_COM / RLY_NO traces are 3.0 mm wide on 2 oz copper (IPC-2221 asks 3.6 mm for 10 A / 10 C rise).
- Input: 5-12 V DC. Wrong polarity is blocked (board stays off), not corrected. From 5 V in the servo rail sags to about 4.3-4.5 V (the TPS54560B needs about 5.7 V in for a 5.0 V output); the 3.3 V logic rail is fine down to 4.5 V in.
- The servo buffers' behaviour while the servo rail is off (back-power) has not been checked. The relay contact pinout comes from the Songle drawing as read from the PDF, not verified on hardware.
