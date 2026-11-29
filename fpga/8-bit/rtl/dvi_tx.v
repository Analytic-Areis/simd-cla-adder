`timescale 1ns / 1ps

// DVI-D TMDS 8b/10b transmitter using 4x Master/Slave OSERDESE2 + OBUFDS pairs.
//   Channel 0 (Blue):  carries {vsync, hsync} during blanking
//   Channel 1 (Green): carries 2'b00 during blanking
//   Channel 2 (Red):   carries 2'b00 during blanking
//   Clock:             serializes constant 10'b0000011111 at clk_pix
module tmds_encoder (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] d,
    input  wire [1:0] c,
    input  wire       de,
    output reg  [9:0] q_out
);

    wire [3:0] n1_d = d[0] + d[1] + d[2] + d[3] + d[4] + d[5] + d[6] + d[7];
    wire       use_xnor = (n1_d > 4'd4) || (n1_d == 4'd4 && d[0] == 1'b0);

    wire [8:0] q_m;
    assign q_m[0] = d[0];
    assign q_m[1] = use_xnor ? ~(q_m[0] ^ d[1]) : (q_m[0] ^ d[1]);
    assign q_m[2] = use_xnor ? ~(q_m[1] ^ d[2]) : (q_m[1] ^ d[2]);
    assign q_m[3] = use_xnor ? ~(q_m[2] ^ d[3]) : (q_m[2] ^ d[3]);
    assign q_m[4] = use_xnor ? ~(q_m[3] ^ d[4]) : (q_m[3] ^ d[4]);
    assign q_m[5] = use_xnor ? ~(q_m[4] ^ d[5]) : (q_m[4] ^ d[5]);
    assign q_m[6] = use_xnor ? ~(q_m[5] ^ d[6]) : (q_m[5] ^ d[6]);
    assign q_m[7] = use_xnor ? ~(q_m[6] ^ d[7]) : (q_m[6] ^ d[7]);
    assign q_m[8] = ~use_xnor;

    wire [3:0] n1_qm = q_m[0] + q_m[1] + q_m[2] + q_m[3] + q_m[4] + q_m[5] + q_m[6] + q_m[7];
    wire [3:0] n0_qm = 4'd8 - n1_qm;
    wire signed [4:0] diff_qm = $signed({1'b0, n1_qm}) - $signed({1'b0, n0_qm});

    reg signed [4:0] cnt;

    always @(posedge clk) begin
        if (!rst_n) begin
            cnt   <= 5'sd0;
            q_out <= 10'b1101010100;
        end else if (!de) begin
            cnt <= 5'sd0;
            case (c)
                2'b00: q_out <= 10'b1101010100;
                2'b01: q_out <= 10'b0010101011;
                2'b10: q_out <= 10'b0101010100;
                2'b11: q_out <= 10'b1010101011;
            endcase
        end else begin
            if ((cnt == 5'sd0) || (n1_qm == 4'd4)) begin
                q_out[9]   <= ~q_m[8];
                q_out[8]   <= q_m[8];
                q_out[7:0] <= q_m[8] ? q_m[7:0] : ~q_m[7:0];
                cnt        <= q_m[8] ? (cnt + diff_qm) : (cnt - diff_qm);
            end else if ((cnt > 5'sd0 && n1_qm > 4'd4) || (cnt < 5'sd0 && n1_qm < 4'd4)) begin
                q_out[9]   <= 1'b1;
                q_out[8]   <= q_m[8];
                q_out[7:0] <= ~q_m[7:0];
                cnt        <= cnt + (q_m[8] ? 5'sd2 : 5'sd0) - diff_qm;
            end else begin
                q_out[9]   <= 1'b0;
                q_out[8]   <= q_m[8];
                q_out[7:0] <= q_m[7:0];
                cnt        <= cnt - (q_m[8] ? 5'sd0 : 5'sd2) + diff_qm;
            end
        end
    end

endmodule


module tmds_oserdes (
    input  wire       clk_pix,
    input  wire       clk_tmds,
    input  wire       rst_n,
    input  wire [9:0] data_10b,
    output wire       pad_p,
    output wire       pad_n
);

    wire shift1, shift2;
    wire serial_out;
    wire serdes_rst = ~rst_n;

    OSERDESE2 #(
        .DATA_RATE_OQ   ("DDR"),
        .DATA_RATE_TQ   ("SDR"),
        .DATA_WIDTH     (10),
        .INIT_OQ        (1'b0),
        .INIT_TQ        (1'b0),
        .SERDES_MODE    ("MASTER"),
        .SRVAL_OQ       (1'b0),
        .SRVAL_TQ       (1'b0),
        .TBYTE_CTL      ("FALSE"),
        .TBYTE_SRC      ("FALSE"),
        .TRISTATE_WIDTH (1)
    ) u_master (
        .OFB       (),
        .OQ        (serial_out),
        .SHIFTOUT1 (),
        .SHIFTOUT2 (),
        .TBYTEOUT  (),
        .TFB       (),
        .TQ        (),
        .CLK       (clk_tmds),
        .CLKDIV    (clk_pix),
        .D1        (data_10b[0]),
        .D2        (data_10b[1]),
        .D3        (data_10b[2]),
        .D4        (data_10b[3]),
        .D5        (data_10b[4]),
        .D6        (data_10b[5]),
        .D7        (data_10b[6]),
        .D8        (data_10b[7]),
        .OCE       (1'b1),
        .RST       (serdes_rst),
        .SHIFTIN1  (shift1),
        .SHIFTIN2  (shift2),
        .T1        (1'b0),
        .T2        (1'b0),
        .T3        (1'b0),
        .T4        (1'b0),
        .TBYTEIN   (1'b0),
        .TCE       (1'b0)
    );

    OSERDESE2 #(
        .DATA_RATE_OQ   ("DDR"),
        .DATA_RATE_TQ   ("SDR"),
        .DATA_WIDTH     (10),
        .INIT_OQ        (1'b0),
        .INIT_TQ        (1'b0),
        .SERDES_MODE    ("SLAVE"),
        .SRVAL_OQ       (1'b0),
        .SRVAL_TQ       (1'b0),
        .TBYTE_CTL      ("FALSE"),
        .TBYTE_SRC      ("FALSE"),
        .TRISTATE_WIDTH (1)
    ) u_slave (
        .OFB       (),
        .OQ        (),
        .SHIFTOUT1 (shift1),
        .SHIFTOUT2 (shift2),
        .TBYTEOUT  (),
        .TFB       (),
        .TQ        (),
        .CLK       (clk_tmds),
        .CLKDIV    (clk_pix),
        .D1        (1'b0),
        .D2        (1'b0),
        .D3        (data_10b[8]),
        .D4        (data_10b[9]),
        .D5        (1'b0),
        .D6        (1'b0),
        .D7        (1'b0),
        .D8        (1'b0),
        .OCE       (1'b1),
        .RST       (serdes_rst),
        .SHIFTIN1  (1'b0),
        .SHIFTIN2  (1'b0),
        .T1        (1'b0),
        .T2        (1'b0),
        .T3        (1'b0),
        .T4        (1'b0),
        .TBYTEIN   (1'b0),
        .TCE       (1'b0)
    );

    OBUFDS #(
        .IOSTANDARD ("TMDS_33")
    ) u_obufds (
        .I  (serial_out),
        .O  (pad_p),
        .OB (pad_n)
    );

endmodule


module dvi_tx (
    input  wire        clk_pix,
    input  wire        clk_tmds,
    input  wire        rst_n,
    input  wire [23:0] rgb,
    input  wire        hsync,
    input  wire        vsync,
    input  wire        de,
    output wire        hdmi_clk_p,
    output wire        hdmi_clk_n,
    output wire [2:0]  hdmi_tx_p,
    output wire [2:0]  hdmi_tx_n
);

    wire [9:0] tmds_b, tmds_g, tmds_r;

    tmds_encoder u_enc_b (.clk(clk_pix), .rst_n(rst_n), .d(rgb[7:0]),   .c({vsync, hsync}), .de(de), .q_out(tmds_b));
    tmds_encoder u_enc_g (.clk(clk_pix), .rst_n(rst_n), .d(rgb[15:8]),  .c(2'b00),          .de(de), .q_out(tmds_g));
    tmds_encoder u_enc_r (.clk(clk_pix), .rst_n(rst_n), .d(rgb[23:16]), .c(2'b00),          .de(de), .q_out(tmds_r));

    tmds_oserdes u_ser_clk (.clk_pix(clk_pix), .clk_tmds(clk_tmds), .rst_n(rst_n), .data_10b(10'b0000011111), .pad_p(hdmi_clk_p),   .pad_n(hdmi_clk_n));
    tmds_oserdes u_ser_b   (.clk_pix(clk_pix), .clk_tmds(clk_tmds), .rst_n(rst_n), .data_10b(tmds_b),         .pad_p(hdmi_tx_p[0]), .pad_n(hdmi_tx_n[0]));
    tmds_oserdes u_ser_g   (.clk_pix(clk_pix), .clk_tmds(clk_tmds), .rst_n(rst_n), .data_10b(tmds_g),         .pad_p(hdmi_tx_p[1]), .pad_n(hdmi_tx_n[1]));
    tmds_oserdes u_ser_r   (.clk_pix(clk_pix), .clk_tmds(clk_tmds), .rst_n(rst_n), .data_10b(tmds_r),         .pad_p(hdmi_tx_p[2]), .pad_n(hdmi_tx_n[2]));

endmodule
