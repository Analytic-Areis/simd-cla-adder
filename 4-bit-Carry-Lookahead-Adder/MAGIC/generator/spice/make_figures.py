# Exports every ngspice plot needed for the Part I report to ../figures/ (PNG, plus the SVG ngspice writes).
# The .cir files are not changed: each figure is made from a temporary copy in which the "plot" line is
# replaced by "hardcopy" (same signals, same title), with optional .param overrides and a zoom window.
# usage: python3 make_figures.py            (all)        python3 make_figures.py Q10_T1p54ns_pass
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "figures")
TITLE = "kushwanth_lanka-2025102072-P1-"

# name: (source netlist, {param: value}, plot arguments or None = the file's own plot line, title suffix)
FULL = "v(clk)+12 v(c0_in)+10 v(so0)+8 v(so1)+6 v(so2)+4 v(so3)+2 v(co)"
FIGS = {
    "Q3_cells":                  ("test_cells.cir", {}, None, "Q3-cells"),
    "Q3_dff":                    ("test_dff.cir", {}, None, "Q3-dff"),
    "Q3_adder_first64":          ("test_cla.cir", {}, None, "Q3-cla-adder"),
    "Q4_setup_pass_tsu80ps":     ("dff_setup_hold.cir", {"tsu": "80p"}, "v(clk)+4 v(dsf)+2 v(qsf) xlimit 1.5n 3n", "Q4-setup-tsu80ps-pass"),
    "Q4_setup_fail_tsu40ps":     ("dff_setup_hold.cir", {"tsu": "40p"}, "v(clk)+4 v(dsf)+2 v(qsf) xlimit 1.5n 3n", "Q4-setup-tsu40ps-fail"),
    "Q4_hold_pass_th100ps":      ("dff_setup_hold.cir", {"th": "100p"}, "v(clk)+4 v(dhr)+2 v(qhr) xlimit 1.5n 3n", "Q4-hold-th100ps-pass"),
    "Q4_hold_fail_th0ps":        ("dff_setup_hold.cir", {"th": "0p"}, "v(clk)+4 v(dhr)+2 v(qhr) xlimit 1.5n 3n", "Q4-hold-th0ps-fail"),
    "Q5_cells_sch_vs_layout":    ("compare_cells_layout.cir", {}, None, "Q5-cells-sch-vs-layout"),
    "Q5_dff_sch_vs_layout":      ("compare_dff_layout.cir", {}, None, "Q5-dff-sch-vs-layout"),
    "Q5_pg4_sch_vs_layout":      ("verify_pg4.cir", {}, None, "Q5-pg4-sch-vs-layout"),
    "Q5_cla4_sch_vs_layout":     ("verify_cla4.cir", {}, None, "Q5-cla4-sch-vs-layout"),
    "Q5_sum4_sch_vs_layout":     ("verify_sum4.cir", {}, None, "Q5-sum4-sch-vs-layout"),
    "Q6_full_schematic_T2ns":    ("full_circuit.cir", {"T": "2n"}, None, "Q6-full-circuit-T2ns"),
    "Q6_full_schematic_T875ps":  ("full_circuit.cir", {"T": "875p"}, None, "Q6-full-circuit-T875ps"),
    "Q8_full_postlayout_T2ns":   ("full_circuit_layout.cir", {"T": "2n"}, None, "Q8-full-circuit-postlayout-T2ns"),
    "Q9_worstcase_schematic":    ("cla_delay.cir", {}, None, "Q9-worstcase-schematic"),
    "Q9_worstcase_postlayout":   ("cla_delay_layout.cir", {}, None, "Q9-worstcase-postlayout"),
    "Q9_gpath_postlayout":       ("gpath_delay_layout.cir", {}, None, "Q9-gpath-sch-vs-postlayout"),
    "Q10_T1000ps_pass":          ("full_circuit_layout.cir", {"T": "1n"}, FULL, "Q10-postlayout-T1000ps-pass"),
    "Q10_T1000ps_pass_zoom":     ("full_circuit_layout.cir", {"T": "1n"}, FULL + " xlimit 39n 42n", "Q10-T1000ps-vector38-correct"),
    "Q10_T998ps_fail_zoom":      ("full_circuit_layout.cir", {"T": "998p"}, FULL + " xlimit 38.922n 41.916n", "Q10-T998ps-vector38-weak-level"),
    "Q11_adder_supply_current":  ("power_adder_layout.cir", {}, None, "Q11-adder-supply-current-postlayout"),
    "Q11_full_supply_current":   ("power_full_layout.cir", {}, None, "Q11-full-supply-current-postlayout"),
}


def make(name):
    src, params, plot, title = FIGS[name]
    text = open(os.path.join(HERE, src)).read()
    for k, v in params.items():
        text, n = re.subn(rf"^\.param {k}=.*$", f".param {k}={v}", text, flags=re.M)
        assert n, f"{src} has no .param {k}"
    svg = os.path.join(OUT, f"{name}.svg")
    if src == "dff_setup_hold.cir":                  # its control block is a sweep loop: replace it
        text = text[:text.index(".control")] + ".control\nrun\nplot\n.endc\n.end\n"
    lines, done = [], False
    for line in text.splitlines():
        if line.startswith("wrdata") or line.startswith("set curplottitle"):
            continue                                 # don't overwrite the data files; title set below
        if line.startswith("plot") and not done:
            args = plot or line[len("plot"):].strip()
            # relative path: ngspice's hardcopy can't take a file name with spaces ("VLSI project")
            lines += [f"set curplottitle={TITLE}{title}", "set hcopydevtype=svg",
                      f"hardcopy ../figures/{name}.svg {args}"]
            done = True
            continue
        lines.append(line)
    assert done, f"{src}: no plot line"
    tmp = os.path.join(HERE, f"_fig_{name}.cir")
    open(tmp, "w").write("\n".join(lines) + "\n")
    r = subprocess.run(["ngspice", "-b", os.path.basename(tmp)], cwd=HERE, capture_output=True, text=True)
    os.remove(tmp)
    if not os.path.exists(svg):
        print(f"{name}: FAILED\n{r.stdout[-800:]}"); return
    # SVG -> PNG (Quick Look renders 1400x1400 with the 4:3 plot centred), then crop to 1400x1050
    subprocess.run(["qlmanage", "-t", "-s", "1400", "-o", OUT, svg], capture_output=True)
    png = os.path.join(OUT, f"{name}.png")
    os.replace(svg + ".png", png)
    subprocess.run(["sips", "-c", "1050", "1400", png, "--out", png], capture_output=True)
    print(f"{name}: ok")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or FIGS:
        make(name)
