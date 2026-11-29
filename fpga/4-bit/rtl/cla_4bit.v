`timescale 1ns / 1ps

// Drop-in registered 4-bit CLA wrapper matching the HDMI visualizer DUT interface.
module cla_4bit (
    input  wire       clk,
    input  wire       rst,
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire       cin,
    output wire [3:0] sum,
    output wire       cout
);

    cla4_reg u_cla4_reg (
        .clk    (clk),
        .rst    (rst),
        .en     (1'b1),
        .d_a    (a),
        .d_b    (b),
        .d_cin  (cin),
        .q_s    (sum),
        .q_cout (cout),
        .a      (),
        .b      (),
        .cin    (),
        .s      (),
        .cout   ()
    );

endmodule
