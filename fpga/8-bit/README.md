# FPGA, Part II: 8-bit SIMD CLA HDMI Visualizer (`fpga/8-bit/`)

Verilog for the 8-bit SIMD-reconfigurable CLA (`cla4`, `simd8`, `simd8_reg`, `simd_cla_8bit`) wrapped in a 640×480 @ ~60 Hz DVI-D (`TMDS_33`) HDMI visualizer for the RealDigital Boolean Board (`xc7s50csga324-1`).

## Controls (Boolean Board)
- `btn[0]`: Toggle **Manual Switch Mode** / **Auto Test-Vector Mode** (debounced)
- Manual mode: `sw[7:0] = A[7:0]`, `sw[15:8] = B[7:0]`, `btn[1] = Cin`, `btn[2] = simd_mode` (`0` = 8-bit, `1` = dual 4-bit)
- HDMI output: top half live text dashboard (`MODE`, `A`, `B`, `CIN`, `SUM`/`SUM_H/L`, `COUT`/`C_H/L`), bottom half 8-channel logic analyzer waveforms (`MODE`, `CIN`, `S[0]`, `S[3]`, `C_LO`, `S[4]`, `S[7]`, `C_HI`) captured per frame in `trace_buffer`.

## Modules
| File | Role |
|---|---|
| `rtl/cla4.v`, `rtl/simd8.v`, `rtl/simd8_reg.v`, `rtl/simd_cla_8bit.v` | Part-II 8-bit SIMD CLA DUT |
| `rtl/clk_gen.v` | Single `MMCME2_BASE`: 100 MHz → 25 MHz (`clk_pix`), 125 MHz (`clk_tmds`), `rst_n` |
| `rtl/input_mux_and_sequencer.v` | Debounced `btn[0]` toggle, manual switches, Part-III test-vector ROM |
| `rtl/trace_buffer.v` | 640×8-bit dual-port RAM triggered on `vsync` rising edge |
| `rtl/video_timing.v` | 640×480 VGA/DVI timing (`hsync`, `vsync`, `de`) |
| `rtl/font_rom.v`, `rtl/hdmi_renderer.v` | Split-screen dashboard + 8-channel digital waveform plotter |
| `rtl/dvi_tx.v` | 3× TMDS 8b/10b encoders + 4× Master/Slave `OSERDESE2` + `OBUFDS` |
| `board/fpga_simd8_top.v` | Top-level HDMI wrapper |
| `constraints/fpga_simd8_top.xdc` | Boolean Board `clk_100`, `sw[15:0]`, `btn[3:0]`, `hdmi_clk_p/n`, `hdmi_tx_p/n[2:0]` |

## Simulation & Vivado
```bash
bash scripts/run_sim.sh
vivado -mode batch -source scripts/create_project.tcl
vivado -mode batch -source scripts/build.tcl
```
