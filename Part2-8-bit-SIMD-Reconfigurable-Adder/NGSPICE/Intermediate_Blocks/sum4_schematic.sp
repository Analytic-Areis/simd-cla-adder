* sum4: schematic netlist (pre-layout)
* xor_tg6_x1: transmission-gate XOR, carry on the gates, no output inverter
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt xor_tg6_x1 p pb c s vdd gnd
Ms0p1 cb c vdd vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Ms0n1 cb c gnd gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
Ms1n pb c s gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
Ms1p pb cb s vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Ms2n p cb s gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
Ms2p p c s vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
.ends xor_tg6_x1
* sum4
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt sum4 c0 c1 c2 c3 p0 p0b p1 p1b p2 p2b p3 p3b s0 s1 s2 s3 vdd gnd
Xx0 p0 p0b c0 s0 vdd gnd xor_tg6_x1
Xx1 p1 p1b c1 s1 vdd gnd xor_tg6_x1
Xx2 p2 p2b c2 s2 vdd gnd xor_tg6_x1
Xx3 p3 p3b c3 s3 vdd gnd xor_tg6_x1
.ends sum4
