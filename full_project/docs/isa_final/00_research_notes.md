# 00 Research notes (distilled 19 Dec 2026)

Source: external research report (task wf-e73b776e), primary sources cited there (pico-sdk pio_instructions.h, TI SPRUIJ2/SPRUHF8A, NXP AN12174/AN5034/AN14175, XMOS XC I/O guide, IHP PDK docs, competitor repos). Only decision-relevant facts kept.

## Facts
| # | Fact | Source class |
|---|---|---|
| F1 | PIO: 16-bit word, 3-bit opcode, 5-bit field shared by side-set (0-5 incl. opt) and delay; 5 side-set bits leave 0 delay. Side-set applies at issue even when stalled; delay runs after the stall. | pico-sdk (primary) |
| F2 | PIO JMP conds: always, !X, X--, !Y, Y--, X!=Y, PIN, !OSRE. WAIT src: gpio, pin, irq (+ RP2350 jmppin). WAIT on IRQ with pol=1 clears the flag. | primary |
| F3 | PIO IN src: pins, X, Y, null, ISR, OSR. OUT dst: pins, X, Y, null, pindirs, PC, ISR, EXEC. MOV ops: none, invert, bit-reverse. Non-blocking PULL on empty copies X into OSR; non-blocking PUSH on full drops data. | primary |
| F4 | RP2350 additions: mov pindirs, wait jmppin, IRQ prev/next/rel addressing, mov status, RX FIFO as host-visible registers. | primary |
| F5 | PIO pain points: no WAIT timeout, 2 scratch registers, no compare except X!=Y, 32 shared slots, pulse width by 2-cycle decrement loops, multi-SM splits (can2040 uses 3 SMs). | community, repos |
| F6 | PRU: 32-bit words, R0-R31, single-cycle, LOOP (zero-overhead), QBBS/QBBC bit-test branches, cycle-counted timing (no fractional baud), spin-wait on R31, 2K-instruction IRAM. | TI primary |
| F7 | FlexIO/SGPIO: timer-clocked 32-bit shifters, auto start/stop, masked 32-bit pattern match (SGPIO A/H/I/P), cannot make per-bit decisions (ACK/NACK, stretching, stuffing, CRC) without the CPU. | NXP primary |
| F8 | XMOS: conditional input (pins == / != value) with timestamp, timed output (drive at time T), select = wait on condition OR timer. Pulse width = difference of two timestamps. | XMOS primary |
| F9 | Hard-protocol precedent: can2040, Pico-PIO-USB, Pico-10BASE-T all put stuffing / NRZI / Manchester tables / CRC on a CPU. V-USB does NRZI + unstuffing in software at 8 AVR cycles per bit. 10BASE-T RX on PIO = 3 samples per half-bit + software DPLL. | repos |
| F10 | Competitors (self-reported): Mimic (PIO + ALU + CRC + timeout waits, 3 SMs, 64x32), LOOM (comparator-scheduled events, 16-bit cycle counter, 12.4 period), Pinwheel (barrel CPU + waveform lanes), ProtoSeq (256x64 microcode), TeslaCoilerOW (4 engines, 64 instr from 2x 64x16 macros: same memory plan as ours). | repos |
| F11 | Timing: comparable designs sign off at about 61 MHz slow corner (ProtoSeq 61.01, Mimic 60.4): almost no margin at 60 MHz. Critical path = SRAM clk->Q -> decode -> condition -> next-PC -> SRAM address. | repos |
| F12 | IHP: flop about 52 um2; NAND2 7.26 um2; 64x16 SRAM 15,240 um2 (236.8 x 64.36 um), registered read output (1-cycle latency), A_DLY tied 1; 256x32 clk->Q 5.13 ns slow (64x16 likely less, unverified). 8x4 die 1724.16 x 710.64 um. eFPGA on 8x4 = 168 LUT4 only. | PDK docs, walkthrough |
| F13 | Judges: "for USB and Ethernet, the more of the protocol work (line coding, CRC, clock recovery) your chip does itself, the better". | Jane Street (primary) |

## Implications adopted as design inputs
| # | Implication | Used in |
|---|---|---|
| I1 | Keep PIO's model and mnemonics (judges cite PIO), but give side-set and delay separate fixed fields. | encoding |
| I2 | WAIT with timeout + fail target; JMP/WAIT share condition and target bit positions so next-PC has one target input. | L7, L8 |
| I3 | All branch conditions are functions of registered state (or synchronised pins), computed in parallel with the SRAM read; no ALU result in next-PC. | L6, L8 |
| I4 | Cheap bit-test conditions (next OSR bit, last ISR bit) for per-bit decisions (PRU QBBS lesson). | L6 |
| I5 | Masked pattern match usable as a branch/wait condition, also on pins (XMOS pinseq, SGPIO). | L3 |
| I6 | Timestamps: deterministic 1-tick latency read of the 48-bit time base after a WAIT gives XMOS-style measurement without a per-WAIT latch. | L1 |
| I7 | Stuffing, NRZI/Manchester and CRC must be reachable without per-bit CPU help: stuffing transparent to the program (shift suppression), CRC fed by the shift path. | L5, helper interface |
| I8 | Edge resynchronisation (soft DPLL) = WAIT-edge-with-timeout per bit; divider phase reset on WAIT wake. | L1 |
| I9 | Novelty must come from integration (competitors already have ALU, CRC, timeout waits, scheduled events). | phase 2 |
| I10 | Next-PC depth is the risk at 60 MHz: shallow decode, fixed fields, opcode groups by format. | L8 |
