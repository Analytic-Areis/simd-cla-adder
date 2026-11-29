# Worst-case delay over EVERY single-input transition, schematic vs extracted layout.
# For a block with n inputs: for each input i and each of the 2^(n-1) states of the other inputs, input i
# is switched 0->1 and back 1->0. That is n * 2^n transitions (9 inputs -> 4608). For every transition the
# delay to each output that switches is measured (50% input -> 50% output, ideal 50 ps input edges,
# every output on the 20/10 lambda load inverter). Reported: worst per output and edge, overall worst.
# usage: python3 transition_sweep.py adder4      (or pg4, cla4, sum4)
import json, os, subprocess, sys

BLOCKS = {  # name: (schematic subckt, inputs, outputs)
    "adder4": ("CLA_ADDER4", [f"a{i}" for i in range(4)] + [f"b{i}" for i in range(4)] + ["c0"],
               [f"s{i}" for i in range(4)] + ["c4"]),
    "pg4":    ("PG4", [f"a{i}" for i in range(4)] + [f"b{i}" for i in range(4)],
               [f"p{i}" for i in range(4)] + [f"gb{i}" for i in range(4)] + [f"tb{i}" for i in range(4)]),
    "cla4":   ("CLA4", [f"gb{i}" for i in range(4)] + [f"tb{i}" for i in range(4)] + ["c0"],
               ["c1", "c2b", "c3", "c4"]),
    "sum4":   ("SUM4", [f"p{i}" for i in range(4)] + ["c0", "c1", "c2b", "c3"],
               [f"s{i}" for i in range(4)]),
}
W = 3e-9          # settle time after every input change
TR = 50e-12


def run_input(name, k):
    """sweep input k over all states of the other inputs; return list of (out, version, edge, delay, state)"""
    sub, ins, outs = BLOCKS[name]
    n = len(ins)
    others = [j for j in range(n) if j != k]
    # timeline per other-state s: t0 set others (input k = 0) | t0+W input k rises | t0+2W input k falls
    seq = []                                   # (time, {input: value})
    # visit the other-input states in Gray-code order, so only one input changes at a time
    # (several inputs switching at the same instant made ngspice stop with "timestep too small")
    for g in range(2 ** (n - 1)):
        s = g ^ (g >> 1)
        vals = {ins[j]: (s >> b) & 1 for b, j in enumerate(others)}
        t0 = len(seq) // 3 * 3 * W
        seq += [(t0, dict(vals, **{ins[k]: 0})), (t0 + W, dict(vals, **{ins[k]: 1})), (t0 + 2 * W, dict(vals, **{ins[k]: 0}))]
    srcs = []
    for x in ins:
        pts, last = ["0 0"], 0
        for t, v in seq:
            if v[x] != last:
                pts += [f"{round(t*1e12)}p {last*1.8}", f"{round((t+TR)*1e12)}p {v[x]*1.8}"]   # exact ps times
                last = v[x]
        # split long PWL lists over "+" continuation lines (very long lines confuse ngspice)
        body = "\n+ ".join(" ".join(pts[i:i + 8]) for i in range(0, len(pts), 8))
        srcs.append(f"V{x} {x} 0 PWL({body})")
    so = " ".join(f"{o}_s" for o in outs); eo = " ".join(f"{o}_e" for o in outs)
    loads = "\n".join(f"XL{o}{w} {o}_{w} l{o}{w} VDD 0 LOADINV" for o in outs for w in "se")
    vec = " ".join(f"v({o}_s) v({o}_e)" for o in outs)
    tend = len(seq) * W
    deck = f"""* single-input transition sweep: {name}, input {ins[k]}
.include TSMC_180nm.txt
.include cells.cir
.include cla.cir
.include {name}_ext.cir
VDDS VDD 0 1.8
{chr(10).join(srcs)}
XS {' '.join(ins)} {so} VDD 0 {sub}
XE {' '.join(ins)} {eo} VDD 0 {name.upper()}_EXT
{loads}
* save only the outputs: saving every node runs ngspice out of memory on long sweeps
.save {vec}
.tran 2p {round(tend*1e12)}p
.control
run
wrdata _ts_{name}_{k}.txt {vec}
.endc
.end
"""
    open(f"_ts_{name}_{k}.cir", "w").write(deck)
    subprocess.run(["ngspice", "-b", f"_ts_{name}_{k}.cir"], capture_output=True)
    rows = [list(map(float, l.split())) for l in open(f"_ts_{name}_{k}.txt") if l.strip()]
    os.remove(f"_ts_{name}_{k}.cir"); os.remove(f"_ts_{name}_{k}.txt")
    t = [r[0] for r in rows]; y = [r[1::2] for r in rows]
    res = []
    events = [(i * W + TR / 2, (i % 3 == 1), (i // 3) ^ ((i // 3) >> 1)) for i in range(len(seq)) if i % 3 != 0]  # input k edges
    ptr = 0
    for te, rising, s in events:
        while ptr < len(t) and t[ptr] < te:
            ptr += 1
        lastx = {}
        i = ptr
        while i < len(t) and t[i] < te + W - TR:
            for c in range(len(y[i])):
                a, b = y[i - 1][c], y[i][c]
                if (a - 0.9) * (b - 0.9) < 0:
                    tc = t[i - 1] + (0.9 - a) / (b - a) * (t[i] - t[i - 1])
                    lastx[c] = (tc, "LH" if b > a else "HL")
            i += 1
        for c, (tc, edge) in lastx.items():
            o, ver = outs[c // 2], "sch" if c % 2 == 0 else "lay"
            res.append((o, ver, edge, (tc - te) * 1e12, f"{ins[k]} {'rise' if rising else 'fall'}, others={s}"))
    return res


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    name = sys.argv[1]
    sub, ins, outs = BLOCKS[name]
    allres = []
    from concurrent.futures import ThreadPoolExecutor          # one ngspice run per input, in parallel
    with ThreadPoolExecutor(len(ins)) as ex:
        for k, r in enumerate(ex.map(lambda k: run_input(name, k), range(len(ins)))):
            allres += r
            print(f"  {name}: input {ins[k]} done ({len(allres)} output transitions so far)", flush=True)
    worst = {}
    for o, ver, edge, d, where in allres:
        key = f"{o}|{edge}|{ver}"
        if key not in worst or d > worst[key][0]:
            worst[key] = (round(d, 2), where)
    n_tr = len(ins) * 2 ** len(ins)
    out = {"block": name, "transitions": n_tr, "worst": worst}
    json.dump(out, open(f"../plots/transitions_{name}.json", "w"), indent=1)
    for ver in ("sch", "lay"):
        w = max(((v[0], k, v[1]) for k, v in worst.items() if k.endswith(ver)))
        print(f"{name} {ver}: worst single-input delay {w[0]:.2f} ps at {w[1].split('|')[0]} {w[1].split('|')[1]} ({w[2]})")
