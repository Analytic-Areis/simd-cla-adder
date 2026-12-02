`timescale 1ns / 1ps

// Two 4-digit hex displays, time-multiplexed, active-low (Boolean Board D0 & D1).
// d0 shows left_val, d1 shows right_val.
// dp_l / dp_r turn on individual decimal points (bit 3 = leftmost, active-high input).
// blank_l / blank_r turn off individual digits (bit 3 = leftmost).
module hex_display2x4 (
    input  wire        clk,
    input  wire        rst,
    input  wire [15:0] left_val,
    input  wire [15:0] right_val,
    input  wire [3:0]  blank_l,
    input  wire [3:0]  blank_r,
    input  wire [3:0]  dp_l,
    input  wire [3:0]  dp_r,
    output reg  [3:0]  d0_a,
    output reg  [7:0]  d0_seg,
    output reg  [3:0]  d1_a,
    output reg  [7:0]  d1_seg
);
    reg [17:0] refresh = 18'd0;
    always @(posedge clk) begin
        if (rst) refresh <= 18'd0;
        else     refresh <= refresh + 1'b1;
    end
    wire [1:0] digit = refresh[16:15];   // ~763 Hz per digit at 100 MHz

    function [6:0] hex_to_7seg;
        input [3:0] nibble;
        begin
            case (nibble)
                4'h0:    hex_to_7seg = 7'b1000000;
                4'h1:    hex_to_7seg = 7'b1111001;
                4'h2:    hex_to_7seg = 7'b0100100;
                4'h3:    hex_to_7seg = 7'b0110000;
                4'h4:    hex_to_7seg = 7'b0011001;
                4'h5:    hex_to_7seg = 7'b0010010;
                4'h6:    hex_to_7seg = 7'b0000010;
                4'h7:    hex_to_7seg = 7'b1111000;
                4'h8:    hex_to_7seg = 7'b0000000;
                4'h9:    hex_to_7seg = 7'b0010000;
                4'hA:    hex_to_7seg = 7'b0001000;
                4'hB:    hex_to_7seg = 7'b0000011;
                4'hC:    hex_to_7seg = 7'b1000110;
                4'hD:    hex_to_7seg = 7'b0100001;
                4'hE:    hex_to_7seg = 7'b0000110;
                4'hF:    hex_to_7seg = 7'b0001110;
                default: hex_to_7seg = 7'b1111111;
            endcase
        end
    endfunction

    reg [3:0] nib_l, nib_r;
    reg [3:0] anode;
    reg       off_l, off_r;
    reg       dot_l, dot_r;
    always @(*) begin
        case (digit)
            2'd0:    begin anode = 4'b1110; nib_l = left_val[3:0];   nib_r = right_val[3:0];   off_l = blank_l[0]; off_r = blank_r[0]; dot_l = dp_l[0]; dot_r = dp_r[0]; end
            2'd1:    begin anode = 4'b1101; nib_l = left_val[7:4];   nib_r = right_val[7:4];   off_l = blank_l[1]; off_r = blank_r[1]; dot_l = dp_l[1]; dot_r = dp_r[1]; end
            2'd2:    begin anode = 4'b1011; nib_l = left_val[11:8];  nib_r = right_val[11:8];  off_l = blank_l[2]; off_r = blank_r[2]; dot_l = dp_l[2]; dot_r = dp_r[2]; end
            default: begin anode = 4'b0111; nib_l = left_val[15:12]; nib_r = right_val[15:12]; off_l = blank_l[3]; off_r = blank_r[3]; dot_l = dp_l[3]; dot_r = dp_r[3]; end
        endcase
        d0_a   = off_l ? 4'b1111 : anode;
        d1_a   = off_r ? 4'b1111 : anode;
        d0_seg = {~dot_l, hex_to_7seg(nib_l)};
        d1_seg = {~dot_r, hex_to_7seg(nib_r)};
    end
endmodule
