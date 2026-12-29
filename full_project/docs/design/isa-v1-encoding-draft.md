# ISA v1 encoding: DRAFT for review (19 Dec 2026)

Status: proposal, not frozen. Inputs: design/isa-inputs.md (constraints, bit budget s8.1, consistency check s10), prototypes/isa_v1 (full-duplex UART gate). Assumes pin space = 24 entries, windows wrap mod 24 (C1, pending approval).

## 1. The 32-bit word (same layout for every opcode)
```
 31    28 27  26      22 21    18 17                               0
+--------+---+----------+--------+----------------------------------+
| opcode | E | side-set |  delay |        operand (18 bits)         |
|   4    | 1 |    5     |    4   |   format depends on the opcode   |
+--------+---+----------+--------+----------------------------------+
```
- opcode: 11 used, 5 reserved. A reserved opcode halts the engine and raises an error IRQ (defined behaviour for GLS).
- E + side-set (scheme c, isa-inputs s8.1): E = 1 applies the 5 side-set bits this tick; E = 0 leaves the pins alone. Each bit drives a role set in engine config (s4). Applied on the instruction's first tick, even if the instruction stalls (PIO behaviour; stall state builds on it).
- delay: 0-15 extra ticks after the action completes. Longer timing uses the divider, the timer or delay-from-data (OUT delay).
- The riders sit at fixed positions for every opcode, so they decode in parallel with the opcode (good for the 10 ns next-PC budget).

## 2. Opcodes and operand formats (bits 17:0)
Common codes: REG (2 bits) 0 X, 1 Y, 2 Z, 3 W.

| Op | Name | Operand layout | Bits used | Serves |
|---|---|---|---|---|
| 0 | JMP | [17] inv, [16:11] cond, [10:4] target, [3:0] 0 | 14 | R5, R8 |
| 1 | WAIT | [17] inv, [16:11] cond, [10] timeout enable, [9:3] timeout target, [2] consume (clear flag/edge on wake), [1:0] 0 | 16 | R6, R7, R20 |
| 2 | IN | [17:15] src, [14:10] count (0 = 32), [9] bit-reverse, rest 0 | 9 | R4 |
| 3 | OUT | [17:14] dst, [13:9] count (0 = 32), [8] bit-reverse, rest 0 | 10 | R4, R9, R14 |
| 4 | PUSH/PULL | [17] 0 push / 1 pull, [16] block, [15] only-if-full / only-if-empty, rest 0 | 3 | R9, R23 |
| 5 | MOV | [17:15] dst, [14:12] src, [11:10] op (none, invert, bit-reverse, reserved), rest 0 | 8 | R4, R15 |
| 6 | SET | [17:15] dst, [14:0] immediate (0-32767) | 18 | constants |
| 7 | ALU | [17:16] dst REG, [15:14] A REG, [13:11] op, [10] B is immediate, [9:0] B (REG in [1:0], or imm 0-1023) | 18 | R15, T.MEAS, T.CLS |
| 8 | FLAG | [17:16] action (set, clear, raise host IRQ, reserved), [15:13] flag number, [12] relative to engine pair, rest 0 | 6 | R20, R24 |
| 9 | LOAD/STORE | [17] 0 load / 1 store, [16:15] data REG, [14:13] address REG, [12:6] offset (address = REG + offset, mod 128), [5:4] size (32, low 16, high 16), rest 0 | 14 | R25 |
| 10 | CFG | [17] 0 write special reg from REG / 1 read into REG, [16:15] REG, [14:10] special-register index (32), rest 0 | 8 | R11, R12, R13, R22 |
| 11-15 | reserved | | | |

Source/destination codes:
| Code | IN src | OUT dst (4 bits) | MOV dst | MOV src | SET dst |
|---|---|---|---|---|---|
| 0 | pins (IN window) | pins (OUT window) | pins | pins | pins (SET window) |
| 1-4 | X, Y, Z, W | X, Y, Z, W | X, Y, Z, W | X, Y, Z, W | X, Y, Z, W |
| 5 | null (zeros) | pindirs | pindirs | null | pindirs |
| 6 | ISR | PC (dispatcher: computed jump) | ISR | ISR | reserved |
| 7 | OSR | null (discard) | OSR | OSR | reserved |
| 8 | | delay (data-dependent duration) | | | |
| 9 | | timer | | | |
| 10-15 | | reserved | | | |

ALU ops: add, sub, and, or, xor, shl, shr, reserved. Result to a register only (registered), so no ALU output sits in the next-PC path.

## 3. Condition space (shared by JMP and WAIT): 6 bits + invert
| Code | Condition | Count | Notes |
|---|---|---|---|
| 0x00 | always | 1 | inv = never |
| 0x01-0x03 | reserved | 3 | |
| 0x04-0x07 | REG == 0 | 4 | |
| 0x08-0x0B | REG-- (true if REG != 0, then REG = REG - 1) | 4 | PIO semantics; in WAIT = countdown |
| 0x0C-0x0F | REG < 0 (bit 31) | 4 | threshold compares after ALU sub |
| 0x10-0x1F | pin p high, p = 0-15 in the IN window | 16 | inv = low |
| 0x20-0x2F | edge on pin p | 16 | rising; inv selects falling |
| 0x30-0x37 | flag f set | 8 | WAIT consume bit clears it |
| 0x38 | timer expired | 1 | |
| 0x39 | X == Y | 1 | 32-bit equality, shallow |
| 0x3A | OSR empty (shift count reached threshold) | 1 | |
| 0x3B | ISR full (threshold) | 1 | |
| 0x3C | TX FIFO not empty | 1 | non-blocking command check |
| 0x3D | RX FIFO full | 1 | |
| 0x3E | event A | 1 | config selects: condition-unit relation, matcher 0/1 hit, CRC ok, time compare |
| 0x3F | event B | 1 | same choices |
All conditions come from registered state or synchronised pins (isa-inputs s8.2).

## 4. Engine config the instruction relies on (not in the word)
IN, OUT, SET, side-set window bases (0-23) and counts (1-16; side-set 1-5); side-set role per bit (2 bits: value of pin base+i, direction of pin base+i, direction of the whole OUT window, reserved); shift direction for OSR and ISR; autopull/autopush enable + threshold + blocking/non-blocking; wrap top/bottom; event A/B source select; divider (16.8); attached helpers. Special registers for CFG: divider, timer, delay register, capture 0-3 (low/high), time-base now (low/high), compare 0-1, pin mode of window pins, helper results, status/error flags.

## 5. Checks
| Check | Result |
|---|---|
| Fits 32 bits, every format | yes; largest operand uses 18 of 18 (SET, ALU) |
| WAIT with timeout target in the word | yes (needs scheme c; scheme b would leave 13 bits) |
| 16-pin windows anywhere (hard rule) | pin indexes are 4-bit offsets into windows; bases 0-23 in config, mod 24 |
| Next-PC from registered state only | yes (s3) |
| PC / targets 7 bits (128 words) | yes |
| Full-duplex UART program (prototypes/isa_v1) | every instruction encodes: conds 0x05, 0x0B, 0x10, 0x3C, 0x09/0x0A; SET imm <= 11; delay <= 2 |
| SPI mode 0 loop (`out pins,1 side 0 [1]` / `in pins,1 side 1 [1]`) | encodes; side-set bit 0 role = value of SCK |
| Defined behaviour for GLS | reserved opcodes/codes: halt + error IRQ; reserved fields must be 0 (assembler enforces) |

## 6. Changes vs frozen docs this draft implies (need approval)
1. Side-set = 5 role-mapped controls (value or direction) instead of "5 pins AND their directions" (C4).
2. No separate JMP-pin base: pin conditions index the IN window (saves config; IN window reaches 16 pins).
3. Pin space mod 24 (C1).

## 7. Open in this draft
Delay 4 bits vs 3; immediate widths (SET 15, ALU 10); whether event A/B are enough slots; side-set during stall; the special-register list; byte-swap as the 4th MOV op.
