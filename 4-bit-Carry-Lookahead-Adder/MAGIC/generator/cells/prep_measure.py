#!/usr/bin/env python3
"""Put the draft 6 layouts where the measurement stages of final_flow.py read them, and characterise the flip-flop.

  prep   the extracted adder4 block (post-layout adder), the registered circuit with its per-row clock pins tied to
         one clock and its clock wiring capacitance removed (the clock is supplied to every row from outside), the
         flip-flop's extracted netlist, and the layout facts (size, DRC, LVS, wire capacitance per net)
  dff    the friend's TSPC, schematic and extracted from its layout, at the real load of an adder input pin
"""
import json
import re
import shutil
import sys

from candidates import INPUTS, OUTPUTS
from cellgen import config as cfg
from dff import characterise, final_dff
from final_flow import FINAL, _plain, build, final_design, input_load_ff
from postlayout import ExtractedCell, net_capacitance

MAGIC_DIR = cfg.PART1 / "magic"            # layouts and extracted netlists from magic/layout6.py
LAMBDA_UM = 0.09


def one_clock_netlist(src, dst, name="cla4_reg_1clk"):
    """wrapper with one clk pin for a layout whose rows have their own clock pins (clk_r*), without the capacitors
    on those clock nets: no clock wiring load or delay, as if the clock reached each row directly"""
    text = re.sub(r"\n\+", " ", src.read_text())
    keep = [ln for ln in text.splitlines()
            if not (ln.startswith("C") and any(n.lower().startswith("clk") for n in ln.split()[1:3]))]
    hdr = next(ln for ln in keep if ln.lower().startswith(".subckt"))
    inner, ports = hdr.split()[1], hdr.split()[2:]
    rails = {"vdd", "gnd"}
    outer = [p for p in ports if not p.lower().startswith("clk") and p.lower() not in rails] + ["clk"]
    node = lambda p: "clk" if p.lower().startswith("clk") else (p.lower() if p.lower() in rails else p)
    wrap = [f".subckt {name} {' '.join(outer)} vdd gnd", f"X0 {' '.join(node(p) for p in ports)} {inner}", ".ends"]
    dst.write_text("\n".join(wrap + keep) + "\n")
    return dst


def stage_prep():
    label, sizes, flips, tag = final_design()
    summary = json.loads((MAGIC_DIR / "layout6_summary.json").read_text())
    ad, top = summary["adder4"], summary["cla4_reg"]
    dst = cfg.PART1 / "layout" / "integrated" / tag / f"top_{tag}.spice"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(MAGIC_DIR / "adder4.spice", dst)
    adder = build(label, sizes, flips, "adder4")
    nets = {n for _, _, pins in adder.instances for n in pins.values()}
    ext = ExtractedCell(dst, "post", INPUTS, OUTPUTS)
    lay = dict(drc=ad["drc"], lvs=ad["lvs"], lvs_message=ad["lvs_message"], width_lambda=ad["width_lambda"],
               height_lambda=ad["height_lambda"], area_um2=ad["area_um2"], wire_cap_ff=round(ext.cap_total_ff, 1),
               capacitors=ext.capacitors, transistors=ext.transistors,
               net_caps={k: round(v, 3) for k, v in net_capacitance(dst, nets).items()}, placements=[])
    (FINAL / f"{tag}_layout.json").write_text(json.dumps(lay, indent=1))
    reg = cfg.PART1 / "layout" / "integrated" / "registered"
    reg.mkdir(parents=True, exist_ok=True)
    one_clock_netlist(MAGIC_DIR / "cla4_reg.spice", reg / "reg_final_top.spice")
    (FINAL / "registered_layout.json").write_text(json.dumps(dict(layout=dict(
        drc=top["drc"], lvs=top["lvs"], lvs_message=top["lvs_message"], width_lambda=top["width_lambda"],
        height_lambda=top["height_lambda"], area_um2=top["area_um2"]), placements=[]), indent=1))
    ff = final_dff()
    d = cfg.PART1 / "layout" / "individual_blocks" / ff.name
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy(MAGIC_DIR / f"{ff.name}.spice", d / f"{ff.name}.spice")
    print({k: v for k, v in lay.items() if k not in ("net_caps", "placements", "capacitors")})


def stage_dff():
    label, sizes, flips, tag = final_design()
    adder = build(label, sizes, flips, "cla_final")
    lay = json.loads((FINAL / f"{tag}_layout.json").read_text())
    total = {p: round(c + lay["net_caps"].get(p, 0.0), 2) for p, c in input_load_ff(adder).items()}
    load = max(total.values())
    cell = final_dff()
    sch = characterise(cell, load_ff=load)
    ext = ExtractedCell(cfg.PART1 / "layout" / "individual_blocks" / cell.name / f"{cell.name}.spice", "dffx", ["d", "clk"], ["q"])
    post = characterise(ext, load_ff=load)
    out = dict(cell=cell.name, load_ff=load, pin_loads=total, schematic=_plain(sch), postlayout=_plain(post),
               layout=dict(width_lambda=155, height_lambda=136), note="optimised TSPC: stack order 100, re-sized widths")
    (FINAL / "dff.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, default=float)[:800], flush=True)


if __name__ == "__main__":
    FINAL.mkdir(parents=True, exist_ok=True)
    globals()[f"stage_{sys.argv[1]}"](*sys.argv[2:])
