# 4-Bit CLA & 8-Bit SIMD-Reconfigurable Adder (TSMC 180 nm & FPGA)

VLSI Design Course Project implementing a registered 4-bit Carry-Lookahead Adder (Part I), an 8-bit SIMD-reconfigurable CLA (Part II) in TSMC 180 nm CMOS, and an FPGA hardware implementation on the Real Digital Boolean Board (`xc7s50csga324-1`) with HDMI oscilloscope visualization (Part III).

## Repository Structure

| Path | Contents |
|---|---|
| `4-bit-Carry-Lookahead-Adder/` | **Part I:** MAGIC layouts (`Logic_Gates/`, `D_Flip_Flop/`, `Intermediate_Blocks/`, `Full_Layout/`, `screenshots/`, `layout_summary.json`), pre/post-layout NGSPICE netlists (`NGSPICE/`), `Technology Files/`, and `MAGIC/generator/` experiment runners |
| `8-bit-SIMD-Reconfigurable-Adder/` | **Part II:** MAGIC layouts (`Logic_Gates/`, `D_Flip_Flop/`, `Intermediate_Blocks/`, `Full_Layout/`, `screenshots/`, `layout_summary.json`), pre/post-layout NGSPICE netlists (`NGSPICE/`), `Technology Files/`, and `MAGIC/generator/` experiment runners |
| `Part-3/` | **Part III:** `Verilog/` (behavioral RTL, 7-segment Boolean Board tops, constraints, Icarus Verilog testbenches, logs, waveform plots, Tcl build scripts), `vivado_projects/` (all four Vivado 2019.2 `.xpr` projects, including `fpga_simd_hdmi_top` reports/bitstream), and `Hardware_Captures/` (selected Boolean Board & HDMI scope captures and synthesized schematics) |
| `presentation/` | Final evaluation slides (`finalEval.pdf`, `finalEval_handout.pdf`, LaTeX source, and figures) |
| `Project_Report.pdf` | Final two-column IEEE project report (`17` pages) |
| `Project_Report_Single_Column.pdf` | Clean single-column, 1.5-spaced project report (`27` pages) |
| `Course_project.pdf` | Course project specification |
| `dump/` | Auxiliary working files (`report/` LaTeX sources & figures, `guide/` HTML pages, `fpga_photos/` raw `.HEIC` captures) |

## Circuit & Architecture Highlights

- **4-bit CLA (`adder4`, `cla4_reg`):** Prefix carry tree with OR-type transmit ($t_i = a_i + b_i$), unit-sized NAND2 / NOR2 / AOI21 / OAI21 front-end gates, transmission-gate XOR (`xor_tg6_x1`) sums, and an optimised TSPC D flip-flop (`dff_tspc_opt`).
- **8-bit SIMD Adder (`simd8`, `reg_simd8`):** Two `adder4` blocks coupled through a carry-gating cell (`cin_hi = cout_lo & ~SIMD_MODE`), operating as one 8-bit adder in mode `0` or two independent 4-bit adders in mode `1`, compared against a directly wired baseline (`base8`, `reg_base8`) and a static-mode variant (`reg_simdnm8`).
- **FPGA & HDMI Visualizer (`Part-3/`):** Behavioral RTL verified across 265,293 Icarus Verilog checks (0 errors) plus four Vivado 2019.2 `.xpr` projects (`fpga_cla4_top`, `fpga_cla4_hdmi_top`, `fpga_simd_top`, `fpga_simd_hdmi_top`) driving Boolean Board switches/LEDs, 4 trigger/control probes, dedicated DSO PMOD outputs (5 pins `{cout, sum[3:0]}` for 4-bit CLA; 9 pins `{cout1, sum[7:0]}` for 8-bit SIMD), and a 640×480 @ 60 Hz DVI-D rolling scope.

## Post-Layout Results (TSMC 180 nm)

All numbers are post-layout from the extracted netlists (`Project_Report.pdf`).

| Quantity | Value |
|---|---|
| `dff_tspc_opt` timing (43.98 fF load): $t_{cq}$ / $t_{su}$ / $t_{hold}$ | 172.6 / 28.0 / 41.0 ps |
| Combinational 4-bit CLA worst delay $t_{pd,\max}$ (all input changes) | 693.74 ps |
| Formula limit $1 / (t_{cq} + t_{pd,\max} + t_{su})$ | 1.118 GHz (894.34 ps) |
| **Shortest working clock, registered 4-bit CLA (`cla4_reg`)** | **880.9 ps (1.135 GHz)** |
| Average power $P_{\text{avg}}$ at 880.9 ps | 3.6012 mW |
| Registered 8-bit clock: `reg_base8` / `reg_simd8` (mode 0) / `reg_simd8` (mode 1) | 1250.0 / 1390.6 / 921.9 ps |

## Layouts

Every layout passes DRC with 0 errors and matches its schematic in LVS.

| Layout | Size ($\lambda$) | Area ($\mu\text{m}^2$) | Transistors |
|---|---|---|---|
| `dff_tspc_opt` | 155 × 136 | 170.7 | 11 |
| `adder4` | 1115 × 432 | 3,901.6 | 178 |
| **`cla4_reg`** | 1270 × 728 | **7,488.9** | 332 |
| `simd8` | 1115 × 1024 | 9,248.3 | 364 |
| `base8` | 1115 × 876 | 7,911.6 | 356 |
| `reg_simd8` | 1279 × 1616 | 16,741.6 | 672 |
| `reg_simdnm8` | 1279 × 1616 | 16,741.6 | 661 |
| `reg_base8` | 1279 × 1468 | 15,208.3 | 642 |

## Running Experiments & Simulations

### Part I (NGSPICE Timing, Sweeps & Power)

```bash
cd 4-bit-Carry-Lookahead-Adder/MAGIC/generator/cells && ./run_measure.sh
```

Low-voltage $f_{\max}$ and power sweep (`undervolt.py`):

```bash
cd 4-bit-Carry-Lookahead-Adder/MAGIC/generator/cells && python3 undervolt.py
```

### Part II (8-bit SIMD NGSPICE Measurements)

```bash
cd 8-bit-SIMD-Reconfigurable-Adder/MAGIC/generator && DISPLAY=:6 ./run_measure.sh && ./run_reg.sh
```

### Part III (Verilog Simulation & Vivado Projects)

Run all Icarus Verilog testbenches (results logged to `Part-3/Verilog/sim_logs/`):

```bash
bash Part-3/Verilog/scripts/run_sim.sh
```

Open any of the four Vivado 2019.2 `.xpr` projects under `Part-3/vivado_projects/` (`fpga_cla4_top`, `fpga_cla4_hdmi_top`, `fpga_simd_top`, `fpga_simd_hdmi_top`) — see [Part-3/README.md](Part-3/README.md) for board controls, probe pinouts, hardware captures, and batch Tcl instructions.
