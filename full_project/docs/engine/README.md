# PTV-32 engine RTL: FROZEN 26 Dec 2026 (steps 1 and review of design/engine-rtl-plan.md)

**State: one real engine is written, reviewed and frozen (D66). It equals the simulator on every clock in every test, and its blocks and control rules are proven formally.** ISA v1.3. Host block, full chip and official layout are done since (host/README.md, chip/README.md). Not done: FPGA board.
Code: `engine/engine_v13_bundle.txt` (unpack command in its first line). Functionality list: `engine/audit.md`. On GitHub since 28 Dec (branches `ptv32-v1`, `ptv32-v1-complete`).
Freeze rule: a change to rtl/ or isa/ needs a DECISIONS.md entry and a clean `sim/all.sh`, `formal/run.py` and `sim/mutate.py`.

## Results on the frozen files
| Check | Result |
|---|---|
| Programs against the RTL, every clock (sim/regress.py, risk.py, families.py) | 22 + 15 + 20 tests pass, 84 programs, all 19 protocol families |
| Directed extremes (sim/extremes.py): slowest divider, longest timer, wrap-arounds, self-modifying code, FIFOs at one word per clock, all windows | 9 of 9 pass |
| Random programs, half of them tight loops (sim/fuzz.py) | 23.8 M engine clocks on the final RTL, 0 differences |
| Four engines + real link block + flags + pads against the simulator's chip (sim/quad.py) | 6.2 M engine clocks, 55,308 words between engines, 0 differences |
| Formal proofs (formal/run.py), each shown to fail on a planted bug (`--selftest`) | 10 of 10: adder (plain and hand-mapped), all 2^32 words legal / illegal, 64 conditions, datapath, pin windows, both FIFOs, CRC, control rules of the whole engine for any program |
| Planted bugs (sim/mutate.py) | 33 of 33 found by the fuzzer |
| RTL coverage of the tests (Verilator line, branch, toggle) | 497 of 499 points |
| Gate netlist (IHP cells, clock gates) against RTL | 172,500 clocks, 0 differences, no unknown value after reset |
| FPGA (Yosys, Gowin, ABC mapping) | 3,452 LUT4 + 293 ALU + 703 flops per engine: four take about 2/3 of the Tang Nano 20K |

## Size and timing (slow corner 1.08 V 125 C, 60 MHz; one engine + SRAM pair in a 404 um column, same recipe for all rows)
| | Synthesis area | Cells | After placement and repair | Slack, placed | Slack, after global routing |
|---|---|---|---|---|---|
| Stand-in of the layout that passed gds + precheck | 91,025 um2 | 6,710 | 105,560 um2 | +2.8 ns | +2.3 ns |
| Engine this morning (clock-gated) | 83,055 um2 | 5,609 | 98,275 um2 | +1.9 ns | - |
| **Frozen engine (`-DPTV_ICG -DPTV_CELLS`)** | **84,829 um2** | **5,689** | **100,641 um2** | **+3.3 ns** | **+3.0 ns** |

The +3.5 ns target of the plan is just missed, but the engine is now 0.5-0.7 ns better than the stand-in, whose full chip closed with 1.6 ns to spare. Runs scatter by about 0.2 ns. Only the real layout of the whole chip settles it. Slowest path: SRAM -> condition select -> next address -> SRAM.
Two build defines: `PTV_ICG` clock gates (-10 % area), `PTV_CELLS` hand-mapped carry tree (without it synthesis flattens the adder into a 6 ns ripple). FPGA and simulation use neither. Hold after the clock tree is about 0 before hold repair: check it in step 4.

## Blocks (rtl/)
| File | Job | Idea worth knowing |
|---|---|---|
| ptv_engine | issue, stall, next address, counters, control state, pause / step | no pipeline: the next address leaves in the same clock, the SRAM read is the only stage |
| ptv_decode | opcode to control signals, illegal words | steering signals use as few bits as possible, because an illegal word changes no state |
| ptv_cond | 64 conditions | every input is a flop; only the select is late |
| ptv_datapath | source bus, mask, adder / logic, one shifter | left shifts = right shifter with both ends reversed (wiring); OR = sum of the AND and XOR terms |
| ptv_add32 | prefix adder | carry cells placed by hand for the chip |
| ptv_tick | divider, 32-bit timer | counts down to a sign bit: tick is a flop, no compare |
| ptv_txq / ptv_rxq | 2-word FIFOs | bit order is fixed on entry; an RX word leaves when all its destinations took it |
| ptv_crc | any CRC up to 32 bits | the whole field is XORed in, then shifted n clocks: no serialiser |
| ptv_pins | IN / OUT / SET windows, side-set, events, pad latches | only drivable pads have latches (16 value, 8 direction) |
| ptv_reg | register with enable, plain or clock-gated | one place to switch |
| ptv_link | engine-to-engine arbiter (chip level, ready for step 3) | one word per clock over one shared register |

## How the host configures an engine
Reset the engine, load a short boot program, run it, stop, load the real program, run. The boot program writes X, Y, Z, W, ISR, timer, pin latches and the set-up registers with normal instructions (sim/cosim.py `Rtl.boot` is the reference and is what every test uses). Rules for the host library:
1. Write DIV late (it slows the boot program) and WRAP last; the 2 words behind `cfg WRAP` must not sit on the new wrap-top address.
2. Give the pads to the engine only after the boot program has set the pin latches.
3. Change `rev_pull` only while the TX FIFO is empty. Window bases are 0-23.
4. Debugging: `pause`, `step`, `pc`, `paused` (audit.md).

## Notes for steps 2 and 3
- The pin latch of the engine is the output flop. Behind it only owner and open-drain selection, no second flop (reference: sim/quad_tb.v, which is also the starting point of the full chip).
- A host write uses the link register for that clock. A host that wrote on every clock would starve the engine link; at 15 Mbit/s it cannot.
- Release of rst_n must be synchronised once at the top.

## Found and fixed
- First pass: five differences between simulator and spec; can_rx at 1 Mbit/s with DLC 1 or 5 (D54-D62).
- Review: pause / step was promised in the architecture and missing (D63); the adder was flattened by synthesis (D64); set-up helper always switched the CRC on; the pin proof was empty until its self-test showed it.
- The new programs had timing bugs of their own (EnDat start-bit search, LCD cycle time, 32-bit word in pair_rx). They were caught by the models and needed no hardware change.

## Limits, honestly
- About 55 of the 134 catalogue protocols are run by a program with its own model. The other ~80 got their programs on 28 Dec (design/final-review.md).
- Reduced scope: SD and eMMC read path only (host checks the CRC-16s); CAN FD base frames only, transmitter without arbitration; EnDat position read only; RMII receive only; slow protocols run time-scaled.
- The 24 original test files of v1.2 were not re-run; regress.py covers the same 43 programs with shorter tests.
- The proofs cover blocks and control rules; full equality with the simulator rests on testing.
- Numbers for timing are estimates before detailed routing.

## Rebuild it in another chat (rehearsed 26 Dec from the project copy in an empty folder: every step below passed)
1. Project tool: `project_read` on `engine/engine_v13_bundle.txt` and on `isa_final/unpack.py`. The bundle comes back as a **file path** (`local_file`), not as text, so it costs no context.
2. `python3 unpack.py /home/claude/ptv <local_file>` then `cd /home/claude/ptv; bash setup_tools.sh` (simulation, proofs; ~1 min) or `bash setup_tools.sh all` (also IHP cells, skeleton repo, OpenROAD; ~3 min).
3. `. /home/claude/ve/bin/activate; sim/all.sh 120` (about 10 min; every line must say 0 failures / 0 differences).

| What | Command |
|---|---|
| All protocol tests + random programs | `sim/all.sh SECONDS` |
| One protocol | `cd sim; pypy3 families.py canfd` (also regress.py, risk.py, extremes.py) |
| Proofs, and proof that they can fail | `python3 formal/run.py [--selftest]` |
| Planted bugs | `python3 sim/mutate.py WORKDIR 60` |
| Area, placement, slack (4 min) | `cd syn; NOFUZZ=1 DEF="-DPTV_ICG -DPTV_CELLS" ./try.sh NAME` |
| Slack with global routes | `cd syn; cp -r /home/claude/pnr/NAME /home/claude/pnr/X; D=/home/claude/pnr/X SYN=$PWD W=404.64 DENS=0.6 /home/claude/or/or.sh groute.tcl` |
| Gate netlist against RTL | `sim/gate.sh 100` |
| Write the bundle again after a change | `python3 bundle.py`, then save it to the project |

Tools: Verilator 5.020, Icarus 12, PyPy 7.3, yowasp-yosys 0.72, z3 5.5, OpenROAD 2.0_12381, IHP PDK commit e73adb40. `TOOLS=dir` puts them somewhere else.
