# Random search for slow MULTI-input transitions of the adder (several inputs switching at the same time),
# schematic vs extracted layout. The single-input sweep (transition_sweep.py) covers every one-input change;
# this tries N random pairs plus the classic hard cases, and reports the slowest ones found. It is quick but only a
# sample: it missed the true slowest vector. exhaustive_search.py tries all 512 x 511 pairs and gives the final numbers.
# usage: python3 multi_input_search.py [N]        (default 2000, seeded so the result is repeatable)
import os, random, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__)))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
W, TR = 1.5e-9, 50e-12
INS = [f"a{i}" for i in range(4)] + [f"b{i}" for i in range(4)] + ["c0"]
OUTS = [f"s{i}" for i in range(4)] + ["c4"]
random.seed(1)
def vec(a, b, c): return [(a >> i) & 1 for i in range(4)] + [(b >> i) & 1 for i in range(4)] + [c]
pairs = [((0, 0, 0), (15, 15, 1)), ((15, 15, 1), (0, 0, 0)), ((15, 0, 0), (15, 0, 1)), ((5, 1, 0), (7, 1, 0))]
while len(pairs) < N:
    p = tuple(random.randrange(16) for _ in range(2)) + (random.randrange(2),)
    q = tuple(random.randrange(16) for _ in range(2)) + (random.randrange(2),)
    if p != q:
        pairs.append((p, q))

def run(chunk_id, chunk):
    seq = []
    for i, (p, q) in enumerate(chunk):
        seq += [(2 * i * W, vec(*p)), ((2 * i + 1) * W, vec(*q))]
    srcs = []
    for j, x in enumerate(INS):
        pts, last = ["0 0"], 0
        for t, v in seq:
            if v[j] != last:
                pts += [f"{round(t*1e12)}p {last*1.8}", f"{round((t+TR)*1e12)}p {v[j]*1.8}"]
                last = v[j]
        body = "\n+ ".join(" ".join(pts[i:i + 8]) for i in range(0, len(pts), 8))
        srcs.append(f"V{x} {x} 0 PWL({body})")
    so = " ".join(f"{o}_s" for o in OUTS); eo = " ".join(f"{o}_e" for o in OUTS)
    loads = "\n".join(f"XL{o}{w} {o}_{w} l{o}{w} VDD 0 LOADINV" for o in OUTS for w in "se")
    vecs = " ".join(f"v({o}_s) v({o}_e)" for o in OUTS)
    f = f"_mi_{chunk_id}"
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
.tran 2p {round(len(seq)*W*1e12)}p
.control
run
wrdata {f}.txt {vecs}
.endc
.end
""")
    subprocess.run(["ngspice", "-b", f + ".cir"], capture_output=True)
    rows = [list(map(float, l.split())) for l in open(f + ".txt") if l.strip()]
    os.remove(f + ".cir"); os.remove(f + ".txt")
    t = [r[0] for r in rows]; y = [r[1::2] for r in rows]
    res, ptr = [], 0
    for i, (p, q) in enumerate(chunk):
        te = (2 * i + 1) * W + TR / 2
        while ptr < len(t) and t[ptr] < te:
            ptr += 1
        last, j = {}, ptr
        while j < len(t) and t[j] < te + W - TR:
            for c in range(len(y[0])):
                a, b = y[j - 1][c], y[j][c]
                if (a - 0.9) * (b - 0.9) < 0:
                    last[c] = (t[j - 1] + (0.9 - a) / (b - a) * (t[j] - t[j - 1]) - te) * 1e12
            j += 1
        for c, d in last.items():
            res.append((d, "sch" if c % 2 == 0 else "lay", OUTS[c // 2], p, q))
    return res

chunks = [pairs[i::9] for i in range(9)]
with ThreadPoolExecutor(9) as ex:
    allres = [r for out in ex.map(lambda a: run(*a), enumerate(chunks)) for r in out]
for ver in ("sch", "lay"):
    top = sorted((r for r in allres if r[1] == ver), reverse=True)[:5]
    print(f"{ver}: slowest of {len(pairs)} vector pairs:")
    for d, _, o, p, q in top:
        print(f"   {d:7.1f} ps  {o}   A,B,c0 = {p[0]},{p[1]},{p[2]} -> {q[0]},{q[1]},{q[2]}")
