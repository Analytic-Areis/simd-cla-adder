# Finds the clock limit when the slowest input changes from exhaustive_search.py go through the whole clocked chip
# (input flip-flops -> adder -> output flip-flops), and shows which of them fail first.
#
# The list comes from ../plots/exhaustive_search.txt: the slowest input change of every output and edge, and the 15
# slowest overall, for schematic and layout. Each one is applied as p, p, q so the start vector is held for a cycle.
# It runs in a temporary copy, so the normal test bench and its figures are not touched.
#
# usage: python3 clock_limit_search.py [spice folder to test]     (default: this folder)
#        writes ../plots/clock_limit_search.txt in this folder, or prints only when another folder is tested
import os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HERE


def pairs():
    text = open(os.path.join(HERE, "../plots/exhaustive_search.txt")).read()
    text = text[text.index("After re-running"):]                # refined table + the two slowest lists
    found = re.findall(r"(\d+)\+(\d+)\+(\d) -> (\d+)\+(\d+)\+(\d)", text)
    return list(dict.fromkeys(tuple(map(int, f)) for f in found))


def vectors():
    V = [tuple(map(int, l.split())) for l in open(os.path.join(HERE, "vectors_full.txt")) if l.strip()][:27]
    start = len(V)
    for a, b, c, d, e, f in pairs():
        V += [(a, b, c), (a, b, c), (d, e, f)]
    return V, start


def prepare(work):
    """temporary copy of the spice folder with the long vector list"""
    os.makedirs(os.path.join(work, "plots"))
    spice = os.path.join(work, "spice")
    shutil.copytree(SRC, spice, ignore=shutil.ignore_patterns("__pycache__", "*.log"))
    shutil.copy(os.path.join(HERE, "gen_full_stimulus.py"), spice)
    shutil.copy(os.path.join(HERE, "sweep_fmax.py"), spice)
    V, _ = vectors()
    open(os.path.join(spice, "vectors_full.txt"), "w").write("".join(f"{a} {b} {c}\n" for a, b, c in V))
    subprocess.run([sys.executable, "gen_full_stimulus.py"], cwd=spice, check=True, capture_output=True)
    return spice


def sweep(spice, args):
    r = subprocess.run([sys.executable, "sweep_fmax.py", *args], cwd=spice, capture_output=True, text=True)
    return r.stdout.strip()


def limit(spice, layout, lo, hi):
    args = ["--bisect", f"{lo}p", f"{hi}p"] + (["--layout"] if layout else [])
    out = sweep(spice, args)
    period = int(re.search(r"= (\d+) ps", out).group(1))
    fails = sweep(spice, [f"{period - 10}p", f"{period}p"] + (["--layout"] if layout else []))
    return out, fails


if __name__ == "__main__":
    work = tempfile.mkdtemp(prefix="cls_", dir=os.environ.get("CLS_TMP"))
    try:
        spice = prepare(work)
        V, start = vectors()
        print(f"{len(pairs())} slow input changes, {len(V)} vectors in all", flush=True)
        with ThreadPoolExecutor(2) as ex:
            s = ex.submit(limit, spice, False, 800, 1700)
            l = ex.submit(limit, spice, True, 900, 1900)
            res = [("schematic", s.result()), ("layout", l.result())]
        lines = [f"{len(pairs())} slow input changes, {len(V)} vectors in all (the first 27 standard vectors, then each slow change)"]
        for nm, (out, fails) in res:
            lines += [f"{nm}: {out}", fails]
        print("\n".join(lines))
        if SRC == HERE:
            open(os.path.join(HERE, "../plots/clock_limit_search.txt"), "w").write("\n".join(lines) + "\n")
    finally:
        shutil.rmtree(work, ignore_errors=True)
