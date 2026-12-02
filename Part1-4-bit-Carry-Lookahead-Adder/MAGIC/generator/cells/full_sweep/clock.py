"""Clock limit of the extracted registered circuit with the new slowest changes in the test set.
Periods are tried in parallel on a grid; the limit is the shortest period at and above which every run is error-free."""
import csv, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
CELLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CELLS))
from cellgen import config as cfg
from postlayout import ExtractedCell
from registered import REG_INPUTS, REG_OUTPUTS, run_system, vector_set

sweep = Path(sys.argv[1]); lo, hi, step = (float(x) for x in sys.argv[2:5])
rows = list(csv.DictReader(open(sweep / "recheck_worst.csv")))
crit = [(int(r["state"]), int(r["next_state"])) for r in rows[:30]]
states = vector_set(critical_states=crit, count=200)
ext = ExtractedCell(cfg.PART1 / "layout" / "integrated" / "registered" / "reg_final_top.spice", "reg_clock", REG_INPUTS, REG_OUTPUTS)
work = sweep / "clock"; work.mkdir(exist_ok=True)
periods = [round(lo + k * step, 1) for k in range(int((hi - lo) / step) + 1)]
res = list(ThreadPoolExecutor(10).map(lambda p: run_system(ext, p * 1e-12, states, work, f"T{int(p * 10)}"), periods))
table = [(p, r["errors"], r.get("note", "")[:80]) for p, r in zip(periods, res)]
limit = None
for p, e, _ in sorted(table, reverse=True):
    if e != 0:
        break
    limit = p
out = dict(vectors=len(states), critical_pairs=len(crit), table=table, min_period_ps=limit,
           fmax_ghz=round(1e3 / limit, 4) if limit else None)
(sweep / "clock_summary.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
