#!/usr/bin/env python3
"""Generate servo-motion-controller.kicad_sch from design.py (single source of truth).
Every pin gets a short wire stub + net label (netlist-by-label); sections are laid out in blocks.
Run with host python (kiutils)."""
import uuid, glob, importlib.util, os, sys, collections
from kiutils.schematic import Schematic, SchematicSymbol, Connection, Junction, NoConnect, LocalLabel, Text
from kiutils.items.schitems import GlobalLabel
from kiutils.symbol import SymbolLib
from kiutils.items.common import Position, Effects, Font, Property, PageSettings
from kiutils.items.schitems import SymbolProjectInstance, SymbolProjectPath

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, ".."))
NAME = "servo-motion-controller"
LIBDIR = glob.glob(os.path.expanduser(
    "~/.local/share/flatpak/runtime/org.kicad.KiCad.Library.Symbols/x86_64/stable/*/files/symbols"))[0]

spec = importlib.util.spec_from_file_location("design", os.path.join(HERE, "design.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)

SCH_UUID = str(uuid.uuid4())
sch = Schematic()
sch.version = "20250114"; sch.generator = "eeschema"; sch.uuid = SCH_UUID
sch.paper = PageSettings(paperSize="A0")
sch.libSymbols = []

GRID = 1.27
g = lambda v: round(round(v / GRID) * GRID, 4)
_libs, _used = {}, {}

def load_sym(lib, name):
    if lib not in _libs: _libs[lib] = SymbolLib.from_file(f"{LIBDIR}/{lib}.kicad_sym")
    for s in _libs[lib].symbols:
        if s.entryName == name: return s
    raise KeyError(f"{lib}:{name}")

GEN_LIB = "servo_gen"   # project library for symbols this script derives (renumbered / flattened); written at the end
_gen = []

def lib_symbol(lib, name, renum=None):
    """Return the symbol to embed. Symbols that are changed here (pins renumbered, or a derived symbol flattened) no
    longer match KiCad's library copy, which ERC reports (lib_symbol_mismatch / lib_symbol_issues); those are moved to
    the project library lib/servo_gen.kicad_sym, so the embedded copy and the library copy are identical."""
    import copy
    key = f"{lib}:{name}" + ("_renum" if renum else "")
    if key in _used: return _used[key]
    s = copy.deepcopy(load_sym(lib, name))
    changed = False
    if renum:
        s.entryName = name + "_" + "".join(renum.values()); changed = True
        for u in s.units:
            u.entryName = s.entryName
            for p in u.pins:
                if p.number in renum: p.number = renum[p.number]
    if s.extends and not s.units:           # flatten derived symbols (ERC resolves them badly)
        base = copy.deepcopy(load_sym(lib, s.extends))
        s.units = base.units; s.extends = None; changed = True
        for u in s.units: u.entryName = s.entryName
    s.libraryNickname = GEN_LIB if changed else lib
    if changed: _gen.append(s)
    _used[key] = s; sch.libSymbols.append(s)
    return s

def eff(h=False): return Effects(font=Font(height=1.27, width=1.27), hide=h)

def wire(a, b):
    c = Connection(type="wire"); c.points = [Position(*a), Position(*b)]; c.uuid = str(uuid.uuid4())
    sch.graphicalItems.append(c)

def label(pos, net):
    # global labels: the net keeps its plain name (a local label would become "/NET"), matching the board and the
    # net names every tools/ script uses, so schematic parity in DRC is clean
    l = GlobalLabel(); l.text = net; l.shape = "passive"; l.position = Position(pos[0], pos[1], 0); l.effects = eff()
    l.uuid = str(uuid.uuid4()); sch.globalLabels.append(l)

def noconnect(pos):
    n = NoConnect(position=Position(*pos)); n.uuid = str(uuid.uuid4()); sch.noConnects.append(n)

import math
def place(part, origin):
    lib, name = part["sym"]
    s = lib_symbol(lib, name, part.get("renum"))
    name = s.entryName; lib = s.libraryNickname
    src = s
    pins = {}
    style = min((u.styleId for u in src.units if u.unitId in (0, 1) and u.pins), default=1)
    for u in src.units:
        if u.unitId in (0, 1) and u.styleId == style:
            for p in u.pins: pins[p.number] = (p.position.X, p.position.Y, p.position.angle)
    x0, y0 = g(origin[0]), g(origin[1])
    sym = SchematicSymbol()
    sym.libraryNickname = lib; sym.entryName = name; sym.libName = f"{lib}:{name}"
    sym.position = Position(x0, y0, 0); sym.unit = 1; sym.inBom = bool(part["lcsc"]); sym.onBoard = True   # no LCSC = test pad / hole
    sym.uuid = str(uuid.uuid4())
    props = [Property(key="Reference", value=part["ref"], position=Position(x0 + 2.54, y0 - 6.35, 0), effects=eff()),
             Property(key="Value", value=part["value"], position=Position(x0 + 2.54, y0 - 3.81, 0), effects=eff()),
             Property(key="Footprint", value=part["fp"], position=Position(x0, y0, 0), effects=eff(True))]
    if part["lcsc"]:
        props.append(Property(key="LCSC", value=part["lcsc"], position=Position(x0, y0, 0), effects=eff(True)))
    if part["mpn"] or part["lcsc"]:
        props.append(Property(key="MPN", value=part["mpn"] or part["value"], position=Position(x0, y0, 0), effects=eff(True)))
    if part["note"]:
        props.append(Property(key="Note", value=part["note"], position=Position(x0, y0, 0), effects=eff(True)))
    sym.properties = props
    sym.pins = {n: str(uuid.uuid4()) for n in pins}
    inst = SymbolProjectInstance(name=NAME)
    inst.paths = [SymbolProjectPath(sheetInstancePath=f"/{SCH_UUID}", reference=part["ref"], unit=1)]
    sym.instances = [inst]
    sch.schematicSymbols.append(sym)
    # wire stubs + labels, one per unique pin position
    bypos = collections.defaultdict(set)
    for num, (lx, ly, ang) in pins.items():
        pp = (g(x0 + lx), g(y0 - ly))
        net = part["pins"].get(num)
        if (part["ref"], num) in D.NOCONNECT:
            noconnect(pp); continue
        if net is None: continue
        bypos[pp].add(net)
        a = math.radians(ang)
        out = (-round(math.cos(a)), round(math.sin(a)))        # outward direction in sheet coords
        part.setdefault("_stub", {})[pp] = (net, out)
    for pp, (net, out) in part.get("_stub", {}).items():
        assert len(bypos[pp]) == 1, (part["ref"], pp, bypos[pp])
        a2 = (g(pp[0] + out[0] * 5.08), g(pp[1] + out[1] * 5.08))
        wire(pp, a2); label(a2, net)
    return pins

# ------------------------------------------------------------------ layout
# Every functional block gets a framed, titled area; parts are packed by their real extents (pins + net-label stubs +
# reference text), so nothing overlaps. Blocks follow the signal flow: power in -> rails -> MCU -> loads.
from kiutils.items.schitems import Rectangle
from kiutils.items.common import Stroke, Fill, Justify
SECTIONS = {   # name: (grid row, grid col, max width mm, title, one-line purpose)
    "POWER IN":   (0, 0, 190, "1  POWER INPUT", "5-12 V DC in: fuse, reverse-polarity FET, TVS, main switch, bulk caps, pass-through"),
    "SERVO BUCK": (0, 1, 230, "2  SERVO RAIL", "TPS54560B buck: 5.0 V / 5 A (6.0 V without SJ1), IO4 can switch it off"),
    "SERVO OUT":  (0, 2, 230, "3  SERVO OUTPUTS", "2 servo headers: buffered signal, switched power (SW4), back-EMF clamp"),
    "3V3 BUCK":   (1, 0, 190, "4  LOGIC RAIL 3.3 V", "TPS54202 buck, fed from PWR_IN or USB through ideal-diode P-FETs"),
    "MCU":        (1, 1, 230, "5  MCU", "ESP32-C3 module, reset/boot circuit, decoupling, pogo programming pads"),
    "RELAY":      (1, 2, 230, "6  RELAY OUTPUT", "10 A dry contact driven from IO6 (low-side N-FET, flyback diode, LED)"),
    "USB":        (2, 0, 190, "7  USB-C", "data + 5 V sink, CC pull-downs, ESD protection"),
    "LEDS":       (2, 1, 150, "8  INDICATORS", "3V3-present and firmware-status LEDs"),
    "TEST":       (2, 2, 150, "9  TEST POINTS", "3V3, GND, V_SERVO, VIN_P, IO0, IO1, IO7, relay gate"),
    "MECH":       (2, 3, 120, "10 MOUNTING", "four M3 holes"),
}
def extent(part):
    """(x0, y0, x1, y1) relative to the placement origin in sheet coords, including net-label stubs and the ref/value text"""
    lib, name = part["sym"]; s = lib_symbol(lib, name, part.get("renum"))
    style = min((u.styleId for u in s.units if u.unitId in (0, 1) and u.pins), default=1)
    xs, ys = [0.0, 24.0], [-8.0, 0.0]
    for u in s.units:
        if u.unitId in (0, 1) and u.styleId == style:
            for pn in u.pins:
                if part["pins"].get(pn.number) is None and (part["ref"], pn.number) not in D.NOCONNECT: continue
                x, y = pn.position.X, -pn.position.Y; ang = pn.position.angle % 360
                if ang in (0, 180): xs += [x - 9 if ang == 0 else x + 9, x + (-22 if ang == 0 else 22)]; ys += [y - 3, y + 3]
                else: xs += [x - 10, x + 10]; ys += [y + (9 if ang == 90 else -9)]
                xs.append(x); ys.append(y)
    for u in s.units:                                           # symbol body graphics
        for gi in list(getattr(u, "rectangles", [])):
            xs += [gi.start.X, gi.end.X]; ys += [-gi.start.Y, -gi.end.Y]
        for gi in list(getattr(u, "circles", [])): xs += [gi.center.X - gi.radius, gi.center.X + gi.radius]; ys += [-gi.center.Y - gi.radius, -gi.center.Y + gi.radius]
        for gi in list(getattr(u, "polylines", [])):
            for pt in gi.points: xs.append(pt.X); ys.append(-pt.Y)
    return min(xs), min(ys), max(xs), max(ys)

def pack(parts, maxw):
    """shelf packing; returns {ref: (x, y)} origins relative to the section's top-left corner and (w, h)"""
    items = sorted(parts, key=lambda p: -(extent(p)[3] - extent(p)[1]) * (extent(p)[2] - extent(p)[0]))
    pos, x, y, rowh, w = {}, 0.0, 0.0, 0.0, 0.0
    for p in items:
        x0, y0, x1, y1 = extent(p); cw, ch = x1 - x0 + 4, y1 - y0 + 6
        if x > 0 and x + cw > maxw: x, y, rowh = 0.0, y + rowh, 0.0
        pos[p["ref"]] = (x - x0 + 2, y - y0 + 3); x += cw; rowh = max(rowh, ch); w = max(w, x)
    return pos, (w, y + rowh)

NOTES = {
 "SERVO BUCK": ("Output 5.0 V: Vout = 0.8 x (1 + R2 / R3) with R2 = 53.6k, R3 = 10.2k (SJ1 shorts R28). Open SJ1: top leg 66.6k -> 6.0 V. "
                "400 kHz from R4. Compensation R5 / C6 / C7 per TI Fig. 32. Input 5-12 V; below about 5.7 V in, the rail runs in dropout. Servo max 5 A. Q2 (IO4 high) turns the rail off."),
 "3V3 BUCK": ("TPS54202 (28 V max); EN floating = on; never fit the TPS54202H. L = 10 uH, R13 = 100k, R14 = 22.1k, C21 = 56 pF, Cout 44 uF. "
              "Q4 / Q7 are ideal diodes: the MCU runs from USB alone, and USB never back-feeds PWR_IN."),
 "MCU": ("ESP32-C3-WROOM-02U with U.FL connector: an external 2.4 GHz antenna is required. EN: 10k / 1 uF. GPIO9 boot pull-up + BOOT button; GPIO8 and GPIO2 pulled high. "
         "Native USB D-/D+ on GPIO18/19. IO10 = servo X, IO5 = servo Y, IO6 = relay, IO4 = servo-rail off, IO3 = status LED."),
 "RELAY": ("SRD-05VDC-SL-A (5 V coil) fed from the servo rail through R27, switched by AO3400A Q3, flyback 1N4148W. "
           "J5 = NO / COM, 10 A at 28 VDC resistive. NOT for mains loads: use an external SSR or contactor for those."),
}
def wrap(s, n):
    out, line = [], ""
    for w_ in s.split():
        if len(line) + len(w_) + 1 > n: out.append(line); line = w_
        else: line = (line + " " + w_).strip()
    return out + ([line] if line else [])

lay = {}
for sec, (row, col, maxw, title, purpose) in SECTIONS.items():
    parts = [p for p in D.PARTS if p["sec"] == sec]
    pos, (w, h) = pack(parts, maxw - 10)
    sw = max(w, 60) + 10
    if sec in NOTES: sw = max(sw, 110)
    nl = wrap(NOTES.get(sec, ""), int((sw - 8) / 1.02)) if sec in NOTES else []
    lay[sec] = dict(pos=pos, w=sw, h=h + 26 + (len(nl) * 3.2 + 6 if nl else 0), notes=nl, parts=parts, body_h=h)
GAP = 14; rowy, ys_ = {}, 25.0
for r in range(3):
    secs = [s for s, v in SECTIONS.items() if v[0] == r]
    rowy[r] = ys_; ys_ += max(lay[s]["h"] for s in secs) + GAP + 6
for r in range(3):
    secs = sorted([s for s, v in SECTIONS.items() if v[0] == r], key=lambda s: SECTIONS[s][1]); x = 15.0
    for s in secs: lay[s]["x"], lay[s]["y"] = x, rowy[r]; x += lay[s]["w"] + GAP
total_w = max(lay[s]["x"] + lay[s]["w"] for s in lay) + 15; total_h = ys_ + 25
for pname, (pw, ph) in (("A3", (420, 297)), ("A2", (594, 420)), ("A1", (841, 594)), ("A0", (1189, 841))):
    if total_w <= pw and total_h <= ph: sch.paper = PageSettings(paperSize=pname); break
else: sch.paper = PageSettings(paperSize="A0")

def put_text(txt, x, y, h=1.27, bold=False):
    t_ = Text(); t_.text = txt; t_.position = Position(x, y, 0)
    t_.effects = Effects(font=Font(height=h, width=h, bold=bold), justify=Justify(horizontally="left")); t_.uuid = str(uuid.uuid4()); sch.texts.append(t_)

for sec, L in lay.items():
    row, col, maxw, title, purpose = SECTIONS[sec]
    x0, y0 = L["x"], L["y"]
    rc = Rectangle(); rc.start = Position(x0, y0); rc.end = Position(x0 + L["w"], y0 + L["h"])
    rc.stroke = Stroke(width=0.25, type="dash"); rc.fill = Fill(type="none"); rc.uuid = str(uuid.uuid4()); sch.shapes.append(rc)
    put_text(title, x0 + 3, y0 + 6, 3.5, True)
    put_text(purpose, x0 + 3, y0 + 11.5, 1.27)
    for p in L["parts"]:
        px, py = L["pos"][p["ref"]]; place(p, (x0 + 3 + px, y0 + 18 + py))
    for i, ln in enumerate(L["notes"]): put_text(ln, x0 + 3, y0 + 18 + L["body_h"] + 6 + i * 3.2, 1.27)

# power flags so ERC sees the rails as driven (one row below the blocks, labelled)
low = max(s_.position.Y for s_ in sch.schematicSymbols) + 40; total_h = max(total_h, low + 20)
put_text("ERC helper flags (no hardware): mark the rails as driven so ERC does not warn", 15, low - 8, 1.27)
for i, net in enumerate(D.PWR_FLAG_NETS):
    fl = {"ref": f"#FLG{i+1}", "sym": ("power", "PWR_FLAG"), "fp": "", "value": "PWR_FLAG", "lcsc": None, "mpn": None,
          "note": "", "pins": {"1": net}}
    place(fl, (20 + i * 30, low))

for pname, (pw, ph) in (("A3", (420, 297)), ("A2", (594, 420)), ("A1", (841, 594)), ("A0", (1189, 841))):
    if total_w <= pw and low + 20 <= ph: sch.paper = PageSettings(paperSize=pname); break
else: sch.paper = PageSettings(paperSize="A0")
sch.to_file(f"{OUT}/{NAME}.kicad_sch")

# project library with the derived symbols, and its sym-lib-table entry
import copy
gl = SymbolLib(); gl.version = "20241209"; gl.generator = "kicad_symbol_editor"
for s in _gen:
    c = copy.deepcopy(s); c.libraryNickname = None; gl.symbols.append(c)
gl.to_file(f"{OUT}/lib/{GEN_LIB}.kicad_sym")
tbl = f"{OUT}/sym-lib-table"; t = open(tbl).read()
if f'(name "{GEN_LIB}")' not in t:
    t = t.rstrip().rstrip(")") + f'  (lib (name "{GEN_LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/lib/{GEN_LIB}.kicad_sym")(options "")(descr "Symbols derived by tools/gen_sch.py (generated)"))\n)\n'
    open(tbl, "w").write(t)
print("derived symbols ->", f"lib/{GEN_LIB}.kicad_sym:", ", ".join(s.entryName for s in _gen))
print("schematic written:", f"{OUT}/{NAME}.kicad_sch", "symbols:", len(sch.schematicSymbols), "labels:", len(sch.globalLabels))
