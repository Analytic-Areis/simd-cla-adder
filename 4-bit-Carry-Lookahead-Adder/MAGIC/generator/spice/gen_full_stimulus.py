# Rewrites the input sources (and the vector list in the header comment) of full_circuit.cir and
# full_circuit_layout.cir from vectors_full.txt, so both test benches always apply the same vectors.
# Vector k is applied at (k + 0.5) T; the simulation runs for (number of vectors + 3) T.
# usage: python3 gen_full_stimulus.py
import os, re
os.chdir(os.path.dirname(os.path.abspath(__file__)))
V = [tuple(map(int, l.split())) for l in open("vectors_full.txt") if l.strip()]
bits = {f"a{i}": [(a >> i) & 1 for a, b, c in V] for i in range(4)}
bits |= {f"b{i}": [(b >> i) & 1 for a, b, c in V] for i in range(4)}
bits["c0"] = [c for a, b, c in V]
src = []
for name in ["a0", "b0", "a1", "b1", "a2", "b2", "a3", "b3", "c0"]:
    pts, last = ["0 0.0"], 0
    for k, v in enumerate(bits[name]):
        if v != last:
            pts += [f"{{({k}+0.5)*T}} {last*1.8:.1f}", f"{{({k}+0.5)*T+tr}} {v*1.8:.1f}"]
            last = v
    src.append(f"V{name} {name}_in gnd PWL({' '.join(pts)})")
comment = "\n".join(f"*   vector {k:2d}: A={a:2d} B={b:2d} c0={c} -> sum={a+b+c:2d}" for k, (a, b, c) in enumerate(V))
for f in ("full_circuit.cir", "full_circuit_layout.cir"):
    t = open(f).read()
    lines = [l for l in t.splitlines() if not re.match(r"V(a|b)\d \w+_in |Vc0 c0_in ", l)
             and not re.match(r"\*   vector +\d+:", l)]
    t = "\n".join(lines) + "\n"
    t = t.replace("VCLK CLK", "\n".join(src) + "\nVCLK CLK", 1) if "VCLK CLK" in t else t
    t = re.sub(r"^(\*.*final sum outputs.*)$", r"\1\n" + comment.replace("\\", "\\\\"), t, count=1, flags=re.M)
    t = re.sub(r"\.tran 5p \{\d+\*T\}", f".tran 5p {{{len(V) + 3}*T}}", t)
    open(f, "w").write(t)
    print(f"{f}: {len(V)} vectors")
