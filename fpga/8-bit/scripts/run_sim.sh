#!/bin/bash
# Compile and run every 8-bit SIMD CLA testbench with Icarus Verilog.
# Logs and VCD files go to sim/, and logs are mirrored to sim_logs/.
set -e
FPGA="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$FPGA/sim" "$FPGA/sim_logs"
cd "$FPGA/sim"

CORE_RTL="$FPGA/rtl/cla4.v $FPGA/rtl/simd8.v $FPGA/rtl/simd8_reg.v $FPGA/rtl/simd_cla_8bit.v"
HDMI_RTL="$FPGA/rtl/clk_gen.v $FPGA/rtl/video_timing.v $FPGA/rtl/trace_buffer.v \
          $FPGA/rtl/font_rom.v $FPGA/rtl/input_mux_and_sequencer.v \
          $FPGA/rtl/hdmi_renderer.v $FPGA/rtl/dvi_tx.v"
BOARD="$FPGA/board/fpga_simd8_top.v"
STUBS="$FPGA/tb/xilinx_sim_stubs.v"

status=0
run() {
    name=$1; shift
    iverilog -g2005 -Wall -o "$name.vvp" "$@" 2> "$name.compile.log" || { cat "$name.compile.log"; cp "$name.compile.log" "$FPGA/sim_logs/"; status=1; return; }
    vvp -n "$name.vvp" > "$name.log"
    cp "$name.compile.log" "$name.log" "$FPGA/sim_logs/"
    result=$(grep -- "--- RESULT" "$name.log" || echo "no result line")
    echo "$name: $result"
    grep -q "PASS" <<< "$result" || status=1
}

run tb_simd8          $CORE_RTL "$FPGA/tb/tb_simd8.v"
run tb_simd8_reg      $CORE_RTL "$FPGA/tb/tb_simd8_reg.v"
run tb_fpga_simd8_top $CORE_RTL $HDMI_RTL $BOARD $STUBS "$FPGA/tb/tb_fpga_simd8_top.v"
exit $status
