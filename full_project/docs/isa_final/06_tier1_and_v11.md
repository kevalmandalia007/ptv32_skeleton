# 06: Tier-1 protocols in both roles, and the v1.1 sanity check (20 Dec 2026)

All 16 tier-1 protocols now run on the bit-exact ISS (`isa/ptv.py`) in both roles (controller/target, transmitter/receiver), with independent reference models wherever the other side is not trivially defined by the protocol. Code: `v11_programs_bundle.txt` (programs, ISS, audit, synthesis of the removed helpers) and `v11_tests_bundle.txt` (multi-chip test plumbing `t1lib.py`, tests, `run_all.sh`), on top of `isa_final_code_bundle.txt`, `eth10_bundle.txt` and `can_bundle.txt`.
Board model: several PTV chips plus models on shared nets (wired-AND / push-pull), each chip with the frozen pad model (1-clock output flop, 2-flop synchroniser, pull-ups, uo_out always driven).

## 1. Results (every row PASS)

| Protocol | Role A (program, words) | Role B (program, words) | What was checked | Measured range and limits |
|---|---|---|---|---|
| UART | `uart_fd.s` 22: TX and RX at once on one engine | (same engine) | partner with its own clock | 9600-115200; ±3% PASS, +8% FAIL (negative test) |
| SPI | `spi_ctrl.s` 10 | `spi_tgt.s` 16 (new) | target vs a reference controller that samples MISO on the rising edge; chip-to-chip; CS raised mid-byte | controller 15 MHz; target 7.5 MHz (4-clock pad loop) |
| I2C | `i2c_ctrl.s` 40 | `i2c_target.s` 40 | (v1.0) Sm/Fm/Fm+, stretching, repeated START, NACK | 1 MHz |
| WS2812 | `ws2812.s` 4 | `ws2812_rx.s` 11 (new) | chip-to-chip; random source over the whole datasheet window (T0H 0.25-0.55, T1H 0.65-0.95, period 0.9-1.85 µs) | latch IRQ per frame |
| 1-Wire | `onewire.s` 30 | `onewire_dev.s` 44 (new) | chip-to-chip; independent master with 61-120 µs slots and 1 µs recovery; reset in the middle of a read | a reset keeps a queued word that has not started |
| SD-SPI | `sd_host.s` 62 (new) | `sd_card.s` 19 (new, card emulator) | host vs independent card model: CMD0/8/55/41/58/17, NCR and NAC delays, R1/R3/R7; corrupted block; bad CRC7 (R1 0x09); chip-to-chip with card firmware | init 400 kHz (CS and MOSI high), block read 5.45 MHz, CRC-16 checked on chip |
| CAN 2.0A/B | `can_tx.s` 58 (fixed) | `can_rx.s` 87, paired SRAM (new) | 8 frames: standard and extended IDs, RTR, DLC 0/8/15, stuffing-heavy; transmitter only succeeds if the receiver ACKs; independent source with clock error; corrupted frame; 3 nodes arbitrating | 500 kbit/s and 1 Mbit/s; ±1.5% clock error; corrupted frame not ACKed; 0x120 beats 0x123 |
| JTAG | `jtag_host.s` 9 (new, late sampling) | `jtag_tap.s` 73, paired (new: 16-state TAP, IR, IDCODE, BYPASS, 8-bit user DR) | host vs two independent TAP models; host + chain of two PTV TAPs: IDCODE scan, IR capture 0001, user DR write and read-back through a BYPASS TAP, 2-cycle BYPASS chain, TLR reset | host 10 MHz; TAP 2.5 MHz |
| SWD | `swd_host.s` 50 (new) | `swd_tgt.s` 99, paired (new: SW-DP) | host vs independent SW-DP model; chip-to-chip: line reset, DPIDR, CTRL/STAT and SELECT write/read, AP read and write answered WAIT (data phase skipped, queued words flushed), bad request parity (no answer, line reset), bad write-data parity (WDATAERR set) | host 15 MHz; target 4.3 MHz |
| PS/2 | `ps2_dev.s` 52 (new) | `ps2_host.s` 28 (new) | chip-to-chip both directions: scan codes; ED 02 with the ACK bit and the 0xFA reply; host inhibit in the middle of a device frame (IRQ 3, re-sent) | clock 11.3-12.2 kHz (spec 10-16.7), data setup >= 3.1 µs. No independent model (chip-to-chip + spec timing checks) |
| NEC IR | `nec_tx.s` 33 (new, carrier made on chip) | `nec_rx.s` 24 (new) | TX timing against NEC; TX -> IR-receiver model -> RX; independent source scaled ×0.9 and ×1.1 with ±60 µs jitter; repeat code | carrier 38.0 kHz, duty 0.333; header 9000 / 4526 µs; marks 553 µs; spaces 588 / 1728 µs; repeat 2263 µs |
| PPS | `pps_gen.s` 9 (new) | `pps_rx.s` 6 (new, time-base stamps) | generator chip -> timestamping chip; period change through the FIFO; a real 1 PPS run (2 s at 60 MHz) | every period exactly 60,000,000 clocks, high time exactly 6,000,000; retune exact from the next period |
| I3C SDR | `i3c_ctrl.s` 51 (new) | `i3c_tgt.s` 61 (new) | chip-to-chip: 7E broadcast ACK, own address ACK, other address NACK, private write with T-bits (wrong T flagged), private read with T = 1, 1, 0; the controller never drives a 1 in open-drain phases | open-drain phases 3 MHz; push-pull writes 10 MHz, reads 6 MHz |
| MIL-STD-1553B | `m1553_tx.s` 50 (BC and RT) | `m1553_rx.s` 46 (bus monitor + RT logic) | BC chip and RT chip: receive command + 2 data -> status; transmit command -> status + 3 data; another RT address -> silence; corrupted command -> parity error, RT silent | 1 Mbit/s; bus levels exactly 30/60/90/120 clocks; RT answers in 6.7-6.8 µs (spec 4-12) with no host in the loop |

Earlier programs (v1.0, all re-run PASS): HDQ, RC-MM, UNI/O, SLIP, TPI, 4B/5B, histogram, flag barrier, CRC trailer, timestamper, USB-LS TX, 10BASE-T TX + RX, MDB.
Totals: 40 programs, 1,266 instructions; encoding audit PASS; full regression (`programs/run_all.sh`, 24 test files) PASS. The only FAIL lines are intended limit tests (speeds above the stated maxima, UART +8%, Ethernet jitter ±15/±20 ns, RC-MM ±70 µs).

## 2. Program bugs found and fixed by the campaign
- `can_tx.s`: eager autopull loaded the next frame's header after the 15th CRC bit (back-to-back frames broke); no bus-idle wait before SOF; a lost arbitration left the frame's data in the FIFO. All fixed (58 words; flush on loss; 11-bit idle integration).
- `spi_tgt.s`: CS-to-first-edge setup was 5 clocks; now 1 (MISO direction as a side-set on the bit wait).
- `onewire_dev.s`: slots missed at 1 µs recovery; fixed with the event-A latched edge and 0.1 µs ticks; register clash on the STATUS write.
- `jtag_host.s`: 6 -> 10 MHz with late sampling.
- `swd_tgt.s`: turnaround clocks taken as data or start bits; 33 bits shifted into a 32-bit ISR; write parity added.
- `i3c_tgt.s`: SCL falls missed during the address decode; fixed with event B and a fixed clearing point.
- `ps2_dev.s`: a frame finished on the stop bit was still reported as inhibited; ACK setup 1 -> 5 µs.
- `m1553_tx.s`: the sync-type bit was counted in the parity.
- `nec_tx.s`: trailing gap (>= 40 ms) so back-to-back messages cannot merge.

## 3. ISA and contract findings (decisions D44-D48)
| ID | Finding | Change |
|---|---|---|
| D44 | JTAG TAP at 1 MHz and the 1553 decoder saw a phantom edge / stale level right after start: the edge history and the synchronisers had not settled | engine start semantics: an engine issues its first instruction after the synchroniser depth (clock 4 after enable); its edge history is loaded with the current levels and its event latches are cleared |
| D45 | line coder, 2 matchers, 4 capture and 2 compare units: used by 0 of 40 programs; every job they were meant for was done exactly in software (CAN and USB stuffing, Manchester for 10BASE-T / 1553 / UNI/O, address matching for I2C / I3C / SWD / 1553, timestamps with a constant 3-clock offset, an exact 1 PPS). Synthesised (IHP slow corner, flops mapped): capture + compare 19,243 µm² (1,161 cells), matchers 11,155 µm² (669), minimal coder 1,773 µm² (102) | removed from v1.1 silicon; SPR 4-9 and 16-18 and event sources 3-7 become reserved (halt), STATUS[17:10] reads 0. About -32k µm² and -1.9k cells (chip ~440k -> ~408k µm²). The encodings stay reserved, so a later revision can bring them back |
| D46 | CRC used by 10 programs; a CAN node (TX + RX) and a 1553 node each need two CRC units at the same time | keep 2 pooled CRC units; the pre-approved "one CRC" saving is withdrawn |
| D47 | the ISS did not enforce the 64-word program limit | programs over 64 words need `paired=True` (a stopped neighbour lends its SRAM); CAN RX, JTAG TAP and SWD target are paired |
| D48 | ALU immediate is 10 bits; one program (1553 T/R in bit 10) needed one extra instruction | no change: there are no spare operand bits |

Checked and kept: 2 event latches (maximum used at once: 2, by the JTAG TAP and the I3C target); side-set direction roles (SPI target, SD card, SWD host and target); PINMODE writes mid-frame (I3C both roles); event B (JTAG TAP, I3C target); clock-exact WAIT (exact PPS, NEC, 1553 pacing). Unused in tier-1 but cheap (decode or a write port only), kept for the 134-protocol decomposition: OUT to pindirs/timer/ISR, PUSH/PULL if-forms, SHIFTCTL and EVx_CFG writes at run time, FIFO join, FLAGXOR, the "any change" event source.

## 4. Programming patterns added
- Latched edges: when the work between two edges can exceed half a bit, wait on event A/B instead of riseN/fallN (single-clock conditions), and clear stale latches with `cfg STATUS` (write 1 to clear) at a fixed point (1-Wire device, I3C target, JTAG TAP, CAN RX, PS/2 host).
- Late sampling for any controller reading a target that answers on the opposite edge (SPI, JTAG, SWD, I3C reads).
- Table-driven state machine: next states and handler addresses in one SRAM word, dispatched with `out pc, 7` (JTAG TAP).
- Engine-to-engine hand-off under a hard deadline with flags (1553 RT status in 4-12 µs, no host).
- Two speeds on one bus: slow open-drain phases, fast push-pull data (I3C).
- Empty-FIFO fill: PULL non-blocking copies X (SD card answers 0xFF until the firmware is ready; PPS keeps its period unless the host retunes).
- CRC-1 with init 1 = odd parity (PS/2, I3C, 1553); CRC on the IN path for receivers (CAN, SD, I3C).
- Frame length decoded on the fly from header fields (CAN IDE / RTR / DLC).
- Timer-paced bit cells: every level change right after `wait timer`, so all code paths have the same timing without padding (CAN, 1553, NEC).

## 5. Limits and open items (none is an ISA change)
- Target roles are bounded by the 4-clock pad loop plus per-edge software: SPI 7.5, SWD 4.3, JTAG 2.5 MHz; I3C open-drain 3 MHz.
- Paired SRAM: CAN RX, JTAG TAP and SWD target take 2 engines each (a full CAN node = 3 engines).
- Not implemented: CAN error frames and automatic retransmission (the host re-queues on IRQ 5); SD block write (CMD24); I3C CCCs (ENTDAA), IBI, HDR; 1553 mode codes and broadcast; a PS/2 model independent of our own programs; the USB-LS device role.
- Host link bandwidth: SD data and contiguous 1553 words need the host to keep the FIFOs fed (the ISS host is instantaneous); the host register map (next document) must budget this.

## 6. Area after v1.1
Chip logic ~408k µm² (~77% of the HLD's 527k usable), ~28-31k cells: still just above the team's 75% gate (395k). Next lever, already pre-approved: FIFO depth 2 (-40k) -> ~368k (70%). Decide at the skeleton hardening run.
