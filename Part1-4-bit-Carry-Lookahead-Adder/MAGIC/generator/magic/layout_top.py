# Block and full-circuit layout assembler (MAGIC). Uses the cells made by layout_cells.py.
#
# usage:  python3 layout_top.py                      all: pg4 cla4 sum4 adder4 full
#         python3 layout_top.py pg4 full             only these
#
# How it works
#   * cells are placed as instances (getcell) in rows; each row gets continuous VDD/GND rails and n-well
#   * every cell pin has a 5x5 metal3 pad (see layout_cells.py). A net is wired with one horizontal
#     metal4 track plus one metal3 vertical from each of its pads to that track. The cells themselves only
#     use metal1/metal2, so metal3/metal4 run freely over them.
#   * the track height of each net is picked by a small checker that keeps every metal3/metal4 shape at
#     least 4 lambda (the DRC spacing) away from shapes of other nets; MAGIC's DRC then confirms it
#   * multi-row layouts get a GND bus (metal1) on the left and a VDD bus on the right
#   * the extracted netlist is flattened and written to ../spice/<name>_ext.cir as subckt <NAME>_EXT
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout_cells as LC

SP = 4          # metal3 / metal4 spacing rule
W = 5           # metal3 / metal4 wire width (= via size)


def overlap(a, b, sp=SP):
    return a[0] < b[2] + sp and b[0] < a[2] + sp and a[1] < b[3] + sp and b[1] < a[3] + sp


class Layout:
    def __init__(self, name):
        self.name, self.cmds = name, []
        self.pins = {}            # (inst, pin) -> (x, y) of its pad, absolute
        self.net_of = {}          # (inst, pin) -> net
        self.m3, self.m4 = [], [] # (net, rect)
        self.rows = []

    def paint(self, x1, y1, x2, y2, layer):
        self.cmds.append(f"box {x1} {y1} {x2} {y2}; paint {layer}")

    def place(self, cell, inst, x, y, nets):
        self.cmds.append(f"getcell {cell} child 0 0 parent {x} {y}")
        for pin, (px, py) in LC.PINS[cell].items():
            self.pins[(inst, pin)] = (x + px, y + py)
            net = nets.get(pin, f"{inst}.{pin}")
            self.net_of[(inst, pin)] = net
            self.m3.append((net, (x + px, y + py, x + px + W, y + py + W)))

    def row(self, x0, x1, y, h, nwell_bot):
        """continuous rails and n-well across a row of abutted cells"""
        self.paint(x0, y, x1, y + LC.RAIL, "m1")
        self.paint(x0, y + h - LC.RAIL, x1, y + h, "m1")
        self.paint(x0 - 3, y + nwell_bot, x1 + 3, y + h + 4, "nwell")
        self.rows.append((x0, x1, y, h))

    def power_buses(self, xl, xr):
        """GND bus on the left, VDD bus on the right, every row rail extended to it"""
        ylo, yhi = min(r[2] for r in self.rows), max(r[2] + r[3] for r in self.rows)
        self.paint(xl - 8, ylo, xl, yhi, "m1"); self.paint(xr, ylo, xr + 8, yhi, "m1")
        for x0, x1, y, h in self.rows:
            self.paint(xl - 8, y, x0, y + LC.RAIL, "m1")
            self.paint(x1, y + h - LC.RAIL, xr + 8, y + h, "m1")
        return (xr + 4, ylo + 4), (xl - 4, ylo + 4)        # label points: (VDD bus, GND bus)

    def free(self, net, rect, layer):
        reg = self.m3 if layer == "m3" else self.m4
        # other nets: keep the spacing rule. Same net: fine if the shapes touch, otherwise the spacing
        # rule still applies (two pieces of one net 3 lambda apart are a DRC error too)
        return all(not overlap(r, rect) or (n == net and overlap(r, rect, 0)) for n, r in reg)

    def plan(self, net, pads, x_lo=None):
        """find a metal4 track height for these pads; returns (ty, track, verticals) or None"""
        ys = [p[1] for p in pads]
        mid = sum(ys) / len(ys)
        x_lo = min(p[0] for p in pads) if x_lo is None else x_lo
        x_hi = max(p[0] for p in pads) + W
        for ty in sorted(range(min(ys) - 160, max(ys) + 160), key=lambda t: abs(t - mid)):
            if any(abs(ty - py) < W + 2 for py in ys):     # metal4 via must not land on the pad's via
                continue
            track = (x_lo, ty, x_hi, ty + W)
            if not self.free(net, track, "m4"):
                continue
            verts = [(px, min(py, ty), px + W, max(py, ty) + W) for px, py in pads]
            if all(self.free(net, v, "m3") for v in verts):
                return ty, track, verts
        return None

    def commit(self, net, pads, ty, track, verts):
        self.m4.append((net, track)); self.paint(*track, "m4")
        for (px, py), v in zip(pads, verts):
            self.m3.append((net, v)); self.paint(*v, "m3")
            self.paint(px, ty, px + W, ty + W, "m4c")

    def route(self, net, keys=None):
        """wire all pads of a net. First try one metal4 track for all of them; if the metal3 verticals
        would collide, give each row its own track and join those tracks with a metal3 trunk at the left."""
        keys = keys or [k for k, n in self.net_of.items() if n == net]
        pads = [self.pins[k] for k in keys]
        if len(pads) < 2:
            return
        p = self.plan(net, pads)
        if p:
            self.commit(net, pads, *p)
            return
        rows = {}
        for pad in pads:
            r = next(i for i, (x0, x1, y, h) in enumerate(self.rows) if y <= pad[1] < y + h)
            rows.setdefault(r, []).append(pad)
        for tx in range(-80, -800, -9):
            # plan the rows one after another, reserving each track as it is chosen, so two rows of the
            # same net can't pick tracks that are too close to each other
            plans, held = [], []
            for grp in rows.values():
                pl = self.plan(net, grp, x_lo=tx)
                plans.append((grp, pl))
                if pl is None:
                    break
                held.append((net, pl[1])); self.m4.append(held[-1])
            for h in held:
                self.m4.remove(h)
            if any(pl is None for _, pl in plans):
                continue
            tys = [pl[0] for _, pl in plans]
            trunk = (tx, min(tys), tx + W, max(tys) + W)
            if not self.free(net, trunk, "m3"):
                continue
            for grp, pl in plans:
                self.commit(net, grp, *pl)
                self.paint(tx, pl[0], tx + W, pl[0] + W, "m4c")
            self.m3.append((net, trunk)); self.paint(*trunk, "m3")
            return trunk
        raise RuntimeError(f"no route found for {net}")

    def port(self, name, x, y, layer, n):
        self.cmds.append(f"box {x} {y} {x} {y}; label {name} c {layer}; port make {n}")

    def pin_port(self, inst, pin, name, n):
        if (inst, pin) not in self.pins:           # gate split into parallel copies: use the first one
            inst = f"{inst}_0"
        x, y = self.pins[(inst, pin)]
        self.paint(x, y, x + W, y + W, "m3")       # metal3 in this cell, so the label becomes a real port
        self.port(name, x + 2, y + 2, "m3", n)

    def run(self):
        body = "\n".join(self.cmds)
        tcl = f"""# generated by layout_top.py -- {self.name}
snap lambda
cellname rename (UNNAMED) {self.name}
edit
{body}
select top cell
drc check
drc catchup
set n [drc list count total]
puts "DRC_ERRORS {self.name}: $n"
if {{$n > 0}} {{ puts [drc listall why] }}
save {self.name}
extract all
ext2spice lvs
ext2spice hierarchy off
ext2spice subcircuit top on
ext2spice cthresh 0
ext2spice rthresh 0
ext2spice format ngspice
ext2spice -o {self.name}.spice
quit -noprompt
"""
        open(f"{self.name}.tcl", "w").write(tcl)
        r = subprocess.run(["magic", "-dnull", "-noconsole", "-T", LC.TECH, f"{self.name}.tcl"],
                           capture_output=True, text=True)
        for line in r.stdout.splitlines():
            if line.startswith("DRC_ERRORS") or line.startswith("{"):
                print(line[:600])
        LC.to_course_models(f"{self.name}.spice", f"../spice/{self.name}_ext.cir")
        n = sum(1 for l in open(f"{self.name}.spice") if l.startswith("M"))
        print(f"  extracted {n} transistors -> ../spice/{self.name}_ext.cir")


# ---------------------------------------------------------------- rows (shared by the blocks and the full chip)
# Draft 2: every cell has the standard 136 height, so all blocks are single rows (no tall carry row).
STD = 136


# gate sizes of the adder (same groups and values as ../spice/cla.cir, chosen by ../spice/size_opt.py)
import json
SIZES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../spice/sizes.json")))
GROUP = {"XP": "s_p", "XG": "s_gb", "XT": "s_tb", "XC0B": "s_c0b", "XG10": "s_g1", "XG32": "s_g1",
         "XT10": "s_t1", "XT32": "s_t1", "XIG2": "s_i2", "XIT2": "s_i2", "XG20": "s_g2", "XG30": "s_g2",
         "XT20": "s_t2", "XT30": "s_t2", "XC1": "s_c", "XC2": "s_c", "XC3": "s_c", "XC4": "s_c", "XS": "s_s"}


def size_of(inst):
    key = inst if inst in GROUP else inst.rstrip("0123456789")
    return SIZES.get(GROUP.get(key, ""), 1.0)


def expand(cells):
    """apply SIZES: S < 1 -> the narrower cell variant, S = 2 / 3 -> that many parallel copies"""
    out = []
    for cell, inst, nets in cells:
        S = size_of(inst) if cell in LC.GENERIC else 1.0
        if S < 1:
            out.append((LC.sized(cell, S), inst, nets))
        else:
            m = int(S)
            out += [(cell, inst if m == 1 else f"{inst}_{j}", nets) for j in range(m)]
    return out


def place_row(L, y, x0, cells):
    """cells = [(cell, inst, {pin: net})], abutted left to right from x0; returns the row's right edge"""
    x = x0
    for cell, inst, nets in expand(cells):
        L.place(cell, inst, x, y, nets)
        x += LC.SIZE[cell][0]
    return x


def pg_cells():
    cells = []
    for i in range(4):
        ab = {"A": f"a{i}", "B": f"b{i}"}
        cells += [("xor2", f"XP{i}", dict(ab, Y=f"p{i}")), ("nand2", f"XG{i}", dict(ab, Y=f"gb{i}")),
                  ("nor2", f"XT{i}", dict(ab, Y=f"tb{i}"))]
    return cells


def cla_cells():
    # same instances and nets as CLA4 in ../spice/cla.cir, in signal-flow order
    return [("inv",   "XC0B", {"A": "c0", "Y": "c0b"}),
            ("oai21", "XG10", {"A": "tb1", "B": "gb0", "C": "gb1", "Y": "G10"}),
            ("nor2",  "XT10", {"A": "tb1", "B": "tb0", "Y": "T10"}),
            ("oai21", "XG32", {"A": "tb3", "B": "gb2", "C": "gb3", "Y": "G32"}),
            ("nor2",  "XT32", {"A": "tb3", "B": "tb2", "Y": "T32"}),
            ("inv",   "XIG2", {"A": "gb2", "Y": "g2"}),
            ("inv",   "XIT2", {"A": "tb2", "Y": "t2"}),
            ("aoi21", "XG20", {"A": "t2", "B": "G10", "C": "g2", "Y": "G20b"}),
            ("nand2", "XT20", {"A": "t2", "B": "T10", "Y": "T20b"}),
            ("aoi21", "XG30", {"A": "T32", "B": "G10", "C": "G32", "Y": "G30b"}),
            ("nand2", "XT30", {"A": "T32", "B": "T10", "Y": "T30b"}),
            ("oai21", "XC1",  {"A": "tb0", "B": "c0b", "C": "gb0", "Y": "c1"}),
            ("aoi21", "XC2",  {"A": "T10", "B": "c0", "C": "G10", "Y": "c2b"}),
            ("oai21", "XC3",  {"A": "T20b", "B": "c0b", "C": "G20b", "Y": "c3"}),
            ("oai21", "XC4",  {"A": "T30b", "B": "c0b", "C": "G30b", "Y": "c4"})]


def sum_cells():
    return [("xor2",  "XS0", {"A": "p0", "B": "c0",  "Y": "s0"}),
            ("xor2",  "XS1", {"A": "p1", "B": "c1",  "Y": "s1"}),
            ("xnor2", "XS2", {"A": "p2", "B": "c2b", "Y": "s2"}),
            ("xor2",  "XS3", {"A": "p3", "B": "c3",  "Y": "s3"})]


CLA_INTERNAL = ["c0b", "G10", "T10", "G32", "T32", "g2", "t2", "G20b", "T20b", "G30b", "T30b"]


def block_row(L, cells):
    x1 = place_row(L, 0, 0, cells)
    L.row(0, x1, 0, STD, 74)
    return x1


def single_row_power(L, n_first):
    x0, x1, y, h = L.rows[0]
    L.port("VDD", x0 + 2, y + h - 4, "m1", n_first); L.port("GND", x0 + 2, y + 4, "m1", n_first + 1)


def ports(L, order):
    for n, (inst, pin, name) in enumerate(order, 1):
        L.pin_port(inst, pin, name, n)
    return len(order) + 1


# ---------------------------------------------------------------- Q5 blocks
def pg4():
    L = Layout("pg4")
    block_row(L, pg_cells())
    for i in range(4):
        L.route(f"a{i}"); L.route(f"b{i}")
    order = [(f"XP{i}", "A", f"a{i}") for i in range(4)] + [(f"XP{i}", "B", f"b{i}") for i in range(4)]
    order += [(f"XP{i}", "Y", f"p{i}") for i in range(4)] + [(f"XG{i}", "Y", f"gb{i}") for i in range(4)]
    order += [(f"XT{i}", "Y", f"tb{i}") for i in range(4)]
    single_row_power(L, ports(L, order))
    return L


def cla4():
    L = Layout("cla4")
    block_row(L, cla_cells())
    for net in [f"gb{i}" for i in range(4)] + [f"tb{i}" for i in range(4)] + ["c0"] + CLA_INTERNAL:
        L.route(net)
    order = [("XG10" if i < 2 else "XG32", "C" if i in (1, 3) else "B", f"gb{i}") for i in range(4)]
    order = [("XC1", "C", "gb0"), ("XG10", "C", "gb1"), ("XG32", "B", "gb2"), ("XG32", "C", "gb3"),
             ("XC1", "A", "tb0"), ("XG10", "A", "tb1"), ("XT32", "B", "tb2"), ("XG32", "A", "tb3"),
             ("XC0B", "A", "c0"), ("XC1", "Y", "c1"), ("XC2", "Y", "c2b"), ("XC3", "Y", "c3"), ("XC4", "Y", "c4")]
    single_row_power(L, ports(L, order))
    return L


def sum4():
    L = Layout("sum4")
    block_row(L, sum_cells())
    order = [(f"XS{i}", "A", f"p{i}") for i in range(4)]
    order += [("XS0", "B", "c0"), ("XS1", "B", "c1"), ("XS2", "B", "c2b"), ("XS3", "B", "c3")]
    order += [(f"XS{i}", "Y", f"s{i}") for i in range(4)]
    single_row_power(L, ports(L, order))
    return L


# ---------------------------------------------------------------- the complete adder (P/G + CLA + sum), Q9
# floor plan, bottom to top: SUM row, CLA row, P/G row (data flows downwards), row pitch 148
Y_SUM, Y_CLA, Y_PG = 0, 148, 296
ADDER_NETS = ([f"a{i}" for i in range(4)] + [f"b{i}" for i in range(4)] + [f"p{i}" for i in range(4)]
              + [f"gb{i}" for i in range(4)] + [f"tb{i}" for i in range(4)] + ["c0"] + CLA_INTERNAL
              + ["c1", "c2b", "c3"])


def adder_rows(L, y0, x0=0):
    rows = []
    for y, cells in ((Y_SUM, sum_cells()), (Y_CLA, cla_cells()), (Y_PG, pg_cells())):
        x1 = place_row(L, y0 + y, x0, cells)
        L.row(x0, x1, y0 + y, STD, 74)
        rows.append(x1)
    return max(rows)


def adder4():
    L = Layout("adder4")
    xr = adder_rows(L, 0)
    for net in ADDER_NETS:
        L.route(net)
    order = [(f"XP{i}", "A", f"a{i}") for i in range(4)] + [(f"XP{i}", "B", f"b{i}") for i in range(4)]
    order += [("XC0B", "A", "c0")] + [(f"XS{i}", "Y", f"s{i}") for i in range(4)] + [("XC4", "Y", "c4")]
    n = ports(L, order)
    vdd, gnd = L.power_buses(-30, xr + 30)
    L.port("VDD", *vdd, "m1", n); L.port("GND", *gnd, "m1", n + 1)
    return L


# ---------------------------------------------------------------- the complete circuit of Fig. 1(i), Q8
# Draft 2/3 floor plan (all cells share the 136 template, so registers and adder cells can share rows),
# bottom to top, row pitch 148:
#   row 0  output registers RS0..RS3
#   row 1  RC0 (c0 register) | SUM block | RC4 (cout register)
#   row 2  CLA block | RB3
#   row 3  P/G block | RA3
#   row 4  RA0 RA1 RA2 RB0 RB1 RB2
# Draft 3: the TSPC flip-flop is about half as wide, so the six top input registers fit in one row
# and the old row 5 (RB1, RB2) is gone.
def full():
    L = Layout("full")
    def dff(inst, d, q):
        return ("dff", inst, {"D": d, "Q": q, "CLK": "CLK"})
    outs = [("RS0", "s0", "so0"), ("RS1", "s1", "so1"), ("RS2", "s2", "so2"), ("RS3", "s3", "so3"), ("RC4", "c4", "co")]
    rows = [
        [dff(i, d, q) for i, d, q in outs[:4]],
        [dff("RC0", "c0_in", "c0")] + sum_cells() + [dff(*outs[4])],
        cla_cells() + [dff("RB3", "b3_in", "b3")],
        pg_cells() + [dff("RA3", "a3_in", "a3")],
        [dff("RA0", "a0_in", "a0"), dff("RA1", "a1_in", "a1"), dff("RA2", "a2_in", "a2"), dff("RB0", "b0_in", "b0"),
         dff("RB1", "b1_in", "b1"), dff("RB2", "b2_in", "b2")],
    ]
    xr = 0
    for r, cells in enumerate(rows):
        x1 = place_row(L, 148 * r, 0, cells)
        L.row(0, x1, 148 * r, STD, 74)
        xr = max(xr, x1)
    for net in ADDER_NETS + ["s0", "s1", "s2", "s3", "c4"]:
        L.route(net)
    trunk = L.route("CLK")
    ins = ["RA0", "RA1", "RA2", "RA3", "RB0", "RB1", "RB2", "RB3", "RC0"]
    names = ["a0_in", "a1_in", "a2_in", "a3_in", "b0_in", "b1_in", "b2_in", "b3_in", "c0_in"]
    n = 1
    for inst, name in zip(ins, names):
        L.pin_port(inst, "D", name, n); n += 1
    L.port("CLK", trunk[0] + 2, trunk[1] + 2, "m3", n); n += 1
    for inst, d, q in outs:
        L.pin_port(inst, "Q", q, n); n += 1
    vdd, gnd = L.power_buses(-30 - 9 * 12, xr + 30)
    L.port("VDD", *vdd, "m1", n); L.port("GND", *gnd, "m1", n + 1)
    return L


BLOCKS = {"pg4": pg4, "cla4": cla4, "sum4": sum4, "adder4": adder4, "full": full}

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    for name in sys.argv[1:] or BLOCKS:
        BLOCKS[name]().run()
