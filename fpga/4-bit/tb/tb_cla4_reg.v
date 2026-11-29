`timescale 1ns / 1ps

// Testbench for the registered 4-bit CLA (cla4_reg).
//   TEST 1: 2000 random vectors with the clock enable held high: each result must appear
//           one clock after its inputs are captured, as in the Part I timing
//   TEST 2: clock enable pulsed every third clock: outputs must hold between enables
//   TEST 3: hint vector through the registers (A = 4'hF, B = 4'h0, Cin toggling)
// Waveform: sim/tb_cla4_reg.vcd
module tb_cla4_reg;

    reg clk = 0;
    always #5 clk = ~clk;

    reg        rst, en;
    reg  [3:0] d_a, d_b;
    reg        d_cin;

    wire [3:0] q_s;
    wire       q_cout;
    cla4_reg dut (.clk(clk), .rst(rst), .en(en), .d_a(d_a), .d_b(d_b), .d_cin(d_cin),
                  .q_s(q_s), .q_cout(q_cout), .a(), .b(), .cin(), .s(), .cout());

    // expected values, two enabled clocks behind the inputs
    reg [4:0] exp_q [0:1];
    reg [1:0] filled;
    integer   i, errors, checks;

    // the model shifts on every enabled edge, like the circuit
    always @(posedge clk) begin
        if (rst) begin
            filled <= 0;
        end else if (en) begin
            exp_q[1] <= exp_q[0];
            exp_q[0] <= d_a + d_b + d_cin;
            filled   <= {filled[0], 1'b1};
        end
    end

    // compare just before every rising edge
    always @(negedge clk) begin
        if (!rst && filled[1]) begin
            checks = checks + 1;
            if ({q_cout, q_s} !== exp_q[1]) begin
                errors = errors + 1;
                if (errors < 10)
                    $display("  FAIL t=%0t: cla4_reg %b%h (exp %h)", $time,
                             q_cout, q_s, exp_q[1]);
            end
        end
    end

    task apply;
        input [3:0] a, b;
        input       cin;
        begin
            @(posedge clk); #1;
            {d_a, d_b, d_cin} = {a, b, cin};
        end
    endtask

    initial begin
        $dumpfile("tb_cla4_reg.vcd");
        $dumpvars(0, tb_cla4_reg);
        errors = 0; checks = 0;
        rst = 1; en = 0; {d_a, d_b, d_cin} = 0;
        repeat (3) @(posedge clk);
        #1 rst = 0;

        $display("\n--- TEST 1: 2000 random vectors, enable always on ---");
        en = 1;
        for (i = 0; i < 2000; i = i + 1)
            apply($random, $random, $random);
        $display("  >> %0d checks, %0d errors", checks, errors);

        $display("\n--- TEST 2: enable every third clock ---");
        for (i = 0; i < 600; i = i + 1) begin
            @(posedge clk); #1;
            en = (i % 3 == 0);
            {d_a, d_b, d_cin} = {$random, $random, $random};
        end
        en = 1;
        $display("  >> %0d checks, %0d errors", checks, errors);

        $display("\n--- TEST 3: hint vector through the registers ---");
        for (i = 0; i < 8; i = i + 1)
            apply(4'hF, 4'h0, i[0]);
        repeat (3) @(posedge clk);
        $display("  >> %0d checks, %0d errors", checks, errors);

        $display("\n--- RESULT: %0d checks, %0d errors: %0s ---", checks, errors, errors ? "FAIL" : "PASS");
        $finish;
    end

endmodule
