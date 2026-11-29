`timescale 1ns / 1ps

// Simulation-only behavioral stubs for Xilinx 7-Series primitives used by clk_gen.v and dvi_tx.v.
// Used ONLY by Icarus Verilog (scripts/run_sim.sh); Vivado uses native UNISIM primitives.

module BUFG (
    input  wire I,
    output wire O
);
    assign O = I;
endmodule


module OBUFDS #(
    parameter IOSTANDARD = "DEFAULT",
    parameter SLEW       = "SLOW"
) (
    input  wire I,
    output wire O,
    output wire OB
);
    assign O  = I;
    assign OB = ~I;
endmodule


module MMCME2_BASE #(
    parameter BANDWIDTH          = "OPTIMIZED",
    parameter real CLKFBOUT_MULT_F   = 5.0,
    parameter real CLKFBOUT_PHASE    = 0.0,
    parameter real CLKIN1_PERIOD     = 10.0,
    parameter integer DIVCLK_DIVIDE  = 1,
    parameter real CLKOUT0_DIVIDE_F  = 1.0,
    parameter real CLKOUT0_DUTY_CYCLE = 0.5,
    parameter real CLKOUT0_PHASE     = 0.0,
    parameter integer CLKOUT1_DIVIDE = 1,
    parameter real CLKOUT1_DUTY_CYCLE = 0.5,
    parameter real CLKOUT1_PHASE     = 0.0,
    parameter STARTUP_WAIT           = "FALSE"
) (
    input  wire CLKIN1,
    input  wire CLKFBIN,
    input  wire PWRDWN,
    input  wire RST,
    output wire CLKFBOUT,
    output wire CLKFBOUTB,
    output reg  CLKOUT0,
    output wire CLKOUT0B,
    output reg  CLKOUT1,
    output wire CLKOUT1B,
    output wire CLKOUT2,
    output wire CLKOUT2B,
    output wire CLKOUT3,
    output wire CLKOUT3B,
    output wire CLKOUT4,
    output wire CLKOUT5,
    output wire CLKOUT6,
    output reg  LOCKED
);
    assign CLKFBOUT  = CLKIN1;
    assign CLKFBOUTB = ~CLKIN1;
    assign CLKOUT0B  = ~CLKOUT0;
    assign CLKOUT1B  = ~CLKOUT1;
    assign CLKOUT2   = 1'b0;
    assign CLKOUT2B  = 1'b1;
    assign CLKOUT3   = 1'b0;
    assign CLKOUT3B  = 1'b1;
    assign CLKOUT4   = 1'b0;
    assign CLKOUT5   = 1'b0;
    assign CLKOUT6   = 1'b0;

    // 125 MHz CLKOUT1 (4 ns half-period) and 25 MHz CLKOUT0 (divide by 5)
    reg [2:0] div5 = 3'd0;
    reg [3:0] lock_cnt = 4'd0;

    initial begin
        CLKOUT0 = 1'b0;
        CLKOUT1 = 1'b0;
        LOCKED  = 1'b0;
    end

    always #4 begin
        if (RST || PWRDWN) begin
            CLKOUT1 <= 1'b0;
        end else begin
            CLKOUT1 <= ~CLKOUT1;
        end
    end

    always @(posedge CLKOUT1 or negedge CLKOUT1) begin
        if (RST || PWRDWN) begin
            div5    <= 3'd0;
            CLKOUT0 <= 1'b0;
        end else if (div5 == 3'd4) begin
            div5    <= 3'd0;
            CLKOUT0 <= ~CLKOUT0;
        end else begin
            div5 <= div5 + 3'd1;
        end
    end

    always @(posedge CLKIN1) begin
        if (RST || PWRDWN) begin
            lock_cnt <= 4'd0;
            LOCKED   <= 1'b0;
        end else if (lock_cnt < 4'd8) begin
            lock_cnt <= lock_cnt + 4'd1;
        end else begin
            LOCKED <= 1'b1;
        end
    end

endmodule


module OSERDESE2 #(
    parameter DATA_RATE_OQ   = "DDR",
    parameter DATA_RATE_TQ   = "DDR",
    parameter integer DATA_WIDTH = 4,
    parameter INIT_OQ        = 1'b0,
    parameter INIT_TQ        = 1'b0,
    parameter SERDES_MODE    = "MASTER",
    parameter SRVAL_OQ       = 1'b0,
    parameter SRVAL_TQ       = 1'b0,
    parameter TBYTE_CTL      = "FALSE",
    parameter TBYTE_SRC      = "FALSE",
    parameter integer TRISTATE_WIDTH = 4
) (
    output wire OFB,
    output reg  OQ,
    output wire SHIFTOUT1,
    output wire SHIFTOUT2,
    output wire TBYTEOUT,
    output wire TFB,
    output wire TQ,
    input  wire CLK,
    input  wire CLKDIV,
    input  wire D1,
    input  wire D2,
    input  wire D3,
    input  wire D4,
    input  wire D5,
    input  wire D6,
    input  wire D7,
    input  wire D8,
    input  wire OCE,
    input  wire RST,
    input  wire SHIFTIN1,
    input  wire SHIFTIN2,
    input  wire T1,
    input  wire T2,
    input  wire T3,
    input  wire T4,
    input  wire TBYTEIN,
    input  wire TCE
);
    assign OFB      = 1'b0;
    assign TBYTEOUT = 1'b0;
    assign TFB      = 1'b0;
    assign TQ       = 1'b0;

    // Slave forwards bits [9:8] from D3/D4 to Master's SHIFTIN1/SHIFTIN2.
    assign SHIFTOUT1 = D3;
    assign SHIFTOUT2 = D4;

    reg [9:0] pending_word = 10'd0;
    reg [9:0] shift_reg    = 10'd0;
    reg       clkdiv_d     = 1'b0;

    always @(posedge CLKDIV) begin
        if (RST)
            pending_word <= 10'd0;
        else if (OCE)
            pending_word <= {SHIFTIN2, SHIFTIN1, D8, D7, D6, D5, D4, D3, D2, D1};
    end

    always @(posedge CLK or negedge CLK) begin
        if (RST) begin
            OQ        <= INIT_OQ;
            shift_reg <= 10'd0;
            clkdiv_d  <= 1'b0;
        end else begin
            clkdiv_d <= CLKDIV;
            if (!clkdiv_d && CLKDIV) begin
                OQ        <= pending_word[0];
                shift_reg <= {1'b0, pending_word[9:1]};
            end else begin
                OQ        <= shift_reg[0];
                shift_reg <= {1'b0, shift_reg[9:1]};
            end
        end
    end

endmodule
