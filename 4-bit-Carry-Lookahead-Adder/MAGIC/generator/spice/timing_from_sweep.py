# Reads a setup/hold sweep (from dff_setup_hold*.cir) and reports clock-to-Q, setup and hold
# using the 10 % clock-to-Q push-out rule, interpolated between sweep points.
# usage: python3 timing_from_sweep.py ../plots/dff_setup_hold_sweep.txt
import sys
rows = {"SU": [], "HO": []}
for line in open(sys.argv[1]):
    f = line.split()
    if f and f[0] in rows:
        t = float(f[1].rstrip("p")) if f[1] != "0p" else 0.0
        rows[f[0]].append((t, float(f[2]) * 1e12, float(f[4]) * 1e12))
def edge(data, col):
    nominal = data[0][col]                      # largest margin = normal clock-to-Q
    limit = 1.1 * nominal
    for (t1, *a), (t2, *b) in zip(data, data[1:]):
        d1, d2 = a[col - 1], b[col - 1]
        if d2 <= 0 or d2 > limit:               # failed (0) or pushed out past 10 %
            if d2 <= 0: return nominal, t1      # failure between points: take the last good one
            return nominal, t1 + (limit - d1) / (d2 - d1) * (t2 - t1)
    return nominal, data[-1][0]
for name, key in (("setup", "SU"), ("hold", "HO")):
    r = [edge(rows[key], 1), edge(rows[key], 2)]
    worst = max(r[0][1], r[1][1])
    print(f"{name}: Q rising {r[0][1]:6.1f} ps, Q falling {r[1][1]:6.1f} ps  ->  {name} time = {worst:.1f} ps")
    if key == "SU":
        print(f"clock-to-Q: {r[0][0]:.1f} ps (Q rising), {r[1][0]:.1f} ps (Q falling)")
