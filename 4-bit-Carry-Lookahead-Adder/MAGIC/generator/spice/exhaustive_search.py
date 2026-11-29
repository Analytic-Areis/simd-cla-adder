# Tries EVERY possible input change of the 4-bit adder: 512 x 511 = 261,632 transitions, single- and multi-input,
# schematic and extracted layout side by side, every output on the handout's load inverter.
# Replaces the earlier 2000 random pairs of multi_input_search.py, which missed the true slowest vector.
#
# The vectors follow one Euler tour of all 512 states, so each vector is both the end of one transition and the
# start of the next, and each directed pair appears exactly once. The tour is cut into chunks, each its own run.
# Finished chunks are saved in ../plots/_ex/, so an interrupted run can simply be restarted.
#
# Delay also depends a little on what came before the start vector (charge left on the nodes inside transistor
# stacks). So the slowest vectors are then run again from a settled DC start and after 20 random earlier vectors.
#
# usage: python3 exhaustive_search.py          writes ../plots/exhaustive_search.json and .txt
import json, os, random, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__)))
W, TR = 1.0e-9, 50e-12
NJ, CH, KEEP = 10, 1000, 300
INS = [f"a{i}" for i in range(4)] + [f"b{i}" for i in range(4)] + ["c0"]
OUTS = [f"s{i}" for i in range(4)] + ["c4"]
DIR = "../plots/_ex"


def bits(s): return [s >> i & 1 for i in range(9)]              # a0..a3, b0..b3, c0
def name(s): return (s & 15, s >> 4 & 15, s >> 8)


def euler_tour(n=512):
    """Hierholzer on the complete directed graph, shuffled so a chunk is not one small corner of the input space"""
    r = random.Random(7)
    left = {v: r.sample([u for u in range(n) if u != v], n - 1) for v in range(n)}
    stack, tour = [0], []
    while stack:
        v = stack[-1]
        if left[v]:
            stack.append(left[v].pop())
        else:
            tour.append(stack.pop())
    return tour[::-1]


def simulate(tag, seq, width=W):
    """seq = states, one per width. Returns a list of (transition index, column, edge, delay ps) per output"""
    srcs = []
    for j, x in enumerate(INS):
        last = bits(seq[0])[j]; pts = [f"0 {last * 1.8}"]
        for k, s in enumerate(seq[1:], 1):
            v = bits(s)[j]
            if v != last:
                t = round(k * width * 1e12)
                pts += [f"{t}p {last * 1.8}", f"{t + round(TR * 1e12)}p {v * 1.8}"]; last = v
        srcs.append(f"V{x} {x} 0 PWL(" + "\n+ ".join(" ".join(pts[i:i + 8]) for i in range(0, len(pts), 8)) + ")")
    so = " ".join(f"{o}_s" for o in OUTS); eo = " ".join(f"{o}_e" for o in OUTS)
    loads = "\n".join(f"XL{o}{w} {o}_{w} l{o}{w} VDD 0 LOADINV" for o in OUTS for w in "se")
    vecs = " ".join(f"v({o}_s) v({o}_e)" for o in OUTS)
    f = f"_ex_{tag}"
    open(f + ".cir", "w").write(f""".include TSMC_180nm.txt
.include cells.cir
.include cla.cir
.include adder4_ext.cir
VDD VDD 0 1.8
{chr(10).join(srcs)}
XS {' '.join(INS)} {so} VDD 0 CLA_ADDER4
XE {' '.join(INS)} {eo} VDD 0 ADDER4_EXT
{loads}
.save {vecs}
.tran 2p {round(len(seq) * width * 1e12)}p
.control
run
wrdata {f}.txt {vecs}
.endc
.end
""")
    subprocess.run(["ngspice", "-b", f + ".cir"], capture_output=True)
    res = []
    n = len(OUTS) * 2
    k, te, pt, py, last = 1, width + TR / 2, None, None, {}
    with open(f + ".txt") as fh:
        for line in fh:
            c = line.split()
            if not c:
                continue
            t = float(c[0]); y = [float(x) for x in c[1::2]]
            while t >= (k + 1) * width + TR / 2:                # end of this transition's window
                res += [(k, col, e, d) for col, (d, e) in last.items()]
                last = {}; k += 1; te = k * width + TR / 2
            if py is not None and t > te:
                for col in range(n):
                    a, b = py[col], y[col]
                    if (a - 0.9) * (b - 0.9) < 0:
                        tc = pt + (0.9 - a) / (b - a) * (t - pt)
                        last[col] = ((tc - te) * 1e12, "LH" if b > a else "HL")
            pt, py = t, y
    res += [(k, col, e, d) for col, (d, e) in last.items()]
    os.remove(f + ".cir"); os.remove(f + ".txt")
    return res


def chunk(job):
    i, seq = job
    path = f"{DIR}/c{i}.json"
    if os.path.exists(path):
        return i
    out = [(seq[k - 1], seq[k], col, e, round(d, 2)) for k, col, e, d in simulate(f"c{i}", seq)]
    # keep each chunk's slowest few, and the slowest for every output, edge and version
    best = {}
    for r in out:
        key = (r[2], r[3])
        if key not in best or r[4] > best[key][4]:
            best[key] = r
    top = sorted(out, key=lambda r: -r[4])
    keep = [r for ver in (0, 1) for r in [x for x in top if x[2] % 2 == ver][:KEEP]]
    json.dump({"n": len(seq) - 1, "edges": len(out), "best": list(best.values()), "top": keep}, open(path + ".tmp", "w"))
    os.replace(path + ".tmp", path)
    return i


def refine(job):
    """one (p, q) pair, from a settled DC start and after 20 random earlier vectors"""
    idx, (p, q) = job
    r = random.Random(idx)
    res = simulate(f"r{idx}", [p, q], 1.2e-9)
    seq = []
    for s in r.sample([x for x in range(512) if x not in (p, q)], 20):
        seq += [s, p, q]
    for k, col, e, d in simulate(f"h{idx}", seq, 1.2e-9):
        if k % 3 == 2:                                          # the p -> q transitions only
            res.append((k, col, e, d))
    return [(p, q, col, e, round(d, 2)) for _, col, e, d in res]


def fmt(s): return "{}+{}+{}".format(*name(s))


if __name__ == "__main__":
    os.makedirs(DIR, exist_ok=True)
    tour = euler_tour()
    assert len(tour) == 512 * 511 + 1 and len(set(zip(tour, tour[1:]))) == 512 * 511
    jobs = [(i // CH, tour[i:i + CH + 1]) for i in range(0, len(tour) - 1, CH)]
    if sys.argv[1:] == ["--test"]:
        t0 = time.time(); chunk(jobs[0]); print("one chunk", round(time.time() - t0, 1), "s of", len(jobs)); sys.exit()
    t0 = time.time()
    with ProcessPoolExecutor(NJ) as ex:
        for n, i in enumerate(ex.map(chunk, jobs), 1):
            if n % 10 == 0:
                print(f"{n}/{len(jobs)} chunks, {(time.time() - t0) / 60:.1f} min", flush=True)
    all_best, tops, total, edges = {}, [], 0, 0
    for i in range(len(jobs)):
        d = json.load(open(f"{DIR}/c{i}.json"))
        total += d["n"]; edges += d["edges"]; tops += d["top"]
        for r in d["best"]:
            key = (r[2], r[3])
            if key not in all_best or r[4] > all_best[key][4]:
                all_best[key] = r
    assert total == 512 * 511, total
    pairs = []
    for ver in (0, 1):
        seen = set()
        for r in sorted((x for x in tops if x[2] % 2 == ver), key=lambda r: -r[4]):
            seen.add((r[0], r[1]))
            if len(seen) == KEEP:
                break
        pairs += sorted(seen)
    pairs = sorted(set(pairs))
    print(f"refining {len(pairs)} pairs", flush=True)
    with ProcessPoolExecutor(NJ) as ex:
        ref = [r for rs in ex.map(refine, enumerate(pairs)) for r in rs]
    final = dict(all_best)
    for r in ref:
        key = (r[2], r[3])
        if key not in final or r[4] > final[key][4]:
            final[key] = r
    def table(src, title):
        L = [title]
        for col in range(len(OUTS) * 2):
            for e in ("LH", "HL"):
                r = src.get((col, e))
                if r:
                    L.append(f"  {OUTS[col // 2]:3} {'sch' if col % 2 == 0 else 'lay'} {e} {r[4]:8.2f} ps  {fmt(r[0])} -> {fmt(r[1])}")
        return L
    txt = [f"{total} transitions, {edges} output edges, {(time.time() - t0) / 60:.0f} min"]
    txt += table(all_best, "Euler tour, worst per output:")
    txt += table(final, "After re-running the slowest pairs from other starting states:")
    for ver, nm in ((0, "schematic"), (1, "layout")):
        rs = sorted((r for r in tops + ref if r[2] % 2 == ver), key=lambda r: -r[4])
        txt.append(f"Slowest {nm}:")
        seen = set()
        for r in rs:
            if (r[0], r[1]) in seen:
                continue
            seen.add((r[0], r[1]))
            txt.append(f"  {r[4]:8.2f} ps {OUTS[r[2] // 2]} {r[3]}  {fmt(r[0])} -> {fmt(r[1])}")
            if len(seen) == 15:
                break
    open("../plots/exhaustive_search.txt", "w").write("\n".join(txt) + "\n")
    carry = {}                                                  # slowest c4 changes, used by part2/spice/worst_part1_vectors.py
    for i in range(len(jobs)):
        for r in json.load(open(f"{DIR}/c{i}.json"))["best"]:
            if r[2] // 2 == OUTS.index("c4"):
                carry.setdefault((r[2], r[3]), []).append(r)
    carry_top = [r for v in carry.values() for r in sorted(v, key=lambda r: -r[4])[:4]]
    json.dump({"euler_best": list(all_best.values()), "final_best": list(final.values()), "outs": OUTS, "carry_top": carry_top},
              open("../plots/exhaustive_search.json", "w"), indent=0)
    print("\n".join(txt))
