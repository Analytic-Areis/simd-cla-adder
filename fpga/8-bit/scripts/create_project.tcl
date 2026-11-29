# Creates a Vivado project for the 8-bit SIMD CLA HDMI Visualizer (Part II).
# Usage, from this folder (fpga/8-bit/):
#   vivado -mode batch -source scripts/create_project.tcl

set top  fpga_simd8_top
set part xc7s50csga324-1
set root [file normalize [file dirname [info script]]/..]

create_project vlsi_fpga_simd8 $root/vivado/vlsi_fpga_simd8 -part $part -force

add_files -fileset sources_1 [list \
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
add_files -fileset constrs_1 [list $root/constraints/fpga_simd8_top.xdc]

set_property top $top [get_filesets sources_1]

add_files -fileset sim_1 [list \
    $root/tb/tb_simd8.v $root/tb/tb_simd8_reg.v $root/tb/tb_fpga_simd8_top.v ]
set_property top tb_simd8 [get_filesets sim_1]
set_property -name {xsim.simulate.runtime} -value {1ms} -objects [get_filesets sim_1]

update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
puts "Project created: $root/vivado/vlsi_fpga_simd8/vlsi_fpga_simd8.xpr, top $top"
