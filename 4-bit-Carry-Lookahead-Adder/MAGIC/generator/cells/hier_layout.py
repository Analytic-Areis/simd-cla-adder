#!/usr/bin/env python3
"""Hierarchical MAGIC layout of the registered 4-bit CLA, built from cell instances.

Levels (every level is its own .mag file, and each parent places its children with getcell):
  gate cells   inv, nand2, nor2, aoi21, oai21 (and their stack-order variants), TG6 XOR: one common height
  flip-flop    optimised TSPC
  row blocks   pg4, cla4, sum4, dff_in9, dff_out5: one row of abutted cell instances, wired above the row
  adder4       pg4, cla4 and sum4 stacked, wired in the channels between them
  cla4_reg     dff_in9, adder4 and dff_out5 stacked: the full registered circuit

Wiring rules
  * cells use only metal 1 and metal 2; each cell pin is a 5x5 metal 3 pad (via stack from metal 2)
  * a net is one horizontal metal 4 track in a channel, with a metal 3 drop from each pad (via m4c)
  * a net that has to reach more than one channel climbs a metal 5 line at the right of the layout
  * wires are 5 lambda wide on a 12 lambda pitch, so neighbouring wires are 7 lambda apart (rule: 4)
  * power: metal 1 rails along each row; GND bus on the left, VDD bus on the right of every stack

usage:  python3 hier_layout.py            build every level, check DRC (as built and flattened) and LVS
"""
import json
import re
import shutil
import sys
from pathlib import Path

from cellgen import Block, config as cfg, parse_flat
from cellgen.layout import devices_from_cell, generate, tcl_for_cell, tcl_labels
from cellgen.lvs import compare, read_extracted, schematic_devices
from candidates import INPUTS, OUTPUTS
from dff import final_dff
from final_flow import build, final_design
from registered import REG_INPUTS, REG_OUTPUTS, registered_top
from top import CARRY_ORDER, DRC_TCL, EXTRACT_TCL, PG_GROUP, magic

WORK = cfg.PART1 / "build"         # every .mag, .ext and extracted netlist is written here (generator/build)
W = 5                              # metal 3 / 4 / 5 wire width (= via size)
PITCH = 12                         # track pitch: 7 lambda between neighbouring wires
GAP = 7                            # minimum gap between two tracks on one level
EDGE = 14                          # clearance between a channel's tracks and the blocks around it
COL = 20                           # pitch of the right-hand metal 5 columns
LOGIC = dict(hn=33, hp=40, min_tracks=5)   # one common frame for every logic cell: the flip-flop's (184 lambda)
RESULTS = {}


def run(name, body):
    return magic(WORK, name, body)


def drc_count(out):
    m = re.search(r"DRC_COUNT (\d+)", out)
    return int(m.group(1)) if m else -1


def check(name, schematic, ports):
    """Extract `name` (flattened netlist), compare with the schematic, and check DRC on a flattened copy."""
    out = run(f"{name}_ext", f"load {name}\n" + EXTRACT_TCL)
    spice = WORK / f"{name}.spice"
    lay = read_extracted(spice.read_text()) if spice.exists() else []
    sch = schematic_devices(parse_flat(schematic.spice(), schematic.name))
    ok, msg = compare(lay, sch, set(ports) | {"vdd", "gnd"})
    flat = run(f"{name}_flatdrc", f"load {name}\nflatten {name}_flat\nload {name}_flat\n" + DRC_TCL + "quit -noprompt\n")
    return ok, msg, drc_count(flat)


class Master:
    """Geometry of a finished cell or block as seen by its parent."""
    def __init__(self, name, x0, y0, x1, y1, ports, gnd_taps, vdd_taps):
        self.name, self.x0, self.y0, self.x1, self.y1 = name, x0, y0, x1, y1
        self.ports = ports              # net -> (x centre of pad column, pad y0, "top" | "bottom")
        self.gnd_taps, self.vdd_taps = gnd_taps, vdd_taps   # (y0, y1, x): where a parent may join the rail


# ---------------------------------------------------------------- level 1: cells
def build_cell(cell, params):
    ports = [p for p in cell.ports if p not in ("vdd", "gnd")]
    lay = generate(cell.name, devices_from_cell(cell), ports, **{"stack_vias": True, **params})
    body = (f"cellname rename (UNNAMED) {cell.name}\n{tcl_for_cell(lay)}\n{tcl_labels(lay)}\n" + DRC_TCL +
            f"save {cell.name}\nquit -noprompt\n")
    out = run(cell.name, body)
    ok, msg, flat = check(cell.name, cell, ports)
    RESULTS[cell.name] = dict(kind="cell", drc=drc_count(out), drc_flat=flat, lvs=ok, lvs_message=msg,
                              width_lambda=lay.width, height_lambda=lay.height)
    pins = {net: (xc, ty) for net, (xc, ty, _) in lay.pin_stack.items()}
    return dict(layout=lay, pins=pins, width=lay.width, height=lay.height, vdd=lay.y_vdd, gnd=lay.y_gnd)


# ---------------------------------------------------------------- routing helpers
def pack(intervals, below_of=None):
    """Assign levels to intervals {net: (x0, x1)}. below_of[net] = nets that must sit on a lower level."""
    below_of = below_of or {}
    level, placed, left = {}, 0, set(intervals)
    while left:
        ready = sorted((n for n in left if all(m in level for m in below_of.get(n, ()) if m in intervals)),
                       key=lambda n: intervals[n][0])
        if not ready:
            raise RuntimeError(f"track order has a cycle among {sorted(left)}")
        last = None
        for n in ready:
            if last is None or intervals[n][0] >= last + GAP:
                level[n] = placed
                last = intervals[n][1]
                left.discard(n)
        placed += 1
    return level, placed


def m3(x, y0, y1):
    return ("m3", x - 2, min(y0, y1), x + 3, max(y0, y1))


def via(layer, x, y):
    return (layer, x - 2, y, x + 3, y + W)


# ---------------------------------------------------------------- level 2: one row of cells
def build_row(name, instances, cells, sides):
    """instances: (inst, cell, {pin: net}); sides: port net -> "top" | "bottom"."""
    rects, lines, x = [], [f"cellname rename (UNNAMED) {name}"], 0
    pads = {}                                             # net -> [(x, y)]
    first = cells[instances[0][1].name]
    for inst, cell, pins in instances:
        c = cells[cell.name]
        if c["height"] != first["height"] or c["vdd"] != first["vdd"]:
            raise RuntimeError(f"{name}: {cell.name} does not share the row height")
        lines.append(f"getcell {c.get('mag', cell.name)} child 0 0 parent {x} 0")
        lines.append(f"identify {inst}")
        for pin, (px, py) in c["pins"].items():
            pads.setdefault(pins[pin], []).append((x + px, py))
        x += c["width"]
    width, height = x, first["height"]
    xs = sorted(px for v in pads.values() for px, _ in v)
    if any(b - a < 9 for a, b in zip(xs, xs[1:])):
        raise RuntimeError(f"{name}: two pin columns closer than 9 lambda")

    internal = {n: v for n, v in pads.items() if len(v) > 1}
    level, nlev = pack({n: (min(p[0] for p in v) - 2, max(p[0] for p in v) + 3) for n, v in internal.items()})
    base = height + EDGE
    track_y = {n: base + level[n] * PITCH for n in internal}
    top = (base + (nlev - 1) * PITCH + W + EDGE) if nlev else height + EDGE
    bottom = -EDGE
    for n, v in internal.items():
        ty = track_y[n]
        rects.append(("m4", min(p[0] for p in v) - 2, ty, max(p[0] for p in v) + 3, ty + W))
        for px, py in v:
            rects.append(m3(px, py, ty + W))
            rects.append(via("m4c", px, ty))
    ports = {}
    for n, side in sides.items():
        if n not in pads:
            raise RuntimeError(f"{name}: port {n} has no pin")
        if side == "local":                               # an I/O pin: labelled on its own pad, not routed
            px, py = pads[n][0]
            ports[n] = (px, py, "local")
            rects.append(("m3", px - 2, py, px + 3, py + W))  # the label needs paint of its own in this cell
        elif side == "top":
            px, py = max(pads[n])
            y0 = track_y[n] if n in track_y else py
            rects.append(m3(px, y0, top))
            ports[n] = (px, top - W, "top")
        else:
            px, py = min(pads[n])
            rects.append(m3(px, bottom, py + W))
            ports[n] = (px, bottom, "bottom")
    for k, (n, (px, py, _)) in enumerate(sorted(ports.items()), 1):
        lines.append(f"box {px - 2} {py} {px + 3} {py + W}; label {n} center m3; port make {k}")
    for layer, a, b, c, d in rects:
        lines.append(f"box {a} {b} {c} {d}; paint {layer}")
    g0, g1 = first["gnd"]
    v0, v1 = first["vdd"]
    k = len(ports)
    # the rails belong to the cells; a short metal 1 patch in this cell carries the power labels
    lines.append(f"box 0 {g0} 4 {g1}; paint m1; box 0 {g0} 2 {g1}; label gnd center m1; port make {k + 1}")
    lines.append(f"box 0 {v0} 4 {v1}; paint m1; box 0 {v0} 2 {v1}; label vdd center m1; port make {k + 2}")
    out = run(name, "\n".join(lines) + "\n" + DRC_TCL + f"save {name}\nquit -noprompt\n")
    schematic = Block(name, sorted(sides), [], None, instances)
    ok, msg, flat = check(name, schematic, list(sides))
    RESULTS[name] = dict(kind="row", drc=drc_count(out), drc_flat=flat, lvs=ok, lvs_message=msg,
                         width_lambda=width, height_lambda=top - bottom, instances=len(instances))
    return Master(name, 0, bottom, width, top, ports, [(g0, g1, 0)], [(v0, v1, width)])


# ---------------------------------------------------------------- level 3+: stack of blocks
def build_stack(name, children, ext, schematic):
    """children: Masters from bottom to top. ext: port net -> "top" | "bottom" for this stack."""
    n = len(children)
    # channel c lies above child c (c = -1 is below the first child, n - 1 above the last)
    terms = {}                                            # net -> {channel: [(x, "below"|"above", child, pad y)]}
    local = {}                                            # I/O pins that stay on their pad: net -> (x, pad y, child)
    for i, ch in enumerate(children):
        for net, (px, py, side) in ch.ports.items():
            if side == "local":
                local[net] = (px, py, i)
                continue
            c = i if side == "top" else i - 1
            terms.setdefault(net, {}).setdefault(c, []).append((px, "below" if side == "top" else "above", i, py))
    passthru, cross, ext_col = {}, [], {}
    for net, side in ext.items():
        chans = terms.get(net, {})
        edge = -1 if side == "bottom" else n - 1
        if set(chans) == {edge} and len(chans[edge]) == 1:
            passthru[net] = chans.pop(edge)[0]
            if not chans:
                terms.pop(net)
    for net, chans in terms.items():
        all_c = set(chans) | ({-1 if ext[net] == "bottom" else n - 1} if net in ext and net not in passthru else set())
        if len(all_c) > 1:
            cross.append(net)
    right = max(ch.x1 for ch in children) + EDGE + 6
    col = {}
    for k, net in enumerate(sorted(set(cross) | {m for m in ext if m not in passthru})):
        col[net] = right + k * COL
    for net in ext:
        if net not in passthru:
            ext_col[net] = col[net] + 7 if net in cross else col[net]
    xr = right + max(len(col), 1) * COL

    # x offsets of the children are 0; each channel's track levels with the ordering constraints
    y = {}
    rects, lines = [], [f"cellname rename (UNNAMED) {name}"]
    chan_tracks = {}
    every = set(terms) | {m for m in ext if m not in passthru}
    for c in range(-1, n):
        nets = {}
        below_of = {}
        for net in every:
            xs = [t[0] for t in terms.get(net, {}).get(c, [])]
            here = c in all_chan(net, terms, ext, passthru, n)
            if net in cross and here:
                xs.append(col[net])
            if net in ext_col and c in ext_channel(net, ext, passthru, n):
                xs.append(ext_col[net])
            if xs:
                nets[net] = (min(xs) - 2, max(xs) + 3)
        # ordering: a pad coming up from below at x must land on a lower track than a pad coming down at x
        ups = [(t[0], net) for net, chans in terms.items() for t in chans.get(c, []) if t[1] == "below"]
        downs = [(t[0], net) for net, chans in terms.items() for t in chans.get(c, []) if t[1] == "above"]
        for xa, a in ups:
            for xb, b in downs:
                if a != b and abs(xa - xb) < 9:
                    below_of.setdefault(b, set()).add(a)
        level, nlev = pack(nets, below_of)
        if c == -1:
            lo = 0
        else:
            lo = y[c] + children[c].y1
        tracks = {net: lo + EDGE + level[net] * PITCH for net in nets}
        chan_tracks[c] = tracks
        hi = lo + EDGE + (nlev - 1) * PITCH + W + EDGE if nlev else lo + EDGE
        if c + 1 < n:
            y[c + 1] = hi - children[c + 1].y0
        else:
            ytop = hi
    ybot = 0
    for i, ch in enumerate(children):
        lines.append(f"getcell {ch.name} child 0 0 parent 0 {y[i]}")
        lines.append(f"identify {getattr(ch, 'inst', ch.name + '_0')}")   # two instances of one cell need their own names
    # tracks and drops
    for c, tracks in chan_tracks.items():
        for net, ty in tracks.items():
            xs = [t[0] for t in terms.get(net, {}).get(c, [])]
            extra = []
            if net in col and (c in terms.get(net, {}) or c in ext_channel(net, ext, passthru, n)):
                extra.append(col[net])
            if net in ext_col and c in ext_channel(net, ext, passthru, n):
                extra.append(ext_col[net])
            span = xs + extra
            rects.append(("m4", min(span) - 2, ty, max(span) + 3, ty + W))
            for px, side, i, py in terms.get(net, {}).get(c, []):
                pad_y = y[i] + py
                if side == "below":
                    rects.append(m3(px, pad_y, ty + W))
                else:
                    rects.append(m3(px, ty, pad_y + W))
                rects.append(via("m4c", px, ty))
            if net in col and net in cross and (c in terms.get(net, {}) or c in ext_channel(net, ext, passthru, n)):
                rects.append(via("m5c", col[net], ty))
            if net in ext_col and c in ext_channel(net, ext, passthru, n):
                xe = ext_col[net]
                rects.append(via("m4c", xe, ty))
                if ext[net] == "bottom":
                    rects.append(m3(xe, ybot, ty + W))
                else:
                    rects.append(m3(xe, ty, ytop))
    for net in cross:
        ys = [chan_tracks[c][net] for c in chan_tracks if net in chan_tracks[c]]
        rects.append(("m5", col[net] - 2, min(ys), col[net] + 3, max(ys) + W))
    ports = {}
    for net, side in ext.items():
        if net in passthru:
            px, s, i, py = passthru[net]
            if side == "bottom":
                rects.append(m3(px, ybot, y[i] + py + W))
                ports[net] = (px, ybot, "bottom")
            else:
                rects.append(m3(px, y[i] + py, ytop))
                ports[net] = (px, ytop - W, "top")
        else:
            xe = ext_col[net]
            ports[net] = (xe, ybot, "bottom") if side == "bottom" else (xe, ytop - W, "top")
    for net, (px, py, i) in local.items():
        ports[net] = (px, y[i] + py, "local")
        rects.append(("m3", px - 2, y[i] + py, px + 3, y[i] + py + W))
    # power: GND bus on the left, VDD bus on the right
    gx = min(ch.x0 for ch in children) - EDGE - 8
    vx = xr + EDGE
    rects.append(("m1", gx, ybot, gx + 8, ytop))
    rects.append(("m1", vx, ybot, vx + 8, ytop))
    for i, ch in enumerate(children):
        for g0, g1, tx in ch.gnd_taps:
            rects.append(("m1", gx, y[i] + g0, tx + 1, y[i] + g1))
        for v0, v1, tx in ch.vdd_taps:
            rects.append(("m1", tx - 1, y[i] + v0, vx + 8, y[i] + v1))
    for k, (net, (px, py, _)) in enumerate(sorted(ports.items()), 1):
        lines.append(f"box {px - 2} {py} {px + 3} {py + W}; label {net} center m3; port make {k}")
    for layer, a, b, cc, d in rects:
        lines.append(f"box {a} {b} {cc} {d}; paint {layer}")
    k = len(ports)
    lines.append(f"box {gx} {ybot} {gx + 8} {ybot + 6}; label gnd center m1; port make {k + 1}")
    lines.append(f"box {vx} {ybot} {vx + 8} {ybot + 6}; label vdd center m1; port make {k + 2}")
    out = run(name, "\n".join(lines) + "\n" + DRC_TCL + f"save {name}\nquit -noprompt\n")
    ok, msg, flat = check(name, schematic, list(ext) + list(local))
    RESULTS[name] = dict(kind="stack", drc=drc_count(out), drc_flat=flat, lvs=ok, lvs_message=msg,
                         width_lambda=vx + 8 - gx, height_lambda=ytop - ybot,
                         children=[ch.name for ch in children], y_offsets=[y[i] for i in range(n)])
    gy = y[0] + children[0].gnd_taps[0][0]
    vy = y[n - 1] + children[n - 1].vdd_taps[0][0]
    return Master(name, gx, ybot, vx + 8, ytop, ports, [(gy, gy + 6, gx)], [(vy, vy + 6, vx + 8)])


def ext_channel(net, ext, passthru, n):
    if net not in ext or net in passthru:
        return set()
    return {-1} if ext[net] == "bottom" else {n - 1}


def all_chan(net, terms, ext, passthru, n):
    return set(terms.get(net, {})) | ext_channel(net, ext, passthru, n)


# ---------------------------------------------------------------- the design
def sides_for(rows, ext):
    """Port side of every net of every row: toward the row that drives it, or toward its users when this row drives it."""
    drv = {}
    for i, (_, insts) in enumerate(rows):
        for _, cell, pins in insts:
            for o in cell.outputs:
                drv[pins[o]] = i
    out = []
    for i, (_, insts) in enumerate(rows):
        nets = {net for _, cell, pins in insts for net in pins.values()}
        s = {}
        for net in nets:
            users = {j for j, (_, ins) in enumerate(rows) for _, cell, pins in ins if net in pins.values() and j != i}
            if net in ext:
                users.add(-1 if ext[net] == "bottom" else len(rows))
            if not users:
                continue
            if net in drv and drv[net] != i:
                s[net] = "top" if drv[net] > i else "bottom"          # toward the row that drives it
            elif net not in drv and net in ext:
                s[net] = "bottom" if ext[net] == "bottom" else "top"  # toward the outside driver
            else:
                above = all(u > i for u in users)
                below = all(u < i for u in users)
                if not (above or below):
                    raise RuntimeError(f"net {net} is used above and below row {i}")
                s[net] = "top" if above else "bottom"
        out.append(s)
    return out


# ---------------------------------------------------------------- reference gates in our frame
REF_DIR = cfg.PART1 / "ref_cells"      # INV, NAND2, NOR2 copied unchanged from the reference 5-bit CLA
FRAME_H, GND_RAIL, VDD_RAIL, NW_Y = 184, (0, 6), (168, 174), 104
# per reference gate (coordinates in the gate's own frame):
#   dy: shift that puts the gate's n-well bottom on the frame's n-well line (104)
#   pins: our pin name -> (m1 wire from the gate's pin out to the pad, pad column x, pad y0)
#   vdd / gnd: x range of the gate's own rail, and the rail edge a metal 1 strap starts from
REF = {
    "inv_x1": dict(ref="Inverter", dy=110, x0=-11, x1=13,
                   pins={"a": ((-17, -11, -11, -7), -15, -11), "y": ((13, -10, 17, -7), 19, -10)},
                   vdd=(-10, 0, 30), gnd=(-5, 5, -29)),
    "nand2_x1": dict(ref="NAND_2", dy=104, x0=0, x1=34,
                     pins={"i1": ((-8, -5, 0, -2), -6, -5), "i0": ((-17, -12, 0, -9), -15, -14),
                           "y": ((34, -5, 38, -2), 40, -5)},
                     vdd=(6, 28, 36), gnd=(5, 10, -39)),
    "nor2_x1": dict(ref="NOR_2", dy=138, x0=-17, x1=19,
                    pins={"i0": ((-32, -45, -17, -42), -30, -47), "i1": ((-23, -38, -17, -35), -21, -38),
                          "y": ((17, -40, 21, -37), 23, -40)},
                    vdd=(-12, -6, 24), gnd=(-10, 12, -65)),
}
MARGIN = 4


def build_ref(cell):
    """Frame cell around a reference gate: our rails, taps and n-well, and a metal 1 -> metal 3 pad per pin."""
    spec = REF[cell.name]
    name, ref, dy = cell.name.replace("_x1", "_ref"), spec["ref"], spec["dy"]
    # copied unchanged except for MAGIC's saved DRC bookkeeping (checkpaint / error_p sections): the reference
    # Inverter carries a stale checkpaint area millions of lambda wide that makes every DRC run scan it
    keep, skip = [], False
    for line in (REF_DIR / f"{ref}.mag").read_text().splitlines():
        if line.startswith("<< "):
            skip = line in ("<< checkpaint >>", "<< error_p >>", "<< error_s >>", "<< error_ps >>")
        if not skip:
            keep.append(line)
    (WORK / f"{ref}.mag").write_text("\n".join(keep) + "\n")
    left = min(min(w[0] for w, _, _ in spec["pins"].values()), spec["x0"])
    right = max(max(c + 3 for _, c, _ in spec["pins"].values()), spec["x1"])
    dx = MARGIN - left
    width = right + dx + MARGIN
    rects = [("nwell", 0, NW_Y, width, FRAME_H), ("m1", 0, GND_RAIL[0], width, GND_RAIL[1]),
             ("m1", 0, VDD_RAIL[0], width, VDD_RAIL[1])]
    for x in range(6, width - 9, 16):
        rects += [("psc", x, 1, x + 4, 5), ("nsc", x, 169, x + 4, 173)]
    v0, v1, vy = spec["vdd"]
    g0, g1, gy = spec["gnd"]
    rects.append(("m1", v0 + dx, vy + dy, v1 + dx, VDD_RAIL[0] + 1))
    rects.append(("m1", g0 + dx, GND_RAIL[1] - 1, g1 + dx, gy + dy))
    pins = {}
    for pin, ((a, b, c, d), col, py) in spec["pins"].items():
        xc, ty = col + dx, py + dy
        rects.append(("m1", a + dx, b + dy, c + dx, d + dy))
        rects += [("m1", xc - 2, ty, xc + 3, ty + W), ("m2c", xc - 2, ty, xc + 3, ty + W),
                  ("m2", xc - 2, ty, xc + 3, ty + W), ("m3c", xc - 2, ty, xc + 3, ty + W)]
        pins[pin] = (xc, ty)
    order = ["nwell", "psc", "nsc", "m1", "m2c", "m2", "m3c"]
    lines = [f"cellname rename (UNNAMED) {name}", f"getcell {ref} child 0 0 parent {dx} {dy}", f"identify {ref}_0"]
    for layer in order:
        lines += [f"box {a} {b} {c} {d}; paint {layer}" for l, a, b, c, d in rects if l == layer]
    for k, (pin, (xc, ty)) in enumerate(sorted(pins.items()), 1):
        lines.append(f"box {xc - 2} {ty} {xc + 3} {ty + W}; label {pin} center m3; port make {k}")
    k = len(pins)
    lines.append(f"box 0 0 4 6; label gnd center m1; port make {k + 1}")
    lines.append(f"box 0 168 4 174; label vdd center m1; port make {k + 2}")
    out = run(name, "\n".join(lines) + "\n" + DRC_TCL + f"save {name}\nquit -noprompt\n")
    ok, msg, flat = check(name, cell, list(pins))
    RESULTS[name] = dict(kind="cell", source=f"reference {ref}", drc=drc_count(out), drc_flat=flat, lvs=ok,
                         lvs_message=msg, width_lambda=width, height_lambda=FRAME_H)
    return dict(mag=name, pins=pins, width=width, height=FRAME_H, vdd=VDD_RAIL, gnd=GND_RAIL)


# ---------------------------------------------------------------- the design: four bit slices
SLICES = [
    ["fi_c0", "fi_a0", "fi_b0", "nand0", "nor0", "aoi0", "oai0", "invc0", "c1", "x0", "fo_s0"],
    ["fi_a1", "fi_b1", "nand1", "nor1", "aoi1", "oai1", "t10", "g10", "it10", "ig10", "c2", "x1", "fo_s1"],
    ["fi_a2", "fi_b2", "nand2", "nor2", "aoi2", "oai2", "it2", "ig2", "t20", "g20", "c3", "x2", "fo_s2"],
    ["fi_a3", "fi_b3", "nand3", "nor3", "aoi3", "oai3", "t32", "g32", "t30", "g30", "c4g", "x3", "fo_s3", "fo_c4"],
]


def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    label, sizes, flips, tag = final_design()
    adder = build(label, sizes, flips, "adder4")
    ff = final_dff()
    reg = registered_top(adder, ff, "cla4_reg")

    cells = {}
    for _, cell, _ in adder.instances:
        if cell.name not in cells:
            cells[cell.name] = build_ref(cell) if cell.name in REF else build_cell(cell, LOGIC)
    cells[ff.name] = build_cell(ff, dict(LOGIC, stack_vias="columns"))   # draft 1 unit TSPC in the same frame

    by = {i[0]: i for i in reg.instances}
    used = [n for row in SLICES for n in row]
    assert sorted(used) == sorted(by), set(by) ^ set(used)
    rows = [(f"slice{i}", [by[n] for n in row]) for i, row in enumerate(SLICES)]
    io = {f"d_{p}" for p in INPUTS} | {f"q_{p}" for p in OUTPUTS}
    ext = {n: ("bottom" if n.startswith("d_") else "top") for n in io}
    ext["clk"] = "top"
    sides = sides_for(rows, ext)
    for s in sides:
        for n in s:
            if n in io:
                s[n] = "local"            # I/O pins sit on the flip-flop pads
    blocks = [build_row(nm, insts, cells, s) for (nm, insts), s in zip(rows, sides)]
    build_stack("cla4_reg", blocks, {"clk": "top"}, reg)
    (WORK / "layout_summary.json").write_text(json.dumps(RESULTS, indent=1))
    for k, v in RESULTS.items():
        print(f"{k:16s} DRC {v['drc']:>3} flat {v['drc_flat']:>3}  LVS {v['lvs']}  {v['lvs_message']}  "
              f"{v['width_lambda']}x{v['height_lambda']}", flush=True)


if __name__ == "__main__":
    main()
