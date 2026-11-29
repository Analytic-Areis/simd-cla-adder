#!/usr/bin/env python3
"""Figures for the draft 5 report that the measurement runs do not already make.

  sims   pre- and post-layout waveforms of every gate and the flip-flop (ngspice's own plot window, course plot
         titles) and each gate's worst delays -> gate_delays.json; then the registered circuit, schematic and
         extracted, on annotated additions and at each verified clock
Post-layout netlists are the ones extracted from the draft 6 layouts (MAGIC/<group>/<cell>.spice).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEN = HERE.parent
MAGIC = GEN.parent
sys.path.insert(0, str(GEN / "cells"))

import numpy as np   # noqa: E402
import matplotlib   # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402

from arcs import TB_CELLS, crossings, euler_walk   # noqa: E402
from cellgen import config as cfg, parse_flat   # noqa: E402
from cellgen.bench import pwl_lines   # noqa: E402
from cellgen.sim import run_ngspice   # noqa: E402
from cellgen.switchlevel import evaluate   # noqa: E402
from dff import final_dff   # noqa: E402
from final_flow import FINAL, build, final_design   # noqa: E402
from library import aoi21, inv, nand, nor, oai21, xor_tg6   # noqa: E402
from postlayout import ExtractedCell   # noqa: E402
from registered import REG_INPUTS, REG_OUTPUTS, registered_top, run_system   # noqa: E402

FIG = HERE / "figures"
WORK = HERE / "work"
MODEL = GEN / "spice" / "models" / "TSMC_180nm.txt"

# gate name in the report, library cell (schematic), layout cell, free inputs, complement inputs, outputs
GATES = [
    ("Inverter", inv(1.0), "inv_x1", ["a"], {}, ["y"]),
    ("NAND2", nand(2, 1.0), "nand2_x1", ["i0", "i1"], {}, ["y"]),
    ("NOR2", nor(2, 1.0), "nor2_x1", ["i0", "i1"], {}, ["y"]),
    ("AOI21", aoi21(1.0), "aoi21_x1", ["a", "b", "c"], {}, ["y"]),
    ("OAI21", oai21(1.0), "oai21_x1", ["a", "b", "c"], {}, ["y"]),
    ("TG6 XOR (sum)", xor_tg6(1.0), "xor_tg6_x1", ["p", "c"], {"pb": "p"}, ["s"]),
    ("AOI21, both stacks flipped", aoi21(1.0, True, True), "aoi21_fnp_x1", ["a", "b", "c"], {}, ["y"]),
    ("OAI21, NMOS stack flipped", oai21(1.0, True, False), "oai21_fn_x1", ["a", "b", "c"], {}, ["y"]),
    ("OAI21, both stacks flipped", oai21(1.0, True, True), "oai21_fnp_x1", ["a", "b", "c"], {}, ["y"]),
]


def extracted(name, group="Logic_Gates"):
    return MAGIC / group / f"{name}.spice"


def walk_vectors(free, comp, steps=None):
    """Euler walk over the free inputs: every single-input change from every state."""
    walk = euler_walk(len(free)) if len(free) > 1 else [0, 1, 0, 1, 0]
    if steps:
        walk = walk[:steps + 1]
    out = []
    for s in walk:
        v = {p: (s >> k) & 1 for k, p in enumerate(free)}
        for c, src in comp.items():
            v[c] = 1 - v[src]
        out.append(v)
    return out


def simulate(cell, ins, outs, vectors, tag, period=1.0e-9):
    """Inputs through tb_x1 then tb_x2 drivers, each output into the 20/10 lambda inverter."""
    WORK.mkdir(parents=True, exist_ok=True)
    model = os.path.relpath(MODEL, WORK)
    net = f"* {tag}\n.include {model}\n.options reltol=1e-4\nVDD vdd gnd 1.8\n" + cell.spice() + TB_CELLS
    for p in ins:
        net += pwl_lines(f"V{p}", f"src_{p}", [1 - v[p] for v in vectors], period, 20e-12)
        net += f"Xs_{p} src_{p} drv_{p} vdd gnd tb_x1\nXd_{p} drv_{p} {p} vdd gnd tb_x2\n"
    for o in outs:
        net += f"Xl_{o} {o} lo_{o} vdd gnd tb_x1\n"
    net += f"X0 {' '.join(cell.ports[:-2])} vdd gnd {cell.name}\n"
    total = len(vectors) * period
    net += (f".tran 5p {total:.5e}\n.control\nset wr_singlescale\nset wr_vecnames\nrun\n"
            f"wrdata {tag}.txt {' '.join(f'v({n})' for n in ins + outs)}\nquit\n.endc\n.end\n")
    cir = WORK / f"{tag}.cir"
    cir.write_text(net)
    _, res = run_ngspice(cir, timeout=1200)
    wave = WORK / f"{tag}.txt"
    if not wave.exists():
        raise RuntimeError(f"{tag}: {res.stderr[-300:]}")
    names = wave.read_text().split("\n", 1)[0].split()
    data = np.loadtxt(wave, skiprows=1)
    wave.unlink()
    col = {n.lower(): i for i, n in enumerate(names)}
    return data[:, 0], {n: data[:, col[f"v({n})"]] for n in ins + outs}


def delays(t, waves, free, outs, vectors, devices, period=1.0e-9):
    """Worst tpLH and tpHL over the single-input changes, and output level errors."""
    worst = {"tplh_ps": 0.0, "tphl_ps": 0.0}
    errors = 0
    for k in range(1, len(vectors)):
        changed = [p for p in free if vectors[k][p] != vectors[k - 1][p]]
        lo, hi = np.searchsorted(t, [k * period, (k + 1) * period])
        tw = t[lo:hi + 1]
        old, _ = evaluate(devices, vectors[k - 1])
        new, _ = evaluate(devices, vectors[k])
        for o in outs:
            v = waves[o][lo:hi + 1]
            if (new[o] and v[-1] < 1.62) or (not new[o] and v[-1] > 0.18):
                errors += 1
            if old[o] == new[o] or len(changed) != 1:
                continue
            tin = crossings(tw, waves[changed[0]][lo:hi + 1])
            cr = crossings(tw, v)
            if len(cr) and len(tin):
                key = "tplh_ps" if new[o] else "tphl_ps"
                worst[key] = max(worst[key], (cr[-1] - tin[0]) * 1e12)
    worst["errors"] = errors
    return {k: round(v, 2) if isinstance(v, float) else v for k, v in worst.items()}


def ng_shot(cir, signals, title, png, period=None, xlimit=None):
    """ngspice's own plot window for `cir`: the signals stacked 2 V apart, first one on top."""
    from ngspice_shot import shoot
    n = len(signals)
    traces = [f"v({s})+{2 * (n - 1 - k)}" if k < n - 1 else f"v({s})" for k, s in enumerate(signals)]
    for attempt in range(3):
        try:
            return shoot(cir, traces, png, title=title, ylimit=(-0.5, 2 * n), xlimit=xlimit, timeout=1800)
        except Exception as exc:
            print("ngspice shot retry", png.name, type(exc).__name__, str(exc)[:200], flush=True)
    raise RuntimeError(f"no ngspice window for {png.name}")


def plot_waves(t, waves, ins, outs, title, png):
    sig = ins + outs
    fig, axes = plt.subplots(len(sig), 1, figsize=(9, 0.62 * len(sig) + 1.0), sharex=True)
    axes = np.atleast_1d(axes)
    for ax, n in zip(axes, sig):
        ax.plot(t * 1e9, waves[n], color="#c0392b" if n in outs else "#1f5fa8", lw=1.1)
        ax.set_ylim(-0.2, 2.0)
        ax.set_yticks([0, 1.8])
        ax.tick_params(labelsize=7)
        ax.set_ylabel(n, rotation=0, ha="right", va="center", fontsize=8)
        ax.grid(alpha=0.3)
    axes[-1].set_xlabel("time (ns)", fontsize=8)
    fig.suptitle(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(png, dpi=150)
    plt.close(fig)



def stage_gates():
    FIG.mkdir(exist_ok=True)
    table = {}
    for nice, cell, lay, free, comp, outs in GATES:
        ins = free + list(comp)
        vecs = walk_vectors(free, comp)
        devs = parse_flat(cell.spice(), cell.name)
        ext = ExtractedCell(extracted(lay), f"{lay}x", ins, outs)
        row = {}
        for view, c, q in (("schematic", cell, "3"), ("post-layout", ext, "5")):
            t, w = simulate(c, ins, outs, vecs, f"{lay}_{view}")
            row[view] = delays(t, w, free, outs, vecs, devs)
            ng_shot(WORK / f"{lay}_{view}.cir", ins + outs, cfg.plot_title(q, f"{lay}-{view}"), FIG / f"gate_{lay}_{view}.png")
        table[nice] = dict(cell=lay, transistors=cell.transistor_count, **row)
        print(nice, row, flush=True)
    (HERE / "gate_delays.json").write_text(json.dumps(table, indent=1))


def stage_sims():
    stage_gates()
    stage_dff()
    stage_system()


def stage_dff():
    """Flip-flop function: D changes between clock edges, Q follows on each rising edge."""
    p = json.loads((FINAL / "dff.json").read_text())
    cell = final_dff()
    ext = ExtractedCell(extracted(cell.name, "D_Flip_Flop"), "dffx", ["d", "clk"], ["q"])
    period = 2e-9
    d_bits = [0, 1, 1, 0, 1, 0, 0, 1, 1, 0]
    for view, c, q in (("schematic", cell, "3"), ("post-layout", ext, "5")):
        WORK.mkdir(parents=True, exist_ok=True)
        model = os.path.relpath(MODEL, WORK)
        net = f"* dff {view}\n.include {model}\n.options reltol=1e-4\nVDD vdd gnd 1.8\n" + c.spice() + TB_CELLS
        # D changes a quarter period after each rising edge, the clock rises every 2 ns
        pts = ["0 1.8"]
        cur = 1.8
        for k, b in enumerate(d_bits):
            lvl = 0.0 if b else 1.8
            tt = k * period + 0.5e-9
            if lvl != cur:
                pts += [f"{tt:.4e} {cur}", f"{tt + 20e-12:.4e} {lvl}"]
                cur = lvl
        clk = " ".join(f"{(k * period + 1e-9):.4e} 1.8 {(k * period + 1e-9 + 20e-12):.4e} 0 {(k * period + 2e-9 - 20e-12):.4e} 0 {(k * period + 2e-9):.4e} 1.8"
                       for k in range(len(d_bits)))
        net += f"Vd sd gnd PWL({' '.join(pts)})\nXd sd d vdd gnd tb_x1\n"
        net += f"Vc sc gnd PWL(0 1.8 {clk})\nXc sc clk vdd gnd tb_x2\n"
        net += f"X0 d clk q vdd gnd {c.name}\nXl q ql vdd gnd tb_x1\nCload q gnd {p['load_ff']}f\n"
        total = len(d_bits) * period
        net += (f".tran 5p {total:.4e}\n.control\nset wr_singlescale\nset wr_vecnames\nrun\nwrdata dff_{view}.txt v(clk) v(d) v(q)\nquit\n.endc\n.end\n")
        cir = WORK / f"dff_{view}.cir"
        cir.write_text(net)
        run_ngspice(cir, timeout=600)
        data = np.loadtxt(WORK / f"dff_{view}.txt", skiprows=1)
        t = data[:, 0]
        ng_shot(cir, ["clk", "d", "q"], cfg.plot_title(q, f"tspc-dff-{view}"), FIG / f"dff_{view}.png")
    print("dff plotted", flush=True)


def stage_system():
    """Full registered circuit, schematic and extracted, on a few annotated additions."""
    label, sizes, flips, _ = final_design()
    adder = build(label, sizes, flips, "cla_final")
    sch = registered_top(adder, final_dff(), "reg_sch")
    post = ExtractedCell(GEN / "layout" / "integrated" / "registered" / "reg_final_top.spice", "regpost", REG_INPUTS, REG_OUTPUTS)
    adds = [(7, 1, 0), (15, 0, 1), (5, 10, 0), (12, 9, 1), (3, 6, 0), (15, 15, 1), (0, 0, 0), (9, 7, 0)]
    states = [a | (b << 4) | (c << 8) for a, b, c in adds]
    period = 2e-9
    for view, top, q in (("schematic", sch, "6"), ("post-layout", post, "8")):
        res = run_system(top, period, states, WORK / "system", f"sys_{view}", plot=True)
        z = np.load(WORK / "system" / f"sys_{view}.npz")
        names = [str(n).lower() for n in z["names"]]
        d = z["data"]
        col = {n: i for i, n in enumerate(names)}
        t = d[:, 0] * 1e9
        edges = 2 * period + np.arange(len(states) + 3) * period
        fig, axes = plt.subplots(8, 1, figsize=(10, 6.6), sharex=True)
        rows = [("clk", "v(clk)")] + [(f"q_s{i}", f"v(q_s{i})") for i in range(4)] + [("q_c4", "v(q_c4)")]
        for ax, (lab, key) in zip(axes[:6], rows):
            ax.plot(t, d[:, col[key]], lw=1.0, color="#c0392b" if lab != "clk" else "#555555")
            ax.set_ylabel(lab, rotation=0, ha="right", va="center", fontsize=8)
            ax.set_ylim(-0.2, 2.0)
            ax.set_yticks([])
            ax.grid(alpha=0.3)
        for k, (a, b, c) in enumerate(adds):
            axes[6].text((edges[k] - 0.25 * period) * 1e9, 0.5, f"{a}+{b}+{c}", ha="center", fontsize=7)
            axes[7].text((edges[k + 2] - 0.5 * period) * 1e9, 0.5, f"{a + b + c}", ha="center", fontsize=7, color="#c0392b")
        axes[6].set_ylabel("inputs", rotation=0, ha="right", va="center", fontsize=8)
        axes[7].set_ylabel("expected\nsum", rotation=0, ha="right", va="center", fontsize=8)
        for ax in axes[6:]:
            ax.set_yticks([])
            ax.set_ylim(0, 1)
        axes[-1].set_xlabel("time (ns)", fontsize=8)
        fig.suptitle(cfg.plot_title(q, f"registered-adder-{view}") + f"  ({res['errors']} wrong samples)", fontsize=9)
        fig.tight_layout()
        fig.savefig(FIG / f"system_{view}_annotated.png", dpi=150)
        plt.close(fig)
        ng_shot(WORK / "system" / f"sys_{view}.cir", ["clk", "q_c4", "q_s3", "q_s2", "q_s1", "q_s0"],
                cfg.plot_title(q, f"registered-adder-{view}"), FIG / f"system_{view}.png")
        (FIG / f"system_{view}.json").write_text(json.dumps({"period_ps": 2000, "errors": res["errors"]}))
        print("system", view, res["errors"], "errors", flush=True)
    sysj = json.loads((FINAL / "system.json").read_text())
    for view, top, q, key in (("schematic", sch, "6", "schematic"), ("post-layout", post, "10", "postlayout")):
        tmin = sysj[key]["min_period_ps"] * 1e-12
        res = run_system(top, tmin, states, WORK / "system", f"sys_{view}_fmax")
        (FIG / f"system_{view}_fmax.json").write_text(json.dumps({"period_ps": sysj[key]["min_period_ps"], "errors": res["errors"]}))
        ng_shot(WORK / "system" / f"sys_{view}_fmax.cir", ["clk", "q_c4", "q_s3", "q_s2", "q_s1", "q_s0"],
                cfg.plot_title(q, f"registered-adder-{view}-T{sysj[key]['min_period_ps']:g}ps"), FIG / f"system_{view}_fmax.png")
        print("system fmax", view, res["errors"], "errors", flush=True)



if __name__ == "__main__":
    globals()[f"stage_{sys.argv[1]}"]()
