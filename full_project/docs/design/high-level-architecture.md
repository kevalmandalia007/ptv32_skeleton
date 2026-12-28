# High-level architecture v1 (17 Dec 2026)

Status: **v1 FROZEN 17 Dec 2026.** FINAL pin constraints; architecture v1 for ISA design and RTL. Only two checks may reopen it: (1) skeleton hardening run (area, SRAM placement, ExtendPowerStripes), (2) full-duplex UART on one engine in the ISS. Fallbacks: shrink FIFOs / drop one CRC; 2 engines for UART-type protocols. Every choice cites the analysis it comes from.
Inputs: specs/competition-spec.md, research/decomposition/00-synthesis.md (R1-R27), design/area-and-pin-budget.md (measured areas), design/pin-architecture.md + design/pin_choice.py (pin study), design/board-verification.md (board, firmware, pad facts).

## 0. One-paragraph summary
Four identical PIO-style programmable engines run one protocol each (or one protocol on two engines when it needs more). A pin subsystem gives any engine any of 20 protocol pins with open-drain, inversion, filtering and fixed latency. A small pool of datapath helpers (CRC, line coder, pattern matcher) attaches to engines that need per-bit work faster than software. A shared 48-bit time base gives 1-tick timestamps and scheduled edges. The RP2350 loads programs and exchanges data over a 4-pin SPI-style host link; nothing about any protocol is fixed in silicon.

```
             RP2350 (PIO, GPIO22/23/24/40)
                 | CS SCK MOSI      ^ MISO/IRQ
                 v                  |
   +------------------- Host interface ------------------+
   | loader | register map | per-engine TX/RX FIFOs | IRQ |
   +-----------------------------------------------------+
        |            |              |              |
   +---------+  +---------+   +---------+   +---------+   Program SRAM
   | Engine0 |  | Engine1 |   | Engine2 |   | Engine3 |   64 x 32 each
   +---------+  +---------+   +---------+   +---------+   (pairable to 128)
        |  inter-engine flags (8)  |  time base 48-bit + 4 capture + 2 compare
   +------------ Helper pool (attach by config) ------------+
   | CRC x2 | line coder x1 | pattern matcher x2           |
   +-------------------------------------------------------+
   +------------------- Pin subsystem ---------------------+
   | in: sync -> filter -> edge detect -> 24-bit snapshot  |
   | out: owner mux -> mode/invert -> output register      |
   +-------------------------------------------------------+
     ui_in[4:0]        uio[7:0]          uo_out[6:0]
```

## 1. FINAL pin constraints

### 1.1 Physical facts (fixed by Tiny Tapeout / IHP / board; verified)
| Item | Value | Source |
|---|---|---|
| Pins | 8 ui_in (in), 8 uo_out (out), 8 uio (bidir), clk, rst_n | problem statement |
| I/O voltage | 3.3 V, not 5 V tolerant | TT GPIO spec |
| Pad delay / jitter | ~10 ns round trip, few ns jitter, ~66 MHz max toggle (estimates) | problem statement |
| uio read-back | uio_in = real pad level even while driving | IHP pad model p2c = pad |
| RP2350 wiring | ui_in0-7 GPIO17-24, uio0-7 GPIO25-32, uo_out0-7 GPIO33-40, clk GPIO16, rst_n GPIO14; no series resistors | DBv3 netlist + firmware map |
| DIP switches | ON = 1 kOhm pull-up to 3V3 on ui_in | netlist |
| 7-segment | on uo_out via 510 Ohm, bridged jumpers JP2-JP9 (cuttable) | netlist |
| Pull-ups on uio | none on board | netlist |
| External clock | header via JP1; RP releases clk in ASIC_MANUAL_INPUTS | netlist + firmware |

### 1.2 Allocation (decided)
| Pins | Use | Count |
|---|---|---|
| ui_in[7] CS, ui_in[6] SCK, ui_in[5] MOSI | host link in | 3 |
| uo_out[7] | MISO while CS low; IRQ level while CS high | 1 |
| ui_in[4:0] | protocol inputs | 5 |
| uo_out[6:0] | protocol outputs | 7 |
| uio[7:0] | protocol bidirectional | 8 |
| **Total for protocols** | | **20** |
Optional UART-host mode (strap: CS held low while rst_n rises): host on ui_in[3]/uo_out[4]; ui_in[7:5] and uo_out[7] join the protocol pins (22 total).
Evidence: pin study C2 = 98.3% / 94.3% / 88.4% of all 2/3/4-protocol combinations fit (design/pin-architecture.md); alternatives gain <= 1.5 points at real cost.

### 1.3 Rules (must hold in every demo and in the toolchain)
1. Lines that drive and read the same wire go on uio. Pure outputs on uo_out first; pure inputs on ui_in[4:0] (option A) first; overflow to uio.
2. Option A (external devices on ui_in[4:0]): firmware ASIC_RP_CONTROL, then set ui_in[4:0] to Pin.IN. Option B: RP2350 drives all ui_in, external devices on uio + uo_out only (15 pins).
3. DIP switches 6-8 (ui_in[7:5]) OFF. DIP switches for any ui_in used by an external device OFF.
4. Never two drivers on one wire: RP2350 GPIOs on uio stay inputs unless the RP2350 is the protocol partner.
5. Pull-ups for I2C/1-Wire/PS/2/open-drain buses on the Pmod (RP2350 internal pull-ups only for slow tests).
6. Level shifting for 5 V devices on the Pmod.
7. 10BASE-T or other tight-ppm demos: external oscillator via the clock header.

## 2. Clocking and reset
- One 60 MHz domain. No PLL, no second clock (TT multi-clock unconfirmed; not needed).
- Host link oversampled: SCK <= 15 MHz (>= 4 samples per SCK period).
- rst_n resets every flop. SRAM is not reset: engines come out of reset STOPPED; nothing runs until the host loads and starts it.
- Reset pin state: all pin owners off, all uio_oe = 0 (inputs), uo_out = 0, IRQ low.

## 3. Host interface
- SPI mode 0, CS-framed transactions: CMD (8) | ADDR (16) | DATA (32-bit words, address auto-increments).
- Commands: WRITE_MEM, READ_MEM, WRITE_CFG, READ_CFG, CONTROL (start/stop/step/reset per engine mask), PUSH_TX, POP_RX, STATUS.
- Per-engine stop/load/start: one engine can be reprogrammed while the others keep running (SRAM port is free when its engine is stopped).
- IRQ: per-engine masks (RX not empty, TX low, program IRQ, error); OR'ed onto MISO when CS is high.
- RP2350 side: a PIO program with GPIO base 16 (hardware SPI peripheral does not match these pins).
- Bandwidth: ~15 Mbit/s raw; full image (~11 kbit) loads in < 1 ms.
- Read-timing limit (feasibility check 18 Dec): MISO is launched from the synchronised SCK edge: pad in ~5 ns + sync/edge detect 2-3 ticks + output flop 1 tick + pad out ~5 ns = 60-77 ns from the host's SCK edge to a new MISO bit. Standard SPI mode 0 (host samples on the next rising edge) therefore needs a period of at least ~85 ns: reads <= ~11 MHz. Writes are unaffected (SCK and MOSI see identical sync delay; MOSI changes half a period, 2 ticks at 15 MHz, from the sampling edge): 15 MHz OK. Fix on the host, no chip cost: the RP2350 PIO samples MISO late (delayed sampling), or reads run at 10 MHz. The register-map spec must state this.
- Components (for RTL): (1) 2-flop sync + SCK edge detect on CS/SCK/MOSI, (2) 32-bit shift-in/shift-out + bit counter, (3) transaction FSM CMD(8) ADDR(16) DATA(32)*, auto-increment, reset on CS high, (4) address decoder/register map, (5) SRAM write port (32-bit word -> two 16-bit macros; only when the engine is stopped or the borrower is not accessing), (6) per-engine TX/RX FIFOs, (7) engine control start/stop/step/reset + PC/register readback, (8) IRQ unit (per-engine causes, mask, latched pending), (9) MISO mux (data while CS low, IRQ while CS high); optional UART-host path on ui_in[3]/uo_out[4] (see design/isa-inputs.md C2 for the extra output muxes).
Evidence: R9 (dispatcher), R23 (preloaded replies), R24 (IRQ); live-command API differentiator.

## 4. Engines (x4, identical)
| Block | Spec | Evidence |
|---|---|---|
| Instruction | 32-bit word, ~10-12 opcodes (JMP, WAIT, OUT, IN, PUSH/PULL, MOV, SET, ALU, FLAG, CFG), one per tick unless delayed or waiting | R1-R9; HANDOFF strawman |
| Side-set | every instruction can set up to 5 pins AND their directions in the same tick | R1, R2 (20 protocols <= 4 ticks per pin event) |
| Delay | small per-instruction delay (3-5 bits) | R3, section 9 counter widths |
| Shift | OSR and ISR 32-bit, autopull/autopush, 1-8 lanes per step, direction + bit reverse | R4 |
| Registers | 4 general 32-bit registers (X, Y, Z, W) | R5, R15; enables full-duplex polling loop (section 4.1) |
| Divider | 16.8 fixed-point, writable by the program | R11 |
| Timer | 32-bit timer with timeout target for WAIT | R6, R12 |
| Condition unit | pin level/edge, pin-pair relation (A edge while B level), value/mask match, any-change, FIFO/timer/flag states | R7, R8 |
| FIFOs | TX 4 x 32, RX 4 x 32 | R9, R23 |
| Stall state | programmable pin levels held while waiting for FIFO data | R19 |
| Pin bases | separate IN, OUT, SET, SIDESET and JMP-pin bases into the 32-entry pin space | pin-architecture.md section 3 |
| Program memory | 64 x 32 SRAM per engine (single port); pair mode: an engine may use a stopped neighbour's SRAM as words 64-127 | competitor programs 8-125 words; measured SRAM 5.4x denser than flops |
| Fetch | synchronous SRAM -> next-PC computed before the edge; 1 instruction per tick sustained | HANDOFF note |

### 4.1 Concurrency model
- One protocol per engine by default. Protocols needing two independent timelines at high speed use two engines linked by flags.
- Full-duplex UART-type protocols (UART, RS-232, RS-422, MIDI, async PPP: the only 5 that need 2 timelines) run on ONE engine as a polling loop at 3-8x oversampling (TX in OSR/X, RX in ISR/Y, phase counters in Z/W). Feasible up to ~1 Mbaud (60 ticks per bit). To be proven in the ISS before ISA freeze.
- If proven: 4-protocol combinations that fit pins + engines rise from 75.3% to 88.4% (pin_choice.py). If not: fall back to 2 engines for those 5 protocols.
- Inter-engine flags: 8 shared flags, set/clear/wait from any engine; synchronous multi-engine start from the host.

## 5. Helper pool (attach to any engine by config)
| Helper | Count | Function | Evidence |
|---|---|---|---|
| CRC/parity unit | 2 | width 1-32, poly, init, reflect, xorout, residue check; fed by the engine's shift path | R16: 33 CRC + 33 parity; 6 kum2 each (measured) |
| Line coder | 1 | NRZI, Manchester, biphase-mark encode/decode; bit stuffing/destuffing (count programmable) | R17: USB-LS, 10BASE-T, CAN, S/PDIF, DALI |
| Pattern matcher | 2 | 32-bit compare + mask of the input shift register every bit; flag to condition unit | R18: ~15 fast receivers (SYNC, SFD, flags, preambles) |
Pooling rationale: rarely more than 2 concurrent protocols need the same helper; pooling halves area vs one per engine and keeps engines identical.

## 6. Time base
- Global 48-bit free-running counter (54 days at 60 MHz).
- 4 capture channels: any pin edge latches the counter, 1-tick resolution, fixed latency; readable by engines and host.
- 2 compare channels: fire a flag or a pin edge at an absolute time (PPS generation, scheduled output).
Evidence: R13 (22 users; PPS, IRIG, 10 MHz monitor are HFT-relevant).

## 7. Pin subsystem (24 pads -> 32-entry pin space)
- Pin space: P0-P4 ui_in[0..4] | P5-P12 uio[0..7] | P13-P19 uo_out[0..6] | P20-P22 ui_in[5..7] (host, readable) | P23 uo_out[7] (host) | P24-P31 read 0.
- Input path per pin: 2-flop synchroniser (1-flop fast mode) -> glitch filter 0/2/4/16 ticks -> inversion -> snapshot; rise/fall detectors shared by all engines. Fixed latency, documented.
- Output path per pin: owner register selects one engine's (value, oe) -> mode (push-pull / open-drain) -> inversion -> output flop right before the pad.
- Every engine reads every pin (sniffing, read-back, shared-pin protocols); only the owner drives.
Evidence: R10, R21; read-back verified at pad model.

## 8. Area budget (estimates from measured blocks; +-30%)
Die 1.0 mm2. SRAM macros counted at macro area; logic at 60% placement density on the remaining area.
| Block | Estimate (um2) |
|---|---|
| 4 engine cores, full ISA (~2x the measured UART-subset core) | 136,000 |
| 8 FIFOs (4 x 32) | 84,000 |
| 4 dividers + 4 timers | 12,000 |
| Helper pool (2 CRC, line coder, 2 matchers) | 28,000 |
| Time base (48-bit counter, 4 capture, 2 compare) | 20,000 |
| Pin subsystem (crossbar, per-pin config, sync/filter/edge) | 42,000 |
| Host interface, loader, register map, IRQ | 18,000 |
| Flags and glue | 4,000 |
| **Logic total** | **~344,000** |
| SRAM: 8 x (64 x 16) macros = 4 x 64 x 32 | 122,000 macro area |
Usable logic area = (1,000,000 - 122,000) x 0.6 = ~527,000 -> logic uses ~65%. A fifth engine (+~58,000 logic, +~30,000 SRAM) would push it to ~79% before clock tree and hold buffers: rejected. Engine count stays a parameter until the first hardening run.
Savings if needed: RX FIFOs 4 x 16 (-20k), one CRC (-6k), FIFO depth 2 (-40k).

## 9. Verification hooks built into the architecture
- Single-step and halt per engine; PC and registers readable by the host (debugger for the write-up and blind trials).
- Engine 3 can act as a logic analyser on any pins (capture to RX FIFO with timestamps), so the chip can check its own protocols in loopback without external equipment.
- Same program image runs on: Python ISS -> RTL sim -> gate-level sim -> Tang Nano 20K -> silicon.

## 10. Decisions this document closes
| Decision | Value |
|---|---|
| Pins for host | 4 (ui_in[7:5], uo_out[7]); 20 for protocols |
| Engines | 4, identical, parameterised |
| Instruction width | 32 bits |
| Program memory | 64 x 32 SRAM per engine, pair mode to 128 |
| Helpers | pooled: CRC x2, line coder x1, pattern matcher x2 |
| Time base | 48-bit, 4 capture, 2 compare |
| Clock | single 60 MHz domain |

## 11. Open, to settle in ISA design (by benchmark numbers)
0. HARD REQUIREMENT: every engine pin window (OUT, IN, SET, side-set, JMP-pin bases + counts) must address up to 16 pins anywhere in the 32-entry pin space, and windows of different engines may interleave. Source: protocols/ref/pin-fit.md (HUB75 13 outputs, MII/IEEE 1284/DVP 14 pins on one engine). Check the ISA encoding against it before freeze. Use case: two pin-heavy protocols on two engines, other two engines idle and lending their SRAM (fits: QSPI+HD44780, RMII+QSPI, RMII+HD44780 in both options; MII+QSPI, MII+HD44780, DVP+HD44780 in option A only).
1. Prove full-duplex UART in one engine in the ISS (decides concurrency headline).
2. Exact opcode/field encoding; side-set width (4 vs 5 pins); delay width.
3. FIFO width 32 vs 16 for RX after area synthesis.
4. Confirm IHP SRAM macro sizes available for CMOS5L (64 x 16 measured; check 64 x 32 / 128 x 32) and the ExtendPowerStripes flow on one macro early.

## 12. Fast replies and fast streams (added 17 Dec)

### 12.1 Replies faster than the host (deadline <= ~20 us)
12 protocols must answer within 0.1-12 us (decomposition.json, dl field): SPI target 0.1, CAN 0.2, CAN FD 0.1, I2C target 1.2, DDC/EDID 1.2, T-format 2, NES/SNES 2, Joybus 3, 1553 RT 4, USB-LS device 5, Profibus 7.3, USB-LS host 12. No host can be in this loop; the engine answers alone using three mechanisms:
| Mechanism | How | Protocols |
|---|---|---|
| M1 Self-generated reply | program computes it (ACK slot, handshake, status word, timeout) | CAN/CAN FD ACK, USB handshakes, USB host response timeout, 1553 status word |
| M2 Preloaded reply | TX FIFO (16 bytes) or a data table (12.3) the host fills in advance and refills between requests | SPI target, NES/SNES, Joybus, T-format, Profibus, 1553 data, USB IN data, EDID (128 B), I2C register map |
| M3 Flow control buys time | stretch / NAK / busy while the host supplies data, then release | I2C target and DDC (clock stretching), USB device (NAK) |
Timing for the 6-tick cases (SPI target, CAN FD): next bit pre-loaded in OSR, side-set on the edge, fast 1-flop input sync: ~4 ticks + pad, inside 6. SPI target practical limit stays ~5-7 MHz SCK.

### 12.2 Streams faster than the host link
Sustained host link with PIO+DMA bursts of 16 words: 95.5% efficiency = ~14 Mbit/s. The RP2350's USB full-speed link to the PC (12 Mbit/s raw) is the slower link, so any stream to a PC is capped near 8-10 Mbit/s whatever we do: reduction on chip is the real fix. The 27 protocols at <= 12 ticks per unit split three ways:
| Class | Protocols | Why it is fine / fix |
|---|---|---|
| We own the clock, partner tolerates pauses | SPI ctrl, JTAG, cJTAG, FPGA serial configs (3), SPI NOR, QSPI, SD (SPI, native), eMMC, APA102, 595/165, BiSS-C (one frame fits the FIFO) | Stall state pauses the bus; link limits average throughput only, never correctness |
| Fast input, little data out | PPS, PPS logger, 10 MHz monitor, PWM/counter, quadrature | Engine reduces to timestamps/counts |
| Partner-timed or no-stall continuous | 10BASE-T, RMII, DVP, TDM audio, SPI target, logic analyser, pattern generator, VGA, HUB75 | Data table buffering (frames <= 256-768 B: ARP/ping fit; HUB75 32x16 RGB111 frame = 192 B); logic analyser: triggered burst capture + edge-compressed streaming (one 32-bit word per change: 24-bit time delta + 8 pins = ~437k changes/s sustained); pattern generator / VGA: loop playback, run-length (value + duration via delay-from-register) or procedural generation; TDM audio is only ~3 Mbit/s of samples |

### 12.3 New hardware: data-table mode for SRAM (small)
- LOAD/STORE instructions address SRAM words by register.
- Own SRAM: data words share the 64-word space; each LOAD/STORE stalls fetch 1 tick.
- Borrowed SRAM (pair mode, neighbour stopped): 64 words = 256 bytes of table/buffer per idle engine, no fetch stall; host writes it through the loader with borrower-priority arbitration (double buffering).
- Cost: address/data muxes and arbitration per SRAM, est. ~3,000 um2 total. Satisfies R25 (shared buffer) without a dedicated buffer RAM.

### 12.4 Rejected
- Faster host link by clocking the host shift register from SCK (second clock domain, ~2.5x): RP2350 USB to the PC is the bottleneck anyway, and it adds CDC + custom SDC risk. Revisit only if a demo needs RP2350-local data above 14 Mbit/s.
- Wider host link: costs protocol pins (pin study).

## 13. SRAM and data-table mode: constraint check (17 Dec, verified against IHP-Open-PDK)
Facts (ihp-sg13cmos5l/libs.ref/sg13cmos5l_sram is a symlink to ihp-sg13g2/libs.ref/sg13g2_sram):
| Item | Value |
|---|---|
| Macro used | RM_IHPSG13_1P_64x16_c2 (single port, read/write), 2 per engine = 64 x 32 |
| Size | 236.8 x 64.36 um = 15,240 um2 each (8 macros = 122k) |
| Metal layers | Metal1-Metal4 only; CMOS5L stack = Metal1-4 + TopMetal1 -> compatible |
| Ports | A_CLK, A_MEN, A_WEN, A_REN, A_ADDR[5:0], A_DIN[15:0], A_DLY, A_DOUT[15:0]; no bit mask -> stores are 16- or 32-bit (one WEN per half) |
| Timing, slow corner 1.08 V 125 C | clock-to-DOUT ~5.0-5.2 ns; setup ADDR/MEN/DIN <= 0 ns, WEN/REN 0.3-0.85 ns -> ~10 ns of the 16.7 ns cycle left for decode + arbitration mux |
| Simulation | Verilog model works in Icarus with -DFUNCTIONAL (tested: write/read at 60 MHz OK; never-written words read X) |
| LVS | CMOS5L PDK ships sram_integration.lvs rule deck |
| Alternatives seen | RM_IHPSG13_2P_64x32_c2 dual-port 702.8 x 74.9 um (52,620 um2, +22k per engine vs 2 x 1P: rejected, area); RM_IHPSG13_1P_256x32_c2_bm_bist 416.6 x 118.8 um (49,490 um2, 1 KB, has bit mask): option for one shared big data buffer later |

Constraint check of data-table mode (LOAD/STORE + borrow a stopped neighbour's SRAM):
| Constraint (source) | Status |
|---|---|
| 8x4 area / ~32K cells (PS, TT) | +~3k um2 logic; logic use 65% -> ~66% |
| SRAM macros allowed, multiple (PS) | no new macros: reuses the 8 program macros |
| ExtendPowerStripes, LVS, IR drop (PS) | unchanged: already required for program SRAM |
| 60 MHz closes (PS) | 5.2 ns slow-corner access + <1 ns setup leaves ~10 ns |
| Flops/SRAM not reset; reset to known state (PS) | engines start stopped; tables loaded by the host before start; programs must not read unwritten words (X in GLS) |
| Deselection loses state (PS) | tables reloaded with the program image |
| No extra pins / single clock (PS, TT) | none added |
| TT flow, precheck, metal stack (TT) | macro uses M1-M4 within CMOS5L stack; KLayout DRC sign-off accepts macro internals (PS) |
| Floorplan (TT 8x4 ~1617 x 620 um) | 8 macros 237 x 64 um fit (e.g. 2 columns x 4 = ~474 x 258 um + halos) |
| Flexibility (judging) | generic memory, no protocol knowledge in hardware |
Still to confirm: A_DLY tie-off value (used 1 in simulation) against the TT CMOS5L SRAM example repo; macro placement + ExtendPowerStripes on a first hardening run.
