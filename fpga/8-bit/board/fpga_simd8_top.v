`timescale 1ns / 1ps

// Boolean Board HDMI visualizer top for the registered 8-bit SIMD CLA (Part II).
// Drives 640x480 @ ~60 Hz DVI-D over TMDS_33 with a live dashboard and 8-channel waveform plot.
module fpga_simd8_top #(
    parameter integer DEBOUNCE_CYCLES  = 250000,
    parameter integer DASH_HOLD_FRAMES = 60
) (
    input  wire        clk_100,
    input  wire [15:0] sw,
    input  wire [3:0]  btn,
    output wire        hdmi_clk_p,
    output wire        hdmi_clk_n,
    output wire [2:0]  hdmi_tx_p,
    output wire [2:0]  hdmi_tx_n
);

    wire clk_pix, clk_tmds, rst_n;
    clk_gen u_clk_gen (
        .clk_100  (clk_100),
        .clk_pix  (clk_pix),
        .clk_tmds (clk_tmds),
        .rst_n    (rst_n)
    );

    wire [9:0] vid_x, vid_y;
    wire       vid_hsync, vid_vsync, vid_de;
    video_timing u_timing (
        .clk_pix (clk_pix),
        .rst_n   (rst_n),
        .x       (vid_x),
        .y       (vid_y),
        .hsync   (vid_hsync),
        .vsync   (vid_vsync),
        .de      (vid_de)
    );

    wire       capture_active;
    wire [9:0] capture_idx;
    wire       auto_mode;
    wire [7:0] dut_a, dut_b;
    wire       dut_cin, dut_simd_mode;

    input_mux_and_sequencer #(
        .DEBOUNCE_CYCLES  (DEBOUNCE_CYCLES),
        .DASH_HOLD_FRAMES (DASH_HOLD_FRAMES)
    ) u_seq (
        .clk_pix        (clk_pix),
        .rst_n          (rst_n),
        .sw             (sw),
        .btn            (btn),
        .vsync          (vid_vsync),
        .capture_active (capture_active),
        .capture_idx    (capture_idx),
        .auto_mode      (auto_mode),
        .a_out          (dut_a),
        .b_out          (dut_b),
        .cin_out        (dut_cin),
        .simd_mode_out  (dut_simd_mode)
    );

    wire [7:0] dut_sum;
    wire       dut_cout_low, dut_cout_high;
    simd_cla_8bit u_dut (
        .clk       (clk_pix),
        .rst       (~rst_n),
        .a         (dut_a),
        .b         (dut_b),
        .cin       (dut_cin),
        .simd_mode (dut_simd_mode),
        .sum       (dut_sum),
        .cout_low  (dut_cout_low),
        .cout_high (dut_cout_high)
    );

    // Channels 0..7 per specification:
    //   ch0: simd_mode, ch1: cin, ch2: sum[0], ch3: sum[3],
    //   ch4: cout_low,  ch5: sum[4], ch6: sum[7], ch7: cout_high
    wire [7:0] trace_sample = {
        dut_cout_high, dut_sum[7], dut_sum[4], dut_cout_low,
        dut_sum[3],    dut_sum[0], dut_cin,    dut_simd_mode
    };
    wire [7:0] trace_rd_data;
    trace_buffer u_trace (
        .clk_pix        (clk_pix),
        .rst_n          (rst_n),
        .vsync          (vid_vsync),
        .sample_in      (trace_sample),
        .rd_addr        (vid_x),
        .rd_data        (trace_rd_data),
        .capture_active (capture_active),
        .capture_idx    (capture_idx)
    );

    wire [23:0] rgb_out;
    wire        hsync_out, vsync_out, de_out;
    hdmi_renderer u_render (
        .clk_pix       (clk_pix),
        .rst_n         (rst_n),
        .x             (vid_x),
        .y             (vid_y),
        .hsync         (vid_hsync),
        .vsync         (vid_vsync),
        .de            (vid_de),
        .auto_mode     (auto_mode),
        .simd_mode     (dut_simd_mode),
        .a             (dut_a),
        .b             (dut_b),
        .cin           (dut_cin),
        .sum           (dut_sum),
        .cout_low      (dut_cout_low),
        .cout_high     (dut_cout_high),
        .trace_rd_data (trace_rd_data),
        .rgb_out       (rgb_out),
        .hsync_out     (hsync_out),
        .vsync_out     (vsync_out),
        .de_out        (de_out)
    );

    dvi_tx u_dvi_tx (
        .clk_pix    (clk_pix),
        .clk_tmds   (clk_tmds),
        .rst_n      (rst_n),
        .rgb        (rgb_out),
        .hsync      (hsync_out),
        .vsync      (vsync_out),
        .de         (de_out),
        .hdmi_clk_p (hdmi_clk_p),
        .hdmi_clk_n (hdmi_clk_n),
        .hdmi_tx_p  (hdmi_tx_p),
        .hdmi_tx_n  (hdmi_tx_n)
    );

endmodule
