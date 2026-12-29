# ISA v1 draft: ISS and the full-duplex UART gate (18 Dec 2026)

Files: `iss.py` (behavioural ISS + tiny assembler for the DRAFT ISA, no bit encoding yet), `uart_fd.py` (the program), `test_uart_fd.py` (testbench vs a reference UART partner), `sweep_uart_fd.py` (tolerance sweep), `std_baud.py` (standard rates through the divider).
Run: `python3 test_uart_fd.py`, `python3 sweep_uart_fd.py` (~1 min), `python3 std_baud.py`.

## Result: GATE PASSED. Full-duplex UART runs on ONE engine.
Method: constant-time polling loop. Every pass ("slot") is exactly 10 engine ticks on every path (RX half 5 + TX half 5, short paths padded with the delay field; verified by instrumenting the ISS: all 7,036 slots of a run were 10 ticks). One bit = N slots.
Test: random bytes in both directions at the same time, back to back and with random gaps, 80-120 bytes per direction, 3 seeds; the partner runs on its own clock (error err) for both its TX and RX; pad model = 1-clock output delay, 2-clock input sync. Negative tests fail as they should (wrong sample offset, +-8% and +-10% error).

| N (oversampling) | Ticks/bit | Max baud (div = 1) | Error-free partner clock error |
|---|---|---|---|
| 3 | 30 | 2.0 Mbaud | -3.0% .. +4.0% |
| 4 (W0 = 4) | 40 | 1.5 Mbaud | -4.5% .. +3.0% |
| 6 (W0 = 7) | 60 | 1.0 Mbaud | -4.5% .. +3.5% |
| 8 (W0 = 10) | 80 | 750 kbaud | -4.5% .. +4.0% |
Standard rates via the 16.8 divider (N = 4 unless noted), all error-free with the partner at -2%, 0, +2%: 9600 (div 156+64/256, 0 ppm), 115200 (13+5/256, +100 ppm), 921600 (1+161/256, -799 ppm), 1 Mbaud (N = 6, div 1), 1.5 Mbaud (div 1).
Consequence: the architecture claim (~1 Mbaud on one engine) holds with margin, so the 88.4% figure for 4-protocol combinations (pin_choice.py, design/pin-architecture.md) stands; no 2-engine fallback needed for UART, RS-232/422, MIDI, async PPP.

## What the program needed (input to the encoding)
| Feature | Used as | ISA consequence |
|---|---|---|
| 4 general registers | X, Y = TX/RX counters; Z, W = TX/RX phase | Confirms X/Y/Z/W; all four busy |
| JMP on `!r` and `r--` for all 4 registers | idle tests and phase counters | 8 register condition codes |
| JMP pin, JMP txne | start-edge detect; non-blocking TX FIFO check | in the condition space |
| Delay field | path balancing, max 2 here | 3 bits is plenty for this program |
| SET immediate | constants up to 11 | small immediates are enough here |
| `in pins, 1` / `out pins, 1` | RX sample, TX bit | |
| `pull noblock` | load TX word without stalling | non-blocking PULL needed |
| **Autopush at 9 bits, NON-BLOCKING** (drop + sticky overflow flag) | RX word | NEW: blocking autopush would freeze the TX timeline; needs a config bit + host-visible error flag |
| Wrap | free jump back to top | per-engine wrap top/bottom |
| Side-set | not used | |
Program size: 20 of 64 words.

## Findings and caveats
1. Constant-time loops are the idiom for running two timelines on one engine; path padding with the delay field is mechanical. Toolchain idea: an assembler `.balance` check that verifies all paths of a loop have equal tick counts (good verification story for the write-up).
2. Framing is data, not code: the host sends `(byte << 1) | (1 << 9)` (start, 8 data, stop). 7/9 data bits, parity (computed by the host) and 2 stop bits are changes to the word format and to two constants (TX event count 10, RX autopush threshold 9), not to the program structure (R26).
3. Back-to-back TX frames get a stop bit of N+1 slots (1.25 bits at N = 4): 97.6% of line rate. Fixable with one more tick per slot if needed.
4. RX start detection is quantised to one slot; no edge detector or timestamp was needed. A glitch shorter than a slot can start a false frame: use the per-pin glitch filter.
5. RX FIFO (4 words) buffers 27 us at 1.5 Mbaud and 350 us at 115200: the host must service the IRQ within that, or bytes are dropped (flagged).
6. Not covered: break detection, on-engine parity check, line noise, RTL/gate timing. The ISS is not yet cycle-checked against RTL. Program and testbench have the same author; the negative tests show the bench can fail.
