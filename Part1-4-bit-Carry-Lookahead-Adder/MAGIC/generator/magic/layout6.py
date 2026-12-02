#!/usr/bin/env python3
"""Part I layouts of draft 6: the friend's compact layout style with our adder and the friend's TSPC.

Style (layout_top.py, layout_cells.py): every cell is 136 lambda tall with shared rails; a block is one row of
abutted cells; rows sit 148 lambda apart. Cells use metal 1 and metal 2 only; each net is one horizontal metal 4
track plus a metal 3 vertical from each pin pad, running over the cells (no routing channels).

Circuit (chosen by the pre-layout comparison): our adder (C4 prefix tree, NAND2 / NOR2 / AOI21 / OAI21 front end,
TG6 sums) and the friend's TSPC flip-flop. Every gate is drawn from its own netlist (lib_cell), so each layout
matches its schematic in LVS. Registered circuit: each row's flip-flops get their own clock pin (clk_r<row>), the
clock is supplied to every row from outside, and no clock is routed between rows.

usage:  python3 layout6.py          cells, pg4, cla4, sum4, adder4, cla4_reg: DRC, extraction, LVS -> layout6_summary.json
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "cells"))
os.chdir(HERE)

import layout_cells as LC   # noqa: E402
import layout_top as LT     # noqa: E402
from cellgen import Block, parse_flat   # noqa: E402
from cellgen.lvs import compare, read_extracted, schematic_devices   # noqa: E402
from candidates import INPUTS, OUTPUTS   # noqa: E402
from dff import final_dff   # noqa: E402
from final_flow import build, final_design   # noqa: E402
from registered import registered_top   # noqa: E402
from top import CARRY_ORDER   # noqa: E402

PITCH, STD, NWB = 148, LT.STD, 74
RESULTS = {}
LAYOUTS = {}          # name -> (Layout, gnd bus x0, vdd bus x0): finished blocks a parent can place
LAMBDA_UM = 0.09


def lvs(name, schematic, ports):
    Path(f"{name}_schematic.sp").write_text(f"* {name}: schematic netlist (pre-layout)\n" + schematic.spice())
    lay = read_extracted(Path(f"{name}.spice").read_text())
    sch = schematic_devices(parse_flat(schematic.spice(), schematic.name))
    return compare(lay, sch, set(ports) | {"vdd", "gnd"})


def drc_of(log):
    import re
    m = re.search(r"DRC_ERRORS \S+: (\d+)", log)
    return int(m.group(1)) if m else -1


def run_layout(L):
    """L.run() prints DRC and writes <name>.spice; capture the DRC count."""
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        L.run()
    return drc_of(buf.getvalue()), buf.getvalue()


def make_cell(cell):
    """layout one library cell, DRC, extract, LVS against the library schematic"""
    c = LC.lib_cell(cell) if cell.name not in LC.CELLS else LC.CELLS[cell.name]()
    Path(f"{cell.name}.tcl").write_text(c.tcl())
    import subprocess
    r = subprocess.run(["magic", "-dnull", "-noconsole", "-T", LC.TECH, f"{cell.name}.tcl"], capture_output=True, text=True)
    ok, msg = lvs(cell.name, cell, [p for p in cell.ports if p not in ("vdd", "gnd")])
    w, h = LC.SIZE[cell.name]
    RESULTS[cell.name] = dict(kind="cell", drc=drc_of(r.stdout), lvs=ok, lvs_message=msg, width_lambda=w, height_lambda=h)
    print(f"{cell.name:14s} DRC {RESULTS[cell.name]['drc']}  LVS {ok} {msg}  {w}x{h}", flush=True)


def cells_of(insts):
    return [(cell.name, inst, dict(pins)) for inst, cell, pins in insts]


def place_rows(L, rows, x0=0):
    xr = 0
    for r, cells in enumerate(rows):
        x = x0
        for cname, inst, nets in cells:
            L.place(cname, inst, x, PITCH * r, nets)
            x += LC.SIZE[cname][0]
        L.row(x0, x, PITCH * r, STD, NWB)
        xr = max(xr, x)
    return xr


def finish(make, name, schematic, port_pins, nets):
    """make() -> (Layout with cells placed, right edge). Route every net; a net that finds no track is moved to the
    front of the order and the routing starts again. Then ports, power buses, MAGIC (DRC, extraction) and LVS."""
    order = list(nets)
    for attempt in range(60):
        L, xr = make()
        try:
            trunks = [t for t in (L.route(n) for n in order) if t]
            break
        except RuntimeError as exc:
            bad = str(exc).rsplit(" ", 1)[-1]
            order.remove(bad)
            order.insert(0, bad)
    else:
        raise RuntimeError(f"{name}: no routing order found")
    n = 1
    for inst, pin, label in port_pins:
        L.pin_port(inst, pin, label, n)
        n += 1
    xl = min([t[0] for t in trunks] + [0]) - 30
    vdd, gnd = L.power_buses(xl, xr + 30)
    L.port("VDD", *vdd, "m1", n)
    L.port("GND", *gnd, "m1", n + 1)
    drc, _ = run_layout(L)
    LAYOUTS[name] = (L, xl - 8, xr + 30, {lab: L.pins[(inst if (inst, pin) in L.pins else f"{inst}_0", pin)]
                                         for inst, pin, lab in port_pins})
    ok, msg = lvs(name, schematic, [lab for _, _, lab in port_pins])
    ys = [r[2] for r in L.rows]
    w, h = xr + 38 - (xl - 8), max(ys) + STD - min(ys)
    RESULTS[name] = dict(kind="block", drc=drc, lvs=ok, lvs_message=msg, width_lambda=w, height_lambda=h,
                         area_um2=round(w * h * LAMBDA_UM ** 2, 1), routing_attempts=attempt + 1, route_order=order)
    print(f"{name:14s} DRC {drc}  LVS {ok} {msg}  {w}x{h}  {RESULTS[name]['area_um2']} um2  ({attempt + 1} routing tries)", flush=True)


def _carry_key(n):
    """signal-flow position of a carry-tree instance; the parallel c3 finger (c3p) sits right after c3"""
    if n == "c3p":
        return CARRY_ORDER.index("c3") + 0.5
    return CARRY_ORDER.index(n) if n in CARRY_ORDER else 99


def carry_order(adder):
    """the carry-tree instances of the adder, in signal-flow order"""
    pg = {f"{g}{i}" for i in range(4) for g in ("nand", "nor", "aoi", "oai")}
    return sorted((i for i in adder.instances if i[0] not in pg and not i[0].startswith("x")),
                  key=lambda i: _carry_key(i[0]))


def first_pin(insts, net):
    for inst, cell, pins in insts:
        for pin, n in pins.items():
            if n == net:
                return inst, pin
    raise KeyError(net)


def main(stop_after_adder=False):
    label, sizes, flips, tag = final_design()
    adder = build(label, sizes, flips, "adder4")
    ff = final_dff()
    seen = {}
    for _, cell, _ in list(adder.instances) + [("ff", ff, {})]:
        seen.setdefault(cell.name, cell)
    for cell in seen.values():
        make_cell(cell)

    by = {i[0]: i for i in adder.instances}
    pg = [by[f"{g}{i}"] for i in range(4) for g in ("nand", "nor", "aoi", "oai")]
    carry = sorted((i for i in adder.instances if i[0] not in {x[0] for x in pg} and not i[0].startswith("x")),
                   key=lambda i: _carry_key(i[0]))
    sm = [by[f"x{i}"] for i in range(4)]

    def block(name, insts, ports):
        used = {n for _, _, p in insts for n in p.values()}
        return Block(name, [p for p in ports if p in used], [], None, insts)

    # single-row blocks
    for name, insts in (("pg4", pg), ("cla4", carry), ("sum4", sm)):
        def make(name=name, insts=insts):
            L = LT.Layout(name)
            return L, place_rows(L, [cells_of(insts)])
        used = {n for _, _, p in insts for n in p.values()}
        produced = {p[c.outputs[0]] for _, c, p in insts}
        outside = {n for i, _, p in adder.instances if i not in {x[0] for x in insts} for n in p.values()}
        ports = sorted((used - produced) | {n for n in produced if n in outside or n in OUTPUTS})
        nets = sorted(n for n in used if sum(1 for _, _, p in insts for x in p.values() if x == n) > 1)
        finish(make, name, block(name, insts, ports), [(*first_pin(insts, p), p) for p in ports], nets)

    # the adder: SUM, CLA, P/G rows, bottom to top (data flows downward)
    def make_adder():
        L = LT.Layout("adder4")
        return L, place_rows(L, [cells_of(sm), cells_of(carry), cells_of(pg)])
    nets = sorted({n for _, _, p in adder.instances for n in p.values()})
    finish(make_adder, "adder4", adder, [(*first_pin(adder.instances, p), p) for p in INPUTS + OUTPUTS], nets)

    if stop_after_adder:
        return adder, ff
    # registered circuit, the friend's floor plan; each row has its own clock pin
    reg = registered_top(adder, ff, "cla4_reg")
    rb = {i[0]: i for i in reg.instances}
    rows = [[rb[f"fo_s{i}"] for i in range(4)],
            [rb["fi_c0"]] + sm + [rb["fo_c4"]],
            carry + [rb["fi_b3"]],
            pg + [rb["fi_a3"]],
            [rb[n] for n in ("fi_a0", "fi_a1", "fi_a2", "fi_b0", "fi_b1", "fi_b2")]]
    rows = [[(i, c, {k: (f"clk_r{r}" if v == "clk" else v) for k, v in p.items()}) for i, c, p in row] for r, row in enumerate(rows)]
    flat = [x for row in rows for x in row]
    clocks = [f"clk_r{r}" for r in range(len(rows)) if any("clk" in p for _, _, p in rows[r])]
    sch = Block("cla4_reg", [f"d_{p}" for p in INPUTS] + clocks, [f"q_{p}" for p in OUTPUTS], None, flat,
                "registered 4-bit adder, one clock pin per row")
    def make_reg():
        L = LT.Layout("cla4_reg")
        return L, place_rows(L, [cells_of(r) for r in rows])
    nets = sorted({n for _, _, p in flat for n in p.values()})
    port_pins = [(*first_pin(flat, p), p) for p in sch.inputs + sch.outputs]
    finish(make_reg, "cla4_reg", sch, port_pins, nets)
    Path("layout6_summary.json").write_text(json.dumps(RESULTS, indent=1))


if __name__ == "__main__":
    main()
