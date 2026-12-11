"""Tiny schematic-drawing library for kicad/doc (SVG output, no dependencies) with a built-in netlist check.

Every terminal you draw declares the net it sits on; `verify()` checks the drawing against tools/design.py (the single source of truth
for the real KiCad netlist):
  * each declared pin/net pair must exist in design.py,
  * all terminals joined by drawn wire (or by a net flag of the same name) must carry the same net,
  * every connected pin of every part listed for the block must be drawn,
  * a net that is split over several wire groups must carry a flag in each group (so the reader can follow it).
A drawing that disagrees with the netlist raises an error instead of being written.
"""
import math, html, collections

PALETTE = [("GND", "#222222"), ("VIN", "#c0392b"), ("V_SERVO", "#8e44ad"), ("MOT_", "#8e44ad"), ("V_BUF", "#8e44ad"), ("V_RLY", "#8e44ad"),
           ("RLY_", "#a04000"), ("3V3", "#d35400"), ("VBUS", "#16a085"), ("IO", "#1f5fa8"), ("SERVO_", "#1f5fa8"), ("USB", "#16a085")]
def col(net):
    for k, c in PALETTE:
        if net and net.startswith(k): return c
    return "#333333"

class Dia:
    def __init__(self, D, title):
        self.D = D; self.title = title; self.P = {p["ref"]: p for p in D.PARTS}
        self.svg = []; self.segs = []; self.terms = []; self.flags = []; self.drawn = collections.defaultdict(set); self.bb = [1e9, 1e9, -1e9, -1e9]
        self.refs = set()

    # ---------------------------------------------------------------- low level
    def _bb(self, x, y):
        b = self.bb; b[0] = min(b[0], x); b[1] = min(b[1], y); b[2] = max(b[2], x); b[3] = max(b[3], y)
    def line(self, pts, w=1.6, c="#222", dash=None, fill="none"):
        for p in pts: self._bb(*p)
        d = " ".join(("M" if i == 0 else "L") + f"{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
        self.svg.append(f'<path d="{d}" stroke="{c}" stroke-width="{w}" fill="{fill}" stroke-linecap="round" stroke-linejoin="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def poly(self, pts, c="#222", fill="#222", w=1.4):
        for p in pts: self._bb(*p)
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.svg.append(f'<polygon points="{d}" stroke="{c}" stroke-width="{w}" fill="{fill}" stroke-linejoin="round"/>')
    def rect(self, x, y, w, h, c="#222", fill="none", sw=1.6, rx=0, dash=None):
        self._bb(x, y); self._bb(x + w, y + h)
        self.svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" stroke="{c}" stroke-width="{sw}" fill="{fill}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def dot(self, x, y, r=2.6, c="#222"):
        self._bb(x - r, y - r); self._bb(x + r, y + r)
        self.svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}"/>')
    def circ(self, x, y, r, c="#222", fill="#fff", sw=1.4):
        self._bb(x - r, y - r); self._bb(x + r, y + r)
        self.svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{c}" stroke-width="{sw}"/>')
    def text(self, x, y, s, size=11, anchor="middle", weight="normal", c="#111", style="normal", box=False):
        w = len(s) * size * 0.58
        x0 = x - (w / 2 if anchor == "middle" else (0 if anchor == "start" else w))
        self._bb(x0, y - size); self._bb(x0 + w, y + size * 0.3)
        self.svg.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{c}" font-style="{style}" font-family="DejaVu Sans, Arial, sans-serif">{html.escape(s)}</text>')
    def label(self, x, y, ref, val, anchor="start", dy=0):
        """ref (bold) + value (grey) on two lines"""
        self.text(x, y + dy, ref, 12, anchor, "bold")
        if val: self.text(x, y + dy + 13, val, 10.5, anchor, c="#555")

    # ---------------------------------------------------------------- netlist bookkeeping
    def _expect(self, ref, role):
        """net that design.py puts on `role` of part `ref`: returns (pins, net)"""
        p = self.P[ref]; pins = p["pins"]
        sym = p["sym"][1]
        if role in pins: return [role], pins[role]                              # raw pin number / name
        if role in ("S", "G", "D"):
            if "4" in pins and "8" in pins:                                       # SOIC-8 FET: S=1-3, G=4, D=5-8
                grp = {"S": ["1", "2", "3"], "G": ["4"], "D": ["5", "6", "7", "8"]}[role]
            else: grp = {"G": ["1"], "S": ["2"], "D": ["3"]}[role]                # SOT-23: G1 S2 D3
            nets = {pins[g] for g in grp}
            assert len(nets) == 1, (ref, role, nets)
            return grp, nets.pop()
        if role in ("K", "A"):
            if sym in ("LED", "D", "D_Schottky", "D_Zener"): pn = "1" if role == "K" else "2"
            return [pn], pins[pn]
        if role in ("+", "-") and sym == "C_Polarized": pn = "1" if role == "+" else "2"; return [pn], pins[pn]
        raise KeyError((ref, role))

    def termn(self, ref, pins, pt, net):
        """one drawn point standing for several pins that all sit on `net` (e.g. the 4 GND pins of a USB-C shell)"""
        for pn in pins:
            assert self.P[ref]["pins"][pn] == net, f"{ref}.{pn} is on {self.P[ref]['pins'][pn]!r}, drawing says {net!r}"
        self.terms.append(dict(ref=ref, role="/".join(pins), pt=self._k(pt), net=net)); self.refs.add(ref)
        for pn in pins: self.drawn[ref].add(pn)
    def term(self, ref, role, pt, net):
        pins, exp = self._expect(ref, role)
        if exp != net: raise AssertionError(f"{ref}.{role} is on net {exp!r} in design.py but the drawing says {net!r}")
        self.terms.append(dict(ref=ref, role=role, pt=self._k(pt), net=net)); self.refs.add(ref)
        for pn in pins: self.drawn[ref].add(pn)
        return pt
    @staticmethod
    def _k(p): return (round(p[0], 1), round(p[1], 1))
    def wire(self, *pts, net=None, w=1.8):
        c = col(net) if net else "#222"
        self.line(list(pts), w=w, c=c)
        for a, b in zip(pts, pts[1:]): self.segs.append((self._k(a), self._k(b)))
    def junction(self, x, y, net=None): self.dot(x, y, 2.8, col(net) if net else "#222")
    def flag(self, x, y, name, side="r", c=None, size=10.5, length=14):
        """net flag (like a KiCad net label): stub + name; joins every group carrying the same name"""
        c = c or col(name); dx = {"r": 1, "l": -1}.get(side, 0); dy = {"u": -1, "d": 1}.get(side, 0)
        x2, y2 = x + dx * length, y + dy * length
        self.wire((x, y), (x2, y2), net=name, w=1.4)
        if dx: self.text(x2 + dx * 3, y2 + 3.5, name, size, "start" if dx > 0 else "end", "bold", c)
        else: self.text(x2, y2 + (-4 if dy < 0 else 12), name, size, "middle", "bold", c)
        self.flags.append((self._k((x, y)), name))
    def gnd(self, x, y):
        """ground symbol hanging below (x, y)"""
        self.wire((x, y), (x, y + 8), net="GND", w=1.6)
        self.line([(x - 9, y + 8), (x + 9, y + 8)], 1.8); self.line([(x - 5.5, y + 12.5), (x + 5.5, y + 12.5)], 1.8); self.line([(x - 2, y + 17), (x + 2, y + 17)], 1.8)
        self.flags.append((self._k((x, y)), "GND"))

    # ---------------------------------------------------------------- symbol frame
    def _T(self, ox, oy, rot="v", flip=False):
        def f(p):
            x, y = p
            if flip: x = -x
            if rot == "h": x, y = y, -x
            elif rot == "l": x, y = -y, x
            elif rot == "u": x, y = -x, -y
            return (ox + x, oy + y)
        return f

    def _two(self, ref, val, ox, oy, rot, flip, draw, roles, nets, lab, lead=25):
        f = self._T(ox, oy, rot, flip); draw(f)
        pa, pb = f((0, -lead)), f((0, lead))
        self.term(ref, roles[0], pa, nets[0]); self.term(ref, roles[1], pb, nets[1])
        if lab is not False:
            lx, ly, anc = lab if lab else ((ox + 14, oy - 3, "start") if rot == "v" else (ox, oy - 18, "middle"))
            self.label(lx, ly, ref, val, anc)
        return dict(a=pa, b=pb)

    def _val(self, ref): return self.P[ref]["value"]

    def res(self, ref, ox, oy, a, b, rot="v", flip=False, lab=None, val=None):
        def d(f):
            self.line([f((0, -25)), f((0, -13))], c=col(a)); self.line([f((0, 13)), f((0, 25))], c=col(b))
            p = [f((-6, -13)), f((6, -13)), f((6, 13)), f((-6, 13)), f((-6, -13))]; self.line(p, 1.6)
        return self._two(ref, val or self._val(ref), ox, oy, rot, flip, d, ("1", "2"), (a, b), lab) if self._chk2(ref, a, b) else None
    def _chk2(self, ref, a, b):
        pins = self.P[ref]["pins"]
        assert {pins["1"], pins["2"]} == {a, b} or (pins["1"] == pins["2"] == a == b), f"{ref}: design.py has {pins}, drawing says {a},{b}"
        return True
    def _two_nonpolar(self, ref, ox, oy, a, b, rot, flip, draw, lab, val):
        pins = self.P[ref]["pins"]; assert {pins["1"], pins["2"]} == {a, b}, f"{ref}: design.py has {pins}, drawing says {a},{b}"
        r1, r2 = ("1", "2") if pins["1"] == a else ("2", "1")
        return self._two(ref, val or self._val(ref), ox, oy, rot, flip, draw, (r1, r2), (a, b), lab)
    def R(self, ref, ox, oy, a, b, rot="v", flip=False, lab=None, val=None):
        def d(f):
            self.line([f((0, -25)), f((0, -13))], c=col(a)); self.line([f((0, 13)), f((0, 25))], c=col(b))
            self.line([f((-6, -13)), f((6, -13)), f((6, 13)), f((-6, 13)), f((-6, -13))], 1.6)
        return self._two_nonpolar(ref, ox, oy, a, b, rot, flip, d, lab, val)
    def C(self, ref, ox, oy, a, b, rot="v", flip=False, lab=None, val=None):
        pins = self.P[ref]["pins"]; pol = self.P[ref]["sym"][1] == "C_Polarized"
        def d(f):
            self.line([f((0, -25)), f((0, -3.5))], c=col(a)); self.line([f((0, 3.5)), f((0, 25))], c=col(b))
            self.line([f((-10, -3.5)), f((10, -3.5))], 2.2); self.line([f((-10, 3.5)), f((10, 3.5))], 2.2)
            if pol: x, y = f((-14, -10)); self.text(x, y + 4, "+", 12, "middle", "bold")
        if pol:   # a must be the + side
            assert pins["1"] == a and pins["2"] == b, f"{ref}: polarized cap, + is {pins['1']}, drawing says {a}"
            return self._two(ref, val or self._val(ref), ox, oy, rot, flip, d, ("+", "-"), (a, b), lab)
        return self._two_nonpolar(ref, ox, oy, a, b, rot, flip, d, lab, val)
    def L(self, ref, ox, oy, a, b, rot="v", flip=False, lab=None, val=None):
        def d(f):
            self.line([f((0, -25)), f((0, -16))], c=col(a)); self.line([f((0, 16)), f((0, 25))], c=col(b))
            pts = []
            for k in range(4):
                for t in range(0, 13):
                    ang = math.pi * t / 12; pts.append(f((5 * math.sin(ang), -16 + 8 * k + 4 - 4 * math.cos(ang))))
            self.line(pts, 1.8)
        return self._two_nonpolar(ref, ox, oy, a, b, rot, flip, d, lab, val)
    def F(self, ref, ox, oy, a, b, rot="v", flip=False, lab=None, val=None):
        def d(f):
            self.line([f((0, -25)), f((0, -13))], c=col(a)); self.line([f((0, 13)), f((0, 25))], c=col(b))
            self.line([f((-5, -13)), f((5, -13)), f((5, 13)), f((-5, 13)), f((-5, -13))], 1.6); self.line([f((0, -13)), f((0, 13))], 1.2)
        return self._two_nonpolar(ref, ox, oy, a, b, rot, flip, d, lab, val)
    def Dio(self, ref, ox, oy, anode, cathode, kind="d", rot="v", flip=False, lab=None, val=None):
        """anode at the top (rot v) / left (rot h); kind d | schottky | tvs | led"""
        def d(f):
            self.line([f((0, -25)), f((0, -7))], c=col(anode)); self.line([f((0, 7)), f((0, 25))], c=col(cathode))
            self.poly([f((-8, -7)), f((8, -7)), f((0, 7))], fill="#fff", w=1.6)
            if kind == "schottky": self.line([f((-9, 3.5)), f((-9, 7)), f((9, 7)), f((9, 10.5))], 1.8)
            elif kind == "tvs": self.line([f((-9, 10)), f((-9, 7)), f((9, 7)), f((9, 4))], 1.8)
            else: self.line([f((-9, 7)), f((9, 7))], 1.8)
            if kind == "led":
                for dy in (-4, 3):
                    a, b = f((10, dy)), f((19, dy - 8)); self.line([a, b], 1.4); 
                    ux, uy = b[0] - a[0], b[1] - a[1]; n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
                    self.poly([b, (b[0] - 5 * ux + 2.5 * uy, b[1] - 5 * uy - 2.5 * ux), (b[0] - 5 * ux - 2.5 * uy, b[1] - 5 * uy + 2.5 * ux)], w=0.6)
        role = ("A", "K")
        assert self.P[ref]["pins"][("2" if ref else "2")] == anode and self.P[ref]["pins"]["1"] == cathode, f"{ref}: anode/cathode mismatch vs design.py"
        return self._two(ref, val or self._val(ref), ox, oy, rot, flip, d, role, (anode, cathode), lab)

    def Fet(self, ref, ox, oy, kind, g, s, d_, rot="v", flip=False, lab=None, bodydiode=True, val=None):
        """kind 'p' (source on top) or 'n' (drain on top); rot 'h' lays it down (top -> left, gate below)"""
        f = self._T(ox, oy, rot, flip)
        top, bot = ("S", "D") if kind == "p" else ("D", "S")
        nets = {"G": g, "S": s, "D": d_}
        self.line([f((-30, 0)), f((-11, 0))], c=col(g)); self.line([f((-11, -11)), f((-11, 11))], 2.2)
        for y in (-12, -2.5, 8.5): self.line([f((-6, y)), f((-6, y + 3.5 + (3 if y < 0 else 0)))], 2.2) if False else None
        self.line([f((-6, -13)), f((-6, -6))], 2.2); self.line([f((-6, -3)), f((-6, 3))], 2.2); self.line([f((-6, 6)), f((-6, 13))], 2.2)
        self.line([f((0, -25)), f((0, -10)), f((-6, -10))], c=col(nets[top])); self.line([f((0, 25)), f((0, 10)), f((-6, 10))], c=col(nets[bot]))
        sy = -1 if kind == "p" else 1                                            # body/source connection on the source side
        self.line([f((-6, 0)), f((0, 0)), f((0, 10 * sy))], 1.6)
        if kind == "n": self.poly([f((-6, 0)), f((-1, -2.6)), f((-1, 2.6))], w=0.6)
        else: self.poly([f((-0.5, 0)), f((-5.5, -2.6)), f((-5.5, 2.6))], w=0.6)
        if bodydiode:
            self.line([f((0, -18)), f((13, -18)), f((13, -7))], 1.3); self.line([f((0, 18)), f((13, 18)), f((13, 7))], 1.3)
            self.poly([f((9, 7)), f((17, 7)), f((13, -3))], fill="#fff", w=1.2); self.line([f((9, -3)), f((17, -3))], 1.4)
            self.dot(*f((0, -18)), r=1.6); self.dot(*f((0, 18)), r=1.6)
        pg, pt_, pb = f((-30, 0)), f((0, -25)), f((0, 25))
        self.term(ref, "G", pg, g); self.term(ref, top, pt_, nets[top]); self.term(ref, bot, pb, nets[bot])
        if lab is not False:
            lx, ly, anc = lab if lab else ((ox + 24, oy - 3, "start") if rot == "v" else (ox, oy - 28, "middle"))
            self.label(lx, ly, ref, val or self._val(ref), anc)
        return dict(G=pg, S=(pt_ if top == "S" else pb), D=(pt_ if top == "D" else pb))

    def Switch(self, ref, ox, oy, kind, nets, rot="v", flip=False, lab=None, val=None):
        """kind: 'spdt' (pins 1,3 throws up, 2 common down), 'push' (pins 1,2), 'dip2' (1,2 up / 4,3 down)"""
        f = self._T(ox, oy, rot, flip); out = {}
        if kind == "spdt":
            self.line([f((0, 25)), f((0, 13))], c=col(nets["2"])); self.line([f((-12, -25)), f((-12, -13))], c=col(nets["1"])); self.line([f((12, -25)), f((12, -13))], c=col(nets["3"]))
            self.line([f((0, 13)), f((-11, -11))], 1.8)
            for p in ((0, 13), (-12, -13), (12, -13)): self.circ(*f(p), 2.4)
            for k, p in (("1", (-12, -25)), ("2", (0, 25)), ("3", (12, -25))):
                out[k] = f(p)
                if nets[k] is None:
                    q = f((p[0], p[1] * 0.55)); self.text(q[0], q[1] + 4, "NC", 8.5, "middle", c="#999")
                else: self.term(ref, k, f(p), nets[k])
        elif kind == "push":
            self.line([f((0, -25)), f((0, -9))], c=col(nets["1"])); self.line([f((0, 9)), f((0, 25))], c=col(nets["2"]))
            self.circ(*f((0, -9)), 2.4); self.circ(*f((0, 9)), 2.4); self.line([f((-10, 0)), f((10, 0))], 2.2)
            self.line([f((0, 0)), f((0, -2))], 1.0)
            for k, p in (("1", (0, -25)), ("2", (0, 25))): out[k] = f(p); self.term(ref, k, f(p), nets[k])
        elif kind == "dip2":
            self.rect(*[v for v in (f((-26, -17))[0], f((-26, -17))[1])], 0, 0, sw=0) if False else None
            for x, top_, bot_ in ((-14, "1", "4"), (14, "2", "3")):
                self.line([f((x, -25)), f((x, -13))], c=col(nets[top_])); self.line([f((x, 25)), f((x, 13))], c=col(nets[bot_]))
                self.line([f((x, 13)), f((x - 9, -11))], 1.8); self.circ(*f((x, 13)), 2.4); self.circ(*f((x, -13)), 2.4)
                out[top_] = f((x, -25)); out[bot_] = f((x, 25)); self.term(ref, top_, f((x, -25)), nets[top_]); self.term(ref, bot_, f((x, 25)), nets[bot_])
            a, b = f((-26, -17)), f((26, 17)); self.rect(min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1]), c="#888", sw=1, dash="4 3")
        if lab is not False:
            lx, ly, anc = lab if lab else ((ox + 20 + (14 if kind == "dip2" else 0), oy - 3, "start") if rot == "v" else (ox, oy - 32, "middle"))
            self.label(lx, ly, ref, val or self._val(ref), anc)
        return out

    def Relay(self, ref, ox, oy, nets, lab=None):
        """coil on the left (pins 5 top / 2 bottom), contact on the right (1 COM top / 3 NO bottom)"""
        self.line([(ox - 14, oy - 40), (ox - 14, oy - 16)], c=col(nets["5"])); self.line([(ox - 14, oy + 16), (ox - 14, oy + 40)], c=col(nets["2"]))
        self.rect(ox - 22, oy - 16, 16, 32, sw=1.8)
        for k in range(-2, 3): self.line([(ox - 22, oy + k * 6 + 3), (ox - 6, oy + k * 6 - 3)], 1.0)
        self.line([(ox + 18, oy - 40), (ox + 18, oy - 20)], c=col(nets["1"])); self.line([(ox + 18, oy + 40), (ox + 18, oy + 22)], c=col(nets["3"]))
        self.line([(ox + 18, oy - 20), (ox + 7, oy + 14)], 1.8); self.circ(ox + 18, oy - 20, 2.4); self.circ(ox + 18, oy + 22, 2.4)
        self.line([(ox - 6, oy), (ox + 12, oy)], 1.2, dash="3 3")
        out = {"5": (ox - 14, oy - 40), "2": (ox - 14, oy + 40), "1": (ox + 18, oy - 40), "3": (ox + 18, oy + 40)}
        for k, p in out.items(): self.term(ref, k, p, nets[k])
        self.label(*(lab or (ox + 30, oy - 4, "start")), ref, self._val(ref)) if False else self.label((lab or (ox + 30, oy - 4, "start"))[0], (lab or (ox + 30, oy - 4, "start"))[1], ref, self._val(ref), "start")
        return out

    # ---------------------------------------------------------------- ICs and connectors (every pin comes with its net flag)
    def IC(self, ref, ox, oy, w, left=(), right=(), top=(), bottom=(), pitch=22, stub=18, manual=(), title=None, sub=None, fill="#f6f1d8", nameside=True, flaglen=12):
        """box with pins; `left` / `right` = [(pin, name)]; pins not in `manual` get an automatic net flag at the stub end"""
        n = max(len(left), len(right)); h = max(n, 1) * pitch + 14
        x0, y0 = ox, oy
        self.rect(x0, y0, w, h, c="#6b5b00", fill=fill, sw=1.8)
        out = {}
        def place(side, lst):
            for i, (pin, name) in enumerate(lst):
                if pin is None: continue
                y = y0 + 7 + pitch * (i + 0.5)
                if side == "l": a, b = (x0 - stub, y), (x0, y); tx, anc, nx = x0 + 5, "start", x0 - stub + 2
                else: a, b = (x0 + w + stub, y), (x0 + w, y); tx, anc, nx = x0 + w - 5, "end", x0 + w + stub - 2
                self.text(tx, y + 3.5, name, 10.5, anc, "bold", "#333")
                self.text(x0 - 4 if side == "l" else x0 + w + 4, y - 3, str(pin), 8.5, "end" if side == "l" else "start", c="#777")
                net = self.P[ref]["pins"].get(pin)
                self._pin(ref, pin, a, b, net, "l" if side == "l" else "r", pin in manual)
                out[pin] = a
        def place_tb(side, lst):
            for i, (pin, name) in enumerate(lst):
                x = x0 + w * (i + 1) / (len(lst) + 1)
                if side == "t": a, b = (x, y0 - stub), (x, y0); ty = y0 + 14
                else: a, b = (x, y0 + h + stub), (x, y0 + h); ty = y0 + h - 6
                self.text(x, ty, name, 10.5, "middle", "bold", "#333")
                self.text(x + 8, (y0 - 4) if side == "t" else (y0 + h + 11), str(pin), 8.5, "start", c="#777")
                self._pin(ref, pin, a, b, self.P[ref]["pins"].get(pin), "u" if side == "t" else "d", pin in manual)
                out[pin] = a
        place("l", left); place("r", right); place_tb("t", top); place_tb("b", bottom)
        if title is not False: self.text(x0 + w / 2, y0 - (stub + 14 if top else 8), f"{ref}  {title or self._val(ref)}", 12, "middle", "bold")
        if sub: self.text(x0 + w / 2, y0 + h + (stub + 14 if bottom else 14), sub, 10, "middle", c="#555")
        return out, (x0, y0, w, h)
    def _pin(self, ref, pin, a, b, net, side, manual):
        if net is None: self.line([a, b], 1.4, c="#999"); self.text(a[0], a[1] + (14 if side in "ud" else -4), "NC", 8.5, "middle", c="#999"); return
        self.line([a, b], 1.6, c=col(net)); self.term(ref, pin, a, net)
        if manual: return
        if net == "GND": self.gnd(a[0], a[1]) if side in "lr" and False else (self.flag(a[0], a[1], "GND", side if side in "lr" else side)) if False else self._gnd_end(a, side)
        else: self.flag(a[0], a[1], net, side)
    def _gnd_end(self, a, side):
        if side == "l": self.wire(a, (a[0] - 10, a[1]), net="GND"); self.gnd(a[0] - 10, a[1])
        elif side == "r": self.wire(a, (a[0] + 10, a[1]), net="GND"); self.gnd(a[0] + 10, a[1])
        elif side == "d": self.gnd(a[0], a[1])
        else: self.wire(a, (a[0], a[1] - 10), net="GND"); self.line([(a[0] - 9, a[1] - 10), (a[0] + 9, a[1] - 10)], 1.8); self.flags.append((self._k(a), "GND"))

    def Conn(self, ref, ox, oy, names, title=None, pins=None, w=92, pitch=24, side="l", manual=(), sub=None):
        """connector drawn as a box with pins on one side; names = pin labels (top to bottom)"""
        pins = pins or [str(i + 1) for i in range(len(names))]
        lst = list(zip(pins, names))
        if side == "l": return self.IC(ref, ox, oy, w, left=lst, pitch=pitch, manual=manual, title=title, sub=sub, fill="#e4eef7")
        return self.IC(ref, ox, oy, w, right=lst, pitch=pitch, manual=manual, title=title, sub=sub, fill="#e4eef7")

    # ---------------------------------------------------------------- output + check
    def note(self, x, y, s, size=11, anchor="start", c="#444", weight="normal"): self.text(x, y, s, size, anchor, weight, c)
    def box(self, x, y, w, h, title, c="#999"):
        self.rect(x, y, w, h, c=c, sw=1.2, dash="6 4", rx=6); self.text(x + 8, y + 15, title, 11.5, "start", "bold", "#666")

    def verify(self, parts):
        """parts: refs that must be fully drawn in this diagram"""
        # union-find over wire geometry
        par = {}
        def f(a):
            par.setdefault(a, a)
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        def u(a, b): par[f(a)] = f(b)
        pts = set()
        for a, b in self.segs: u(a, b); pts |= {a, b}
        for t in self.terms: f(t["pt"]); pts.add(t["pt"])
        for p, n in self.flags: f(p); pts.add(p)
        for a, b in self.segs:                                                    # T-junctions: a point lying inside an axis-aligned segment
            for p in pts:
                if p in (a, b): continue
                if abs(a[0] - b[0]) < 0.11 and abs(p[0] - a[0]) < 0.11 and min(a[1], b[1]) < p[1] < max(a[1], b[1]): u(p, a)
                elif abs(a[1] - b[1]) < 0.11 and abs(p[1] - a[1]) < 0.11 and min(a[0], b[0]) < p[0] < max(a[0], b[0]): u(p, a)
        groups = collections.defaultdict(lambda: {"nets": set(), "who": []})
        for t in self.terms: g = groups[f(t["pt"])]; g["nets"].add(t["net"]); g["who"].append(f'{t["ref"]}.{t["role"]}')
        for p, n in self.flags: g = groups[f(p)]; g["nets"].add(n); g["who"].append(f"flag {n}")
        errs = []
        for k, g in groups.items():
            if len(g["nets"]) > 1: errs.append(f"wire group joins different nets {sorted(g['nets'])}: {g['who']}")
        # nets split over several groups need a flag in every group
        bynet = collections.defaultdict(set)
        for k, g in groups.items():
            for n in g["nets"]: bynet[n].add(k)
        flagged = {(f(p), n) for p, n in self.flags}
        for n, ks in bynet.items():
            if len(ks) > 1:
                for k in ks:
                    if (k, n) not in flagged: errs.append(f"net {n} appears in {len(ks)} separate wire groups but this one has no flag: {groups[k]['who']}")
        # coverage: every connected pin of every listed part is drawn
        for ref in parts:
            for pin, net in self.P[ref]["pins"].items():
                if net is not None and pin not in self.drawn[ref]: errs.append(f"{ref} pin {pin} ({net}) is not drawn")
        extra = self.refs - set(parts)
        if extra: errs.append(f"drawn but not listed for this diagram: {sorted(extra)}")
        if errs: raise AssertionError(f"[{self.title}] drawing does not match design.py:\n  " + "\n  ".join(errs))
        return sorted(self.refs)

    def save(self, path, margin=24, width=None):
        x0, y0, x1, y1 = self.bb; x0 -= margin; y0 -= margin + 22; x1 += margin; y1 += margin
        w, h = x1 - x0, y1 - y0
        s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}">', f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{w:.0f}" height="{h:.0f}" fill="#ffffff"/>',
             f'<text x="{x0 + 14:.0f}" y="{y0 + 24:.0f}" font-size="17" font-weight="bold" fill="#111" font-family="DejaVu Sans, Arial, sans-serif">{html.escape(self.title)}</text>'] + self.svg + ["</svg>"]
        open(path, "w").write("\n".join(s))
        return int(w), int(h)
