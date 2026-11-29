# Vivado batch build for the 8-bit SIMD CLA HDMI Visualizer top.
# Usage, from this folder (fpga/8-bit/):
#   vivado -mode batch -source scripts/build.tcl
# Outputs go to build/fpga_simd8_top/: the .bit file, utilisation, timing and power reports,
# and the post-synthesis netlist.

set top  fpga_simd8_top
set part xc7s50csga324-1
set root [file normalize [file dirname [info script]]/..]
set out  $root/build/$top
file mkdir $out

read_verilog [list \
    $root/rtl/cla4.v \
    $root/rtl/simd8.v \
    $root/rtl/simd8_reg.v \
    $root/rtl/simd_cla_8bit.v \
    $root/rtl/clk_gen.v \
    $root/rtl/video_timing.v \
    $root/rtl/trace_buffer.v \
    $root/rtl/font_rom.v \
    $root/rtl/input_mux_and_sequencer.v \
    $root/rtl/hdmi_renderer.v \
    $root/rtl/dvi_tx.v \
    $root/board/fpga_simd8_top.v ]
read_xdc $root/constraints/$top.xdc

synth_design -top $top -part $part
write_checkpoint -force $out/post_synth.dcp
write_verilog    -force -mode funcsim $out/${top}_synth_netlist.v
report_utilization -file $out/utilization_synth.rpt

opt_design
place_design
route_design
write_checkpoint -force $out/post_route.dcp
report_utilization    -file $out/utilization.rpt
report_timing_summary -file $out/timing_summary.rpt
report_power          -file $out/power.rpt
report_io             -file $out/io.rpt

write_bitstream -force $out/$top.bit
puts "Done: $out/$top.bit"
