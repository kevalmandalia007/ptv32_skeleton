# ISA design inputs: everything the ISA must satisfy (18 Dec 2026)

Purpose: one place that pulls together (1) the problem statement, (2) Tiny Tapeout / IHP / board facts, (3) the frozen architecture v1, and (4) the 134-protocol decomposition, as constraints on the ISA. Section 8 checks feasibility and lists the tensions found. Nothing here decides an encoding; it is the input to ISA design steps.

Sources: specs/competition-spec.md (IDs like OB-02), Jane Street blog post (re-read 18 Dec; no new rules since 10 Dec, two additions noted in section 1), design/high-level-architecture.md (frozen v1), design/pin-architecture.md, design/area-and-pin-budget.md, design/live-control-and-reprogramming.md, protocols/ref/pin-fit.md, research/decomposition/00-05, prototypes/uart_demo/iss.py.
Tags: [PS] problem statement, [TT] Tiny Tapeout/IHP/board fact, [A] frozen architecture, [R] decomposition evidence, [D] derived by us (check before relying on it).

---

## 1. Problem statement -> what it forces on the ISA

| ID | Constraint [PS] | Consequence for the ISA |
|---|---|---|
| OB-01 | Chip = reprogrammable engine for reading pins, writing pins, counting cycles, precise timing | These four are the core instruction actions; everything else is support |
| OB-02, JU-02, PR-10 | Flexibility is the main criterion: protocols it was not designed for, after fabrication | Protocol behaviour lives in programs; constants in registers (R26); no instruction may encode a protocol |
| OB-03 | No fixed per-protocol blocks | Helpers (CRC, line coder, matcher) must be generic and parameterised; the write-up must show they are generic (e.g. "bit stuffing after N equal bits", not "USB mode") |
| Blog (re-read 18 Dec) | For USB/Ethernet, more on-chip protocol work (line coding, CRC, clock recovery) is better | Confirms the pooled CRC + line coder; the ISA must feed them from the shift path at 1 bit per tick |
| OB-04 | Need not be a CPU; multiple engines fine | PIO-style multi-engine is in scope |
| OB-07 | Suggested start: UART TX on a pin, then make it programmable | Already done in the v0 ISS (section 7) |
| PR-04 | No speed requirement | We pick target rates per protocol; the benchmark tiers fix them |
| PR-05 | Standard UART baud rates | Fractional divider (115200 = 520.83 ticks; 16.8 gives about 0.0002% error) [D] |
| PR-06 | SPI modes 0-3 | CPOL/CPHA through side-set idle level and sample placement in the program, not mode hardware |
| PR-07 | I2C 100 / 400 kHz | 600 / 150 ticks per bit; open-drain + read-back + START/STOP watch (condition unit) |
| PR-08, PR-09 | Concurrency and controller + target roles are a plus | 4 engines; target roles need autonomous replies (R23) and fast edge reaction |
| CK-02 | 60 MHz confirmed | 1 tick = 16.67 ns; with divider = 1, one instruction per tick |
| EL-04, EL-05, blog | Pads + mux about 10 ns round trip, about 66 MHz max toggle, a few ns output jitter (estimates, no silicon yet) | At most one change per pin per tick; I/O latencies are documented constants in the ISA timing model |
| RS-01..04 | Flops not reset at power-up; state lost on deselect; program reloaded | All architectural state reset by rst_n; SRAM is not reset (reads X until written); engines start STOPPED |
| AR-05 | About 32K cells in 8x4 | Every bit of per-engine state costs area x4 (section 8.4) |
| AR-09, AR-10 | SRAM macros allowed; ExtendPowerStripes; LVS / IR-drop checks | 64x16 single-port macros, 2 per engine, no bit mask (16- or 32-bit stores only) |
| FL-04, FL-05 | TT flow only, precheck must pass | Single clock, no clock tricks; ISA timing must close at 60 MHz in the standard flow |
| DL-07, DL-08, DL-09 | ISA document, assembler, an example program for every supported protocol | Regular, documentable encoding; the Python ISS is the contract; the assembler is a deliverable |
| VE-02 | Gate-level simulation strongly recommended | Every encoding has defined behaviour (reserved fields, illegal opcodes) so GLS shows no X from undefined cases |
| JU-04 | Unique capabilities count | Timestamps, live command API, self-test logic analyser: the ISA must reach the time base and capture paths |
| JU-06, JU-07 | Write-up weighted heavily; strong architecture can beat breadth | Every ISA field cites a requirement R1-R27 and a benchmark number |

Problem-statement items with no ISA effect: team rules, sign-up, prize, licence, info.yaml fields.

## 2. Physical constraints (Tiny Tapeout / IHP / board) -> ISA

| Fact [TT] | Value | Consequence for the ISA |
|---|---|---|
| Clocks | one clk pin; multi-clock not confirmed | Everything in one 60 MHz domain; engine rate only through the divider |
| Program SRAM | RM_IHPSG13_1P_64x16_c2, synchronous, single port; clock-to-DOUT about 5.2 ns at slow corner; setup <= 0.85 ns | Next-PC must be ready before the clock edge; about 10 ns of the 16.67 ns cycle remain for decode + condition + next-PC mux + arbitration (section 8.2) |
| SRAM reset | not reset; unwritten words read X in simulation | Programs must never fetch or LOAD unwritten words; the assembler pads images |
| SRAM write | no bit mask | STORE is 16 or 32 bits |
| Pins | 20 protocol pins (22 in UART-host mode) in a 32-entry pin space P0-P31 | Pin fields address a 32-entry space; P24-P31 read 0 |
| uio | per-pin oe; open-drain by oe = !value, out = 0; uio_in reads the real pad while driving | Direction is a runtime pin property the ISA must set (R2); read-back is a normal sample |
| Input path | 2-flop sync (1-flop fast mode) + optional filter 0/2/4/16 ticks | Sample latency of 2 ticks (1 fast) plus the filter length when on; fixed per pin config, documented, compensated by the assembler |
| Output path | output flop right before the pad | 1 tick from instruction to pin, the same for every pin |
| Board clock | 60 MHz from RP2350, +92 ppm measured | Fine for UART/I2C/SPI; 10BASE-T needs an external oscillator |

## 3. Frozen architecture v1: what the ISA programs [A]

| Resource (per engine unless noted) | Size | Notes |
|---|---|---|
| Program memory | 64 x 32 own; 128 when using a stopped neighbour's SRAM (pair mode) | PC and jump targets: 7 bits |
| Instruction word | 32 bits | Fixed |
| Rate | one instruction per (divided) tick, unless delayed or waiting | |
| Side-set | up to 5 pins AND their directions in the same tick (width 4 vs 5 open) | R1, R2 |
| Delay | 3-5 bits per instruction | R3 |
| Shift registers | OSR and ISR 32-bit, autopull/autopush, 1-8+ lanes per step, direction, bit reverse | R4 |
| General registers | X, Y, Z, W, 32-bit | R5, R15 |
| Divider | 16.8 fixed point, writable by the program | R11 |
| Timer | 32-bit, with timeout for WAIT | R6, R12 |
| Condition unit | pin level/edge, pin-pair relation, value/mask match, any-change, FIFO/timer/flag states | R7, R8 |
| FIFOs | TX 4 x 32, RX 4 x 32 | R9, R23 |
| Stall state | programmable pin levels held while waiting on a FIFO | R19 |
| Pin bases | separate IN, OUT, SET, SIDESET, JMP-pin bases | Hard rule below |
| Data-table mode | LOAD/STORE by register; own SRAM stalls fetch 1 tick; borrowed SRAM no stall | R25, section 12.3 of the architecture |
| Shared: inter-engine flags | 8, set/clear/wait from any engine | R20 |
| Shared: time base | 48-bit counter, 4 capture, 2 compare | R13 |
| Shared: helper pool | CRC/parity x2, line coder x1, pattern matcher x2, attached by config | R16, R17, R18 |
| Host | stop/load/start/step per engine; PC and registers readable; TX/RX FIFOs; per-engine IRQ | R9, R24 |

**HARD REQUIREMENT (confirmed 17 Dec):** every pin window (OUT, IN, SET, side-set, JMP-pin base + count) must reach up to 16 pins anywhere in the 32-entry pin space, and windows of different engines may interleave. Evidence: HUB75 has 13-14 outputs; MII, IEEE 1284 and DVP have 14 pins on one engine (pin-fit.md). Use case: two pin-heavy protocols on two engines while the other two idle and lend their SRAM.

## 4. The decomposition of 134 protocols: what matters for the ISA [R]

### 4.1 Model
- Every protocol converts between three domains: **value, time, space (pin/level)**. Counts: value->level 77, value->duration 35, value->pin/lane 14, value->transition 13, event->time 7, carrier 4, pulse presence 3. The ISA must make data<->pins, data<->time and pins<->time cheap in both directions.
- One universal step: **drive pins -> wait (time, pin condition, or both with timeout) -> sample -> update data/state -> branch**. Pin moments per unit: 1 (47 protocols), 2 (68), 3 (7), 4 (12, the I2C-type controllers). The question for the ISA is how much of this step one instruction does in one tick.
- The deepest classifier is the **timing reference**: OWN 55, ASYNC 31, DUR 29, ABS 17, FOLLOW 16, RECOV 15, STROBE 3.

### 4.2 Families (19 with 2+ members, plus singletons)
F1 clocked shift with own clock (25) and F2 async character (24) cover 49 protocols. The rest is a long tail: open-drain two-wire (13), single-wire half duplex (9), event capture (8), duration time codes (8), clock-following streams (5), stuffed packet buses USB/CAN (4), IR (4), parallel generators (3), pulse-width streams WS2812/DCC (3), Manchester streams (3), arbitrated pulse buses (3), strobe-paced parallel (3), parallel capture (2), 1-Wire (2), value-selects-pin (2), scalar pulse (2), line-coded fast reply 1553/USB-PD (2), plus 9 singletons (SPI target, 10BASE-T, APA102, DHT, quadrature, DShot, DALI, Joybus, PDM). Nearly all ISA difficulty lives in the long tail.

### 4.3 Universal core (used by > 60%)
FIFO streaming 134, counters 129, sample 125, shift in 111, shift out 109, drive 105, fixed delay 97, bit-order control 95, wait-for-edge 86, divider 81; long timing 72 just below. **Shift registers + pin drive/sample + delay + edge wait + counters + FIFOs + divider + long timer** is the irreducible engine; every prior-art design (FlexIO, SGPIO, XMOS, PRU, PIO) has it.

### 4.4 Bundles that always travel together (100% association)
| If a protocol uses | it also uses | Consequence |
|---|---|---|
| duration classification | measurement + edge wait | "wait edge, capture, subtract, compare" must be a short idiom |
| start/stop bits | each other + bit order | library macro, not hardware |
| idle/gap detection | edge wait | idle = edge wait with timeout |
| partner-clock following | edge wait | edge waits on any mapped input, fixed latency |
| direction change | drive + shift out | direction set in the same instruction as data/clock |
| no-underrun stream | drive | stall behaviour belongs to the output path |
| response deadline | edge wait + shift in/out | edge-triggered replies from preloaded data |
| read-back | shift in + out | sample the driven pin and compare |

### 4.5 Timing budgets and same-tick fusion
Software budget = ticks per bit / (pin events + data ops per bit).
| Class | Budget | Count | Members |
|---|---|---|---|
| A | < 1 tick per op | 4 | PPS timestamping, PPS logger, logic analyser, pattern generator: hardware datapath |
| B | 1-3 | 16 | SPI ctrl, 10BASE-T, JTAG, 3 FPGA configs, SPI flash, QSPI, SD-SPI, SD native, eMMC, PWM/counter, APA102, HUB75, 595/165, VGA |
| C | 3-10 | 28 | every instruction must do pin + data work |
| D | >= 10 | 86 | comfortable |
20 protocols have <= 4 ticks per pin event, 28 have <= 8. In those, **one instruction must in the same tick change data pins, move a clock pin, possibly change a direction, shift and count** (PIO side-set + delay + autoshift; the data says this is necessary, not stylistic).
Concentrated in tight protocols (need hardware or single-instruction support): parallel lanes, pin-mode switch, strobe/select, bit stuffing, on-chip buffer, direction change, NRZI, rate switch, BMC, clock recovery, complementary drive. Never used by a tight protocol (program idioms at no cost): break, XOR/sum checksums, shared-pin listening, rate learning, block codes, RZ, escaping, value-selects-pin, carrier.

### 4.6 Deadlines the engine must meet alone
44 protocols. <= 20 ticks: 17 (own-clock sampling, partner-clock edges, CAN in-bit). 21-1000 ticks: 13 (I2C target 72, DDC 72, Fm+ 30, PDI 60, 1-Wire 540 / overdrive 60, T-format 120, NES 120, Joybus 180, 1553 RT 240, USB device 300 / host 720, Profibus 440). > 1000 ticks: 14 (host may be in the loop once its latency is measured). 12 need a preloaded reply. Tightest replies: SPI target 6 ticks, CAN FD 6, CAN 12.

### 4.7 Counter widths (three timing layers)
| Quantity | 8 bit | 12 bit | 16 bit | 20 bit | 24 bit | full |
|---|---|---|---|---|---|---|
| Bit time per unit fits | 63% | 81% | 96% | 98% | 98% | 26 bits = 100% |
| Longest single interval fits | 0% | 28% | 46% | 67% | 87% | 27 bits = 100% |
=> a small per-instruction delay (placement inside a bit), a divider >= 16 integer bits + fraction (the program's tick), a timer >= 27 bits (practically 32), and the 48-bit global time base for timestamps.

### 4.8 The 12 cross-protocol patterns (condensed)
1. Two-symbol pulse-width codes decode by "edge, delay, sample" (9 receivers); measurement only for 3+ symbols (15).
2. Bit-to-time: 26 transmitters. Two forms cover all: jump on shifted bit to one of two delays; delay operand from register/FIFO.
3. Constants are data, structure is code (IRIG A/B/G, 1-Wire speeds, WS2811/2812, MDIO 22/45, I2C speeds).
4. Clock until a pattern appears (BiSS-C, EnDat, SD, SD-SPI, cJTAG): 1-2 instruction loop toggling the clock and branching on a pin; a WAIT that freezes the clock cannot do it.
5. Read-back on wired lines: 16 protocols.
6. One wire, two timelines: 6 protocols; several engines read one pin.
7. Two or more output streams per clock (JTAG TMS+TDI, HD44780/8080 control+data, SD CMD+DAT, HUB75, cJTAG): multi-bit writes to arbitrary pin groups; side-set reaches clock, strobe and direction at once.
8. Bounded stall: 16 protocols; programmable stall state.
9. Rate learned (6) or switched (9) at run time: program writes its own divider.
10. Sliding pattern match on the raw stream: about 15 fast receivers (USB SYNC, SFD, SOF, FAS, flags, preambles, start bits).
11. Wait on a relation between pins: 15 (START/STOP, SE0, CS abort, any-of-N, LA triggers, HREF gating).
12. Scalar-per-pulse (servo, step/dir, PPM, tach, HC-SR04): delay-from-register and capture-to-register, no shifting.

### 4.9 Where each primitive should live (04-realisation-tiers.md)
- **I = instruction-level (31):** drive, direction, sample, complementary drive, clock out, transceiver enable, fixed delay, wait level, wait edge, timeout, measure, idle detect, follow clock, data-dependent duration, classification, rate learning, rate switch, shift out, shift in, count, read-back, bus condition, strobe/select, gap, branch on data, address filter, handshake, host command (computed jump), notify host, lookup table, arithmetic.
- **H = hardware configured by registers (23):** open-drain, parallel lanes, inversion, pin-mode switch, shared pin, divider, fractional rate, pin pattern (condition unit), timestamp, scheduled event, long timer, clock recovery (tight), glitch filter, bounded stall, bit order, NRZI / Manchester / BMC / stuffing (tight), parity, CRC, preamble match (tight), FIFOs.
- **P = program idioms (21):** async framing, RZ, block codes, escaping, carrier (second engine), special symbols, value-selects-pin, sum/xor/complement checks, start/stop, break, reset pulses, length, terminator, fixed length, multi-level framing, turnaround ordering, in-bit response, arbitration logic.
- **S = system (5):** response deadline, scripted sequences (host), multiple timelines (engine count + flags), on-chip buffer, preloaded response.

### 4.10 Prior art lesson
All designs share shifter, divider/timer, condition/trigger, pin mapping, buffer. They differ in sequencing. 41 protocols branch on data, 39 build transactions from host commands, 32 run multi-step sequences, 26 need several timelines: pure configuration (FlexIO/SGPIO) would need a CPU we do not have. => **program-sequenced engine with fused pin/time/shift instructions (PIO-like) + configurable datapath helpers (FlexIO/SGPIO-like).**

### 4.11 Validation of the decomposition
10/10 held-out protocols fully expressible (Microwire, TPI, RC-MM, LANC, SWIM, HDQ, UNI/O, MDB, SLIP, MAX7219). Out of scope by design: multi-level (100BASE-TX MLT-3), analog/FSK. USB full speed fails the time budget (5 ticks/bit, about 5 ops/bit).

## 5. Requirements R1-R27 [R]

| # | Requirement | Level | Evidence |
|---|---|---|---|
| R1 | Every instruction can set a pin group in the same tick as its main action | Must | 20 protocols <= 4 ticks per pin event; 48 own a clock |
| R2 | ...and set pin directions in that tick | Must | 24 direction-change protocols (SWD, MDIO, QSPI, cJTAG) |
| R3 | Per-instruction delay | Must | 97 |
| R4 | Shift in/out with auto refill/flush, 1-8+ lanes, direction, bit reverse | Must | 109/111; 12 parallel; ARINC mixed order |
| R5 | Loop counters with jump-on-decrement | Must | 129 |
| R6 | Wait for level/edge on any mapped input, optional timeout + error target | Must | 86 edge, 30 level, 42 timeouts, 21 idle |
| R7 | Condition unit: pin-pair relations, value/mask match, any-of-N change; for waits and jumps | Must | 15 incl. I2C target |
| R8 | Conditional jumps on pin, counters, shifted bit, register compare, FIFO state | Must | 41 branch on data, 22 address filters |
| R9 | Computed jump from a command word (dispatcher) | Must | 39 |
| R10 | Open-drain mode + read-back while driving | Must | 24 / 16 |
| R11 | Divider with fraction, writable by the program | Must | 81 / 15 / 6 learn / 9 switch |
| R12 | Timer >= 27 bits (32) | Must | 72 beyond 16 bits; longest 1.2e8 ticks |
| R13 | Timestamp capture of the >= 48-bit counter, 1 tick, fixed latency | Must | 22; PPS, IRIG, 10 MHz |
| R14 | Delay chosen by data: jump on shifted bit + two delays; delay operand from register/FIFO | Must | 26 |
| R15 | Add, subtract, compare, xor on registers/timestamps | Should | 20 / 15 / 11 / 6 |
| R16 | Programmable CRC/parity in the shift path | Must | 33 + 33; 15 tight |
| R17 | Line coder: NRZI, Manchester, BMC, stuffing/destuffing, clock recovery | Should (Must for USB/10BASE-T) | 15; 7 tight |
| R18 | Sliding pattern match of ISR every bit | Should | about 15 |
| R19 | Configurable stall state + continuous streams | Must | 16 incl. WS2812 |
| R20 | Several engines + inter-engine flags | Must | 26 |
| R21 | Any engine reads any pin; several readers; inversion, filter | Must | 6 / 6 / 7 |
| R22 | Pin mode writable mid-frame | Could | 3 |
| R23 | Autonomous response from preloaded FIFO/buffer | Must | 13 deadlines of 0.35-17 us |
| R24 | IRQ/status to host per engine | Must | 25 |
| R25 | Shared buffer larger than FIFOs | Could (now data-table mode) | 19 |
| R26 | Timing constants, thresholds, bit order in registers, not in encodings | Must | 7 families differ only in constants |
| R27 | Program library, not hardware: async framing, breaks, gaps, terminators, length, checksums, address compare, arbitration, special symbols, value-selects-pin, escaping, carrier | Library | 21 P-tier primitives |
Added by architecture work: live-control needs `out pc` (computed jump), non-blocking FIFO test, IRQ to host, WAIT with timeout, bit reverse on MOV, host halt/step/PC readback (live-control doc); LOAD/STORE for data tables.

## 6. Benchmarks
- Set cover: 13 protocols cover all 80 primitives: USB-LS host, LIN, DVP, NEC IR, I3C, DShot600, ARINC 429, PS/2, 1553B, DCF77, S/PDIF, CAN, PPP. Plus family representatives and named protocols -> 31.
- **Tier 1 (must run in the ISS before ISA freeze):** UART 1, SPI ctrl 2, SPI target 3, I2C ctrl 4, I2C target 5, JTAG 9, SWD 10, PS/2 11, CAN 12, PPS 13, 1-Wire 62, WS2812 88, NEC IR 116, SD-SPI 47, I3C 37, 1553 110.
- Gate (schedule): all 16 run in the ISS and the 16-pin window rule holds -> freeze the ISA (target 23 Dec).
- Day-1 test: full-duplex UART on one engine (polling loop, 3-8x oversampling). If it works, 88.4% of 4-protocol combinations fit (75.3% if not).

## 7. Earlier ISA drafts (superseded, kept for reference)
- **v0 (ISS, prototypes/uart_demo):** 16-bit word [15:13] op | [12:8] side-set+delay | [7:0] operand; 8 ops JMP, WAIT, IN, OUT, PUSH/PULL, MOV, IRQ, SET; UART TX/RX loopback passes in the ISS and RTL. PIO-like.
- **32-bit strawman (HANDOFF section 4):** [31:27] opcode | [26:24] side-set (enable + 2 pins) | [23:16] delay | [15:0] operand. Conflicts with the frozen architecture: 2 side-set pins vs 4-5 + directions; 8-bit delay vs 3-5 bits.

## 8. Feasibility check [D] (derived; to confirm in the ISS and synthesis)

### 8.1 Bit budget of the 32-bit word
Fixed: opcode 4 bits (<= 16 ops; architecture says 10-12), delay D = 3-5 bits. Side-set options for 5 pins (R1 + R2):
| Side-set scheme | Bits | R2 (value + direction in one tick) | Operand left (D = 4) |
|---|---|---|---|
| a. PIO-style: 5 values + enable; a config bit makes all side-set bits drive directions instead | 6 | Fails when clock value and data direction must change together (SWD, MDIO turnaround) | 18 |
| b. Explicit value + direction per pin + enable | 11 | Yes | 13 |
| c. Role-mapped: 5 bits + enable; per-engine config gives each bit (pin offset, value or direction) | 6 | Yes, within the configured roles; costs about 25 config flops per engine | 18 |
Estimated operand needs: JMP = condition (about 6) + target (7) = 13. WAIT with timeout and error target = kind (3) + pin index (5) + polarity (1) + timeout enable (1) + target (7) = about 17. OUT/IN = source/dest (3) + count (5) + reverse (1) = about 9. ALU/MOV = dst (3) + src (3) + op (3-4) = about 10. **Finding: scheme b leaves 13 bits, so JMP just fits and a WAIT with an in-word error target does not; schemes a/c leave 18.** With b, the timeout target would need another home (per-engine timeout vector, or skip semantics).

### 8.2 Next-PC critical path (synchronous SRAM)
About 10 ns per cycle for decode from DOUT + condition select + next-PC mux + pair-mode/LOAD arbitration into the SRAM address. Rule that follows: **branch and WAIT conditions use registered state or synchronised pins only** (pins, flags, X/Y == 0 before decrement, OSR/ISR counts, FIFO levels, registered matcher/timer flags). A 32-bit magnitude compare or adder result in the branch path (about 9-10 ns ripple at slow corner) is too risky: compute it in an ALU instruction into a flag, branch on the next instruction. Equality/mask compares are shallow and acceptable. Confirm with synthesis.

### 8.3 PC width and program size
7-bit PC and targets (128 words in pair mode). Own memory is 64 words shared with data tables. Competitor programs are 8-125 words; dispatcher programs (I2C controller, SWD) are the size risk; measure in tier 1.

### 8.4 Area of architectural state
One 32-bit register = 32 x 52.6 um2 = about 1,700 um2 per engine = about 6,700 um2 for 4 engines (flops only). Estimated per-engine state: X/Y/Z/W 128, OSR/ISR 64, shift counters 12, PC 7, delay 5, timer 32, divider + accumulator about 48, pin bases/counts about 50, shift config about 16, stall state about 32, wrap 14, side-set roles about 25 (scheme c), status about 8 = **about 440 flops = about 23,000 um2 per engine before logic**. The architecture budgets 34,000 per core + 3,000 per divider/timer. Adding barrel shifters (about 5,400 each, x2), ALU, condition unit and decode puts a core near 43,000: about 15% over per engine, about +25,000 um2 total (logic use about 65% -> about 70%). Not a blocker, but **each new register or config field must justify about 6.7k um2 per 32 bits across the chip**; the skeleton hardening run gives the real number.

### 8.5 Fastest reaction chain
Partner edge -> pad (about 5 ns) -> sync (1 tick fast / 2 normal) -> WAIT completes -> next instruction drives side-set/OUT -> output flop (1 tick) -> pad (about 5 ns) = **about 4 ticks + 10 ns** in fast mode. Fits SPI target / CAN FD (6 ticks) only if the reply bit is already in OSR and the action is the instruction right after the WAIT. The ISA must not add a cycle between a WAIT completing and the next instruction's pin action.

### 8.6 The 16-pin window rule in the encoding
Bases: 5 bits each into P0-P31, wrapping mod 32, held in per-engine config (not in the instruction). Counts: 1-16 for pin windows (4 bits as count-1, or 5 bits). Pin indexes inside instructions (WAIT/JMP pin) relative to a base need 4 bits; absolute needs 5. Register-source shifts still need counts up to 32 (5 bits). Interleaving across engines is handled by the per-pin owner registers. No conflict found.

### 8.7 Determinism for GLS
All registers reset; SRAM words never read before written; reserved bits must be 0 and illegal opcodes must have defined behaviour (proposal: halt the engine + error IRQ); the timer, divider and shift counters reset to defined values.

## 9. Open ISA decisions (to take step by step)
1. ~~Full-duplex UART on one engine in the ISS~~ **DONE 18 Dec: passed** (prototypes/isa_v1/README.md). Constant-time polling loop, 10 ticks per slot: 1.5 Mbaud at 4x oversampling (2.0 at 3x), error-free with the partner clock -4.5%..+3.0% off; 9600-1.5 Mbaud via the divider. Needed: all 4 registers, `!r` and `r--` conditions for each, `jmp pin`, `jmp txne`, `pull noblock`, NEW non-blocking autopush with sticky overflow flag, wrap, delay <= 2. 20 of 64 words.
2. Side-set scheme (a/b/c) and width 4 vs 5.
3. Delay width (3-5 bits) and delay-from-register (R14).
4. Opcode list and count.
5. Condition encoding (contents of the condition space for JMP and WAIT).
6. WAIT timeout semantics: target in the word, per-engine vector, or skip.
7. Constants: immediate width; whether the host can preload X/Y/Z/W before start.
8. Shift engine: lanes per step, autopull/autopush thresholds, where bit reverse sits.
9. LOAD/STORE encoding and addressing.
10. Helper interface: does the shift path feed CRC/coder/matcher automatically; how the program reads results.
11. Time base access: capture read, compare arm.
12. Flags and IRQ instruction.
13. Stall-state semantics.
14. Reserved / illegal encoding behaviour.

## 10. Consistency check against the frozen pin + architecture docs (18 Dec)

Checked: design/pin-architecture.md, design/high-level-architecture.md, design/board-verification.md, design/pin_choice.py, protocols/ref/pin-fit.md against sections 1-9 above.

Consistent: pin numbering P0-P23; 20 protocol pins (22 in UART-host mode); 24-bit input snapshot; 1-tick output and 2/1-tick input latency; registers, FIFOs, divider, timer, 64/128-word memory (7-bit PC); area budget figures (34k per core, 3k per divider+timer, 65% logic use); data-table mode; host link. pin_choice.py counts pins only, so no wrap rule affects its results.

| # | Finding | Where | Status |
|---|---|---|---|
| C1 | **Contradiction:** the hard rule says a 16-pin window can start anywhere, but windows wrap mod 32 with P24-P31 dead, so a window crossing P23 -> P0 loses up to 8 pins (e.g. a window from P20 reaches only 8 real pins) | pin-architecture s3; high-level s4, s7, s11.0; this doc s2, s3, s8.6 | Proposed fix: pin space = exactly 24 entries, windows wrap mod 24; base 5 bits, 0-23 legal, 24-31 reserved (assembler rejects; hardware reduces mod 24). The rotate amount is static config, so cost about zero (to confirm in synthesis). Awaiting approval before editing frozen docs |
| C2 | Owner muxes counted for 15 pins (P5-P19), but in UART-host mode P23 (uo_out[7]) becomes a protocol output and P17 (uo_out[4]) becomes host TX | pin-architecture s4 | Needs 16 owner muxes (P5-P19 + P23) and a host source on P17 and P23 |
| C3 | What an engine reads from an output-only pin (P13-P19, P23) is undefined | pin-architecture s3; high-level s7 | Proposal: the value the pad is being driven to (internal read-back), useful for self-test; decide with the pin fields |
| C4 | Side-set scheme c (5 role-mapped controls) is weaker than the frozen wording "up to 5 pins AND their directions"; scheme b matches it | high-level s4; this doc s8.1 | Decision point for ISA step 2; choosing c means amending the wording |
| C5 | R22 (program changes pin mode mid-frame) has no mechanism: pin mode is host-written per-pin config | pin-architecture s5; R22 | Decide: CFG instruction that writes own pins' mode, or leave R22 (Could) unsupported |
| C6 | Per-pin "idle value" and per-engine "stall state" overlap; which applies when is undefined | pin-architecture s5; high-level s4 | Settle in ISA step 13 |
| C7 | This doc stated input latency without the filter | this doc s2 | Fixed |
