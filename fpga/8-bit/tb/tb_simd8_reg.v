`timescale 1ns / 1ps

// Testbench for the registered SIMD 8-bit adder (simd8_reg).
//   TEST 1: 2000 random vectors with the clock enable held high: each result must appear
//           one clock after its inputs are captured
//   TEST 2: clock enable pulsed every third clock: outputs must hold between enables
//   TEST 3: hint vector through the registers, both SIMD modes
// Waveform: sim/tb_simd8_reg.vcd
module tb_simd8_reg;

    reg clk = 0;
    always #5 clk = ~clk;

    reg        rst, en;
    reg  [7:0] d_a, d_b;
    reg        d_cin, d_mode;

    wire [7:0] q_s;
    wire       q_cout, q_cout_lo;
    simd8_reg dut (.clk(clk), .rst(rst), .en(en), .d_a(d_a), .d_b(d_b), .d_cin(d_cin), .d_mode(d_mode),
                   .q_s(q_s), .q_cout(q_cout), .q_cout_lo(q_cout_lo),
                   .a(), .b(), .cin(), .simd_mode(), .s(), .cout(), .cout_lo(), .cin_hi());

    // expected values, two enabled clocks behind the inputs
    reg [9:0] exp_q [0:1];
    reg [1:0] filled;
    integer   i, errors, checks;

    function [9:0] simd_model;
        input [7:0] a, b;
        input cin, mode;
        reg [4:0] lo, hi;
        begin
            lo = a[3:0] + b[3:0] + cin;
            hi = a[7:4] + b[7:4] + (mode ? 1'b0 : lo[4]);
            simd_model = {hi[4], lo[4], hi[3:0], lo[3:0]};
        end
    endfunction

    // the model shifts on every enabled edge, like the circuit
    always @(posedge clk) begin
        if (rst) begin
            filled <= 0;
        end else if (en) begin
            exp_q[1] <= exp_q[0];
            exp_q[0] <= simd_model(d_a, d_b, d_cin, d_mode);
            filled   <= {filled[0], 1'b1};
        end
    end

    // compare just before every rising edge
    always @(negedge clk) begin
        if (!rst && filled[1]) begin
            checks = checks + 1;
            if ({q_cout, q_cout_lo, q_s} !== exp_q[1]) begin
                errors = errors + 1;
                if (errors < 10)
                    $display("  FAIL t=%0t: simd8_reg %b%b%h (exp %h)", $time,
                             q_cout, q_cout_lo, q_s, exp_q[1]);
            end
        end
    end

    task apply;
        input [7:0] a, b;
        input cin, mode;
        begin
            @(posedge clk); #1;
            {d_a, d_b, d_cin, d_mode} = {a, b, cin, mode};
        end
    endtask

    initial begin
        $dumpfile("tb_simd8_reg.vcd");
        $dumpvars(0, tb_simd8_reg);
        errors = 0; checks = 0;
        rst = 1; en = 0; {d_a, d_b, d_cin, d_mode} = 0;
        repeat (3) @(posedge clk);
        #1 rst = 0;

        $display("\n--- TEST 1: 2000 random vectors, enable always on ---");
        en = 1;
        for (i = 0; i < 2000; i = i + 1)
            apply($random, $random, $random, $random);
        $display("  >> %0d checks, %0d errors", checks, errors);

        $display("\n--- TEST 2: enable every third clock ---");
        for (i = 0; i < 600; i = i + 1) begin
            @(posedge clk); #1;
            en = (i % 3 == 0);
            {d_a, d_b, d_cin, d_mode} = {$random, $random, $random, $random};
        end
        en = 1;
        $display("  >> %0d checks, %0d errors", checks, errors);

        $display("\n--- TEST 3: hint vector through the registers ---");
        for (i = 0; i < 8; i = i + 1)
            apply(8'hFF, 8'h00, i[0], i[2]);
        repeat (3) @(posedge clk);
        $display("  >> %0d checks, %0d errors", checks, errors);

        $display("\n--- RESULT: %0d checks, %0d errors: %0s ---", checks, errors, errors ? "FAIL" : "PASS");
        $finish;
    end

endmodule
