#!/usr/bin/env python3
"""Screenshots of ngspice's own plot window, for the reports.

ngspice is started interactively on an X display (XQuartz :1 here), runs the netlist (or loads a
saved raw file) and draws the requested traces with its own `plot` command. The window, with its
title bar, is dumped with xwd and saved as PNG unchanged: these are ngspice's own plots.

Usage from Python:
    shoot(netlist, ["v(a)+2", "v(y)"], out.png)                 # runs the netlist's analysis
    shoot(raw, ["v(a)+2", "v(y)"], out.png, raw=True)            # plots a saved raw file
"""
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from magic_shot import read_xwd, DEFAULT_DISPLAY

X11 = "/opt/X11/bin"
XWD = shutil.which("xwd") or f"{X11}/xwd"
XWININFO = shutil.which("xwininfo") or f"{X11}/xwininfo"
XRDB = shutil.which("xrdb") or f"{X11}/xrdb"
NGSPICE = shutil.which("ngspice") or "/opt/homebrew/bin/ngspice"


def _frame_of(title, display):
    """Window id of the frame (with the title bar) around the window called `title`."""
    tree = subprocess.run([XWININFO, "-display", display, "-root", "-tree"],
                          capture_output=True, text=True).stdout.splitlines()
    for i, line in enumerate(tree):
        if f'"{title}"' in line:
            indent = len(line) - len(line.lstrip())
            for j in range(i - 1, -1, -1):          # nearest line above with less indent and an id
                prev = tree[j]
                pin = len(prev) - len(prev.lstrip())
                m = re.match(r"\s*(0x[0-9a-f]+)", prev)
                if m and pin < indent:
                    return m.group(1)
            m = re.match(r"\s*(0x[0-9a-f]+)", line)
            return m.group(1)
    return None


def shoot(source, traces, png, raw=False, title=None, xlimit=None, ylimit=None,
          display=DEFAULT_DISPLAY, size=(1400, 860), timeout=900, extra="set color0=black\nset color1=white"):
    """Run (or load) `source`, plot `traces` in ngspice's window and save it to `png`.

    traces: list of ngspice vector expressions, e.g. ["v(clk)+12", "v(s0)"].
    title:  window title; ngspice names the window "<plot>: <title>".
    """
    source, png = Path(source).resolve(), Path(png).resolve()
    subprocess.run([XRDB, "-display", display, "-merge"], input=f"ngspice*geometry: {size[0]}x{size[1]}\n",
                   text=True, capture_output=True)
    title = title or png.stem
    rng = ""
    if xlimit:
        rng += f" xlimit {xlimit[0]} {xlimit[1]}"
    if ylimit:
        rng += f" ylimit {ylimit[0]} {ylimit[1]}"
    with tempfile.TemporaryDirectory() as tmp:
        dump = Path(tmp) / "shot.xwd"
        if raw:
            ctl = Path(tmp) / "plot.cir"
            ctl.write_text(f"* {title}\n.control\nload {source}\n{extra}\n"
                           f"plot {' '.join(traces)}{rng} title '{title}'\necho PLOT_READY\n.endc\n.end\n")
            run_file, cwd = ctl, tmp
        else:
            # the netlist's own .control block is replaced by run + plot, so nothing else is written
            text = source.read_text()
            text = re.sub(r"(?is)^\.control.*?^\.endc\s*$", "", text, flags=re.M)
            text = re.sub(r"(?im)^\.end\s*$", "", text)
            # written next to the netlist so its relative .include paths still resolve
            ctl = source.with_name(source.stem + "_plot.cir")
            ctl.write_text(text + f"\n.control\nrun\n{extra}\nplot {' '.join(traces)}{rng} title '{title}'\n"
                           "echo PLOT_READY\n.endc\n.end\n")
            run_file, cwd = ctl, source.parent
        env = {**os.environ, "DISPLAY": display, "LANG": "C", "LC_ALL": "C"}
        proc = subprocess.Popen([NGSPICE, "-i", str(run_file)], cwd=cwd, env=env, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            t0, frame, out = time.time(), None, ""
            os.set_blocking(proc.stdout.fileno(), False)
            while time.time() - t0 < timeout:
                try:
                    out += proc.stdout.read() or ""
                except (BlockingIOError, TypeError):
                    pass
                frame = _frame_of_plot(title, display)
                if frame:
                    break
                if proc.poll() is not None:
                    raise RuntimeError(f"ngspice exited before plotting:\n{out[-800:]}")
                time.sleep(0.5)
            if not frame:
                raise RuntimeError(f"{title}: no plot window\n{out[-800:]}")
            time.sleep(2.5)                                     # let ngspice finish drawing
            subprocess.run([XWD, "-display", display, "-id", frame, "-out", str(dump)], check=True)
        finally:
            try:
                proc.stdin.write("quit\n")
                proc.stdin.flush()
            except Exception:
                pass
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
        img = read_xwd(dump)
        png.parent.mkdir(parents=True, exist_ok=True)
        plt.imsave(png, img)
    return png


def _frame_of_plot(title, display):
    tree = subprocess.run([XWININFO, "-display", display, "-root", "-tree"],
                          capture_output=True, text=True).stdout
    m = re.search(r'"([^"]*)": \("ngspice" "TopLevelShell"\)', tree)
    return _frame_of(m.group(1), display) if m else None


if __name__ == "__main__":
    import sys
    print(shoot(sys.argv[1], sys.argv[3:], sys.argv[2]))
