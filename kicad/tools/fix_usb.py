"""Post-route check (run after import_ses.py, before labels.py).
Rev C hand-routed the USB D+ connection here at fixed coordinates. Since rev D the USB-C escape (D+/D- ties, VBUS)
is drawn by gen_pcb.py relative to J6's pads, so this script only verifies that nothing is left unrouted and refuses
to add copper blindly."""
import pcbnew, os, sys
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
b = pcbnew.LoadBoard(R + "/servo-motion-controller.kicad_pcb")
conn = b.GetConnectivity(); conn.RecalculateRatsnest()
n = conn.GetUnconnectedCount(False)
if n:
    # GND pads that only reach the plane through the zones still count here (zones are added later by add_zones.py),
    # so this is a hint, not a failure: the authoritative check is the DRC run after add_zones.py.
    print(f"fix_usb: {n} unconnected item(s) before zones -- if DRC (after add_zones.py) still reports any, route them by hand")
    sys.exit(0)
print("fix_usb: all connections routed")
