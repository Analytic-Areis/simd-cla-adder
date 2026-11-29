# Q7: draws the floor plan of the full Draft 3 layout (cell placement taken from layout_top.full(), so the
# picture always matches the real layout) to ../figures/Q7_floorplan.svg and .png.
# usage: python3 floorplan.py
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout_cells as LC
import layout_top as LT

placed = []
orig = LT.Layout.place
def spy(self, cell, inst, x, y, nets):
    placed.append((cell, inst, x, y))
    return orig(self, cell, inst, x, y, nets)
LT.Layout.place = spy
LT.full()                                  # builds the placement only (no MAGIC run)

COLOR = {"dff": "#9ecae1", "xor2": "#fdae6b", "xnor2": "#fdae6b"}
BLOCK = {"XP": "P/G", "XG": "P/G", "XT": "P/G", "XS": "SUM"}
def color(cell, inst):
    if cell == "dff":
        return COLOR["dff"]
    if inst.startswith(("XS",)):
        return "#a1d99b"                        # sum block
    if inst.startswith(("XP", "XG0", "XG1", "XG2", "XG3", "XT0", "XT1", "XT2", "XT3")) and not inst.startswith(("XG10", "XG32", "XG20", "XG30", "XT10", "XT32", "XT20", "XT30")):
        return "#fdd0a2"                        # P/G block
    return "#dadaeb"                            # CLA block

NT = int(max(1, LT.SIZES.get("s_tb", 1)))      # NOR2 copies per P/G bit
S = 0.8                                         # pixels per lambda
xs = [x for _, _, x, _ in placed]; ys = [y for *_, y in placed]
W = max(x + LC.SIZE[c][0] for c, _, x, _ in placed); H = max(y + 136 for *_, y in placed)
VW, VH = W * S + 260, H * S + 120
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{VW}" height="{VW}" viewBox="0 {-(VW - VH) / 2} {VW} {VW}" font-family="Helvetica">',
       f'<rect x="0" y="{-(VW - VH) / 2}" width="{VW}" height="{VW}" fill="white"/>',
       f'<text x="20" y="28" font-size="20">kushwanth_lanka-2025102072-P1-Q7-floorplan (Draft 3, {W} x {H} lambda of cells)</text>']
oy = 50
for cell, inst, x, y in placed:
    w, h = LC.SIZE[cell][0], 136
    X, Y = 20 + x * S, oy + (H - y - h) * S
    out.append(f'<rect x="{X:.1f}" y="{Y:.1f}" width="{w*S:.1f}" height="{h*S:.1f}" fill="{color(cell, inst)}" stroke="#333" stroke-width="0.6"/>')
    label = inst if cell == "dff" else cell.replace("_s06", "").replace("_s08", "")
    fs = 9 if cell != "dff" else 12
    out.append(f'<text x="{X + w*S/2:.1f}" y="{Y + h*S/2:.1f}" font-size="{fs}" text-anchor="middle" '
               f'transform="rotate({0 if cell == "dff" else -90} {X + w*S/2:.1f} {Y + h*S/2:.1f})">{label}</text>')
rows = ["row 0: output registers", "row 1: c0 reg | SUM | cout reg", "row 2: CLA | RB3",
        "row 3: P/G | RA3", "row 4: input registers"]
for r, name in enumerate(rows):
    out.append(f'<text x="{30 + W*S}" y="{oy + (H - 148*r - 68)*S:.1f}" font-size="13">{name}</text>')
legend = [("#9ecae1", "TSPC flip-flop (11T)"), ("#fdd0a2", "P/G block"), ("#dadaeb", "CLA block"), ("#a1d99b", "SUM block")]
for i, (c, t) in enumerate(legend):
    out.append(f'<rect x="{20 + i*170}" y="{oy + H*S + 20}" width="16" height="16" fill="{c}" stroke="#333"/>'
               f'<text x="{42 + i*170}" y="{oy + H*S + 33}" font-size="13">{t}</text>')
out.append(f'<text x="20" y="{oy + H*S + 58}" font-size="13">Vertical pitch: row height 136 lambda, row pitch 148 lambda (12.24 / 13.32 um).</text>')
out.append(f'<text x="20" y="{oy + H*S + 76}" font-size="13">Horizontal pitch: generic gates 18 lambda per input; P/G bit slice = XOR2 + NAND2 + {NT} x NOR2 = {LC.SIZE["xor2"][0] + LC.SIZE["nand2"][0] + NT * LC.SIZE["nor2"][0]} lambda; flip-flop {LC.SIZE["dff"][0]} lambda.</text>')
out.append("</svg>")
os.chdir(os.path.dirname(os.path.abspath(__file__)))
svg = "../figures/Q7_floorplan.svg"
open(svg, "w").write("\n".join(out))
subprocess.run(["qlmanage", "-t", "-s", "1600", "-o", "../figures", svg], capture_output=True)
os.replace(svg + ".png", "../figures/Q7_floorplan.png")
print("wrote ../figures/Q7_floorplan.svg / .png")
