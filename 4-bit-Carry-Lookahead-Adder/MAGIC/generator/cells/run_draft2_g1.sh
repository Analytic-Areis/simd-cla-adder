#!/bin/bash
# Draft2 group 1: flip-flop then registered circuit, blocks and resistance bound side by side.
L=../results/final/logs
export OMP_NUM_THREADS=1
( python3 final_flow.py dff_unit > $L/d2_dff.log 2>&1 && python3 final_flow.py system > $L/d2_system.log 2>&1; echo "dff+system exit $?" ) &
( python3 final_flow.py blocks > $L/d2_blocks.log 2>&1; echo "blocks exit $?" ) &
( python3 resistance_bound.py unit_C4_aoi22 7.7 > $L/d2_resistance.log 2>&1; echo "resistance exit $?" ) &
( python3 final_flow.py functional > $L/d2_functional.log 2>&1; echo "functional exit $?" ) &
wait
echo D2_GROUP1_DONE
