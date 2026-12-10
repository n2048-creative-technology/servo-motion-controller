# Servo Motion Controller PCB (rev A, 115 x 84 mm, 2 layers, 2 oz Cu recommended)

ESP32-C3-WROOM-02U, 2 hobby-servo outputs (5.0 V default / 6.0 V via SJ1), 10 A relay (Songle SRD-05VDC-SL-A),
5-12 V input with fuse/reverse/TVS protection, USB-C (native USB), UART pogo pads (J7), BOOT/RESET.

Regenerate: `tools/gen_sch.py` -> `tools/gen_pcb.py` -> `tools/prep.py` -> Freerouting -> `tools/import_ses.py` -> `tools/fix_route.py` -> `tools/add_zones.py`.
Single source of truth: `tools/design.py`. Outputs: `production/` (Gerbers, BOM.csv, CPL.csv), `images/`.

Status: ERC 0 errors, DRC 0 electrical errors, 0 unconnected. Cosmetic silkscreen warnings remain. NOT bench tested.
NOT bench tested. Relay 10 A is for resistive DC <= 28 V; not suitable for mains as laid out.
THT parts (relay, terminals, headers, bulk caps) are hand-soldered; CPL lists them too - drop them for SMT-only assembly.
