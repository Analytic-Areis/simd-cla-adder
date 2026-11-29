#!/usr/bin/env python3
"""Copy the draft 6 layouts into the draft 5 folder format, for both parts, and take MAGIC screenshots.

  <part>/MAGIC/{Logic_Gates, D_Flip_Flop, Intermediate_Blocks, Full_Layout}   .mag, .ext, extracted .spice, .magicrc
  <part>/NGSPICE/<same groups>                     <cell>_schematic.sp (pre-layout) and <cell>_extracted.spice
  <part>/NGSPICE/Pre_layout, Post_layout           the full circuits
  <part>/MAGIC/screenshots                         MAGIC windows, cell view and expanded
usage:  DISPLAY=:6 python3 organize6.py  [noshots]
"""
import json
import shutil
import sys
from pathlib import Path

GEN1 = Path(__file__).resolve().parent
DRAFT = GEN1.parents[2]
sys.path.insert(0, str(GEN1 / "cells"))

GATES = ["inv_x1", "nand2_x1", "nor2_x1", "aoi21_x1", "oai21_x1", "aoi21_fnp_x1", "oai21_fn_x1", "oai21_fnp_x1",
         "xor_tg6_x1"]
PARTS = {
    "4-bit-Carry-Lookahead-Adder": dict(
        src=GEN1 / "magic",
        groups={"Logic_Gates": GATES, "D_Flip_Flop": ["dff_tspc_opt"],
                "Intermediate_Blocks": ["pg4", "cla4", "sum4", "adder4"], "Full_Layout": ["cla4_reg"]},
        tops=["adder4", "cla4_reg"],
        shots=[("Intermediate_Blocks", "pg4"), ("Intermediate_Blocks", "cla4"), ("Intermediate_Blocks", "sum4"), ("Intermediate_Blocks", "adder4"), ("Full_Layout", "cla4_reg"), ("Logic_Gates", "xor_tg6_x1"),
               ("Logic_Gates", "aoi21_x1"), ("D_Flip_Flop", "dff_tspc_opt")]),
    "8-bit-SIMD-Reconfigurable-Adder": dict(
        src=DRAFT / "8-bit-SIMD-Reconfigurable-Adder" / "MAGIC" / "generator" / "magic",
        groups={"Logic_Gates": GATES, "D_Flip_Flop": ["dff_tspc_opt"],
                "Intermediate_Blocks": ["pg4", "cla4", "sum4", "adder4", "carry_gate"],
                "Full_Layout": ["simd8", "base8", "reg_simd8", "reg_simdnm8", "reg_base8"]},
        tops=["simd8", "base8", "reg_simd8", "reg_simdnm8", "reg_base8"],
        shots=[("Full_Layout", "simd8"), ("Full_Layout", "base8"), ("Full_Layout", "reg_simd8"),
               ("Full_Layout", "reg_simdnm8"), ("Intermediate_Blocks", "carry_gate")]),
}


def main():
    for part, cfg in PARTS.items():
        proj, src = DRAFT / part, cfg["src"]
        magicrc = "\n".join(f"addpath ../{g}" for g in cfg["groups"]) + "\n"
        for group, names in cfg["groups"].items():
            mdir, ndir = proj / "MAGIC" / group, proj / "NGSPICE" / group
            for d in (mdir, ndir):
                if d.exists():
                    shutil.rmtree(d)
                d.mkdir(parents=True)
            (mdir / ".magicrc").write_text(magicrc)
            for n in names:
                for ext in (".mag", ".ext", ".spice"):
                    if (src / f"{n}{ext}").exists():
                        shutil.copy(src / f"{n}{ext}", mdir / f"{n}{ext}")
                sch = next((d / f"{n}_schematic.sp" for d in (src, GEN1 / "magic") if (d / f"{n}_schematic.sp").exists()), None)
                if sch:
                    shutil.copy(sch, ndir / f"{n}_schematic.sp")
                if (src / f"{n}.spice").exists():
                    shutil.copy(src / f"{n}.spice", ndir / f"{n}_extracted.spice")
        for d, suffix in (("Pre_layout", "schematic.sp"), ("Post_layout", "extracted.spice")):
            out = proj / "NGSPICE" / d
            if out.exists():
                shutil.rmtree(out)
            out.mkdir(parents=True)
            for top in cfg["tops"]:
                f = src / (f"{top}_schematic.sp" if suffix == "schematic.sp" else f"{top}.spice")
                if f.exists():
                    shutil.copy(f, out / f"{top}_{suffix}")
        for js in src.glob("layout6*_summary.json"):
            shutil.copy(js, proj / "MAGIC" / "layout_summary.json")
        if "noshots" not in sys.argv:
            from magic_shot import shoot
            shots = proj / "MAGIC" / "screenshots"
            shots.mkdir(exist_ok=True)
            for group, cell in cfg["shots"]:
                for e in (False, True):
                    png = shots / f"{cell}_{'expanded' if e else 'cells'}.png"
                    try:
                        shoot(str(proj / "MAGIC" / group), cell, str(png), expand=e)
                        print("shot", part, png.name, flush=True)
                    except Exception as exc:
                        print("no shot", png.name, str(exc)[:120], flush=True)
        print("organized", part, flush=True)


if __name__ == "__main__":
    main()
