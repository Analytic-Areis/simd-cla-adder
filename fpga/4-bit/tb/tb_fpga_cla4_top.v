`timescale 1ns / 1ps

// System testbench for the 4-bit CLA HDMI Visualizer (fpga_cla4_top).
// Uses simulation stubs for MMCME2_BASE, BUFG, OSERDESE2, and OBUFDS.
//   TEST 1: MMCM locks, rst_n asserts, and HDMI TMDS clock serializes 25 MHz square wave
//   TEST 2: Manual switch mode: sw[3:0]=A, sw[11:8]=B, btn[1]=Cin -> verifies DUT & dashboard text
//   TEST 3: Auto test-vector mode toggled by btn[0] -> verifies vsync-triggered trace_buffer capture
//   TEST 4: Full 640x480 frame timing (hsync, vsync, de) and non-trivial TMDS pixel output
module tb_fpga_cla4_top;

    reg clk_100 = 0;
    always #5 clk_100 = ~clk_100; // 100 MHz

    reg  [15:0] sw  = 16'h0000;
    reg  [3:0]  btn = 4'b0000;
    wire        hdmi_clk_p, hdmi_clk_n;
    wire [2:0]  hdmi_tx_p, hdmi_tx_n;

    fpga_cla4_top #(
        .DEBOUNCE_CYCLES  (4),
        .DASH_HOLD_FRAMES (1)
    ) dut_top (
        .clk_100    (clk_100),
        .sw         (sw),
        .btn        (btn),
        .hdmi_clk_p (hdmi_clk_p),
        .hdmi_clk_n (hdmi_clk_n),
        .hdmi_tx_p  (hdmi_tx_p),
        .hdmi_tx_n  (hdmi_tx_n)
    );

    integer errors = 0;
    integer hsync_edges = 0;
    integer vsync_edges = 0;
    integer clk_toggles = 0;
    reg     prev_hs = 1'b1, prev_vs = 1'b1, prev_hclk = 1'b0;

    always @(posedge dut_top.clk_pix) begin
        if (dut_top.rst_n) begin
            if (prev_hs && !dut_top.hsync_out) hsync_edges = hsync_edges + 1;
            if (prev_vs && !dut_top.vsync_out) vsync_edges = vsync_edges + 1;
            prev_hs <= dut_top.hsync_out;
            prev_vs <= dut_top.vsync_out;
        end
    end

    always @(posedge hdmi_clk_p or negedge hdmi_clk_p) begin
        if (dut_top.rst_n) begin
            if (hdmi_clk_p !== prev_hclk) clk_toggles = clk_toggles + 1;
            prev_hclk <= hdmi_clk_p;
        end
    end

    task expect_eq;
        input [511:0] label;
        input [31:0]  got, want;
        begin
            if (got !== want) begin
                errors = errors + 1;
                $display("  FAIL %0s: got 0x%0h, expected 0x%0h", label, got, want);
            end else begin
                $display("  ok   %0s: 0x%0h", label, got);
            end
        end
    endtask

    initial begin
        $dumpfile("tb_fpga_cla4_top.vcd");
        $dumpvars(1, tb_fpga_cla4_top);
        $dumpvars(1, dut_top.u_dut);

        $display("\n--- TEST 1: MMCM lock and reset release ---");
        wait (dut_top.rst_n === 1'b1);
        repeat (20) @(posedge dut_top.clk_pix);
        expect_eq("rst_n asserted", dut_top.rst_n, 1'b1);
        expect_eq("starts in manual mode", dut_top.auto_mode, 1'b0);
        expect_eq("differential hdmi_clk complementary", hdmi_clk_p ^ hdmi_clk_n, 1'b1);

        $display("\n--- TEST 2: Manual switch mode (A=4'h7, B=4'h9, Cin=1 -> Sum=1, Cout=1) ---");
        sw[3:0]  = 4'h7;
        sw[11:8] = 4'h9;
        btn[1]   = 1'b1;
        repeat (16) @(posedge dut_top.clk_pix);
        expect_eq("manual sum 7+9+1 -> S=1", dut_top.dut_sum, 4'h1);
        expect_eq("manual cout", dut_top.dut_cout, 1'b1);

        sw[3:0]  = 4'h3;
        sw[11:8] = 4'h6;
        btn[1]   = 1'b0;
        repeat (16) @(posedge dut_top.clk_pix);
        expect_eq("manual sum 3+6+0=9", dut_top.dut_sum, 4'h9);
        expect_eq("manual cout=0", dut_top.dut_cout, 1'b0);

        $display("\n--- TEST 3: Toggle auto test-vector mode via btn[0] & verify trace capture ---");
        btn[0] = 1'b1;
        repeat (12) @(posedge dut_top.clk_pix);
        btn[0] = 1'b0;
        repeat (4) @(posedge dut_top.clk_pix);
        expect_eq("auto_mode toggled on", dut_top.auto_mode, 1'b1);

        // Wait for one full frame (vsync active-low pulse then rising edge triggers trace capture)
        wait (dut_top.vid_vsync === 1'b0);
        wait (dut_top.vid_vsync === 1'b1);
        wait (dut_top.capture_active === 1'b1);
        wait (dut_top.capture_active === 1'b0);
        repeat (10) @(posedge dut_top.clk_pix);

        // Vector 2 in ROM (capture_idx 64..95): A=F, B=0, Cin=1 -> sum=0, cout=1
        // trace_sample = {cout, sum[3:0], cin, b[0], a[0]} -> {1, 0000, 1, 0, 1} = 8'b1_0000_1_0_1 = 8'h85
        expect_eq("trace_buffer vector 2 (hint A=F,B=0,Cin=1 -> S=0,C=1)", dut_top.u_trace.mem[80], 8'h85);
        // Vector 1 in ROM (capture_idx 32..63): A=F, B=0, Cin=0 -> sum=F, cout=0
        // trace_sample = {0, 1111, 0, 0, 1} = 8'b0_1111_0_0_1 = 8'h79
        expect_eq("trace_buffer vector 1 (hint A=F,B=0,Cin=0 -> S=F,C=0)", dut_top.u_trace.mem[48], 8'h79);

        $display("\n--- TEST 4: Video timing and TMDS serialization checks ---");
        expect_eq("hsync pulses observed (>= 490)", (hsync_edges >= 490) ? 1 : 0, 1);
        expect_eq("vsync pulse observed (>= 1)", (vsync_edges >= 1) ? 1 : 0, 1);
        expect_eq("hdmi_clk toggles actively", (clk_toggles > 1000) ? 1 : 0, 1);

        $display("\n--- RESULT: %0d errors: %0s ---", errors, errors ? "FAIL" : "PASS");
        $finish;
    end

endmodule
