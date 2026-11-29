#!/usr/bin/env python3
"""Floor-plan trial for the adder: the same gates in three placements, compared by the extracted capacitance of
every net (no simulation).

  adder4       draft 7 as built: SUM / CLA / PG rows, cells in signal-flow order, sums packed at the left
  adder4_col   same three rows, but each bit's P/G gates, carry gates and TG6 sum share one vertical column
  adder4_sl    one row per bit (bit slices): P/G gates, that bit's carry gates, its TG6 sum; C4 gates on bit 3

Every layout: DRC, extraction, LVS against the adder schematic. Output: layout_variants.json (cap per net, fF).
usage:  python3 layout_variants.py
"""
import json
import re
from collections import defaultdict
from pathlib import Path

import layout6 as P1
import layout_top as LT

LC = P1.LC
_place = LT.Layout.place


def _place_named(self, cell, inst, x, y, nets):
    """as Layout.place, and name the instance so extracted nets read <inst>/<pin>"""
    _place(self, cell, inst, x, y, nets)
    self.cmds.append(f"identify {inst}")


LT.Layout.place = _place_named
BIT = 224                                   # P/G bit slice width (NAND2 + NOR2 + AOI21 + OAI21)


def place_at(L, y, groups):
    """groups = [(column start x, [instances])]: each group starts at its column or right after the previous one"""
    x = 0
    for x0, insts in groups:
        x = max(x, x0)
        for inst, cell, pins in insts:
            L.place(cell.name, inst, x, y, dict(pins))
            x += LC.SIZE[cell.name][0]
    L.row(0, x, y, P1.STD, P1.NWB)
    return x


def net_caps(name, L):
    """total extracted capacitance on each logical net (to ground and to every other net), fF"""
    cap = defaultdict(float)
    for line in Path(f"{name}.spice").read_text().splitlines():
        if not line.startswith("C"):
            continue
        _, a, b, v = line.split()[:4]
        scale = {"a": 1e-3, "f": 1.0, "p": 1e3, "n": 1e6}
        f = float(v[:-1]) * scale[v[-1]] if v[-1] in scale else float(v) * 1e15
        for n in (a, b):
            if "/" in n:
                inst, pin = n.split("/", 1)
                n = L.net_of.get((inst, pin), None)
            if n and n not in ("GND", "VDD"):
                cap[n] += f
    return {k: round(v, 2) for k, v in sorted(cap.items())}


def main():
    adder, _ = P1.main(stop_after_adder=True)
    by = {i[0]: i for i in adder.instances}
    pg = lambda k: [by[f"{g}{k}"] for g in ("nand", "nor", "aoi", "oai")]
    names = lambda *n: [by[x] for x in n]
    ports = [(*P1.first_pin(adder.instances, p), p) for p in P1.INPUTS + P1.OUTPUTS]
    nets = sorted({n for _, _, p in adder.instances for n in p.values()})
    sw = LC.SIZE["xor_tg6_x1"][0]

    def make_col():
        L = LT.Layout("adder4_col")
        xr = place_at(L, 2 * P1.PITCH, [(BIT * k, pg(k)) for k in range(4)])
        xr = max(xr, place_at(L, P1.PITCH, [
            (0, names("invc0", "g10", "t10", "ig10", "it10")),
            (BIT, names("c1", "c2")),
            (2 * BIT, names("ig2", "it2", "g32", "t32", "g20", "t20")),
            (3 * BIT, names("c3", "c3p", "g30", "t30", "c4g"))]))
        xr = max(xr, place_at(L, 0, [(BIT * k + (BIT - sw) // 2, names(f"x{k}")) for k in range(4)]))
        return L, xr

    def make_sl():
        L = LT.Layout("adder4_sl")
        rows = [pg(0) + names("invc0", "x0"),
                pg(1) + names("g10", "t10", "ig10", "it10", "c1", "x1"),
                pg(2) + names("ig2", "it2", "c2", "x2"),
                pg(3) + names("g32", "t32", "g20", "t20", "c3", "c3p", "x3", "g30", "t30", "c4g")]
        xr = 0
        for r, insts in enumerate(rows):
            xr = max(xr, place_at(L, P1.PITCH * r, [(0, insts)]))
        return L, xr

    for make, name in ((make_col, "adder4_col"), (make_sl, "adder4_sl")):
        P1.finish(make, name, adder, ports, nets)

    out = {}
    for name in ("adder4", "adder4_col", "adder4_sl"):
        L = P1.LAYOUTS[name][0]
        out[name] = dict(layout={k: P1.RESULTS[name][k] for k in ("drc", "lvs", "width_lambda", "height_lambda", "area_um2")},
                         net_cap_ff=net_caps(name, L))
    Path("layout_variants.json").write_text(json.dumps(out, indent=1))
    crit = ["g1b", "t1b", "g1_0", "t1_0", "g2_0b", "t2_0b", "c2", "c3", "p3", "p3b", "c4"]
    print(f"{'net':8s}" + "".join(f"{n:>12s}" for n in out))
    for n in crit:
        print(f"{n:8s}" + "".join(f"{out[k]['net_cap_ff'].get(n, float('nan')):12.2f}" for k in out))
    print(f"{'all nets':8s}" + "".join(f"{sum(out[k]['net_cap_ff'].values()):12.1f}" for k in out))
    for k in out:
        print(k, out[k]["layout"])


if __name__ == "__main__":
    main()
