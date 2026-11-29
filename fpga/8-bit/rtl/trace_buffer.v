`timescale 1ns / 1ps

// 640 x 8-bit simple dual-port RAM logic-analyzer trace buffer.
// Triggered on the rising edge of vsync (start of vertical back porch), captures 640
// consecutive clk_pix samples so each frame displays an aligned 640-sample waveform.
// Also exports capture_active and capture_idx so the sequencer can phase-lock its
// auto-vector burst to the frame capture window.
module trace_buffer (
    input  wire       clk_pix,
    input  wire       rst_n,
    input  wire       vsync,
    input  wire [7:0] sample_in,
    input  wire [9:0] rd_addr,
    output reg  [7:0] rd_data,
    output reg        capture_active,
    output reg  [9:0] capture_idx
);

    reg [7:0] mem [0:639];
    reg       vsync_prev;

    wire vsync_rise = vsync && !vsync_prev;

    always @(posedge clk_pix) begin
        if (!rst_n) begin
            vsync_prev     <= 1'b1;
            capture_active <= 1'b0;
            capture_idx    <= 10'd0;
            rd_data        <= 8'd0;
        end else begin
            vsync_prev <= vsync;

            if (vsync_rise) begin
                capture_active <= 1'b1;
                capture_idx    <= 10'd0;
            end else if (capture_active) begin
                mem[capture_idx] <= sample_in;
                if (capture_idx == 10'd639)
                    capture_active <= 1'b0;
                else
                    capture_idx <= capture_idx + 10'd1;
            end

            rd_data <= mem[(rd_addr < 10'd640) ? rd_addr : 10'd0];
        end
    end

endmodule
