# Reads ../plots/cla_exhaustive.txt (from test_cla.cir) and checks S and c4 against A + B + c0
import sys
rows = []
for line in open(sys.argv[1] if len(sys.argv) > 1 else "../plots/cla_exhaustive.txt"):
    f = line.split()
    if f:
        rows.append([float(x) for x in f])
# wrdata writes "time value" pairs per vector: keep the time column once, then the values
t = [r[0] for r in rows]
vals = [r[1::2] for r in rows]
bit = lambda v: 1 if v > 0.9 else 0
errors = 0
for v in range(512):
    ts = v * 1e-9 + 0.9e-9
    i = min(range(len(t)), key=lambda k: abs(t[k] - ts)) if v == 0 else i0 + int(round((ts - t[i0]) / (t[1] - t[0])))
    if v == 0:
        i0 = i
    x = [bit(val) for val in vals[i]]
    c0, a, b = x[0], sum(x[1 + k] << k for k in range(4)), sum(x[5 + k] << k for k in range(4))
    s, c4 = sum(x[9 + k] << k for k in range(4)), x[13]
    exp = a + b + c0
    if (v & 1, (v >> 1) & 15, (v >> 5) & 15) != (c0, a, b) or s + 16 * c4 != exp:
        errors += 1
        if errors <= 10:
            print(f"vector {v}: a={a} b={b} c0={c0} -> got s={s} c4={c4}, expected {exp}")
print(f"{512 - errors}/512 vectors correct")
