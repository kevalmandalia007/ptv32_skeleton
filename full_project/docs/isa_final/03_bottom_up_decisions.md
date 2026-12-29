# 03 Bottom-up decisions (Phase 3)

Each decision: scope -> options -> check -> winner. Script: checks/decisions.py (output checks/decisions.out). Program-derived checks (registers, conditions, immediates, ALU ops) are measured in Phase 4 from the verified programs and recorded there. Ledger: DECISIONS.md.

## L1 Timing and wait mechanics
| ID | Scope | Options | Check | Winner |
|---|---|---|---|---|
| D02 | Delay field width (R3) | 3, 4, 5 bits | 18 protocols' in-unit segments at their best divider: total instructions 60 / 57 / 54; each extra bit costs one operand bit | **4 bits (0-15)**: knee; 5 bits saves 3 instructions in 18 protocols at the price of SET/ALU immediate width and WAIT spare bits |
| D09 | When WAIT evaluates its condition | on divided engine ticks (PIO) vs every system clock with divider re-phase on wake | start-edge alignment error: up to 2.5% of a bit (UART 9600/115200 at 4x), 1.7% PS/2, vs 1 clock | **every clock + re-phase** (novel): wait resolution independent of the engine rate; cost: a reset input on the divider counter |
| D08 | Timer width and clock | 24-bit + prescaler, 32-bit | longest interval needs 27 bits at divider 1 (134/134) | **32-bit down-counter, counts engine ticks** (protocol units; with the divider any interval fits) |
| D24 | Timer semantics | free-running up-counter vs load-and-count-down | timeouts and pulse lengths are "load N, wait expiry" | **down-counter**: loaded by SET (15-bit), OUT (from data), CFG (32-bit); decrements per engine tick to 0 and stops; condition "timer expired" |
| D11e | WAIT escapes | timer only (draft) vs timer / event A / both | SPI target CS abort, I2C target START/STOP restart, DVP VSYNC abort, CAN error: all need "wait for X unless Y" | **2-bit escape: none / timer / event A / timer-or-event A -> target** (XMOS select generalised; cond wins ties) |
| D31 | Timestamp on WAIT wake | per-engine wake-time latch (32 flops) vs CFG read of the time base on the next instruction | read happens exactly 1 tick after wake: deterministic offset, differences exact | **CFG read** (ablated latch: 1,700 um2 per engine saved) |
| D25 | Side-set during a stall | apply at issue (PIO) vs after stall | bounded-stall protocols (WS2812, SBW, HX711, DCC) need defined pin levels while waiting for FIFO data | **apply at issue, hold through stall**; this replaces separate stall-state hardware (R19 met by the program: `pull side 1`) |
| D26 | Delay vs stall | delay counts after the stall ends | PIO behaviour; deterministic | adopted |

## L2 Pin driving and sampling
| ID | Scope | Options | Check | Winner |
|---|---|---|---|---|
| D03 | Side-set scheme (R1, R2) | a value-only (+config dir), b value+dir per pin (11 bits), c role-mapped 4, c role-mapped 5 | same-tick controls needed: max 4 (8080), histogram 1:13, 2:11, 3:7, 4:1 protocols; operand bits left 18 / 13 / 19 / 18; WAIT format needs 17 | **c, 5 controls + enable**: each control's role in config: pin value, pin direction, or direction of the whole OUT window. b loses the in-word WAIT target; a fails SWD/MDIO turnaround; c-4 has no margin for unseen buses |
| D16 | Pin space wrap (C1) | mod 32 (P24-P31 dead) vs mod 24 | hard rule "16 pins anywhere" fails for windows crossing P23 under mod 32 | **24 entries, mod 24**; bases 0-23 (24-31 illegal in assembler, reduced mod 24 in hardware) |
| D19 | JMP-pin base | separate base (PIO) vs pin conditions index the IN window | IN window spans 16 pins anywhere; no protocol needs a tested pin outside its IN window | **index IN window (4 bits)**; one base fewer |
| D18 | Reading output-only pins (C3) | read 0 vs read driven value | self-test / logic-analyser loopback without wiring | **driven value** (internal read-back) |
| D21 | Pin mode at run time (C5, R22) | CFG register vs nothing | 3 protocols, 2 families; cost = one CFG index | **CFG PINMODE** writes open-drain bits of the OUT-window pins |
| D20 | Stall state vs per-pin idle value (C6) | separate stall-state registers vs side-set-on-stall | D25 covers stalls; idle value is what an unowned pin drives | **idle value = pin with no running owner; stalls = side-set** |
| D17 | Owner muxes (C2) | 15 vs 16 + host sources | UART-host mode makes P23 a protocol pin and P17 host TX | **16 owner muxes (P5-P19, P23) + host source on P17, P23** (pin subsystem) |

## L3 Framing, edges, events
| ID | Scope | Options | Check | Winner |
|---|---|---|---|---|
| D10 | Event slots (R7, R18) | 1, 2, 4 latched slots | max simultaneous events per protocol = 2 (HDLC flag + abort, IPMB START/STOP + address, 10BASE-T SFD + carrier) | **2 slots (A, B)**, latched, sources: pin relation (edge of pin a while pin b at level; or both levels), any change in IN window, matcher 0/1, CRC 0/1 residue ok, coder bit-ready / stuff error, capture k, compare k |
| D04 | Condition space | 32 vs 64 entries, with invert | entries needed: always, 2 bit-tests, 12 register, 16 pin level, 16 pin edge, 8 flags, timer, X==Y, 4 shift/FIFO, 2 events = 63 | **6-bit condition + invert bit**, all from registered state (I3) |
| D27 | Pin edge semantics in JMP vs WAIT | latched edges per engine vs instantaneous | latched per-pin edges = 16 flops x 4 engines; event slots already latch what polled loops need | **instantaneous** (exact in WAIT, which checks every clock); polled loops use an event slot |

## L4 Shifting, FIFOs, data path
| ID | Scope | Options | Check | Winner |
|---|---|---|---|---|
| D06 | IN/OUT count field | 3-bit restricted set vs 5-bit 1-32 | counts in use: 2, 4, 6, 7, 8, 9, 11, 24, 29 (fields and lanes); restricted set misses 7, 9, 11, 24, 29 | **5 bits (1-32)**, full barrel shifter |
| D07 | FIFO behaviour | blocking only vs block/non-block + if-full/empty + join | non-blocking autopush required by full-duplex UART (D00); join doubles depth for one-way streams (LA, WS2812) | **block/noblock, iffull/ifempty, join TX or RX to 8** |
| D28 | Bit-reverse per IN/OUT | per-instruction bit vs MOV bit-reverse + shift direction config | ARINC label is the only mixed-order field; MOV reverse + ALU shr costs 2 instructions at 600 ticks per bit | **MOV bit-reverse only** (saves a 32-bit mux per shifter) |
| D29 | Execute-from-data (out exec) | yes vs no | PIO uses it for data-dependent delays and injected instructions; we have timer-from-data and host single-step | **no** (decode mux in the critical path avoided) |

## L5 Integrity
| ID | Scope | Winner |
|---|---|---|
| D32 | Helper interface | CRC fed by the attached engine's shift path (source OUT or IN bits, gated by CFG CRC_CTL); parity = width-1 CRC; result via CFG CRC_VAL; residue ok as event source. Line coder in the 1-bit pin path with **shift suppression**: on a stuff slot the OUT does not consume OSR and the IN does not shift ISR, so bit loops and CRCs stay unaware of stuffing; Manchester/BMC: OUT per half-symbol consumes one bit every two; RX clock recovery provides "bit ready" as an event. |

## L6 State, branching, loops
| ID | Scope | Options | Winner |
|---|---|---|---|
| D05 | Registers | 2, 4, 8 | **4** (measured in Phase 4: max live = 4 in full-duplex UART) |
| D23 | Decrement semantics | PIO (test, then decrement) vs decrement-then-test | **PIO** (familiar; programs verified) |
| D30 | Zero-overhead LOOP (PRU) | add vs wrap + fused JMP | **no LOOP**: wrap is free and a JMP x-- carries side-set/delay riders, so loop control rarely costs a tick |
| D12 | Bit-test conditions | none vs OSR next bit + ISR last bit | **add** (PRU QBBS lesson; WS2812, ACK/NACK, NRZI decisions in one instruction) |
| D11 | ALU ops | measured in Phase 4 | add, sub, and, or, xor, shl, shr (+1 reserved) |
| D33 | Flag addressing | REL bit per instruction vs per-engine FLAGXOR config | **FLAGXOR (3 bits)** applied to FLAG ops and flag conditions alike: same image runs on either engine pair |

## L7 Exceptions, timeouts, recovery
| ID | Scope | Winner |
|---|---|---|
| D15 | Illegal encodings | reserved opcode, reserved field value or nonzero reserved bit -> engine halts at that PC, STATUS.illegal set, error IRQ raised; host reads PC. Deterministic for GLS. |
| D34 | Deadlock recovery | blocking PULL/PUSH/WAIT never needs a reset: host STOP/STEP always works; WAIT escapes bound any wait; STATUS sticky flags: rx overflow, tx underflow (non-blocking pull on empty), stuff error, illegal, borrowed-SRAM conflict |
| D22 | LOAD/STORE timing | always 2 ticks (own or borrowed SRAM): deterministic timing over speed |
| D35 | Host preload | registers, OSR, ISR, timer writable by the host while the engine is stopped (constants without instructions, R26) |

## L8 Encoding and decode
| ID | Decision |
|---|---|
| D13 | Fixed fields for every opcode: [31:28] opcode, [27] side-set enable, [26:22] side-set, [21:18] delay. Riders decode in parallel with the opcode. JMP (0) and WAIT (1) share condition [17:11] and target [10:4]: op[3:1]==000 selects the branch format, one target input to next-PC. 11 opcodes, 5 reserved. |
| D14 | CFG special-register map (32 entries, 23 used) instead of more opcodes: run-time divider, timer, time base, captures, compares, pin mode, event config/status, CRC, matcher, coder, status, FIFO levels, shift control. |
