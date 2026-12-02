`timescale 1ns / 1ps
module cla4_reg (
    input  wire       clk,
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire       cin,
    output reg  [3:0] sum,
    output reg        cout
);
    reg [3:0] a_q;
    reg [3:0] b_q;
    reg       cin_q;
    always @(posedge clk) begin
        a_q   <= a;
        b_q   <= b;
        cin_q <= cin;
    end
    wire [3:0] sum_d;
    wire       cout_d;
    cla4 u_cla4 (
        .a    (a_q),
        .b    (b_q),
        .cin  (cin_q),
        .sum  (sum_d),
        .cout (cout_d)
    );
    always @(posedge clk) begin
        sum  <= sum_d;
        cout <= cout_d;
    end
endmodule
