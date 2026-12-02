#!/bin/bash
# Draft 5 measurements on the checked layout. Two lanes share the cores; logs in results/final/logs.
# Adder: every single-input change (all arcs) and every ordered pair of the 512 input states (full sweep),
# schematic and extracted; the slowest changes re-run; flip-flop timing; then the clocked registered circuit.
L=../results/final/logs
S=../results/final/full_multi_sweep
mkdir -p $L $S
export OMP_NUM_THREADS=1
run() { name=$1; shift; "$@" > $L/$name.log 2>&1; echo "$(date +%H:%M) $name exit $?"; }
run prep python3 prep_measure.py prep
(
  run post_unit python3 final_flow.py post_unit
  run worst_rerun python3 final_flow.py worst_rerun
  run sweep_post python3 full_sweep/sweep.py post $S/post 1000 1.0 0 5
  run recheck_post python3 full_sweep/recheck.py post $S/post 300 3
) &
(
  run sch_final python3 final_flow.py sch_final
  run dff python3 prep_measure.py dff
  run functional python3 final_flow.py functional
  run sweep_sch python3 full_sweep/sweep.py sch $S/sch 1000 1.0 0 5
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
echo MEASURE_DONE
