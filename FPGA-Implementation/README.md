# FPGA Implementation (Part III)

This folder clubs together all Verilog HDL, testbenches, board wrappers, constraints, and Vivado `.xpr` projects for the **Real Digital Boolean Board** (`xc7s50csga324-1`, 100 MHz clock), covering both **Part I (4-bit Carry-Lookahead Adder)** and **Part II (8-bit SIMD Reconfigurable Adder)**.

## Directory Structure

| Folder | Contents |
|---|---|
| `vivado_projects/` | Complete Vivado 2019.2 `.xpr` projects (RTL, constraints, board wrappers, HDMI scope, and `fpga_simd_hdmi_top` bitstream/reports) |
| `Verilog/` | Behavioral Verilog RTL (`cla4`, `cla4_reg`, `simd8`, `simd8_reg`), 7-segment Boolean Board tops, exhaustive Icarus Verilog testbenches (265,293 checks, 0 errors), simulation logs, annotated waveform PNGs, and Vivado Tcl build scripts |

## Vivado Projects (`vivado_projects/`)

All four projects target `xc7s50csga324-1` and include self-contained sources and XDC constraints under their `.srcs/` directories:

| Project | Part | Top Module | Description |
|---|---|---|---|
| `vivado_projects/fpga_cla4_top/fpga_cla4_top.xpr` | Part I (4-bit CLA) | `fpga_cla4_top` | Registered 4-bit CLA with switches, buttons, LEDs, self-test, and 4-channel logic-analyzer probe outputs (`B13`, `E12`, `A13`, `C14`) |
| `vivado_projects/fpga_cla4_hdmi_top/fpga_cla4_hdmi_top.xpr` | Part I (4-bit CLA) | `fpga_cla4_hdmi_top` | Adds 640×480 @ 60 Hz DVI-D/HDMI rolling scope (`hdmi_roll_scope`, `hdmi_tx`, `tmds_enc`) over `TMDS_33` |
| `vivado_projects/fpga_simd_top/fpga_simd_top.xpr` | Part II (8-bit SIMD) | `fpga_simd_top` | Registered 8-bit SIMD CLA (`simd_adder8_reg`) with 8-bit/dual-4-bit mode toggle, self-test, LEDs, and probe outputs |
| `vivado_projects/fpga_simd_hdmi_top/fpga_simd_hdmi_top.xpr` | Part II (8-bit SIMD) | `fpga_simd_hdmi_top` | Adds 640×480 @ 60 Hz HDMI rolling scope; includes completed `synth_1` / `impl_1` runs, reports (WNS = 0.846 ns, 2004 LUTs, 389 FFs), and `fpga_simd_hdmi_top.bit` |

## Standalone Verilog & Simulation (`Verilog/`)

See [Verilog/README.md](Verilog/README.md) for full details on the behavioral RTL, 7-segment display board tops, test vectors, and Vivado batch Tcl scripts (`scripts/create_project.tcl`, `scripts/build.tcl`).

To re-run all Icarus Verilog testbenches from `FPGA-Implementation/Verilog/`:

```bash
bash scripts/run_sim.sh
```
