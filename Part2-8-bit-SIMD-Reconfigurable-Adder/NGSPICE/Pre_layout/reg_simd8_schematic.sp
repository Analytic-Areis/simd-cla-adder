* reg_simd8: schematic netlist (pre-layout)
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
* inv_x1: inverter
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt inv_x1 a y vdd gnd
Mp1 y a vdd vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn1 y a gnd gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
.ends inv_x1
* oai21_x1: NOT((a + b) c)
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt oai21_x1 a b c y vdd gnd
Mp1 xp1 a vdd vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=9.7200e-13 PD=7.7400e-06
Mp2 y b xp1 vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=9.7200e-13 PS=7.7400e-06 AD=1.9440e-12 PD=8.2800e-06
Mp3 y c vdd vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn1 y a xn1 gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn2 y b xn1 gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn3 xn1 c gnd gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
.ends oai21_x1
* oai21_fn_x1: NOT((a + b) c)
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt oai21_fn_x1 a b c y vdd gnd
Mp1 xp1 a vdd vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=9.7200e-13 PD=7.7400e-06
Mp2 y b xp1 vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=9.7200e-13 PS=7.7400e-06 AD=1.9440e-12 PD=8.2800e-06
Mp3 y c vdd vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn1 y c xn1 gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn2 xn1 a gnd gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn3 xn1 b gnd gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
.ends oai21_fn_x1
* nor2_x1: 2-input NOR
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt nor2_x1 i0 i1 y vdd gnd
Mp1 xp1 i0 vdd vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=9.7200e-13 PD=7.7400e-06
Mp2 y i1 xp1 vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=9.7200e-13 PS=7.7400e-06 AD=1.9440e-12 PD=8.2800e-06
Mn1 y i0 gnd gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
Mn2 y i1 gnd gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
.ends nor2_x1
* aoi21_fnp_x1: NOT(a b + c)
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt aoi21_fnp_x1 a b c y vdd gnd
Mp1 xp1 c vdd vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=1.9440e-12 PD=8.2800e-06
Mp2 y a xp1 vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=1.9440e-12 PD=8.2800e-06
Mp3 y b xp1 vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=1.9440e-12 PD=8.2800e-06
Mn1 y b xn1 gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=4.8600e-13 PS=4.1400e-06 AD=9.7200e-13 PD=4.6800e-06
Mn2 xn1 a gnd gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=4.8600e-13 PD=4.1400e-06
Mn3 y c gnd gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
.ends aoi21_fnp_x1
* nand2_x1: 2-input NAND
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt nand2_x1 i0 i1 y vdd gnd
Mp1 y i0 vdd vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mp2 y i1 vdd vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn1 y i0 xn1 gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=4.8600e-13 PS=4.1400e-06 AD=9.7200e-13 PD=4.6800e-06
Mn2 xn1 i1 gnd gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=4.8600e-13 PD=4.1400e-06
.ends nand2_x1
* oai21_fnp_x1: NOT((a + b) c)
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt oai21_fnp_x1 a b c y vdd gnd
Mp1 xp1 b vdd vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=9.7200e-13 PD=7.7400e-06
Mp2 y a xp1 vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=9.7200e-13 PS=7.7400e-06 AD=1.9440e-12 PD=8.2800e-06
Mp3 y c vdd vdd CMOSP W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn1 y c xn1 gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn2 xn1 a gnd gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
Mn3 xn1 b gnd gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=9.7200e-13 PD=4.6800e-06
.ends oai21_fnp_x1
* aoi21_x1: NOT(a b + c)
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt aoi21_x1 a b c y vdd gnd
Mp1 xp1 a vdd vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=1.9440e-12 PD=8.2800e-06
Mp2 xp1 b vdd vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=1.9440e-12 PD=8.2800e-06
Mp3 y c xp1 vdd CMOSP W=3.6000e-06 L=1.8000e-07 AS=1.9440e-12 PS=8.2800e-06 AD=1.9440e-12 PD=8.2800e-06
Mn1 y a xn1 gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=4.8600e-13 PS=4.1400e-06 AD=9.7200e-13 PD=4.6800e-06
Mn2 xn1 b gnd gnd CMOSN W=1.8000e-06 L=1.8000e-07 AS=9.7200e-13 PS=4.6800e-06 AD=4.8600e-13 PD=4.1400e-06
Mn3 y c gnd gnd CMOSN W=9.0000e-07 L=1.8000e-07 AS=4.8600e-13 PS=2.8800e-06 AD=4.8600e-13 PD=2.8800e-06
.ends aoi21_x1
* reg_simd8: registered simd 8-bit adder
* GENERATED from part1/cells/library.py. Do not edit by hand.
.subckt reg_simd8 d_a0 d_a1 d_a2 d_a3 d_a4 d_a5 d_a6 d_a7 d_b0 d_b1 d_b2 d_b3 d_b4 d_b5 d_b6 d_b7 d_c0 clk_r0 clk_r1 clk_r2 clk_r3 clk_r4 clk_r5 clk_r6 clk_r8 clk_r9 clk_r10 d_mode q_s0 q_s1 q_s2 q_s3 q_s4 q_s5 q_s6 q_s7 q_c8 q_c4lo vdd gnd
Xfo_s0 s0 clk_r0 q_s0 vdd gnd dff_tspc_opt
Xfo_s1 s1 clk_r0 q_s1 vdd gnd dff_tspc_opt
Xfo_s2 s2 clk_r0 q_s2 vdd gnd dff_tspc_opt
Xfo_s3 s3 clk_r0 q_s3 vdd gnd dff_tspc_opt
Xfo_c4lo c4lo clk_r0 q_c4lo vdd gnd dff_tspc_opt
Xfi_c0 d_c0 clk_r1 c0 vdd gnd dff_tspc_opt
Xl_x0 l_p0 l_p0b c0 s0 vdd gnd xor_tg6_x1
Xl_x1 l_p1 l_p1b l_c1 s1 vdd gnd xor_tg6_x1
Xl_x2 l_p2 l_p2b l_c2 s2 vdd gnd xor_tg6_x1
Xl_x3 l_p3 l_p3b l_c3 s3 vdd gnd xor_tg6_x1
Xl_invc0 c0 l_c0b vdd gnd inv_x1
Xl_c1 l_t0b l_c0b l_g0b l_c1 vdd gnd oai21_x1
Xl_g10 l_t1b l_g0b l_g1b l_g1_0 vdd gnd oai21_fn_x1
Xl_t10 l_t1b l_t0b l_t1_0 vdd gnd nor2_x1
Xl_ig10 l_g1_0 l_g1_0b vdd gnd inv_x1
Xl_it10 l_t1_0 l_t1_0b vdd gnd inv_x1
Xl_c2 l_t1_0b l_c0b l_g1_0b l_c2 vdd gnd oai21_fn_x1
Xl_ig2 l_g2b l_g2 vdd gnd inv_x1
Xl_it2 l_t2b l_t2 vdd gnd inv_x1
Xl_g20 l_t2 l_g1_0 l_g2 l_g2_0b vdd gnd aoi21_fnp_x1
Xl_t20 l_t2 l_t1_0 l_t2_0b vdd gnd nand2_x1
Xl_c3 l_t2_0b l_c0b l_g2_0b l_c3 vdd gnd oai21_fn_x1
Xl_g32 l_t3b l_g2b l_g3b l_g3_2 vdd gnd oai21_x1
Xl_t32 l_t3b l_t2b l_t3_2 vdd gnd nor2_x1
Xl_g30 l_t3_2 l_g1_0 l_g3_2 l_g3_0b vdd gnd aoi21_fnp_x1
Xl_t30 l_t3_2 l_t1_0 l_t3_0b vdd gnd nand2_x1
Xl_c4g l_t3_0b l_c0b l_g3_0b c4lo vdd gnd oai21_fnp_x1
Xfi_b3 d_b3 clk_r2 b3 vdd gnd dff_tspc_opt
Xl_nand0 a0 b0 l_g0b vdd gnd nand2_x1
Xl_nor0 a0 b0 l_t0b vdd gnd nor2_x1
Xl_aoi0 a0 b0 l_t0b l_p0 vdd gnd aoi21_x1
Xl_oai0 a0 b0 l_g0b l_p0b vdd gnd oai21_x1
Xl_nand1 a1 b1 l_g1b vdd gnd nand2_x1
Xl_nor1 a1 b1 l_t1b vdd gnd nor2_x1
Xl_aoi1 a1 b1 l_t1b l_p1 vdd gnd aoi21_x1
Xl_oai1 a1 b1 l_g1b l_p1b vdd gnd oai21_x1
Xl_nand2 a2 b2 l_g2b vdd gnd nand2_x1
Xl_nor2 a2 b2 l_t2b vdd gnd nor2_x1
Xl_aoi2 a2 b2 l_t2b l_p2 vdd gnd aoi21_x1
Xl_oai2 a2 b2 l_g2b l_p2b vdd gnd oai21_x1
Xl_nand3 a3 b3 l_g3b vdd gnd nand2_x1
Xl_nor3 a3 b3 l_t3b vdd gnd nor2_x1
Xl_aoi3 a3 b3 l_t3b l_p3 vdd gnd aoi21_x1
Xl_oai3 a3 b3 l_g3b l_p3b vdd gnd oai21_x1
Xfi_a3 d_a3 clk_r3 a3 vdd gnd dff_tspc_opt
Xfi_a0 d_a0 clk_r4 a0 vdd gnd dff_tspc_opt
Xfi_a1 d_a1 clk_r4 a1 vdd gnd dff_tspc_opt
Xfi_a2 d_a2 clk_r4 a2 vdd gnd dff_tspc_opt
Xfi_b0 d_b0 clk_r4 b0 vdd gnd dff_tspc_opt
Xfi_b1 d_b1 clk_r4 b1 vdd gnd dff_tspc_opt
Xfi_b2 d_b2 clk_r4 b2 vdd gnd dff_tspc_opt
Xfi_mode d_mode clk_r5 mode vdd gnd dff_tspc_opt
Xinvm mode modeb vdd gnd inv_x1
Xnandg c4lo modeb gn vdd gnd nand2_x1
Xinvg gn cinh vdd gnd inv_x1
Xfo_s4 s4 clk_r6 q_s4 vdd gnd dff_tspc_opt
Xfo_s5 s5 clk_r6 q_s5 vdd gnd dff_tspc_opt
Xfo_s6 s6 clk_r6 q_s6 vdd gnd dff_tspc_opt
Xfo_s7 s7 clk_r6 q_s7 vdd gnd dff_tspc_opt
Xfo_c8 c8 clk_r6 q_c8 vdd gnd dff_tspc_opt
Xh_x0 h_p0 h_p0b cinh s4 vdd gnd xor_tg6_x1
Xh_x1 h_p1 h_p1b h_c1 s5 vdd gnd xor_tg6_x1
Xh_x2 h_p2 h_p2b h_c2 s6 vdd gnd xor_tg6_x1
Xh_x3 h_p3 h_p3b h_c3 s7 vdd gnd xor_tg6_x1
Xh_invc0 cinh h_c0b vdd gnd inv_x1
Xh_c1 h_t0b h_c0b h_g0b h_c1 vdd gnd oai21_x1
Xh_g10 h_t1b h_g0b h_g1b h_g1_0 vdd gnd oai21_fn_x1
Xh_t10 h_t1b h_t0b h_t1_0 vdd gnd nor2_x1
Xh_ig10 h_g1_0 h_g1_0b vdd gnd inv_x1
Xh_it10 h_t1_0 h_t1_0b vdd gnd inv_x1
Xh_c2 h_t1_0b h_c0b h_g1_0b h_c2 vdd gnd oai21_fn_x1
Xh_ig2 h_g2b h_g2 vdd gnd inv_x1
Xh_it2 h_t2b h_t2 vdd gnd inv_x1
Xh_g20 h_t2 h_g1_0 h_g2 h_g2_0b vdd gnd aoi21_fnp_x1
Xh_t20 h_t2 h_t1_0 h_t2_0b vdd gnd nand2_x1
Xh_c3 h_t2_0b h_c0b h_g2_0b h_c3 vdd gnd oai21_fn_x1
Xh_g32 h_t3b h_g2b h_g3b h_g3_2 vdd gnd oai21_x1
Xh_t32 h_t3b h_t2b h_t3_2 vdd gnd nor2_x1
Xh_g30 h_t3_2 h_g1_0 h_g3_2 h_g3_0b vdd gnd aoi21_fnp_x1
Xh_t30 h_t3_2 h_t1_0 h_t3_0b vdd gnd nand2_x1
Xh_c4g h_t3_0b h_c0b h_g3_0b c8 vdd gnd oai21_fnp_x1
Xfi_b7 d_b7 clk_r8 b7 vdd gnd dff_tspc_opt
Xh_nand0 a4 b4 h_g0b vdd gnd nand2_x1
Xh_nor0 a4 b4 h_t0b vdd gnd nor2_x1
Xh_aoi0 a4 b4 h_t0b h_p0 vdd gnd aoi21_x1
Xh_oai0 a4 b4 h_g0b h_p0b vdd gnd oai21_x1
Xh_nand1 a5 b5 h_g1b vdd gnd nand2_x1
Xh_nor1 a5 b5 h_t1b vdd gnd nor2_x1
Xh_aoi1 a5 b5 h_t1b h_p1 vdd gnd aoi21_x1
Xh_oai1 a5 b5 h_g1b h_p1b vdd gnd oai21_x1
Xh_nand2 a6 b6 h_g2b vdd gnd nand2_x1
Xh_nor2 a6 b6 h_t2b vdd gnd nor2_x1
Xh_aoi2 a6 b6 h_t2b h_p2 vdd gnd aoi21_x1
Xh_oai2 a6 b6 h_g2b h_p2b vdd gnd oai21_x1
Xh_nand3 a7 b7 h_g3b vdd gnd nand2_x1
Xh_nor3 a7 b7 h_t3b vdd gnd nor2_x1
Xh_aoi3 a7 b7 h_t3b h_p3 vdd gnd aoi21_x1
Xh_oai3 a7 b7 h_g3b h_p3b vdd gnd oai21_x1
Xfi_a7 d_a7 clk_r9 a7 vdd gnd dff_tspc_opt
Xfi_a4 d_a4 clk_r10 a4 vdd gnd dff_tspc_opt
Xfi_a5 d_a5 clk_r10 a5 vdd gnd dff_tspc_opt
Xfi_a6 d_a6 clk_r10 a6 vdd gnd dff_tspc_opt
Xfi_b4 d_b4 clk_r10 b4 vdd gnd dff_tspc_opt
Xfi_b5 d_b5 clk_r10 b5 vdd gnd dff_tspc_opt
Xfi_b6 d_b6 clk_r10 b6 vdd gnd dff_tspc_opt
.ends reg_simd8
