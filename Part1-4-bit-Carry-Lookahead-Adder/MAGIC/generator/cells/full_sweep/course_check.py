"""Simulate the extracted registered circuit at the course-formula period for the full-sweep t_pd,max,
then write results/final/tpd_full.json, which the reports read."""
import csv, json, sys
from pathlib import Path
CELLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CELLS))
from cellgen import config as cfg
from postlayout import ExtractedCell
from registered import REG_INPUTS, REG_OUTPUTS, run_system, vector_set
from arcs import describe_state

FIN = cfg.PART1 / "results" / "final"
D = FIN / "full_multi_sweep"
post = json.loads((D / "post" / "recheck_summary.json").read_text())
sch = json.loads((D / "sch" / "recheck_summary.json").read_text())
sweep_post = json.loads((D / "post" / "summary.json").read_text())
sweep_sch = json.loads((D / "sch" / "summary.json").read_text())
clock = json.loads((D / "post" / "clock_summary.json").read_text())
dff = json.loads((FIN / "dff.json").read_text())["postlayout"]
tpd, tpd_sch = round(post["worst"]["tpd_pin_ps"], 2), round(sch["worst"]["tpd_pin_ps"], 2)
tsu, th, tcq = dff["tsu_ps"], dff["thold_ps"], dff["tcq_ps"]
t_course = round(tpd + tsu + th, 2)
rows = list(csv.DictReader(open(D / "post" / "recheck_worst.csv")))
crit = [(int(r["state"]), int(r["next_state"])) for r in rows[:30]]
states = vector_set(critical_states=crit, count=200)
ext = ExtractedCell(cfg.PART1 / "layout" / "integrated" / "registered" / "reg_final_top.spice", "reg_course", REG_INPUTS, REG_OUTPUTS)
work = D / "course_run"; work.mkdir(exist_ok=True)
r = run_system(ext, t_course * 1e-12, states, work, "at_course_formula")
w = post["worst"]
out = dict(
    method="all 261,632 ordered input-state pairs on each netlist (1 ns per state), then the 300 slowest re-run at 2 ns "
           "per state from a settled start and after 3 random 20-state histories; highest kept",
    changes=sweep_post["changes"], functional_errors_post=sweep_post["functional_errors"], functional_errors_sch=sweep_sch["functional_errors"],
    tpd_max_ps=tpd, tpd_max_sch_ps=tpd_sch,
    worst=dict(before=describe_state(w["state"]), after=describe_state(w["next_state"]), output=w["output"], out_edge=w["out_edge"],
               inputs_changed=w["inputs_changed"], timed_from=f"{w['pin']} {w['pin_edge']}"),
    worst_sch=dict(before=describe_state(sch["worst"]["state"]), after=describe_state(sch["worst"]["next_state"]),
                   output=sch["worst"]["output"], inputs_changed=sch["worst"]["inputs_changed"]),
    tsetup_ps=tsu, thold_ps=th, tcq_ps=tcq,
    T_course_ps=t_course, fmax_course_ghz=round(1e3 / t_course, 4), errors_at_course_formula=r["errors"],
    T_physical_ps=round(tcq + tpd + tsu, 2), fmax_physical_ghz=round(1e3 / (tcq + tpd + tsu), 4),
    clock_check=dict(vectors=clock["vectors"], critical_pairs=clock["critical_pairs"], passes_from_ps=clock["min_period_ps"],
                     table=clock["table"]))
(FIN / "tpd_full.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != "clock_check"}, indent=1))
