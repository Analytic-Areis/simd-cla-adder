# Creates a Vivado project for the 4-bit CLA HDMI Visualizer (Part I).
# Usage, from this folder (fpga/4-bit/):
#   vivado -mode batch -source scripts/create_project.tcl

set top  fpga_cla4_top
set part xc7s50csga324-1
set root [file normalize [file dirname [info script]]/..]

create_project vlsi_fpga_cla4 $root/vivado/vlsi_fpga_cla4 -part $part -force

add_files -fileset sources_1 [list \
    $root/rtl/cla4.v \
    $root/rtl/cla4_reg.v \
    $root/rtl/cla_4bit.v \
    $root/rtl/clk_gen.v \
    $root/rtl/video_timing.v \
    $root/rtl/trace_buffer.v \
    $root/rtl/font_rom.v \
    $root/rtl/input_mux_and_sequencer.v \
    $root/rtl/hdmi_renderer.v \
    $root/rtl/dvi_tx.v \
    $root/board/fpga_cla4_top.v ]
add_files -fileset constrs_1 [list $root/constraints/fpga_cla4_top.xdc]

set_property top $top [get_filesets sources_1]

add_files -fileset sim_1 [list \
    $root/tb/tb_cla4.v $root/tb/tb_cla4_reg.v $root/tb/tb_fpga_cla4_top.v ]
set_property top tb_cla4 [get_filesets sim_1]
set_property -name {xsim.simulate.runtime} -value {1ms} -objects [get_filesets sim_1]

update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
puts "Project created: $root/vivado/vlsi_fpga_cla4/vlsi_fpga_cla4.xpr, top $top"
