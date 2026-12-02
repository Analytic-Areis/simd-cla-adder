`timescale 1ns / 1ps
module fpga_simd_hdmi_top #(
    parameter DIV_FAST = 50,
    parameter DIV_SLOW = 16000000,
    parameter DEB      = 1000000
) (
    input  wire        clk,
    input  wire [15:0] sw,
    input  wire [3:0]  btn,
    output wire [15:0] led,
    output wire [3:0]  d0_a,
    output wire [7:0]  d0_seg,
    output wire [3:0]  d1_a,
    output wire [7:0]  d1_seg,
    output reg  [3:0]  probe,
    output wire [8:0]  pmod,
    output wire [2:0]  hdmi_tx_p,
    output wire [2:0]  hdmi_tx_n,
    output wire        hdmi_clk_p,
    output wire        hdmi_clk_n
);
    wire       clk_adder, slow, simd_manual;
    wire [1:0] mode;
    board_ctrl #(.DIV_FAST(DIV_FAST), .DIV_SLOW(DIV_SLOW), .DEB(DEB)) u_ctrl (
        .clk(clk), .btn(btn[3:1]), .clk_adder(clk_adder),
        .mode(mode), .slow(slow), .toggle1(simd_manual)
    );
    reg [1:0]  mode_s = 2'd0, mode_old = 2'd0;
    reg [17:0] idx = 0;
    reg [1:0]  warm = 0;
    reg [16:0] rom;
    always @* begin
        case (idx[2:0])
            3'd0: rom = {1'b0, 8'h00, 8'hFF};
            3'd1: rom = {1'b1, 8'h00, 8'hFF};
            3'd2: rom = {1'b0, 8'h00, 8'hFF};
            3'd3: rom = {1'b1, 8'h00, 8'hFF};
            3'd4: rom = {1'b0, 8'h01, 8'h0F};
            3'd5: rom = {1'b1, 8'hFF, 8'hFF};
            3'd6: rom = {1'b1, 8'hA5, 8'h5A};
            default: rom = 17'd0;
        endcase
    end
    wire [17:0] auto_in = (mode_s == 2'd1) ? {idx[3], rom} : idx;
    wire [17:0] man_in  = {simd_manual, btn[0], sw[15:8], sw[7:0]};
    reg [17:0] in   = 0;
    reg        sync = 1'b0;
    always @(posedge clk_adder) begin
        in   <= (mode_s == 2'd0) ? man_in : auto_in;
        sync <= (idx == 0);
    end
    wire [7:0] a         = in[7:0];
    wire [7:0] b         = in[15:8];
    wire       cin       = in[16];
    wire       simd_mode = in[17];
    wire [7:0] sum;
    wire       cout0, cout1, cin1;
    simd_adder8_reg u_adder (
        .clk(clk_adder), .a(a), .b(b), .cin(cin), .simd_mode(simd_mode),
        .sum(sum), .cout0(cout0), .cout1(cout1), .cin1(cin1)
    );
    wire [4:0] lo   = a[3:0] + b[3:0] + cin;
    wire [4:0] hi   = a[7:4] + b[7:4] + (simd_mode ? 1'b0 : lo[4]);
    wire [9:0] want = {hi[4], lo[4], hi[3:0], lo[3:0]};
    reg [9:0] exp1 = 0, exp2 = 0;
    reg [7:0] a_d1 = 0, a_d2 = 0, b_d1 = 0, b_d2 = 0;
    reg       cin_d1 = 1'b0, cin_d2 = 1'b0;
    reg       simd_d1 = 1'b0, simd_d2 = 1'b0;
    reg       err  = 1'b0;
    always @(posedge clk_adder) begin
        mode_s   <= mode;
        mode_old <= mode_s;
        exp1     <= want;
        exp2     <= exp1;
        a_d1     <= a;
        a_d2     <= a_d1;
        b_d1     <= b;
        b_d2     <= b_d1;
        cin_d1   <= cin;
        cin_d2   <= cin_d1;
        simd_d1  <= simd_mode;
        simd_d2  <= simd_d1;
        if (mode_s != mode_old) begin
            idx  <= 0;
            warm <= 0;
            err  <= 1'b0;
        end else begin
            idx <= (mode_s == 2'd1) ? {14'd0, idx[3:0] + 4'd1} : idx + 18'd1;
            if (warm != 2'd3) warm <= warm + 2'd1;
            else if (mode_s != 2'd0 && {cout1, cout0, sum} != exp2) err <= 1'b1;
        end
    end
    hex_display2x4 u_disp (
        .clk       (clk),
        .rst       (1'b0),
        .left_val  ({a_d2, b_d2}),
        .right_val (simd_d2 ? {3'b000, cout1, sum[7:4], 3'b000, cout0, sum[3:0]}
                            : {7'd0, cout1, sum}),
        .blank_l   (4'b0000),
        .blank_r   ({~simd_d2, 3'b000}),
        .dp_l      (4'b0100),
        .dp_r      ({1'b0, simd_d2, 2'b00}),
        .d0_a      (d0_a),
        .d0_seg    (d0_seg),
        .d1_a      (d1_a),
        .d1_seg    (d1_seg)
    );
    assign led  = {err, slow, mode == 2'd2, mode == 2'd1, cin_d2, simd_d2, cout1, cout0, sum};
    assign pmod = {cout1, sum};
    wire [1:0] group = (mode_s == 2'd0) ? 2'b00 : sw[15:14];
    always @* begin
        probe[0] = sync;
        case (group)
            2'b00:   probe[3:1] = {cin1, cout0, simd_mode};
            2'b01:   probe[3:1] = {cout0, sum[3], cin};
            2'b10:   probe[3:1] = {cout1, sum[7], sum[4]};
            default: probe[3:1] = {sum[0], cin, clk_adder};
        endcase
    end
    wire [23:0] v_rgb;
    wire        v_de, v_hs, v_vs, pix_clk;
    hdmi_roll_scope #(
        .PART     (2),
        .TITLE1   ("BHARGAV-2025102061-P3-II        "),
        .TITLE2S  ("SIMD 8-BIT ADDER   ROLLING VIEW "),
        .TITLE2F  ("SIMD 8-BIT ADDER   1 MHZ, STILL "),
        .ROLL_DIV (DIV_SLOW / 16)
    ) u_scope (
        .clk(clk), .clk_adder(clk_adder), .slow(slow),
        .sig({1'b0, err, sync, cout1, cout0, cin1, simd_mode, cin, sum, b, a}),
        .pix(pix_clk), .rgb(v_rgb), .de(v_de), .hs(v_hs), .vs(v_vs)
    );
    hdmi_tx u_tx (
        .clk100(clk), .rgb(v_rgb), .de(v_de), .hs(v_hs), .vs(v_vs), .pix_clk(pix_clk),
        .tx_p(hdmi_tx_p), .tx_n(hdmi_tx_n), .clk_p(hdmi_clk_p), .clk_n(hdmi_clk_n)
    );
endmodule
