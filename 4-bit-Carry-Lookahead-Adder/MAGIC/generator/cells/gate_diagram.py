#!/usr/bin/env python3
"""Gate-level diagrams of the three adder blocks (P/G bit, carry block, sum bit), drawn from the
final netlist: every gate instance and every net of the block appears, nothing is drawn by hand.

Complex gates are drawn in their textbook form inside a dashed outline: AOI21 as AND2 into NOR2,
OAI21 as OR2 into NAND2, the AOI22 XOR as two AND2 into NOR2. Gates are placed in columns by logic
depth from the block inputs. A net is a wire when it can be routed without crossing a gate;
otherwise its sink is marked with the net name, as in a schematic with net labels.

Usage: python3 gate_diagram.py [outdir]   (default part1/documentation/figures)
Writes gate_<block>.pdf and .png for pg0, carry and sum0, and gate_blocks.json (gate tables).
"""
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Arc, Circle, FancyBboxPatch, PathPatch
from matplotlib.path import Path as MPath

from candidates import INPUTS, OUTPUTS
from final_flow import build, final_design
from top import adder_rows, partition

# ------------------------------------------------------------------ net names as maths
def tex(net):
    m = re.fullmatch(r"([a-z])(\d)_(\d)(b?)", net)          # g1_0 -> G_{1:0}
    if m:
        s = rf"{m.group(1).upper()}_{{{m.group(2)}:{m.group(3)}}}"
        return rf"$\overline{{{s}}}$" if m.group(4) else f"${s}$"
    m = re.fullmatch(r"([a-z])(\d)(b?)", net)               # g0b -> overline g_0
    if m:
        s = f"{m.group(1)}_{m.group(2)}"
        return rf"$\overline{{{s}}}$" if m.group(3) else f"${s}$"
    return net


# ------------------------------------------------------------------ gate symbols
BW, BH = 0.9, 0.8        # body of a 2-input AND/OR
BUB = 0.07
LW = 1.2


def _and(ax, x, y, h=BH, bubble=False):
    """AND body with its flat side at x, centred on y. Returns the output point."""
    w = BW * 0.55
    ax.plot([x, x], [y - h / 2, y + h / 2], "k", lw=LW)
    ax.plot([x, x + w], [y + h / 2, y + h / 2], "k", lw=LW)
    ax.plot([x, x + w], [y - h / 2, y - h / 2], "k", lw=LW)
    ax.add_patch(Arc((x + w, y), h, h, theta1=-90, theta2=90, lw=LW))
    xo = x + w + h / 2
    if bubble:
        ax.add_patch(Circle((xo + BUB, y), BUB, fill=False, lw=LW))
        xo += 2 * BUB
    return xo, y


def _or(ax, x, y, h=BH, bubble=False):
    """OR body with its back at x, centred on y. Returns the output point and the back curve depth."""
    d = 0.16 * h / BH
    w = BW
    back = MPath([(x, y + h / 2), (x + d * 1.6, y), (x, y - h / 2)], [MPath.MOVETO, MPath.CURVE3, MPath.CURVE3])
    top = MPath([(x, y + h / 2), (x + w * 0.65, y + h / 2), (x + w, y)], [MPath.MOVETO, MPath.CURVE3, MPath.CURVE3])
    bot = MPath([(x, y - h / 2), (x + w * 0.65, y - h / 2), (x + w, y)], [MPath.MOVETO, MPath.CURVE3, MPath.CURVE3])
    for p in (back, top, bot):
        ax.add_patch(PathPatch(p, fill=False, lw=LW))
    xo = x + w
    if bubble:
        ax.add_patch(Circle((xo + BUB, y), BUB, fill=False, lw=LW))
        xo += 2 * BUB
    return (xo, y), d


def _inv(ax, x, y, h=0.5):
    w = 0.45
    ax.add_patch(PathPatch(MPath([(x, y + h / 2), (x + w, y), (x, y - h / 2), (x, y + h / 2)]), fill=False, lw=LW))
    ax.add_patch(Circle((x + w + BUB, y), BUB, fill=False, lw=LW))
    return x + w + 2 * BUB, y


class Gate:
    """One placed gate instance: its symbol, input pins (net -> point) and output pin."""
    SPACE = 0.34          # distance between input pins

    def __init__(self, inst, kind, ins, out):
        self.inst, self.kind, self.ins, self.out = inst, kind, ins, out
        n = len(ins)
        self.h = {"inv": 0.6, "nand2": 0.9, "nor2": 0.9, "aoi21": 1.45, "oai21": 1.45, "xor_aoi22": 2.2, "xor_tg6": 2.5}[kind]
        self.w = {"inv": 0.9, "nand2": 1.25, "nor2": 1.35, "aoi21": 2.35, "oai21": 2.45, "xor_aoi22": 2.4, "xor_tg6": 2.4}[kind]
        self.pins = {}

    def draw(self, ax, x, y):
        """x: left edge of the input stubs; y: centre."""
        self.x, self.y = x, y
        k, stub = self.kind, 0.22
        if k == "inv":
            xo, yo = _inv(ax, x + stub, y)
            self.pins = {0: (x, y)}
            ax.plot([x, x + stub], [y, y], "k", lw=LW)
        elif k in ("nand2", "nor2"):
            ys = [y + self.SPACE / 2 + 0.06, y - self.SPACE / 2 - 0.06]
            if k == "nand2":
                xo, yo = _and(ax, x + stub, y, bubble=True)
                ends = [x + stub] * 2
            else:
                (xo, yo), d = _or(ax, x + stub, y, bubble=True)
                ends = [x + stub + d * 0.75] * 2
            for i, (yy, e) in enumerate(zip(ys, ends)):
                ax.plot([x, e], [yy, yy], "k", lw=LW)
                self.pins[i] = (x, yy)
        elif k in ("aoi21", "oai21"):
            # first stage (AND for AOI, OR for OAI) on inputs 0 and 1, top; input 2 straight to the second stage
            y1 = y + 0.3
            ys = [y1 + 0.2, y1 - 0.2]
            if k == "aoi21":
                xo1, _ = _and(ax, x + stub, y1, h=0.62)
                ends = [x + stub] * 2
            else:
                (xo1, _), d = _or(ax, x + stub, y1, h=0.62)
                ends = [x + stub + d * 0.7] * 2
            for i, (yy, e) in enumerate(zip(ys, ends)):
                ax.plot([x, e], [yy, yy], "k", lw=LW)
                self.pins[i] = (x, yy)
            x2 = xo1 + 0.18
            y2 = y + 0.06
            a_in, c_in = y2 + 0.2, y2 - 0.2
            if k == "aoi21":
                (xo, yo), d2 = _or(ax, x2, y2, h=0.75, bubble=True)
                e2 = x2 + d2 * 0.75
            else:
                xo, yo = _and(ax, x2, y2, h=0.75, bubble=True)
                e2 = x2
            ax.plot([xo1, xo1 + 0.08, xo1 + 0.08, e2], [y1, y1, a_in, a_in], "k", lw=LW)
            yc = y - 0.5
            ax.plot([x, x + 0.6 * (x2 - x), x + 0.6 * (x2 - x), e2], [yc, yc, c_in, c_in], "k", lw=LW)
            self.pins[2] = (x, yc)
        elif k == "xor_aoi22":
            # inputs: p, pb, c (c is inverted inside the cell); s = NOT(p.c + pb.cb)
            ya, yb = y + 0.55, y - 0.55
            xa, _ = _and(ax, x + 0.95, ya, h=0.62)
            xb, _ = _and(ax, x + 0.95, yb, h=0.62)
            x2 = xa + 0.2
            (xo, yo), d2 = _or(ax, x2, y, h=0.8, bubble=True)
            e2 = x2 + d2 * 0.75
            ax.plot([xa, xa + 0.1, xa + 0.1, e2], [ya, ya, y + 0.2, y + 0.2], "k", lw=LW)
            ax.plot([xb, xb + 0.1, xb + 0.1, e2], [yb, yb, y - 0.2, y - 0.2], "k", lw=LW)
            # p -> upper AND top input, pb -> lower AND top input, c -> upper AND bottom input and the inverter
            yp, ypb, yc = ya + 0.2, yb + 0.2, y + 0.08
            ax.plot([x, x + 0.9], [yp, yp], "k", lw=LW)
            ax.plot([x, x + 0.9], [ypb, ypb], "k", lw=LW)
            ax.plot([x, x + 0.3, x + 0.3, x + 0.9], [yc, yc, ya - 0.2, ya - 0.2], "k", lw=LW)
            ax.add_patch(Circle((x + 0.3, yc), 0.035, color="k"))
            xi, _ = _inv(ax, x + 0.36, yb - 0.35, h=0.32)
            ax.plot([x + 0.3, x + 0.3, x + 0.36], [yc, yb - 0.35, yb - 0.35], "k", lw=LW)
            ax.plot([xi, xi + 0.05, xi + 0.05, x + 0.9], [yb - 0.35, yb - 0.35, yb - 0.2, yb - 0.2], "k", lw=LW)
            ax.text(xi + 0.02, yb - 0.5, r"$\overline{c}$", fontsize=7, ha="left", va="top")
            self.pins = {0: (x, yp), 1: (x, ypb), 2: (x, yc)}
        elif k == "xor_tg6":
            # inputs: p, pb, c. c is inverted inside the cell; two transmission gates pass p (c = 0) or pb (c = 1) to s
            ya, yb = y + 0.42, y - 0.48
            xt = x + 1.25
            yp, ypb, yc = ya, yb, y - 0.95

            def tg(cx, yy, top, bot):
                ax.add_patch(Polygon([(cx - 0.17, yy + 0.13), (cx - 0.17, yy - 0.13), (cx + 0.17, yy)], closed=True, fill=False, lw=LW))
                ax.add_patch(Polygon([(cx + 0.17, yy + 0.13), (cx + 0.17, yy - 0.13), (cx - 0.17, yy)], closed=True, fill=False, lw=LW))
                ax.add_patch(Circle((cx, yy + 0.155), 0.035, fill=False, lw=LW))
                ax.plot([cx, cx], [yy + 0.19, yy + 0.27], "k", lw=LW)
                ax.plot([cx, cx], [yy - 0.07, yy - 0.13], "k", lw=LW)
                ax.text(cx, yy + 0.29, top, fontsize=7, ha="center", va="bottom")
                ax.text(cx, yy - 0.19, bot, fontsize=7, ha="center", va="top")
            tg(xt, ya, "$c$", r"$\overline{c}$")
            tg(xt, yb, r"$\overline{c}$", "$c$")
            ax.plot([x, xt - 0.17], [yp, yp], "k", lw=LW)
            ax.plot([x, xt - 0.17], [ypb, ypb], "k", lw=LW)
            xs = xt + 0.55
            ax.plot([xt + 0.17, xs, xs], [ya, ya, yb], "k", lw=LW)
            ax.plot([xt + 0.17, xs], [yb, yb], "k", lw=LW)
            ax.add_patch(Circle((xs, (ya + yb) / 2), 0.035, color="k"))
            xo, yo = xs + 0.35, (ya + yb) / 2
            ax.plot([xs, xo], [yo, yo], "k", lw=LW)
            xi, _ = _inv(ax, x + 0.55, yc, h=0.32)
            ax.plot([x, x + 0.55], [yc, yc], "k", lw=LW)
            ax.plot([xi, xi + 0.2], [yc, yc], "k", lw=LW)
            ax.text(xi + 0.22, yc, r"$\overline{c}$", fontsize=7, ha="left", va="center")
            self.pins = {0: (x, yp), 1: (x, ypb), 2: (x, yc)}
        self.outpin = (xo, yo)
        if k in ("aoi21", "oai21", "xor_aoi22", "xor_tg6"):
            name = {"aoi21": "AOI21", "oai21": "OAI21", "xor_aoi22": "AOI22 XOR", "xor_tg6": "TG6 XOR (one cell)"}[k]
            bx = x + (0.2 if k in ("xor_aoi22", "xor_tg6") else 0.12)
            ax.add_patch(FancyBboxPatch((bx, y - self.h / 2 - 0.02), xo - bx + 0.07, self.h,
                                        boxstyle="round,pad=0.02", fill=False, ls=(0, (3, 2)), lw=0.7, ec="#777777"))
            ax.text(bx + 0.06, y + self.h / 2 + 0.04, name, fontsize=6.5, color="#555555", va="bottom")
        ax.text((x + xo) / 2, y - self.h / 2 - 0.08, self.inst, fontsize=6, color="#1f5fa8", ha="center", va="top")


KIND = {"inv": "inv", "nand2": "nand2", "nor2": "nor2", "aoi21": "aoi21", "oai21": "oai21", "xor_aoi22": "xor_aoi22", "xor_tg6": "xor_tg6"}
ORDER = {"inv": ["a"], "nand2": ["i0", "i1"], "nor2": ["i0", "i1"], "aoi21": ["a", "b", "c"], "oai21": ["a", "b", "c"],
         "xor_aoi22": ["p", "pb", "c"], "xor_tg6": ["p", "pb", "c"]}
OUTPIN = {"inv": "y", "nand2": "y", "nor2": "y", "aoi21": "y", "oai21": "y", "xor_aoi22": "s", "xor_tg6": "s"}


def gates_of(tile):
    out = []
    for inst, cell, pins in tile.instances:
        base = cell.name.split("_x")[0].split("_fn")[0]
        kind = KIND.get(base, KIND.get(base.split("_")[0], base))
        out.append(Gate(inst, kind, [pins[p] for p in ORDER[kind]], pins[OUTPIN[kind]]))
    return out


def draw_block(name, tile, block_inputs, block_outputs, png, title):
    gates = gates_of(tile)
    drv = {g.out: g for g in gates}
    # logic depth from the block inputs
    level = {}

    def lev(g):
        if g.inst not in level:
            level[g.inst] = 1 + max((lev(drv[n]) if n in drv else 0) for n in g.ins)
        return level[g.inst]
    for g in gates:
        lev(g)
    ncol = max(level.values())
    cols = [[g for g in gates if level[g.inst] == c] for c in range(1, ncol + 1)]
    # rows: order by the mean height of what feeds each gate, two passes
    ypos = {n: -i for i, n in enumerate(block_inputs)}
    for _ in range(3):
        for col in cols:
            def key(g):
                ys = [ypos.get(n, 0) for n in g.ins]
                return -sum(ys) / len(ys)
            col.sort(key=key)
            yy = 0.0
            for g in col:
                yy -= g.h / 2
                ypos[g.out] = yy
                g._y = yy
                yy -= g.h / 2 + 0.55
    # vertical centring of each column
    span = max(sum(g.h + 0.55 for g in col) for col in cols)
    for col in cols:
        tot = sum(g.h + 0.55 for g in col)
        for g in col:
            g._y -= (span - tot) / 2
    # input pins, spread over the height
    nin = len(block_inputs)
    in_y = {n: -span * (i + 0.5) / nin for i, n in enumerate(block_inputs)}

    # nets and their tracks: one vertical track per net in the channel right of its driver
    sinks = {}
    for g in gates:
        for i, n in enumerate(g.ins):
            sinks.setdefault(n, []).append((g, i))
    chan_nets = {c: [] for c in range(0, ncol + 1)}
    for n in sinks:
        c = level[drv[n].inst] if n in drv else 0
        chan_nets[c].append(n)
    track_w = 0.2
    xs, x = {}, 0.0
    x_in = 0.0
    x += 0.5
    chan_x = {}
    for c in range(0, ncol + 1):
        if c > 0:
            xs[c] = x
            x += max(g.w for g in cols[c - 1])
        nets = chan_nets.get(c, [])
        chan_x[c] = x + 0.25
        x += 0.5 + track_w * len(nets)
    width = x + 1.4
    fig, ax = plt.subplots(figsize=(min(16, 1.0 * width), min(11, 0.62 * (span + 1.2) + 0.6)))
    ax.set_aspect("equal")
    ax.axis("off")
    for c in range(1, ncol + 1):
        for g in cols[c - 1]:
            g.draw(ax, xs[c], g._y)
    boxes = [(g.x, g.y - g.h / 2 - 0.15, g.outpin[0] + 0.05, g.y + g.h / 2 + 0.15) for g in gates]

    def clear(y, x0, x1):
        return not any(b[0] < x1 and b[2] > x0 and b[1] < y < b[3] for b in boxes)

    for n, lst in sinks.items():
        c = level[drv[n].inst] if n in drv else 0
        tx = chan_x[c] + track_w * chan_nets[c].index(n)
        if n in drv:
            sx, sy = drv[n].outpin
        else:
            sx, sy = x_in, in_y[n]
            ax.text(sx - 0.08, sy, tex(n), fontsize=9, ha="right", va="center")
            ax.add_patch(Circle((sx, sy), 0.04, fill=False, lw=LW))
        ys = [sy]
        wired = []
        for g, i in lst:
            px, py = g.pins[i]
            if clear(py, tx, px):
                ax.plot([tx, px], [py, py], "k", lw=LW)
                ys.append(py)
                wired.append(py)
            else:
                ax.plot([px - 0.3, px], [py, py], "k", lw=LW)
                ax.text(px - 0.32, py, tex(n), fontsize=7.5, ha="right", va="center", color="#b03a2e")
        ax.plot([sx, tx], [sy, sy], "k", lw=LW)
        if len(ys) > 1:
            ax.plot([tx, tx], [min(ys), max(ys)], "k", lw=LW)
        for py in wired:
            if py not in (min(ys), max(ys)) or len(wired) + 1 > 2:
                ax.add_patch(Circle((tx, py), 0.035, color="k"))
        if n in drv and len(lst) > len(wired) or (n in drv and n in block_outputs):
            pass
    for g in gates:
        if g.out in block_outputs and g.out in sinks:
            # used here and by another block: name it above its wire
            ox, oy = g.outpin
            ax.text(ox + 0.08, oy + 0.1, tex(g.out), fontsize=9, ha="left", va="bottom")
        elif g.out in block_outputs or g.out not in sinks:
            ox, oy = g.outpin
            ax.plot([ox, ox + 0.35], [oy, oy], "k", lw=LW)
            ax.add_patch(Circle((ox + 0.39, oy), 0.04, fill=False, lw=LW))
            ax.text(ox + 0.47, oy, tex(g.out), fontsize=9, ha="left", va="center")
        elif any(not clear(g2.pins[i][1], chan_x[level[g.inst]], g2.pins[i][0]) for g2, i in sinks[g.out]):
            ox, oy = g.outpin
            ax.text(ox + 0.05, oy + 0.08, tex(g.out), fontsize=7.5, ha="left", va="bottom", color="#b03a2e")
    ax.set_xlim(-1.0, width)
    ax.set_ylim(-span - 0.8, 0.7)
    ax.set_title(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(png.with_suffix(".pdf"), bbox_inches="tight", pad_inches=0.05)
    fig.savefig(png, dpi=200, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return gates, level


EQ = {"nand2": lambda a: rf"$\overline{{{a[0]}\,{a[1]}}}$", "nor2": lambda a: rf"$\overline{{{a[0]} + {a[1]}}}$",
      "inv": lambda a: rf"$\overline{{{a[0]}}}$", "aoi21": lambda a: rf"$\overline{{{a[0]}\,{a[1]} + {a[2]}}}$",
      "oai21": lambda a: rf"$\overline{{({a[0]} + {a[1]})\,{a[2]}}}$",
      "xor_aoi22": lambda a: rf"$\overline{{{a[0]}\,{a[2]} + {a[1]}\,\overline{{{a[2]}}}}}$",
      "xor_tg6": lambda a: rf"${a[1]}\,{a[2]} + {a[0]}\,\overline{{{a[2]}}}$"}


def main():
    from cellgen import config as cfg
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else cfg.PART1 / "documentation" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    label, sizes, flips, tag = final_design()
    adder = build(label, sizes, flips, "cla_final")
    tiles = {t.name: t for row in partition(adder, adder_rows(adder), INPUTS + OUTPUTS) for t in row}
    table = {}
    for name, title in (("pg0", "P/G block, bit 0"), ("carry", "Carry block (prefix tree and final carries)"),
                        ("sum0", "Sum block, bit 0")):
        tile = tiles[name]
        made = {pins[o] for _, cell, pins in tile.instances for o in cell.outputs}
        used = {n for _, cell, pins in tile.instances for p, n in pins.items() if p not in cell.outputs and p not in ("vdd", "gnd")}
        ins = [n for n in tile.inputs if n not in made and n in used]
        # block outputs: nets made here and used outside this block
        others = {n for t in tiles.values() if t.name != name for _, cell, pins in t.instances for p, n in pins.items()
                  if p not in cell.outputs}
        outs = sorted(n for n in made if n in others or n in OUTPUTS)
        ins.sort(key=lambda n: (n.rstrip("b")[-1:], n))
        gates, level = draw_block(name, tile, ins, outs, out / f"gate_{name}.png", cfg.plot_title("1", f"gate-level-{name}"))
        strip = lambda n: tex(n).strip("$")
        table[name] = dict(inputs=ins, outputs=outs, gates=[
            dict(inst=g.inst, gate={"xor_aoi22": "AOI22 XOR", "xor_tg6": "TG6 XOR"}.get(g.kind, g.kind.upper()), level=level[g.inst],
                 inputs=g.ins, output=g.out, expr=EQ[g.kind]([strip(n) for n in g.ins]))
            for g in sorted(gates, key=lambda g: (level[g.inst], g.inst))])
        print(name, len(gates), "gates", "inputs", ins, "outputs", outs)
    (out / "gate_blocks.json").write_text(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
