#!/usr/bin/env python3
"""Plot of the supply-voltage sweep (results/final/undervolt.json): maximum clock, average power and energy per
cycle against VDD, post-layout registered adder. Writes documentation/figures/undervolt.png."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402

GEN = Path(__file__).resolve().parents[1]


def main():
    rows = json.loads((GEN / "results" / "final" / "undervolt.json").read_text())
    ok = [r for r in rows if r["works"]]
    bad = [r for r in rows if not r["works"]]
    v = [r["vdd"] for r in ok]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    series = [("fmax_ghz", "Maximum clock (GHz)", "#1f5fa8", 1), ("pavg_uw", "Average power (µW)", "#b8362f", 1),
              ("energy_per_cycle_pj", "Energy per cycle (pJ)", "#2f7d4f", 1)]
    for ax, (key, label, colour, _) in zip(axes, series):
        ax.plot(v, [r[key] for r in ok], "o-", color=colour, lw=1.6, ms=4)
        ax.set_yscale("log")
        ax.set_xlabel("VDD (V)")
        ax.set_ylabel(label)
        ax.grid(True, which="both", color="#ddd", lw=0.5)
        for b in bad:
            ax.axvline(b["vdd"], color="#888", ls=":", lw=1)
        ax.set_xlim(min(r["vdd"] for r in rows) - 0.05, 1.85)
    if bad:
        axes[0].text(max(b["vdd"] for b in bad) + 0.01, axes[0].get_ylim()[0] * 1.3, "fails", fontsize=7, color="#555")
    fig.suptitle("Bhargav-2025102061-1.12-undervolting   (registered adder, post-layout)", fontsize=9)
    fig.tight_layout()
    out = GEN / "documentation" / "figures" / "undervolt.png"
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print("wrote", out)


if __name__ == "__main__":
    main()
