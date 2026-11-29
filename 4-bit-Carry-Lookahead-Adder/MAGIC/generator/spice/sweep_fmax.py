# Runs full_circuit.cir at different clock periods and checks every registered sum.
# A sum only counts as correct if every output bit is also a full logic level: within 10 % of 0 V or of 1.8 V.
# usage: python3 sweep_fmax.py 2n 1n 0.8n ...          check these periods (no periods = default sweep)
#        python3 sweep_fmax.py --bisect 0.5n 1.5n      find the shortest passing period (2 ps resolution)
#        add NAME=VALUE (e.g. T=2n) to override a .param in the netlist
#        --layout   use full_circuit_layout.cir (extracted layout) instead of full_circuit.cir (schematic)
import os, re, subprocess, sys, atexit
TMP = f"_sweep_tmp_{os.getpid()}"          # own temp files, so two sweeps can run at once
atexit.register(lambda: [os.remove(f) for f in (f'{TMP}.cir', f'../plots/{TMP}.txt') if os.path.exists(f)])
SCALE = {"n": 1e-9, "p": 1e-12}
def sec(s): return float(s[:-1]) * SCALE[s[-1]] if s[-1] in SCALE else float(s)
V = [tuple(map(int, l.split())) for l in open("vectors_full.txt") if l.strip()]
args = [a for a in sys.argv[1:] if "=" not in a]
NETLIST = "full_circuit_layout.cir" if "--layout" in args else "full_circuit.cir"
args = [a for a in args if a != "--layout"]
base = open(NETLIST).read()
for a in sys.argv[1:]:
    if "=" in a:
        k, v = a.split("=", 1)
        base = re.sub(rf"^\.param {k}=.*$", f".param {k}={v}", base, flags=re.M)
def run(period):
    net = re.sub(r"^\.param T=.*$", f".param T={period}", base, flags=re.M)
    net = re.sub(r"\.\./plots/full_circuit\w*_out\.txt", f"../plots/{TMP}.txt", net)
    open(f"{TMP}.cir", "w").write(net)
    subprocess.run(["ngspice", "-b", f"{TMP}.cir"], capture_output=True)
    rows = [list(map(float, l.split())) for l in open(f"../plots/{TMP}.txt") if l.strip()]
    t = [r[0] for r in rows]; y = [r[1::2] for r in rows]
    T = sec(period); bad = []
    for k, (a, b, c) in enumerate(V):
        ts = (k + 3) * T                      # just before the output changes again
        i = max(j for j in range(len(t)) if t[j] <= ts)
        q = [1 if v > 0.9 else 0 for v in y[i][1:]]
        got = q[0] + 2*q[1] + 4*q[2] + 8*q[3] + 16*q[4]
        if got != a + b + c:
            bad.append(f"vec{k}: {a}+{b}+{c}={a+b+c} got {got}")
        elif any(0.18 < v < 1.62 for v in y[i][1:]):     # right value, but not a full logic level (within 10 % of a rail)
            bad.append(f"vec{k}: {a}+{b}+{c}={a+b+c} weak level " + " ".join(f"{v:.2f}" for v in y[i][1:]))
    return bad
if args[:1] == ["--bisect"]:
    lo, hi = sec(args[1]), sec(args[2])     # lo assumed failing, hi assumed passing
    while hi - lo > 2e-12:
        mid = round((lo + hi) / 2 / 1e-12) * 1e-12
        if run(f"{mid/1e-12:.0f}p"): lo = mid
        else: hi = mid
    print(f"shortest passing period = {hi/1e-12:.0f} ps  ->  fmax = {1/hi/1e9:.3f} GHz")
    sys.exit()
periods = args or ["2n", "1.2n", "1n", "0.9n", "0.85n", "0.8n", "0.75n", "0.7n", "0.65n", "0.6n", "0.55n", "0.5n"]
for p in periods:
    bad = run(p)
    f = 1 / sec(p) / 1e9
    print(f"T = {p:>6} ({f:.2f} GHz): " + ("PASS" if not bad else f"FAIL {len(bad)} -> " + "; ".join(bad[:3])))
