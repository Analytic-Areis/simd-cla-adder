## ==============================================================================
## Vivado constraints for fpga_cla4_top (4-bit CLA HDMI Visualizer)
## Board: RealDigital Boolean Board (Xilinx Spartan-7 xc7s50csga324-1)
## Pins verified against RealDigital's master Boolean Board XDC.
## ==============================================================================

set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.CONFIG.UNUSEDPIN Pullnone [current_design]

## ------------------------------------------------------------------------------
## 1. 100 MHz System Clock
## ------------------------------------------------------------------------------
set_property -dict { PACKAGE_PIN F14 IOSTANDARD LVCMOS33 } [get_ports { clk_100 }]
create_clock -period 10.000 -name sys_clk_pin -waveform {0.000 5.000} -add [get_ports { clk_100 }]

## ------------------------------------------------------------------------------
## 2. Slide Switches SW0 to SW15
##    SW[3:0] = A[3:0], SW[11:8] = B[3:0] (remaining switches constrained)
## ------------------------------------------------------------------------------
set_property -dict { PACKAGE_PIN V2 IOSTANDARD LVCMOS33 } [get_ports { sw[0] }]
set_property -dict { PACKAGE_PIN U2 IOSTANDARD LVCMOS33 } [get_ports { sw[1] }]
set_property -dict { PACKAGE_PIN U1 IOSTANDARD LVCMOS33 } [get_ports { sw[2] }]
set_property -dict { PACKAGE_PIN T2 IOSTANDARD LVCMOS33 } [get_ports { sw[3] }]
set_property -dict { PACKAGE_PIN T1 IOSTANDARD LVCMOS33 } [get_ports { sw[4] }]
set_property -dict { PACKAGE_PIN R2 IOSTANDARD LVCMOS33 } [get_ports { sw[5] }]
set_property -dict { PACKAGE_PIN R1 IOSTANDARD LVCMOS33 } [get_ports { sw[6] }]
set_property -dict { PACKAGE_PIN P2 IOSTANDARD LVCMOS33 } [get_ports { sw[7] }]
set_property -dict { PACKAGE_PIN P1 IOSTANDARD LVCMOS33 } [get_ports { sw[8] }]
set_property -dict { PACKAGE_PIN N2 IOSTANDARD LVCMOS33 } [get_ports { sw[9] }]
set_property -dict { PACKAGE_PIN N1 IOSTANDARD LVCMOS33 } [get_ports { sw[10] }]
set_property -dict { PACKAGE_PIN M2 IOSTANDARD LVCMOS33 } [get_ports { sw[11] }]
set_property -dict { PACKAGE_PIN M1 IOSTANDARD LVCMOS33 } [get_ports { sw[12] }]
set_property -dict { PACKAGE_PIN L1 IOSTANDARD LVCMOS33 } [get_ports { sw[13] }]
set_property -dict { PACKAGE_PIN K2 IOSTANDARD LVCMOS33 } [get_ports { sw[14] }]
set_property -dict { PACKAGE_PIN K1 IOSTANDARD LVCMOS33 } [get_ports { sw[15] }]

## ------------------------------------------------------------------------------
## 3. Pushbuttons BTN0 to BTN3
##    BTN0: toggle Manual / Auto mode, BTN1: Cin (manual mode)
## ------------------------------------------------------------------------------
set_property -dict { PACKAGE_PIN J2 IOSTANDARD LVCMOS33 } [get_ports { btn[0] }]
set_property -dict { PACKAGE_PIN J5 IOSTANDARD LVCMOS33 } [get_ports { btn[1] }]
set_property -dict { PACKAGE_PIN H2 IOSTANDARD LVCMOS33 } [get_ports { btn[2] }]
set_property -dict { PACKAGE_PIN J1 IOSTANDARD LVCMOS33 } [get_ports { btn[3] }]

## ------------------------------------------------------------------------------
## 4. HDMI Output (TMDS_33, 640x480 @ ~60 Hz DVI-D)
## ------------------------------------------------------------------------------
set_property -dict { PACKAGE_PIN R14 IOSTANDARD TMDS_33 } [get_ports { hdmi_clk_p }]
set_property -dict { PACKAGE_PIN T14 IOSTANDARD TMDS_33 } [get_ports { hdmi_clk_n }]

set_property -dict { PACKAGE_PIN R15 IOSTANDARD TMDS_33 } [get_ports { hdmi_tx_p[0] }]
set_property -dict { PACKAGE_PIN T15 IOSTANDARD TMDS_33 } [get_ports { hdmi_tx_n[0] }]
set_property -dict { PACKAGE_PIN R16 IOSTANDARD TMDS_33 } [get_ports { hdmi_tx_p[1] }]
set_property -dict { PACKAGE_PIN R17 IOSTANDARD TMDS_33 } [get_ports { hdmi_tx_n[1] }]
set_property -dict { PACKAGE_PIN N15 IOSTANDARD TMDS_33 } [get_ports { hdmi_tx_p[2] }]
set_property -dict { PACKAGE_PIN P16 IOSTANDARD TMDS_33 } [get_ports { hdmi_tx_n[2] }]

## ------------------------------------------------------------------------------
## 5. Timing Exceptions
##    Switches and pushbuttons are slow asynchronous human inputs.
## ------------------------------------------------------------------------------
set_false_path -from [get_ports { sw[*] btn[*] }]
