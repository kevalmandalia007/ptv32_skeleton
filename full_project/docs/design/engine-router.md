# Engine link: decision D49 + D50 (24 Dec 2026)

Keval asked for all 4 engines to talk to each other and delegated the design choice (24 Dec). **DECIDED.** Replaces the earlier router proposal in this file.

## The design
1. **Signals:** the 8 shared flags, as before (1 clock).
2. **Data:** every `PUSH` names its destination: any set of engines and/or the host. The receiver uses a normal `PULL`.
   - Syntax `push -> e2`, `push -> e0,e3,host`; plain `push` and autopush use the engine's default route (host configuration, reset = host).
   - Encoding: PUSH operand [14:10], bit 10-13 = engine 0-3, bit 14 = host, 0 = default route. These bits were reserved, so all v1.1 programs run unchanged. PULL must keep them 0.
3. **Hardware:** each word carries its 5-bit destination tag in the RX queue. An arbiter moves one word per clock, round robin, through the host's data register, so the chip keeps ONE 32-bit broadcast bus. Destinations with room are served at once; the others stay in the tag.
4. **FIFOs are 2 words deep** (was 4), TX and RX. This pays for the link.

## Numbers
| Property | Value |
|---|---|
| Throughput | 1 word/clock shared by all engines = 60 M words/s |
| Latency | 3 clocks (50 ns) from PUSH to visible in the receiver, + at most 3 clocks when all four send, + a host access |
| Loss | none with blocking PUSH |

**Correction (24 Dec, 21:35):** the table below was measured with the four bottom SRAMs misplaced off the die, so its absolute numbers are too low for every row. Re-checked for the two rows that matter: chosen link 65.8 % / 5,419 vs no link 69.1 % / 7,430 (workspace, corrected), and 78.9 % / 7,048 vs 84.7 % / 9,651 in the real GitHub flow. The decision stands; crossbar and first router were not re-run. Details: hardening/02_routing_study.md.

## Alternatives measured (skeleton FILL=0, v5 floorplan, clock tree + hold)
Metal3 track fill at placement densities 0.57 / 0.60 / 0.63; lower is better.
| Variant | Cells | Metal3 fill | GRT Metal3 / overflow |
|---|---|---|---|
| no link, FIFO 4 (before) | 30,418 | 45.5 / 44.7 / 44.4 | 60.4 % / 2,256 |
| first router, fixed routes, FIFO 4 | 30,715 | 49.2 / 49.6 / 52.4 | 66.6 % / 3,160 |
| full crossbar, FIFO 4 | 31,604 | - / 49.7 / - | 66.9 % / 3,530 |
| tagged link on one bus, FIFO 4/4 | 30,707 | - / 47.1 / - | |
| tagged link, TX 4 / RX 2 | 29,402 | 47.2 / 45.4 / - | |
| **tagged link, FIFO 2/2 (chosen)** | **28,176** | **42.7 / 43.9 / 44.4** | **59.1 % / 1,787** |

Why not the others: the crossbar and the first router add a second 32-bit bus; fixed routes cannot send to the host and to an engine from one program; TX 4 costs ~1,200 cells and showed no benefit in any test.

## Evidence
- RTL (`tb_link.v`): random tags, stalls and host traffic, 4 depth combinations: 4,307,252 deliveries expected and received in order, 0 errors, longest wait 3 clocks.
- ISS v1.2: all 24 test files (40 programs) give byte-identical output to v1.1, with 2-word FIFOs. Encoding audit PASS.
- `test_link.py`: 4 engines on one job: UART in -> swap letter case -> SPI out at 15 MHz, with a monitor copy and a checksum to the host, no host in the loop. PASS. Random all-to-all traffic PASS.
- FIFO 2 vs 4 with a slow host link (one word per 192 clocks = 48-bit frame at 15 MHz SCK): identical output in all 11 tests that react to a slow host.

## Limits
- Not yet inside real engine RTL; ISS and RTL link were tested separately, not in lock-step.
- The slow-host test used a constant delay. Host jitter (MicroPython pauses) is where deeper FIFOs would help: use RP2350 PIO + DMA.
- 11 tests change their output with a slow host at BOTH depths: that is link bandwidth, to be solved in the register map (e.g. several bytes per word), not FIFO depth.
- Head-of-line: a word waiting for the host or a full engine blocks later words of the same sender.
- If host and engines feed the same TX FIFO, the host's free-space check can race: a host write to a full FIFO is dropped and sets a sticky error flag. Give the host its own engine where possible.
- A receiver is not told who sent a word; put an ID in the data if needed. Two engines waiting on each other's full FIFOs deadlock.
- FIFO_JOIN (one direction, double depth) would now be 4 deep; not in the measured RTL, decide at engine RTL.

Code: isa_final/v12_bundle.txt.
