`timescale 1ns / 1ps
module fpga_simd_top (
    input  wire       clk,
    input  wire [7:0] a,
    input  wire [7:0] b,
    input  wire       cin,
    input  wire       simd_mode,
    output wire [7:0] sum,
    output wire       cout0,
    output wire       cout1,
    output wire       cin1
);
    simd_adder8_reg u_adder (
        .clk       (clk),
        .a         (a),
        .b         (b),
        .cin       (cin),
        .simd_mode (simd_mode),
        .sum       (sum),
        .cout0     (cout0),
        .cout1     (cout1),
        .cin1      (cin1)
    );
endmodule
