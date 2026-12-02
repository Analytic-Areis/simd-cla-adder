#!/usr/bin/env python3
"""Supply-voltage sweep of the registered 4-bit adder, post-layout (extracted netlist).

At each VDD the whole circuit runs from that supply: the adder, the flip-flops, the input drivers, the clock buffers
and the load inverters. The same 324-cycle input sequence as the 1.8 V clock search (the brief's vector, the slowest
changes found, random additions) is applied, and the shortest clock period with no wrong output is found:
the period is doubled from an estimate until the circuit works, then halved by bisection to 1%.
Pavg is the supply current of the circuit under test at that period, times VDD.

usage:  python3 undervolt.py [vdd ...]          (default 1.8 1.6 1.4 1.2 1.0 0.9 0.8 0.7 0.6 0.5)
writes: ../results/final/undervolt/v<vdd>.json, and ../results/final/undervolt.json with every VDD done so far
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import final_flow as F                      # noqa: E402
from postlayout import ExtractedCell        # noqa: E402
from registered import REG_INPUTS, REG_OUTPUTS, run_system, vector_set  # noqa: E402

OUT = F.FINAL / "undervolt"
T18 = 880.9e-12                              # verified 1.8 V limit (system.json), the starting estimate
CAP = 200e-9                                 # longest period tried


def guess(vdd, vt=0.45, alpha=1.3):
    """alpha-power-law estimate of how the period grows as VDD drops"""
    f = lambda v: v / max(v - vt, 0.05) ** alpha
    return T18 * f(vdd) / f(1.8)


def search(vdd):
    label, sizes, flips, tag = F.final_design()
    work = F.cfg.PART1 / "layout" / "integrated" / "registered"
    ext = ExtractedCell(work / "reg_final_top.spice", "reg_final", REG_INPUTS, REG_OUTPUTS)
    states = vector_set(critical_states=F.system_critical_pairs(tag), count=200)
    sim = F.cfg.PART1 / "simulations" / "timing" / "undervolt" / f"v{vdd:.2f}"
    hist = []

    def run(T):
        step = f"{max(5e-12, T / 176) * 1e12:.1f}p"
        r = run_system(ext, T, states, sim, f"T{int(T * 1e13)}", tstep=step, vdd=vdd)
        hist.append(dict(period_ps=round(T * 1e12, 1), errors=r["errors"], pavg_uw=round(r.get("pavg_w", float("nan")) * 1e6, 3),
                         note=r.get("note", "")[:80]))
        print(f"VDD {vdd:.2f} T {T * 1e12:.1f} ps errors {r['errors']}", flush=True)
        return r

    hi, good, lo = guess(vdd), None, None
    while hi <= CAP:
        r = run(hi)
        if r["errors"] == 0:
            good = r
            break
        lo, hi = hi, hi * 2
    out = dict(vdd=vdd, vectors=len(states), history=hist)
    if good is None:
        out.update(works=False, note=f"wrong outputs at every period up to {CAP * 1e9:.0f} ns")
    else:
        lo = lo or hi / 2
        while (hi - lo) / hi > 0.01:
            mid = (hi + lo) / 2
            r = run(mid)
            if r["errors"] == 0:
                hi, good = mid, r
            else:
                lo = mid
        out.update(works=True, min_period_ps=round(hi * 1e12, 1), fmax_ghz=round(1e-9 / hi, 4),
                   pavg_uw=round(good["pavg_w"] * 1e6, 3), energy_per_cycle_pj=round(good["pavg_w"] * hi * 1e12, 4))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"v{vdd:.2f}.json").write_text(json.dumps(out, indent=1))
    merge()
    return out


def merge():
    rows = sorted((json.loads(f.read_text()) for f in OUT.glob("v*.json")), key=lambda r: -r["vdd"])
    (F.FINAL / "undervolt.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    vdds = [float(v) for v in sys.argv[1:]] or [1.8, 1.6, 1.4, 1.2, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5]
    with Pool(min(10, len(vdds))) as pool:
        for r in pool.imap_unordered(search, vdds):
            print("DONE", {k: v for k, v in r.items() if k != "history"}, flush=True)
    print("UNDERVOLT_DONE", flush=True)
