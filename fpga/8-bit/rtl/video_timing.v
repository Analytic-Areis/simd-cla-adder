`timescale 1ns / 1ps

// Standard 640x480 @ ~60 Hz (25.000 MHz pixel clock) video timing generator.
//   Horizontal: Active 640, FP 16, Sync 96 (active-low), BP 48 -> Total 800
//   Vertical:   Active 480, FP 10, Sync  2 (active-low), BP 33 -> Total 525
module video_timing (
    input  wire       clk_pix,
    input  wire       rst_n,
    output reg  [9:0] x,
    output reg  [9:0] y,
    output wire       hsync,
    output wire       vsync,
    output wire       de
);

    localparam H_ACTIVE = 10'd640;
    localparam H_FP     = 10'd16;
    localparam H_SYNC   = 10'd96;
    localparam H_TOTAL  = 10'd800;

    localparam V_ACTIVE = 10'd480;
    localparam V_FP     = 10'd10;
    localparam V_SYNC   = 10'd2;
    localparam V_TOTAL  = 10'd525;

    always @(posedge clk_pix) begin
        if (!rst_n) begin
            x <= 10'd0;
            y <= 10'd0;
        end else if (x == H_TOTAL - 10'd1) begin
            x <= 10'd0;
            if (y == V_TOTAL - 10'd1)
                y <= 10'd0;
            else
                y <= y + 10'd1;
        end else begin
            x <= x + 10'd1;
        end
    end

    assign hsync = ~((x >= H_ACTIVE + H_FP) && (x < H_ACTIVE + H_FP + H_SYNC));
    assign vsync = ~((y >= V_ACTIVE + V_FP) && (y < V_ACTIVE + V_FP + V_SYNC));
    assign de    = (x < H_ACTIVE) && (y < V_ACTIVE);

endmodule
