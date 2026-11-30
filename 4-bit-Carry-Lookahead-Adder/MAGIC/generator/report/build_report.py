#!/usr/bin/env python3
"""Project report for Parts I and II, answering the brief question by question. Every number is read from a result
file at build time. Writes draft6/Project_Report.pdf.

Run after: cells/run_measure.sh (Part I), the Part II run_measure.sh and run_reg.sh, figures.py sims, and the
make_figures plots (hint vector, worst arc, flip-flop sweep, timing window).
"""
import csv
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEN = HERE.parent                       # Part I generator
P1 = GEN.parents[1]                      # draft6/4-bit-Carry-Lookahead-Adder
DRAFT = P1.parent
P2G = DRAFT / "8-bit-SIMD-Reconfigurable-Adder" / "MAGIC" / "generator"
sys.path.insert(0, str(GEN / "cells"))

from dff import final_dff   # noqa: E402
from final_flow import build, final_design   # noqa: E402
from library import aoi21, inv, nand, nor, oai21, xor_tg6   # noqa: E402

FIN = GEN / "results" / "final"
DOCF = GEN / "documentation" / "figures"
SCH = GEN / "schematics" / "transistor_level" / "final"
RFIG = HERE / "figures"
SHOT1 = P1 / "MAGIC" / "screenshots"
SHOT2 = P2G.parent / "screenshots"
P2R = P2G / "results"
P2F = P2G / "documentation" / "figures"
FIG = HERE / "tex_figures"
L = 0.09


def j(p):
    return json.loads(Path(p).read_text())


def rows(p):
    return list(csv.DictReader(open(p)))


def tex(s):
    s = str(s)
    if "$" in s:
        return s
    return s.replace("\\", r"\textbackslash{}").replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("#", r"\#")


def _copy(path):
    src = Path(path)
    if not src.exists():
        raise FileNotFoundError(path)
    name = f"{src.parent.name}_{src.name}".replace(" ", "_")
    shutil.copy(src, FIG / name)
    if src.suffix.lower() == ".png":            # trim plain white margins so the drawing fills its box
        from PIL import Image, ImageChops
        im = Image.open(FIG / name).convert("RGB")
        box = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).convert("L").point(lambda v: 255 if v > 12 else 0).getbbox()
        if box and (box[2] - box[0]) * (box[3] - box[1]) < 0.9 * im.size[0] * im.size[1]:
            pad = 12
            im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.size[0]), min(box[3] + pad, im.size[1]))).save(FIG / name)
    return name


def table(caption, head, body, spec=None, star=False, size=r"\footnotesize"):
    spec = spec or "l" + "c" * (len(head) - 1)
    env = "table"
    out = [rf"\begin{{{env}}}[tbp]\centering{size}", rf"\caption{{{caption}}}", r"\setlength{\tabcolsep}{4pt}",
           r"\begin{adjustbox}{max width=\linewidth}", rf"\begin{{tabular}}{{{spec}}}", r"\toprule", " & ".join(tex(h) for h in head) + r" \\", r"\midrule"]
    out += [" & ".join(tex(c) for c in r) + r" \\" for r in body]
    out += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", rf"\end{{{env}}}"]
    return "\n".join(out)


def fig(path, caption, star=False, width=None, height=r"0.36\textheight"):
    """one figure: a column wide, or across both columns when star"""
    name = _copy(path)
    env = "figure*" if star else "figure"
    width = width or (r"0.8\textwidth" if star else r"\linewidth")
    width = width.replace(r"\linewidth", r"\textwidth") if star else width.replace(r"\textwidth", r"\linewidth")
    return (rf"\begin{{{env}}}[tbp]\centering\includegraphics[width={width},height={height},keepaspectratio]"
            rf"{{tex_figures/{name}}}\caption{{{caption}}}\end{{{env}}}")


def listing(title, text, width=59):
    """a short netlist, verbatim: diffusion area / perimeter parameters dropped, long lines continued with '+'"""
    lines = []
    for line in text.splitlines():
        line = re.sub(r" A[SD]=\S+| P[SD]=\S+", "", line)
        while len(line) > width:
            cut = line.rfind(" ", 0, width)
            lines.append(line[:cut])
            line = "+ " + line[cut + 1:]
        lines.append(line)
    text = "\n".join(lines)
    return (r"\par\medskip\noindent\begin{minipage}{\linewidth}" + rf"\textit{{{title}}}" + "\n\\begin{scriptsize}\n\\begin{verbatim}\n"
            + text.rstrip() + "\n\\end{verbatim}\n\\end{scriptsize}\n\\end{minipage}\\par\\medskip")


def spice_lines(path, start, stop=None):
    """the lines of a netlist from the line starting with `start` up to the matching .ends (or `stop`)"""
    out, on = [], False
    for line in Path(path).read_text().splitlines():
        on = on or line.startswith(start)
        if on:
            out.append(line)
            if line.startswith(stop or ".ends"):
                break
    return "\n".join(out)


def grid(items, caption, cols=2, star=True, height=r"0.2\textheight"):
    w = 0.98 / cols - 0.01
    parts = []
    for k, (path, sub) in enumerate(items):
        name = _copy(path)
        parts.append(rf"\begin{{minipage}}[t]{{{w:.3f}\linewidth}}\centering\includegraphics[width=\linewidth,height={height},keepaspectratio]"
                     rf"{{tex_figures/{name}}}\\[1pt]{{\scriptsize ({chr(97 + k)}) {sub}}}\end{{minipage}}")
        parts.append(r"\par\medskip" if (k + 1) % cols == 0 or k == len(items) - 1 else r"\hfill")
    env = "figure*" if star else "figure"
    return rf"\begin{{{env}}}[tbp]\centering" + "\n".join(parts) + rf"\caption{{{caption}}}\end{{{env}}}"


def widths(cell):
    n = sorted({d.w_lam for d in cell.devices if d.kind == "n"})
    p = sorted({d.w_lam for d in cell.devices if d.kind == "p"})
    return "/".join(f"{x:g}" for x in n), "/".join(f"{x:g}" for x in p)


def main():
    if FIG.exists():
        shutil.rmtree(FIG)
    FIG.mkdir()
    label, sizes, flips, tag = final_design()
    adder = build(label, sizes, flips, "adder4")
    ff = final_dff()
    post, sch = j(FIN / f"{tag}_post.json"), j(FIN / "final_schematic.json")
    system, dff = j(FIN / "system.json"), j(FIN / "dff.json")
    sch_power, full = j(FIN / "schematic_power.json"), j(FIN / "tpd_full.json")
    sweep = {v: j(FIN / "full_multi_sweep" / v / "summary.json") for v in ("sch", "post")}
    hint = rows(FIN / "hint_vector_postlayout.csv")
    truth = rows(GEN / "results" / "final_truth_table.csv")
    gd = j(HERE / "gate_delays.json")
    lay1 = j(GEN / "magic" / "layout6_summary.json")
    lay2 = j(P2G / "magic" / "layout6_p2_summary.json")
    course, power = dict(system["course"]), system["power"]
    course.update({k: full[k] for k in ("tpd_max_ps", "T_course_ps", "fmax_course_ghz", "errors_at_course_formula", "T_physical_ps")})
    for act in ("critical_and_random", "hint_vector_toggling", "inputs_constant"):
        power[act] = {**power[act], "pdp_fj": round(power[act]["pavg_mw"] * course["tpd_max_ps"], 2)}
    S, Q = dff["schematic"], dff["postlayout"]
    tpd, sic = course["tpd_max_ps"], post["worst_pin_ps"]
    clk = full["clock_check"]
    fails = [p for p, e, _ in clk["table"] if e]
    top1 = lay1["cla4_reg"]
    cnt = Counter(c.name.split("_x")[0].split("_f")[0] for _, c, _ in adder.instances)
    n_t = adder.transistor_count + 14 * ff.transistor_count

    B = []
    add = B.append

    # ------------------------------------------------------------------ introduction
    add(r"""\section{Introduction}
This report answers the course project's questions in order: Part I, a registered 4-bit carry look-ahead adder (CLA), and Part II, an 8-bit adder built from two of them that can be switched into two 4-bit adders. Everything is in TSMC 180\,nm with the given BSIM3 model, $V_{DD} = 1.8$\,V, $L_n = L_p = 2\lambda$, $\lambda = 0.09\,\mu$m. Layouts are drawn in MAGIC with \texttt{SCN6M\_DEEP.09.tech27} and simulated in NGSPICE. Every output drives the brief's $W_p/W_n = 20\lambda/10\lambda$ inverter, and every plot title follows \texttt{Name-Roll-question-part}.""")
    add(r"""\subsection*{Assumptions}
\begin{itemize}
\item \textbf{Clock.} The clock comes from outside through a strong buffer on the test bench and reaches each row of flip-flops with a clean edge. In the registered layouts each row has its own clock pin, and the clock wiring's capacitance is left out of the post-layout netlists, so no clock-network delay is modelled.
\item \textbf{Supplies.} The input drivers, the clock buffer and the load inverters run on a separate supply, so the reported power is the circuit's own.
\item \textbf{Inputs and loads.} Each input is driven through two inverters ($20\lambda/10\lambda$, then $40\lambda/20\lambda$) for realistic edges. Every output, the carries $C_4$, $C_8$ and c4lo included, drives the $20\lambda/10\lambda$ inverter; with output flip-flops the inverter sits on each flip-flop output.
\item \textbf{Extraction.} Post-layout netlists include every wire and junction capacitance, but not wire resistance.
\item \textbf{Registers.} A ninth input flip-flop is added on $c_0$ so that every input shares the clock. SIMD\_MODE is held constant during a run.
\item \textbf{Automation.} The worst-case searches, clock searches and power runs were done by an automated simulation script (Python driving NGSPICE), which writes every input sequence, runs NGSPICE and measures each waveform.
\end{itemize}""")

    # ------------------------------------------------------------------ Part I
    add(r"\section{Part I: 4-bit Carry Look-Ahead Adder}")
    add(r"""\subsection{Q1. Proposed structure}
The adder follows Fig.~1(ii) of the brief: a P/G block, a carry block and a sum block, between input and output flip-flops on one clock (Fig.~\ref{fig:block}).
\begin{itemize}
\item \textbf{OR-type transmit.} The carries use $t_i = a_i + b_i$ instead of $p_i = a_i \oplus b_i$. The two differ only when $a_i = b_i = 1$, where $g_i = 1$ already sets the carry~\cite{miao}. So $c_{i+1} = g_i + t_i c_i$, and the slower XOR is kept only for the sum.
\item \textbf{Prefix carry tree.} Bits are merged two at a time, $G_{1:0} = g_1 + t_1 g_0$, $T_{1:0} = t_1 t_0$, then groups down to bit 0, and $c_0$ enters last: $c_k = G_{k-1:0} + T_{k-1:0}\,c_0$ (Fig.~\ref{fig:prefix}). No gate has more than two transistors in series, and $c_0$ passes through one inverter and one gate.
\item \textbf{Sum.} A six-transistor transmission-gate XOR (TG6): the carry switches two transmission gates that pass $\overline{p_i}$ or $p_i$ to $s_i$.
\item \textbf{Flip-flop.} A true single-phase clock (TSPC) flip-flop~\cite{yuan}: one clock, no inverted clock, 11 transistors.
\end{itemize}""")
    add(fig(DOCF / "block_diagram.png", "Block diagram of the 4-bit CLA.", star=True, width=r"0.9\textwidth").replace(r"\caption{", r"\caption{\label{fig:block}"))
    add(fig(DOCF / "diag_prefix.png", "The prefix carry tree. $G_{1:0}$ and $T_{1:0}$ are shared by $c_2$, $c_3$, $c_4$; $c_0$ enters only at the last gate of each carry.", star=True, width=r"0.85\textwidth").replace(r"\caption{", r"\caption{\label{fig:prefix}"))

    ffw = {(r["p1d"], r["p1c"]): r["reg_min_period_ps"] for r in (j(x) for x in sorted((GEN / "results" / "ffw_compare").glob("ffw_*.json")))}
    unit = [("Inverter", inv(1.0)), ("NAND2", nand(2, 1.0)), ("NOR2", nor(2, 1.0)), ("AOI21", aoi21(1.0)),
            ("OAI21", oai21(1.0)), ("TG6 XOR", xor_tg6(1.0)), ("TSPC flip-flop", ff)]
    add(rf"""\subsection{{Q2. Design details: topology and sizing}}
\textbf{{Sizing rule.}} The reference inverter is $W_n = 10\lambda$, $W_p = 20\lambda$. Every gate is unit size: series transistors are widened by their stack height, so each gate's worst pull-up and pull-down match the inverter. Each transmission gate is a $10\lambda$ NMOS beside a $20\lambda$ PMOS (Table~\ref{{tab:cells}}).

\textbf{{P/G block}}, per bit: NAND2 gives $\overline{{g_i}}$, NOR2 gives $\overline{{t_i}}$, and AOI21 and OAI21 reuse them to give $p_i$ and $\overline{{p_i}}$, both rails the TG6 sum needs.

\textbf{{Carry block}}: OAI21 and NOR2 for the bit pairs, AOI21 and NAND2 for the groups, inverters where the polarity must flip, and one OAI21 per carry with $\overline{{c_0}}$. In four carry gates the series stacks are reordered so the latest-arriving input sits next to the output.

\textbf{{Sum block}}: four TG6 cells.

\textbf{{D flip-flop}}: TSPC with its stage-1 PMOS stack ordered clock transistor at VDD and D transistor next to the internal node, and re-sized widths (Fig.~\ref{{fig:tspc}}): a narrow $6\lambda$ stage-2 precharge PMOS, which loads the precharged node and the clock less, stronger stage-2 and stage-3 pull-downs, and a larger output inverter ($W_p = 30\lambda$, $W_n = 33\lambda$) to drive the adder inputs. The stage-1 PMOS are $30\lambda$ rather than $40\lambda$, which keeps the D input small for the sum cells that drive it; in a pre-layout comparison of 20 to $40\lambda$, $30\lambda$ gave the shortest working clock among the widths that kept the hold time short (a $20\lambda$ D transistor was faster but its hold time grew to 300\,ps).

The adder has {adder.transistor_count} transistors ({cnt['nand2']} NAND2, {cnt['nor2']} NOR2, {cnt['aoi21']} AOI21, {cnt['oai21']} OAI21, {cnt['inv']} inverters, {cnt['xor_tg6']} TG6); with 14 flip-flops the circuit has {n_t}.""")
    add(table("Unit cells (widths in $\\lambda$, $L = 2\\lambda$; several values are different stack positions)", ["Cell", "T", "NMOS W", "PMOS W"],
              [(n, c.transistor_count, *widths(c)) for n, c in unit]).replace(r"\caption{", r"\caption{\label{tab:cells}"))
    add(grid([(DOCF / "gate_pg0.png", "P/G logic of one bit"), (DOCF / "gate_sum0.png", "TG6 sum cell")],
             "Gate-level diagrams of the P/G and sum logic (bits 1 to 3 are the same).", cols=2))
    add(fig(DOCF / "gate_carry.png", "Gate-level diagram of the carry block.", star=True, width=r"0.95\textwidth"))
    add(grid([(SCH / "nand2_x1.png", "NAND2"), (SCH / "aoi21_x1.png", "AOI21"), (SCH / "oai21_x1.png", "OAI21")],
             "Transistor schematics of the main cells, with every width.", cols=3, height=r"0.3\textheight"))
    add(fig(SCH / "xor_tg6_x1.png", "Transistor schematic of the TG6 XOR sum cell.", width=r"0.95\linewidth"))
    add(fig(DOCF / "diag_tspc.png", "TSPC flip-flop stage by stage, with every width.", star=True, width=r"0.9\textwidth").replace(r"\caption{", r"\caption{\label{fig:tspc}"))
    add(listing("Flip-flop netlist (W and L in metres):", spice_lines(GEN / "magic" / "cla4_reg_schematic.sp", f".subckt {ff.name}")))

    gates = list(gd.items())
    add(rf"""\subsection{{Q3. Simulating each block}}
Each gate is driven through two inverters and loads the $20\lambda/10\lambda$ inverter. Its inputs walk through every single-input change from every state, and delay is taken from the input's 50\% point to the output's \emph{{last}} 50\% crossing, so a glitch cannot make a delay look short. Every gate gave the right output for every input (Table~\ref{{tab:gates}}). The whole adder gave the right sum for all 512 input combinations, twice ({int(truth[0]['vectors'])} vectors, {truth[0]['errors']} errors), and the flip-flop takes D on each rising edge only (Fig.~\ref{{fig:pre}}).""")
    add(grid([(RFIG / f"gate_{r['cell']}_schematic.png", tex(n)) for n, r in gates[:6]] + [(RFIG / "dff_schematic.png", "TSPC: clk, D, Q")],
             "Pre-layout NGSPICE plots: inputs at the top, the output at the bottom.", cols=4).replace(r"\caption{", r"\caption{\label{fig:pre}"))

    add(rf"""\subsection{{Q4. Flip-flop setup, hold and clock-to-Q}}
The flip-flop is measured at the load it really drives, {dff['load_ff']:.2f}\,fF (the busiest adder input, including its wire), for both data values~\cite{{stoj}}:
\begin{{itemize}}
\item \textbf{{Clock-to-Q}}: rising clock (50\%) to Q (50\%), with D set up long before.
\item \textbf{{Setup}}: the latest D can change before the edge while clock-to-Q stays within 10\% of its relaxed value.
\item \textbf{{Hold}}: the earliest D can change after the edge without disturbing Q (no glitch above 10\% of $V_{{DD}}$).
\end{{itemize}}
A negative value means D may change that long after (setup) or before (hold) the edge.""")
    add(table(f"TSPC timing, pre-layout ($C_L$ = {dff['load_ff']:.2f} fF)", ["", "D = 1 (ps)", "D = 0 (ps)", "Worst (ps)"],
              [("$t_{cq}$", S["tcq_rise_ps"], S["tcq_fall_ps"], S["tcq_ps"]), ("$t_{su}$", S["tsu_rise_ps"], S["tsu_fall_ps"], S["tsu_ps"]),
               ("$t_{hold}$", S["thold_rise_ps"], S["thold_fall_ps"], S["thold_ps"])]))
    add(fig(DOCF / "dff_sweep.png", "Clock-to-Q and D-to-Q against the D-to-clock time (schematic); setup is where clock-to-Q has grown 10\\%."))

    add(rf"""\subsection{{Q5. Layout of each block, and post-layout comparison}}
Every cell is 136$\lambda$ tall with shared rails, so cells abut in rows. Each gate is drawn from its own netlist with one vertical poly line per input on an Euler path through both networks, so neighbouring transistors share diffusion. Cells use metal 1 and 2; between cells each net is one metal 4 track with metal 3 drops, running over the cells. Every layout has 0 DRC errors (also when flattened) and matches its schematic in LVS (Table~\ref{{tab:lay}}). Each layout was then extracted in MAGIC (\texttt{{extract all}}, then \texttt{{ext2spice}} with no capacitance threshold), which adds every junction and wire capacitance; the extracted netlist was put through exactly the same single-input test as in Q3, with the same drivers and load, so the pre- and post-layout columns of Table~\ref{{tab:gates}} differ only by the layout.""")
    add(grid([(SHOT1 / f"{c}_expanded.png", n) for c, n in (("inv_x1", "Inverter"), ("nand2_x1", "NAND2"), ("nor2_x1", "NOR2"), ("aoi21_x1", "AOI21"),
              ("oai21_x1", "OAI21"), ("xor_tg6_x1", "TG6 XOR"), (ff.name, "TSPC flip-flop"))],
             "MAGIC layouts of the cells (DRC = 0 in every window).", cols=4))
    add(grid([(SHOT1 / "pg4_cells.png", "P/G block, cell view"), (SHOT1 / "cla4_cells.png", "Carry block, cell view"), (SHOT1 / "sum4_cells.png", "Sum block, cell view"),
              (SHOT1 / "pg4_expanded.png", "P/G block, expanded"), (SHOT1 / "cla4_expanded.png", "Carry block, expanded"), (SHOT1 / "sum4_expanded.png", "Sum block, expanded")],
             "MAGIC layouts of the three blocks, one row each: cell view (top) and expanded (bottom).", cols=3))
    add(grid([(RFIG / f"gate_{r['cell']}_post-layout.png", tex(n)) for n, r in gates[:6]] + [(RFIG / "dff_post-layout.png", "TSPC: clk, D, Q")],
             "Post-layout NGSPICE plots on the same inputs as the pre-layout plots.", cols=4))
    add(table("Gate delays, worst over every single-input change (ps)", ["Gate", "Pre tpLH", "Pre tpHL", "Post tpLH", "Post tpHL"],
              [(n, r["schematic"]["tplh_ps"], r["schematic"]["tphl_ps"], r["post-layout"]["tplh_ps"], r["post-layout"]["tphl_ps"]) for n, r in gates],
              size=r"\scriptsize").replace(r"\caption{", r"\caption{\label{tab:gates}"))
    add(table("Flip-flop timing, pre- and post-layout (ps)", ["", "Pre-layout", "Post-layout"],
              [("$t_{cq}$", S["tcq_ps"], Q["tcq_ps"]), ("$t_{su}$", S["tsu_ps"], Q["tsu_ps"]), ("$t_{hold}$", S["thold_ps"], Q["thold_ps"])]))
    add(r"Single gates barely change after layout because their wires are only a few $\lambda$ long; the difference appears once the cells are wired together (Q8).")

    fsch = j(RFIG / "system_schematic_fmax.json")
    add(rf"""\subsection{{Q6. Full circuit, worst-case delay and maximum clock}}
The full circuit of Fig.~1(i) has 9 input flip-flops ($a$, $b$, $c_0$), the adder and 5 output flip-flops. Each sum appears at the output flip-flops one clock after its inputs (Fig.~\ref{{fig:sys}}).

\textbf{{Worst-case delay.}} The brief's vector is only one change, so all of them were searched with an automated simulation script written in Python, which writes each input sequence, runs NGSPICE and measures every output from the 50\% point of the input to the 50\% point of the output, $t_{{pLH}}$ and $t_{{pHL}}$ on $S_0$ to $S_3$ and $C_4$. First every single-input change (4608) was simulated: the worst is {sch['worst_pin_ps']:.2f}\,ps before layout. The registers launch all inputs together, so several can change at once; every one of the {full['changes']:,} ordered changes between the 512 input states was then simulated, as one long input sequence that makes each jump exactly once. Before layout the worst is \textbf{{{full['tpd_max_sch_ps']}\,ps}}.

\textbf{{Maximum clock.}} Running the registered circuit on {system['vectors']} additions (the carry vector, the slowest changes found and random ones) and searching for the shortest period with no wrong output gives \textbf{{{system['schematic']['min_period_ps']}\,ps, {system['schematic']['fmax_ghz']:.3f}\,GHz}} before layout.""")
    top = spice_lines(GEN / "magic" / "cla4_reg_schematic.sp", ".subckt cla4_reg").splitlines()
    ninst = sum(1 for x in top if x.startswith("X"))
    add(r"The full-circuit netlist instantiates the cells of Table~\ref{tab:cells}; each row of flip-flops has its own clock pin, and the test bench ties all of them to one clock. Its first lines:")
    add(listing("Full circuit (" + str(ninst) + " instances; the rest are the carry tree, the P/G gates and the input flip-flops):",
                "\n".join(top[:12] + ["* ...", top[-1]])))
    add(fig(RFIG / "system_schematic.png", "Registered adder, pre-layout, 2\\,ns clock. From the top: clock, $C_4$, $S_3$ to $S_0$. The additions 7+1+0, 15+0+1, 5+10+0, 12+9+1, 3+6+0, 15+15+1, 0+0+0, 9+7+0 give 8, 16, 15, 22, 9, 31, 0, 16 one clock later.").replace(r"\caption{", r"\caption{\label{fig:sys}"))

    add(rf"""\subsection{{Q7. Floor plan and pitches}}
The layout is five rows (Fig.~\ref{{fig:floor}}): input flip-flops at the top, then the P/G, carry and sum rows, and the output flip-flops at the bottom, so data flows downward. The $a_3$, $b_3$, $c_0$ and $C_4$ flip-flops sit at the ends of the logic rows to keep the rows close in length. A GND bus runs on the left and a VDD bus on the right.""")
    add(fig(DOCF / "floorplan6.png", "Floor plan of the registered circuit, to scale.", star=True, width=r"0.85\textwidth", height=r"0.3\textheight").replace(r"\caption{", r"\caption{\label{fig:floor}"))
    add(table("Pitches", ["Pitch", "$\\lambda$", "$\\mu$m"],
              [("Row (cell) height", 136, f"{136 * L:.2f}"), ("Row pitch", 148, f"{148 * L:.2f}"), ("Gate input pitch", 18, f"{18 * L:.2f}"),
               ("P/G bit slice (NAND2, NOR2, AOI21, OAI21)", 224, f"{224 * L:.2f}"), ("Sum bit (TG6)", 90, f"{90 * L:.2f}"),
               ("Flip-flop", lay1[ff.name]["width_lambda"], f"{lay1[ff.name]['width_lambda'] * L:.2f}")], spec="lcc"))

    s2 = j(RFIG / "system_post-layout.json")
    add(rf"""\subsection{{Q8. Complete layout and post-layout simulation}}
The complete circuit is {top1['width_lambda']}$\lambda \times$ {top1['height_lambda']}$\lambda$ = {top1['area_um2']}\,$\mu$m$^2$, with {n_t} transistors, 0 DRC errors (also flattened) and an LVS match. The extracted netlist gives the right sums ({s2['errors']} wrong samples, Fig.~\ref{{fig:syspost}}): it was clocked at 2\,ns on the same additions as Q6, and every output was compared with the expected sum just before the clock edge that captures it. Table~\ref{{tab:prepost}} compares the two netlists; post-layout is slower because every wire and junction now has capacitance.""")
    add(grid([(SHOT1 / "cla4_reg_cells.png", "Cell view"), (SHOT1 / "cla4_reg_expanded.png", "Expanded")],
             "Complete registered circuit in MAGIC (DRC = 0).", cols=2))
    add(fig(RFIG / "system_post-layout.png", f"Registered adder, post-layout, 2\\,ns clock, same additions ({s2['errors']} wrong samples).").replace(r"\caption{", r"\caption{\label{fig:syspost}"))
    add(table("Layout results", ["Layout", "Size ($\\lambda$)", "Area ($\\mu$m$^2$)", "LVS"],
              [(n, f"{lay1[k]['width_lambda']} x {lay1[k]['height_lambda']}", lay1[k]["area_um2"], lay1[k]["lvs_message"].split(":")[0])
               for n, k in (("P/G block", "pg4"), ("Carry block", "cla4"), ("Sum block", "sum4"), ("Adder", "adder4"), ("Registered circuit", "cla4_reg"))]).replace(r"\caption{", r"\caption{\label{tab:lay}"))
    add(table("Schematic against post-layout", ["Quantity", "Pre-layout", "Post-layout"], [
        ("Worst single-input delay", f"{sch['worst_pin_ps']:.2f} ps", f"{sic:.2f} ps"),
        ("$t_{pd,max}$, every input change", f"{full['tpd_max_sch_ps']:.2f} ps", f"{tpd:.2f} ps"),
        ("Brief's vector, worst output", f"{sch['hint_worst_ps']:.2f} ps", f"{max(float(r['delay_ps']) for r in hint):.2f} ps"),
        ("$t_{cq}$ / $t_{su}$ / $t_{hold}$", f"{S['tcq_ps']} / {S['tsu_ps']} / {S['thold_ps']} ps", f"{Q['tcq_ps']} / {Q['tsu_ps']} / {Q['thold_ps']} ps"),
        ("Shortest working clock", f"{system['schematic']['min_period_ps']} ps", f"{system['postlayout']['min_period_ps']} ps"),
        ("$P_{avg}$ at the post-layout clock", f"{sch_power['same_clock']['pavg_mw']} mW", f"{power['critical_and_random']['pavg_mw']} mW")]).replace(r"\caption{", r"\caption{\label{tab:prepost}"))

    wst = full["worst"]
    add(rf"""\subsection{{Q9. Critical path delay (post-layout)}}
With $A = 1111$, $B = 0000$ every bit passes the carry, so a change on $c_0$ flips every sum. Table~\ref{{tab:hint}} gives every output on both $c_0$ edges; the slowest is {max(float(r['delay_ps']) for r in hint):.1f}\,ps. This vector is not the worst case for this design, because $c_0$ enters the carry tree last. The Python-driven search over every input change (Q6), repeated on the extracted netlist with the 300 slowest changes re-run from settled and random starts, gives
\[ t_{{pd,max}} = \mathbf{{{tpd}\,ps}}, \]
for {wst['before'].replace('C0', '$c_0$')} $\to$ {wst['after'].replace('C0', '$c_0$')} ({wst['inputs_changed']} inputs change), {wst['output'].upper()} {'rising' if wst['out_edge'] == 'rise' else 'falling'}. The worst single-input change is {sic:.2f}\,ps (Fig.~\ref{{fig:worst}}).""")
    add(table("Brief's vector, $A = 1111$, $B = 0000$, $c_0$ toggling, post-layout", ["$c_0$", "Output", "Type", "Delay (ps)"],
              [(r["c0_edge"], r["output"].upper(), r["kind"], r["delay_ps"]) for r in hint], size=r"\scriptsize").replace(r"\caption{", r"\caption{\label{tab:hint}"))
    add(fig(DOCF / "hint_postlayout.png", "Brief's vector after layout, 50\\% crossings marked."))
    add(fig(DOCF / "worst_arc_postlayout.png", "Worst single-input change after layout.").replace(r"\caption{", r"\caption{\label{fig:worst}"))

    fpost = j(RFIG / "system_post-layout_fmax.json")
    t_ff = round(Q['tcq_ps'] + tpd + Q['tsu_ps'], 2)
    add(rf"""\subsection{{Q10. Maximum clock frequency (post-layout)}}
The clock period is set by the slowest path from one flip-flop to the next. After the clock edge the input flip-flop takes $t_{{cq}}$ to put the new value on Q, the adder takes $t_{{pd,max}}$, and the result must reach the output flip-flop $t_{{su}}$ before the next edge~\cite{{weste,rabaey}}:
\begin{{align*}} f_{{max}} &= \frac{{1}}{{t_{{cq}} + t_{{pd,max}} + t_{{su}}}} = \frac{{1}}{{{Q['tcq_ps']} + {tpd} + {Q['tsu_ps']}\ \text{{ps}}}}\\ &= \frac{{1}}{{{t_ff:.2f}\ \text{{ps}}}} = {1000 / t_ff:.3f}\ \text{{GHz}}. \end{{align*}}
The hold time does not limit the period: the flip-flop's fastest clock-to-Q, {min(Q['tcq_rise_ps'], Q['tcq_fall_ps'])}\,ps, is already far longer than $t_{{hold}} = {Q['thold_ps']}$\,ps, so no new value can reach an output flip-flop inside its hold window.

To confirm it, the extracted registered circuit was simulated at shorter and shorter periods until an output went wrong, and every period up to 40\,ps above the limit was then re-checked in 5\,ps steps. It works reliably from
\[ T_{{clk}} = \mathbf{{{system['postlayout']['min_period_ps']}\,ps}},\qquad f_{{max}} = \mathbf{{{system['postlayout']['fmax_ghz']:.3f}\,GHz}}, \]
{abs(100 * (system['postlayout']['min_period_ps'] / t_ff - 1)):.1f}\% {'above' if system['postlayout']['min_period_ps'] > t_ff else 'below'} the estimate. In the full circuit the flip-flops drive the adder inputs and the sums load the output flip-flops, while $t_{{pd,max}}$ was measured with the test-bench driver and the inverter load{'' if system['postlayout']['min_period_ps'] > t_ff else '; the estimate also adds the worst clock-to-Q, the worst adder change and the worst setup time, which need not fall on the same edge and data value'}. The design is rated at {system['postlayout']['fmax_ghz']:.3f}\,GHz.""")
    add(fig(RFIG / "system_post-layout_fmax.png", f"Registered adder, post-layout, at {fpost['period_ps']:g}\\,ps ({fpost['errors']} wrong samples)."))

    add(rf"""\subsection{{Q11. Power (post-layout)}}
\[ P_{{avg}} = \frac{{V_{{DD}}}}{{T_2 - T_1}} \int_{{T_1}}^{{T_2}} I_{{VDD}}(t)\,dt \]
The current is measured with a zero-volt source in series with the supply of the circuit under test only (its flip-flops, adder and wiring); the input drivers, the clock buffer and the load inverters run from a separate source, so their power is not counted. NGSPICE averages that current from the second clock edge to the last one (\texttt{{.meas tran AVG}}), and $P_{{avg}}$ is the average times $V_{{DD}}$.
At $f_{{max}}$ ($T_{{clk}}$ = {power['period_ps']}\,ps), over {power['critical_and_random']['cycles']} cycles of random and critical additions, $P_{{avg}} = \mathbf{{{power['critical_and_random']['pavg_mw']}\,mW}}$ and
\begin{{align*}} PDP &= P_{{avg}} \times t_{{pd,max}} = {power['critical_and_random']['pavg_mw']}\ \text{{mW}} \times {tpd}\ \text{{ps}}\\ &= \mathbf{{{power['critical_and_random']['pdp_fj']}\,fJ}}. \end{{align*}}""")
    add(table(f"Average power at {power['period_ps']} ps, post-layout", ["Inputs", "Cycles", "$P_{avg}$ (mW)", "PDP (fJ)"],
              [("Random + critical", power["critical_and_random"]["cycles"], power["critical_and_random"]["pavg_mw"], power["critical_and_random"]["pdp_fj"]),
               ("Brief's vector toggling", power["hint_vector_toggling"]["cycles"], power["hint_vector_toggling"]["pavg_mw"], power["hint_vector_toggling"]["pdp_fj"]),
               ("Inputs constant (clock only)", power["inputs_constant"]["cycles"], power["inputs_constant"]["pavg_mw"], power["inputs_constant"]["pdp_fj"])]))

    # ------------------------------------------------------------------ Part II
    gate2, pen, pw = j(P2R / "gate.json"), j(P2R / "penalty.json"), j(P2R / "power.json")
    srch = {(d, m, v): j(P2R / f"search_{d}_m{m}_{v}.json") for d, m in (("base", 0), ("simd", 0), ("simd", 1)) for v in ("sch", "post")}
    PEN = {(r["design"], r["mode"], r["view"]): r for r in pen}
    common = {(r["design"], r["mode"]): r for r in pw["runs"] if r["run"] == "common"}
    long = {(r["design"], r["mode"]): r for r in pw["runs"] if r["run"] == "long200"}
    own = {(r["design"], r["mode"]): r for r in pw["runs"] if r["run"] == "own"}
    case = {("base", 0): "Baseline", ("simd", 0): "SIMD, mode 0", ("simd", 1): "SIMD, mode 1"}
    CASES = (("base", 0), ("simd", 0), ("simd", 1))
    pp, a2, edp, fm = PEN[("simd", 0, "post")], gate2["alone"], pw["edp"], pw["fmax_ghz"]
    T2 = {k: round(Q['tcq_ps'] + srch[(*k, 'post')]['tpd_max_ps'] + Q['tsu_ps'], 2) for k in CASES}
    dev = lambda k: int(lay2[k]["lvs_message"].split()[1])
    area_pen = 100 * (lay2["simd8"]["area_um2"] / lay2["base8"]["area_um2"] - 1)
    edp_pen = 100 * (edp["simd_m0"]["edp_fj_ps"] / edp["base_m0"]["edp_fj_ps"] - 1)
    uv_path = GEN / "results" / "final" / "undervolt.json"
    if uv_path.exists():
        uv = json.loads(uv_path.read_text())
        ok = [r for r in uv if r["works"]]
        bad = [r for r in uv if not r["works"]]
        top = next(r for r in ok if abs(r["vdd"] - 1.8) < 1e-6)
        vmin = min(ok, key=lambda r: r["vdd"])
        one = next((r for r in ok if abs(r["vdd"] - 1.0) < 1e-6), None)
        fails = ", ".join(f"{r['vdd']:g}" for r in sorted(bad, key=lambda r: r["vdd"]))
        fail_txt = (f" At {fails}\\,V it gives wrong sums at every period up to 200\\,ns,"
                    f" so the lowest supply at which the complete adder works is \\textbf{{{vmin['vdd']:g}\\,V}}.") if bad else ""
        mid = (rf" At 1.0\,V, for example, the clock is {top['fmax_ghz'] / one['fmax_ghz']:.1f}$\times$ slower but the power is {top['pavg_uw'] / one['pavg_uw']:.1f}$\times$ lower,"
               rf" and each addition costs {one['energy_per_cycle_pj']}\,pJ instead of {top['energy_per_cycle_pj']}\,pJ.") if one else ""
        add(rf"""\subsection{{Supply-voltage scaling (post-layout)}}
The extracted registered circuit was run at supplies from 1.8\,V down to {min(r['vdd'] for r in uv):g}\,V. Everything runs from that one supply: the adder, the flip-flops, the input drivers, the clock buffers and the load inverters. At each supply the same {top['vectors']} additions as in Q10 were applied, and the shortest clock period with no wrong output was found by the same automated script, to 1\%. $P_{{avg}}$ is measured at that period. At 1.8\,V the search gives {top['min_period_ps']}\,ps, the same as Q10.{fail_txt}

As VDD drops the transistors carry less current, so the gates slow down, but power falls much faster, because the switched energy goes as $C V_{{DD}}^2$ and the clock is slower as well.{mid} Table~\ref{{tab:uv}} and Fig.~\ref{{fig:uv}} give every point.""")
        add(table("Registered adder against supply voltage, post-layout", ["VDD (V)", "$T_{clk}$ (ps)", "$f_{max}$ (GHz)", "$P_{avg}$ ($\\mu$W)", "Energy/cycle (pJ)"],
                  [[f"{r['vdd']:g}", f"{r['min_period_ps']:,.1f}", f"{r['fmax_ghz']:.4f}", f"{r['pavg_uw']:,.1f}", f"{r['energy_per_cycle_pj']:.3f}"] if r["works"]
                   else [f"{r['vdd']:g}", "fails", "--", "--", "--"] for r in uv]).replace(r"\caption{", r"\caption{\label{tab:uv}"))
        add(fig(DOCF / "undervolt.png", "Maximum clock, average power and energy per cycle against VDD, post-layout (log scales).", star=True, width=r"0.9\textwidth", height=r"0.26\textheight").replace(r"\caption{", r"\caption{\label{fig:uv}"))

    add(r"\section{Part II: SIMD-Reconfigurable 8-bit Adder}")
    add(rf"""\subsection{{Q1. Design with two 4-bit CLAs}}
Two instances of the Part I adder cell, CLA0 for bits 3..0 and CLA1 for bits 7..4, form the 8-bit adder~\cite{{hp}} (Fig.~\ref{{fig:simd}}):
\begin{{itemize}}
\item SIMD\_MODE $= 0$: CLA0's carry-out goes into CLA1's carry-in, one 8-bit addition.
\item SIMD\_MODE $= 1$: the carry into CLA1 is forced to 0, two independent 4-bit additions. CLA0's carry-out (c4lo) is also an output, the lower result's carry.
\end{{itemize}}
The \emph{{baseline}} is the same two adders wired directly. In the layouts the same adder cell is placed twice, CLA0 below CLA1, with the gating row between them in the SIMD design (Fig.~\ref{{fig:simdlay}}). The SIMD layout is {lay2['simd8']['area_um2']}\,$\mu$m$^2$ ({dev('simd8')} transistors) and the baseline {lay2['base8']['area_um2']}\,$\mu$m$^2$ ({dev('base8')}); both have 0 DRC errors and match LVS.""")
    add(listing("SIMD 8-bit adder and baseline (cla4\\_final is the Part I adder):",
                spice_lines(P2G / "magic" / "simd8_schematic.sp", ".subckt simd8") + "\n" + spice_lines(P2G / "magic" / "base8_schematic.sp", ".subckt base8")))
    add(fig(DOCF / "2.0a_simd8-blocks.png", "SIMD 8-bit adder: CLA0, the carry-gating cell and CLA1.", star=True, width=r"0.9\textwidth", height=r"0.24\textheight").replace(r"\caption{", r"\caption{\label{fig:simd}"))
    add(grid([(SHOT2 / "simd8_cells.png", "SIMD adder, cell view"), (SHOT2 / "base8_cells.png", "Baseline, cell view"), (SHOT2 / "simd8_expanded.png", "SIMD adder, expanded")],
             "Part II layouts in MAGIC (DRC = 0).", cols=3).replace(r"\caption{", r"\caption{\label{fig:simdlay}"))
    add(rf"""\subsection{{Q2. Carry-gating cell}}
\[ c_{{in,hi}} = c_{{out,lo}} \cdot \overline{{\mathrm{{SIMD\_MODE}}}} \]
An AND gate, built in static CMOS as a NAND2 followed by an inverter on the carry path, with an inverter making $\overline{{\mathrm{{SIMD\_MODE}}}}$ off the timing path. All three gates are unit size: {gate2['transistors']} transistors in one 136$\lambda$ row, {gate2['layout']['width_lambda']}$\lambda \times$ {gate2['layout']['height_lambda']}$\lambda$.""")
    add(listing("Carry-gating cell netlist:", spice_lines(P2G / "magic" / "carry_gate_schematic.sp", ".subckt carry_gate")))
    add(grid([(DOCF / "2.0c_gate-blocks.png", "Gate-level diagram"), (SHOT2 / "carry_gate_expanded.png", "MAGIC layout (DRC = 0)")],
             "Carry-gating cell.", cols=2, star=False, height=r"0.16\textheight"))
    add(table("Gating cell alone, cout\\_lo to cin\\_hi (ps)", ["", "Worst", "Rising", "Falling"],
              [("Pre-layout", a2["sch"]["worst_ps"], a2["sch"]["rise_ps"], a2["sch"]["fall_ps"]), ("Post-layout", a2["post"]["worst_ps"], a2["post"]["rise_ps"], a2["post"]["fall_ps"])]))
    w0, w1 = srch[("simd", 0, "post")]["worst"], srch[("simd", 1, "post")]["worst"]
    add(rf"""\subsection{{Q3. Worst-case delay in both modes (post-layout)}}
With 17 or 18 inputs every possible change cannot be simulated, so the same Python script driving NGSPICE follows the paths that can be slow: every input of CLA0 changed one at a time from every state while CLA1 passes a carry through all four bits, and every input of CLA1 changed the same way with CLA0's carry-out held at 0 and at 1. Every output drives the $20\lambda/10\lambda$ inverter. In mode 0 the worst path is {w0['pin']} {w0['pin_edge']} to {w0['output'].upper()}, through CLA0's carry tree and the gate into CLA1; in mode 1 the carry never crosses, and the worst path stays inside one half ({w1['pin']} {w1['pin_edge']} to {w1['output'].upper()}).""")
    add(table("Worst-case propagation delay", ["Case", "Pre-layout (ps)", "Post-layout (ps)", "Wrong outputs"],
              [(case[k], srch[(*k, "sch")]["tpd_max_ps"], srch[(*k, "post")]["tpd_max_ps"], srch[(*k, "post")]["errors"]) for k in CASES]))
    add(r"""\subsection{Q4. Penalties of the gating cell (post-layout)}
\textbf{(a) Delay penalty.} On the brief's vector, $A = $ 0xFF, $B = $ 0x00, $c_{in,0}$ toggling, the carry ripples through both adders to $S_7$. Each delay is measured from the 50\% point of $c_{in,0}$ to the 50\% point of $S_7$, on the schematic and on the extracted netlist, with the same drivers and $20\lambda/10\lambda$ loads for both adders:
\[ \text{Delay penalty} = \frac{t_{pd,SIMD} - t_{pd,baseline}}{t_{pd,baseline}} \times 100\% \]""")
    add(table("$c_{in}$ to $S_7$ on the brief's vector", ["View", "Edge", "Baseline (ps)", "SIMD m0 (ps)", "Penalty"],
              [(v, e, f"{PEN[('base', None, k)][f'cin_{e}_to_s7_ps']:.2f}", f"{PEN[('simd', 0, k)][f'cin_{e}_to_s7_ps']:.2f}",
                f"+{PEN[('simd', 0, k)][f'penalty_{e}_ps']:.2f} ps ({PEN[('simd', 0, k)][f'penalty_{e}_pct']:.2f}%)")
               for v, k in (("Post-layout", "post"), ("Pre-layout", "sch")) for e in ("rise", "fall")], star=True))
    add(fig(P2F / "2.4_worst-case-vector-postlayout.png", "The brief's vector after layout. The SIMD carry into CLA1 lags the baseline's by the gate; in mode 1 it stays at 0.", star=True, width=r"0.75\textwidth"))
    add(rf"""The post-layout penalty is {pp['penalty_rise_ps']:.2f}\,ps ({pp['penalty_rise_pct']:.2f}\%) rising and {pp['penalty_fall_ps']:.2f}\,ps ({pp['penalty_fall_pct']:.2f}\%) falling; the gate alone takes {a2['post']['rise_ps']:.2f} and {a2['post']['fall_ps']:.2f}\,ps.

\textbf{{(b) Power penalty.}} With the formula of Part I and its flip-flop ($t_{{cq}}$ = {Q['tcq_ps']}\,ps, $t_{{su}}$ = {Q['tsu_ps']}\,ps), $f_{{max}}$ is {1000 / T2[('base', 0)]:.3f}, {1000 / T2[('simd', 0)]:.3f} and {1000 / T2[('simd', 1)]:.3f}\,GHz (baseline, mode 0, mode 1). For identical switching activity all three run at one clock, \textbf{{{pw['common_period_ps']:g}\,ps}}, slower than the mode-0 limit of {T2[('simd', 0)]:.1f}\,ps: it is the shortest period, in 50\,ps steps, at which every case gives the right sum on the same 200 random additions. Each gets the same 10 input cycles.
\[ \text{{Power penalty}} = \frac{{P_{{SIMD,0}} - P_{{baseline}}}}{{P_{{baseline}}}} \times 100\% = \mathbf{{{pw['power_penalty_pct']:.2f}\%}} \]""")
    add(table(f"Average power at {pw['common_period_ps']:g} ps, post-layout", ["Case", "10 cycles ($\\mu$W)", "200 additions ($\\mu$W)"],
              [(case[k], common[k]["power_uw"], long[k]["power_uw"]) for k in CASES]))
    add(rf"""\textbf{{(c) Energy-delay product}}, $EDP = P_{{avg}} \times t_{{pd}}^2$, with each case's worst-case delay (Q3): the SIMD adder in mode 0 costs {edp_pen:.1f}\% more than the baseline, because delay counts twice. In mode 1 each addition is only 4 bits long, so its EDP is far lower.""")
    add(table("Energy-delay product, post-layout", ["Case", "$P_{avg}$ ($\\mu$W)", "$t_{pd,max}$ (ps)", "EDP (J s)"],
              [(case[(d, m)], edp[f"{d}_m{m}"]["power_uw"], edp[f"{d}_m{m}"]["tpd_ps"], f"{edp[f'{d}_m{m}']['edp_fj_ps'] * 1e-27:.3e}") for d, m in CASES]))
    add(table("Cost of reconfigurability, SIMD mode 0 against the baseline, post-layout", ["Measure", "Penalty"], [
        ("$c_{in}$ to $S_7$, rising / falling", f"{pp['penalty_rise_pct']:.2f}% / {pp['penalty_fall_pct']:.2f}%"),
        ("$t_{pd,max}$", f"{100 * (srch[('simd', 0, 'post')]['tpd_max_ps'] / srch[('base', 0, 'post')]['tpd_max_ps'] - 1):.2f}%"),
        ("Power (10 cycles)", f"{pw['power_penalty_pct']:.2f}%"), ("EDP", f"{edp_pen:.1f}%"),
        ("Transistors", f"+{dev('simd8') - dev('base8')}"), ("Area", f"{area_pen:.1f}%")]))

    rf = P2R / "reg_freq.json"
    if rf.exists():
        regf = j(rf)
        RF = {(r["view"], r["design"], r["mode"]): r for r in regf["rows"]}
        RCOM = {(r["design"], r["mode"]): r for r in regf.get("common_clock", [])}
        add(rf"""\subsection{{Registered 8-bit adders}}
To time Part II like Part I, both adders were also built with the TSPC flip-flop on $A$, $B$, $c_{{in,0}}$, $S$ and $C_8$. The SIMD version also registers SIMD\_MODE and CLA0's carry-out (28 flip-flops; the baseline has 26); the carry between the halves stays combinational, so an 8-bit add still takes one clock. Layouts: {lay2['reg_simd8']['area_um2']}\,$\mu$m$^2$ (SIMD) and {lay2['reg_base8']['area_um2']}\,$\mu$m$^2$ (baseline), both 0 DRC and LVS match.""")
        tc = RCOM[("simd", 0)]["period_ps"]
        add(table(f"Registered 8-bit adders: shortest working clock, and power at a common {tc:g} ps clock",
                  ["Case", "Pre-layout clock (ps)", "Post-layout clock (ps)", "Post-layout power ($\\mu$W)"],
                  [(case[k], RF[("sch", *k)]["min_period_ps"], RF[("post", *k)]["min_period_ps"], RCOM.get(k, {}).get("pavg_uw", "--")) for k in CASES]))
        txt = (rf"""The clocks were found the same way as in Part I, on the extracted netlists with the Part I flip-flop. Power is compared at the slowest of the three, {tc:g}\,ps, where every case is correct, with the same inputs. Flip-flops included, the SIMD adder in mode 0 uses {regf['power_penalty_pct']:.2f}\% more than the baseline.""")
        rv = P2R / "reg_variant.json"
        if rv.exists():
            V = {(r["view"], r["mode"]): r for r in j(rv)["rows"]}
            if ("post", 0) in V:
                txt += (rf""" A version with SIMD\_MODE as a static input and no flip-flop on it ({lay2['reg_simdnm8']['area_um2']}\,$\mu$m$^2$, {dev('reg_simdnm8')} transistors) runs at the same post-layout clocks as the registered SIMD adder, {V[('post', 0)]['min_period_ps']}\,ps in mode 0 and {V[('post', 1)]['min_period_ps']}\,ps in mode 1, and uses {V[('post', 0)]['pavg_uw_at_limit']}\,$\mu$W in mode 0 at {V[('post', 0)]['min_period_ps']}\,ps.""")
        add(txt)

    VER = DRAFT / "FPGA-Implementation" / "Verilog"
    vres = {n: re.search(r"--- RESULT: (?:(\d+) checks, )?(\d+) errors", (VER / "sim_logs" / f"{n}.log").read_text()).groups()
            for n in ("tb_cla4", "tb_simd8", "tb_registered", "tb_fpga_tops")}
    vtot = sum(int(v[0]) for v in vres.values() if v[0])
    verr = sum(int(v[1]) for v in vres.values())
    add(rf"""\section{{Verilog HDL}}
Both adders were also described in Verilog and simulated in Icarus Verilog 13.0, to check the logic apart from the transistor circuit. The 4-bit module uses the same equations as Part I: $g_i = a_i b_i$, the OR-type transmit $t_i = a_i + b_i$ for the carries, $p_i = a_i \oplus b_i$ for the sums, and every carry written directly from $g$, $t$ and $c_0$. The 8-bit module is two of them with the carry-gating cell between, $c_{{in,hi}} = c_{{out,lo}} \cdot \overline{{\text{{SIMD\_MODE}}}}$. The registered versions add input and output registers, as in Fig.~1(i) of the brief.""")
    add(listing("4-bit CLA (cla4.v, ports omitted):", spice_lines(VER / "rtl" / "cla4.v", "    wire [3:0] g", "    assign cout")))
    add(rf"""Every testbench compares the design with a separate model written with the $+$ operator; in SIMD mode the model is two 4-bit sums with the upper carry-in forced to 0. All {vtot:,} checks pass with {verr} errors (Table~\ref{{tab:verilog}}).""")
    add(table("Verilog testbenches (Icarus Verilog)", ["Testbench", "What it checks", "Checks"],
              [["tb_cla4", "All 512 inputs, the brief's vector, 8 corner cases", f"{int(vres['tb_cla4'][0]):,}"],
               ["tb_simd8", "All 131,072 inputs in each mode, worst carry path, mode switching, gating cell", f"{int(vres['tb_simd8'][0]):,}"],
               ["tb_registered", "One-clock latency: 2,000 random inputs, enable every third clock, the brief's vector", f"{int(vres['tb_registered'][0]):,}"]],
              spec="lp{0.55\\linewidth}r").replace(r"\caption{", r"\caption{\label{tab:verilog}"))
    add(fig(VER / "results" / "3.1_cla4-directed-vectors.png", "Verilog simulation of the 4-bit CLA on directed vectors; the key below lists each vector and its result.", height=r"0.42\textheight"))
    add(fig(VER / "results" / "3.2_simd8-directed-vectors.png", "Verilog simulation of the SIMD 8-bit adder in both modes. In mode 1 the gated carry into CLA1 stays at 0.", height=r"0.45\textheight"))
    add(fig(VER / "results" / "3.3_registered-latency.png", "Registered adders in Verilog: the inputs are captured on one clock edge and the sum appears on the next.", height=r"0.3\textheight"))

    add(rf"""\FloatBarrier
\section{{Conclusion}}
The registered 4-bit CLA uses a prefix carry tree with OR-type transmit, TG6 sums and TSPC flip-flops, laid out compactly in five rows of {top1['area_um2']}\,$\mu$m$^2$. After layout its worst delay over all {full['changes']:,} input changes is {tpd}\,ps, and the circuit runs correctly at {system['postlayout']['fmax_ghz']:.3f}\,GHz at {power['critical_and_random']['pavg_mw']}\,mW. In Part II, two instances of the adder and a unit-size gating cell give a SIMD 8-bit adder that costs {pp['penalty_rise_pct']:.2f}\% in carry delay, {pw['power_penalty_pct']:.2f}\% in power and {area_pen:.1f}\% in area against the directly wired adder. Every layout passes DRC with zero errors and matches its schematic in LVS, and the Verilog descriptions of both adders pass all {vtot:,} simulation checks.""")
    add(r"""\section*{Acknowledgment}
I thank Prof. Abhishek Srivastava for the course and this project, and the teaching assistants for their guidance through it.""")
    add(r"""\begin{thebibliography}{9}
\bibitem{miao} J. Miao and S. Li, ``A novel implementation of 4-bit carry look-ahead adder,'' in \emph{Proc. IEEE EDSSC}, 2017.
\bibitem{yuan} J. Yuan and C. Svensson, ``High-speed CMOS circuit technique,'' \emph{IEEE J. Solid-State Circuits}, vol. 24, no. 1, pp. 62--70, 1989.
\bibitem{weste} N. H. E. Weste and D. M. Harris, \emph{CMOS VLSI Design: A Circuits and Systems Perspective}, 4th ed., Addison-Wesley, 2011.
\bibitem{rabaey} J. M. Rabaey, A. Chandrakasan and B. Nikoli\'c, \emph{Digital Integrated Circuits: A Design Perspective}, 2nd ed., Prentice Hall, 2003.
\bibitem{stoj} V. Stojanovi\'c and V. G. Oklobd\v{z}ija, ``Comparative analysis of master-slave latches and flip-flops for high-performance and low-power systems,'' \emph{IEEE J. Solid-State Circuits}, vol. 34, no. 4, pp. 536--548, 1999.
\bibitem{hp} J. L. Hennessy and D. A. Patterson, \emph{Computer Architecture: A Quantitative Approach}, 6th ed., Morgan Kaufmann, 2017.
\end{thebibliography}""")

    abstract = (rf"""A registered 4-bit carry look-ahead adder and a SIMD-reconfigurable 8-bit adder are designed in TSMC 180\,nm, laid out in MAGIC and simulated in NGSPICE. The 4-bit adder uses a prefix carry tree with OR-type transmit, transmission-gate XOR sums and TSPC flip-flops. After layout its worst delay over every input change is {tpd}\,ps and the registered circuit runs at {system['postlayout']['fmax_ghz']:.3f}\,GHz. The 8-bit adder's carry-gating cell costs {pp['penalty_rise_pct']:.2f}\% in carry delay and {pw['power_penalty_pct']:.2f}\% in power.""")
    body = "\n\n".join(B)
    doc = r"""\documentclass[conference,letterpaper]{IEEEtran}
\usepackage{graphicx,amsmath,amssymb,array,cite,booktabs,adjustbox}
\usepackage[hidelinks]{hyperref}
\usepackage{placeins}
\raggedbottom
\interlinepenalty=10000\clubpenalty=10000\widowpenalty=10000\predisplaypenalty=10000
\renewcommand{\topfraction}{0.75}\renewcommand{\bottomfraction}{0.8}\renewcommand{\textfraction}{0.07}
\renewcommand{\floatpagefraction}{0.75}\renewcommand{\dbltopfraction}{0.9}\renewcommand{\dblfloatpagefraction}{0.75}
\setcounter{totalnumber}{6}\setcounter{topnumber}{4}\setcounter{dbltopnumber}{3}
\begin{document}
\raggedbottom
\onecolumn
\tableofcontents
\twocolumn
\title{VLSI Design Course Project\\Designing a Registered 4-bit CLA and a SIMD-Reconfigurable 8-bit Adder}
\author{\IEEEauthorblockN{Bhargav Vemparala}
\IEEEauthorblockA{\textit{2025102061}\\International Institute of Information Technology, Hyderabad}}
\maketitle
\begin{abstract}
""" + abstract + r"""
\end{abstract}
""" + body + "\n\\end{document}\n"
    (HERE / "report.tex").write_text(doc)
    for _ in range(3):
        res = subprocess.run(["pdflatex", "-interaction=nonstopmode", "report.tex"], cwd=HERE, capture_output=True, text=True, timeout=900)
    log = (HERE / "report.log").read_text(errors="ignore")
    if (HERE / "report.pdf").exists():
        shutil.copy(HERE / "report.pdf", DRAFT / "Project_Report.pdf")
    pages = re.search(r"Output written on report.pdf \((\d+) pages", res.stdout)
    print("pages:", pages.group(1) if pages else "?")
    print("errors:", [l for l in res.stdout.splitlines() if l.startswith("!")][:10])
    print("overfull:", log.count("Overfull"), " undefined refs:", log.count("Reference `"))


if __name__ == "__main__":
    main()
