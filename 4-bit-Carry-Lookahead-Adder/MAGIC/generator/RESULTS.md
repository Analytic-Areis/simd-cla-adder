# Part I results (schematic vs post-layout) — Draft 3

Draft 3 is Draft 2 (`../part1_draft2/`) with one change: the 22-transistor transmission-gate flip-flop is replaced by an 11-transistor TSPC (true single-phase clock) flip-flop. The adder (cells, blocks, sizes and layouts) is exactly Draft 2's, so every adder-only result (Q3 cells and blocks, Q5 blocks, Q9) is unchanged. Draft 1 is in `../part1_draft1/` (frozen):

- **Design and its sources:** [DESIGN.md](DESIGN.md) explains the design in plain language; [LITERATURE.md](LITERATURE.md) lists the papers and textbooks it builds on.
- **Comparison tables:** [COMPARISON.md](COMPARISON.md) has Draft 2 vs Draft 3, pre- vs post-layout, and Draft 1 vs Draft 2.

**Conditions** (same as Draft 1):

- ngspice with `TSMC_180nm.txt`, VDD = 1.8 V.
- Delays measured 50 % → 50 %.
- Every output drives the handout's load inverter (Wp/Wn = 20λ/10λ).
- "Layout" means the netlist extracted from MAGIC (`magic/*.mag`), including wiring capacitance.
- Every layout has **0 DRC errors**.

## How to regenerate

```
cd part1_draft2/spice && python3 make_cla.py                        # cla.cir from cla_template.cir + sizes.json
cd ../magic && python3 layout_cells.py && python3 layout_top.py     # all layouts: DRC, extract
python3 floorplan.py                                                # Q7 floor plan figure
cd ../spice && python3 check_cells.py                               # every cell, schematic vs layout
python3 verify_blocks.py                                            # blocks, all input patterns
ngspice -b dff_setup_hold.cir > ../plots/dff_setup_hold_sweep.txt; python3 timing_from_sweep.py ../plots/dff_setup_hold_sweep.txt
ngspice -b dff_setup_hold_ext.cir > ../plots/dff_setup_hold_sweep_ext.txt; python3 timing_from_sweep.py ../plots/dff_setup_hold_sweep_ext.txt
python3 sweep_fmax.py --bisect 0.7n 1.3n ; python3 sweep_fmax.py --layout --bisect 0.8n 1.4n   # full chip, max clock
python3 exhaustive_search.py                                        # every input change, 512 x 511 = 261,632 (about 2 hours)
python3 clock_limit_search.py                                       # the slowest of those on the clocked chip
python3 transition_sweep.py adder4                                  # 4608 single-input transitions (also pg4 cla4 sum4)
python3 multi_input_search.py 2000                                  # 2000 random multi-input transitions (older, quick sample)
ngspice -b cla_delay.cir ; ngspice -b cla_delay_layout.cir ; ngspice -b gpath_delay_layout.cir   # Q9
ngspice -b power_adder_layout.cir ; ngspice -b power_full_layout.cir                             # Q11
python3 make_figures.py                                             # all ngspice figures
python3 eval_adder.py "$PWD/cells.cir" "$PWD/cla.cir"               # one-line score of an adder design
```

## Q1 / Q2: structure and sizing (details in DESIGN.md)

| Block | Gates | Transistors |
|---|---|---|
| P/G | per bit: XOR2 (p), NAND2 (g′), NOR2 (t′ = (a+b)′) | 80 |
| CLA | INV (c0′), level 1: 2 × OAI21 + 2 × NOR2, level 2: 2 × INV + 2 × AOI21 + 2 × NAND2, carries: 3 × OAI21 + 1 × AOI21 | 70 |
| Sum | 3 × XOR2 + 1 × XNOR2 (s2 uses the inverted c2′) | 48 |
| Adder | P/G + CLA + Sum | 198 |
| Flip-flop | TSPC: 3 clocked stages + output inverter, only CLK (no inverted clock, no clock buffer) | 11 |
| Full circuit | 9 input + 5 output flip-flops + adder | 352 |

- **Sizing:** unit device Wn = 0.9 µm (10λ), Wp = 1.8 µm (20λ), L = 0.18 µm; series transistors are widened by the stack depth (2 in series → 2×). Every gate is unit size (S = 1).
- **Sizing study:** a simulation-driven search (`size_opt.py`) found a sized version that is 5.7 % faster post-layout but 15 % bigger. It was **not** adopted; see the sizing-study table below.

## Q3 / Q5: cells, schematic vs layout (worst over every single-input transition, ps)

Inputs are driven through unit inverters (`check_cells.py`). Every truth table is correct in both versions.

| Cell | Transistors | Area (µm²) | tpLH schematic → layout | tpHL schematic → layout |
|---|---|---|---|---|
| INV | 2 | 39.7 | 43.9 → 47.7 | 41.6 → 45.7 |
| NAND2 | 4 | 60.1 | 74.6 → 81.2 | 52.5 → 58.7 |
| NOR2 | 4 | 60.1 | 76.0 → 83.2 | 84.2 → 91.5 |
| AOI21 | 6 | 80.5 | 111.1 → 117.0 | 117.3 → 124.2 |
| OAI21 | 6 | 80.5 | 96.9 → 102.2 | 85.7 → 90.6 |
| XOR2 | 12 | 112.3 | 174.5 → 173.2 | 154.1 → 160.7 |
| XNOR2 | 12 | 112.3 | 169.3 → 172.8 | 154.0 → 159.7 |

## Q4 / Q5: flip-flop (10 % clock-to-Q push-out rule)

| | Schematic | Layout |
|---|---|---|
| Clock-to-Q (Q↑ / Q↓) | 91.5 / 121.4 ps | 105.3 / 137.1 ps |
| Setup time | 68.3 ps | 77.9 ps |
| Hold time | 19.7 ps | 21.3 ps |
| Area | | 143 × 140 λ = 12.9 × 12.6 µm = 162 µm² (Draft 2: 313 µm²) |
| Transistors | 11 | 11 (Draft 2: 22) |

Setup pass/fail figures: tsu = 80 ps passes, 40 ps fails. Hold: th = 100 ps passes, 0 ps fails.

- **Hold is safe:** the shortest register-to-register path is clock-to-Q (≥ 105 ps) plus the fastest adder path, far more than 21 ps.
- **Output glitch:** at each rising edge the precharged stage-2 node is still high for a moment, so stage 3 briefly pulls its output down even when D = 0. The two stage-3 NMOS are therefore kept at 1× (not widened): the Q glitch is 0.047 V (schematic) / 0.032 V (layout), against 0.52 V with 2× devices. It stays below 0.05 V with clock edges of 50, 100 and 200 ps.
- **Dynamic nodes:** TSPC holds charge on internal nodes, so it needs a running clock. All tests run between 2 ns and 1 ns clocks and pass.

## Functional checks

| Test | Schematic | Layout |
|---|---|---|
| PG4, 256 patterns | 256/256 | 256/256 |
| CLA4, 512 patterns | 512/512 | 512/512 |
| SUM4, 256 patterns | 256/256 | 256/256 |
| Adder, 512 patterns, 2 ns each | 512/512 | 512/512 |
| Adder, 512 patterns, **1 ns** each | 512/512 | **512/512** (Draft 1: 509/512) |
| Full circuit, 43 clocked vectors at 2 ns | pass | pass |

The full-circuit test has 43 vectors:

- the 20 from Draft 1;
- 7 from the single-input sweep (including 5+1 → 7+1, 11+13+1 → 9+13+1 and 9+5 → 11+5);
- 10 for the three input changes that failed first in Draft 2 (1+1 → 15+9, 1+1+1 → 11+13 and 1+5+1 → 11+13);
- 6 more for Draft 3 (11+14 → 5+1+1 and 7+15 → 1+5+1). With TSPC, Q falling is about 30 ps slower than Q rising, so changes where S3 has to fall became the critical ones.

The clock test therefore exercises the real critical path.

## Q6 / Q8: highest clock that still gives correct results (full circuit, 43 vectors)

| | Shortest period | Clock | Draft 2 (same check) |
|---|---|---|---|
| Schematic | 875 ps | **1.143 GHz** | 1008 ps, 992 MHz |
| Layout | 1000 ps | **1.000 GHz** | 1120 ps, 893 MHz |

Each limit is found to within 2 ps. A sum only counts as correct if every output bit is also a full logic level, within 10 % of 0 V or 1.8 V. That matters for TSPC: at 998 ps (layout) vector 38 (11+14 → 5+1+1) gives the right answer, but its S3 register output is stuck at 0.70 V for the whole cycle, because a dynamic node was only partly discharged. The static Draft 2 flip-flop never does this; its limits are the same under this rule.

Just below the limit, both versions fail on vector 38 (11+14 → 5+1+1, S3 falling late).

As a further check, `clock_limit_search.py` ran 37 of the slowest input changes from the full adder search on the clocked chip, 138 vectors in all: 874 ps (schematic) and 998 ps (layout), within 2 ps of the numbers above (`plots/clock_limit_search.txt`). The table gives the slower of the two tests.

## Q7: floor plan and pitches (`figures/Q7_floorplan.png`)

Every cell uses the same 136λ template, so flip-flops and adder cells share rows. The TSPC flip-flop is half as wide as Draft 2's, so all six top input registers now fit in one row: five rows, bottom to top:

| Row | Contents |
|---|---|
| 0 | output flip-flops RS0–RS3 |
| 1 | RC0 \| SUM \| RC4 |
| 2 | CLA \| RB3 |
| 3 | P/G \| RA3 |
| 4 | RA0 RA1 RA2 RB0 RB1 RB2 |

Power: GND bus on the left, VDD bus on the right, clock trunk on metal3 at the far left.

| Pitch | λ | µm |
|---|---|---|
| Vertical: row height | 136 | 12.24 |
| Vertical: row pitch (12λ gap) | 148 | 13.32 |
| Horizontal: generic gates, per input | 18 | 1.62 |
| Horizontal: P/G bit slice (XOR2 + NAND2 + NOR2) | 187 | 16.83 |
| Horizontal: flip-flop | 137 | 12.33 |

| Layout | Size (λ) | Area (µm²) |
|---|---|---|
| P/G block | 754 × 140 | 855 |
| CLA block | 801 × 142 | 921 |
| SUM block | 378 × 140 | 429 |
| Adder (3 rows) | 931 × 436 | 3,288 |
| Full circuit | 1116 × 732 | **6,617** (Draft 2: 9,010) |

## Q9: worst-case propagation delay

| Vector | Schematic | Layout |
|---|---|---|
| Handout vector: A = 1111, B = 0000, c0 toggling (worst: S1 rising when c0 falls) | 283.7 ps | **320.5 ps** |
| Draft 1's worst vector, 0 + 0 + 0 → 15 + 15 + 1 (slowest output S3) | 416.0 ps | 478.6 ps |
| Worst of all 4608 single-input transitions (5+1 → 7+1, S3 rising) | 591.8 ps | 684.3 ps |
| **Worst of every possible input change, 261,632 in all** (S3 rising) | **619.4 ps** (9+1+1 → 15+9) | **709.1 ps** (1+1+1 → 11+13) |

**True tpd,max = 709.1 ps (layout), 619.4 ps (schematic).** Here several inputs change at once, and that is slower than any single-input change.

An earlier version of these results gave 686 ps. It came from 2000 random pairs, which missed these vectors.

**How the full test works (`exhaustive_search.py`):**

1. With 9 inputs there are 512 input states, so 512 × 511 = 261,632 possible changes. All of them were run, on the schematic and the extracted layout side by side, with every output on the load inverter.
2. The vectors follow one long path through all the states, so each vector ends one change and starts the next. Each change appears exactly once.
3. Delay also depends slightly on what came before the start vector, because charge stays on the nodes inside transistor stacks. So the 300 slowest changes of each version were run again from a settled start and after 20 random earlier vectors. That raised the layout worst from 704.2 to 709.1 ps.

So every input change has been tested, but not with every possible history. Differences of a few ps aren't meaningful.

Worst of all 261,632 changes, per output:

| Output | Edge | Schematic (ps) | Layout (ps) |
|---|---|---|---|
| S0 | rising / falling | 340.3 / 292.5 | 337.6 / 309.3 |
| S1 | rising / falling | 376.4 / 358.5 | 429.5 / 402.9 |
| S2 | rising / falling | 555.8 / 592.7 | 638.4 / 660.3 |
| S3 | rising / falling | **619.4** / 601.6 | **709.1** / 682.4 |
| C4 | rising / falling | 442.7 / 436.2 | 496.3 / 496.8 |

## Q10: fmax = 1 / (tpd,max + tsetup + thold), post-layout

**fmax = 1 / (709.1 + 77.9 + 21.3) ps = 1 / 808.3 ps = 1.237 GHz**, using the true worst tpd,max of the adder (unchanged from Draft 2) and the TSPC flip-flop's setup and hold.

The worst-case vector (layout) is 1+1+1 → 11+13+0, S3 rising:

| | A (a3..a0) | B (b3..b0) | c0 | c4 s3..s0 |
|---|---|---|---|---|
| Before | 0001 (1) | 0001 (1) | 1 | 0 0011 (3) |
| After | 1011 (11) | 1101 (13) | 0 | 1 1000 (24) |

| tpd,max used | fmax |
|---|---|
| **True worst case, post-layout, 709.1 ps** | 1 / (709.1 + 77.9 + 21.3) ps = 1 / 808.3 ps = **1.237 GHz** |
| True worst case, schematic, 619.4 ps | 1 / (619.4 + 68.3 + 19.7) ps = 1 / 707.4 ps = 1.414 GHz |
| Handout vector only, 320.5 ps | 1 / (320.5 + 77.9 + 21.3) ps = 1 / 419.7 ps = 2.38 GHz (overestimates, not the slowest case) |

The formula value is 1.5 % below Draft 2's 1.256 GHz, because setup + hold went from 87.0 to 99.2 ps. The formula leaves out clock-to-Q, though, and TSPC's clock-to-Q is 100 ps shorter, so the measured full-chip clock goes up from 893 MHz to 1.000 GHz.

## Q11: power and PDP, post-layout

P_avg = VDD × average supply current (18 cycles for the adder, 20 for the full circuit), with a new test vector every cycle (the 20 vectors of Draft 1). The load inverters are on a separate supply. For the full circuit, the power drawn from the clock source is added: TSPC takes the clock straight into its gates, while Draft 2's flip-flops buffered it inside the cell, so leaving it out would favour Draft 3.

| Case | P_avg | PDP / energy |
|---|---|---|
| **Adder at the Q10 fmax, 1.237 GHz (T = 808.3 ps)** | **1.659 mW** | 1.659 mW × 709.1 ps = **1.176 pJ** |
| Adder at 1 GHz (for comparison with Draft 1) | 1.34 mW | 1.34 mW × 709 ps = 0.95 pJ |
| Full circuit at its clock limit, 1.000 GHz (T = 1.0 ns) | 3.02 + 0.10 (clock) = 3.12 mW | energy per cycle = 3.12 pJ |
| Full circuit at T = 1.12 ns (Draft 2's limit) | 2.68 + 0.09 = 2.77 mW | Draft 2: 4.55 + 0.08 = 4.64 mW |
| Full circuit at T = 1.54 ns (Draft 1's limit) | 1.93 + 0.07 = 2.00 mW | Draft 2: 3.29 + 0.06 = 3.35 mW |

Schematic values: adder at its own fmax, 1.414 GHz (T = 707.4 ps), 1.746 mW (PDP 1.081 pJ); full circuit at 1.0 ns 2.55 + 0.10 = 2.65 mW, at 1.12 ns 2.36 mW, at 1.54 ns 1.71 mW.

## Sizing study (done in Draft 2, why unit sizing was kept)

`size_opt.py` searches gate sizes. Each group of identical gates gets one multiplier S from {0.6, 0.8, 1, 2, 3}; the search uses greedy steps on the 60 slowest transitions and keeps the total gate area ≤ Draft 1's.

Best sizes found: the four NOR2 t-gates at 2× (each drives three gates), the level-1 NOR2 at 0.6×, and the level-2 and carry gates at 0.8×. All other groups stayed at 1×.

| | Unit sizes (adopted) | Sized |
|---|---|---|
| Worst single-input delay, schematic / layout | 591.8 / 684.3 ps | 561.2 / 645.0 ps (−5.7 %) |
| Full-chip clock limit, layout (older 27-vector test) | 1109 ps (902 MHz) | 1094 ps (914 MHz) (+1.4 %) |
| Total gate area (Σ W·L) | 79.1 µm² | 80.5 µm² |
| Layout area, adder / full circuit | 3,288 / 9,010 µm² | 3,786 / 9,908 µm² (+15 % / +10 %) |
| Area × delay, adder (layout) | 2,250 µm²·ns | 2,442 µm²·ns |

This study was run before the full search, so both columns use the older tests: single-input delays and the 27-vector clock test. The comparison is still like for like, but these numbers differ from the final ones above.

The 0.6×/0.8× gates have narrower transistors but the same cell width, because the cell width is set by the input pitch. The 2× gates need two whole cells. So the layout pays for the upsizing and gets nothing back from the downsizing. Net result: 1.4 % faster clock for 10 % more chip area. Unit sizing has the better area × delay and is simpler, so it was kept. Logical effort predicts this: every gate here drives only 1–3 small gates, so the best sizes are close to unit. The sized design and its numbers are kept in `spice/sizes_sized_study.json` and `plots/*_sized_study.*`.
