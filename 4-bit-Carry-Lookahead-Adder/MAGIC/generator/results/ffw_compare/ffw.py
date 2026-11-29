"""Pre-layout comparison of the optimised TSPC with a narrower stage-1 D PMOS (smaller D input).
usage (from cells/): python3 ffw.py <p1d> <p1c>  -> prints and writes ffw_<p1d>_<p1c>.json in the scratch folder"""
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
from cellgen import config as cfg
from dff import TSPC_OPT_W, characterise, tspc_opt
from final_flow import FINAL, build, final_design, system_critical_pairs
from registered import find_failing_period, registered_top, vector_set
OUT = Path(__file__).resolve().parent
p1d, p1c = int(sys.argv[1]), int(sys.argv[2])
w = dict(TSPC_OPT_W, p1d=p1d, p1c=p1c)
tag_v = f"{p1d}_{p1c}"
ff = tspc_opt(w, name=f"dff_tspc_opt_{tag_v}")
label, sizes, flips, tag = final_design()
adder = build(label, sizes, flips, f"cla_ffw_{tag_v}")
load = json.loads((FINAL / "dff.json").read_text())["load_ff"]
ch = characterise(ff, load_ff=load)
top = registered_top(adder, ff, f"reg_ffw_{tag_v}")
states = vector_set(critical_states=system_critical_pairs(tag), count=200)
t_ok, good, hist = find_failing_period(top, states, cfg.PART1 / "simulations" / "timing" / "ffw" / tag_v, tag_v, high=1.25e-9, low=0.5e-9)
d_cap_lambda = p1d + w["n1d"]
res = dict(p1d=p1d, p1c=p1c, d_gate_width_lambda=d_cap_lambda, load_ff=load,
           tcq_ps=ch["tcq_ps"], tsu_ps=ch["tsu_ps"], thold_ps=ch["thold_ps"],
           reg_min_period_ps=round(t_ok * 1e12, 1), vectors=len(states))
(OUT / f"ffw_{tag_v}.json").write_text(json.dumps(res, indent=1, default=float))
print(json.dumps(res, default=float), flush=True)
