* dff_tspc_opt: schematic netlist (pre-layout)
* dff_tspc_opt: TSPC positive-edge flip-flop, optimised stack order and widths
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt dff_tspc_opt d clk q vdd gnd
Ms0p1 s0xp1 clk vdd vdd CMOSP W=2.7000e-06 L=1.8000e-07 AS=1.4580e-12 PS=6.4800e-06 AD=7.2900e-13 PD=5.9400e-06
Ms0p2 a d s0xp1 vdd CMOSP W=2.7000e-06 L=1.8000e-07 AS=7.2900e-13 PS=5.9400e-06 AD=1.4580e-12 PD=6.4800e-06
Ms0n1 a d gnd gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
Ms1p1 b clk vdd vdd CMOSP W=5.4000e-07 L=1.8000e-07 AS=2.9160e-13 PS=2.1600e-06 AD=2.9160e-13 PD=2.1600e-06
Ms1n1 b a s1xn1 gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=4.8600e-13 PS=4.1400e-06 AD=9.7200e-13 PD=4.6800e-06
Ms1n2 s1xn1 clk gnd gnd CMOSN W=2.5200e-06 L=1.8000e-07 AS=1.3608e-12 PS=6.1200e-06 AD=6.8040e-13 PD=5.5800e-06
Ms2p1 qb b vdd vdd CMOSP W=2.7000e-06 L=1.8000e-07 AS=1.4580e-12 PS=6.4800e-06 AD=1.4580e-12 PD=6.4800e-06
Ms2n1 qb clk s2xn1 gnd CMOSN W=2.2500e-06 L=1.8000e-07 AS=6.0750e-13 PS=5.0400e-06 AD=1.2150e-12 PD=5.5800e-06
Ms2n2 s2xn1 b gnd gnd CMOSN W=1.9800e-06 L=1.8000e-07 AS=1.0692e-12 PS=5.0400e-06 AD=5.3460e-13 PD=4.5000e-06
Ms3p1 q qb vdd vdd CMOSP W=2.7000e-06 L=1.8000e-07 AS=1.4580e-12 PS=6.4800e-06 AD=1.4580e-12 PD=6.4800e-06
Ms3n1 q qb gnd gnd CMOSN W=2.9700e-06 L=1.8000e-07 AS=1.6038e-12 PS=7.0200e-06 AD=1.6038e-12 PD=7.0200e-06
.ends dff_tspc_opt
