`timescale 1ns / 1ps

// Split-screen HDMI renderer for the 8-bit SIMD CLA visualizer (640x480).
//   Top half    (y =   0..199): Live 2x-scaled 8x8 bitmap text dashboard.
//   Bottom half (y = 200..479): 8 stacked 1-bit digital waveforms from trace_buffer.
module hdmi_renderer (
    input  wire        clk_pix,
    input  wire        rst_n,
    input  wire [9:0]  x,
    input  wire [9:0]  y,
    input  wire        hsync,
    input  wire        vsync,
    input  wire        de,
    input  wire        auto_mode,
    input  wire        simd_mode,
    input  wire [7:0]  a,
    input  wire [7:0]  b,
    input  wire        cin,
    input  wire [7:0]  sum,
    input  wire        cout_low,
    input  wire        cout_high,
    input  wire [7:0]  trace_rd_data,
    output reg  [23:0] rgb_out,
    output reg         hsync_out,
    output reg         vsync_out,
    output reg         de_out
);

    // ---------------- 1-cycle alignment with trace_buffer read ----------------
    reg [9:0] x_d1, y_d1;
    reg       hs_d1, vs_d1, de_d1;
    reg [7:0] trace_prev;

    always @(posedge clk_pix) begin
        if (!rst_n) begin
            x_d1       <= 10'd0;
            y_d1       <= 10'd0;
            hs_d1      <= 1'b1;
            vs_d1      <= 1'b1;
            de_d1      <= 1'b0;
            trace_prev <= 8'd0;
        end else begin
            x_d1       <= x;
            y_d1       <= y;
            hs_d1      <= hsync;
            vs_d1      <= vsync;
            de_d1      <= de;
            trace_prev <= trace_rd_data;
        end
    end

    // ---------------- hex/binary character helpers ----------------
    function [7:0] hex_ch;
        input [3:0] v;
        begin
            hex_ch = (v < 4'd10) ? (8'd48 + {4'd0, v}) : (8'd55 + {4'd0, v});
        end
    endfunction

    function [7:0] bit_ch;
        input v;
        begin
            bit_ch = v ? "1" : "0";
        end
    endfunction

    // ---------------- text dashboard character selection ----------------
    reg [7:0]  dash_char;
    reg [2:0]  dash_row;
    reg [2:0]  dash_col;
    reg        dash_valid;
    reg [23:0] dash_fg;

    wire [9:0] dx_2x  = x_d1 - 10'd16;
    wire [5:0] col_2x = dx_2x[9:4];
    wire [5:0] col_1x = dx_2x[8:3];

    always @(*) begin
        dash_char  = " ";
        dash_row   = 3'd0;
        dash_col   = 3'd0;
        dash_valid = 1'b0;
        dash_fg    = 24'hF8FAFC;

        if (x_d1 >= 10'd16 && x_d1 < 10'd624) begin
            if (y_d1 >= 10'd24 && y_d1 < 10'd40 && col_2x < 6'd30) begin
                // Line 1: "MODE: 8-BIT      [AUTO]" or "MODE: DUAL 4-BIT [MANUAL]"
                dash_valid = 1'b1;
                dash_row   = (y_d1 - 10'd24) >> 1;
                dash_col   = dx_2x[3:1];
                dash_fg    = (col_2x >= 6'd17) ? (auto_mode ? 24'hFBBF24 : 24'h34D399) : 24'h38BDF8;
                case (col_2x)
                    6'd0:  dash_char = "M"; 6'd1:  dash_char = "O"; 6'd2:  dash_char = "D"; 6'd3:  dash_char = "E";
                    6'd4:  dash_char = ":"; 6'd5:  dash_char = " ";
                    6'd6:  dash_char = simd_mode ? "D" : "8";
                    6'd7:  dash_char = simd_mode ? "U" : "-";
                    6'd8:  dash_char = simd_mode ? "A" : "B";
                    6'd9:  dash_char = simd_mode ? "L" : "I";
                    6'd10: dash_char = simd_mode ? " " : "T";
                    6'd11: dash_char = simd_mode ? "4" : " ";
                    6'd12: dash_char = simd_mode ? "-" : " ";
                    6'd13: dash_char = simd_mode ? "B" : " ";
                    6'd14: dash_char = simd_mode ? "I" : " ";
                    6'd15: dash_char = simd_mode ? "T" : " ";
                    6'd16: dash_char = " ";
                    6'd17: dash_char = "[";
                    6'd18: dash_char = auto_mode ? "A" : "M";
                    6'd19: dash_char = auto_mode ? "U" : "A";
                    6'd20: dash_char = auto_mode ? "T" : "N";
                    6'd21: dash_char = auto_mode ? "O" : "U";
                    6'd22: dash_char = auto_mode ? "]" : "A";
                    6'd23: dash_char = auto_mode ? " " : "L";
                    6'd24: dash_char = auto_mode ? " " : "]";
                    default: dash_char = " ";
                endcase
            end else if (y_d1 >= 10'd56 && y_d1 < 10'd72 && col_2x < 6'd19) begin
                // Line 2: "A   = XX (BBBBBBBB)"
                dash_valid = 1'b1;
                dash_row   = (y_d1 - 10'd56) >> 1;
                dash_col   = dx_2x[3:1];
                dash_fg    = 24'hF8FAFC;
                case (col_2x)
                    6'd0:  dash_char = "A"; 6'd1:  dash_char = " "; 6'd2:  dash_char = " "; 6'd3:  dash_char = " ";
                    6'd4:  dash_char = "="; 6'd5:  dash_char = " ";
                    6'd6:  dash_char = hex_ch(a[7:4]);
                    6'd7:  dash_char = hex_ch(a[3:0]);
                    6'd8:  dash_char = " "; 6'd9:  dash_char = "(";
                    6'd10: dash_char = bit_ch(a[7]); 6'd11: dash_char = bit_ch(a[6]);
                    6'd12: dash_char = bit_ch(a[5]); 6'd13: dash_char = bit_ch(a[4]);
                    6'd14: dash_char = bit_ch(a[3]); 6'd15: dash_char = bit_ch(a[2]);
                    6'd16: dash_char = bit_ch(a[1]); 6'd17: dash_char = bit_ch(a[0]);
                    6'd18: dash_char = ")";
                    default: dash_char = " ";
                endcase
            end else if (y_d1 >= 10'd88 && y_d1 < 10'd104 && col_2x < 6'd29) begin
                // Line 3: "B   = XX (BBBBBBBB)  CIN = B"
                dash_valid = 1'b1;
                dash_row   = (y_d1 - 10'd88) >> 1;
                dash_col   = dx_2x[3:1];
                dash_fg    = 24'hF8FAFC;
                case (col_2x)
                    6'd0:  dash_char = "B"; 6'd1:  dash_char = " "; 6'd2:  dash_char = " "; 6'd3:  dash_char = " ";
                    6'd4:  dash_char = "="; 6'd5:  dash_char = " ";
                    6'd6:  dash_char = hex_ch(b[7:4]);
                    6'd7:  dash_char = hex_ch(b[3:0]);
                    6'd8:  dash_char = " "; 6'd9:  dash_char = "(";
                    6'd10: dash_char = bit_ch(b[7]); 6'd11: dash_char = bit_ch(b[6]);
                    6'd12: dash_char = bit_ch(b[5]); 6'd13: dash_char = bit_ch(b[4]);
                    6'd14: dash_char = bit_ch(b[3]); 6'd15: dash_char = bit_ch(b[2]);
                    6'd16: dash_char = bit_ch(b[1]); 6'd17: dash_char = bit_ch(b[0]);
                    6'd18: dash_char = ")";
                    6'd19, 6'd20: dash_char = " ";
                    6'd21: dash_char = "C"; 6'd22: dash_char = "I"; 6'd23: dash_char = "N";
                    6'd24: dash_char = " "; 6'd25: dash_char = "="; 6'd26: dash_char = " ";
                    6'd27: dash_char = bit_ch(cin);
                    default: dash_char = " ";
                endcase
            end else if (y_d1 >= 10'd120 && y_d1 < 10'd136 && col_2x < 6'd35) begin
                // Line 4:
                //   8-bit:     "SUM = XX (BBBBBBBB)  COUT= B"
                //   Dual 4-bit:"SUM_H/L=X/X (BBBB/BBBB) C_H/L=B/B"
                dash_valid = 1'b1;
                dash_row   = (y_d1 - 10'd120) >> 1;
                dash_col   = dx_2x[3:1];
                if (!simd_mode) begin
                    dash_fg = (col_2x >= 6'd27 && cout_high) ? 24'hFB923C : 24'h4ADE80;
                    case (col_2x)
                        6'd0:  dash_char = "S"; 6'd1:  dash_char = "U"; 6'd2:  dash_char = "M"; 6'd3:  dash_char = " ";
                        6'd4:  dash_char = "="; 6'd5:  dash_char = " ";
                        6'd6:  dash_char = hex_ch(sum[7:4]);
                        6'd7:  dash_char = hex_ch(sum[3:0]);
                        6'd8:  dash_char = " "; 6'd9:  dash_char = "(";
                        6'd10: dash_char = bit_ch(sum[7]); 6'd11: dash_char = bit_ch(sum[6]);
                        6'd12: dash_char = bit_ch(sum[5]); 6'd13: dash_char = bit_ch(sum[4]);
                        6'd14: dash_char = bit_ch(sum[3]); 6'd15: dash_char = bit_ch(sum[2]);
                        6'd16: dash_char = bit_ch(sum[1]); 6'd17: dash_char = bit_ch(sum[0]);
                        6'd18: dash_char = ")";
                        6'd19, 6'd20: dash_char = " ";
                        6'd21: dash_char = "C"; 6'd22: dash_char = "O"; 6'd23: dash_char = "U";
                        6'd24: dash_char = "T"; 6'd25: dash_char = "="; 6'd26: dash_char = " ";
                        6'd27: dash_char = bit_ch(cout_high);
                        default: dash_char = " ";
                    endcase
                end else begin
                    dash_fg = (col_2x >= 6'd30 && (cout_high || cout_low)) ? 24'hFB923C : 24'h4ADE80;
                    case (col_2x)
                        6'd0:  dash_char = "S"; 6'd1:  dash_char = "U"; 6'd2:  dash_char = "M";
                        6'd3:  dash_char = "_"; 6'd4:  dash_char = "H"; 6'd5:  dash_char = "/";
                        6'd6:  dash_char = "L"; 6'd7:  dash_char = "=";
                        6'd8:  dash_char = hex_ch(sum[7:4]);
                        6'd9:  dash_char = "/";
                        6'd10: dash_char = hex_ch(sum[3:0]);
                        6'd11: dash_char = " "; 6'd12: dash_char = "(";
                        6'd13: dash_char = bit_ch(sum[7]); 6'd14: dash_char = bit_ch(sum[6]);
                        6'd15: dash_char = bit_ch(sum[5]); 6'd16: dash_char = bit_ch(sum[4]);
                        6'd17: dash_char = "/";
                        6'd18: dash_char = bit_ch(sum[3]); 6'd19: dash_char = bit_ch(sum[2]);
                        6'd20: dash_char = bit_ch(sum[1]); 6'd21: dash_char = bit_ch(sum[0]);
                        6'd22: dash_char = ")"; 6'd23: dash_char = " ";
                        6'd24: dash_char = "C"; 6'd25: dash_char = "_"; 6'd26: dash_char = "H";
                        6'd27: dash_char = "/"; 6'd28: dash_char = "L"; 6'd29: dash_char = "=";
                        6'd30: dash_char = bit_ch(cout_high);
                        6'd31: dash_char = "/";
                        6'd32: dash_char = bit_ch(cout_low);
                        default: dash_char = " ";
                    endcase
                end
            end else if (y_d1 >= 10'd168 && y_d1 < 10'd176 && col_1x < 6'd45) begin
                // Line 5 (1x): "SW0-7:A  SW8-15:B  B0:AUTO  B1:CIN  B2:MODE"
                dash_valid = 1'b1;
                dash_row   = y_d1[2:0];
                dash_col   = dx_2x[2:0];
                dash_fg    = 24'h94A3B8;
                case (col_1x)
                    6'd0:  dash_char = "S"; 6'd1:  dash_char = "W"; 6'd2:  dash_char = "0"; 6'd3:  dash_char = "-";
                    6'd4:  dash_char = "7"; 6'd5:  dash_char = ":"; 6'd6:  dash_char = "A"; 6'd7:  dash_char = " ";
                    6'd8:  dash_char = " "; 6'd9:  dash_char = "S"; 6'd10: dash_char = "W"; 6'd11: dash_char = "8";
                    6'd12: dash_char = "-"; 6'd13: dash_char = "1"; 6'd14: dash_char = "5"; 6'd15: dash_char = ":";
                    6'd16: dash_char = "B"; 6'd17: dash_char = " "; 6'd18: dash_char = " ";
                    6'd19: dash_char = "B"; 6'd20: dash_char = "0"; 6'd21: dash_char = ":"; 6'd22: dash_char = "A";
                    6'd23: dash_char = "U"; 6'd24: dash_char = "T"; 6'd25: dash_char = "O"; 6'd26: dash_char = " ";
                    6'd27: dash_char = " "; 6'd28: dash_char = "B"; 6'd29: dash_char = "1"; 6'd30: dash_char = ":";
                    6'd31: dash_char = "C"; 6'd32: dash_char = "I"; 6'd33: dash_char = "N"; 6'd34: dash_char = " ";
                    6'd35: dash_char = " "; 6'd36: dash_char = "B"; 6'd37: dash_char = "2"; 6'd38: dash_char = ":";
                    6'd39: dash_char = "M"; 6'd40: dash_char = "O"; 6'd41: dash_char = "D"; 6'd42: dash_char = "E";
                    default: dash_char = " ";
                endcase
            end
        end
    end

    // ---------------- waveform lane decoding (y = 204..475, 8 x 34 px) ----------------
    reg [2:0] lane_ch;
    reg [5:0] lane_y;
    reg       lane_valid;

    always @(*) begin
        lane_ch    = 3'd0;
        lane_y     = 6'd0;
        lane_valid = 1'b1;
        if      (y_d1 >= 10'd204 && y_d1 < 10'd238) begin lane_ch = 3'd0; lane_y = y_d1 - 10'd204; end
        else if (y_d1 >= 10'd238 && y_d1 < 10'd272) begin lane_ch = 3'd1; lane_y = y_d1 - 10'd238; end
        else if (y_d1 >= 10'd272 && y_d1 < 10'd306) begin lane_ch = 3'd2; lane_y = y_d1 - 10'd272; end
        else if (y_d1 >= 10'd306 && y_d1 < 10'd340) begin lane_ch = 3'd3; lane_y = y_d1 - 10'd306; end
        else if (y_d1 >= 10'd340 && y_d1 < 10'd374) begin lane_ch = 3'd4; lane_y = y_d1 - 10'd340; end
        else if (y_d1 >= 10'd374 && y_d1 < 10'd408) begin lane_ch = 3'd5; lane_y = y_d1 - 10'd374; end
        else if (y_d1 >= 10'd408 && y_d1 < 10'd442) begin lane_ch = 3'd6; lane_y = y_d1 - 10'd408; end
        else if (y_d1 >= 10'd442 && y_d1 < 10'd476) begin lane_ch = 3'd7; lane_y = y_d1 - 10'd442; end
        else begin lane_valid = 1'b0; end
    end

    // Channel label (1x 8x8, x = 4..35, lane_y = 13..20):
    //   0: MODE, 1: CIN, 2: S[0], 3: S[3], 4: C_LO, 5: S[4], 6: S[7], 7: C_HI
    reg  [7:0] lbl_char;
    wire       lbl_valid = lane_valid && (x_d1 >= 10'd4 && x_d1 < 10'd36) && (lane_y >= 6'd13 && lane_y < 6'd21);
    wire [9:0] lbl_dx    = x_d1 - 10'd4;
    wire [1:0] lbl_idx   = lbl_dx[4:3];
    wire [2:0] lbl_col   = lbl_dx[2:0];
    wire [2:0] lbl_row   = lane_y - 6'd13;

    always @(*) begin
        lbl_char = " ";
        case ({lane_ch, lbl_idx})
            5'b000_00: lbl_char = "M"; 5'b000_01: lbl_char = "O"; 5'b000_10: lbl_char = "D"; 5'b000_11: lbl_char = "E";
            5'b001_00: lbl_char = "C"; 5'b001_01: lbl_char = "I"; 5'b001_10: lbl_char = "N"; 5'b001_11: lbl_char = " ";
            5'b010_00: lbl_char = "S"; 5'b010_01: lbl_char = "["; 5'b010_10: lbl_char = "0"; 5'b010_11: lbl_char = "]";
            5'b011_00: lbl_char = "S"; 5'b011_01: lbl_char = "["; 5'b011_10: lbl_char = "3"; 5'b011_11: lbl_char = "]";
            5'b100_00: lbl_char = "C"; 5'b100_01: lbl_char = "_"; 5'b100_10: lbl_char = "L"; 5'b100_11: lbl_char = "O";
            5'b101_00: lbl_char = "S"; 5'b101_01: lbl_char = "["; 5'b101_10: lbl_char = "4"; 5'b101_11: lbl_char = "]";
            5'b110_00: lbl_char = "S"; 5'b110_01: lbl_char = "["; 5'b110_10: lbl_char = "7"; 5'b110_11: lbl_char = "]";
            5'b111_00: lbl_char = "C"; 5'b111_01: lbl_char = "_"; 5'b111_10: lbl_char = "H"; 5'b111_11: lbl_char = "I";
        endcase
    end

    // Shared font ROM lookup
    wire [7:0] font_char = (y_d1 < 10'd200) ? dash_char : lbl_char;
    wire [2:0] font_row  = (y_d1 < 10'd200) ? dash_row  : lbl_row;
    wire [2:0] font_col  = (y_d1 < 10'd200) ? dash_col  : lbl_col;
    wire [7:0] font_bits;

    font_rom u_font (
        .char_code (font_char),
        .row       (font_row),
        .pixels    (font_bits)
    );
    wire font_on = font_bits[3'd7 - font_col];

    // Waveform pixel evaluation
    wire bit_cur  = trace_rd_data[lane_ch];
    wire bit_prev = trace_prev[lane_ch];
    wire wave_hi  = bit_cur  && (lane_y == 6'd6  || lane_y == 6'd7);
    wire wave_lo  = !bit_cur && (lane_y == 6'd26 || lane_y == 6'd27);
    wire wave_edg = (x_d1 > 10'd0) && (bit_cur != bit_prev) && (lane_y >= 6'd6 && lane_y <= 6'd27);
    wire wave_on  = lane_valid && (wave_hi || wave_lo || wave_edg);
    wire grid_on  = lane_valid && ((x_d1[4:0] == 5'd0) || (lane_y == 6'd33));

    reg [23:0] lane_color;
    always @(*) begin
        case (lane_ch)
            3'd0:       lane_color = 24'hC084FC; // simd_mode
            3'd1:       lane_color = 24'hFBBF24; // cin
            3'd2, 3'd3: lane_color = 24'h4ADE80; // sum[0], sum[3]
            3'd4:       lane_color = 24'hFB923C; // cout_low
            3'd5, 3'd6: lane_color = 24'h38BDF8; // sum[4], sum[7]
            default:    lane_color = 24'hF43F5E; // cout_high
        endcase
    end

    // ---------------- RGB composition & output register ----------------
    reg [23:0] rgb_next;
    always @(*) begin
        if (y_d1 < 10'd198) begin
            rgb_next = (dash_valid && font_on) ? dash_fg : 24'h0F172A;
        end else if (y_d1 < 10'd200) begin
            rgb_next = 24'h38BDF8;
        end else begin
            if (lbl_valid && font_on)
                rgb_next = 24'hE2E8F0;
            else if (lbl_valid)
                rgb_next = 24'h1E293B;
            else if (wave_on)
                rgb_next = lane_color;
            else if (grid_on)
                rgb_next = 24'h1E293B;
            else
                rgb_next = 24'h090D16;
        end
    end

    always @(posedge clk_pix) begin
        if (!rst_n) begin
            rgb_out   <= 24'h000000;
            hsync_out <= 1'b1;
            vsync_out <= 1'b1;
            de_out    <= 1'b0;
        end else begin
            rgb_out   <= de_d1 ? rgb_next : 24'h000000;
            hsync_out <= hs_d1;
            vsync_out <= vs_d1;
            de_out    <= de_d1;
        end
    end

endmodule
