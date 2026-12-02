`timescale 1ns / 1ps
module simd_adder8_reg (
    input  wire       clk,
    input  wire [7:0] a,
    input  wire [7:0] b,
    input  wire       cin,
    input  wire       simd_mode,
    output reg  [7:0] sum,
    output reg        cout0,
    output reg        cout1,
    output wire       cin1
);
    reg [7:0] a_q, b_q;
    reg       cin_q, simd_q;
    always @(posedge clk) begin
        a_q    <= a;
        b_q    <= b;
        cin_q  <= cin;
        simd_q <= simd_mode;
    end
    wire [7:0] sum_d;
    wire       cout0_d, cout1_d;
    simd_adder8 u_simd (
        .a         (a_q),
        .b         (b_q),
        .cin       (cin_q),
        .simd_mode (simd_q),
        .sum       (sum_d),
        .cout0     (cout0_d),
        .cout1     (cout1_d),
        .cin1      (cin1)
    );
    always @(posedge clk) begin
        sum   <= sum_d;
        cout0 <= cout0_d;
        cout1 <= cout1_d;
    end
endmodule
