# FPGA, Part I: 4-bit Carry-Lookahead Adder HDMI Visualizer (`fpga/4-bit/`)

Verilog for the 4-bit CLA (`cla4`, `cla4_reg`, `cla_4bit`) wrapped in a 640×480 @ ~60 Hz DVI-D (`TMDS_33`) HDMI visualizer for the RealDigital Boolean Board (`xc7s50csga324-1`).

## Controls (Boolean Board)
- `btn[0]`: Toggle **Manual Switch Mode** / **Auto Test-Vector Mode** (debounced)
- Manual mode: `sw[3:0] = A[3:0]`, `sw[11:8] = B[3:0]`, `btn[1] = Cin`
- HDMI output: top half live text dashboard (`MODE`, `A`, `B`, `CIN`, `SUM`, `COUT`), bottom half 8-channel logic analyzer waveforms (`A[0]`, `B[0]`, `CIN`, `S[0..3]`, `COUT`) captured per frame in `trace_buffer`.

## Modules
| File | Role |
|---|---|
| `rtl/cla4.v`, `rtl/cla4_reg.v`, `rtl/cla_4bit.v` | Part-I 4-bit CLA DUT |
| `rtl/clk_gen.v` | Single `MMCME2_BASE`: 100 MHz → 25 MHz (`clk_pix`), 125 MHz (`clk_tmds`), `rst_n` |
| `rtl/input_mux_and_sequencer.v` | Debounced `btn[0]` toggle, manual switches, Part-I test-vector ROM |
| `rtl/trace_buffer.v` | 640×8-bit dual-port RAM triggered on `vsync` rising edge |
| `rtl/video_timing.v` | 640×480 VGA/DVI timing (`hsync`, `vsync`, `de`) |
| `rtl/font_rom.v`, `rtl/hdmi_renderer.v` | Split-screen dashboard + 8-channel digital waveform plotter |
| `rtl/dvi_tx.v` | 3× TMDS 8b/10b encoders + 4× Master/Slave `OSERDESE2` + `OBUFDS` |
| `board/fpga_cla4_top.v` | Top-level HDMI wrapper |
| `constraints/fpga_cla4_top.xdc` | Boolean Board `clk_100`, `sw[15:0]`, `btn[3:0]`, `hdmi_clk_p/n`, `hdmi_tx_p/n[2:0]` |

## Simulation & Vivado
```bash
bash scripts/run_sim.sh
vivado -mode batch -source scripts/create_project.tcl
vivado -mode batch -source scripts/build.tcl
```
