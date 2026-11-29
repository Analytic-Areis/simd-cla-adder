`timescale 1ns / 1ps

// Input multiplexer and Part-I test-vector sequencer (4-bit CLA).
//   btn[0] (debounced): toggles between Manual Switch Mode (0) and Auto Test-Vector Mode (1).
//   Manual mode: a = sw[3:0], b = sw[11:8], cin = debounced btn[1].
//   Auto mode:
//     - During trace_buffer capture (640 clocks after vsync rise), sweeps 20 ROM vectors
//       at 32 clocks/vector so the full verification suite is captured in one frame.
//     - Outside capture (during active video), holds a slowly-advancing showcase vector
//       so the text dashboard remains readable.
module input_mux_and_sequencer #(
    parameter integer DEBOUNCE_CYCLES  = 250000,
    parameter integer DASH_HOLD_FRAMES = 60
) (
    input  wire        clk_pix,
    input  wire        rst_n,
    input  wire [15:0] sw,
    input  wire [3:0]  btn,
    input  wire        vsync,
    input  wire        capture_active,
    input  wire [9:0]  capture_idx,
    output reg         auto_mode,
    output wire [3:0]  a_out,
    output wire [3:0]  b_out,
    output wire        cin_out
);

    // ---------------- button synchronization & debouncing ----------------
    reg [1:0] btn_s0, btn_s1;
    reg [1:0] btn_db;
    reg [17:0] db_cnt0, db_cnt1;
    reg        btn0_prev;

    always @(posedge clk_pix) begin
        if (!rst_n) begin
            btn_s0    <= 2'b00;
            btn_s1    <= 2'b00;
            btn_db    <= 2'b00;
            db_cnt0   <= 18'd0;
            db_cnt1   <= 18'd0;
            btn0_prev <= 1'b0;
            auto_mode <= 1'b0;
        end else begin
            btn_s0 <= btn[1:0];
            btn_s1 <= btn_s0;

            if (btn_s1[0] == btn_db[0]) begin
                db_cnt0 <= 18'd0;
            end else if (db_cnt0 >= DEBOUNCE_CYCLES - 1) begin
                btn_db[0] <= btn_s1[0];
                db_cnt0   <= 18'd0;
            end else begin
                db_cnt0 <= db_cnt0 + 18'd1;
            end

            if (btn_s1[1] == btn_db[1]) begin
                db_cnt1 <= 18'd0;
            end else if (db_cnt1 >= DEBOUNCE_CYCLES - 1) begin
                btn_db[1] <= btn_s1[1];
                db_cnt1   <= 18'd0;
            end else begin
                db_cnt1 <= db_cnt1 + 18'd1;
            end

            btn0_prev <= btn_db[0];
            if (btn_db[0] && !btn0_prev)
                auto_mode <= ~auto_mode;
        end
    end

    // ---------------- slow dashboard showcase counter ----------------
    reg        vsync_prev;
    reg [6:0]  frame_cnt;
    reg [4:0]  dash_idx;

    always @(posedge clk_pix) begin
        if (!rst_n) begin
            vsync_prev <= 1'b1;
            frame_cnt  <= 7'd0;
            dash_idx   <= 5'd0;
        end else begin
            vsync_prev <= vsync;
            if (!auto_mode) begin
                frame_cnt <= 7'd0;
                dash_idx  <= 5'd0;
            end else if (vsync && !vsync_prev) begin
                if (frame_cnt >= DASH_HOLD_FRAMES - 1) begin
                    frame_cnt <= 7'd0;
                    dash_idx  <= (dash_idx == 5'd19) ? 5'd0 : (dash_idx + 5'd1);
                end else begin
                    frame_cnt <= frame_cnt + 7'd1;
                end
            end
        end
    end

    // ---------------- Part-I verification vector ROM ----------------
    wire [4:0] rom_idx = capture_active ? capture_idx[9:5] : dash_idx;
    reg  [8:0] rom_vec; // {a[3:0], b[3:0], cin}

    always @(*) begin
        case (rom_idx)
            5'd0:  rom_vec = {4'h0, 4'h0, 1'b0}; // zero
            5'd1:  rom_vec = {4'hF, 4'h0, 1'b0}; // hint vector: A=1111, B=0000, Cin=0
            5'd2:  rom_vec = {4'hF, 4'h0, 1'b1}; // hint vector: Cin rises -> ripple all bits
            5'd3:  rom_vec = {4'hF, 4'h0, 1'b0}; // hint vector: Cin falls
            5'd4:  rom_vec = {4'hF, 4'h0, 1'b1}; // hint vector: Cin rises again
            5'd5:  rom_vec = {4'h0, 4'hF, 1'b0}; // swapped propagate, Cin=0
            5'd6:  rom_vec = {4'h0, 4'hF, 1'b1}; // swapped propagate, Cin=1
            5'd7:  rom_vec = {4'hF, 4'h1, 1'b0}; // generate at bit 0, propagate up
            5'd8:  rom_vec = {4'h8, 4'h8, 1'b0}; // generate at bit 3 only
            5'd9:  rom_vec = {4'h5, 4'hA, 1'b0}; // all propagate, no carry
            5'd10: rom_vec = {4'h5, 4'hA, 1'b1}; // all propagate, Cin decides
            5'd11: rom_vec = {4'h7, 4'h1, 1'b0}; // 7 + 1 = 8
            5'd12: rom_vec = {4'h3, 4'h6, 1'b1}; // 3 + 6 + 1 = 10
            5'd13: rom_vec = {4'h9, 4'h7, 1'b0}; // 9 + 7 = 16 (overflow)
            5'd14: rom_vec = {4'hC, 4'h5, 1'b1}; // 12 + 5 + 1 = 18
            5'd15: rom_vec = {4'h4, 4'h4, 1'b0}; // 4 + 4 = 8
            5'd16: rom_vec = {4'hE, 4'h1, 1'b1}; // 14 + 1 + 1 = 16
            5'd17: rom_vec = {4'hF, 4'hF, 1'b0}; // 15 + 15 = 30
            5'd18: rom_vec = {4'hF, 4'hF, 1'b1}; // largest sum 31
            default: rom_vec = {4'h0, 4'h0, 1'b0};
        endcase
    end

    assign a_out   = auto_mode ? rom_vec[8:5] : sw[3:0];
    assign b_out   = auto_mode ? rom_vec[4:1] : sw[11:8];
    assign cin_out = auto_mode ? rom_vec[0]   : btn_db[1];

endmodule
