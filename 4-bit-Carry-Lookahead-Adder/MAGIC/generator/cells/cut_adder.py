#!/usr/bin/env python3
"""Cut the adder out of the extracted registered layout (cla4_reg).

The flip-flops are removed and everything else stays as extracted: the adder's transistors and every wire
capacitance of the final layout. Ports: the nets the input flip-flops drive (a0..b3, c0) and the nets the output
flip-flops read (s0..s3, c4). The result is written where the timing benches look for the post-layout adder.

Flip-flop nets are found from the extracted names: every net inside a flip-flop instance carries its path
(slice<k>_0/fi_<pin>/ or slice<k>_0/fo_<pin>/). Q is the drain of the output inverter (gate = qb); D is the gate of
the stage-1 NMOS (drain = a, source = gnd).
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

from candidates import INPUTS, OUTPUTS
from cellgen import config as cfg
from final_flow import final_design

SRC = cfg.PART1 / "build" / "cla4_reg.spice"


def main(src=SRC):
    lines = re.sub(r"\n\+", " ", Path(src).read_text()).splitlines()
    mos, caps = [], []
    for ln in lines:
        if ln.startswith("M"):
            mos.append(ln.split())
        elif ln.startswith("C"):
            caps.append(ln)
    ff = defaultdict(set)                                  # instance prefix -> nets inside it
    for m in mos:
        for net in m[1:5]:
            hit = re.match(r"^(slice\d+_0/f[io]_\w+?)/", net)
            if hit:
                ff[hit.group(1)].add(net)
    port = {}
    for prefix, nets in ff.items():
        pin = prefix.split("/f")[1][2:]                    # fi_a0 -> a0, fo_s0 -> s0
        if prefix.split("/")[1].startswith("fi_"):
            q = {m[1] if m[3] in ("vdd", "gnd") else m[3] for m in mos if m[2] == f"{prefix}/qb"}
            assert len(q) == 1, (prefix, q)
            port[pin] = q.pop()
        else:
            d = {m[2] for m in mos if m[5].startswith("nfet") and f"{prefix}/a" in (m[1], m[3])
                 and "gnd" in (m[1], m[3])}
            assert len(d) == 1, (prefix, d)
            port[pin] = d.pop()
    internal = set().union(*ff.values()) - set(port.values())
    keep = [m for m in mos if not internal & set(m[1:5])]
    kcaps = [c for c in caps if not internal & set(c.split()[1:3])]
    if set(port) != set(INPUTS) | set(OUTPUTS):
        raise RuntimeError(f"ports found: {sorted(port)}")
    rename = {v: k for k, v in port.items()}

    def nm(n):
        return rename.get(n, n)
    out = [f"* adder cut from the extracted registered layout {Path(src).name}: flip-flops removed, wiring kept",
           f".subckt adder_cut {' '.join(INPUTS + OUTPUTS)} vdd gnd"]
    for m in keep:
        out.append(" ".join([m[0]] + [nm(x) for x in m[1:5]] + m[5:]))
    for c in kcaps:
        f = c.split()
        out.append(" ".join([f[0], nm(f[1]), nm(f[2])] + f[3:]))
    out.append(".ends")
    label, sizes, flips, tag = final_design()
    dst = cfg.PART1 / "layout" / "integrated" / tag / f"top_{tag}.spice"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(out) + "\n")
    print(f"{len(mos)} transistors in the layout, {len(mos) - len(keep)} in flip-flops, {len(keep)} kept; "
          f"{len(kcaps)} of {len(caps)} capacitors kept -> {dst}")
    print({k: port[k] for k in sorted(port)})
    return dst


if __name__ == "__main__":
    main(*sys.argv[1:])
