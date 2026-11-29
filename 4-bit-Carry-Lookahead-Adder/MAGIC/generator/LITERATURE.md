# Draft 2: what the papers and textbooks say, and what we took from them

Draft 2 starts from Draft 1 (`../part1_draft1/`, frozen) and changes only what the sources below give a clear reason to change. Each change is listed with its source.

## Sources

### Textbooks (standard course references)

- **[WH]** N. Weste, D. Harris, *CMOS VLSI Design: A Circuits and Systems Perspective*, 4th ed., Pearson, 2010.
  - Ch. 4: delay and logical effort
  - Ch. 9: combinational circuit design (input ordering, asymmetric gates)
  - Ch. 10: sequencing elements and flip-flops
  - Ch. 11: datapath (adders: PG logic, carry-lookahead, tree adders)
- **[RCN]** J. Rabaey, A. Chandrakasan, B. Nikolić, *Digital Integrated Circuits: A Design Perspective*, 2nd ed., Prentice Hall, 2003.
  - Ch. 5–6: CMOS gates and sizing
  - Ch. 7: sequential circuits (master-slave transmission-gate register)
  - Ch. 11: arithmetic building blocks (inverting property, carry-lookahead)
- **[SSH]** I. Sutherland, B. Sproull, D. Harris, *Logical Effort: Designing Fast CMOS Circuits*, Morgan Kaufmann, 1999.

### Lecture notes read for this draft (free, from the textbook authors and universities)

- **[H-L11]** D. Harris, *Introduction to CMOS VLSI Design, Lecture 11: Adders*, Harvey Mudd College, 2004. Same material as [WH] ch. 11. https://pages.hmc.edu/harris/class/e158/04/lect11.pdf
- **[B-T10]** C. Batten, *ECE 5745 Topic 10: CMOS Sequential State*, Cornell University, 2022. Covers setup, hold and clock-to-Q of the transmission-gate master-slave flip-flop. https://www.csl.cornell.edu/courses/ece5745/handouts/ece5745-T10-cmos-sequential.pdf

### Papers (IEEE Xplore). Full list and abstracts: `../references/IEEE_CLA_180nm_papers.md`

- **[P10]** L. Pilato, S. Saponara, L. Fanucci, "Performance of digital adder architectures in 180nm CMOS standard-cell technology," *Int. Conf. Applied Electronics*, 2016. **Full text read.** https://ieeexplore.ieee.org/document/7577275
- **[P1]** P. Gupta et al., "Analysis & implementation of ultra low-power 4-bit CLA in subthreshold regime," ICCPCT 2014. TSMC 0.18 µm. https://ieeexplore.ieee.org/document/7054765
- **[P3]** "A novel high-speed 4-bit carry generator with a new structure for arithmetic operations," MIXDES 2014. 0.18 µm, 500 ps. https://ieeexplore.ieee.org/document/6872172
- **[P7]** "High speed area reduced 64-bit static hybrid carry-lookahead/carry-select adder," ICECS 2011. TSMC 0.18 µm, 592 ps. https://ieeexplore.ieee.org/document/6122312
- **[P11]** "A 16-bit high-speed low-power hybrid adder," ICM 2016. 0.18 µm, 876.7 ps. https://ieeexplore.ieee.org/document/7847878
- **[P15]** "Study of Different Adders Using Full Swing Gate Diffusion Input," ICRAIE 2020. 180 nm. For the CLA, static CMOS beats GDI on delay and power. https://ieeexplore.ieee.org/document/9358374

Only [P10] could be read in full; the others are paywalled, so only their public abstracts were used.

## What was wrong with Draft 1, in one line each

1. **One huge gate per carry.** CARRY4 is a single complex gate with a 5-transistor stack and widths up to 5× unit. Its output node carries the drain capacitance of every one of those wide transistors (self-loading). The lone 1× g3 transistor has to discharge all of it, so the g3 path is the slowest (818 ps in the cell test).
2. **The XOR sits on the carry path.** p = a ⊕ b feeds every carry gate. XOR2 is the slowest cell (167 ps), and in Draft 1 each p drives up to 4 wide carry transistors. So even s0 needed 470–515 ps.
3. **The flip-flop is slow to set up and to launch.** An input inverter in front of the master, plus two inverters between the slave node and Q, gives setup 97 ps and clock-to-Q 257 ps.

## What the sources say, and the Draft 2 change it leads to

| Idea (source) | What it says | Draft 2 change |
|---|---|---|
| Group generate/propagate and tree lookahead ([WH] ch. 11, [H-L11] slides 25–36) | Compute group terms G[i:j], P[i:j] with small cells and combine them in a tree. "Recursive lookahead gives O(log N) delay." Higher-valency (many-input) cells get slow. | The carry block is a 2-level tree of 2-input AOI21/OAI21 cells. No gate has more than 2 transistors in series (Draft 1 had up to 5). |
| Late-arriving input last ([WH] ch. 9, [RCN] ch. 6) | Put the latest input on the transistor next to the output. Better still, restructure the logic so the late signal goes through as few gates as possible. | Every carry is written as c_k = G[k-1:0] + T[k-1:0]·c0. G and T depend only on a and b, so c0 skips the tree that builds them. c0 then passes through at most an inverter and one AOI/OAI gate per carry, on the input next to the output. c0 is not actually late in this circuit, because it leaves its flip-flop on the same clock edge as a and b, so this speeds up the c0 route (the handout's vector), not the true worst path. |
| OR-propagate ("transmit") for carries ([WH] ch. 11, [RCN] ch. 11) | For carry computation, p can be replaced by t = a + b: when a = b = 1, g = 1 anyway. Only the sum needs the XOR. | Carries use t = a + b from a NOR2, which is far faster than XOR2. The XOR p now feeds only the sum XOR, off the carry path. |
| Inverting logic ([RCN] "inverting property", [WH] ch. 11) | Static CMOS gates are naturally inverting. Alternate AOI and OAI levels and use complemented signals, so no inverters are wasted. | The PG block outputs g′ (NAND2) and t′ (NOR2) directly; the AND2 inverter is gone. Level 1 is OAI, level 2 is AOI, and the carries alternate. The sum uses XNOR wherever the carry arrives inverted. |
| Logical-effort sizing ([SSH], [WH] ch. 4) | Size the gates on the critical path by their branching and load. Off-critical gates can stay small. | Studied with `size_opt.py` (one size multiplier S per gate group). Best result: 5.7 % faster but 15 % bigger in layout, so it was **not adopted**. Every gate here drives only 1–3 small gates, so unit sizing is already close to optimal, as logical effort predicts. |
| Flip-flop setup and clock-to-Q ([WH] ch. 10, [B-T10]) | Setup is set by the path from D into the master loop; clock-to-Q by the path from the clock through the slave TG to Q. Every inverter on these paths adds directly. | No input inverter, so D goes straight into the master TG. Q is taken from the slave node through one inverter (Draft 1 used two). The cell drops from 24 to 22 transistors. |
| Static CMOS vs GDI/PTL ([P15], [P10]) | For a CLA, static CMOS gives better delay and power than GDI; standard-cell CLA designs are a good area/speed trade-off. | Draft 2 stays fully static CMOS: full-swing outputs, robust, and simple to defend. No pass-transistor or GDI tricks. |
