"""Re-measure the slowest changes from the full sweep: from a settled start, and after random earlier inputs.
usage: recheck.py VIEW SWEEPDIR [N] [HISTORIES]"""
import csv, json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
CELLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CELLS))
from arcs import run_segment, describe_state
from candidates import INPUTS, OUTPUTS
from cellgen import config as cfg
from postlayout import ExtractedCell
from final_flow import final_design, build

view, sweep = sys.argv[1], Path(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 300
hist = int(sys.argv[4]) if len(sys.argv) > 4 else 3
rows = list(csv.DictReader(open(sweep / "arcs_over_400ps.csv")))
pairs, seen = [], set()
for r in rows:  # already sorted slowest first
    k = (int(r["state"]), int(r["next_state"]))
    if k not in seen:
        seen.add(k); pairs.append(k)
    if len(pairs) == n:
        break
label, sizes, flips, tag = final_design()
cell = (ExtractedCell(cfg.PART1 / "layout" / "integrated" / tag / f"top_{tag}.spice", "post_recheck", INPUTS, OUTPUTS)
        if view == "post" else build(label, sizes, flips, "cla_recheck_sch"))
rng = random.Random(2025102061)
seqs = []
for a, b in pairs:
    seqs.append(("settled", (a, b), [a, a, b]))                     # start state held 4 ns
    for h in range(hist):
        seqs.append((f"history{h}", (a, b), [rng.randrange(512) for _ in range(20)] + [a, b]))
chunks = [seqs[i::10] for i in range(10)]
out = sweep / "recheck"; out.mkdir(exist_ok=True)

def run(i):
    states, tags = [], []
    for kind, pair, s in chunks[i]:
        states += s; tags.append((kind, pair, len(states) - 1))   # index of the "after" state
    arcs, functional = run_segment(cell, states, out / f"r{i}.cir", period=2e-9, multi=True)
    for suffix in (".cir", ".log"):
        (out / f"r{i}").with_suffix(suffix).unlink(missing_ok=True)
    return arcs, functional, tags

res = list(ThreadPoolExecutor(10).map(run, range(10)))
best = {}
for arcs, functional, tags in res:
    want = {t[1] for t in tags}
    for a in arcs:
        k = (a["state"], a["next_state"])
        if k in want and (k not in best or a["tpd_pin_ps"] > best[k]["tpd_pin_ps"]):
            best[k] = a
ranked = sorted(best.values(), key=lambda a: -a["tpd_pin_ps"])
with open(sweep / "recheck_worst.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(ranked[0].keys())); w.writeheader(); w.writerows(ranked)
summary = dict(view=view, pairs=len(pairs), histories=hist, functional_errors=sum(r[1] for r in res),
               worst=ranked[0], worst_desc=f"{describe_state(ranked[0]['state'])} -> {describe_state(ranked[0]['next_state'])}",
               top10=[(describe_state(a['state']) + " -> " + describe_state(a['next_state']), a['output'], a['out_edge'],
                       round(a['tpd_pin_ps'], 2), a['inputs_changed']) for a in ranked[:10]])
(sweep / "recheck_summary.json").write_text(json.dumps(summary, indent=1, default=float))
print(json.dumps(summary, indent=1, default=float))
