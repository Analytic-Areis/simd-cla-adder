# Part I figures (ngspice) — Draft 3

The ngspice figures are made by `part1_draft2/spice/make_figures.py`, which exports each plot straight from ngspice; every plot carries the `curplottitle`. The floor plan is drawn by `part1_draft2/magic/floorplan.py` from the real cell placement. Each figure is saved as a PNG (for the report) and an SVG (vector). Regenerate with:

```
cd part1_draft2/spice && python3 make_figures.py
cd ../magic && python3 floorplan.py
```

Stacked plots offset each signal by +2 V, so a trace sitting at "+2" is logic 0 and one at "+3.8" is logic 1. In the schematic-vs-layout plots, `_s` is the schematic and `_e` (or `qe`) is the extracted layout.

**ngspice window screenshots** are in `ngspice/` (23 images, Draft 3, taken 11 Nov 2026). They show the same plots as the table below, as real ngspice windows with the required title in the window's title bar, under the same file names.

**MAGIC window screenshots** are in `magic/` (every one showing DRC=0): the eight cells (`Q5_*`, with `Q5_dff` the new TSPC cell), `pg4`, `cla4`, `sum4` and `adder4` as cell view and expanded view (identical to Draft 2), and the new 5-row `Q7_full_floorplan` and `Q8_full_expanded`.

| Figure | Question | What it shows |
|---|---|---|
| Q3_cells | Q3 | NAND2, NOR2, AOI21, OAI21, XOR2, XNOR2 for all inputs CBA = 000 … 111 |
| Q3_dff | Q3 | TSPC flip-flop: Q changes only at rising CLK edges and ignores the short D glitch at about 12.4 ns |
| Q3_adder_first64 | Q3 | Adder, first 64 of the 512 input patterns |
| Q4_setup_pass_tsu80ps | Q4 | TSPC: D falls 80 ps before the edge: Q picks it up |
| Q4_setup_fail_tsu40ps | Q4 | D falls 40 ps before the edge: Q misses it (setup violated) |
| Q4_hold_pass_th100ps | Q4 | D changes 100 ps after the edge: Q keeps the right value |
| Q4_hold_fail_th0ps | Q4 | D changes right at the edge: Q takes the wrong value (hold violated) |
| Q5_cells_sch_vs_layout | Q5 | INV, NAND2, NOR2, AOI21, OAI21, XOR2, XNOR2: schematic vs layout overlaid |
| Q5_dff_sch_vs_layout | Q5 | Flip-flop Q, schematic (q) vs layout (qe) |
| Q5_pg4 / cla4 / sum4_sch_vs_layout | Q3, Q5 | Each block, schematic vs layout overlaid |
| Q6_full_schematic_T2ns | Q6 | Full circuit (schematic) at 2 ns: all 43 registered sums correct |
| Q6_full_schematic_T875ps | Q6 | Full circuit (schematic) at 875 ps, its fastest working clock (1.143 GHz) |
| Q7_floorplan | Q7 | Floor plan of the full layout: five 136λ rows, with the pitches |
| Q8_full_postlayout_T2ns | Q8 | Full circuit (post-layout) at 2 ns: all correct |
| Q9_worstcase_schematic | Q9 | A = 1111, B = 0000, c0 toggling: schematic (tpd = 283.7 ps) |
| Q9_worstcase_postlayout | Q9 | Same vector, post-layout (tpd = 320.5 ps) |
| Q9_gpath_postlayout | Q9 (extra) | 0 + 0 → 15 + 15 + 1 (Draft 1's worst vector): now S3 = 416 ps (schematic) vs 479 ps (layout) |
| Q10_T1000ps_pass | Q10 | Post-layout full circuit at 1.0 ns (1.000 GHz): all 43 vectors correct, full logic levels |
| Q10_T1000ps_pass_zoom | Q10 | Zoom on vector 38 (11+14 → 5+1+1, the critical transition) at 1.0 ns: so3 falls cleanly, sum = 7 |
| Q10_T998ps_fail_zoom | Q10 | Same at 0.998 ns: the value is right but so3 sits at 0.70 V for the whole cycle, a weak level (fails) |
| Q11_adder_supply_current | Q11 | Adder supply current at the Q10 fmax, 1.237 GHz (T = 808.3 ps), post-layout |
| Q11_full_supply_current | Q11 | Full-circuit supply current at its clock limit (T = 1.0 ns), post-layout |
