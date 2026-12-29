# Build 2: host register map and host block (kick-off notes, 26 Dec 2026)

**Goal:** the RP2350 can load, start, stop, debug and feed the four engines over 4 wires. Order: (1) register map as a short spec, shown to Keval before any Verilog; (2) host block in small tested pieces.
**Done when:** a simulated RP2350, using only CS, SCK, MOSI and MISO, loads the boot program and a UART program, runs it, sends and receives data, gets an interrupt, and reads the status; also with a slow and with a jittery host.
Plan date: with build 3, by 31 Dec.

## Fixed already (do not reopen)
| Topic | Decision | Source |
|---|---|---|
| Pins | ui_in[7] CS, [6] SCK, [5] MOSI; uo_out[7] = MISO while CS is low, IRQ level while CS is high | design/pin-architecture.md |
| Link | SPI mode 0; CMD 8, ADDR 16, then 32-bit words with auto-increment; CS high ends it; oversampled in the 60 MHz clock | HLD s3 |
| Speed | writes up to 15 MHz. Reads: MISO comes 60-77 ns after the SCK edge, so <= 11 MHz, or the RP2350 PIO samples late | HLD s3 |
| Engine set-up | no configuration bus: a boot program writes everything (D54). Four rules for the host library: engine/README.md | D54 |
| Engine-side signals | per engine: run, pause, step, rst_n, tx_we + tx_data + tx_level, rx_data + rx_tag + rx_level + rx_host_pop, halted, paused, pc, irq + cause | rtl/ptv_engine.v |
| Shared data register | the host uses the 32-bit register of the engine link; `hold` of ptv_link stops the link for that clock | design/engine-router.md, rtl/ptv_link.v |
| Memory | 64 x 32 per engine; host may write only while the engine is stopped. Pairs 0-1, 2-3 for up to 128 words, the lender stays stopped | D51 |
| Debugger | pause, step, pc, paused; registers are read by a small dump program | D63, engine/audit.md |

## The register map has to settle
1. Every address and bit; command byte; what an unknown address does.
2. Several bytes per 32-bit word. A 48-bit frame at 15 MHz is one word per 192 clocks; six old tests failed with one byte per word (SD and 1553 are the tight ones). Engines can already take 4 bytes from one word (autopull threshold 32, `out 8`), and bursts to one FIFO address save the header: check both before adding hardware.
3. Run, pause, step, reset as masks, so that several engines start on the same clock.
4. Owner of each pad (2 bits + enable), glitch filter, inversion, 1-flop fast input: which of them go in, at what cost.
5. Interrupts: causes per engine (program IRQ + cause, halted, RX not empty, TX has room), mask, latch, clear.
6. Mistakes: write to a full TX FIFO (drop + sticky flag), write to a borrowed SRAM, starting a lender, writing the SRAM of a running engine.
7. Flags (set, clear, read), time base read, a chip ID register.
8. Whether the optional UART-host mode (strap CS low at reset) is still worth it.

## Suggested pieces of the host block, each tested alone
Synchroniser + SCK edges -> shift register and transaction FSM -> address decoder -> SRAM write path -> FIFO push / pop through the link register -> control and status -> interrupt and MISO mux.

## Limits to check against
- Area: HLD budget ~18k um2. Engines ~85k um2 each; the team gate is 75 % of ~652k um2 usable.
- Wiring is the scarce thing, not area: one 32-bit write bus, one 32-bit read path; no wide registers far from their users. Read "Rules for the real RTL" in hardening/02_routing_study.md first.
- One clock domain; every flop reset; release of rst_n synchronised once at the top.
- The pin latch of an engine is the output flop (D65): only static selection behind it.
- Verification like the engine: Python model first, lock-step or scoreboard, formal proof of the FSM and FIFO paths, planted bugs.

## Read (in this order, nothing else needed to start)
claude/HANDOFF.md "CURRENT STATE" -> this file -> engine/README.md -> design/high-level-architecture.md s3 -> design/engine-router.md. For the board side later: design/board-verification.md.
