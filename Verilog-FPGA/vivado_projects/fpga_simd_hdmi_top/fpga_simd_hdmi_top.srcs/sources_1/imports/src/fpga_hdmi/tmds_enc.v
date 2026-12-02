`timescale 1ns / 1ps
module tmds_enc (
    input  wire       clk,
    input  wire       de,
    input  wire [7:0] d,
    input  wire       c0,
    input  wire       c1,
    output reg  [9:0] q = 10'b1101010100
);
    function [3:0] ones8(input [7:0] x);
        ones8 = x[0] + x[1] + x[2] + x[3] + x[4] + x[5] + x[6] + x[7];
    endfunction
    wire [3:0] n1d  = ones8(d);
    wire       use_xnor = (n1d > 4'd4) || (n1d == 4'd4 && d[0] == 1'b0);
    wire [8:0] qm;
    assign qm[0] = d[0];
    genvar i;
    generate
        for (i = 1; i < 8; i = i + 1) begin : g_chain
            assign qm[i] = use_xnor ? ~(qm[i-1] ^ d[i]) : (qm[i-1] ^ d[i]);
        end
    endgenerate
    assign qm[8] = ~use_xnor;
    wire [3:0] n1q = ones8(qm[7:0]);
    wire [3:0] n0q = 4'd8 - n1q;
    reg  signed [4:0] cnt = 5'sd0;
    always @(posedge clk) begin
        if (!de) begin
            cnt <= 5'sd0;
            case ({c1, c0})
                2'b00:   q <= 10'b1101010100;
                2'b01:   q <= 10'b0010101011;
                2'b10:   q <= 10'b0101010100;
                default: q <= 10'b1010101011;
            endcase
        end else if (cnt == 5'sd0 || n1q == n0q) begin
            q   <= {~qm[8], qm[8], qm[8] ? qm[7:0] : ~qm[7:0]};
            cnt <= qm[8] ? cnt + $signed({1'b0, n1q}) - $signed({1'b0, n0q})
                         : cnt + $signed({1'b0, n0q}) - $signed({1'b0, n1q});
        end else if ((cnt > 5'sd0 && n1q > n0q) || (cnt < 5'sd0 && n0q > n1q)) begin
            q   <= {1'b1, qm[8], ~qm[7:0]};
            cnt <= cnt + $signed({3'b000, qm[8], 1'b0}) + $signed({1'b0, n0q}) - $signed({1'b0, n1q});
        end else begin
            q   <= {1'b0, qm[8], qm[7:0]};
            cnt <= cnt - $signed({3'b000, ~qm[8], 1'b0}) + $signed({1'b0, n1q}) - $signed({1'b0, n0q});
        end
    end
endmodule
