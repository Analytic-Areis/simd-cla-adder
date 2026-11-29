#!/usr/bin/env python3
"""Floor plan of the registered circuit, to scale, from the same rows the layout builder places
(magic/layout6.py) and the cell widths it measured (layout6_summary.json). Writes documentation/figures/floorplan6.png."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402

GEN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GEN / "magic"))
import layout6 as P1                                   # noqa: E402

COL = {"fi": ("#cfe0f3", "input flip-flops"), "pg": ("#d5ecd0", "P/G gates"), "cl": ("#f7e3c6", "carry gates"),
       "x": ("#f6d0dc", "TG6 sum"), "fo": ("#ddd6ee", "output flip-flops")}


def main():
    size = {k: v["width_lambda"] for k, v in json.loads((GEN / "magic" / "layout6_summary.json").read_text()).items()}
    label, sizes, flips, tag = P1.final_design()
    adder = P1.build(label, sizes, flips, "adder4")
    by = {i[0]: i for i in adder.instances}
    pg = [f"{g}{i}" for i in range(4) for g in ("nand", "nor", "aoi", "oai")]
    carry = [i[0] for i in P1.carry_order(adder)]
    rows = [([f"fo_s{i}" for i in range(4)], "Row 0: output flip-flops"),
            (["fi_c0"] + [f"x{i}" for i in range(4)] + ["fo_c4"], "Row 1: c0 FF | sum (TG6) | c4 FF"),
            (carry + ["fi_b3"], "Row 2: carry tree | FF b3"),
            (pg + ["fi_a3"], "Row 3: P/G gates | FF a3"),
            ([f"fi_a{i}" for i in range(3)] + [f"fi_b{i}" for i in range(3)], "Row 4: input flip-flops")]
    ff_w = size[P1.final_dff().name]
    fig, ax = plt.subplots(figsize=(11, 5.2))
    for r, (insts, name) in enumerate(rows):
        x, y = 0, r * P1.PITCH
        for inst in insts:
            kind = inst[:2] if inst[:2] in ("fi", "fo") else ("pg" if inst in pg else ("x" if inst[0] == "x" and inst[1:].isdigit() else "cl"))
            w = ff_w if kind in ("fi", "fo") else size[by[inst][1].name]
            ax.add_patch(plt.Rectangle((x, y), w, 136, fc=COL[kind][0], ec="#555", lw=0.6))
            ax.text(x + w / 2, y + 68, inst, ha="center", va="center", fontsize=5.5, rotation=90)
            x += w
        ax.text(x + 12, y + 68, name, va="center", fontsize=7)
    ax.set_xlim(-20, 1650)
    ax.set_ylim(-60, 5 * P1.PITCH)
    ax.set_aspect("equal")
    ax.axis("off")
    for k, (c, lab) in COL.items():
        ax.add_patch(plt.Rectangle((0, 0), 0, 0, fc=c, ec="#555", label=lab))
    ax.legend(loc="lower center", ncol=5, fontsize=7, frameon=False, bbox_to_anchor=(0.45, -0.06))
    ax.set_title("Bhargav-2025102061-1.7-floorplan   (registered circuit, to scale, lambda)", fontsize=9)
    out = GEN / "documentation" / "figures" / "floorplan6.png"
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print("wrote", out)


if __name__ == "__main__":
    main()
