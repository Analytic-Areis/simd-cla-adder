#!/bin/sh
# wait for both parts, then the figures that depend on the new results, then the report
P1=/Users/bhargav_vemparala/Documents/Academics/Semester-3/VLSI_CP/draft7/4-bit-Carry-Lookahead-Adder/MAGIC/generator
P2=/Users/bhargav_vemparala/Documents/Academics/Semester-3/VLSI_CP/draft7/8-bit-SIMD-Reconfigurable-Adder/MAGIC/generator
until grep -q MEASURE_DONE $P1/results/final/run_measure.out 2>/dev/null && grep -q REG_DONE $P2/results/run_reg.out 2>/dev/null; do sleep 60; done
export DISPLAY=:6 OMP_NUM_THREADS=1
cd $P2 && python3 simd.py gate > results/logs/gate_final.log 2>&1; echo "gate exit $?"
cd $P1/report && python3 figures.py dff > dff.log 2>&1; echo "dff figs exit $?"
python3 figures.py system > system.log 2>&1; echo "system figs exit $?"
cd $P1/cells && python3 -c "
import make_figures as M
from cellgen import config as cfg
from candidates import INPUTS, OUTPUTS
from final_flow import final_design
from postlayout import ExtractedCell
l, s, f, t = final_design()
ext = ExtractedCell(cfg.PART1 / 'layout' / 'integrated' / t / f'top_{t}.spice', 'final_post', INPUTS, OUTPUTS)
print('hint', M.fig_hint(ext)); print('worst', M.fig_worst(ext, t))
from dff import final_dff
M.fig_dff_sweep(final_dff().name); M.fig_timing_window()
" > $P1/report/mkfig.log 2>&1; echo "make_figures exit $?"
cd $P1/report && python3 build_report.py
echo FINISH_DONE
