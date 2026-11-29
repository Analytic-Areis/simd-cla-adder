`timescale 1ns / 1ps

// Single-MMCM clock generator for 640x480 DVI/HDMI output.
//   clk_100  (100 MHz) -> f_VCO = 1000 MHz
//   clk_pix  =  25.000 MHz (pixel, DUT, and trace capture clock)
//   clk_tmds = 125.000 MHz (5x DDR serial clock for TMDS OSERDESE2)
// Active-low rst_n is synchronized to clk_pix after MMCM LOCKED asserts.
module clk_gen (
    input  wire clk_100,
    output wire clk_pix,
    output wire clk_tmds,
    output wire rst_n
);

    wire clk_fb_unbuf, clk_fb;
    wire clk_pix_unbuf, clk_tmds_unbuf;
    wire locked;

    MMCME2_BASE #(
        .BANDWIDTH          ("OPTIMIZED"),
        .CLKFBOUT_MULT_F    (10.0),
        .CLKFBOUT_PHASE     (0.0),
        .CLKIN1_PERIOD      (10.0),
        .DIVCLK_DIVIDE      (1),
        .CLKOUT0_DIVIDE_F   (40.0),
        .CLKOUT0_DUTY_CYCLE (0.5),
        .CLKOUT0_PHASE      (0.0),
        .CLKOUT1_DIVIDE     (8),
        .CLKOUT1_DUTY_CYCLE (0.5),
        .CLKOUT1_PHASE      (0.0),
        .STARTUP_WAIT       ("FALSE")
    ) u_mmcm (
        .CLKIN1    (clk_100),
        .CLKFBIN   (clk_fb),
        .PWRDWN    (1'b0),
        .RST       (1'b0),
        .CLKFBOUT  (clk_fb_unbuf),
        .CLKFBOUTB (),
        .CLKOUT0   (clk_pix_unbuf),
        .CLKOUT0B  (),
        .CLKOUT1   (clk_tmds_unbuf),
        .CLKOUT1B  (),
        .CLKOUT2   (),
        .CLKOUT2B  (),
        .CLKOUT3   (),
        .CLKOUT3B  (),
        .CLKOUT4   (),
        .CLKOUT5   (),
        .CLKOUT6   (),
        .LOCKED    (locked)
    );

    BUFG u_bufg_fb   (.I(clk_fb_unbuf),   .O(clk_fb));
    BUFG u_bufg_pix  (.I(clk_pix_unbuf),  .O(clk_pix));
    BUFG u_bufg_tmds (.I(clk_tmds_unbuf), .O(clk_tmds));

    // Release reset synchronously to clk_pix once the MMCM is locked.
    reg [3:0] rst_sync = 4'b0000;
    always @(posedge clk_pix or negedge locked) begin
        if (!locked)
            rst_sync <= 4'b0000;
        else
            rst_sync <= {rst_sync[2:0], 1'b1};
    end
    assign rst_n = rst_sync[3];

endmodule
