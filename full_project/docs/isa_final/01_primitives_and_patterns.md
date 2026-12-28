# 01 Primitive basis and pattern traceability

Inputs: research/decomposition (80 primitives, 134 protocols, R1-R27), 00_research_notes.md. Check: checks/traceability.py (output checks/traceability.out): PASS.

## 1. The basis: 12 orthogonal capabilities
Every protocol is a recipe of conversions between value, time and space (pin). The universal step is drive -> wait -> sample -> update -> branch. The minimal orthogonal basis that composes all 80 primitives:

| # | Capability | Converts | ISA construct (kind) | Why it cannot be built from the others |
|---|---|---|---|---|
| B1 | Pin write in the same tick as any action (value or direction, any group) | value -> space | side-set rider (I) + OUT/SET/MOV pins, pindirs (I) | 20 protocols have <= 4 ticks per pin event: a separate instruction per pin change does not fit |
| B2 | Pin read (level, edge, read-back of a driven pin) | space -> value | IN pins (I), pin conditions (I), any engine reads any pin (H) | sampling is the only input path |
| B3 | Fine time placement | time | delay rider 0-15 (I) | path balancing and in-bit placement without instructions |
| B4 | Time scale | time | 16.8 divider, writable at run time (H + CFG) | fractional rates (115200, I2S, IR carriers) and rate switch / learning |
| B5 | Time span | time | 32-bit timer: load, WAIT timer, timeout (I) | 72 protocols time intervals > 16 bits; loops of delays cost IMEM and resolution |
| B6 | Absolute time | event <-> time | 48-bit time base read, 4 capture, 2 compare (H + CFG) | 1-tick timestamping (PPS, IRIG) is impossible with polling |
| B7 | Wait on any condition, with timeout | space -> time | WAIT cond [timeout -> target] (I) | the step "wait" with recovery; clock-exact regardless of divider |
| B8 | Serialise / deserialise with auto refill | value <-> bitstream | OSR/ISR, IN/OUT counts 1-32, autopull/autopush (I + H) | 109/111 protocols shift; without auto refill every word costs instructions |
| B9 | Count, compare, compute | value | X/Y/Z/W, register conditions, ALU (I) | counters (129), classification, checksums, measurements |
| B10 | Sequence | control | JMP on 64 conditions, wrap, OUT PC dispatch (I + H) | branching on data (41), command dispatch (39) |
| B11 | Communicate | value / control | FIFOs, flags, host IRQ, LOAD/STORE data tables (I + H) | host link, multiple timelines, preloaded replies |
| B12 | Transform at line rate | value <-> waveform | CRC x2, line coder, matcher x2, per-pin OD/invert/filter (H) | per-bit work below 3 ticks per operation (class A/B: 20 protocols) |

B1-B11 are general (no protocol knowledge). B12 helpers are parameterised generic functions (polynomial, stuffing run length, half-bit length, pattern + mask), never protocol modes.

## 2. Traceability result
- 80 / 80 primitives map to constructs; 34 constructs; 0 unused constructs; 0 unknown references.
- Highest-leverage constructs (sum of protocol uses over mapped primitives): SIDE 376, SHIFT 366, CPIN 358, CREG 346, SETP 343, OUTP 292, INP 264.
- Only construct whose best primitive serves <= 3 protocols: PMODE (I2C Hs, I3C, eMMC: 2 families). Kept because it costs no opcode: it is a CFG special-register index writing the existing per-pin mode bits.
- Helpers: CRC (66 uses across parity + CRC), MATCH (106: preambles, delimiters, address filters, pin patterns), CODER (29; mandatory for the 3-tick Manchester/BMC cases: 10BASE-T, S/PDIF, AES3; optional for USB-LS / CAN, which also run in software).

Full table: checks/traceability.out.

## 3. Patterns that drive specific constructs (from 00-synthesis s6-s10)
| Pattern | Count | Construct it forces |
|---|---|---|
| Same-tick fusion (<= 4 ticks per pin event) | 20 | SIDE + DELAY riders on every instruction |
| Direction change at fixed bit positions | 24 | SIDE direction roles (incl. whole OUT window) |
| Edge wait on any input with fixed latency | 86 | WAIT + CPIN edge, clock-exact |
| Timeouts / idle detection | 42 / 21 | WAIT timeout via timer |
| Bit-to-time (two forms) | 26 | CREG next-OSR-bit + DELAY; OUT timer + WAIT timer |
| Pulse-width classification | 15 | TBASE read + ALU sub + REG<0 |
| Pin relations (START/STOP, SE0, CS abort) | 15 | EVT slots (latched) |
| Sliding pattern match | ~15 | MATCH on ISR every shift |
| Bounded stall | 16 | side-set applies during stalls; no separate stall-state hardware |
| Constants are data | 7 families | registers preloaded by host, SET imm 15 bits, data tables |
| Multiple timelines | 26 | constant-time loops (1 engine, proven) or engines + flags |
| Command dispatch | 39 | OUT PC |
