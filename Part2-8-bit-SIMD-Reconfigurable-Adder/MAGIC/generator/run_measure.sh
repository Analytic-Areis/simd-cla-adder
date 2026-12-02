#!/bin/bash
# Part II measurements on the checked draft 6 layouts (magic/layout6_p2.py). Logs in results/logs. About 35 minutes.
L=results/logs
mkdir -p $L
export OMP_NUM_THREADS=1
run() { name=$1; shift; "$@" > $L/$name.log 2>&1; echo "$(date +%H:%M) $name exit $?"; }
run gate python3 simd.py gate
for v in post sch; do
  run search_base_m0_$v python3 simd.py search base 0 $v
  run search_simd_m0_$v python3 simd.py search simd 0 $v
  run search_simd_m1_$v python3 simd.py search simd 1 $v
done
run penalty python3 simd.py penalty
run settle python3 simd.py settle $(seq 900 50 2400)
COMMON=$(python3 -c "
import json
rows = json.load(open('results/settle.json'))
ps = sorted({r['period_ps'] for r in rows})
ok = [p for p in ps if all(r['errors'] == 0 for r in rows if r['period_ps'] >= p)]
print(min(ok))")
echo "common settle period $COMMON"
run power python3 simd.py power $COMMON
run waves python3 simd.py waves
run summary python3 simd.py summary
echo PART2_DONE
