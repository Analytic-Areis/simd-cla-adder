#!/usr/bin/env python3
"""Part II layouts of draft 6, in the Part I style (friend's compact rows, metal 1 to metal 4 only).

  simd8        the Part I adder4 cell placed twice: CLA0 at the bottom, the carry-gating row, CLA1 on top
  base8        the same two adder4 instances, CLA0's carry-out wired straight to CLA1's carry-in
  reg_simd8    registered SIMD adder: flip-flops on A, B, Cin, S, C8, SIMD_MODE and CLA0's carry-out (28)
  reg_simdnm8  the same with SIMD_MODE as a static input, no flip-flop on it (27)
  reg_base8    registered baseline (26)
The registered versions are flat rows like the Part I registered circuit, one floor plan per half, and every row
has its own clock pin (clk_r<row>): the clock is supplied to each row from outside, none is routed between rows.
Every layout: DRC as built, extraction, LVS against its schematic -> layout6_p2_summary.json.

usage:  python3 layout6_p2.py
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P1MAGIC = HERE.parents[3] / "4-bit-Carry-Lookahead-Adder" / "MAGIC" / "generator" / "magic"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(P1MAGIC))
import layout6 as P1   # noqa: E402  (imports the Part I generator and cell library)
os.chdir(HERE)
import layout_top as LT   # noqa: E402
from cellgen import Block   # noqa: E402
from simd import A, B, S, block_maps, gate_cell, hierarchical   # noqa: E402

PITCH, STD, NWB = P1.PITCH, P1.STD, P1.NWB


def place_block(L, name, inst, x, y, netmap):
    """place a finished block (e.g. adder4) as a cell; its metal 3 / 4 shapes become obstacles for the router and
    its ports become pins of this layout under the parent's net names"""
    child, gx, vx, ports = P1.LAYOUTS[name]
    L.cmds.append(f"getcell {name} child 0 0 parent {x} {y}")
    L.cmds.append(f"identify {inst}")
    for layer in ("m3", "m4"):
        for net, (a, b, c, d) in getattr(child, layer):
            getattr(L, layer).append((netmap.get(net, f"{inst}/{net}"), (a + x, b + y, c + x, d + y)))
    for x0, x1, yy, h in child.rows:                   # so the router can tell which row a pad sits in
        L.rows.append((x0 + x, x1 + x, yy + y, h))
    for lab, (px, py) in ports.items():
        L.pins[(inst, lab)] = (px + x, py + y)
        L.net_of[(inst, lab)] = netmap.get(lab, f"{inst}/{lab}")
    return gx + x, vx + x


def power(L, gx, vx, rows_y, ytop):
    """GND / VDD buses on the blocks' own bus columns, full height; this layout's own rows strap to them"""
    L.paint(gx, 0, gx + 8, ytop, "m1")
    L.paint(vx, 0, vx + 8, ytop, "m1")
    for x0, x1, y, h in L.rows:
        L.paint(gx, y, x0, y + LT.LC.RAIL, "m1")
        L.paint(x1, y + h - LT.LC.RAIL, vx + 8, y + h, "m1")


def combinational(kind, gate):
    simd = kind == "simd"
    maps = block_maps(kind)
    y1 = 432 + 12 + (PITCH if simd else 0)              # CLA1 above CLA0 (and the gating row)

    def make():
        L = LT.Layout(f"{kind}8")
        gx, vx = place_block(L, "adder4", "cla0", 0, 0, maps["l"])
        place_block(L, "adder4", "cla1", 0, y1, maps["h"])
        if simd:
            x = 0
            local = {"cout_lo": "c4lo", "mode": "mode", "cin_hi": "cinh"}
            for inst, cell, pins in gate.instances:
                L.place(cell.name, inst, x, 444, {p: local.get(n, n) for p, n in pins.items()})
                x += P1.LC.SIZE[cell.name][0]
            L.row(0, x, 444, STD, NWB)
        L._bus = (gx, vx)
        return L, 0

    sch = hierarchical(kind, gate if simd else None)
    nets = ["c4lo"] + (["mode", "modeb", "gn", "cinh"] if simd else [])
    port_pins = ([("cla0", f"a{i}", f"a{i}") for i in range(4)] + [("cla1", f"a{i}", f"a{i + 4}") for i in range(4)]
                 + [("cla0", f"b{i}", f"b{i}") for i in range(4)] + [("cla1", f"b{i}", f"b{i + 4}") for i in range(4)]
                 + [("cla0", "c0", "c0")] + [("cla0", f"s{i}", f"s{i}") for i in range(4)]
                 + [("cla1", f"s{i}", f"s{i + 4}") for i in range(4)] + [("cla1", "c4", "c8")])
    if simd:
        port_pins += [("invm", "a", "mode"), ("cla0", "c4", "c4lo")]
    finish_custom(make, f"{kind}8", sch, port_pins, nets, y1 + 432)


def finish_custom(make, name, schematic, port_pins, nets, ytop):
    order = list(nets)
    for attempt in range(40):
        L, _ = make()
        try:
            for n in order:
                L.route(n)
            break
        except RuntimeError as exc:
            bad = str(exc).rsplit(" ", 1)[-1]
            order.remove(bad)
            order.insert(0, bad)
    for k, (inst, pin, lab) in enumerate(port_pins, 1):
        L.pin_port(inst, pin, lab, k)
    gx, vx = L._bus
    power(L, gx, vx, None, ytop)
    n = len(port_pins) + 1
    L.port("VDD", vx + 4, 4, "m1", n)
    L.port("GND", gx + 4, 4, "m1", n + 1)
    drc, _ = P1.run_layout(L)
    ok, msg = P1.lvs(name, schematic, [lab for _, _, lab in port_pins])
    w, h = vx + 8 - gx, ytop
    P1.RESULTS[name] = dict(kind="block", drc=drc, lvs=ok, lvs_message=msg, width_lambda=w, height_lambda=h,
                            area_um2=round(w * h * P1.LAMBDA_UM ** 2, 1), routing_attempts=attempt + 1)
    print(f"{name:14s} DRC {drc}  LVS {ok} {msg}  {w}x{h}  {P1.RESULTS[name]['area_um2']} um2", flush=True)


# ---------------------------------------------------------------- registered versions
def reg_rows(kind, adder, ff, gate):
    """rows of (inst, cell, pins), bottom to top, for the registered 8-bit adder of this kind"""
    maps = block_maps("base" if kind == "base" else "simd")
    by = {}
    for pre, k in (("l", 0), ("h", 1)):
        for inst, cell, pins in adder.instances:
            by[f"{pre}_{inst}"] = (f"{pre}_{inst}", cell, {p: maps[pre].get(n, f"{pre}_{n}") for p, n in pins.items()})

    def ffi(net):
        return (f"fi_{net}", ff, {"d": f"d_{net}", "clk": "clk", "q": net})

    def ffo(net):
        return (f"fo_{net}", ff, {"d": net, "clk": "clk", "q": f"q_{net}"})

    def half(pre, k):
        pg = [by[f"{pre}_{g}{i}"] for i in range(4) for g in ("nand", "nor", "aoi", "oai")]
        carry = [by[f"{pre}_{i[0]}"] for i in P1.carry_order(adder)]
        sm = [by[f"{pre}_x{i}"] for i in range(4)]
        o = 4 * k
        out_row = [ffo(f"s{i + o}") for i in range(4)] + ([ffo("c8")] if k else ([ffo("c4lo")] if kind != "base" else []))
        sum_row = ([ffi("c0")] if k == 0 else []) + sm
        return [out_row, sum_row, carry + [ffi(f"b{3 + o}")], pg + [ffi(f"a{3 + o}")],
                [ffi(f"a{i + o}") for i in range(3)] + [ffi(f"b{i + o}") for i in range(3)]]
    rows = half("l", 0)
    if kind != "base":
        local = {"cout_lo": "c4lo", "mode": "mode", "cin_hi": "cinh"}
        g = [(inst, cell, {p: local.get(n, n) for p, n in pins.items()}) for inst, cell, pins in gate.instances]
        rows.append(([ffi("mode")] if kind == "simd" else []) + g)
    rows += half("h", 1)
    return [[(i, c, {p: (f"clk_r{r}" if n == "clk" else n) for p, n in pins.items()}) for i, c, pins in row]
            for r, row in enumerate(rows)]


def reg_ports(kind, rows):
    clocks = [f"clk_r{r}" for r, row in enumerate(rows) if any("clk" in p for _, _, p in row)]
    ins = [f"d_{n}" for n in A + B + ["c0"]] + clocks + {"simd": ["d_mode"], "simdnm": ["mode"]}.get(kind, [])
    outs = [f"q_{n}" for n in S + ["c8"]] + (["q_c4lo"] if kind != "base" else [])
    return ins, outs


def reg_block(kind):
    """schematic of a registered 8-bit adder, the same instances and nets as its layout"""
    label, sizes, flips, tag = P1.final_design()
    adder = P1.build(label, sizes, flips, "adder4")
    rows = reg_rows(kind, adder, P1.final_dff(), gate_cell(1.0, 1.0))
    ins, outs = reg_ports(kind, rows)
    return Block(f"reg_{kind}8", ins, outs, None, [x for row in rows for x in row], f"registered {kind} 8-bit adder"), rows


def registered(kind):
    sch, rows = reg_block(kind)
    flat = [x for row in rows for x in row]

    def make():
        L = LT.Layout(f"reg_{kind}8")
        return L, P1.place_rows(L, [P1.cells_of(r) for r in rows])
    nets = sorted({n for _, _, p in flat for n in p.values()})
    port_pins = [(*P1.first_pin(flat, p), p) for p in sch.inputs + sch.outputs]
    P1.finish(make, f"reg_{kind}8", sch, port_pins, nets)


def carry_gate_block(gate):
    """the carry-gating cell as its own one-row block (for its delay on its own, and the cell library)"""
    def make():
        L = LT.Layout("carry_gate")
        return L, P1.place_rows(L, [P1.cells_of(gate.instances)])
    P1.finish(make, "carry_gate", gate, [("nandg", "i0", "cout_lo"), ("invm", "a", "mode"), ("invg", "y", "cin_hi")],
              ["mode", "modeb", "gn"])


def schematics():
    """write <name>_schematic.sp for every Part II layout (pre-layout netlists for NGSPICE/)"""
    label, sizes, flips, tag = P1.final_design()
    gate = gate_cell(1.0, 1.0)
    out = {"simd8": hierarchical("simd", gate), "base8": hierarchical("base"), "carry_gate": gate}
    for k in ("simd", "simdnm", "base"):
        out[f"reg_{k}8"] = reg_block(k)[0]
    for name, b in out.items():
        Path(f"{name}_schematic.sp").write_text(f"* {name}: schematic netlist (pre-layout)\n" + b.spice())


def main():
    adder, ff = P1.main(stop_after_adder=True)          # cells and the Part I blocks, built here
    gate = gate_cell(1.0, 1.0)
    for _, cell, _ in gate.instances:
        if cell.name not in P1.RESULTS:
            P1.make_cell(cell)
    carry_gate_block(gate)
    for kind in ("simd", "base"):
        combinational(kind, gate)
    for kind in ("simd", "simdnm", "base"):
        registered(kind)
    Path("layout6_p2_summary.json").write_text(json.dumps(P1.RESULTS, indent=1))


if __name__ == "__main__":
    main()
