# Part III: Verilog & FPGA Implementation

This folder contains all Verilog HDL, testbenches, simulation logs, annotated waveforms, board wrappers, constraints, Vivado `.xpr` projects, synthesized schematics, and hardware captures for the **Real Digital Boolean Board** (`xc7s50csga324-1`, 100 MHz clock), covering both **Part I (4-bit Carry-Lookahead Adder)** and **Part II (8-bit SIMD Reconfigurable Adder)**.

## Directory Structure

| Folder | Contents |
|---|---|
| `Verilog/` | Behavioral Verilog RTL (`cla4`, `cla4_reg`, `simd8`, `simd8_reg`), 7-segment Boolean Board tops, exhaustive Icarus Verilog testbenches (265,293 checks, 0 errors), simulation logs, annotated waveform PNGs, and Vivado Tcl build scripts |
| `vivado_projects/` | Complete Vivado 2019.2 `.xpr` projects (RTL, constraints, board wrappers, HDMI scope, and `fpga_simd_hdmi_top` bitstream/reports) |
| `Hardware_Captures/` | Selected Boolean Board & HDMI rolling-scope captures (`fpga_cla4_*`, `fpga_simd_mode0_*`, `fpga_simd_mode1_*`) and Vivado post-synthesis schematics (`fpga_cla4_top_schematic.pdf`, `fpga_simd_top_schematic.pdf`) |

## Vivado Projects (`vivado_projects/`)

All four projects target `xc7s50csga324-1` and include self-contained sources and XDC constraints under their `.srcs/` directories:

| Project | Part | Top Module | Description |
|---|---|---|---|
| `vivado_projects/fpga_cla4_top/fpga_cla4_top.xpr` | Part I (4-bit CLA) | `fpga_cla4_top` | Registered 4-bit CLA with switches, buttons, LEDs, self-test, 4 probe taps (`B13, E12, A13, C14`), and 5 dedicated DSO PMOD pins (`pmod[4:0] = {cout, sum}` on `B15, A15, B17, A17, B16`) |
| `vivado_projects/fpga_cla4_hdmi_top/fpga_cla4_hdmi_top_bhargav.xpr` | Part I (4-bit CLA) | `fpga_cla4_hdmi_top` | Adds 640×480 @ 60 Hz DVI-D/HDMI rolling scope (`hdmi_roll_scope`, `hdmi_tx`, `tmds_enc`), routed `.bit` and reports (`WNS = 0.574 ns`) |
| `vivado_projects/fpga_simd_top/fpga_simd_top_bhargav.xpr` | Part II (8-bit SIMD) | `fpga_simd_top` | Registered 8-bit SIMD CLA (`simd_adder8_reg`) with mode toggle, self-test, LEDs, 4 probe taps, 9 dedicated DSO PMOD pins (`pmod[8:0] = {cout1, sum}` on `B15..B18` + `B14`), routed `.bit` and reports (`WNS = 5.735 ns`) |
| `vivado_projects/fpga_simd_hdmi_top/fpga_simd_hdmi_top_bhargav.xpr` | Part II (8-bit SIMD) | `fpga_simd_hdmi_top` | Adds 640×480 @ 60 Hz HDMI rolling scope alongside LEDs and 9 PMOD DSO pins; includes routed `.bit` and reports (`WNS = 0.600 ns`) |

## Standalone Verilog & Simulation (`Verilog/`)

See [Verilog/README.md](Verilog/README.md) for full details on the behavioral RTL, 7-segment display board tops, test vectors, and Vivado batch Tcl scripts (`scripts/create_project.tcl`, `scripts/build.tcl`).

To re-run all Icarus Verilog testbenches from `Part3-Verilog-FPGA/Verilog/`:

```bash
bash scripts/run_sim.sh
```
