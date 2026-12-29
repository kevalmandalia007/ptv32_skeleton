# Discussion notes, 19-20 Dec 2026 (after the ISA freeze)

## Area constraint (what it means)
| Limit | Value | Type |
|---|---|---|
| Slot | 8x4 tiles, ~1617 x 620 um, ~1.0 mm2 | hard (TT) |
| Cells | ~32K | guideline (PS/TT) |
| Usable logic area | (1,000,000 - 122,000 SRAM) x 0.6 density = ~527k um2 | HLD planning figure |
| Team gate | < 75% of usable = ~395k um2 | team safety margin (room for clock tree, hold buffers, routing) |
Status: v1.0 estimate ~440k um2 (~83% of usable, ~50% real placement density), ~30-33k cells. Likely fits the physical slot, but over the team gate and at the cell guideline; pre-layout estimate +-30%. The skeleton hardening run decides. Pre-approved savings: FIFO depth 2 (-40k), RX FIFO 16-bit (-20k), one CRC (-6k); the first two bring it to ~380k (~72%).

## Master vs slave rule of thumb
Reaction time is fixed by hardware: pad change -> seen 2 clocks later (synchroniser) -> act next tick -> pin moves 1 clock later = ~4 clocks = ~67 ns.
A slave/target role works if its deadline is >= ~70 ns and it has a few spare instructions per bit.
| Protocol | Slave | Note |
|---|---|---|
| UART | yes | each side times from the start edge |
| I2C | yes, tested | event A catches START; target may stretch |
| SPI target | lower top speed | MISO within half an SCK period: ~7 MHz estimated, not yet run (tier-1 gate) |
| JTAG/SWD target | speed-limited | same issue as SPI |
| 1-Wire, HDQ, USB-LS device | expected yes | deadlines of microseconds |
| 10BASE-T | yes, tested | both ends equal |

## 10BASE-T in pure software (eth10_bundle.txt; 04 row 19)
Works on the frozen ISA with no hardware coder. TX: bit pairs (b, ~b) buffered in the borrowed SRAM, 6 ticks per bit with the next word prefetched inside the bit. RX: level-WAIT clock recovery. Two-chip test: bit-exact frames with valid FCS at +-100 ppm (and +-1000 ppm), edge jitter up to +-11 ns (fails at +-12 ns). Overturns the decomposition note "impossible in software".
Limits checked against the problem statement (none disqualifying; 10BASE-T is a stretch goal):
- magnetics, resistors, line driver and RX comparator must go on a Pmod (EL-03 MUST);
- board clock +92 ppm vs +-100 ppm: use an external oscillator (CK-05 SHOULD; HLD rule 7);
- host computes/checks FCS (Q-03: may lower the flexibility score; fix with the CRC helper);
- frame <= 126 bytes incl. preamble/FCS (payload <= ~100 B); 3 of 4 engines; no carrier sense/collision;
- RX FIFO drain at 10 Mbit/s exceeds the comfortable host-link rate for long frames;
- +-11 ns margin shrinks with real pad jitter (unmeasured, EL-06); verify on hardware;
- evidence so far is ISS only (Q-02): needs RTL + GLS + ideally a board demo.

## Teaching material
Interactive team explainer "PTV-32 ISA explained": https://claude.ai/artifact/JPYwm5GCe5wwRAk5kf4hjJ (source: isa_final/ptv32_explained.html). Covers word anatomy, engine parts, the 5-step tick, the 4 rules, all 11 instructions, the 64 conditions, SPRs, steppers for UART TX/RX and I2C controller/target, master vs slave.
Not yet in the repo as standalone programs (used only in the explainer): simple uart_tx (5 words) and uart_rx (8 words). `nop` = `mov y, y`, used to carry side-set/delay or pad paths.
