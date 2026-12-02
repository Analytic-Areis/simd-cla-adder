`timescale 1ns / 1ps
module simd_adder8 (
    input  wire [7:0] a,
    input  wire [7:0] b,
    input  wire       cin,
    input  wire       simd_mode,
    output wire [7:0] sum,
    output wire       cout0,
    output wire       cout1,
    output wire       cin1
);
    wire sb, x;
    cla4 CLA0 (
        .a    (a[3:0]),
        .b    (b[3:0]),
        .cin  (cin),
        .sum  (sum[3:0]),
        .cout (cout0)
    );
    assign sb   = ~simd_mode;
    assign x    = ~(sb & cout0);
    assign cin1 = ~x;
    cla4 CLA1 (
        .a    (a[7:4]),
        .b    (b[7:4]),
        .cin  (cin1),
        .sum  (sum[7:4]),
        .cout (cout1)
    );
endmodule
