`timescale 1ns / 1ps
module cla4 (
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire       cin,
    output wire [3:0] sum,
    output wire       cout
);
    wire [3:0] p;
    wire [3:0] gb;
    wire [3:0] tb;
    assign p  =   a ^ b;
    assign gb = ~(a & b);
    assign tb = ~(a | b);
    wire c0, c0b;
    wire G10, T10, G32, T32;
    wire g2, t2;
    wire G20b, T20b, G30b, T30b;
    wire c1, c2b, c3, c4;
    assign c0   = cin;
    assign c0b  = ~c0;
    assign G10  = ~((tb[1] | gb[0]) & gb[1]);
    assign T10  = ~(tb[1] | tb[0]);
    assign G32  = ~((tb[3] | gb[2]) & gb[3]);
    assign T32  = ~(tb[3] | tb[2]);
    assign g2   = ~gb[2];
    assign t2   = ~tb[2];
    assign G20b = ~((t2 & G10) | g2);
    assign T20b = ~(t2 & T10);
    assign G30b = ~((T32 & G10) | G32);
    assign T30b = ~(T32 & T10);
    assign c1   = ~((tb[0] | c0b) & gb[0]);
    assign c2b  = ~((T10 & c0) | G10);
    assign c3   = ~((T20b | c0b) & G20b);
    assign c4   = ~((T30b | c0b) & G30b);
    assign sum[0] =   p[0] ^ c0;
    assign sum[1] =   p[1] ^ c1;
    assign sum[2] = ~(p[2] ^ c2b);
    assign sum[3] =   p[3] ^ c3;
    assign cout   = c4;
endmodule
