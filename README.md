# Draft 7: draft 6 with the optimised TSPC

A copy of draft 6. The only circuit change is the flip-flop: the **optimised TSPC** (`dff_tspc_opt`).
- **Stage-1 stack:** the PMOS stack is VDD, P(clk), P(d), node a (stack order 100).
- **Widths (λ):** p1d 30, p1c 30, n1d 10, p2c 6, n2a 20, n2c 28, p3b 30, n3c 25, n3b 22, pq 30, nq 33.
- **Layout:** drawn in the friend's column style, 155 × 136λ. That is one column wider than the friend's 137λ cell, because the D NMOS and the clocked stage-2 PMOS cannot share columns with this stack order.

The adder is unchanged from draft 6: unit sizing and TG6 sums.

**Why stage 1 is 30λ, not 40λ.** The sum cells drive the flip-flop's D input through transmission gates, so a smaller D input helps. A pre-layout width comparison (`MAGIC/generator/results/ffw_compare/`) gave these registered clocks:

| Stage-1 widths p1d / p1c (λ) | Registered clock | t_hold |
|---|---|---|
| 40 / 40 | 781.2 ps | 42.2 ps |
| 32 / 40 | 769.5 ps | 50.4 ps |
| 26 / 40 | 763.7 ps | 63.3 ps |
| **30 / 30** | **763.7 ps** | **41.0 ps** |
| 20 / 40 | 749.0 ps | 300 ps, rejected |

That comparison was run with an extra parallel c3 gate (c3p) in the adder. c3p was dropped afterwards, because it slowed the adder: pre-layout worst single-input change 586.32 ps against 564.30 ps without it.

## Results (full run, 2026-11-26)

All numbers are post-layout, from the extracted netlists. The adder is the same as draft 6, so its delays are unchanged; only the flip-flop changed.

| Quantity | Draft 6 | Draft 7 |
|---|---|---|
| t_cq / t_su / t_hold (43.98 fF load) | 226.9 / 46.0 / 34.0 ps | 172.6 / 28.0 / 41.0 ps |
| t_pd,max, every input change | 693.74 ps | 693.74 ps |
| f_max formula, 1/(t_cq + t_pd,max + t_su) | 1.035 GHz (966.64 ps) | 1.118 GHz (894.34 ps) |
| **Shortest working clock, registered adder** | 995.1 ps, **1.005 GHz** | 880.9 ps, **1.135 GHz** |
| P_avg at that clock | 2.9435 mW | 3.6012 mW |
| Registered 8-bit clock: baseline / mode 0 / mode 1 | 1339.8 / 1464.8 / 1003.9 ps | 1250.0 / 1390.6 / 921.9 ps |

The simulated clock is 1.5% shorter than the formula estimate, because the estimate adds the worst case of each term even when they do not occur on the same edge and data value. Power is higher because the clock is faster.

`Project_Report.pdf` is the draft 7 report (18 pages).

## Layouts

Every layout has DRC 0 and matches LVS.

| Layout | Size (λ) | Area (µm²) | Transistors | Draft 6 area (µm²) |
|---|---|---|---|---|
| dff_tspc_opt | 155 × 136 | 170.7 | 11 | 150.9 (dff_tspc_f) |
| adder4 | 1115 × 432 | 3,901.6 | 178 | 3,901.6 |
| **cla4_reg** | 1270 × 728 | **7,488.9** | 332 | 7,382.8 |
| simd8 | 1115 × 1024 | 9,248.3 | 364 | 9,248.3 |
| base8 | 1115 × 876 | 7,911.6 | 356 | 7,911.6 |
| reg_simd8 | 1279 × 1616 | 16,741.6 | 672 | 16,506.0 |
| reg_simdnm8 | 1279 × 1616 | 16,741.6 | 661 | 16,506.0 |
| reg_base8 | 1279 × 1468 | 15,208.3 | 642 | 14,994.3 |

A placement trial (`magic/layout_variants.py`) compared bit-aligned columns and bit slices with this layout, by the extracted capacitance of each net. Neither lowered the capacitance on the slow path, so the placement is unchanged.

## Rebuilding

```bash
cd 4-bit-Carry-Lookahead-Adder/MAGIC/generator/magic && python3 layout6.py
```

```bash
cd 8-bit-SIMD-Reconfigurable-Adder/MAGIC/generator/magic && python3 layout6_p2.py
```

```bash
cd 4-bit-Carry-Lookahead-Adder/MAGIC/generator && DISPLAY=:6 python3 organize6.py
```

## Running the numbers

```bash
cd 4-bit-Carry-Lookahead-Adder/MAGIC/generator/cells && ./run_measure.sh
```

```bash
cd 8-bit-SIMD-Reconfigurable-Adder/MAGIC/generator && DISPLAY=:6 ./run_measure.sh && ./run_reg.sh
```

- **Part I** (about 3 hours when run beside Part II): every input change on the extracted adder4 and the schematic, flip-flop timing, the registered clock limit, the course-formula check and power. Results go to `MAGIC/generator/results/final/`.
- **Part II, combinational** (about 35 minutes): worst case in both modes, the penalty vector, the common clock, power and EDP.
- **Part II, registered** (about 40 minutes): clock limits and power for the registered designs and the variant without the SIMD_MODE flip-flop.

Then redraw the figures that depend on the new results and rebuild the report. This needs the Xvfb display `:6`:

```bash
4-bit-Carry-Lookahead-Adder/MAGIC/generator/finish7.sh
```

That script waits for `MEASURE_DONE` (Part I) and `REG_DONE` (Part II), then does three things in order:
1. Re-runs the Part II gate stage.
2. Redraws the flip-flop and system plots, the brief's-vector, worst-change, flip-flop-sweep and timing-window figures.
3. Runs `report/build_report.py`.

The report is written to `Project_Report.pdf` in this folder: one column, answering the brief question by question.
