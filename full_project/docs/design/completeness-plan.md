# Completeness check: the 17 Dec block diagram against the real design (27 Dec 2026)

Reason: Keval asked what became of the boxes "flags x8", "helper pool", "pin subsystem" and the small things. Checked in the Verilog (engine/rtl, host/rtl), DECISIONS.md, competition-spec.md and the public repo (commit 0690178).

## 1. Every box of the diagram
| Box | State | Where / why |
|---|---|---|
| Host interface: loader, registers, FIFOs, IRQ | built, frozen | host/rtl, D67-D73. FIFOs are 2 words deep (D50) |
| SRAM 0-3 | wired, 8 macros | tested so far with a simple memory model; IHP model = build 3 |
| E0-E3 | built, frozen | D66 |
| Flags x8 | built | register in ptv_host.v; engines and host set / clear. Used by flag_sync, m1553_rx, m1553_tx |
| Time base 48 bit | built | ptv_core.v, read by TB_LO / TB_HI. Used by timestamp, pps_rx |
| Capture x4, compare x2 | removed on purpose (D45) | WAIT + TB_LO gives timestamps with a fixed 3-clock latency; pps_gen makes the 1 PPS. No program needed them |
| CRC x2 | better: 4, one inside each engine (D55) | any polynomial up to 32 bits |
| Line coder, matcher x2 | removed on purpose (D45) | done in software; USB low speed, 10BASE-T, CAN, S/PDIF, E1 pass on the chip RTL |
| Pin subsystem: sync, owner mux, open drain | built | ptv_pads.v |
| Filter | built, on the 8 uio pads only (D70) | proven, spike test, and now protocols (section 2) |
| Pin inversion | left out (D70) | done in the program |
| Not in the diagram, added later | engine-to-engine link (D49), memory borrowing (D51), pause / step (D63) | |
**Verdict: no hardware block is missing. Do not add hardware:** nothing tested needs it, wiring (Metal3) is the scarce resource, and any change reopens frozen, tested RTL.

## 2. New tests today (whole-chip RTL, host over four wires)
**Filter on for all uio pads, all 57 protocol tests: 47 pass** (50 without it). The three extra failures:
- i2c_hs (3.4 MHz) and logic_analyser: most likely the 4 extra clocks (i2c_hs) and swallowed short pulses (logic_analyser); causes not traced. Rule: filter off for them, as in the 50-of-57 run.
- dht22: a program bug, next point.

**Slow rising edge on pulled-up lines** (the simulated board raised them at once), 13 open-drain and other tests, 0 / 6 / 18 / 60 clocks: i2c, onewire, ps2, cec, jtag, swd, dali, blind, gateway pass at all of them. joybus fails only at 60. i2c_hs passes up to 2 clocks (the test expects exact timing). sd fails with and without (known, host in the loop).

**Bug in program `dht`:** after releasing the line it can read its own low as the answer of the sensor, which gives one extra leading bit. The test runs time-scaled (5 clocks per us); at real speed it needs a line that rises slower than about 1 us (long cable, weak pull-up). Fix, tested at rise 0-60 clocks and with the filter: one instruction after `set timer, 100 side 1`:
`wait pin0, timeout -> err`
Not yet in the program bundle (build 5 puts it into programs/zz_fixes.txt).

How to repeat (host/sim/protocols.py, on a copy): filter = `set_owner(own | (3 << 30))`; slow edge = in `Host.pads`, let a pulled-up pin without a driver read 1 only when it has been released for more than RISE clocks.

## 3. What is really missing (none of it is hardware)
| # | Item | Level | Build |
|---|---|---|---|
| 1 | Real top level in the repo; the repo still has the stand-in, whose docs/info.md says "not functional" | MUST | 3 |
| 2 | info.yaml: new module name, file list, **pin names: ui[5] is MOSI and ui[7] is CS; the repo has them swapped** | MUST | 3 |
| 3 | `test/` folder: cocotb tests + Makefile (PROJECT_SOURCES) + test workflow. The repo has none (VE-01, IY-08) | MUST | 3 |
| 4 | Filter and slow rising edges in the simulator / board model | should | 3 |
| 5 | Several protocols at once; whole chip at gate level with the IHP SRAM model | should | 3 |
| 6 | RP2350 software that runs on the board (PIO + MicroPython). Today only the simulated library host/sim/rp2350.py exists | needed for the FPGA test and demo | 4 |
| 7 | Hold after repair, official gds + precheck of the real design | MUST | 4 |
| 8 | dht fix; sd4, emmc8, dvp, i3c, sd card role behind a real host; ~80 open protocols | breadth | 5 |
| 9 | Assembler as a command-line tool with a user guide (isa/ptv.py is a library) | MUST (DL-08) | 5 |
| 10 | Waveform-to-program compiler (planned differentiator) - not started | optional, novelty | 5, decide by 5 Jan |
| 11 | Outsider blind trial - not started | optional, evidence for flexibility | 5-6 |
| 12 | docs: architecture, ISA, verification write-up, AI use, examples per protocol; demo video optional | MUST | 6 |

## 4. Order
1. Build 3 (to 31 Dec): items 1-5.
2. Build 4 (to 8 Jan): item 7 first, because it is the only one that can force a design change; then FPGA with item 6.
3. Build 5 (beside 4): items 8, 9; then 10 if 1-7 are on time.
4. Build 6 (to 17 Jan): items 11, 12.
