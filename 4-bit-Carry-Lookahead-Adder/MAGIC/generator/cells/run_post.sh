#!/bin/bash
# Draft 2, Part I post-layout runs on the layouts already checked. Two lanes share the 10 cores.
# Worst case: every ordered pair of the 512 input states (261,632 changes), one Euler tour cut into
# pieces of 1000 changes, 1 ns per state, both netlists; then the 300 slowest of each re-run from a
# settled start and after random 20-state histories; then the clocked test with the slowest changes.
L=../results/final/logs
S=../results/final/full_multi_sweep
mkdir -p $L $S
export OMP_NUM_THREADS=1
run() { name=$1; shift; "$@" > $L/$name.log 2>&1; echo "$(date +%H:%M) $name exit $?"; }
(
  run post_unit python3 final_flow.py post_unit
  run worst_rerun python3 final_flow.py worst_rerun
  run resistance python3 resistance_bound.py unit_C4_tg6 7.7
  run sweep_post python3 full_sweep/sweep.py post $S/post 1000 1.0 0 10
  run recheck_post python3 full_sweep/recheck.py post $S/post 300 3
) &
(
  run sch_final python3 final_flow.py sch_final
  run dff_post python3 final_flow.py dff_post
  run functional python3 final_flow.py functional
  run blocks python3 final_flow.py blocks
  run sweep_sch python3 full_sweep/sweep.py sch $S/sch 1000 1.0 0 10
  run recheck_sch python3 full_sweep/recheck.py sch $S/sch 300 3
) &
wait
run system python3 final_flow.py system
LIM=$(python3 -c "import json;print(json.load(open('../results/final/system.json'))['postlayout']['min_period_ps'])")
LO=$(python3 -c "print(round(($LIM-60)/5)*5)"); HI=$(python3 -c "print(round(($LIM+45)/5)*5)")
run clock python3 full_sweep/clock.py $S/post $LO $HI 5
run course_check python3 full_sweep/course_check.py
run power python3 final_flow.py power
run schematic_power python3 final_flow.py schematic_power
echo PART1_POST_DONE
