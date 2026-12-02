"""Full multi-input sweep of our final adder: every ordered pair of the 512 input states (261,632 changes).

usage: sweep.py VIEW OUTDIR [SEG] [PERIOD_NS] [LIMIT_SEGMENTS] [WORKERS]
VIEW is post (extracted MAGIC netlist) or sch (schematic, no wire capacitance).
Same bench as every other delay in the project (arcs.build_bench): source -> 20/10 inverter -> 40/20 inverter -> pin,
every output on a 20/10 load inverter, delay from the earliest changing input's 50% crossing to the output's
last 50% crossing inside the change's window.
"""
import csv, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
CELLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CELLS))
from arcs import run_segment
from candidates import INPUTS, OUTPUTS
from cellgen import config as cfg
from postlayout import ExtractedCell
from final_flow import final_design, build, complete_digraph_walk

view, out = sys.argv[1], Path(sys.argv[2])
seg = int(sys.argv[3]) if len(sys.argv) > 3 else 500
period = float(sys.argv[4]) * 1e-9 if len(sys.argv) > 4 else 1e-9
limit = int(sys.argv[5]) if len(sys.argv) > 5 else 0
workers = int(sys.argv[6]) if len(sys.argv) > 6 else 10
KEEP = 400.0  # ps: store every arc slower than this
out.mkdir(parents=True, exist_ok=True)
label, sizes, flips, tag = final_design()
if view == "post":
    cell = ExtractedCell(cfg.PART1 / "layout" / "integrated" / tag / f"top_{tag}.spice", "post_sweep", INPUTS, OUTPUTS)
else:
    cell = build(label, sizes, flips, "cla_sweep_sch")
walk = complete_digraph_walk()
assert len(walk) - 1 == 512 * 511
jobs = [(walk[s:s + seg + 1], out / f"s{s // seg:04d}.cir") for s in range(0, len(walk) - 1, seg)]
if limit:
    jobs = jobs[:limit]
done = {}
t0 = time.time()

def run(job):
    states, path = job
    for attempt in range(2):
        try:
            arcs, functional = run_segment(cell, states, path, period=period, multi=True, keep_above=KEEP)
            break
        except Exception as e:  # retry once, then record the failure: a missing result is never a measurement
            err = str(e)
    else:
        return dict(path=path.name, failed=err, arcs=[], functional=None, changes=len(states) - 1)
    for suffix in (".cir", ".log"):
        path.with_suffix(suffix).unlink(missing_ok=True)
    done[path.name] = 1
    if len(done) % 20 == 0:
        el = time.time() - t0
        print(f"{len(done)}/{len(jobs)} segments, {el/60:.1f} min, eta {el/len(done)*(len(jobs)-len(done))/60:.1f} min", flush=True)
    return dict(path=path.name, arcs=arcs, functional=functional, changes=len(states) - 1)

with ThreadPoolExecutor(workers) as ex:
    results = list(ex.map(run, jobs))
arcs = [a for r in results for a in r["arcs"]]
arcs.sort(key=lambda a: -a["tpd_pin_ps"])
failed = [r["path"] for r in results if r.get("failed")]
with open(out / "arcs_over_400ps.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(arcs[0].keys())); w.writeheader(); w.writerows(arcs)
summary = dict(view=view, period_ns=period * 1e9, segment=seg, segments=len(jobs),
               changes=sum(r["changes"] for r in results if not r.get("failed")),
               functional_errors=sum(r["functional"] or 0 for r in results), failed_segments=failed,
               stored_arcs=len(arcs), worst=arcs[0] if arcs else None, minutes=round((time.time() - t0) / 60, 1))
(out / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
print(json.dumps(summary, default=float))
