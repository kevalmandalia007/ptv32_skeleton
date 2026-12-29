# PTV-32: final ISA specification, v1.3 (26 Dec 2026; v1.2 was 24 Dec, v1.1 20 Dec, v1.0 19 Dec)

**v1.3 = v1.2 + D54-D61, settled while writing the engine RTL. Where the text below differs, this list and the reference `isa/ptv.py` in engine/engine_v13_bundle.txt win.** No instruction encoding changed.
| Topic | v1.3 rule |
|---|---|
| Set-up | the engine writes its own set-up with CFG; the host loads it with a boot program (engine/README.md). Engines start at address 0 |
| SPR 4 WIN (W) | [4:0] IN_BASE, [9:5] OUT_BASE, [14:10] SET_BASE, [19:15] SIDE_BASE (0-23), [24:20] OUT_COUNT, [29:25] SET_COUNT. No edges are seen in the clock after a write |
| SPR 5 MODE (W) | [0] REV_PULL, [1] REV_PUSH, [2] autopull, [3] autopull blocks, [4] autopush, [5] autopush blocks, [8:6] FLAGXOR, [13:9] ROUTE, [14] CRC on IN (else OUT), [15] CRC reset value all ones (else 0), [25:16] five 2-bit side roles, 3 = unused |
| SPR 6 WRAP (W) | [6:0] top, [13:7] bottom, [21:14] pads P12-P5 turned by side role 2 |
| SPR 7 CRC_POLY (W) | polynomial, bit-reversed for MSB-first CRCs |
| SPR 0 DIV | period - 1.0 clock in 16.8; 0 = a tick every clock |
| CRC | one unit per engine, one bit per clock, shifts right: CRC_VAL[0] is the next bit to send. An IN/OUT that feeds it, or CFG 7/14/15, waits until the previous field is done (n clocks after an n-bit field) |
| Flags | every write is visible on the next clock; set beats clear |
| Start / stop | first instruction on clock 4 at any divider; stop keeps registers, FIFOs and set-up |
| OUT to pins | at most 16 pins |

**v1.2 = v1.1 + engine-to-engine PUSH (D49) + 2-word FIFOs (D50).** Every v1.1 program runs unchanged with identical results. Where older text below says FIFOs are 4 deep (8 when joined), read 2 (4). Details and evidence: design/engine-router.md.

Protocol-emulator ASIC, Jane Street competition, Tiny Tapeout IHP 130 nm CMOS5L, 8x4 tiles, 60 MHz.
Status: FINAL. The tier-1 gate is closed: all 16 tier-1 protocols run on the ISS in both roles, 40 programs in all (`06_tier1_and_v11.md`). v1.1 = v1.0 minus the helpers no program needs (line coder, matchers, captures, compares: D45) plus the engine start rule (D44). Every opcode, field and encoding of v1.0 is unchanged, and every v1.0 program re-runs unchanged.
Changes after this date need a DECISIONS.md entry and a re-run of `checks/audit.py` and every test in `programs/`.
Contract: the bit-exact ISS `isa/ptv.py` (assembler, decoder, simulator). Where this text and the ISS disagree, fix one of them before RTL.
Evidence: `01`-`04` and `06` in this folder; DECISIONS.md D00-D48.

---

## 1. What is new (novelty summary)

PTV-32 is a PIO-family engine ("drive, wait, sample, update, branch") redesigned from the 134-protocol decomposition.

| # | Idea | What it buys | Nearest prior art and the difference |
|---|---|---|---|
| 1 | **Fused Pin/Time/Value word.** Every instruction carries a side-set rider (5 controls, each role-mapped to a pin value, a pin direction, or the direction of the whole OUT window) and a delay rider | clock + data + turnaround in one tick (SPI 15 MHz full duplex, SWD/MDIO turnaround, 8080 strobes) | RP2040 PIO: side-set and delay share 5 bits, value only (direction only per whole program); here they are separate and role-mapped |
| 2 | **Clock-exact WAIT with an in-word escape.** WAIT tests its condition on every 60 MHz clock, wakes on that clock (the divider re-phases), and can jump to an escape target on timer expiry or event A | timeouts and aborts cost no instructions; timestamps after a WAIT have a constant offset at any divider (measured: 3 clocks at div 1, 7.3, 37.5) | PIO WAIT has no timeout and wakes on its divided tick |
| 3 | **64-entry registered condition space** with invert: zero/sign/decrement tests on 4 registers, OSR/ISR bit tests, 16 pin levels, 16 pin edges, 8 flags, timer, X==Y, FIFO state, 2 latched events | most per-bit decisions take 1 instruction; START/STOP and other pin relations are latched by hardware and never missed | PIO: 8 conditions |
| 4 | **Time as a resource.** 32-bit per-engine timer and a chip-wide 48-bit time base, read with a clock-exact WAIT (constant 3-clock offset) | timestamping, pulse measurement, an exact 1 PPS (60,000,000 clocks every period) | XMOS port timestamps are the closest; PIO has none |
| 5 | **CRC in the shift path.** Two pooled CRC units attach to an engine's OUT or IN shift path and are steered by CFG (line coder and matchers removed in v1.1: D45) | CRC appended or checked with no per-bit code; any width, polynomial and init, which also gives parity (CRC-1, init 1 = odd) | MCU peripherals are protocol-specific; here they are generic and pooled |
| 6 | **One-direction shifters + bit order at the FIFO boundary** (D41). OUT always shifts right, IN always shifts left; MSB/LSB order is an optional bit reversal as words move between FIFO and OSR/ISR | one barrel shifter per register, no shifter on the OUT data path; 4.9k µm² per engine smaller and faster than a PIO-style shifter, same protocols | PIO configures shift direction per register |
| 7 | **Data-table mode.** LOAD/STORE into the engine's program SRAM, or into a stopped neighbour's SRAM | lookup tables (4B/5B, fonts), buffers, histograms with no extra memory | PIO has none |
| 8 | **Issue-time semantics.** Every pin effect (side-set drive, IN sample) happens when an instruction issues; a stall only delays completion | sampling instants are fixed by the program, even across FIFO stalls | |

---

## 2. Programmer's model

### 2.1 Engine state (per engine; 4 identical engines)
| State | Width | Notes |
|---|---|---|
| PC | 7 | 128 words when an engine pairs with a stopped neighbour's SRAM (64 otherwise) |
| X, Y, Z, W | 4 x 32 | general registers (counters, data, addresses) |
| OSR, ISR | 2 x 32 | output / input shift registers, with 6-bit shift counters |
| TIMER | 32 | down-counter, decrements once per tick, stops at 0 |
| Divider | 16.8 | tick = clock enable every DIV system clocks (1.0 to 65535.996) |
| Delay counter | 4 | |
| Event latches A, B | 2 | set by hardware sources, cleared by `consume` or STATUS write |
| Pin latch | 24 value + 24 direction | the engine's drive request; reaches a pad only if the engine owns it |
| TX FIFO, RX FIFO | 2 x 32 each | host or engine -> engine; engine -> host and/or engines (each pushed word carries a destination tag) |
| STATUS | packed | event latches, tx_underflow, rx_overflow, FIFO levels |

Chip-wide: 8 flags (any engine sets/clears/waits), 48-bit time base, 2 CRC units (each attached by the host to one engine's OUT or IN path).
The host can write every register, the OSR/ISR, the timer, the PC and the pin latch while an engine is stopped (D35, D36), so constants and idle line levels need no instructions.

### 2.2 Pin space (frozen pads, 24 entries, wrap mod 24)
| Index | Pad | Direction |
|---|---|---|
| P0-P4 | ui_in[0..4] | input only |
| P5-P12 | uio[0..7] | bidirectional (per-pin output enable) |
| P13-P19 | uo_out[0..6] | output only (always driven; reset value 0) |
| P20-P22 | ui_in[5..7] | host SPI CS/SCK/MOSI in SPI-host mode; protocol inputs in UART-host mode |
| P23 | uo_out[7] | host MISO/IRQ |

Per engine, four windows, each a base (0-23) and a count, addressed mod 24 so any window can straddle P23/P0:
- **IN window**: 16 pins from IN_BASE (conditions pin0-pin15, IN/MOV from pins).
- **OUT window**: OUT_COUNT 1-16 pins (OUT pins/pindirs, MOV pins/pindirs).
- **SET window**: SET_COUNT 1-16 pins (SET pins/pindirs).
- **Side-set**: SIDE_COUNT 0-5 controls from SIDE_BASE, each with a 2-bit role: 0 = value of pin SIDE_BASE+i, 1 = direction of pin SIDE_BASE+i, 2 = direction of the whole OUT window, 3 = reserved.
Rules: only the pin's owner engine drives a pad (owner register per pin, host config); every engine can read every pad; writes to input-only pads are ignored; reading an output-only pad returns the driven value. Open-drain is per pin (PINMODE): drive low for 0, release for 1.

### 2.3 Time model
- One instruction issues per **tick**. Riders: side-set is applied when the instruction issues and holds through any stall; delay adds 0-15 idle ticks after the instruction completes.
- A pin written at a tick reaches the pad on the next clock (output flop). A pad change is visible to conditions and IN 2 clocks later (2-flop synchroniser). A partner that answers within one clock therefore closes a loop in 4 clocks (use the late-sampling pattern, s9).
- **WAIT** evaluates its condition (and escape) on every system clock. When it wakes, the divider re-phases and the next instruction issues on the next clock.
- **Stalls** (instruction repeats, no state change except as noted): WAIT not satisfied; blocking PULL on empty TX FIFO; blocking PUSH on full RX FIFO; OUT with autopull when the OSR is empty and the FIFO is empty (blocking mode); IN with autopush when the RX FIFO is full (blocking mode: the sample was already taken at issue and is held in ISR until the push completes).
- LOAD and STORE always take 2 ticks. Everything else takes 1 tick plus its delay rider.
- TIMER decrements once per tick (also during delay and stalls) and stops at 0; a tick that loads it does not decrement it.
- **Start (D44).** An engine issues its first instruction on the 4th clock after it is enabled. Its edge history then holds the current synchronised pad levels and its event latches are clear, so nothing from before the start (reset values, settling synchronisers) is seen as an edge, level or event.
- `riseN`/`fallN` are single-clock conditions, seen only by a WAIT or JMP evaluated on that clock. Where the work between two edges can exceed the time to the next edge, latch the edge in event A/B instead (s9).

---

## 3. Instruction word (all opcodes)

```
 31   28 27 26     22 21   18 17                                   0
+-------+--+---------+-------+--------------------------------------+
|  OP   |E | SIDE[4:0]| DELAY |              OPERAND                 |
+-------+--+---------+-------+--------------------------------------+
```
- **E** = side-set enable. With E = 0 the SIDE field must be 0.
- **SIDE**: bit i drives side control i (role per config); only the low SIDE_COUNT bits are used.
- **DELAY**: idle ticks after completion (0-15).
- Reserved bits and values must be 0 / unused; a reserved encoding halts the engine, sets STATUS.illegal and raises the error IRQ (D15). Unwritten program words read as X: never fetch them.

### 3.1 Opcode map
| OP | Mnemonic | Operand layout [17:0] |
|---|---|---|
| 0 | JMP | [17] INV, [16:11] COND, [10:4] TARGET, [3] CONSUME, [2:0] 0 |
| 1 | WAIT | [17] INV, [16:11] COND, [10:4] ESC_TARGET, [3:2] ESC, [1] CONSUME, [0] 0 |
| 2 | IN | [17:15] SRC, [14:10] N (0 = 32), [9:0] 0 |
| 3 | OUT | [17:14] DST, [13:9] N (0 = 32), [8:0] 0 |
| 4 | PUSH / PULL | [17] PULL, [16] BLOCK, [15] IF, [14:10] DEST (PUSH only; 0 for PULL), [9:0] 0 |
| 5 | MOV | [17:15] DST, [14:12] SRC, [11:10] MOP, [9:0] 0 |
| 6 | SET | [17:15] DST, [14:0] IMM15 |
| 7 | ALU | [17:16] D, [15:14] A, [13:11] AOP, [10] BI, [9:0] B |
| 8 | FLAG | [17:16] ACT, [15:13] N, [12:0] 0 |
| 9 | LOAD / STORE | [17] ST, [16:15] R, [14:13] AR, [12:6] OFF, [5:4] SIZE, [3:0] 0 |
| 10 | CFG | [17] RD, [16:15] R, [14:10] SPR, [9:0] 0 |
| 11-15 | reserved | halt |

Register codes (2 bits): 0 X, 1 Y, 2 Z, 3 W.

### 3.2 Field value tables
| Field | Values |
|---|---|
| IN SRC | 0 pins (IN window, bits 16-31 read 0), 1 X, 2 Y, 3 Z, 4 W, 5 null (zeros), 6 ISR, 7 OSR |
| OUT DST | 0 pins (OUT window), 1 X, 2 Y, 3 Z, 4 W, 5 pindirs (OUT window), 6 PC, 7 null, 8 TIMER, 9 ISR (ISR := data, count := N), 10-15 reserved |
| PUSH/PULL | PULL=0: PUSH; PULL=1: PULL. BLOCK=1 stall, 0 do not. IF=1: push only if ISR full / pull only if OSR empty (thresholds below) |
| PUSH DEST | bit mask: [10] engine 0, [11] engine 1, [12] engine 2, [13] engine 3, [14] host. 0 = the engine's default route (host configuration, reset = host); autopush always uses the default route |
| MOV DST | 0 pins (OUT window), 1 X, 2 Y, 3 Z, 4 W, 5 pindirs (OUT window), 6 ISR (count := 0), 7 OSR (count := 0) |
| MOV SRC | same as IN SRC |
| MOV MOP | 0 copy, 1 invert, 2 bit-reverse, 3 reserved. NOP = MOV Y, Y |
| SET DST | 0 pins (SET window), 1 X, 2 Y, 3 Z, 4 W, 5 pindirs (SET window), 6 TIMER, 7 reserved. IMM15 zero-extended |
| ALU AOP | 0 add, 1 sub, 2 and, 3 or, 4 xor, 5 shl, 6 shr (logical), 7 reserved. Result to D; A is a register; B = IMM10 (BI=1, zero-extended) or register B[1:0] (BI=0, B[9:2] = 0). Shifts use B[4:0] |
| WAIT ESC | 0 none, 1 timer = 0, 2 event A latched, 3 either. If the condition and the escape become true on the same clock, the condition wins |
| FLAG ACT | 0 set flag, 1 clear flag, 2 host IRQ with cause N, 3 reserved. Flag index = N XOR FLAGXOR (config); the IRQ cause is N as written |
| LDST SIZE | 0 word, 1 low half, 2 high half, 3 reserved. Address = (AR + OFF) mod 128; 64-127 = the stopped neighbour's SRAM. Half loads zero-extend; half stores write only that half (one SRAM macro) |
| CFG | RD=1: R := SPR; RD=0: SPR := R. Access must match the SPR table (s5), else halt |

### 3.3 Condition codes (JMP and WAIT, 6 bits, INV inverts unless noted)
| Code | Condition |
|---|---|
| 0x00 | always |
| 0x01 | `osrbit`: OSR[0] (the next bit OUT will send) |
| 0x02 | `isrbit`: ISR[0] (the last bit IN received) |
| 0x03 | reserved |
| 0x04-0x07 | X, Y, Z, W == 0 (`!x` style); INV gives != 0 (`x`) |
| 0x08-0x0B | `x--` ...: register != 0, then the register decrements (always, PIO semantics). JMP only; reserved in WAIT |
| 0x0C-0x0F | X, Y, Z, W < 0 (bit 31); INV gives >= 0 |
| 0x10-0x1F | `pinN`: IN-window pin N high |
| 0x20-0x2F | `riseN`: IN-window pin N rising edge on this clock; **INV selects the falling edge** (`fallN`) |
| 0x30-0x37 | `flagN`: flag (N XOR FLAGXOR) set |
| 0x38 | `timer`: TIMER == 0 |
| 0x39 | `x==y` (INV: `x!=y`) |
| 0x3A | `osre`: OSR empty (count >= autopull threshold, or 32) |
| 0x3B | `isrf`: ISR full (count >= autopush threshold, or 32) |
| 0x3C | `txne`: TX FIFO not empty |
| 0x3D | `rxf`: RX FIFO full |
| 0x3E | `evA`: event A latched |
| 0x3F | `evB`: event B latched |
CONSUME: when the condition fires (JMP taken, WAIT satisfied), clear the event latch (0x3E/0x3F) or the flag (0x30-0x37) that fired. All conditions come from registered state, so the next PC is computed from SRAM output through a 64:1 select only (s7).

---

## 4. Semantics and edge cases

- **JMP** target or PC+1. PC+1 wraps from WRAP_TOP to WRAP_BOTTOM (free loop, no instruction).
- **WAIT** completes when COND is true; if ESC is set and its source is true first, the engine jumps to ESC_TARGET instead. The delay rider applies after the wake.
- **IN** shifts ISR left by N and ORs the source's low N bits into ISR[N-1:0]; the count saturates at 32. Autopush (if enabled) pushes when count >= threshold: blocking mode stalls with the sample held; non-blocking mode drops the word on a full FIFO and sets STATUS.rx_overflow. With REV_PUSH the word is bit-reversed on its way into the FIFO (so an LSB-first byte arrives in bits [31:24]).
- **OUT** takes OSR[N-1:0] as data, shifts OSR right by N, adds N to the count. Autopull: if the OSR is empty before an OUT, refill (or stall / underflow in non-blocking mode, which outputs OSR's contents and sets tx_underflow); after the OUT, if the count reached the threshold and the FIFO has a word, refill at once (eager, D40), so `osrbit` always sees the next data bit. With REV_PULL each word is bit-reversed on its way into the OSR (MSB-first protocols). OUT PC jumps to data[6:0]; OUT TIMER loads the timer.
- **PULL** non-blocking on an empty FIFO copies X into the OSR (PIO convention) and sets tx_underflow. **PUSH** non-blocking on a full FIFO drops the word and sets rx_overflow. Both clear the respective counter.
- **Engine link (D49):** a word pushed to an engine lands in that engine's TX FIFO, 3 clocks after the PUSH when the link is free, and is read with a normal PULL or autopull. One word per clock for the whole chip, round robin between senders, host access first. A word leaves the sender's FIFO when all its destinations have taken it, so a slow destination holds back that sender's later words. Words from one sender arrive in order.
- **MOV** to pins writes the low OUT_COUNT bits through the OUT window. MOV to OSR/ISR resets that register's counter.
- **SET** writes IMM15 (low SET_COUNT bits for pins/pindirs).
- **ALU** results wrap at 32 bits; no flags (test results with zero/sign/X==Y conditions).
- **FLAG set/clear** acts on the chip-wide flags; **FLAG irq** raises a host interrupt with cause N (time-stamped in the host IRQ queue).
- **LOAD/STORE** take 2 ticks. Loading a never-written word is a program error (X in gate-level simulation).
- **CFG** writes to DIV re-phase the divider; writes to TIMER load it; STATUS is write-1-to-clear.
- Pin effects (side-set drive, IN sample, edge/level conditions) belong to the issue tick; OUT data reaches pins at completion (an empty-FIFO stall delays it, with side-set already applied, so `side 0` on an OUT that stalls holds a clock low as a safe pause).

---

## 5. Special registers (CFG), D42 map
| SPR | Name | Engine access | Meaning |
|---|---|---|---|
| 0 | DIV | W | divider 16.8 (write re-phases) |
| 1 | TIMER | R/W | 32-bit down-counter |
| 2 | TB_LO | R | time base [31:0]; latches TB_HI |
| 3 | TB_HI | R | time base [47:32] (as latched) |
| 4-9 | reserved | | (v1.0 captures and compares, removed by D45): halt |
| 10 | PINMODE | W | open-drain bit per OUT-window pin |
| 11 | EVA_CFG | W | event A source (layout below) |
| 12 | EVB_CFG | W | event B source |
| 13 | STATUS | R/W1C | [0] event A, [1] event B, [2] tx_underflow, [3] rx_overflow, [6:4] TX level, [9:7] RX level; other bits read 0 |
| 14 | CRC_CTL | W | [0] enable, [1] reset to init (attached CRC unit) |
| 15 | CRC_VAL | R/W | attached CRC register |
| 16-18 | reserved | | (v1.0 matchers and line coder, removed by D45): halt |
| 19 | SHIFTCTL | W | [4:0] autopush threshold, [9:5] autopull threshold (0 = 32): run-time frame lengths |
| 20-31 | reserved | | halt |
Configuration SPRs are write-only for engines; the host reads all of them over its link.

EVx_CFG layout: [2:0] SRC (0 off, 1 pin relation, 2 any change in the IN window, 3-7 reserved since D45); [6:3] A (pin index); [8:7] MODE (0 rising, 1 falling, 2 any edge, 3 level); [9] level polarity for MODE 3; [13:10] B pin; [14] B qualifier enable; [15] B level. Example: I2C START = pin relation, A = SDA falling, qualified by B = SCL high.

## 6. Host configuration (per engine, static while running)
IN_BASE, OUT_BASE/OUT_COUNT, SET_BASE/SET_COUNT, SIDE_BASE/SIDE_COUNT/SIDE_ROLES; REV_PULL, REV_PUSH; AUTOPULL (enable, threshold, block), AUTOPUSH (enable, threshold, block); FIFO_JOIN (none / TX 4-deep / RX 4-deep; may be dropped at engine RTL); ROUTE (5-bit default PUSH destination, reset = host); WRAP_TOP, WRAP_BOTTOM; FLAGXOR (3 bits: one program image serves either engine of a pair); CRC attachment (which CRC unit, OUT or IN path, width, polynomial, init, reflect); pin ownership and PINMODE; initial values of registers, OSR/ISR, timer, PC and the pin latch. Exact register addresses belong to the host register map (next document).

---

## 7. Mapping to the frozen high-level design
| ISA element | HLD block | Notes |
|---|---|---|
| X/Y/Z/W, OSR/ISR, PC, decode, ALU, conditions | engine core | shared datapath: one write bus, OSR right shifter, ISR left shifter, one adder (also the REG-- decrement) |
| DIV, TIMER, delay | dividers + timers | clock-exact wake = divider re-phase input |
| PUSH/PULL, autopull/autopush, REV_PULL/REV_PUSH | FIFOs | bit reversal is wiring + 32 muxes at the FIFO boundary |
| FLAG, `flagN`, FLAGXOR | flags and glue | |
| CRC_CTL, CRC_VAL | helper pool: 2 CRC units | attached per engine by the host; a CAN or 1553 node needs both (D46) |
| TB_LO/HI | time base: 48-bit counter | captures and compares removed (D45) |
| windows mod 24, owner, PINMODE, pin latch | pin subsystem | owner/output mux only on the 16 drivable pads; uo_out[7] also selects host MISO/IRQ |
| LOAD/STORE, 7-bit PC | SRAM (2 x 64x16 per engine) | borrowing a stopped neighbour's SRAM gives 128 words |
| FLAG irq, presets, STATUS | host interface | |

Amendments this ISA makes to the frozen documents (to be applied in `design/high-level-architecture.md` and `design/pin-architecture.md`; listed in `design/hld-amendments-from-isa.md`): pin space 24 entries wrapping mod 24 (was a 32-entry space; D16); no JMP-pin base (IN-window index; D19); side-set = 5 role-mapped controls (D03); host-presettable pin latch (D36); shift direction replaced by FIFO-boundary bit order (D41); SPR map (D42); output-only pad read returns the driven value; engine core area estimate ~53k µm² (s8); v1.1: helper pool = 2 CRC units, time base without captures/compares (D45), engine start rule (D44).

---

## 8. Resource budget against Tiny Tapeout (from 04, IHP sg13g2 slow corner, pre-layout)
| Item | Budget / limit | PTV-32 v1.1 | Margin |
|---|---|---|---|
| Instruction width | 32 (frozen) | 32 | spare: 5 opcodes + reserved values |
| Program memory | 64 words (128 paired) | 37 of 40 programs fit 64 words (largest: SD host 62); CAN RX 87, JTAG TAP 73 and SWD target 99 run paired (D47) | |
| Next-PC path | ~10 ns after SRAM access | SRAM 5.12 ns + 2.1-2.4 ns logic + ~1.9 ns wire/setup = ~9.4 ns | ~7 ns slack in the 16.67 ns cycle |
| Datapath (SRAM -> register) | 16.67 ns | 12.6-16.6 ns depending on mapping effort | 0.1-4 ns: the critical path (risk R2) |
| Engine core area | HLD 34k µm² | ~53k µm² (synthesised datapath 23.1k + next-PC 4.4k + enables 2.8k + ~3k control + 408 flops) | over the HLD estimate by ~19k per engine |
| Chip logic | 75% of 527k usable (team gate) | ~408k µm² (~77%) after D45 (-32k), ~28-31k cells | just over the gate: the hardening run decides; remaining pre-approved savings FIFO depth 2 (-40k), RX FIFO 16-bit (-20k); "one CRC" withdrawn (D46) |
| Pins | 24 pads, windows <= 16 anywhere | mod-24 windows; 20 protocol pins | rule holds for every window |
| Clock | single 60 MHz domain | single domain; no derived clocks | |

---

## 9. Programming patterns (validated)
| Pattern | Program | Rule |
|---|---|---|
| constant-time polling of two timelines | `uart_fd.s` | every path through a slot has equal ticks; non-blocking FIFO ops |
| late sampling | `spi_ctrl.s` | read the input on the tick that launches the next edge (round trip 4 clocks) |
| host-command dispatch | `i2c_ctrl.s`, `onewire.s`, `hdq.s` | host word = command address in [6:0] + data; `out pc, 7` |
| subroutine without CALL | `hdq.s` | a register selects the continuation (`jmp !y, idle`) |
| clock stretching / bus timeout | `i2c_ctrl.s` | `set timer, T` then `wait pin1, timeout -> err`; keep tLOW + tHIGH >= 1/fSCL |
| pulse measurement | `hdq.s`, `rcmm.s` | `set timer, T`, WAIT the edge, `cfg x, TIMER`, ALU threshold; sign shift for branch-free bits |
| Manchester in 3 instructions | `unio.s` | `mov pins, ~osr [H-1]`, `out pins, 1 [H-2]`, `jmp x--, bit` |
| NRZI + bit stuffing | `usb_ls_tx.s` | line state in W, ones counter in Y, `alu w, w ^ 3` toggles a differential pair |
| repeated START / abort | `i2c_target.s` | event A = START relation; every bit WAIT escapes to `rst`; `jmp evA, rstart consume` |
| table lookup | `table_4b5b.s` | `load y, [x + tbl]`, tables as `.word` |
| parity / CRC trailer | `tpi_tx.s`, `crc_tx.s` | CRC helper on OUT; CRC-1 = parity; `cfg y, CRC_VAL` |
| deterministic timestamp | `timestamp.s` | `wait rise0` then `cfg x, TB_LO`: constant 3-clock offset |
| multi-engine barrier | `flag_sync.s` | `flag set 0` / `wait flag0 consume` |
| latched edges | `onewire_dev.s`, `i3c_tgt.s`, `jtag_tap.s`, `can_rx.s` | wait on event A/B when the work between edges can exceed the next edge; clear stale latches with `cfg STATUS` (write 1) at a fixed point |
| table-driven state machine | `jtag_tap.s` | one SRAM word = next states + handler addresses; `load`, `mov osr`, `out pc, 7` |
| hard-deadline hand-off between engines | `m1553_rx.s` + `m1553_tx.s` | RX raises a flag, TX waits on it: RT status in 6.7 µs (spec 4-12) without the host |
| two bus speeds | `i3c_ctrl.s` | slow open-drain phases, fast push-pull data; `cfg PINMODE` mid-frame |
| timer-paced bit cells | `can_tx.s`, `m1553_tx.s`, `nec_tx.s` | each level change right after `wait timer`: equal timing on every path without padding |
| empty-FIFO fill | `sd_card.s`, `pps_gen.s` | PULL non-blocking copies X: idle fill (0xFF) or "keep the period" until the host writes |
| odd parity | `ps2_dev.s`, `i3c_tgt.s`, `m1553_*.s` | CRC unit as CRC-1 with init 1 |

---

## 10. Coverage of the 134 protocols and of new protocols
- **Primitive traceability** (`01`, `checks/traceability.py`): all 80 primitives found in the 134 protocols map to the 34 ISA constructs; every construct is used. PASS.
- **Kernel test** (`02`, `checks/candidates.py`): the PTV design passes all 13 decomposition kernels (PIO classic passes 6).
- **Domains** (value, time, space) and the programs that prove each:

| Domain | Typical needs | ISA mechanism | Proven by |
|---|---|---|---|
| value | CRC, stuffing, line codes, tables, framing | CRC units in the shift path, ALU + conditions, LOAD/STORE, MOV invert/reverse | crc_tx, tpi_tx, usb_ls_tx, unio, table_4b5b, slip_enc, can_rx, m1553_rx |
| time | pulse widths, timeouts, oversampling, timestamps | delay rider, timer, clock-exact WAIT with escape, time base | ws2812, onewire, hdq, rcmm, uart_fd, timestamp, i2c_ctrl |
| space | clock + data, open-drain, turnaround, multi-pin, multi-engine | side-set roles, windows mod 24, PINMODE, flags | spi_ctrl, i2c_ctrl, i2c_target (two-chip), unio, flag_sync |

- **Tier-1 in both roles** (`06`): UART, SPI, I2C, WS2812, 1-Wire, SD-SPI, CAN, JTAG, SWD, PS/2, NEC IR, PPS, I3C and MIL-STD-1553B, each against independent models and chip-to-chip; measured speed limits per role in `06` s1.
- **Timing classes** (A 4, B 16, C 28, D 86 protocols): D and C fit with spare ticks; B needs one pin event per 1-4 ticks and is served by fused side-set + delay (SPI 15 MHz uses 2-tick edges); A (USB full speed and faster) is out of scope since D45 removed the line coder; 10BASE-T, the hardest class-A-like case, runs in pure software.
- **New protocols** (blind construction, none in the design set, all PASS on the ISS): MDB, HDQ, RC-MM, UNI/O, SLIP, TPI, 4B/5B, USB-LS TX. The method is the same each time: name the line events (drive, wait, sample), map each to one fused instruction, keep equal-length paths where two timelines share an engine, and pick helpers for any per-bit value work. Remaining held-out protocols follow listed patterns: Microwire and MAX7219 = `spi_ctrl.s` with a different frame and CS polarity; LANC and SWIM = open-drain timed single wire as in `hdq.s` / `onewire.s`.

## 11. Assembler syntax (`isa/ptv.py`)
```
label:  mnemonic operands      side <v>   [<delay>]     ; comment
        jmp  [cond,] label [consume]
        wait cond[, timeout|evA|both -> label] [consume]
        in   src, n         out dst, n      push|pull [noblock] [iffull|ifempty]
        push ... -> e0,e1,e2,e3,host        (any set; without "->" the default route)
        mov  dst, [~|::]src set dst, imm    alu d, a <op> b      flag set|clr|irq n
        load[.lo|.hi] r, [ar + off]          store[.lo|.hi] r, [ar + off]
        cfg  r, SPR   (read)                 cfg SPR, r   (write)
        nop                                  .word <expr>   (table data)
cond:   osrbit isrbit !x x x-- x<0 x>=0 pinN !pinN riseN fallN flagN !flagN timer x==y x!=y osre isrf txne rxf evA evB (and ! forms)
```
Expressions may use parameters passed to `assemble(src, params)` (e.g. `[D-1]`, `set y, NB+1`). The assembler rejects out-of-range fields; the decoder rejects reserved encodings.

## 12. Ablation, risks, open items
Full ablation log and risk table: `04_validation_and_ablation.md` s6-s7. Removed during design: OUT-to-delay, `out exec`, LOOP, per-instruction IN/OUT reverse, WAIT time latch, JMP-pin base, FLAG relative bit, stall-state registers, per-register shift direction (D41), config read-back by engines (D42).
Removed in v1.1 (D45): line coder, 2 matchers, 4 time-base captures, 2 compares (and event sources 3-7).
Top risks: area/cells just above the team gate (hardening run first, FIFO savings pre-approved); datapath timing at the slow corner (shallow decode, timing-driven flow); target-role speed (pad loop + software: `06` s5).
Open (not ISA): host register map (budget the FIFO bandwidth of SD and 1553); exact EVx_CFG bit table in RTL; A_DLY tie-off of the SRAM macro.

## 13. Instruction encoding quick reference (generated by the assembler; `top` = address 0)
| Assembly | Word | Fields |
|---|---|---|
| `jmp x--, top side 0 [4]` | 0x08104000 | OP 0, E 1, SIDE 0, DELAY 4, operand 0x04000 |
| `wait pin1, timeout -> top [6]` | 0x10188804 | OP 1, E 0, SIDE 0, DELAY 6, operand 0x08804 |
| `wait evA consume` | 0x1001F002 | OP 1, E 0, SIDE 0, DELAY 0, operand 0x1F002 |
| `out pc, 7` | 0x30018E00 | OP 3, E 0, SIDE 0, DELAY 0, operand 0x18E00 |
| `in pins, 1 side 0` | 0x28000400 | OP 2, E 1, SIDE 0, DELAY 0, operand 0x00400 |
| `mov pins, ~osr [9]` | 0x50247400 | OP 5, E 0, SIDE 0, DELAY 9, operand 0x07400 |
| `alu w, w ^ 3` | 0x7003E403 | OP 7, E 0, SIDE 0, DELAY 0, operand 0x3E403 |
| `load y, [x + 6]` | 0x90008180 | OP 9, E 0, SIDE 0, DELAY 0, operand 0x08180 |
| `cfg x, TIMER` | 0xA0020400 | OP 10, E 0, SIDE 0, DELAY 0, operand 0x20400 |
| `cfg CRC_CTL, y` | 0xA000B800 | OP 10, E 0, SIDE 0, DELAY 0, operand 0x0B800 |
| `pull block` | 0x40030000 | OP 4, E 0, SIDE 0, DELAY 0, operand 0x30000 |
| `push noblock` | 0x40000000 | OP 4, E 0, SIDE 0, DELAY 0, operand 0x00000 |
| `flag irq 1` | 0x80022000 | OP 8, E 0, SIDE 0, DELAY 0, operand 0x22000 |
| `set pins, 1` | 0x60000001 | OP 6, E 0, SIDE 0, DELAY 0, operand 0x00001 |
| `nop` | 0x50012000 | OP 5, E 0, SIDE 0, DELAY 0, operand 0x12000 |

`python3 checks/audit.py` regenerates the usage histogram; `assemble(src, params)[2]` gives any program's listing.
