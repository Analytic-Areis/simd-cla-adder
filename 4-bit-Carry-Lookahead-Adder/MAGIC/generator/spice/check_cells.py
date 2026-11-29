# Part I Q3 / Q5 (Draft 2): every cell, schematic vs post-layout (extracted from MAGIC).
# For each cell: all input combinations (truth table) and every single-input transition, with the inputs
# driven through unit inverters (realistic edges) and the output on the handout load inverter.
# Reports the worst tpLH / tpHL of the schematic and of the layout, and writes ../plots/cells_d2.json.
# usage: python3 check_cells.py
import itertools, json, os, subprocess

CELLS = {  # name: (subckt, inputs, logic)
    "inv":   ("INV",   ["A"],           lambda v: 1 - v[0]),
    "nand2": ("NAND2", ["A", "B"],      lambda v: 1 - (v[0] & v[1])),
    "nor2":  ("NOR2",  ["A", "B"],      lambda v: 1 - (v[0] | v[1])),
    "aoi21": ("AOI21", ["A", "B", "C"], lambda v: 1 - ((v[0] & v[1]) | v[2])),
    "oai21": ("OAI21", ["A", "B", "C"], lambda v: 1 - ((v[0] | v[1]) & v[2])),
    "xor2":  ("XOR2",  ["A", "B"],      lambda v: v[0] ^ v[1]),
    "xnor2": ("XNOR2", ["A", "B"],      lambda v: 1 - (v[0] ^ v[1])),
    # sized variants used in the adder (same schematic subckt with S < 1)
    "nor2_s06":  ("NOR2 S=0.6",  ["A", "B"],      lambda v: 1 - (v[0] | v[1])),
    "nand2_s08": ("NAND2 S=0.8", ["A", "B"],      lambda v: 1 - (v[0] & v[1])),
    "aoi21_s08": ("AOI21 S=0.8", ["A", "B", "C"], lambda v: 1 - ((v[0] & v[1]) | v[2])),
    "oai21_s08": ("OAI21 S=0.8", ["A", "B", "C"], lambda v: 1 - ((v[0] | v[1]) & v[2])),
}
W, TR = 1e-9, 50e-12
os.chdir(os.path.dirname(os.path.abspath(__file__)))
results = {}
for name, (sub, ins, logic) in CELLS.items():
    n = len(ins)
    seq = []   # (values, edge input index or None)
    for k in range(n):
        for others in itertools.product((0, 1), repeat=n - 1):
            v = list(others[:k]) + [0] + list(others[k:])
            seq += [(list(v), None), (v[:k] + [1] + v[k + 1:], k), (list(v), k)]
    # drivers are inverters, so the sources carry the complement
    srcs = []
    for i, x in enumerate(ins):
        pts, last = [f"0 {1.8}"], 0
        for j, (v, _) in enumerate(seq):
            if v[i] != last:
                t = j * W
                pts += [f"{round(t*1e12)}p {(1-last)*1.8}", f"{round((t+TR)*1e12)}p {(1-v[i])*1.8}"]
                last = v[i]
        srcs.append(f"V{x} {x}i 0 PWL({' '.join(pts)})\nXD{x} {x}i {x} VDD 0 INV")
    deck = f"""* {name}: schematic vs layout
.include TSMC_180nm.txt
.include cells.cir
.include {name}_ext.cir
VDD VDD 0 1.8
{chr(10).join(srcs)}
XS {' '.join(ins)} ys VDD 0 {sub}
XE {' '.join(ins)} ye VDD 0 {name.upper()}_EXT
XLS ys ls VDD 0 LOADINV
XLE ye le VDD 0 LOADINV
.tran 1p {round(len(seq)*W*1e12)}p
.control
run
wrdata _cc_{name}.txt {' '.join(f'v({x})' for x in ins)} v(ys) v(ye)
.endc
.end
"""
    open(f"_cc_{name}.cir", "w").write(deck)
    subprocess.run(["ngspice", "-b", f"_cc_{name}.cir"], capture_output=True)
    rows = [list(map(float, l.split())) for l in open(f"_cc_{name}.txt") if l.strip()]
    os.remove(f"_cc_{name}.cir"); os.remove(f"_cc_{name}.txt")
    t = [r[0] for r in rows]; y = [r[1::2] for r in rows]
    res = {"sch": {"LH": 0, "HL": 0}, "lay": {"LH": 0, "HL": 0}, "ok_sch": True, "ok_lay": True}
    ptr = 0
    for j, (v, k) in enumerate(seq):
        tend = (j + 1) * W - 0.05e-9
        while ptr < len(t) - 1 and t[ptr + 1] <= tend:
            ptr += 1
        want = logic(v)
        for col, ver in ((n, "sch"), (n + 1, "lay")):
            if (1 if y[ptr][col] > 0.9 else 0) != want:
                res["ok_" + ver] = False
        if k is None:
            continue
        # input k's own 50 % crossing (after its driver) -> output 50 % crossing
        i0 = next(i for i in range(len(t)) if t[i] >= j * W)
        tin = None
        for i in range(i0 + 1, len(t)):
            a, b = y[i - 1][k], y[i][k]
            if (a - 0.9) * (b - 0.9) < 0:
                tin = t[i - 1] + (0.9 - a) / (b - a) * (t[i] - t[i - 1]); break
        for col, ver in ((n, "sch"), (n + 1, "lay")):
            for i in range(i0 + 1, len(t)):
                if t[i] > (j + 1) * W:
                    break
                a, b = y[i - 1][col], y[i][col]
                if (a - 0.9) * (b - 0.9) < 0:
                    d = (t[i - 1] + (0.9 - a) / (b - a) * (t[i] - t[i - 1]) - tin) * 1e12
                    e = "LH" if b > a else "HL"
                    res[ver][e] = max(res[ver][e], round(d, 1))
    results[name] = res
    print(f"{name:6s} truth table: schematic {'OK' if res['ok_sch'] else 'FAIL'}, layout {'OK' if res['ok_lay'] else 'FAIL'}"
          f" | worst tpLH {res['sch']['LH']:6.1f} -> {res['lay']['LH']:6.1f} ps,"
          f" tpHL {res['sch']['HL']:6.1f} -> {res['lay']['HL']:6.1f} ps (schematic -> layout)")
json.dump(results, open("../plots/cells_d2.json", "w"), indent=1)
