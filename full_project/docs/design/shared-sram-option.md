# Option: two RUNNING engines share one SRAM (asked by Keval, 25 Dec 2026)

Status: **REJECTED by Keval, 25 Dec 2026 (D51).** Decision: a program longer than 64 words borrows the SRAM of its pair neighbour, which stays idle; the running engine keeps full speed. The analysis below is kept for reference.

Engine layouts that follow: 4 engines x 64 words; 2 x 64 + 1 x 128; or 2 x 128.

Idea: a short program leaves free words in its SRAM; the pair neighbour (0-1, 2-3) keeps instructions there while both run. Today borrowing needs the lender stopped.

## Why it is not free
- The macro is single-port: one access per clock. An engine at divider 1 fetches every clock, so the port has no spare slot.
- Both engines would have to run slower. Divider >= 3 (20 M instr/s) leaves room for a collision without moving any pin edge; divider 2 only if fetches never collide, which timer wake-ups, divider re-phase and fractional dividers break.
- Hardware per engine: 32-bit hold register, a 2:1 mux in the SRAM output path (already the slowest path, 1.6 ns spare), arbiter. Estimate (not synthesised): ~10k um2 for 4 engines, ~1.5 % of the core.
- No address hardware needed: borrower addresses 64-127 already map to neighbour words 0-63; the assembler would place the overflow above the lender's program (address 64 + lender size).

## What it would gain (sizes from checks/audit.py, 40 programs)
Median program 28 words, 25 of 40 are <= 32 words. Only 3 exceed 64: swd_tgt 99, can_rx 87, jtag_tap 73. They need 35 / 23 / 9 extra words.
Gain = one more usable engine while one of these three runs.
CAN receiver on the ISS at reduced instruction rate (8 frames, sender full speed): 1 Mbit/s passes at 60 and 30 M instr/s, fails at 20; 500 kbit/s passes down to 20; 250 kbit/s and below pass at 15.

How that was measured (run from isa_final/programs, module test_t1_can): sender chip `tx_chip(b, bit, int(bit*.733))` at divider 1, receiver chip `rx_chip(b, bit//d, round(bit*.733/d), float(d))` with d = 1, 2, 3, 4 and bit = 60, 120, 240, 480 clocks; pass = all 8 FRAMES bit-exact, CRC residue 0, every frame acknowledged.

## Alternatives that cost no hardware
1. Shrink jtag_tap (73) below 65 words.
2. Split a long program over two engines with the engine link (v1.2).
3. Host reloads part of a program between transfers.

## If adopted later
Host config bit per pair "shared"; assembler placement (`org`); rule: both engines divider >= 3; ISS model of the collision; re-run routing-gate and timing.
