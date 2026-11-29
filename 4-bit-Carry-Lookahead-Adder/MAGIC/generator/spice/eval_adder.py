# Draft 2 design-space tool: scores one adder design (schematic) on delay, correctness, power and size.
# usage: python3 eval_adder.py CELLS.cir CLA.cir [--quick]
#   1. handout vector (A = 1111, B = 0000, c0 toggling): worst output delay
#   2. every single-input transition (9 inputs x 2^8 states x rise/fall = 4608), worst delay per output,
#      and a correctness check of all 512 input combinations (outputs read after each 3 ns settle window)
#   3. average adder power at T = 1 ns with the 20 test vectors of full_circuit.cir (same stimulus for all designs)
#   4. transistor count and total gate area (sum of W x L) of CLA_ADDER4
# Every output drives the handout load inverter (20/10 lambda). --quick skips step 2.
import os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CELLS, CLA = sys.argv[1], sys.argv[2]
QUICK = "--quick" in sys.argv
INS = [f"a{i}" for i in range(4)] + [f"b{i}" for i in range(4)] + ["c0"]
OUTS = [f"s{i}" for i in range(4)] + ["c4"]
W, TR = float(os.environ.get("SETTLE", "3e-9")), 50e-12
HDR = f".include \"{HERE}/TSMC_180nm.txt\"\n.include \"{CELLS}\"\n.include \"{CLA}\"\n"
LOADS = "\n".join(f"XL{o} {o} l{o} VDD 0 LOADINV" for o in OUTS)


def spice(deck, tag):
    f = f"/tmp/_ev_{os.getpid()}_{tag}.cir"
    open(f, "w").write(deck)
    r = subprocess.run(["ngspice", "-b", f], capture_output=True, text=True)
    os.remove(f)
    return r.stdout + r.stderr


def handout():
    deck = HDR + f"""VDD VDD 0 1.8
VA a 0 1.8
VB b 0 0
VC0 c0 0 PULSE(0 1.8 1n 50p 50p 1.95n 4n)
X1 a a a a b b b b c0 s0 s1 s2 s3 c4 VDD 0 CLA_ADDER4
{LOADS}
.tran 1p 5n
.control
run
""" + "\n".join(f"meas tran r_{o} TRIG v(c0) VAL=0.9 RISE=1 TARG v({o}) VAL=0.9 {'RISE' if o == 'c4' else 'FALL'}=1\n"
                f"meas tran f_{o} TRIG v(c0) VAL=0.9 FALL=1 TARG v({o}) VAL=0.9 {'FALL' if o == 'c4' else 'RISE'}=1"
                for o in OUTS) + "\n.endc\n.end\n"
    out = spice(deck, "ho")
    d = {m[0]: float(m[1]) * 1e12 for m in re.findall(r"^([rf]_\w+)\s*=\s*([-\d.eE+]+)", out, re.M)}
    return d


def sweep_input(k):
    n = len(INS)
    others = [j for j in range(n) if j != k]
    seq = []
    for g in range(2 ** (n - 1)):
        s = g ^ (g >> 1)
        vals = {INS[j]: (s >> b) & 1 for b, j in enumerate(others)}
        t0 = len(seq) // 3 * 3 * W
        seq += [(t0, dict(vals, **{INS[k]: 0})), (t0 + W, dict(vals, **{INS[k]: 1})), (t0 + 2 * W, dict(vals, **{INS[k]: 0}))]
    srcs = []
    for x in INS:
        pts, last = ["0 0"], 0
        for t, v in seq:
            if v[x] != last:
                pts += [f"{round(t*1e12)}p {last*1.8}", f"{round((t+TR)*1e12)}p {v[x]*1.8}"]
                last = v[x]
        body = "\n+ ".join(" ".join(pts[i:i + 8]) for i in range(0, len(pts), 8))
        srcs.append(f"V{x} {x} 0 PWL({body})")
    vec = " ".join(f"v({o})" for o in OUTS)
    deck = HDR + f"""VDD VDD 0 1.8
{chr(10).join(srcs)}
X1 {' '.join(INS)} {' '.join(OUTS)} VDD 0 CLA_ADDER4
{LOADS}
.save {vec}
.tran 2p {round(len(seq)*W*1e12)}p
.control
run
wrdata /tmp/_ev_{os.getpid()}_{k}.txt {vec}
.endc
.end
"""
    spice(deck, f"sw{k}")
    fn = f"/tmp/_ev_{os.getpid()}_{k}.txt"
    rows = [list(map(float, l.split())) for l in open(fn) if l.strip()]
    os.remove(fn)
    t = [r[0] for r in rows]; y = [r[1::2] for r in rows]
    res, errs, ptr = [], [], 0
    for i, (ts, vals) in enumerate(seq):
        # correctness: outputs just before the next change
        tend = ts + W - 0.05e-9
        while ptr < len(t) - 1 and t[ptr + 1] <= tend:
            ptr += 1
        a = sum(vals[f"a{j}"] << j for j in range(4)); b = sum(vals[f"b{j}"] << j for j in range(4))
        want = a + b + vals["c0"]
        got = sum((1 if y[ptr][j] > 0.9 else 0) << j for j in range(5))
        if got != want:
            errs.append(f"{a}+{b}+{vals['c0']}={want} got {got}")
    ptr = 0
    for i, (ts, vals) in enumerate(seq):
        if i % 3 == 0:
            continue
        te = ts + TR / 2
        while ptr < len(t) and t[ptr] < te:
            ptr += 1
        last, j = {}, ptr
        while j < len(t) and t[j] < te + W - TR:
            for c in range(len(OUTS)):
                p, q = y[j - 1][c], y[j][c]
                if (p - 0.9) * (q - 0.9) < 0:
                    last[c] = (t[j - 1] + (0.9 - p) / (q - p) * (t[j] - t[j - 1]), "LH" if q > p else "HL")
            j += 1
        for c, (tc, edge) in last.items():
            res.append(((tc - te) * 1e12, OUTS[c], edge, f"{INS[k]} {'rise' if i % 3 == 1 else 'fall'} "
                        f"A={sum(vals[f'a{q}'] << q for q in range(4))} B={sum(vals[f'b{q}'] << q for q in range(4))} c0={vals['c0']}", k, dict(vals)))
    return res, errs


def power(T=1e-9):
    net = open(f"{HERE}/power_adder_schematic.cir").read()
    body = "\n".join(l for l in net.splitlines() if re.match(r"V(a|b)\d |Vc0 ", l))
    deck = HDR + f""".param T={T}
.param tr=50p
VDD VDD 0 1.8
VADD VADD 0 1.8
{body}
X1 a0 a1 a2 a3 b0 b1 b2 b3 c0 s0 s1 s2 s3 c4 VADD 0 CLA_ADDER4
{LOADS}
.tran 2p {{20*T}}
.control
run
meas tran iavg AVG i(vadd) FROM={{2*{T}}} TO={{20*{T}}}
.endc
.end
"""
    out = spice(deck.replace(" gnd ", " 0 ").replace(" gnd)", " 0)"), "pw")
    m = re.search(r"iavg\s*=\s*([-\d.eE+]+)", out)
    return -1.8 * float(m.group(1)) * 1e3 if m else float("nan")


def size():
    text = open(CELLS).read() + "\n" + open(CLA).read()
    params = {k: v for k, v in re.findall(r"^\.param (\w+)=([\d.eE+-]+u?)", text, re.M)}
    subs, cur = {}, None
    for line in text.splitlines():
        if line.lower().startswith(".subckt"):
            cur = line.split()[1]; subs[cur] = []
        elif line.lower().startswith(".ends"):
            cur = None
        elif cur and line[:1] in "MmXx":
            subs[cur].append(line)

    def val(e, S=1.0):
        e = e.strip("{}")
        for k, v in params.items():
            e = re.sub(rf"\b{k}\b", v.replace("u", "e-6"), e)
        e = re.sub(r"\bS\b", repr(S), e)
        return eval(e.replace("u", "e-6"))

    def walk(name, S=1.0):
        n, area = 0, 0.0
        for l in subs[name]:
            if l[0] in "Mm":
                w = val(re.search(r"W=(\S+)", l).group(1), S); L = val(re.search(r"L=(\S+)", l).group(1), S)
                n += 1; area += w * L
            else:
                toks = l.split()
                c = [t for t in toks[1:] if "=" not in t][-1]
                m = re.search(r"\bS=(\S+)", l)
                s2 = val(m.group(1), S) if m else 1.0
                a, b = walk(c, s2); n += a; area += b
        return n, area
    n, a = walk("CLA_ADDER4")
    return n, a * 1e12


if __name__ == "__main__":
    print(f"design: {CLA}")
    n, a = size()
    print(f"size: {n} transistors, total gate area {a:.2f} um^2")
    h = handout()
    print("handout vector (ps): " + " ".join(f"{k}={v:.1f}" for k, v in sorted(h.items())) + f"  -> worst {max(h.values()):.1f}")
    print(f"power at T = 1 ns (20 vectors): {power():.3f} mW")
    if not QUICK:
        with ThreadPoolExecutor(9) as ex:
            out = list(ex.map(sweep_input, range(9)))
        res = [r for o in out for r in o[0]]; errs = [e for o in out for e in o[1]]
        print(f"correctness over all sweep states: {'PASS' if not errs else 'FAIL ' + str(len(errs)) + ' e.g. ' + '; '.join(errs[:3])}")
        import json
        top = sorted(res, key=lambda r: -r[0])[:300]
        json.dump([{"d": r[0], "out": r[1], "edge": r[2], "k": r[4], "state": r[5]} for r in top],
                  open(os.path.splitext(CLA)[0] + "_worst.json", "w"))
        worst = {}
        for d, o, e, where, *_ in res:
            if (o, e) not in worst or d > worst[(o, e)][0]:
                worst[(o, e)] = (d, where)
        for (o, e), (d, where) in sorted(worst.items()):
            print(f"  {o} {e}: {d:7.1f} ps  ({where})")
        d, where = max((v for v in worst.values()))
        print(f"WORST single-input delay: {d:.1f} ps ({where})")
