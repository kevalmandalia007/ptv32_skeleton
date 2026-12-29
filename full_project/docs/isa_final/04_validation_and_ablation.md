# 04: Validation and ablation (PTV-32 v1.0), 19 Dec 2026

Everything here was run on the bit-exact ISS (`isa/ptv.py`). The ISS executes only decoded 32-bit words, so every passing program also tests the encoding. Code: `phase4_bundle*.txt` + `isa_final_code_bundle.txt` (final, supersedes the earlier bundles).
Pad model: 1-clock output register, 2-flop input synchroniser, open-drain wired-AND with pull-ups, uo_out pads reset driving 0, ui_in input-only.

## 1. Program results (20 programs, all PASS on the ISS)

| # | Program | Class | Words | What was checked (measured) |
|---|---|---|---|---|
| 1 | UART full duplex, one engine (`uart_fd.s`) | tier-1 benchmark | 22 | both directions at once against a partner with its own clock; N=4: ±3% mismatch PASS, +8% FAIL (negative test); 9600 / 115200 via divider |
| 2 | MDB 9-bit multi-drop | blind (held-out list) | 22 (same program, NB=9) | 9600 baud, ±2% PASS at 4x oversampling; ±3% PASS at 8x; no new code |
| 3 | SPI controller mode 0, variable length (`spi_ctrl.s`) | tier-1 benchmark | 10 | full duplex at 15 / 10 / 6 MHz SCK; late sampling absorbs the 4-clock round trip |
| 4 | I2C controller (`i2c_ctrl.s`) | tier-1 benchmark | 40 | Sm/Fm/Fm+, with and without 3 µs clock stretching: tLOW, tHIGH, fSCL all within UM10204 limits; stuck-SCL timeout raises IRQ |
| 5 | I2C target (`i2c_target.s`) | tier-1 benchmark, target role | 40 | two-chip board test against program 4 at 400 kHz and 1 MHz: writes, reads with ACK/NACK, repeated START (event A escape), NACK on a wrong address |
| 6 | WS2812 (`ws2812.s`) | tier-1 benchmark | 4 | T0H 0.383 µs, T1H 0.883 µs, period 1.250 µs (datasheet windows); empty FIFO = latch pulse |
| 7 | 1-Wire controller (`onewire.s`) | tier-1 benchmark | 30 | reset + presence, write 0xCC 0xBE, read 2 bytes from a datasheet-timed slave |
| 8 | TI HDQ host (`hdq.s`) | blind (held-out list) | 42 | break, write, read; host '1' low 17 µs (spec 0.5-50), '0' low 102 µs (spec 86-145); device bits decoded by timer measurement, branch-free |
| 9 | Philips RC-MM receiver (`rcmm.s`) | blind (held-out list) | 31 | 4-ary pulse-distance decode, 8 messages; ±40 µs edge jitter PASS, ±70 µs FAIL (bins overlap: physical limit) |
| 10 | Microchip UNI/O master (`unio.s`) | blind (held-out list) | 20 | Manchester in 3 constant-time instructions, MAK, SAK sampled in-slot; TE 10 / 20 / 32 / 100 µs |
| 11 | SLIP encoder (`slip_enc.s`) | blind (held-out list) | 23 | RFC 1055 byte stuffing, 8 frames, 38 escapes |
| 12 | Atmel TPI programmer TX (`tpi_tx.s`) | blind (held-out list) | 17 | 20 frames, even parity computed by the CRC helper set as CRC-1, uniform 16-clock TPICLK |
| 13 | USB low-speed TX (`usb_ls_tx.s`) | toughest outlier | 25 | NRZI + bit stuffing + EOP in software at 1.5 Mbit/s; stuffing exact (5 bits in a 0xFF run, 1 at packet end); every edge on the 40-clock grid (zero jitter) |
| 14 | 4B/5B encoder (`table_4b5b.s`) | blind, table-driven line code | 6 + 16 table | LOAD from program SRAM, 7 ticks per symbol |
| 15 | Histogram (`table_hist.s`) | data-table mode | 17 | LOAD/STORE read-modify-write in the borrowed neighbour SRAM |
| 16 | Start barrier (`flag_sync.s`) | multi-engine | 10 | two engines synchronised by flag 0: skew 0 clocks; consume clears the flag |
| 17 | CRC-8 trailer (`crc_tx.s`) | helper interface | 11 | CRC in the OUT shift path; 7 frames incl. Maxim AN27 example ROM -> 0xA2 |
| 18 | Edge timestamper (`timestamp.s`) | time as a resource | 5 | offset from pad edge to time-base read is a constant 3 clocks at divider 1, 7.3 and 37.5 (clock-exact WAIT) |
| 19 | **10BASE-T Ethernet TX + RX, pure software** (`eth10_tx.s`, `eth10_rx.s`, `test_eth10.py`) | stretch goal, class A | 28 + 23 | two-chip test: TX waveform checked by an independent decoder (edges only 50/100 ns apart, TP_IDL 300 ns, NLP 100 ns); RX bit-exact with valid FCS at ±100 ppm (also ±1000 ppm) and up to ±11 ns edge jitter (fails at ±12 ns). TX buffers the frame in the borrowed SRAM as (b, ~b) pairs: max 126 bytes incl. preamble/FCS (payload <= 100 bytes). Uses 3 engines (TX + lender + RX). Not done: carrier sense/collision, on-chip FCS (host computes/checks), full-size frames, RX draining at 10 Mbit/s over the host link |

Coverage against the mission's blind-construction test: 8 structurally different archetypes that are not in the design set (MDB, HDQ, RC-MM, UNI/O, SLIP, TPI, 4B/5B, USB-LS), plus the toughest outliers (USB-LS bit stuffing, I2C target with repeated START). Not simulated but assembled from listed programs: Microwire and MAX7219 = `spi_ctrl.s` with CS polarity and frame length changed; LANC and SWIM are open-drain timed single-wire protocols that follow the HDQ/1-Wire pattern.

## 2. ISA changes forced by validation (all recorded in DECISIONS.md)

| ID | Found by | Change |
|---|---|---|
| D36 | UART: uo_out pads reset driving 0 gave a false start bit | per-engine pin latch (value + dir) is host-writable while the engine is stopped |
| D37 | SPI late sampling vs a full RX FIFO | pin effects happen at issue (side-set drive, IN sample); a stall only delays completion |
| D38 | SPI at 15 MHz: 4-clock round trip | no ISA field: documented late-sampling pattern |
| D39 | I2C after clock stretching | keep clock-exact wake; rule tLOW + tHIGH >= 1/fSCL when choosing delays |
| D40 | USB-LS: `osrbit` after the 32nd shift | eager autopull: refill right after the threshold shift if the FIFO has data |
| D41 | area audit (section 4) | OUT always shifts right, IN always shifts left; bit order = optional bit reversal at the FIFO boundary (`rev_pull`, `rev_push`); removes a second barrel shifter and reversal muxes from the shift path |
| D42 | area audit | special-register map renumbered (20 SPRs); engines read only run-time values (TIMER, TB_LO/HI, CAP0-3, CRC_VAL, STATUS); config SPRs write-only from the engine |
| - | encoding audit | decoder rejects side-set bits when E = 0; assembler `.word` for tables |

## 3. Encoding audit (`checks/audit.py`, PASS, 0 failures)
1. Geometry: every opcode's fields are disjoint and inside [27:0]; riders sit at [27:18] in all 11 opcodes.
2. Round trip: 66,000 random legal words encode -> decode -> identical fields.
3. Reserved encodings: 10,080 probes (each reserved bit of each opcode, reserved values, opcodes 11-15, side-set bits with E = 0, every CFG read/write of every SPR index) all halt as illegal.
4. Programs: 17 program files, 353 instructions; every word decodes and re-encodes bit-exactly; every opcode is used.
Static usage: SET 89, JMP 73, WAIT 38, MOV 22, PUSH/PULL 20, OUT 17, ALU 15, IN 13, LDST 4, CFG 3+, FLAG 3. Side-set rider on 9% of instructions, delay rider on 18%. 21 distinct conditions used. Spare encoding room: opcodes 11-15, condition 0x03, OUT destinations 10-15, SET destination 7, MOV op 3, ALU op 7, FLAG action 3, LOAD/STORE size 3, SPR 20-31.

## 4. Area audit (Yosys + ABC, IHP sg13g2 stdcell slow corner 1.08 V 125 C, pre-layout)
Liberty and SRAM timing fetched from IHP-Open-PDK (`checks/synth/`). Flop: sg13g2_dfrbpq_1 = 49.0 µm² (dfrbp_1 52.6).

| Block (per engine) | Area µm² | Delay (slow) | Note |
|---|---|---|---|
| Datapath before D41 (2 directions, shared adder) | 27,974 | 5.5-8.6 ns | `dp_shared` |
| **Datapath v1.0 (D41)** | **23,117** (2,636 cells) | 5.7 (speed map) - 9.7 ns (area map) | one write bus, 2 shifters, 1 adder, 8:1 shared source mux, CFG read mux |
| Next-PC + 64-entry condition unit | 3,380-4,353 | 2.1-2.4 ns | all conditions from registered state |
| Register write enables (4 x 32) | 2,787 | | |
| Pin windows (OUT/SET shared rotator, side, IN; mod 24) | 4,768-5,233 | 1.2-1.9 ns | HLD pin-subsystem line |
| Timer, divider, delay, thresholds (logic) | 3,657 | 4.0-5.7 ns | HLD divider/timer line |
| Decode, FIFO control, events (not synthesised) | ~3,000 | | estimate |
| Core state flops: 408 x 49.0 | 19,988 | | PC, X-W, OSR/ISR, counters, config incl. window masks |
| **Engine core (HLD "core" scope)** | **~53,000** | | HLD estimate: 34,000 |

Chip logic estimate: HLD 344k -> about 440k µm² with v1.0 cores (+77k cores, +18k divider/timer), i.e. ~83% of the HLD's "usable" 527k (60% density basis), ~50% real placement density; ~30-33k cells against the ~32K-cell guideline. The overrun comes mostly from frozen state (4 x 32-bit registers, OSR/ISR, 32-bit timer, 16.8 divider, 8 x 4x32 FIFOs). The ISA's own additions (64 conditions, WAIT escape, events, CFG) cost about 5k per engine.
Mitigations, in order: (1) RTL follows the measured shared-datapath structure (done in these numbers); (2) skeleton hardening run (scheduled) replaces estimates; (3) pre-approved HLD savings if still above 75%: FIFO depth 2 (-40k; host link bandwidth is the limit anyway), RX FIFO 16-bit (-20k), one CRC (-6k); (4) ISA reserve, not taken now: Z/W 16-bit (-10k chip), drop MOV bit-reverse (-2.4k chip).

## 5. Timing audit (slow corner)
- SRAM RM_IHPSG13_1P_64x16_c2: clock-to-DOUT 4.88-5.12 ns; ADDR setup <= 0; MEN setup <= 0.85 ns.
- Next-PC: 5.12 + 2.4 + ~1.0 wire + 0.85 = ~9.4 ns of 16.67: slack ~7 ns. `out pc` adds no shifter after D41 (data = OSR & mask).
- Datapath to registers: 5.12 + 5.7..9.7 + ~1.8 = 12.6..16.6 ns: slack 0.1-4 ns depending on mapping effort. This is the critical path; RTL rule: decode opcode/selects directly from SRAM DOUT with shallow logic, keep the CFG read mux off the ALU input path, timing-driven synthesis.

## 6. Ablation log
Rule: a feature stays only if a program uses it or a decomposition primitive needs it, and its cost is justified.

| Feature | Used by (programs) | Needed by (134-protocol decomposition) | Cost | Verdict |
|---|---|---|---|---|
| side-set rider, 5 role-mapped controls | SPI, I2C ctrl, WS2812, TPI (9% of instructions) | 54 protocols drive a clock/strobe with data in one tick; 8080 needs 4 controls | 6 bits/word | keep; without it SPI halves to 7.5 MHz |
| delay rider (4 bits) | 18% of instructions | class-B/C pulse timing | 4 bits/word | keep |
| WAIT escape (timer / event A) | I2C ctrl/target, HDQ, RC-MM, 1-Wire style timeouts | aborts on START/STOP, bus timeouts | 2 bits | keep |
| clock-exact WAIT + divider re-phase | timestamp (constant offset), I2C stretch | soft clock recovery (DPLL) | divider reset input | keep |
| 64-entry condition space + invert | 21 distinct conditions | 63 needed | ~4k µm² incl. next-PC | keep |
| osrbit / isrbit | HDQ, USB-LS / (none) | per-bit decisions; CAN destuffing, Manchester RX | 1 mux input each | keep |
| event B, evB condition | (none) | I2C target STOP report, DVP VSYNC+HSYNC, CAN idle | ~12 flops | keep |
| ALU OR, shift left | (none) | mask building, field assembly | free (shared logic/shifter) | keep |
| PUSH/PULL iffull/ifempty | (none) | variable-length frames with manual push | decode only | keep |
| OUT -> timer / ISR | (none) | timer-from-data (IR blaster, servo), bit repacking | decode only | keep |
| LOAD/STORE | 4B/5B, histogram | data-table mode (frozen R25) | ~3k chip | keep |
| FLAG set/clr/irq, consume | barrier, error IRQs | multi-engine protocols | small | keep |
| MOV invert / reverse | UNI/O, HDQ / UNI/O | Manchester, bit order mid-word | ~0.6k per op | keep (reverse is first in line if area forces it) |
| shift direction per register (PIO style) | replaced | - | 2nd shifter + reversal muxes, ~4.9k/engine | **removed (D41)**, replaced by FIFO-boundary reversal |
| config SPR read-back by engines | none | host reads config | 3 mux sources | **removed (D42)** |
| earlier removals (Phase 3) | | | | OUT delay dst, out exec, LOOP, per-instruction IN/OUT reverse, WAIT time latch, JMP-pin base, FLAG REL bit, stall-state registers |

## 7. Top risks
| Risk | Evidence | Mitigation |
|---|---|---|
| Area / cell count above the 75% gate | section 4: ~440k µm², ~30-33k cells | hardening run first; FIFO depth 2 / RX 16-bit / one CRC are pre-approved savings |
| Datapath timing thin at slow corner | 0.1-4 ns slack pre-layout | shallow decode from SRAM DOUT, CFG mux off the ALU path, timing-driven flow; next-PC has 7 ns slack |
| Synchronous inputs at high clock rates | 4-clock round trip | late-sampling pattern (D38); SPI controller 15 MHz proven |
| Host packing conventions changed by D41 | rev_pull / rev_push, dispatch on low bits | host Python library owns packing; documented in the spec |
| Helpers only partly exercised | CRC + time base tested; line coder, matchers, captures not yet | cocotb tests in the RTL phase |
| ISS vs RTL divergence | ISS is the contract | cycle-by-cycle cocotb co-simulation against the ISS |
| Tier-1 freeze gate not yet complete | 6 of 16 tier-1 benchmarks run (UART, SPI ctrl, I2C ctrl, I2C target, 1-Wire, WS2812); 14 further programs run | run SPI target, JTAG, SWD, PS/2, CAN, PPS, NEC IR, SD-SPI, I3C, 1553 next; they exercise side-set direction roles, PINMODE writes, event B, matchers, coder, captures |
