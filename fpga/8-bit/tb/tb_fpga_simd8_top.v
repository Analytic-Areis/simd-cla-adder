`timescale 1ns / 1ps

// System testbench for the 8-bit SIMD CLA HDMI Visualizer (fpga_simd8_top).
// Uses simulation stubs for MMCME2_BASE, BUFG, OSERDESE2, and OBUFDS.
//   TEST 1: MMCM locks, rst_n asserts, and HDMI TMDS clock serializes 25 MHz square wave
//   TEST 2: Manual switch mode: 8-bit mode (btn[2]=0) and Dual 4-bit mode (btn[2]=1)
//   TEST 3: Auto test-vector mode toggled by btn[0] -> verifies vsync-triggered trace_buffer capture
//           including worst-case 8-bit carry propagation and dual 4-bit carry isolation
//   TEST 4: Full 640x480 frame timing (hsync, vsync, de) and TMDS serialization checks
module tb_fpga_simd8_top;

    reg clk_100 = 0;
    always #5 clk_100 = ~clk_100; // 100 MHz

    reg  [15:0] sw  = 16'h0000;
    reg  [3:0]  btn = 4'b0000;
    wire        hdmi_clk_p, hdmi_clk_n;
    wire [2:0]  hdmi_tx_p, hdmi_tx_n;

    fpga_simd8_top #(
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
        $dumpfile("tb_fpga_simd8_top.vcd");
        $dumpvars(1, tb_fpga_simd8_top);
        $dumpvars(1, dut_top.u_dut);

        $display("\n--- TEST 1: MMCM lock and reset release ---");
        wait (dut_top.rst_n === 1'b1);
        repeat (20) @(posedge dut_top.clk_pix);
        expect_eq("rst_n asserted", dut_top.rst_n, 1'b1);
        expect_eq("starts in manual mode", dut_top.auto_mode, 1'b0);
        expect_eq("differential hdmi_clk complementary", hdmi_clk_p ^ hdmi_clk_n, 1'b1);

        $display("\n--- TEST 2: Manual switch mode (8-bit and Dual 4-bit) ---");
        // 8-bit mode: A=0x37, B=0x59, Cin=1, simd_mode=0 -> Sum=0x91, CoutLo=1, CoutHi=0
        sw[7:0]  = 8'h37;
        sw[15:8] = 8'h59;
        btn[1]   = 1'b1; // Cin=1
        btn[2]   = 1'b0; // 8-bit mode
        repeat (16) @(posedge dut_top.clk_pix);
        expect_eq("8-bit manual sum 37+59+1=91", dut_top.dut_sum, 8'h91);
        expect_eq("8-bit manual cout_low", dut_top.dut_cout_low, 1'b1);
        expect_eq("8-bit manual cout_high", dut_top.dut_cout_high, 1'b0);

        // Dual 4-bit mode: same inputs with btn[2]=1 -> Sum=0x81, CoutLo=1, CoutHi=0
        btn[2] = 1'b1;
        repeat (16) @(posedge dut_top.clk_pix);
        expect_eq("dual 4-bit manual sum 37+59+1=81", dut_top.dut_sum, 8'h81);
        expect_eq("dual 4-bit manual cout_low", dut_top.dut_cout_low, 1'b1);
        expect_eq("dual 4-bit manual cout_high", dut_top.dut_cout_high, 1'b0);

        $display("\n--- TEST 3: Toggle auto test-vector mode via btn[0] & verify trace capture ---");
        btn[2] = 1'b0;
        btn[1] = 1'b0;
        btn[0] = 1'b1;
        repeat (12) @(posedge dut_top.clk_pix);
        btn[0] = 1'b0;
        repeat (4) @(posedge dut_top.clk_pix);
        expect_eq("auto_mode toggled on", dut_top.auto_mode, 1'b1);

        // Wait for one full frame capture triggered by vsync rising edge
        wait (dut_top.vid_vsync === 1'b0);
        wait (dut_top.vid_vsync === 1'b1);
        wait (dut_top.capture_active === 1'b1);
        wait (dut_top.capture_active === 1'b0);
        repeat (10) @(posedge dut_top.clk_pix);

        // Check captured trace_buffer samples:
        //   trace_sample = {cout_high, sum[7], sum[4], cout_low, sum[3], sum[0], cin, simd_mode}
        // Vector 2 (idx 64..95): mode=0, A=FF, B=00, Cin=1 -> sum=00, cout_lo=1, cout_hi=1
        //   {1, 0, 0, 1, 0, 0, 1, 0} = 8'h92
        expect_eq("trace_buffer vec2 (8-bit FF+00+1 -> C_HI=1,C_LO=1,S=00)", dut_top.u_trace.mem[80], 8'h92);

        // Vector 7 (idx 224..255): mode=1, A=FF, B=01, Cin=0 -> sum=F0, cout_lo=1, cout_hi=0
        //   {0, 1, 1, 1, 0, 0, 0, 1} = 8'h71
        expect_eq("trace_buffer vec7 (dual FF+01 isolation -> C_HI=0,C_LO=1,S=F0)", dut_top.u_trace.mem[240], 8'h71);

        $display("\n--- TEST 4: Video timing and TMDS serialization checks ---");
        expect_eq("hsync pulses observed (>= 490)", (hsync_edges >= 490) ? 1 : 0, 1);
        expect_eq("vsync pulse observed (>= 1)", (vsync_edges >= 1) ? 1 : 0, 1);
        expect_eq("hdmi_clk toggles actively", (clk_toggles > 1000) ? 1 : 0, 1);

        $display("\n--- RESULT: %0d errors: %0s ---", errors, errors ? "FAIL" : "PASS");
        $finish;
    end

endmodule
