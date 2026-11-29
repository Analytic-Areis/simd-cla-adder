# Part I comparison tables — Draft 3

**Part 0** compares Draft 2 with Draft 3 (the only change is the flip-flop). **Part A** compares Draft 1 with Draft 2, to show what the first optimization achieved. **Part B** is the pre-layout vs post-layout comparison that Q8 asks for, now for Draft 3 where the flip-flop matters.

## Part 0: Draft 2 vs Draft 3 (post-layout unless noted)

| Metric | Draft 2 (TG master-slave, 22T) | Draft 3 (TSPC, 11T) | Change |
|---|---|---|---|
| Flip-flop transistors | 22 | 11 | −50 % |
| Flip-flop cell | 276 × 140 λ = 313 µm² | 143 × 140 λ = 162 µm² | −48 % |
| Clock-to-Q, Q↑ / Q↓ | 237.1 / 215.5 ps | 105.3 / 137.1 ps | worst edge −42 % |
| Setup / hold | 30.3 / 56.7 ps | 77.9 / 21.3 ps | setup + hold 87.0 → 99.2 ps |
| Setup + clock-to-Q (what each clock period pays) | 267.4 ps | 215.0 ps | −19.6 % |
| Full-chip clock limit, layout | 1120 ps, 893 MHz | 1000 ps, **1.000 GHz** | **+12.0 %** |
| Full-chip clock limit, schematic | 1008 ps, 992 MHz | 875 ps, 1.143 GHz | +15.2 % |
| Q10 formula fmax (true worst tpd = 709.1 ps) | 1.256 GHz | 1.237 GHz | −1.5 % (setup + hold larger) |
| Full-chip power at the same clock, T = 1.12 ns (chip + clock source) | 4.64 mW | 2.77 mW | **−40.3 %** |
| Full-chip power at T = 1.54 ns (chip + clock source) | 3.35 mW | 2.00 mW | −40.3 % |
| Full-chip energy per cycle, each at its own limit | 5.19 pJ (4.64 mW × 1.12 ns) | 3.12 pJ (3.12 mW × 1.0 ns) | −39.9 % |
| Full-chip layout area | 1264 × 880 λ = 9,010 µm² (6 rows) | 1116 × 732 λ = 6,617 µm² (5 rows) | **−26.6 %** |
| Full-chip transistors | 506 | 352 | −30.4 % |
| Full-chip extracted capacitance | 1,001 fF | 638 fF | −36.3 % |
| Area × clock period, full circuit | 10,091 µm²·ns | 6,617 µm²·ns | −34.4 % |
| Adder (all its results, Q3/Q5/Q9) | | | unchanged |

**Why Draft 3 is faster even though setup is longer:** the clock period has to cover clock-to-Q + adder delay + setup. TSPC's clock-to-Q is about 100 ps shorter and its setup only 48 ps longer, so the period shrinks by about 50 ps; the wiring changes from the smaller floor plan give the rest.

**What it costs:** TSPC has dynamic nodes. It needs a running clock with reasonably sharp edges, and when data arrives just too late it can leave an output at a weak level (0.70 V at 998 ps) instead of a clean wrong value. The clock limit above is therefore measured with a full-logic-level check. Its output also glitches slightly at each rising edge (0.03 V after layout), which is why its last-stage NMOS are kept at 1×.

**Conditions** (both drafts):

- ngspice with `TSMC_180nm.txt`, VDD = 1.8 V, delays measured 50 % → 50 %, every output on the handout's 20λ/10λ load inverter.
- Draft 1's numbers come from `../part1_draft1`. Draft 1's clock limit and its power at 1 GHz were re-measured here with exactly the same test benches as Draft 2.
- Draft 2's true worst delay comes from testing all 261,632 input changes. Draft 1 did not get that test: its 1054.4 ps comes from its own single-input sweep and its generate-path vector. A full search could only raise Draft 1's number, so Draft 2's improvement is at least what the tables show.
- Areas are MAGIC bounding boxes for both drafts. That's why Draft 1's adder shows 4,080 µm² here, against 4,053 µm² in its own tables, which measured only the cells.

## Part A: Draft 1 vs Draft 2

### Speed (post-layout, unless noted)

| Metric | Draft 1 | Draft 2 | Change |
|---|---|---|---|
| Worst of all 4608 single-input transitions | 937.7 ps | 684.3 ps | **−27.0 %** |
| True worst found, tpd,max | 1054.4 ps (g path) | 709.1 ps (1+1+1 → 11+13) | **−32.7 %** |
| Handout vector (A = 1111, B = 0000, c0 toggling), Q9 | 453.0 ps | 320.5 ps | **−29.2 %** |
| Draft 1's worst vector (0 + 0 + 0 → 15 + 15 + 1) | 1054.4 ps | 478.6 ps | −54.6 % |
| Shortest working clock, full circuit (same 37 vectors) | 1530 ps | 1120 ps | −26.8 % |
| Maximum working clock, full circuit | 654 MHz | **893 MHz** | **+36.6 %** |
| Same, schematic | 748 MHz | 992 MHz | +32.6 % |
| Course-formula fmax, handout vector (Q10) | 1.826 GHz | 2.454 GHz | +34.4 % |
| Course-formula fmax, true tpd,max | 0.870 GHz | 1.256 GHz | +44.4 % |

### Flip-flop (post-layout)

| Metric | Draft 1 (24T) | Draft 2 (22T) | Change |
|---|---|---|---|
| Clock-to-Q, worst edge | 280.2 ps (Q↓) | 237.1 ps (Q↑) | −15.4 % |
| Setup time | 100.8 ps | 30.3 ps | **−69.9 %** |
| Hold time | −6.2 ps | +56.7 ps | worse, but safe: the shortest path is > 250 ps |
| Setup + clock-to-Q (what the clock period pays) | 381.0 ps | 267.4 ps | −29.8 % |
| Area | 333 µm² | 313 µm² | −6.0 % |

### Power and energy (post-layout, same 20-vector stimulus)

| Metric | Draft 1 | Draft 2 | Change |
|---|---|---|---|
| Adder power at the same clock, 1 GHz | 1.647 mW | 1.342 mW | **−18.5 %** |
| Full-circuit power at the same clock, 1.54 ns | 3.65 mW | 3.29 mW | −9.9 % |
| Full-circuit energy per clock cycle, each at its own clock limit | 5.62 pJ (3.65 mW × 1.54 ns) | 5.10 pJ (4.55 mW × 1.12 ns) | −9.3 % |
| PDP, handout definition (adder at its Q10 fmax × handout tpd) | 1.276 pJ (2.82 mW × 453 ps) | 1.022 pJ (3.19 mW × 320.5 ps) | **−19.9 %** |
| PDP at its Q10 fmax × true tpd,max | 1.52 pJ (1.44 mW × 1054 ps) | 1.194 pJ (1.684 mW × 709.1 ps) | −21.4 % |
| PDP at 1 GHz × true tpd,max | 1.737 pJ | 0.952 pJ | −45.2 % |

### Area and size

| Metric | Draft 1 | Draft 2 | Change |
|---|---|---|---|
| Adder layout area | 4,080 µm² (848 × 594 λ) | 3,288 µm² (931 × 436 λ) | **−19.4 %** |
| Full-circuit layout area | 13,595 µm² (1617 × 1038 λ) | 9,010 µm² (1264 × 880 λ) | **−33.7 %** |
| P/G block | 762 µm² | 855 µm² | +12.2 % (one NOR2 per bit added) |
| Carry (CLA) block | 1,796 µm² | 921 µm² | −48.7 % |
| Sum block | 747 µm² | 429 µm² | −42.6 % |
| Transistors, adder / full circuit | 176 / 512 | 198 / 506 | +22 / −6 |
| Total transistor width, adder | 484.2 µm | 439.2 µm | −9.3 % |
| Extracted capacitance, adder / full circuit | 408 / 1,024 fF | 292 / 1,001 fF | −28.4 % / −2.2 % |
| Area × delay, adder (area × tpd,max) | 4,302 µm²·ns | 2,332 µm²·ns | **−45.8 %** |
| Area × clock period, full circuit | 20,800 µm²·ns | 10,091 µm²·ns | −51.5 % |

### Where the improvement comes from

| Change | Effect |
|---|---|
| Tree of 2-input AOI/OAI gates in place of one 5-high complex gate per carry | No more self-loaded giant gate: the generate path drops from 1054 to 479 ps. The CLA block halves in area, because no 294λ-tall row is needed. |
| t = a + b (NOR2) for the carries; XOR p only feeds the sum | The slow XOR leaves the carry path, and p only drives one gate, so the a → s0 path drops from 524 to 322 ps. |
| c0 passes through at most an inverter and one gate per carry | Handout vector 453 → 320 ps. |
| Flip-flop without input inverter, Q from the slave node through one inverter | Setup + clock-to-Q drops by 114 ps, which cuts the clock period directly. |
| One row height for every cell; flip-flops share rows with logic | Full chip −34 % area. |
| Smaller gates, fewer and shorter internal wires | Adder capacitance −28 %, power at the same clock −19 %. |

## Part B: Draft 3, pre-layout vs post-layout (Q8)

Rows marked * are the same as Draft 2 (adder-only results).

### Overall

| Metric | Pre-layout | Post-layout | Change |
|---|---|---|---|
| Worst single-input delay (S3 rising, a1: 5+1 → 7+1) | 591.83 ps | 684.34 ps | +15.6 % |
| True tpd,max (all 261,632 input changes) | 619.4 ps | 709.1 ps | +14.5 % |
| Handout vector worst | 283.7 ps | 320.5 ps | +13.0 % |
| Shortest working clock period (full circuit) | 875 ps | 1000 ps | +14.3 % |
| Maximum working frequency | 1.143 GHz | 1.000 GHz | −12.5 % |
| Course-formula fmax, handout vector | 2.690 GHz | 2.383 GHz | −11.4 % |
| Course-formula fmax, true tpd,max | 1.414 GHz | 1.237 GHz | −12.5 % |
| Adder power at its Q10 fmax, true worst (T = 707.4 / 808.3 ps) | 1.746 mW | 1.659 mW | |
| PDP at the Q10 fmax × true worst tpd | 1.081 pJ | 1.176 pJ | +8.8 % |
| Adder power at 1 GHz | 1.237 mW | 1.342 mW | +8.5 % |
| Full-circuit power at T = 1.0 ns, chip + clock source | 2.65 mW | 3.12 mW | +17.7 % |
| Extracted capacitance, adder / full circuit | not modelled | 292 / 638 fF | n/a |
| Area, adder / full circuit | no layout | 3,288 / 6,617 µm² | n/a |

\*fmax = 1 / (tpd + tsetup + thold), with the flip-flop's own setup and hold for each column (pre: 29.9 / 49.5 ps; post: 30.3 / 56.7 ps).

### Delay per output (worst over all 4608 single-input transitions)

The worst over all 261,632 input changes is in `RESULTS.md`, under Q9.

| Output | Edge | Pre-layout (ps) | Post-layout (ps) | Change |
|---|---|---|---|---|
| S0 | tpLH | 340.29 | 321.96 | −5.4 % |
| S0 | tpHL | 284.18 | 290.52 | +2.2 % |
| S1 | tpLH | 355.34 | 415.14 | +16.8 % |
| S1 | tpHL | 336.22 | 383.20 | +14.0 % |
| S2 | tpLH | 520.84 | 606.41 | +16.4 % |
| S2 | tpHL | 579.18 | 648.79 | +12.0 % |
| S3 | tpLH | 591.83 | 684.34 | +15.6 % |
| S3 | tpHL | 564.22 | 652.45 | +15.6 % |
| C4 | tpLH | 437.68 | 490.27 | +12.0 % |
| C4 | tpHL | 405.75 | 469.67 | +15.8 % |

### Flip-flop

| Metric | Pre-layout (ps) | Post-layout (ps) | Change |
|---|---|---|---|
| Clock to Q, Q rising | 91.5 | 105.3 | +15.1 % |
| Clock to Q, Q falling | 121.4 | 137.1 | +12.9 % |
| Setup | 68.3 | 77.9 | +14.1 % |
| Hold | 19.7 | 21.3 | +1.6 ps |

### Each block on its own (slower of tpLH / tpHL, all single-input transitions of that block)

| Block | Transistors | Layout area (µm²) | Pre-layout (ps) | Post-layout (ps) | Change |
|---|---|---|---|---|---|
| P/G block (p, g′, t′ for 4 bits) | 80 | 855 | 146.94 (p, XOR) | 150.90 | +2.7 % |
| CLA block (c1, c2′, c3, c4) | 70 | 921 | 344.60 (c4, g3 path) | 380.37 | +10.4 % |
| Sum block | 48 | 429 | 146.94 | 150.89 | +2.7 % |
| Whole adder | 198 | 3,288 | 591.83 | 684.34 | +15.6 % |
| Flip-flop | 22 | 313 | see table above | see table above | |

### How to read these

- **The whole adder slows more (+16 %) than its blocks (+3 to +10 %).** In the full adder, the wires between the three rows (P/G → CLA → SUM) add about 70 fF of the adder's 292 fF.
- **S0 rising gets faster after layout (−5 %).** In the schematic, every transistor gets its own full source/drain area. In the layout, neighbouring transistors share diffusion, so the real junction capacitance is smaller. Draft 1 showed the same effect.
- **The full circuit's power rises more (+18 %) than the adder's (+5 %).** The full circuit adds 14 flip-flops, the clock network and the long metal3/metal4 wiring between rows, all switching every cycle.
- **Precision:** delays use a 2 ps step and depend slightly on the previous input state, so differences of a few ps aren't meaningful.
- **Raw data:**
  - `plots/transitions_*.json`: worst delay per output and edge, with the transition that caused it.
  - `plots/transition_sweep_log*.txt` and `plots/multi_input_search.txt`.
  - `plots/exhaustive_search.txt` and `.json`: the search of all 261,632 input changes.
  - `plots/clock_limit_search.txt`: the slowest of those on the clocked chip.
  - `plots/eval_*.txt`: the design-candidate scores (Draft 1, candidate B, candidate C = the adopted design, and the sized study).
