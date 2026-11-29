#!/bin/bash
# Registered Part II (draft 6): clocked tests (bisection + 5 ps grid) and power for the registered baseline and SIMD
# adders (results/reg_freq.json), the same for the SIMD adder without the SIMD_MODE flip-flop (results/reg_variant.json).
# Post-layout netlists drop the clock wiring capacitance (each row gets the clock directly). About 30-40 minutes.
# Run run_measure.sh first: the clocked test set uses the slowest changes of its worst-case search.
export OMP_NUM_THREADS=1 DISPLAY=:6
mkdir -p results/logs
python3 simd.py reg_freq post sch > results/logs/reg_freq.log 2>&1; echo "$(date +%H:%M) reg_freq exit $?"
python3 simd.py reg_variant post sch > results/logs/reg_variant.log 2>&1; echo "$(date +%H:%M) reg_variant exit $?"
echo REG_DONE
