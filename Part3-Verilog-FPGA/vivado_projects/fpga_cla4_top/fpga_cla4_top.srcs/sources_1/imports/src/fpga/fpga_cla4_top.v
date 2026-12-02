`timescale 1ns / 1ps
module fpga_cla4_top (
    input  wire       clk,
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire       cin,
    output wire [3:0] sum,
    output wire       cout
);
    cla4_reg u_adder (
        .clk  (clk),
        .a    (a),
        .b    (b),
        .cin  (cin),
        .sum  (sum),
        .cout (cout)
    );
endmodule
