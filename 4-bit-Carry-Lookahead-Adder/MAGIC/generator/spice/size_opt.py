# Draft 2 sizing search (simulation-driven, starting from logical-effort-style unit sizing).
# The gates of the adder are grouped by job (all 4 NOR2 "t" gates share one size, etc.) so the design
# stays regular and every choice is easy to explain. Each group gets a size multiplier S from STEPS
# (all widths stay whole multiples of lambda). Greedy coordinate descent: try one step up / down for every
# group, in parallel, keep the best move, repeat until nothing improves.
# Objective: worst delay over the slowest transitions found by eval_adder.py (cla_X_worst.json),
# with total gate area kept at or below AREA_MAX (Draft 1 adder = 87.16 um^2).
# usage: python3 size_opt.py cla_template.cir start.json out.json
import json, os, re, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE, START, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
STEPS = [0.6, 0.8, 1.0, 2.0, 3.0]
# layout-friendly sizes: below 1 = narrower transistors in the same generic cell, 2 / 3 = that many
# identical cells wired in parallel. The hand-drawn XOR2 / XNOR2 cells stay at 1.
FIXED = {"s_p": 1.0, "s_s": 1.0}
AREA_MAX = float(os.environ.get("AREA_MAX", "87.16"))
INS = [f"a{i}" for i in range(4)] + [f"b{i}" for i in range(4)] + ["c0"]
OUTS = [f"s{i}" for i in range(4)] + ["c4"]
W, TR = 1.5e-9, 50e-12
sys.argv = [sys.argv[0], f"{HERE}/cells.cir", TEMPLATE]   # for eval_adder's size()
import eval_adder as ev

crit = json.load(open(os.path.splitext(TEMPLATE)[0] + "_worst.json"))
seen, TRANS = set(), []
for r in crit:                       # unique (input, other-inputs state) pairs, slowest first
    key = (r["k"], tuple(sorted((k, v) for k, v in r["state"].items() if k != INS[r["k"]])))
    if key not in seen:
        seen.add(key); TRANS.append(key)
TRANS = TRANS[:int(os.environ.get("NTRANS", "60"))]


def write_cla(sz, path):
    text = open(TEMPLATE).read()
    params = "\n".join(f".param {k}={v}" for k, v in sz.items())
    open(path, "w").write(params + "\n" + text)


def delay(sz, tag):
    cla = f"/tmp/_so_{os.getpid()}_{tag}.cir"
    write_cla(sz, cla)
    seq = []                                  # (time, values, is_edge)
    for i, (k, others) in enumerate(TRANS):
        vals = dict(others)
        t0 = 3 * i * W
        seq += [(t0, dict(vals, **{INS[k]: 0}), False), (t0 + W, dict(vals, **{INS[k]: 1}), True),
                (t0 + 2 * W, dict(vals, **{INS[k]: 0}), True)]
    srcs = []
    for x in INS:
        pts, last = ["0 0"], 0
        for t, v, _ in seq:
            if v[x] != last:
                pts += [f"{round(t*1e12)}p {last*1.8}", f"{round((t+TR)*1e12)}p {v[x]*1.8}"]
                last = v[x]
        body = "\n+ ".join(" ".join(pts[i:i + 8]) for i in range(0, len(pts), 8))
        srcs.append(f"V{x} {x} 0 PWL({body})")
    vec = " ".join(f"v({o})" for o in OUTS)
    data = f"/tmp/_so_{os.getpid()}_{tag}.txt"
    deck = f""".include "{HERE}/TSMC_180nm.txt"
.include "{HERE}/cells.cir"
.include "{cla}"
VDD VDD 0 1.8
{chr(10).join(srcs)}
X1 {' '.join(INS)} {' '.join(OUTS)} VDD 0 CLA_ADDER4
{chr(10).join(f"XL{o} {o} l{o} VDD 0 LOADINV" for o in OUTS)}
.save {vec}
.tran 2p {round(len(seq)*W*1e12)}p
.control
run
wrdata {data} {vec}
.endc
.end
"""
    open(cla + ".deck", "w").write(deck)
    subprocess.run(["ngspice", "-b", cla + ".deck"], capture_output=True)
    rows = [list(map(float, l.split())) for l in open(data) if l.strip()]
    for f in (cla, cla + ".deck", data):
        os.remove(f)
    t = [r[0] for r in rows]; y = [r[1::2] for r in rows]
    worst, ptr = 0.0, 0
    for ts, vals, edge in seq:
        if not edge:
            continue
        te = ts + TR / 2
        while ptr < len(t) and t[ptr] < te:
            ptr += 1
        j, last = ptr, {}
        while j < len(t) and t[j] < te + W - TR:
            for c in range(len(OUTS)):
                p, q = y[j - 1][c], y[j][c]
                if (p - 0.9) * (q - 0.9) < 0:
                    last[c] = t[j - 1] + (0.9 - p) / (q - p) * (t[j] - t[j - 1]) - te
            j += 1
        if last:
            worst = max(worst, max(last.values()) * 1e12)
    return worst


AREA_LOCK = threading.Lock()


def area(sz):
  with AREA_LOCK:
    path = f"/tmp/_so_area_{os.getpid()}.cir"
    write_cla(sz, path)
    ev.CLA = path
    # eval_adder.size() reads .param lines from the files, so the S={name} values resolve
    n, a = ev.size()
    os.remove(path)
    return a


def score(sz, tag):
    a = area(sz)
    if a > AREA_MAX:
        return (1e9, a)
    return (delay(sz, tag), a)


if __name__ == "__main__":
    sz = json.load(open(START))
    best = score(sz, "start")
    print(f"start: worst {best[0]:.1f} ps, area {best[1]:.2f} um^2  {sz}", flush=True)
    while True:
        moves = []
        for k in sz:
            if k in FIXED:
                continue
            i = STEPS.index(sz[k])
            for j in (i - 1, i + 1):
                if 0 <= j < len(STEPS):
                    moves.append(dict(sz, **{k: STEPS[j]}))
        with ThreadPoolExecutor(9) as ex:
            res = list(ex.map(lambda m: score(m[1], str(m[0])), enumerate(moves)))
        # pick the fastest move; on (near) ties prefer the smaller area
        cand = min(zip(res, moves), key=lambda r: (round(r[0][0], 0), r[0][1]))
        if cand[0][0] < best[0] - 1.0 or (abs(cand[0][0] - best[0]) <= 1.0 and cand[0][1] < best[1] - 0.5):
            best, sz = cand
            print(f"move: worst {best[0]:.1f} ps, area {best[1]:.2f} um^2  {sz}", flush=True)
            json.dump(sz, open(OUT, "w"), indent=1)
        else:
            break
    print(f"done: worst {best[0]:.1f} ps, area {best[1]:.2f} um^2")
    json.dump(sz, open(OUT, "w"), indent=1)
