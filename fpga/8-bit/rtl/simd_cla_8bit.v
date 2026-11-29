`timescale 1ns / 1ps

// Drop-in registered 8-bit SIMD CLA wrapper matching the HDMI visualizer DUT interface.
//   simd_mode = 0: single 8-bit CLA (CLA0 carry-out propagates into CLA1 carry-in)
//   simd_mode = 1: dual 4-bit CLA  (CLA1 carry-in forced to 0)
module simd_cla_8bit (
    input  wire       clk,
    input  wire       rst,
    input  wire [7:0] a,
    input  wire [7:0] b,
    input  wire       cin,
    input  wire       simd_mode,
    output wire [7:0] sum,
    output wire       cout_low,
    output wire       cout_high
);

    simd8_reg u_simd8_reg (
        .clk       (clk),
        .rst       (rst),
        .en        (1'b1),
        .d_a       (a),
        .d_b       (b),
        .d_cin     (cin),
        .d_mode    (simd_mode),
        .q_s       (sum),
        .q_cout    (cout_high),
        .q_cout_lo (cout_low),
        .a         (),
        .b         (),
        .cin       (),
        .simd_mode (),
        .s         (),
        .cout      (),
        .cout_lo   (),
        .cin_hi    ()
    );

endmodule
