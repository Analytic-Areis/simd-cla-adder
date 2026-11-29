`timescale 1ns / 1ps

// Input multiplexer and Part-III test-vector sequencer (8-bit SIMD CLA).
//   btn[0] (debounced): toggles between Manual Switch Mode (0) and Auto Test-Vector Mode (1).
//   Manual mode: a = sw[7:0], b = sw[15:8], cin = debounced btn[1], simd_mode = debounced btn[2].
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
    output wire [7:0]  a_out,
    output wire [7:0]  b_out,
    output wire        cin_out,
    output wire        simd_mode_out
);

    // ---------------- button synchronization & debouncing ----------------
    reg [2:0]  btn_s0, btn_s1, btn_db;
    reg [17:0] db_cnt0, db_cnt1, db_cnt2;
    reg        btn0_prev;

    always @(posedge clk_pix) begin
        if (!rst_n) begin
            btn_s0    <= 3'b000;
            btn_s1    <= 3'b000;
            btn_db    <= 3'b000;
            db_cnt0   <= 18'd0;
            db_cnt1   <= 18'd0;
            db_cnt2   <= 18'd0;
            btn0_prev <= 1'b0;
            auto_mode <= 1'b0;
        end else begin
            btn_s0 <= btn[2:0];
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

            if (btn_s1[2] == btn_db[2]) begin
                db_cnt2 <= 18'd0;
            end else if (db_cnt2 >= DEBOUNCE_CYCLES - 1) begin
                btn_db[2] <= btn_s1[2];
                db_cnt2   <= 18'd0;
            end else begin
                db_cnt2 <= db_cnt2 + 18'd1;
            end

            btn0_prev <= btn_db[0];
            if (btn_db[0] && !btn0_prev)
                auto_mode <= ~auto_mode;
        end
    end

    // ---------------- slow dashboard showcase counter ----------------
    reg       vsync_prev;
    reg [6:0] frame_cnt;
    reg [4:0] dash_idx;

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

    // ---------------- Part-III verification vector ROM ----------------
    wire [4:0]  rom_idx = capture_active ? capture_idx[9:5] : dash_idx;
    reg  [17:0] rom_vec; // {simd_mode, a[7:0], b[7:0], cin}

    always @(*) begin
        case (rom_idx)
            5'd0:  rom_vec = {1'b0, 8'h00, 8'h00, 1'b0}; // zero, 8-bit mode
            5'd1:  rom_vec = {1'b0, 8'hFF, 8'h00, 1'b0}; // worst-case 8-bit carry path, Cin=0
            5'd2:  rom_vec = {1'b0, 8'hFF, 8'h00, 1'b1}; // worst-case 8-bit carry path, Cin=1 (S=00, C_HI=1)
            5'd3:  rom_vec = {1'b0, 8'hFF, 8'h00, 1'b0}; // Cin falls
            5'd4:  rom_vec = {1'b0, 8'hFF, 8'h00, 1'b1}; // Cin rises again
            5'd5:  rom_vec = {1'b1, 8'hFF, 8'h00, 1'b0}; // dual 4-bit, A=FF B=00 Cin=0
            5'd6:  rom_vec = {1'b1, 8'hFF, 8'h00, 1'b1}; // dual 4-bit, carry stops at bit 4 (S=F0, C_LO=1, C_HI=0)
            5'd7:  rom_vec = {1'b1, 8'hFF, 8'h01, 1'b0}; // dual 4-bit isolation test (S=F0, C_LO=1, C_HI=0)
            5'd8:  rom_vec = {1'b0, 8'hFF, 8'h01, 1'b0}; // same operands in 8-bit mode (S=00, C_LO=1, C_HI=1)
            5'd9:  rom_vec = {1'b0, 8'h0F, 8'h01, 1'b0}; // 8-bit: 0x0F + 0x01 = 0x10
            5'd10: rom_vec = {1'b1, 8'h0F, 8'h01, 1'b0}; // dual:  0x0F + 0x01 = 0x00, C_LO=1
            5'd11: rom_vec = {1'b0, 8'h37, 8'h59, 1'b1}; // 8-bit: 0x37 + 0x59 + 1 = 0x91
            5'd12: rom_vec = {1'b1, 8'h37, 8'h59, 1'b1}; // dual:  0x37 + 0x59 + 1 = 0x81, C_LO=1
            5'd13: rom_vec = {1'b0, 8'hF8, 8'h18, 1'b0}; // 8-bit: overflow (S=10, C_LO=1, C_HI=1)
            5'd14: rom_vec = {1'b1, 8'hF8, 8'h18, 1'b0}; // dual:  both halves carry out (S=00, C_LO=1, C_HI=1)
            5'd15: rom_vec = {1'b0, 8'h55, 8'hAA, 1'b0}; // 8-bit: all propagate, Cin=0 -> S=FF, C=0
            5'd16: rom_vec = {1'b0, 8'h55, 8'hAA, 1'b1}; // 8-bit: all propagate, Cin=1 -> S=00, C=1
            5'd17: rom_vec = {1'b1, 8'h55, 8'hAA, 1'b1}; // dual:  all propagate, Cin=1 -> S=F0, C_LO=1, C_HI=0
            5'd18: rom_vec = {1'b0, 8'hFF, 8'hFF, 1'b1}; // 8-bit: max sum (S=FF, C_LO=1, C_HI=1)
            default: rom_vec = {1'b1, 8'h00, 8'h00, 1'b0}; // dual: zero
        endcase
    end

    assign simd_mode_out = auto_mode ? rom_vec[17]   : btn_db[2];
    assign a_out         = auto_mode ? rom_vec[16:9] : sw[7:0];
    assign b_out         = auto_mode ? rom_vec[8:1]  : sw[15:8];
    assign cin_out       = auto_mode ? rom_vec[0]    : btn_db[1];

endmodule
