# Part I, Draft 3: how the design works (plain-language version for the report and viva)

Sources are in [LITERATURE.md](LITERATURE.md); the numbers are in [RESULTS.md](RESULTS.md) and [COMPARISON.md](COMPARISON.md).

## 1. The idea in one paragraph

An adder is slow when a signal has to pass through many slow gates in a row. Draft 1 used one big gate per carry: c4 came from a single gate with 5 transistors in series. Draft 2 breaks every carry into small 2-input gates arranged as a tree, so no gate has more than 2 transistors in series. It also takes the slow XOR out of the carry path, and builds every carry so the input carry c0 passes through at most an inverter and **one** gate.

## 2. The three blocks (Fig. 1(ii) of the handout)

### P/G block: what each bit position does with a carry

For every bit i (inputs a_i, b_i) we make three signals:

| Signal | Gate | Meaning | Used by |
|---|---|---|---|
| p_i = a_i ⊕ b_i | XOR2 | "propagate" for the sum | sum block only |
| g_i′ = (a_i·b_i)′ | NAND2 | inverted "generate" (this bit makes a carry) | carry block |
| t_i′ = (a_i + b_i)′ | NOR2 | inverted "transmit" (this bit passes a carry on) | carry block |

**Why t = a + b instead of p = a ⊕ b for the carries?** The carry rule is c_{i+1} = g_i + p_i·c_i. If a_i = b_i = 1 then g_i = 1, so the carry is 1 whatever p_i says. That means p_i can be replaced by t_i = a_i + b_i in the carry equations. The only difference between ⊕ and + is the case a = b = 1, where g already decides. NOR2 is about 2× faster than XOR2 and loads a and b less [WH ch. 11].

**Why the inverted forms g′ and t′?** NAND2 and NOR2 naturally give the complement, and it is free. The next gate (an OAI) wants complemented inputs anyway. Draft 1 needed an extra inverter (AND2 = NAND2 + INV) to get g.

### CLA block: all four carries at once

First write every carry directly in terms of c0:

    c_k = G[k-1:0] + T[k-1:0] · c0

- G[k-1:0] = "bits 0..k-1 generate a carry by themselves"
- T[k-1:0] = "bits 0..k-1 all pass a carry through" = t_{k-1} · … · t_0

G and T depend only on a and b, never on c0. So they are built in a small tree that c0 skips, and c0 joins only at the last gate of each carry. c0 is not actually late in this circuit: it leaves its flip-flop on the same clock edge as a and b. Its route is simply short.

| Level | Gates (2-input AOI/OAI only) | Gives |
|---|---|---|
| 1 | OAI21 + NOR2 on bits (1,0) and (3,2) | G[1:0], T[1:0], G[3:2], T[3:2] (true polarity) |
| 2 | AOI21 + NAND2 | G[2:0]′, T[2:0]′ = groups that extend bit 2 into (1,0); G[3:0]′, T[3:0]′ = (3,2) combined with (1,0) (inverted polarity) |
| carries | one AOI21 or OAI21 per carry, with c0 on the input next to the output | c1, c2′, c3, c4 |

Each carry gate is just "G + T·c0" (an AO21 function, built as AOI21 or OAI21 depending on whether its inputs are inverted). c0 is connected to the transistor nearest the output, because that transistor's switching has the least capacitance to pull [WH ch. 9]. [WH] give that input to the latest-arriving signal. Here it speeds up the c0 route, which the handout's vector measures. It does not speed up the slowest paths into S3 (such as 5+1 → 11+13, where c0 stays at 0), which enter the carry gate through G, not c0.

Because static CMOS gates invert, the levels alternate OAI → AOI → OAI. The carry block needs only three inverters: one makes c0′ for c1, c3 and c4, and two turn g2′ and t2′ into g2 and t2 for the level 2 gates G[2:0]′ and T[2:0]′. The polarity flip is why c2 comes out inverted (c2′), and the sum block handles it with an XNOR.

### Sum block

    s0 = p0 ⊕ c0      s1 = p1 ⊕ c1      s2 = p2 XNOR c2′  (= p2 ⊕ c2)      s3 = p3 ⊕ c3

p goes to XOR input A and the carry to input B, the same way for every bit. c1, c2′ and c3 come through the carry tree, so on the slowest paths they settle after p (block delays: p 147 ps, slowest carry 345 ps, schematic). s0 takes c0 directly.

## 3. The flip-flop (Draft 3: TSPC)

Draft 2 used a static master-slave flip-flop built from transmission gates (22 transistors, with its own clock buffer). Draft 3 replaces it with a **TSPC (true single-phase clock) flip-flop** [RCN ch. 7], 11 transistors. Nothing else in the design changes.

| Stage | Transistors | What it does |
|---|---|---|
| 1 | PMOS D and PMOS CLK in series (2× wide), NMOS D | while CLK = 0: nx = D′ |
| 2 | PMOS CLK; NMOS nx and NMOS CLK in series (2×) | CLK = 0: ny is precharged to 1. When CLK rises: ny = nx′ = D |
| 3 | PMOS ny; NMOS CLK and NMOS ny in series (kept 1×) | while CLK = 1: nq = ny′ = D′ |
| out | unit inverter | Q = nq′ = D |

- **Why it is smaller:** only CLK is used, never an inverted clock, so there is no local clock buffer and no transmission gates. The cell is 143 × 140 λ (162 µm²) against 276 × 140 λ (313 µm²).
- **Why it is faster:** after the rising edge the data goes through stage 2, stage 3 and the output inverter, three simple gates. Clock-to-Q drops from 237 to 137 ps (worst edge, after layout).
- **The one sizing exception:** at the rising edge, ny is still precharged high for a moment, so stage 3 briefly pulls nq down even when D = 0. If its two NMOS were widened to 2× (the usual rule), Q would glitch up to 0.52 V on every clock edge. Kept at 1×, the glitch is about 0.03–0.05 V.
- **The cost:** nx, ny and nq are dynamic for part of the cycle (no feedback loop holds them). TSPC needs a running clock with reasonably sharp edges. If data arrives just too late, an output can stay at a weak level (0.70 V was seen at 998 ps) instead of a clean wrong value, so the clock limit is measured with a full-logic-level check.
- **Setup and hold:** setup 78 ps, hold 21 ps after layout. Hold is safe because the shortest register-to-register path (clock-to-Q ≥ 105 ps plus the fastest adder path) is far longer.

## 4. Sizing

Unit device: Wn = 0.9 µm (10λ), Wp = 1.8 µm (20λ), L = 0.18 µm, as in Draft 1. Series transistors are widened by the stack depth (2 in series → 2× wide), so every gate has the same worst-case drive as the unit inverter.

**Every gate is unit size (S = 1).** That was a decision, not a default. We tested it:

- `spice/size_opt.py` gave each group of identical gates its own size multiplier S from {0.6, 0.8, 1, 2, 3} and searched for the fastest combination, keeping total gate area at or below Draft 1's.
- It found that making the four NOR2 t-gates 2× (each drives three gates) and some later gates 0.8× gives a **5.7 % faster** worst case after layout.
- But in the layout, a 2× gate needs two whole cells, while a 0.8× gate keeps the same width (cell width is set by the input pitch). So the adder grew **15 %** and the chip **10 %**, for only a **1.4 %** faster clock.
- Area × delay got worse, so unit sizing was kept.

This agrees with logical effort [SSH]: every gate here drives only 1–3 small gates plus at most one load inverter, so the electrical effort per stage is small, and the best sizes are close to the unit size anyway. (Full numbers: RESULTS.md, "Sizing study".)

## 5. Layout style

- **One row height for everything (136λ):** cells, adder blocks and flip-flops all fit the same template, so they can share rows. Draft 1 needed a separate 294λ-tall row for its big carry gates.
- **New cells come from a generator** (`magic/layout_cells.py`, `gm_cell`). Inputs are placed in an order that follows one Euler path through both the NMOS and the PMOS network, so neighbouring transistors share diffusion and internal series nodes need no contact [WH ch. 1].
- **Wiring:** metal1/metal2 inside cells; metal3 verticals and metal4 horizontals between cells.
