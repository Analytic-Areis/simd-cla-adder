#!/usr/bin/env python3
"""Copy the layouts built by hier_layout.py (MAGIC/build) into the draft 5 folders, with netlists for NGSPICE.

MAGIC/Logic_Gates, D_Flip_Flop, Intermediate_Blocks, Full_Layout   .mag, .ext and the extracted .spice
NGSPICE/<same groups>                                              schematic and extracted netlists
NGSPICE/Pre_layout, Post_layout                                    the full circuit, schematic and extracted
Each MAGIC folder gets a .magicrc that adds the other folders to the search path, so a parent finds its children.
"""
import shutil

from cellgen import config as cfg
from dff import final_dff
from final_flow import build, final_design
from registered import registered_top
from cellgen import Block

MAGIC = cfg.ROOT
PROJECT = MAGIC.parent
BUILD = cfg.PART1 / "build"
NG = PROJECT / "NGSPICE"
GROUPS = {
    "Logic_Gates": ["Inverter", "NAND_2", "NOR_2", "inv_ref", "nand2_ref", "nor2_ref", "aoi21_x1", "oai21_x1",
                    "aoi21_fnp_x1", "oai21_fn_x1", "oai21_fnp_x1", "xor_tg6_x1"],
    "D_Flip_Flop": ["dff_tspc_x1_1_1_1"],
    "Intermediate_Blocks": ["slice0", "slice1", "slice2", "slice3"],
    "Full_Layout": ["cla4_reg"],
}
REFERENCE = {"Inverter", "NAND_2", "NOR_2"}        # unchanged reference gates: placed inside the *_ref frames
MAGICRC = "\n".join(f"addpath ../{g}" for g in GROUPS) + "\n"


def schematic_netlists():
    from hier_layout import SLICES
    label, sizes, flips, tag = final_design()
    adder = build(label, sizes, flips, "adder4")
    reg = registered_top(adder, final_dff(), "cla4_reg")
    by = {i[0]: i for i in reg.instances}
    out = {}
    for _, cell, _ in reg.instances:
        out[cell.name] = cell.spice()
        out[cell.name.replace("_x1", "_ref")] = cell.spice()
    rows = {f"slice{k}": [by[n] for n in row] for k, row in enumerate(SLICES)}
    for name, insts in rows.items():
        used = {n for _, _, pins in insts for n in pins.values()}
        other = {n for nm, ins in rows.items() if nm != name for _, _, pins in ins for n in pins.values()}
        ports = sorted(n for n in used if n in other or n in reg.inputs + reg.outputs)
        out[name] = Block(name, ports, [], None, insts).spice()
    out["cla4_reg"] = reg.spice()
    return out


def main():
    sch = schematic_netlists()
    for group, names in GROUPS.items():
        mdir, ndir = MAGIC / group, NG / group
        for d in (mdir, ndir):
            if d.exists():
                shutil.rmtree(d)
            d.mkdir(parents=True)
        (mdir / ".magicrc").write_text(MAGICRC)
        for n in names:
            for ext in (".mag", ".ext", ".spice"):
                src = BUILD / f"{n}{ext}"
                if src.exists():
                    shutil.copy(src, mdir / src.name)
            if n in REFERENCE:
                continue
            # netlists: schematic (pre-layout) and extracted from the layout (post-layout)
            (ndir / f"{n}_schematic.sp").write_text(f"* {n}: schematic netlist (pre-layout)\n" + sch[n])
            shutil.copy(BUILD / f"{n}.spice", ndir / f"{n}_extracted.spice")
    # sub-cells that the other groups' .ext files reference are found through the same search path
    for d, n in (("Pre_layout", "schematic.sp"), ("Post_layout", "extracted.spice")):
        out = NG / d
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)
        for top in ("cla4_reg",):
            src = NG / "Full_Layout" / f"{top}_{n}"
            shutil.copy(src, out / src.name)
    shutil.copy(BUILD / "layout_summary.json", MAGIC / "layout_summary.json")
    print("organized")


if __name__ == "__main__":
    main()
