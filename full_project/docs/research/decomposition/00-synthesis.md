# Protocol decomposition: synthesis for ISA design (11 Dec 2026)

This is the conclusions document. The evidence behind every number is in the companion files:

| File | Contents |
|---|---|
| 00-synthesis.md | This document: model, families, patterns, requirements for the ISA |
| 01-vocabulary.md | The 80 primitives, 4 classification axes, 22 bricks, audit corrections |
| 02-protocol-sheets-1..4.md | One full sheet per protocol (134): axes, budget, deadline, framing, integrity, hierarchy, micro-sequence, primitives, bricks, engine/host split |
| 03-analysis-tables.md | Every computed table: frequencies, axes, conversions, bricks, association rules, families, coverage curve, timing budgets, deadlines, counter widths, fusion, rare primitives |
| 04-realisation-tiers.md | Where each primitive should live (hardware / instruction / program / system) with evidence |
| decomposition-matrix.csv | 134 x (axes, budgets, primitives, 22 brick flags) for sorting/filtering |
| decomposition.json | Machine-readable records after audit corrections |
| src/vocab.py, rec.py, data1-4.py, fixes.py, tiers.py, analyze.py, benchmark_cover.py | Source of truth and scripts; edit data*.py or fixes.py, then re-run `python3 analyze.py` (it reads the catalogue CSV, research/protocol-catalogue-full.csv; set the path at the top) |

## 1. Method

1. **Vocabulary first.** 80 wire-level primitives in 7 groups (Pin 11, Time 20, Bit 15, Integrity 5, Frame 12, Control 11, Data 5) plus 4 classification axes (timing reference, symbol code, electrical mode, interaction pattern). Every protocol is described only with these codes, so all statistics are exact counts, not impressions.
2. **One record per protocol (134).** Each record holds: roles analysed, the 4 axes, ticks per unit at the rate we would run, pin events per unit, data operations per unit, branches per unit, the tightest deadline the engine itself must meet, the longest single interval it must time, framing, integrity, hierarchy, a micro-sequence written in primitive notation, the primitive set, the engine/host split, and notes.
3. **Audit.** 28 consistency rules between axes and primitives (e.g. open-drain mode implies the open-drain primitive, multi-master implies arbitration, a response role implies a deadline). 45 corrections were applied and logged (fixes.py, 01-vocabulary.md); 3 accepted exceptions are documented.
4. **Analysis.** Frequencies; axis cross-tabs; domain conversions; 22 rule-defined bricks; association rules; Jaccard clustering into families; greedy coverage curve; software timing budget per protocol; deadline classes; counter-width coverage; fusion requirements; realisation tiers; minimal benchmark cover.
5. **Prior-art cross-check.** The decomposition was compared with how existing programmable-I/O hardware splits the same problem: NXP FlexIO, NXP LPC43xx SGPIO, XMOS xcore ports, TI PRU enhanced GPIO, RP2040 PIO (section 11).

Confidence: the structure of every decomposition (which primitives, which axes) is solid. The per-unit numbers (pin events, data ops) are engineering estimates for the rate in the catalogue. Protocol constants marked [K] in protocols/ref (EnDat CRC-5, T-format CRC, CAN FD CRC init, cJTAG activation bits, PDI key, debugWIRE commands, PSI5) do not change any decomposition here.

## 2. The fundamental model

### 2.1 Every protocol converts between three domains

A wire carries **value** (bits/symbols) using **time** (when) and **space** (which pin, which level). Every protocol is a fixed recipe of conversions between these three domains, and every receiver applies the inverse recipe.

| Conversion (TX direction) | Inverse (RX) | Protocols | Examples |
|---|---|---|---|
| value -> level in a time slot (NRZ) | sample level at a moment | 77 | UART, SPI, I2C, JTAG, CAN |
| value -> duration | measure duration, or edge-sync + delayed sample | 35 | WS2812, 1-Wire, IRIG, DShot, IR, SENT, CEC |
| value -> pin / lane | which pin changed / read lanes | 14 | Wiegand, ARINC, QSPI, HUB75, 8080, DVP |
| value -> presence/direction of a transition | detect transitions, recover clock | 13 | USB (NRZI), 10BASE-T (Manchester), S/PDIF (BMC), 1553 |
| event -> time | timestamp an edge | 7 | PPS, 10 MHz monitor, quadrature |
| value -> carrier on/off | demodulator (external) | 4 | IR remotes |
| value -> pulse presence in a bit | pulse present? | 3 | IrDA, KNX, ARINC RZ |

The implication for the ISA: it must make all three conversions cheap in both directions: data to/from pins (shift + pin mapping), data to/from time (delay from data, measure into data), and pins to/from time (wait on a pin condition, timestamp, scheduled output).

### 2.2 One universal step

Every micro-sequence in the 134 sheets is a chain of the same step:

**drive pins -> wait (time, or pin condition, or both with a timeout) -> sample pins -> update data/state -> branch**

Distribution of how many such pin moments a protocol needs per bit/unit: 1 moment: 47 protocols; 2: 68; 3: 7; 4: 12 (the I2C-type open-drain controllers). The step is the natural unit for one instruction: the ISA question is how much of the step one instruction can do in one tick.

### 2.3 The deepest classifier is the timing reference

"Who decides when a bit happens" predicts the hardware more reliably than any protocol name. Counts (a protocol can have two):

| Timing reference | Protocols | What the engine must have |
|---|---|---|
| OWN: we generate the clock/bit timing | 55 | Clock edges inside instructions (side-set), divider, sample delay |
| ASYNC: nominal rate, re-sync each character | 31 | Edge wait + half-bit delay; fractional divider for some rates |
| DUR: durations carry data | 29 | Delay chosen by data; measure/compare; long timers |
| ABS: absolute/periodic time | 17 | Global time, compare-and-fire, timestamp capture |
| FOLLOW: partner's clock | 16 | Edge waits on a synchronised input; known 2-tick latency; preloaded replies |
| RECOV: recovered from transitions | 15 | Resynchronisation (DPLL) and line coding; hardware when tight |
| STROBE: handshake-paced | 3 | Level waits and strobes |

## 3. Protocol families (the Lego sets)

Jaccard clustering of the primitive sets (average linkage, cut 0.52) gives 19 families with 2+ members and 9 singletons. Members, core primitives and distinguishing primitives are in 03 section 6. Summary:

| # | Family | Members | Distinguishing primitives | What it stresses |
|---|---|---|---|---|
| F1 | Clocked shift, own clock | 25: SPI ctrl, JTAG, SWD, MDIO 22/45, FPGA configs (3), SPI/QSPI flash, SD-SPI, cJTAG, SBW, AVR ISP, PDI, ICSP, HX711, TM1637, 595/165, BiSS, SSI, EnDat, NES, I2S, TDM | clock output | Data + clock edge in one tick; sample delay; turnaround |
| F2 | Async character | 24: UART, NMEA, ToD, SWO, RS-232/422/485, LIN, DMX, MIDI, Modbus RTU/ASCII, MS/TP, OSDP, IrDA, S.BUS, J1708, KNX, M-Bus, HART, IO-Link, Profibus, PPP, T-format | start/stop bits, async sync | Full duplex = 2 timelines; framing above the byte is program/host |
| F3 | Open-drain two-wire | 13: I2C ctrl/target, SFF-8472/8636, CMIS, SMBus, PMBus, IPMB, Fm+, Hs, I3C, DDC, SCCB | conditions, open-drain, level waits | Release-then-wait, read-back, START/STOP watch |
| F4 | Single-wire / half-duplex framed | 9: PS/2, SD native, eMMC, UPDI, debugWIRE, ISO 7816, SDI-12, K-line, ADB | turnaround, start/stop, timeouts | Direction changes and timeouts |
| F5 | Event capture and measurement | 8: PPS, 10 MHz monitor, PPS logger, module pins, PWM/counter, fan, HC-SR04, PPM | timestamps, measurement, arithmetic | 1-tick capture accuracy |
| F6 | Duration-coded time codes | 8: IRIG-A/B/G, DCF77, WWVB, MSF/JJY, SENT, OOK | classification, multi-symbol, hierarchy | Measure + classify, seconds-long intervals |
| F7 | Clock-following framed streams | 5: E1, T1, MII, RMII, HDLC | partner clock, buffer, timelines, CRC, preamble | Sliding pattern match, throughput |
| F8 | Self-clocked stuffed packet buses | 4: USB-LS device/host, CAN, CAN FD | stuffing, DPLL, terminator, fast response | Per-bit coupling of 4+ operations |
| F9 | IR remotes | 4: NEC, RC-5, RC-6, SIRC | carrier, fractional rate, gaps | Carrier as a second timeline |
| F10 | Continuous parallel generators | 3: pattern generator, HUB75, VGA | lanes, buffer, timelines | Never stall; frame buffer |
| F11 | Pulse-width streams | 3: WS2812, WS2811, DCC | no-underrun, data-dependent delay | Bit to time, no pause allowed |
| F12 | Biphase / Manchester streams | 3: PSI5, S/PDIF, AES3 | DPLL, fixed frames, parity | Few ticks per half-cell |
| F13 | Arbitrated pulse buses | 3: J1850 VPW/PWM, CEC | arbitration, read-back, special symbols | Read-back inside a pulse-coded bit |
| F14 | Strobe-paced parallel | 3: HD44780, 8080, IEEE 1284 | lanes, strobes | Control bit travelling with data word |
| F15 | Parallel capture | 2: logic analyser, DVP | lanes, pattern wait, buffer | 8 bits per tick into memory |
| F16 | 1-Wire | 2: standard, overdrive | in-bit response, reset/presence | Same program, constants differ |
| F17 | Value selects pin | 2: Wiegand, ARINC 429 | pin selection by value | Spatial code |
| F18 | Scalar pulse | 2: step/dir, servo | data-dependent delay | One value per pulse, not bits |
| F19 | Line-coded with fast reply | 2: MIL-STD-1553B, USB-PD | DPLL, preload, response | Autonomous reply in 4-195 us |
| Singletons | 3 SPI target, 8 10BASE-T, 90 APA102, 92 DHT, 97 quadrature, 101 DShot, 108 DALI, 124 Joybus, 127 PDM | see 03 section 6 | Each has a unique combination |

Reading: the two large families (F1 and F2, 49 protocols together) are "shift registers with a clock or a start bit". Nearly all ISA difficulty lives in the long tail of small families and singletons.

## 4. Lego bricks: recurring compositions

| Brick | Protocols | Share |
|---|---|---|
| K11 Delimiter detect/generate (conditions, breaks, patterns, gaps, terminators) | 83 | 62% |
| K20 Long-interval timing (> 65 535 ticks) | 72 | 54% |
| K10 Integrity accumulator (parity/CRC/checksum) | 71 | 53% |
| K01 Clocked shift, own clock | 48 | 36% |
| K05 Line turnaround (direction, transceiver enable) | 41 | 31% |
| K16 Host command transaction | 39 | 29% |
| K12 Event timestamp / measure | 35 | 26% |
| K03 Async character | 31 | 23% |
| K06 Duration-coded transmit | 26 | 19% |
| K18 Multiple timelines | 26 | 19% |
| K04 Open-drain bit with feedback | 24 | 18% |
| K14 Autonomous target response | 19 | 14% |
| K07 Duration-coded receive | 18 | 13% |
| K15 Arbitration / read-back | 18 | 13% |
| K02 Clocked shift, partner clock | 16 | 12% |
| K17 No-underrun stream | 16 | 12% |
| K08 Self-clocked line code | 15 | 11% |
| K22 Scheduled / absolute-time output | 15 | 11% |
| K13 Parallel lanes | 12 | 9% |
| K21 Modulated / multi-pin symbol drive | 12 | 9% |
| K19 Mid-stream rate/mode switch | 9 | 7% |
| K09 Stuffing / escaping | 6 | 4% |

## 5. The universal core

Primitives used by more than 60% of the 134 protocols: FIFO streaming (134), counters (129), sample (125), shift in (111), shift out (109), drive (105), fixed delay (97), bit-order control (95), wait-for-edge (86), bit-rate divider (81). Just below: long timing (72). This is the irreducible engine: **shift registers + pin drive/sample + delay + edge wait + counters + FIFOs + divider + a long timer**. Every prior-art design in section 11 has exactly these.

## 6. Bundles that always travel together (association rules)

From 125 rules with confidence >= 90% (03 section 5), the bundles that matter for instruction design:

| If a protocol uses | it also uses (100% of the time) | Design consequence |
|---|---|---|
| Duration classification (15) | measurement and edge wait | 'Wait edge, capture, subtract, compare' should be one short idiom, ideally one instruction for capture |
| Stop bits (34) / start bit (37) | start bit (34 of 34); bit order (37 of 37); async sync in only 30 of 37 | Start/stop framing is a fixed idiom used by async AND some clocked protocols (PDI, SD, eMMC, PS/2): a library macro, not hardware |
| Idle/gap detection (21) | edge wait | Idle detection = edge wait with timeout; no separate mechanism |
| Partner-clock following (16) | edge wait | Edge waits must work on any mapped input with fixed latency |
| Direction change (24) | drive and shift out | Direction must be set in the same instruction as data/clock |
| No-underrun stream (16) | drive | Stall behaviour belongs to the output path |
| Response deadline (20) | edge wait, shift in, shift out | Replies are triggered by edges and need preloaded data |
| Read-back (16) | shift in and out | Read-back is a sample of the pin we are driving, then compare |

## 7. Timing budgets: what must be fused or put in hardware

Software budget = ticks per bit / (pin events + data operations per bit), at the catalogue rate.

| Class | Meaning | Protocols |
|---|---|---|
| A | < 1 tick per operation: hardware datapath | 4: PPS timestamping, PPS logger, logic analyser, pattern generator |
| B | 1-3 ticks: fused single-tick instructions plus helpers | 16: SPI ctrl, 10BASE-T, JTAG, FPGA configs (3), SPI flash, QSPI, SD-SPI, SD native, eMMC, PWM/counter, APA102, HUB75, 595/165, VGA |
| C | 3-10 ticks: every instruction must do pin + data work | 28 |
| D | >= 10 ticks: comfortable | 86 |

Same-tick fusion is mandatory: 20 protocols have <= 4 ticks per pin event (03 section 14); 28 have <= 8. In those, a single instruction must in the same tick: change data pins, move a clock pin, possibly change a pin direction, shift the register, and count. This is exactly what PIO's side-set + delay + auto-shift achieves; the data confirms it is necessary, not stylistic.

Primitives concentrated in tight protocols (share of users that are tight): parallel lanes 100%, pin-mode switch 100%, strobe/select 89%, bit stuffing 80%, on-chip buffer 79%, direction change 67%, NRZI 67%, rate switch 67%, BMC 67%, clock recovery 64%, complementary drive 57%. Primitives never used by a tight protocol: break, XOR checksum, arithmetic checksum, shared-pin listening, rate learning, block codes, RZ, escaping, value-selects-pin, carrier. The first list needs hardware or single-instruction support; the second list can be program idioms at no cost.

## 8. Deadlines the engine must meet itself

44 protocols impose a deadline on our side (03 section 9):

| Deadline | Protocols | Nature | Consequence |
|---|---|---|---|
| <= 20 ticks | 17 | Sampling on our own or the partner's clock, CAN in-bit decisions | Synchronous datapath; fixed input latency must be accounted for in programs |
| 21-1000 ticks (0.35-17 us) | 13: I2C target 72, USB device 300 / host 720, Fm+ 30, DDC target 72, PDI 60, 1-Wire 540 / overdrive 60, Profibus slave 440, 1553 RT 240, T-format 120, NES pad 120, Joybus 180 | Replies within microseconds | Engine must answer autonomously from preloaded data; the host cannot be in the loop |
| > 1000 ticks | 14 | Turnarounds and replies of 20 us to 10 ms | Host may be in the loop if its latency is measured below the deadline (not yet measured) |

12 protocols need a preloaded response (SPI target, I2C target, USB device, DDC target, LIN slave, KNX ACK, Profibus slave, 1553 RT, T-format, USB-PD GoodCRC, NES pad, Joybus).

## 9. Counter widths

| Quantity | Coverage |
|---|---|
| Bit time per unit (divider/delay) fits in 8 bits | 84 of 134 (63%) |
| ... 12 bits | 109 (81%) |
| ... 16 bits | 129 (96%) |
| ... 26 bits | 134 (100%) |
| Longest single interval fits in 16 bits | 62 (46%) |
| ... 20 bits | 90 (67%) |
| ... 24 bits | 116 (87%) |
| ... 27 bits | 134 (100%) |

Consequence: an instruction delay field cannot carry protocol timing alone. The data supports three layers: a small per-instruction delay for placement inside a bit (a few bits); a per-engine divider of >= 16 integer bits (plus a fraction) setting the tick of the program; and a wide timer (>= 27 bits; practically 32) for timeouts, gaps, long pulses and second-scale time codes, plus a 48-bit global time base for timestamps.

## 10. Cross-protocol patterns worth building around

1. **Two-symbol pulse-width codes need no measurement.** 9 receivers decode by "wait for edge (or start the slot), delay to the decision point, sample": DHT, 1-Wire read slot, Joybus, CEC, ADB, J1850 PWM, and the Manchester codes RC-5, RC-6 and DALI (Manchester decoded as delayed sampling after a start bit). Measurement is needed only for 3+ symbols or unknown rates (15 protocols with classification: IRIG A/B/G, DCF77, WWVB, MSF/JJY, PPM, SENT, J1850 VPW, USB-PD, NEC, SIRC, OOK, S/PDIF, AES3).
2. **Bit-to-time is one mechanism.** 26 transmitters choose a duration from data: WS2812/2811, 1-Wire writes (both speeds), DShot, DCC, IRIG-A/B/G generation, IR (NEC, RC-6, SIRC), OOK, servo, step/dir, SENT, J1850 VPW/PWM, CEC, ADB, Joybus, PPM, pattern generator, PWM, fan PWM, HUB75 bit-planes. Two forms cover all: jump on the shifted bit to one of two delays (binary codes), or a delay operand taken from a register/FIFO (scalar codes).
3. **Constants are data, structure is code.** Families that differ only in constants: IRIG-A/B/G and WWVB (same 3-width code, 10x-1000x apart), 1-Wire standard/overdrive, WS2811/2812, MDIO Clause 22/45, SMBus/PMBus, Xilinx/Intel serial configuration (bit order only), I2C 100k/400k/1M. Timing constants, thresholds and bit order should live in registers/config so one program serves the family.
4. **Clock until a pattern appears.** BiSS-C, EnDat, SD (response and data start bits), SD-SPI (token wait), cJTAG escapes: the controller must keep emitting clock edges while waiting for an input condition. A wait instruction that stalls the clock cannot do this; the idiom is a 1-2 instruction loop that toggles the clock via side-set and branches on the pin.
5. **Read-back on wired lines.** 16 protocols compare the level they drive with the level they read in the same bit: I2C stretching and arbitration, SMBus/PMBus/IPMB, Fm+, I3C, CAN, CAN FD, LIN, J1708, K-line, KNX, J1850 x2, DALI-2, CEC. The input path must show the real pad while we drive it (confirm uio_in read-back in gate-level simulation).
6. **One wire, two timelines.** 6 protocols drive a line while an independent receiver watches the same line: IPMB (controller + target), LIN, J1708, K-line, J1850 VPW/PWM. The crossbar must allow several engines to read one pin.
7. **Two or more independent output streams per clock.** JTAG (TMS + TDI), HD44780 and 8080 (control bit + data word), SD (CMD + DAT lanes), HUB75 (6 colour lanes + address + latch + OE), cJTAG OScan1 (3 slots, direction every third clock). Output must support multi-bit writes to arbitrary pin groups, and side-set must reach clock, strobe and direction pins at once.
8. **Bounded stall.** 16 protocols cannot pause arbitrarily: WS2812/2811 (pause = premature latch), SBW (clock low > 15 us exits), HX711 (clock high > 50 us powers down), PDI, DCC (track needs a valid waveform), DMX (refresh), HUB75/VGA (refresh), I2S/TDM/PDM/S-PDIF/AES3 (continuous audio), USB host keep-alive, 10BASE-T link pulses. The stall state (which pin levels hold while waiting for FIFO data) must be programmable per engine.
9. **Rate learned or switched at run time.** Learning: UPDI, debugWIRE, LIN, K-line, SENT, OOK (6). Switching: I2C Hs, I3C, SD-SPI, SD native, eMMC, ISO 7816 (PPS), K-line, IO-Link, CAN FD (9). The program must be able to write its own divider from a measured value or a constant.
10. **Sliding pattern match on the raw stream.** Delimiter patterns appear in 52 protocols. The fast receivers that must FIND a pattern inside an incoming bitstream (about 15): USB SYNC (device, host), Ethernet SFD (10BASE-T, MII, RMII), CAN/CAN FD SOF, E1 FAS, T1 F-bits, HDLC flags, S/PDIF and AES3 preambles, SD start bits (SPI token, native), BiSS-C and EnDat start bits. A compare between the input shift register and a pattern register, checked every bit, removes this from the program. FlexIO and SGPIO both provide exactly this (match modes, 32-bit pattern match).
11. **Wait on a relation between pins.** 15 protocols: I2C-family START/STOP watch while shifting, USB SE0, SPI target clock-with-CS-abort, any-of-N edge (module pins, Wiegand, ARINC, quadrature), logic-analyser triggers, DVP HREF gating. A small condition unit (pin pair relations, value/mask match, any-change) covers all of them.
12. **Scalar-per-pulse protocols.** Servo, step/dir, PPM, fan tach, HC-SR04 carry one number per pulse, not a bitstream. They need delay-from-register and capture-to-register, not shifting.

## 11. Prior art: the same decomposition, three ways of sequencing it

| Prior art | Its building blocks (from vendor documentation) | Maps to our primitives | How it sequences |
|---|---|---|---|
| NXP FlexIO | 32-bit shifters with transmit, receive, match-store and match-continuous modes; timers (baud/bit, PWM, 16-bit counter) controlling load/shift/store; triggers; start/stop bit generation; 1-32-bit parallel shift widths; UART TX = 1 timer + 1 shifter + 1 pin | B.SHO/B.SHI, F.STB/F.STP, F.PRE (match), T.RATE, T.WPAT (triggers), P.PAR | Configuration (wiring blocks), CPU for anything sequential |
| NXP LPC43xx SGPIO | 16 slices: 32-bit shift register, 12-bit down counter for shift clock, 8-bit bit counter, clock from pin/counter/slice, concatenation, 32-bit pattern match, qualifier gating, output enable from another slice | B.SHO/B.SHI, T.RATE, B.CNT, T.FOLW, F.PRE, T.WPAT, P.DIR | Configuration; I2C done by shifting 1s where reading |
| XMOS xcore ports | Serialisation, buffering, port counter timestamps, timed output, conditional input (pins equal / not equal), clock blocks from external pin or divided reference, strobed ports | B.SHO/B.SHI, T.TS, T.SCHED, T.WPAT/T.WLV, P.CLKO/T.FOLW, F.CS | Threads executing instructions on a fast core |
| TI PRU | Single-cycle access to pins via R30/R31; enhanced GPIO modes: direct, 16-bit parallel capture on clock edge, 28-bit shift in/out with divided shift clock | P.DRV/P.SMP (1 cycle), P.PAR, B.SHO/B.SHI, T.RATE | Deterministic RISC core, cycle counting |
| RP2040 PIO | 9 instructions (JMP, WAIT, IN, OUT, PUSH, PULL, MOV, IRQ, SET); side-set and delay on every instruction; autopush/autopull; wait on pin/IRQ; jump on pin/X/Y/OSR empty | P.DRV/P.CLKO + T.DLY fused, B.SHO/B.SHI + B.CNT + D.FIFO, T.WLV, C.BR, C.MENG (IRQ) | Tiny state machines, single-cycle instructions |

What the comparison shows: every design converges on the same five hardware ideas (shifter, divider/timer, condition/trigger, pin mapping, buffer), which is our universal core (section 5). They differ in sequencing. Our data says sequencing must be programmable: 41 protocols branch on received data, 39 build transactions from host commands, 32 run multi-step sequences, 26 need several timelines. Pure configuration (FlexIO/SGPIO style) would push these onto a CPU we do not have on chip. The evidence supports a **program-sequenced engine whose instructions fuse pin, time and shift actions (PIO-like), extended with configurable datapath helpers (FlexIO/SGPIO-like: match, CRC, line coding, capture)**.

## 12. Requirements for ISA v1, with traceability

Must = needed by a problem-statement protocol or by >= 15% of the catalogue. Should = needed by >= 5% or by a whole family. Could = needed by a few.

| # | Requirement | Level | Evidence |
|---|---|---|---|
| R1 | Every instruction can set a group of pins (data, clock, strobe, enable) in the same tick as its main action | Must | 20 protocols <= 4 ticks per pin event; 48 own a clock |
| R2 | Every instruction can also set pin directions in that tick (side-set of direction) | Must | 24 direction-change protocols; SWD, MDIO, QSPI, cJTAG every 3rd clock |
| R3 | Per-instruction delay for placement inside a bit | Must | 97 use fixed delays |
| R4 | Shift registers in and out with automatic refill/flush, programmable width per step (1-8+ lanes) and direction, plus bit-reverse | Must | 109/111 shift; 12 parallel-lane protocols; mixed-order fields (ARINC) |
| R5 | Loop/bit counters with jump-on-decrement | Must | 129 |
| R6 | Wait for pin level and for pin edge on any mapped input, with optional timeout and error target | Must | 86 edge waits, 30 level waits, 42 timeouts, 21 idle detections |
| R7 | Condition unit: relation between two pins (fall/rise of A while B high/low), value/mask match, any-of-N change; usable by waits and jumps | Must | 15 protocols incl. I2C target (required), USB SE0, SPI target CS abort |
| R8 | Conditional jumps on pin, counters, shifted bit, register compare, FIFO state | Must | 41 branch on data, 22 address filters |
| R9 | Computed jump from a command word (dispatcher) | Must | 39 host-command protocols |
| R10 | Open-drain pin mode and pad read-back while driving | Must | 24 open-drain, 16 read-back |
| R11 | Per-engine clock divider with fraction, writable by the program | Must | 81 divider users, 15 fractional, 6 learn, 9 switch |
| R12 | Wide timer/counter (>= 27 bits, practically 32) for timeouts, long pulses and gaps | Must | 72 protocols beyond 16 bits; longest 1.2e8 ticks |
| R13 | Timestamp capture of a global counter (>= 48 bits) on an input edge with 1-tick accuracy and fixed latency | Must (HFT value) | 22 users; PPS, IRIG, 10 MHz, PPS logger are HFT-relevant 3 |
| R14 | Delay chosen by data: jump on shifted bit + two delays, and delay operand from register/FIFO | Must | 26 duration-coded transmitters |
| R15 | Arithmetic on registers/timestamps: add, subtract, compare, xor | Should | 20 arithmetic, 15 classifications, 11 sums, 6 xor |
| R16 | Programmable CRC/parity unit in the shift path (width 1-32, poly, init, reflect, xorout, residue compare) | Must | 33 CRC + 33 parity; 15 CRC users are tight |
| R17 | Line-coder modes in the pin path: NRZI, Manchester, biphase-mark, bit stuffing/destuffing, with clock recovery | Should (Must for USB/10BASE-T stretch goals) | 15 self-clocked; 7 tight need it in hardware |
| R18 | Sliding pattern match of the input shift register against a pattern register every bit | Should | ~15 fast receivers that search for SYNC/SFD/FAS/flags/preambles/start bits in a stream |
| R19 | Configurable stall state per engine (pin levels held while waiting for FIFO data) and continuous-stream support | Must | 16 no-underrun protocols incl. WS2812 (needed for demos) |
| R20 | Several engines with inter-engine flags (set/wait/clear) | Must | 26 need >= 2 timelines; UART full duplex; carrier + data; clock + data |
| R21 | Crossbar: any engine reads any pin; several engines may read one pin; per-pin inversion and glitch filter | Must | 6 shared-pin protocols; 6 inverted; 7 filtered |
| R22 | Pin mode (open-drain/push-pull) writable mid-frame | Could | 3 (I3C, Hs-mode, eMMC) |
| R23 | Autonomous response path: FIFO/buffer preloaded by host; engine sends on trigger | Must | 13 deadlines of 0.35-17 us; I2C target and SPI target are required/suggested |
| R24 | Interrupt/status to host per engine | Must | 25 |
| R25 | Shared on-chip buffer for frames/tables larger than FIFOs | Could (area) | 19 (Ethernet frames, DMX universe, HUB75/VGA, LA capture, EDID table) |
| R26 | Timing constants, thresholds and bit order in registers, not in instruction encodings | Must | Section 10 item 3 (7 families differ only in constants) |
| R27 | Program idioms (not hardware): async framing, breaks, gaps, terminators, length fields, checksums, address compare, arbitration logic, special symbols, value-selects-pin, escaping, carrier via second engine | Program library | 21 primitives tiered P (04) |

## 13. Benchmark set for the ISA (chosen by coverage, not taste)

A greedy set cover finds **13 protocols whose primitives together cover all 80**: USB-LS host (7), LIN (67), DVP camera (134), NEC IR (116), I3C (37), DShot600 (101), ARINC 429 (109), PS/2 (11), MIL-STD-1553B (110), DCF77 (19), S/PDIF (128), CAN (12), PPP (85).

Adding one representative for each family not covered (SD-SPI 47, PWM/counter 60, E1 24, HUB75 91, DCC 102, J1850 VPW 105, HD44780 130, 1-Wire 62, step/dir 98) and the protocols the brief names (UART 1, SPI controller 2, SPI target 3, I2C controller 4, I2C target 5, USB-LS device 6, 10BASE-T 8, JTAG 9, SWD 10) gives a 31-protocol benchmark that exercises every primitive and every family.

Suggested order: tier 1 before ISA freeze (16 Dec): 1, 2, 3, 4, 5, 9, 10, 11, 12, 62, 88 (WS2812), 13 (PPS), 116, 47, 37, 110. Tier 2 before RTL freeze: the remaining 15.

## 14. Open questions this analysis cannot settle

1. Host-link latency (RP2350 round trip): decides whether 14 deadline protocols in the 20 us-10 ms range need autonomy too.
2. Whether one engine can serve full-duplex UART with two contexts more cheaply than two engines.
3. Pad read-back while driving (uio_in during uio_oe = 1) on the IHP Tiny Tapeout I/O: needed for 16 protocols.
4. Area of line coder + pattern match + capture vs adding an engine: decide with synthesis numbers.

## Sources

- NXP FlexIO: AN12174, AN5133, AN12780, AN12759, AN14319 (nxp.com application notes); FTF-ACC-F1179 Introduction to FlexIO.
- NXP SGPIO: AN11275 SGPIO on the LPC4300; AN11210 Using SGPIO to emulate an SPI master interface.
- XMOS: Introduction to XS1 ports (XM004136A); AN03000-AN03003 XCORE input/output, clocked I/O, buffering, serialisation and strobing.
- TI PRU: SPRADE1 (Serial and parallel port implementation with PRU); SPRUIM2H AM64x TRM PRU_ICSSG GPIO modes; PRU-ICSS overview FAQ (software-dl.ti.com).
- RP2040 PIO: MicroPython rp2 PIO tutorial and documentation; RP2040 datasheet section 3.4.
- Protocol facts: project files protocols/00-09 and protocols/ref/* (with their own source lists).
