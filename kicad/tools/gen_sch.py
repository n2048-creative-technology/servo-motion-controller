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
SECTIONS = ["POWER IN", "SERVO BUCK", "SERVO OUT", "3V3 BUCK", "MCU", "LEDS", "USB", "RELAY", "TEST", "MECH"]
COLS = {"POWER IN": 0, "3V3 BUCK": 0, "USB": 0, "SERVO BUCK": 1, "MCU": 1, "RELAY": 1, "SERVO OUT": 2, "LEDS": 2, "TEST": 2, "MECH": 2}
ORIGIN = {}
_y = {0: 40, 1: 40, 2: 40}
for sec in SECTIONS:
    parts = [p for p in D.PARTS if p["sec"] == sec]
    nbig = len([p for p in parts if len(p["pins"]) >= 5]); nsmall = len(parts) - nbig
    c = COLS[sec]
    ORIGIN[sec] = (30 + c * 175, _y[c])
    _y[c] += 20 + nbig * 56 + ((nsmall + 4) // 5) * 28 + 30
for sec in SECTIONS:
    parts = [p for p in D.PARTS if p["sec"] == sec]
    ox, oy = ORIGIN[sec]
    t = Text(); t.text = sec; t.position = Position(ox, oy - 10, 0); t.effects = Effects(font=Font(height=3, width=3)); t.uuid = str(uuid.uuid4())
    sch.texts.append(t)
    big = [p for p in parts if len(p["pins"]) >= 5]
    small = [p for p in parts if len(p["pins"]) < 5]
    y = oy
    for p in big:
        place(p, (ox + 22, y + 22)); y += 56
    for i, p in enumerate(small):
        place(p, (ox + (i % 5) * 26, y + 8 + (i // 5) * 28))

# power flags so ERC sees the rails as driven
for i, net in enumerate(D.PWR_FLAG_NETS):
    fl = {"ref": f"#FLG{i+1}", "sym": ("power", "PWR_FLAG"), "fp": "", "value": "PWR_FLAG", "lcsc": None, "mpn": None,
          "note": "", "pins": {"1": net}}
    place(fl, (30 + i * 30, max(_y.values()) + 20))

# design notes
notes = [
 ("SERVO RAIL: TPS54560B 400 kHz, 5.0 V default (R2 53.6k + R28 13k, SJ1 0R fitted shorts R28); open SJ1 -> 6.0 V. "
  "Input 5-12 V; below ~5.7 V in the rail runs in dropout. Servo max 5 A. Compensation R5/C6/C7 per TI Fig.32. Q2 (IO4 high) turns the rail off.", (170, 12)),
 ("3V3 LOGIC: TPS54202 (28 V max, EN floating = on; never fit TPS54202H). L=10 uH, R13=100k, R14=22.1k, C21=56 pF, Cout 44 uF. "
  "Fed from VIN_P or USB VBUS through AO3407A ideal diodes Q7/Q4, so the MCU runs from USB alone.", (30, 150)),
 ("MCU: ESP32-C3-WROOM-02U (U.FL connector: external 2.4 GHz antenna required). EN: 10k/1uF. "
  "GPIO9 boot pull-up + BOOT button; GPIO8 and GPIO2 pulled high. Native USB D-/D+ on GPIO18/19. "
  "IO10 = servo X, IO5 = servo Y, IO6 = relay, IO4 = servo-rail off, IO3 = status LED (firmware env servo_pcb_c3).", (170, 150)),
 ("RELAY: SRD-05VDC-SL-A (5 V coil) fed from the servo rail through R27, switched by AO3400A Q3, flyback 1N4148W. "
  "J5 = NO/COM, 10 A @ 28 VDC resistive. NOT for mains loads - use an external SSR/contactor for those.", (170, 280)),
]
for txt, (x, y) in notes:
    t = Text(); t.text = txt; t.position = Position(x, y, 0); t.effects = eff(); t.uuid = str(uuid.uuid4()); sch.texts.append(t)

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
