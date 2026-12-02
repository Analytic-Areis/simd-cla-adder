`timescale 1ns / 1ps
module fpga_cla4_hdmi_top #(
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
    output wire [4:0]  pmod,
    output wire [2:0]  hdmi_tx_p,
    output wire [2:0]  hdmi_tx_n,
    output wire        hdmi_clk_p,
    output wire        hdmi_clk_n
);
    wire       clk_adder, slow, unused_toggle;
    wire [1:0] mode;
    board_ctrl #(.DIV_FAST(DIV_FAST), .DIV_SLOW(DIV_SLOW), .DEB(DEB)) u_ctrl (
        .clk(clk), .btn(btn[3:1]), .clk_adder(clk_adder),
        .mode(mode), .slow(slow), .toggle1(unused_toggle)
    );
    reg [1:0] mode_s = 2'd0, mode_old = 2'd0;
    reg [8:0] idx = 0;
    reg [1:0] warm = 0;
    reg [8:0] rom;
    always @* begin
        case (idx[3:0])
            4'd0:  rom = {1'b0, 4'd0,  4'd15};
            4'd1:  rom = {1'b1, 4'd0,  4'd15};
            4'd2:  rom = {1'b0, 4'd0,  4'd15};
            4'd3:  rom = {1'b1, 4'd0,  4'd15};
            4'd4:  rom = {1'b0, 4'd1,  4'd5};
            4'd5:  rom = {1'b0, 4'd1,  4'd7};
            4'd6:  rom = {1'b0, 4'd1,  4'd1};
            4'd7:  rom = {1'b0, 4'd9,  4'd15};
            4'd8:  rom = {1'b1, 4'd1,  4'd1};
            4'd9:  rom = {1'b0, 4'd13, 4'd11};
            4'd10: rom = {1'b0, 4'd0,  4'd0};
            4'd11: rom = {1'b1, 4'd15, 4'd15};
            4'd12: rom = {1'b0, 4'd10, 4'd5};
            4'd13: rom = {1'b1, 4'd10, 4'd5};
            default: rom = 9'd0;
        endcase
    end
    wire [8:0] auto_in = (mode_s == 2'd1) ? rom : idx;
    wire [8:0] man_in  = {btn[0], sw[7:4], sw[3:0]};
    reg [8:0] in   = 0;
    reg       sync = 1'b0;
    always @(posedge clk_adder) begin
        in   <= (mode_s == 2'd0) ? man_in : auto_in;
        sync <= (idx == 0);
    end
    wire [3:0] a   = in[3:0];
    wire [3:0] b   = in[7:4];
    wire       cin = in[8];
    wire [3:0] sum;
    wire       cout;
    cla4_reg u_adder (.clk(clk_adder), .a(a), .b(b), .cin(cin), .sum(sum), .cout(cout));
    reg [4:0] exp1 = 0, exp2 = 0;
    reg [3:0] a_d1 = 0, a_d2 = 0, b_d1 = 0, b_d2 = 0;
    reg       cin_d1 = 1'b0, cin_d2 = 1'b0;
    reg       err  = 1'b0;
    always @(posedge clk_adder) begin
        mode_s   <= mode;
        mode_old <= mode_s;
        exp1     <= a + b + cin;
        exp2     <= exp1;
        a_d1     <= a;
        a_d2     <= a_d1;
        b_d1     <= b;
        b_d2     <= b_d1;
        cin_d1   <= cin;
        cin_d2   <= cin_d1;
        if (mode_s != mode_old) begin
            idx  <= 0;
            warm <= 0;
            err  <= 1'b0;
        end else begin
            idx <= (mode_s == 2'd1) ? {5'd0, idx[3:0] + 4'd1} : idx + 9'd1;
            if (warm != 2'd3) warm <= warm + 2'd1;
            else if (mode_s != 2'd0 && {cout, sum} != exp2) err <= 1'b1;
        end
    end
    hex_display2x4 u_disp (
        .clk       (clk),
        .rst       (1'b0),
        .left_val  ({4'h0, a_d2, 4'h0, b_d2}),
        .right_val ({4'h0, 3'b000, cout, 4'h0, sum}),
        .blank_l   (4'b0000),
        .blank_r   (4'b0000),
        .dp_l      (4'b0100),
        .dp_r      (4'b0100),
        .d0_a      (d0_a),
        .d0_seg    (d0_seg),
        .d1_a      (d1_a),
        .d1_seg    (d1_seg)
    );
    assign led  = {err, slow, mode == 2'd2, mode == 2'd1, cin_d2, 6'd0, cout, sum};
    assign pmod = {cout, sum};
    always @* begin
        probe[0] = sync;
        case (sw[15:14])
            2'b00:   probe[3:1] = {cout, sum[3], cin};
            2'b01:   probe[3:1] = {sum[2], sum[3], a[1]};
            2'b10:   probe[3:1] = {sum[0], cin, clk_adder};
            default: probe[3:1] = {sum[2], sum[1], sum[0]};
        endcase
    end
    wire [23:0] v_rgb;
    wire        v_de, v_hs, v_vs, pix_clk;
    hdmi_roll_scope #(
        .PART     (1),
        .TITLE1   ("BHARGAV-2025102061-P3-I         "),
        .TITLE2S  ("4-BIT CLA ADDER    ROLLING VIEW "),
        .TITLE2F  ("4-BIT CLA ADDER    1 MHZ, STILL "),
        .ROLL_DIV (DIV_SLOW / 16)
    ) u_scope (
        .clk(clk), .clk_adder(clk_adder), .slow(slow),
        .sig({1'b0, err, sync, 1'b0, cout, 1'b0, 1'b0, cin, 4'd0, sum, 4'd0, b, 4'd0, a}),
        .pix(pix_clk), .rgb(v_rgb), .de(v_de), .hs(v_hs), .vs(v_vs)
    );
    hdmi_tx u_tx (
        .clk100(clk), .rgb(v_rgb), .de(v_de), .hs(v_hs), .vs(v_vs), .pix_clk(pix_clk),
        .tx_p(hdmi_tx_p), .tx_n(hdmi_tx_n), .clk_p(hdmi_clk_p), .clk_n(hdmi_clk_n)
    );
endmodule
