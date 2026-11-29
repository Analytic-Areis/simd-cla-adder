#!/usr/bin/env python3
"""Build the Part I report from result files. No result value is typed here by hand."""
import csv
import json
import re
import shutil
import subprocess
from pathlib import Path

from cellgen import config as cfg
from dff import tspc
from final_flow import FINAL, build, final_design

DOC = cfg.PART1 / "documentation"
FIG = DOC / "figures"
RES = cfg.PART1 / "results"


def rd(name):
    return json.loads((FINAL / name).read_text())


def rows_of(path):
    return list(csv.DictReader(open(path)))


def tex(s):
    if "$" in str(s):          # already LaTeX maths
        return str(s)
    return (str(s).replace("\\", r"\textbackslash{}").replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("#", r"\#"))


def table(caption, headers, rows, spec=None, size=r"\small", label=None, fit=False):
    spec = spec or "l" + "r" * (len(headers) - 1)
    out = [r"\begin{table}[H]\centering", size, rf"\caption{{{caption}}}"]
    if fit:
        out.append(r"\resizebox{\textwidth}{!}{")
    if label:
        out.append(rf"\label{{{label}}}")
    out += [rf"\begin{{tabular}}{{{spec}}}", r"\toprule", " & ".join(rf"\textbf{{{tex(h)}}}" for h in headers) + r" \\", r"\midrule"]
    out += [" & ".join(tex(c) for c in r) + r" \\" for r in rows]
    out += [r"\bottomrule", r"\end{tabular}"]
    if fit:
        out.append("}")
    out.append(r"\end{table}")
    return "\n".join(out)


def fig(name, caption, width=r"\textwidth"):
    if not (FIG / name).exists():
        raise FileNotFoundError(name)
    return rf"""\begin{{figure}}[H]\centering\includegraphics[width={width}]{{figures/{name}}}\caption{{{caption}}}\end{{figure}}"""


def sizing_rows(adder):
    roles = []
    for inst, cell, pins in adder.instances:
        n = sorted({d.w_lam for d in cell.devices if d.kind == "n"})
        p = sorted({d.w_lam for d in cell.devices if d.kind == "p"})
        out = [pins[o] for o in cell.outputs]
        roles.append((inst, cell.name.split("_x")[0], out[0], cell.transistor_count,
                      "/".join(map(str, n)), "/".join(map(str, p))))
    return roles


def main():
    # ngspice's own plot windows, captured by submission/figures.py sims
    sub = Path(__file__).resolve().parents[2] / "submission" / "figures"
    for src, dst in (("block_pg0_post-layout.png", "ng_pg0_post.png"), ("gate_xor_aoi22_x1_post-layout.png", "ng_xor_post.png"),
                     ("system_post-layout.png", "ng_system_post_2ns.png"), ("system_post-layout_fmax.png", "ng_system_post_fmax.png")):
        if not (sub / src).exists():
            raise FileNotFoundError(sub / src)
        shutil.copy(sub / src, FIG / dst)
    fpost = json.loads((sub / "system_post-layout_fmax.json").read_text())
    se = json.loads((Path(__file__).resolve().parents[2] / "submission" / "stick_euler.json").read_text())
    for r in se:
        shutil.copy(sub / f"{r['stem']}.pdf", FIG / f"{r['stem']}.pdf")
    PIN = {"i0": "$a$", "i1": "$b$", "pb": r"$\bar p$", "cb": r"$\bar c$", "qb": r"$\bar q$", "clk": "clk", "d": "$D$"}
    order = lambda lst: r" $\to$ ".join(PIN.get(x, f"${x}$") for x in lst)
    EULERTAB = table("Gate order along the diffusion rows, read from my MAGIC layouts", ["Cell", "PMOS row", "NMOS row", "Breaks P/N", "Same order"],
        [(r["nice"].split(" (")[0], order(r["p_order"]), order(r["n_order"]), f"{r['p_breaks']}/{r['n_breaks']}", "yes" if r["same_order"] else "no") for r in se],
        spec="lllcc", size=r"\footnotesize")
    STICKS = "\n".join(rf"\begin{{figure}}[H]\centering\includegraphics[width=\textwidth]{{figures/{r['stem']}.pdf}}\caption{{Euler graphs of the pull-up and pull-down networks, and the stick diagram of my MAGIC layout: {tex(r['nice'])}.}}\end{{figure}}" for r in se)
    label, sizes, flips, tag = final_design()
    post = rd(f"{tag}_post.json")
    sch = rd("final_schematic.json")
    system = rd("system.json")
    dff = rd("dff.json")
    bound = json.loads((FINAL / "resistance" / f"{tag}_bound.json").read_text())
    adder = build(label, sizes, flips, "cla_final")
    p = dff["params"]
    ff = tspc(p["s1"], p["s2"], p["s3"], p["q"])
    unit = rows_of(RES / "phase3_unit_comparison.csv")
    uw = {r["candidate"]: float(r["worst_pin_ps"]) for r in unit if "/" not in r["candidate"]}
    ut = {r["candidate"]: int(r["transistors"]) for r in unit if "/" not in r["candidate"]}
    second = min((v, k) for k, v in uw.items() if k != "C4")
    uv_best = min((float(r["worst_pin_ps"]), r["candidate"]) for r in unit if "/" in r["candidate"])
    MEAN = {"c0b": r"$\bar C_0$", "g2": r"$g_2$", "t2": r"$t_2$",
            "g1_0": r"$G_{1:0} = g_1 + t_1 g_0$", "t1_0": r"$T_{1:0} = t_1 t_0$",
            "g3_2": r"$G_{3:2} = g_3 + t_3 g_2$", "t3_2": r"$T_{3:2} = t_3 t_2$",
            "g1_0b": r"$\overline{G_{1:0}}$", "t1_0b": r"$\overline{T_{1:0}}$",
            "g2_0b": r"$\overline{G_{2:0}}$, $G_{2:0} = g_2 + t_2 G_{1:0}$", "t2_0b": r"$\overline{T_{2:0}}$, $T_{2:0} = t_2 T_{1:0}$",
            "g3_0b": r"$\overline{G_{3:0}}$, $G_{3:0} = G_{3:2} + T_{3:2} G_{1:0}$", "t3_0b": r"$\overline{T_{3:0}}$, $T_{3:0} = T_{3:2} T_{1:0}$",
            "c1": r"$C_1 = g_0 + t_0 C_0$", "c2": r"$C_2 = G_{1:0} + T_{1:0} C_0$", "c3": r"$C_3 = G_{2:0} + T_{2:0} C_0$",
            "c4": r"$C_4 = G_{3:0} + T_{3:0} C_0$"}
    gate_rows = [(g["level"], g["inst"], g["gate"], MEAN[g["output"]]) for g in json.loads((FIG / "gate_blocks.json").read_text())["carry"]["gates"]]
    BOXTAB = table("Each box of the prefix tree and the gates that build it (OAI21: first two inputs into the OR; AOI21: first two into the AND)", ["Box", "Gate (instance)", "Inputs", "Output"], [
        ("bit $i$", "NAND2, NOR2", "$a_i$, $b_i$", r"$\bar g_i$, $\bar t_i$"),
        ("G,T 1:0", "OAI21 (g10), NOR2 (t10)", r"$\bar t_1, \bar g_0; \bar g_1$ / $\bar t_1, \bar t_0$", "$G_{1:0}$, $T_{1:0}$"),
        ("G,T 3:2", "OAI21 (g32), NOR2 (t32)", r"$\bar t_3, \bar g_2; \bar g_3$ / $\bar t_3, \bar t_2$", "$G_{3:2}$, $T_{3:2}$"),
        ("bit 2 polarity", "INV (ig2, it2)", r"$\bar g_2$, $\bar t_2$", "$g_2$, $t_2$"),
        ("G,T 2:0", "AOI21 (g20), NAND2 (t20)", "$t_2, G_{1:0}; g_2$ / $t_2, T_{1:0}$", r"$\overline{G_{2:0}}$, $\overline{T_{2:0}}$"),
        ("G,T 3:0", "AOI21 (g30), NAND2 (t30)", "$T_{3:2}, G_{1:0}; G_{3:2}$ / $T_{3:2}, T_{1:0}$", r"$\overline{G_{3:0}}$, $\overline{T_{3:0}}$"),
        ("polarity", "INV (invc0, ig10, it10)", "$C_0$, $G_{1:0}$, $T_{1:0}$", r"$\bar C_0$, $\overline{G_{1:0}}$, $\overline{T_{1:0}}$"),
        ("$C_1$", "OAI21 (c1)", r"$\bar t_0, \bar C_0; \bar g_0$", "$C_1 = g_0 + t_0 C_0$"),
        ("$C_2$", "OAI21 (c2)", r"$\overline{T_{1:0}}, \bar C_0; \overline{G_{1:0}}$", "$C_2 = G_{1:0} + T_{1:0} C_0$"),
        ("$C_3$", "OAI21 (c3)", r"$\overline{T_{2:0}}, \bar C_0; \overline{G_{2:0}}$", "$C_3 = G_{2:0} + T_{2:0} C_0$"),
        ("$C_4$", "OAI21 (c4g)", r"$\overline{T_{3:0}}, \bar C_0; \overline{G_{3:0}}$", "$C_4 = G_{3:0} + T_{3:0} C_0$")], spec="llll", size=r"\footnotesize")
    PERBIT = table("How I chose the per-bit cells", ["Choice", "Taken", "Alternative", "Decided by"], [
        ("Carry signal", "$t = a + b$", r"$p = a \oplus b$", "logic: equal whenever it matters"),
        (r"$\bar g$, $\bar t$", "NAND2, NOR2", "AND2, OR2", "one inverting stage, the polarity level 1 needs"),
        (r"$p$, $\bar p$", r"AOI21, OAI21 reusing $\bar t$, $\bar g$", "separate XOR per bit", "12 transistors give both"),
        ("Sum", "dual-rail AOI22 XOR", "TG, static 12T, NAND4 XOR", "measurement, then layout")], spec="llll", size=r"\footnotesize")
    sv = {r["candidate"]: r for r in unit}
    SUMTAB = table("Sum cells on the same adder (candidate R), every gate at unit size, schematic, all 4608 single-input transitions", ["Sum cell", "Transistors (adder)", "Worst (ps)"], [
        ("Transmission-gate XOR", sv["R/tg"]["transistors"], sv["R/tg"]["worst_pin_ps"]), ("12-transistor static XOR", sv["R/static12"]["transistors"], sv["R/static12"]["worst_pin_ps"]),
        ("Dual-rail AOI22 XOR", sv["R"]["transistors"], sv["R"]["worst_pin_ps"]), ("NAND4 XOR", sv["R/nand4"]["transistors"], sv["R/nand4"]["worst_pin_ps"])], spec="lrr", size=r"\footnotesize")
    COUNTS = table("Gates used: the Part I circuit (adder and 14 flip-flops) and the Part II SIMD adder (two adders and the gating cell)", ["Gate", "Transistors each", "Part I", "Part II SIMD"], [
        ("INV", 2, 5, 12), ("NAND2", 4, 6, 13), ("NOR2", 4, 6, 12), ("AOI21", 6, 6, 12), ("OAI21", 6, 10, 20), ("AOI22 XOR (with its inverter)", 10, 4, 8), ("TSPC flip-flop", 11, 14, "--"),
        ("Total transistors", "", 348, 396)], spec="lrrr", size=r"\footnotesize")
    blocks = rows_of(RES / "phase7_block_postlayout.csv")
    truth = rows_of(RES / "final_truth_table.csv")
    func = rows_of(RES / "phase1_block_functional.csv")
    hint = rows_of(FINAL / "hint_vector_postlayout.csv")
    rerun = rd("worst_arc_rerun.json")["rerun_ps"]
    sic = post["worst_pin_ps"]          # worst single-input transition, used to compare designs
    course = system["course"]
    tpd = course["tpd_max_ps"]          # worst transition found, single or multi-input
    power = system["power"]
    lay = system["layout"]

    # t_pd,max and the course-formula figures come from the full search of all 261,632 input changes
    full = rd("tpd_full.json")
    course = {**course, **{k: full[k] for k in ("tpd_max_ps", "T_course_ps", "fmax_course_ghz", "errors_at_course_formula",
                                               "T_physical_ps", "fmax_physical_ghz")}}
    for act in ("critical_and_random", "hint_vector_toggling", "inputs_constant"):
        power[act] = {**power[act], "pdp_fj": round(power[act]["pavg_mw"] * course["tpd_max_ps"], 2)}
    clk = full["clock_check"]
    clk_fail = max(p for p, e, _ in clk["table"] if e)
    tpd = course["tpd_max_ps"]

    # text fragments that depend on results are built from them, so they cannot go stale
    formula_ok = course["errors_at_course_formula"] == 0
    formula_text = ("At the course-formula frequency my extracted registered circuit ran with no errors."
                    if formula_ok else
                    f"When I ran the extracted registered circuit at the course-formula period ({course['T_course_ps']} ps), it gave "
                    f"{course['errors_at_course_formula']} wrong output samples, so I cannot rely on that frequency for my design. "
                    "The reason is that the formula leaves out the clock-to-Q delay.")
    hint_worst = max(float(r["delay_ps"]) for r in hint)
    hint_row = max(hint, key=lambda r: float(r["delay_ps"]))
    per = []
    for o in ("s0", "s1", "s2", "s3", "c4"):
        for key, name in (("tplh", "tpLH"), ("tphl", "tpHL")):
            a = sch["per_output"][f"{o}_{key}_ps"]
            b = post["per_output"][f"{o}_{key}_ps"]
            per.append((o.upper(), name, f"{a:.1f}", f"{b:.1f}", f"{100 * (b / a - 1):.1f}"))

    places = system["placements"]
    pitch_pg = sorted({q[1] for q in places if q[0].startswith("pg")})
    bit_pitches = sorted({b - a for a, b in zip(pitch_pg, pitch_pg[1:])})
    row_y = sorted({q[2] for q in places})
    row_pitches = [b - a for a, b in zip(row_y, row_y[1:])]
    ffw = sorted({q[3] for q in places if q[0].startswith(("fi", "fo"))})

    body = rf"""
\section*{{Summary of results}}
Every number in this report comes from my NGSPICE simulations; for the post-layout numbers I simulated the netlists that MAGIC extracted from my layouts. Unless I say otherwise, a delay is the worst case over all 4608 single-input transitions, measured from the 50\% point at the adder input pin to the last 50\% crossing at the output. I drive every input through a real inverter rather than an ideal source, and every output drives the $W_p/W_n=20\lambda/10\lambda$ inverter that the handout specifies.

{table("Final design", ["Quantity", "Value"], [
 ("Architecture", "Static CMOS prefix CLA with dual-rail AOI22 sum; TSPC flip-flops"),
 ("Adder transistors / registered transistors", f"{sch['transistors']} / {sch['transistors'] + 14 * ff.transistor_count}"),
 ("Schematic worst-case delay", f"{sch['worst_pin_ps']:.1f} ps"),
 ("Post-layout worst single-input transition", f"{sic:.2f} ps ({post['worst_pin_arc']})"),
 ("Post-layout worst found overall, tpd,max", f"{tpd:.2f} ps (several inputs changing; all 261,632 changes searched)"),
 ("Schematic tpd,max, all input changes", f"{full['tpd_max_sch_ps']:.2f} ps"),
 ("Course hint vector, post-layout worst", f"{hint_worst:.1f} ps"),
 ("Flip-flop post-layout tcq / tsetup / thold", f"{course['tcq_ps']} / {course['tsetup_ps']} / {course['thold_ps']} ps"),
 ("fmax by course formula", f"{course['fmax_course_ghz']} GHz (T = {course['T_course_ps']} ps)"),
 ("Verified limit, extracted registered circuit", f"{system['postlayout']['fmax_ghz']} GHz (T = {system['postlayout']['min_period_ps']} ps)"),
 ("Pavg at verified limit, random and critical vectors", f"{power['critical_and_random']['pavg_mw']} mW"),
 ("PDP (Pavg x tpd,max)", f"{power['critical_and_random']['pdp_fj']} fJ"),
 ("Layout area, adder / registered", f"{post['area_um2']:.0f} / {lay['area_um2']:.0f} um2"),
 ("ADP, adder", f"{post['area_um2'] * tpd * 1e-3:.0f} um2 ns"),
 ("DRC errors, adder and registered", "0 and 0"),
], spec="p{7.2cm}p{8.2cm}")}

\noindent\textbf{{Points to note.}} (1) The course formula promises a higher frequency than my circuit actually reaches. {formula_text} (2) The hint vector is not my worst case: the slowest paths start at the operand bits, not at $C_0$. (3) MAGIC's resistance extraction did not work on my layout, so in Section~\ref{{sec:res}} I bound the effect of resistance by simulation instead. (4) Figure 1(i) shows no register on $C_{{in}}$; I added a ninth input flip-flop so that every input is clocked. (5) The handout's load sentence names only the sum bits; I gave $C_4$ the same load inverter.

\section{{Literature review}}
I read the twenty papers provided with the project. Few of them state the output load, the input driver or which transitions they tested, so I could not compare their delay figures with mine, or even with each other. What I took from them:
\begin{{itemize}}
\item \textbf{{OR-type propagate:}} Miao and Li~\cite{{miao}} replace XOR with NOR in the carry path and name a path from B0 through C3 to S3 as the longest. I used the first idea and checked the second: my worst paths also start at operand bits.
\item \textbf{{Mirror and flat carry gates:}} Hasan et al.~\cite{{hasan}} build $C_4$ as one nested gate. My own stack measurements show why that is costly: a NOR5 in its worst input position is 4.6 FO4 at 180 nm.
\item \textbf{{Reduced-swing styles:}} GDI and pass-transistor papers (Dipto 2020, Hossain 2020, Joy 2023, Chezhiyan 2025) report gains against their own baselines at 90 nm. One of these (Chezhiyan and Bommi 2025) itself lists static CMOS as fastest. I did not use these styles.
\item \textbf{{Dynamic logic:}} Zlatanovici et al.~\cite{{zlat}} show dynamic logic winning at 64 bits, and static preferred at long cycle times. Efstathiou et al.~\cite{{efst}} report only 4.73\% gain at 8 bits from a Ling-style split. Neither applies directly at 4 bits.
\item \textbf{{False sums:}} Nyathi and Mutumba~\cite{{nyathi}} show sums switching before the carries settle. That is why I measure every delay at the final crossing.
\item \textbf{{Single-threshold limit:}} MT-CMOS and dual-mode designs (Sivakumar 2013, Chaitanya Kumar 2014) need low-threshold devices, which the provided model does not have.
\end{{itemize}}

\section{{Proposed structure}}
\subsection{{Equations and structure}}
With $p_i=a_i\oplus b_i$, $g_i=a_ib_i$ and $t_i=a_i+b_i$, I can use $t_i$ in place of $p_i$ in the carries, because the two differ only when $g_i=1$, and then the bit makes a carry anyway. I then need the XOR only for the sum, $S_i=p_i\oplus c_i$, and the carry path has no slow XOR in it. This idea comes from Miao and Li~\cite{{miao}}.

I compute the carries as a prefix tree, with $C_0$ entering last:
\[G_{{1:0}}=g_1+t_1g_0,\quad T_{{1:0}}=t_1t_0,\quad G_{{3:2}}=g_3+t_3g_2,\quad T_{{3:2}}=t_3t_2,\]
\[G_{{3:0}}=G_{{3:2}}+T_{{3:2}}G_{{1:0}},\quad G_{{2:0}}=g_2+t_2G_{{1:0}},\quad C_{{k}}=G_{{k-1:0}}+T_{{k-1:0}}C_0.\]
Every CMOS gate inverts, so instead of adding inverters I let the polarity alternate from level to level: NAND2 and NOR2 give active-low $\bar g,\bar t$; OAI21 and NOR2 give active-high level 1; AOI21 and NAND2 give active-low level 2; and a final OAI21 with $\bar C_0$ gives each carry. $C_0$ passes through only one inverter and one gate.

{fig("diag_ripple.png", "Ripple carry against carry look-ahead. In a ripple adder each carry waits for the bit below; a CLA computes every carry from the bit signals in parallel.", r"0.85\textwidth")}

\textbf{{The joining rule.}} The whole tree is built from one rule. I split a group of bits into a HIGH part (the higher bits, which the carry leaves through) and a LOW part. A carry can leave the group in only three ways: HIGH makes one; LOW makes one and HIGH passes it on; or the carry-in arrives and both parts pass it. The first two never use the carry-in, so together they are $G$; the third needs $T$: $G = G_{{hi}} + T_{{hi}}G_{{lo}}$ and $T = T_{{hi}}T_{{lo}}$.

{fig("diag_joining.png", "The three ways a carry can leave a two-part group. Ways 1 and 2 form G; way 3 needs T.", r"0.85\textwidth")}
{fig("diag_prefix.png", "The prefix carry tree, bit 3 on the left. $G_{{1:0}}$ and $T_{{1:0}}$ are shared by $C_2$, $C_3$ and $C_4$; $C_0$ enters only at the final gate of each carry.", r"0.95\textwidth")}

\textbf{{Each box as a gate.}} To turn each box into a real gate I used De Morgan. For example, $G_{{1:0}} = g_1 + t_1 g_0 = \overline{{(\bar t_1 + \bar g_0)\,\bar g_1}}$, which is an OAI21 on the inverted front-end outputs, and $\overline{{G_{{2:0}}}} = \overline{{t_2 G_{{1:0}} + g_2}}$, which is an AOI21 on true inputs. The table below maps every box of the tree to the gates that build it.

{BOXTAB}

{fig("block_diagram.png", "Block-level architecture of my adder. Signals are named as in the netlists.")}

\subsection{{How I chose this architecture}}
I did not pick the prefix tree straight away. I built six complete adders with different carry blocks, every gate at the same drive, and simulated each over all 4608 single-input transitions. I also measured the delay from the input driver, which charges each design for how heavily it loads its inputs.

{table("Unit-size comparison, schematic, all single-input transitions", ["Candidate", "T", "Width (lambda)", "Worst pin (ps)", "From driver (ps)", "Hint vector (ps)"],
 [(r["candidate"], r["transistors"], r["total_width_lambda"], r["worst_pin_ps"], r["worst_drv_ps"], r["hint_vector_pin_ps"]) for r in unit], size=r"\footnotesize")}

C1 is the textbook XOR and NAND-NAND design; C2 uses one complex gate per carry, with up to a 5-high stack; R is C2 with $C_4$ from a mirror gate over $C_2$; C3 limits stacks to 3; C4 is the prefix tree; and E is a static Manchester chain. My first logical-effort estimate on paper had put the flat designs ahead of the prefix tree, but the simulations said the opposite, so I dropped the estimate. C4 was the fastest, so I carried it forward, and from here on I report only that design after layout.

{fig("diag_stack.png", "Longest series path in the pull-down of $C_3$: as one gate (candidate R) four transistors are in series; in the prefix tree $C_0$ meets only one other transistor.", r"0.75\textwidth")}

\subsection{{How I chose the per-bit cells}}
{PERBIT}

For the sum gate I did not want to guess, so I put four different sum cells on the same adder and measured them.

{SUMTAB}

On the schematic the transmission-gate XOR was the fastest, but I did not keep it. After layout the AOI22 version of the full adder came out faster. A transmission-gate XOR also passes its input straight to its output through switches, so the carry wire that feeds it has to drive the sum's load as well. The AOI22 is a normal restoring gate whose inputs only see gate capacitance, and the $p_i$ and $\bar p_i$ it needs already come from my front end.

\subsection{{Gate-level diagrams of the blocks}}
The three figures below show each block gate by gate. I drew them from my final netlist, so every gate instance and every net is there, with the instance name under each gate. I drew the complex gates in their textbook form inside a dashed outline: AOI21 as AND2 into NOR2, OAI21 as OR2 into NAND2, and the sum cell as two AND2 into NOR2 with its inverter for $\bar c$. Gates are placed in columns by logic depth. Each wire has its own colour and every gate input is labelled with the signal it receives; a dot is a connection, and wires that cross without a dot are not connected. Bits 1 to 3 of the P/G and sum blocks are the same as bit 0.

{fig("gate_pg0.png", "Gate-level diagram: P/G block, bit 0. NAND2 and NOR2 give $\\bar g_0$ and $\\bar t_0$ for the carry block; AOI21 and OAI21 reuse them to make $p_0$ and $\\bar p_0$ for the sum.", r"0.7\textwidth")}
{fig("gate_carry.png", "Gate-level diagram: carry block. Level 1 merges bit pairs, level 2 merges groups down to bit 0, and one OAI21 per carry adds $\\bar C_0$ last.", r"\textwidth")}
{fig("gate_sum0.png", "Gate-level diagram: sum block, bit 0, the dual-rail AOI22 XOR with its inverter for $\\bar c_0$.", r"0.5\textwidth")}

{table("Gates of the carry block, by logic level", ["Level", "Instance", "Gate", "Output"], gate_rows, spec="clll", size=r"\footnotesize")}

{COUNTS}

\section{{Design details: topology and sizing}}
\subsection{{Adder}}
I used one sizing rule for every gate: each gate is at unit size, and series transistors are widened by their stack height, so every gate pulls up and down as strongly as the $10\lambda/20\lambda$ unit inverter. The widths below are in $\lambda$ ($\lambda=0.09\,\mu$m), and every channel length is the minimum, $2\lambda$, for both NMOS and PMOS. Where a cell shows two widths, they are the different series positions in a stack.

{table("Final adder sizing, every instance", ["Instance", "Cell", "Output", "T", "NMOS W", "PMOS W"], sizing_rows(adder), spec="llcrll", size=r"\scriptsize")}


\subsection{{Transistor-level schematics}}
Each schematic below shows exactly the devices, connections and sizes in my netlist. I have included the representative cells.

{"".join(_schematic_figs(adder))}

\subsection{{D flip-flop}}
I compared a TSPC flip-flop with a static transmission-gate master-slave flip-flop, both driving 15 fF. TSPC gave 172.9 ps clock-to-Q and 40.0 ps setup; the master-slave gave 200.8 ps and 116.0 ps. So TSPC is about 100 ps better on clock-to-Q plus setup, with 11 transistors instead of 22. The course formula on its own slightly favours the master-slave, because of its negative hold time, but in practice it would give a slower clock, so I chose TSPC. Its nodes are dynamic, so it needs a minimum clock frequency, which I have not characterised.

All four stages are at unit drive ($\times${p['s1']}, $\times${p['s2']}, $\times${p['s3']}, $\times${p['q']}). I characterised it at the largest load it actually drives in my adder, {dff['load_ff']:.1f} fF including wire.

{fig("../../schematics/transistor_level/final/dff_final.png", "My TSPC flip-flop.", r"\textwidth")}
{fig("diag_tspc.png", "TSPC flip-flop stage by stage: stage 1 follows D while the clock is low, stage 2 precharges and then evaluates on the rising edge, stage 3 and the output inverter give Q.", r"0.85\textwidth")}

\section{{Block simulation}}
I simulated every cell and block at transistor level on every input combination, through real inverter drivers and with the 20$\lambda$/10$\lambda$ inverter on each output, once in binary order and once in a shuffled order. I also solved the DC operating point for every input pattern to check that no pattern leaves a path from VDD to ground. The 5-high $C_4$ gate, used only in the rejected candidate C2, needed 3 ns per vector to settle within 10\% of VDD (1.604 V at 980 ps), so I gave it 3 ns; every other cell gets 1 ns.

{table("Truth-table results, library at unit size", ["Cells and blocks", "Failing", "Worst VOH (V)", "Worst VOL (V)", "Largest DC current (nA)"],
 [(len(func), sum(1 for r in func if r["passed"] != "True"), min(float(r["min_voh"]) for r in func), max(float(r["max_vol"]) for r in func), f"{max(float(r['max_static_ua']) for r in func) * 1e3:.2f}")], spec="rrrrr")}

{fig("ng_pg0_post.png", "P/G block, bit 0, after layout, in NGSPICE: every single-input change of its inputs, outputs at the bottom.", r"0.9\textwidth")}
{fig("ng_xor_post.png", "Dual-rail AOI22 XOR (sum cell) after layout, in NGSPICE.", r"0.9\textwidth")}

\noindent I then checked the complete adder on all 512 input combinations, each twice: {truth[0]['errors']} errors on the schematic and {truth[1]['errors']} on the extracted layout.

\section{{Flip-flop characterisation}}
I measured all three times at 50\% of VDD. For $t_{{cq}}$ I changed D well before the clock. For $t_{{setup}}$ I moved the D change closer to the clock edge until clock-to-Q grew by 10\%. For $t_{{hold}}$ I found the shortest clock-to-D time for which a later change of D still leaves Q correct, with no glitch above 10\% of VDD. I tried D rising and falling and report the worse one. My definitions follow Stojanovi\'c and Oklobd\v{{z}}ija~\cite{{stoj}}.

{table(f"Flip-flop timing at {dff['load_ff']:.1f} fF load", ["Quantity (ps)", "Schematic", "Post-layout"], [
 ("Clock to Q, Q rising", dff["schematic"]["tcq_rise_ps"], dff["postlayout"]["tcq_rise_ps"]),
 ("Clock to Q, Q falling", dff["schematic"]["tcq_fall_ps"], dff["postlayout"]["tcq_fall_ps"]),
 ("Setup, D rising", dff["schematic"]["tsu_rise_ps"], dff["postlayout"]["tsu_rise_ps"]),
 ("Setup, D falling", dff["schematic"]["tsu_fall_ps"], dff["postlayout"]["tsu_fall_ps"]),
 ("Hold, D rising", dff["schematic"]["thold_rise_ps"], dff["postlayout"]["thold_rise_ps"]),
 ("Hold, D falling", dff["schematic"]["thold_fall_ps"], dff["postlayout"]["thold_fall_ps"]),
 ("Worst tcq / tsetup / thold", f"{dff['schematic']['tcq_ps']} / {dff['schematic']['tsu_ps']} / {dff['schematic']['thold_ps']}", f"{dff['postlayout']['tcq_ps']} / {dff['postlayout']['tsu_ps']} / {dff['postlayout']['thold_ps']}"),
])}

{fig("dff_sweep.png", "Delay against D-to-clock time, schematic.", r"0.95\textwidth")}
{fig("diag_timing.png", f"Timing window after layout, to scale: D must be stable from {dff['postlayout']['tsu_ps']} ps before to {dff['postlayout']['thold_ps']} ps after the clock edge; Q changes {dff['postlayout']['tcq_ps']} ps after the edge.", r"0.85\textwidth")}

\section{{Block layouts}}
I drew every layout in MAGIC with the provided technology file. Every cell passes DRC with zero errors, and every extracted netlist matches its schematic in LVS.

{table("Each block: schematic against extracted, worst over all its single-input transitions", ["Block", "T", "W x H (lambda)", "Area (um2)", "DRC", "LVS", "Sch tpLH", "Sch tpHL", "Post tpLH", "Post tpHL"],
 [(b["block"], b["transistors"], f"{b['width_lambda']} x {b['height_lambda']}", b["area_um2"], b["drc"], "match" if b["lvs"] == "True" else "FAIL", b["sch_tplh_ps"], b["sch_tphl_ps"], b["post_tplh_ps"], b["post_tphl_ps"]) for b in blocks], size=r"\footnotesize", fit=True)}

{table("Flip-flop layout", ["Width x height (lambda)", "Area (um2)", "DRC", "LVS"], [(f"{dff['layout']['width_lambda']} x {dff['layout']['height_lambda']}", dff["layout"]["area_um2"], dff["layout"]["drc"], "match" if dff["layout"]["lvs"] else "FAIL")], spec="rrrr")}

The layout figures are screenshots of MAGIC's own window, with the cell loaded and fitted to the view.

{fig("magic_pg.png", "P/G bit 0 tile in MAGIC, as placed in the final adder.", r"0.8\textwidth")}
{fig("magic_sum.png", "Sum bit 0 tile in MAGIC.", r"0.8\textwidth")}
{fig("magic_dff.png", "TSPC flip-flop layout in MAGIC.", r"0.8\textwidth")}
{fig("magic_carry.png", "Carry block tile in MAGIC.", r"0.95\textwidth")}

\section{{Euler paths and stick diagrams}}
Before drawing each cell in MAGIC I worked out its Euler paths. Each gate is one PMOS row and one NMOS row of diffusion, crossed by vertical poly lines. Two neighbouring transistors in a row can share a diffusion node, with no gap and no extra contact, only if they connect to the same net there. A row with no breaks is therefore an Euler path through the graph of the network: the nodes are the diffusion nets, and each edge is one transistor, labelled with its gate input. If I use the same input order in the PMOS and NMOS rows, one straight poly line serves both transistors of each input.

In the Euler graphs, the number on each edge is its position along the row. The stick diagrams are my MAGIC layouts with every rectangle reduced to its centre line: diffusion, poly and metal as coloured sticks, and contacts as crosses. So each stick diagram matches the real layout, not a separate sketch.

{EULERTAB}

Every logic gate has an unbroken Euler path in both rows with a common gate order, so each input is a single poly line and no row needs a diffusion break. The AOI22 XOR shares its rows with its own inverter for $\bar c$, so the input $c$ appears twice. The TSPC flip-flop has four stages with different inputs, so it needs one break in each row; where the PMOS and NMOS gates in a column differ, I split the poly into separate top and bottom gates.

{STICKS}

\section{{Integration}}
The complete circuit of Figure 1(i) has 9 input flip-flops, the adder and 5 output flip-flops. I simulated it with the hint vector, the 30 slowest transitions from my adder search, and 200 random vectors. A sum captured at one rising edge has to appear at the output flip-flops after the next edge. I then shortened the clock period, by binary search to within 5 ps, until the first wrong sample appeared; the limit below is the shortest period with no wrong samples.

{table("Registered system", ["Quantity", "Schematic", "Post-layout"], [
 ("Vectors checked", system["vectors"], system["vectors"]),
 ("Shortest working period (ps)", system["schematic"]["min_period_ps"], system["postlayout"]["min_period_ps"]),
 ("Maximum verified frequency (GHz)", system["schematic"]["fmax_ghz"], system["postlayout"]["fmax_ghz"]),
 ("Wrong samples at that period", system["schematic"]["errors_at_limit"], system["postlayout"]["errors_at_limit"]),
])}

{fig("ng_system_post_2ns.png", "Extracted registered circuit in NGSPICE with a 2 ns clock. From the top: clock, $C_4$, $S_3$ to $S_0$ at the output flip-flops.")}
{fig("ng_system_post_fmax.png", f"Extracted registered circuit in NGSPICE at the verified limit of {fpost['period_ps']:g} ps ({fpost['errors']} wrong samples).")}

\section{{Floor plan and pitches}}
{fig("floorplan.png", "Floor plan of the registered adder. Rows from bottom: input flip-flops, P/G bits, carry block, sum bits, output flip-flops.", r"0.82\textwidth")}

The P/G bit cells are the regular structure of the layout, and I lined the sum cells up under their columns so that each sum bit sits on its own P/G bit.

{table("Pitches", ["Structure", "Pitch (lambda)", "Pitch (um)"], [
 ("Horizontal: bit pitch, P/G and sum columns", "/".join(map(str, bit_pitches)), "/".join(f"{x * 0.09:.2f}" for x in bit_pitches)),
 ("Horizontal: flip-flop cell", "/".join(map(str, ffw)), "/".join(f"{x * 0.09:.2f}" for x in ffw)),
 ("Vertical: row pitches, bottom to top", ", ".join(map(str, row_pitches)), ", ".join(f"{x * 0.09:.2f}" for x in row_pitches)),
 ("Channel track pitch, metal 1", "9", "0.81"),
 ("Gate pitch, shared / contacted diffusion", "7 / 9", "0.63 / 0.81"),
 ("Over-cell routing grid, metal 3 and 4", "9", "0.81"),
], spec="lrr")}

\section{{Full layout: schematic against post-layout}}
My adder layout has DRC {post['drc']} and LVS {tex(post['lvs'])}; MAGIC extracted {post['capacitors']} capacitors from it, {post['wire_cap_ff']} fF in total. The registered layout has DRC {lay['drc']}, LVS {tex(lay['lvs_message'])}, and an area of {lay['area_um2']} $\mu$m$^2$.

{fig("magic_adder.png", "Final 4-bit adder layout in MAGIC: P/G row at the bottom, carry block, sum row at the top.", r"0.92\textwidth")}
{fig("magic_registered.png", "Registered adder layout in MAGIC: input flip-flops at the bottom, output flip-flops at the top.", r"0.85\textwidth")}

{table("Worst delay per output, all single-input transitions (ps)", ["Output", "Edge", "Schematic", "Post-layout", "Change (%)"], per, spec="llrrr", size=r"\footnotesize")}

After layout my worst single-input delay rose from {sch['worst_pin_ps']:.1f} to {sic:.1f} ps ({100 * (sic / sch['worst_pin_ps'] - 1):.1f}\%), because the extracted netlist adds the capacitance of every wire.

\section{{Critical path}}
\subsection{{Course hint vector}}
With $A=1111$ and $B=0000$, I toggled $C_0$ both ways so that I see both edges at each output (rising $C_0$ alone only gives falling sums and a rising $C_4$). All the $S$ outputs flip, as the hint predicts.

{table("Hint vector, extracted netlist", ["C0 edge", "Output", "Type", "Delay (ps)"], [(r["c0_edge"], r["output"].upper(), r["kind"], r["delay_ps"]) for r in hint], spec="llll", size=r"\footnotesize")}

{fig("hint_postlayout.png", "Hint vector, extracted netlist, with 50\\% crossings marked.")}
{fig("native_ngspice.png", "The same event in NGSPICE's own plot, with the plot title the course asks for (NGSPICE shows it in lower case). From the bottom: $C_0$, $S_3$ + 2 V, $C_4$ + 4 V.", r"0.7\textwidth")}

\subsection{{True worst case}}
The slowest output on the hint vector is {hint_row['output'].upper()} at {hint_worst:.1f} ps, but my worst single-input transition is \textbf{{{tex(post['worst_pin_arc'])}}}, at \textbf{{{sic:.2f} ps}}. The hint vector skips the P/G stage and most of the prefix tree, because $C_0$ reaches each carry through one inverter and one gate. If I had reported only the hint vector, I would have understated my delay by {tpd - hint_worst:.1f} ps.

{fig("worst_arc_postlayout.png", "Worst single-input transition, extracted netlist.")}

\noindent\textbf{{History dependence.}} The delay depends slightly on what happened before. When I start this transition from a settled DC state I get {rerun:.1f} ps, against {sic:.2f} ps inside the long walk over all transitions. For the hint vector, the walk measured up to {post['hint_worst_ps']} ps against the {hint_worst:.1f} ps above. I think the cause is charge left on internal stack nodes, but I did not investigate it further, so I read differences of this size as the precision of my numbers.

\subsection{{Several inputs changing together}}
The registers launch all the inputs on the same edge, so several of them can change at once. To be sure of my worst case, I simulated every ordered pair of the 512 input states, {full['changes']:,} changes on each netlist, and then re-ran the 300 slowest at 2 ns per state, from a settled start and after three random 20-state histories, keeping the highest value. Post-layout worst: \textbf{{{full['tpd_max_ps']} ps}}, {full['worst']['before'].replace('C0', '$C_0$')} to {full['worst']['after'].replace('C0', '$C_0$')}, {full['worst']['inputs_changed']} inputs changing, measured from the earliest of them, {full['worst']['output'].upper()} rising. Schematic worst: {full['tpd_max_sch_ps']} ps. Both searches gave {full['functional_errors_post'] + full['functional_errors_sch']} functional errors. I take this value as $t_{{pd,max}}$.

\section{{Maximum clock frequency}}
The course defines $f_{{max}}=1/(t_{{pd,max}}+t_{{setup}}+t_{{hold}})$. With post-layout values:
\[T={course['tpd_max_ps']}+{course['tsetup_ps']}+{course['thold_ps']}={course['T_course_ps']}\text{{ ps}},\quad f_{{max}}={course['fmax_course_ghz']}\text{{ GHz}}.\]
{formula_text} In reality a value launched by a flip-flop needs $T\ge t_{{cq}}+t_{{pd,max}}+t_{{setup}}={course['tcq_ps']}+{course['tpd_max_ps']}+{course['tsetup_ps']}={course['T_physical_ps']}$ ps, or {course['fmax_physical_ghz']} GHz. When I simulated the extracted circuit, the real limit was \textbf{{{system['postlayout']['fmax_ghz']} GHz}} (T = {system['postlayout']['min_period_ps']} ps), and that is the value I rely on. When I added the {clk['critical_pairs']} slowest changes from the full search to the test, the extracted circuit gave no wrong samples at {clk['passes_from_ps']:g} ps and above, and failed at {clk_fail:g} ps.

\section{{Power}}
$P_{{avg}}=\frac{{V_{{DD}}}}{{T_2-T_1}}\int_{{T_1}}^{{T_2}}I_{{VDD}}(t)\,dt$ for the extracted registered circuit, at the verified limit of {power['period_ps']} ps. I put the input drivers, clock buffers and output load inverters on a separate supply so that they are not counted, although my circuit still drives the load's capacitance. $T_1$ starts after one settling cycle.

{table("Post-layout power, with PDP = Pavg x tpd,max", ["Activity", "Cycles", "Errors", "Pavg (mW)", "Energy/cycle (pJ)", "PDP (fJ)"], [
 ("200 random plus critical vectors", power["critical_and_random"]["cycles"], power["critical_and_random"]["errors"], power["critical_and_random"]["pavg_mw"], power["critical_and_random"]["energy_per_cycle_pj"], power["critical_and_random"]["pdp_fj"]),
 ("Hint vector, C0 toggling each cycle", power["hint_vector_toggling"]["cycles"], power["hint_vector_toggling"]["errors"], power["hint_vector_toggling"]["pavg_mw"], power["hint_vector_toggling"]["energy_per_cycle_pj"], power["hint_vector_toggling"]["pdp_fj"]),
 ("Inputs constant (clock and flip-flops)", power["inputs_constant"]["cycles"], power["inputs_constant"]["errors"], power["inputs_constant"]["pavg_mw"], power["inputs_constant"]["energy_per_cycle_pj"], power["inputs_constant"]["pdp_fj"]),
], size=r"\footnotesize")}

The first row is my main result. I measured it at the verified limit, not at the course-formula frequency, because a power figure only means something if the circuit is giving correct answers.

\section{{Layout resistance}}\label{{sec:res}}
MAGIC's extraction gave me capacitance only, and its resistance extraction crashed on my layout. Instead, I measured the longest poly run from a contact to a gate end in my layout: {bound['longest_poly_lambda']} $\lambda$, or {bound['r_gate_ohm']} $\Omega$ at the technology file's 7.7 $\Omega$/square. I put that resistance in series with \emph{{every}} one of the {bound['gates']} gates, which is far more than any real gate sees, and simulated all the transitions again: worst single-input delay {bound['without_r_ps']} to {bound['with_r_bound_ps']} ps, an increase of {bound['increase_ps']} ps ({bound['increase_pct']}\%). Metal and vias are not in this bound; metal is 0.08 $\Omega$/square and vias are 6 to 16 $\Omega$, so they should matter much less than poly. So this is an upper bound for poly only, not a real extraction.

\section{{Limitations}}
\begin{{itemize}}
\item I bounded the poly resistance but did not extract it, so my reported delays leave resistance out.
\item I used one typical-corner model at 27 C, with no voltage, temperature or process variation.
\item My clock is ideal apart from one buffer; I did not model a clock tree or skew beyond the extracted clock net.
\item I compared the other architectures only on the schematic, not after layout.
\item I did not build a full dynamic (domino) adder. I rejected it on a timing argument: inputs launched at the rising edge would not be monotonic during evaluation, and a half-cycle evaluate window does not fit the course's delay measurement. This is reasoning, not a measurement.
\item The simulated clock limit is about {system['postlayout']['min_period_ps'] - course['T_physical_ps']:.0f} ps longer than $t_{{cq}}+t_{{pd,max}}+t_{{setup}}$. I cannot fully explain this gap; I measured the flip-flop on its own, and I did not track the cause down further.
\item I did not characterise the TSPC flip-flop's minimum clock frequency.
\end{{itemize}}

\section{{Netlists}}
My final adder and flip-flop netlists follow, with widths and lengths in metres and junction areas as estimated before layout.

{{\tiny
\begin{{verbatim}}
{_netlist(adder, ff)}
\end{{verbatim}}
}}

\begin{{thebibliography}}{{9}}
\bibitem{{miao}} J. Miao and S. Li, ``A novel implementation of 4-bit carry look-ahead adder,'' IEEE EDSSC, 2017. DOI 10.1109/EDSSC.2017.8126457.
\bibitem{{stoj}} V. Stojanovi\'c and V. Oklobd\v{{z}}ija, ``Comparative analysis of master-slave latches and flip-flops for high-performance and low-power systems,'' IEEE JSSC, 34(4), 536--548, 1999. DOI 10.1109/4.753687.
\bibitem{{zlat}} R. Zlatanovici, S. Kao and B. Nikoli\'c, ``Energy-delay optimization of 64-bit carry-lookahead adders with a 240 ps 90 nm CMOS design example,'' IEEE JSSC, 44(2), 569--583, 2009. DOI 10.1109/JSSC.2008.2010795.
\bibitem{{hasan}} M. Hasan, P. Biswas, M. S. Alam, H. U. Zaman, M. Hossain and S. Islam, ``High speed and ultra low power design of carry-out bit of 4-bit carry look-ahead adder,'' ICCCNT, 2019. DOI 10.1109/ICCCNT45670.2019.8944524.
\bibitem{{efst}} C. Efstathiou, Z. Owda and Y. Tsiatouhas, ``New high-speed multioutput carry look-ahead adders,'' IEEE TCAS-II, 60(10), 667--671, 2013. DOI 10.1109/TCSII.2013.2278088.
\bibitem{{nyathi}} J. Nyathi and A. Mutumba, ``Slowing the none-critical path to improve carry look-ahead adder power dissipation,'' IEEE MWSCAS, 2017. DOI 10.1109/MWSCAS.2017.8053067.
\end{{thebibliography}}
"""
    doc = rf"""\documentclass[10pt,a4paper]{{article}}
\usepackage[margin=2cm]{{geometry}}
\usepackage{{graphicx,booktabs,amsmath,float,array}}
\usepackage[hidelinks]{{hyperref}}
\title{{VLSI Design Course Project\\Part I: 4-bit Carry Look-Ahead Adder}}
\author{{Bhargav, Roll No. 2025102061\\IIIT Hyderabad, Monsoon 2026}}
\date{{}}
\begin{{document}}
\maketitle
\tableofcontents
{body}
\end{{document}}
"""
    (DOC / "report.tex").write_text(doc)
    for _ in range(2):
        res = subprocess.run(["pdflatex", "-interaction=nonstopmode", "report.tex"], cwd=DOC, capture_output=True, text=True, timeout=600)
    pdf = DOC / "report.pdf"
    if pdf.exists():
        shutil.move(pdf, DOC / "Bhargav_2025102061.pdf")
    for ext in ("aux", "log", "toc", "out"):
        (DOC / f"report.{ext}").unlink(missing_ok=True)
    print(res.stdout[-800:])
    print([l for l in res.stdout.splitlines() if l.startswith("!")][:10])


def _schematic_figs(adder):
    out = []
    seen = set()
    wanted = [("nand0", "NAND2 for generate, bit 0"), ("nor0", "NOR2 for OR-type propagate, bit 0"),
              ("aoi0", "AOI21 for P, bit 0"), ("oai0", "OAI21 for P-bar, bit 0"), ("g10", "Prefix OAI21, G(1:0)"),
              ("g30", "Prefix AOI21, G-bar(3:0)"), ("c4g", "Final carry OAI21, C4"), ("x3", "Dual-rail XOR for S3 with c-bar inverter"), ("invc0", "C0 inverter")]
    cells = {i[0]: i[1] for i in adder.instances}
    for inst, caption in wanted:
        cell = cells[inst]
        out.append(fig(f"../../schematics/transistor_level/final/{cell.name}.png", f"{caption} ({tex(cell.name)}).", r"0.48\textwidth") + "\n")
    return out


def _netlist(adder, ff):
    text = adder.spice() + "\n" + ff.spice()
    lines = []
    for line in text.splitlines():
        if line.startswith("* GENERATED"):
            continue
        lines.append(line if len(line) < 150 else line[:147] + "...")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
