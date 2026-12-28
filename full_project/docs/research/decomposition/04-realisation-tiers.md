# Protocol decomposition: where each primitive should live (realisation tiers)

H = hardware datapath/pin path configured by registers. I = instruction-level mechanism (one instruction or field, one tick). P = program idiom (ordinary instructions, no dedicated hardware). S = system level (engine count, memories, host).
'Tight' = protocols whose software budget is < 10 ticks per operation (48 of 134).

| Code | Name | Tier | Used by | In tight protocols | Evidence / rationale |
|---|---|---|---|---|---|
| `P.DRV` | Drive level | I | 105 | 43 | Every instruction must be able to set pins (side-set) because 20 protocols have <= 4 ticks per pin event. |
| `P.OD` | Open-drain write | H | 24 | 3 | Open-drain = output-enable driven by data; a per-pin mode bit makes 'write 1' mean release. 24 protocols. |
| `P.DIR` | Direction change | I | 24 | 16 | Direction changes at fixed bit positions (SWD, MDIO, QSPI, cJTAG every 3rd clock) -> direction must be settable in the same instruction as data/clock. |
| `P.SMP` | Sample | I | 125 | 44 | Sampling is an instruction action; input path has a 2-flop synchroniser (hardware) with known latency. |
| `P.PAR` | Parallel lanes | H | 12 | 12 | Parallel lanes appear only in tight-budget protocols (12/12); shift width 1-8+ lanes per step is a datapath feature. |
| `P.CMP` | Complementary / multi-phase drive | I | 7 | 4 | Complementary drive = writing a multi-pin value (out/side-set to a pin group); no extra logic beyond pin mapping. |
| `P.INV` | Polarity inversion | H | 6 | 1 | Per-pin inversion bit in the crossbar; free in program terms. |
| `P.CLKO` | Clock output | I | 48 | 26 | Clock edges ride on instructions (side-set); 48 protocols, 26 of them tight. |
| `P.DE` | Transceiver enable | I | 14 | 2 | Transceiver enable = one more side-set pin; optional hardware auto-DE around a transmission. |
| `P.MODE` | Pin-mode switch | H | 3 | 3 | Pin mode (open-drain/push-pull) writable from the program mid-frame (I3C, Hs-mode, eMMC). |
| `P.SHR` | Shared pin, two timelines | H | 6 | 0 | Crossbar must allow several engines to read one pin while one drives (IPMB, LIN, K-line, J1708, J1850). |
| `T.DLY` | Fixed delay | I | 97 | 30 | Delay field in every instruction; 63% of bit times fit 8 bits, but intra-bit delays need only a few bits. |
| `T.RATE` | Bit-rate divider | H | 81 | 34 | Per-engine clock divider (81 protocols). |
| `T.FRAC` | Fractional rate | H | 15 | 7 | Fractional divider / NCO for 115200-type rates, I2S, S/PDIF, IR carrier, ISO7816 (15 protocols). |
| `T.WLV` | Wait for level | I | 30 | 12 | Wait-for-level instruction (30). |
| `T.WEDG` | Wait for edge | I | 86 | 20 | Wait-for-edge (86) needs an edge detector per input (hardware) and an instruction form. |
| `T.WPAT` | Wait for pin pattern | H | 15 | 6 | Condition unit: relation between 2+ pins or pin and value (START/STOP, SE0, value/mask trigger, any-of-N change). |
| `T.TOUT` | Timeout | I | 42 | 12 | Waits must accept a timeout and an error target (42). |
| `T.TS` | Timestamp | H | 22 | 6 | 1-tick-accurate capture of a free-running global counter on an input edge (22; resolution requirement = 1 tick). |
| `T.MEAS` | Measure interval | I | 30 | 9 | Measure = read/capture counter twice and subtract (30). |
| `T.SCHED` | Scheduled event | H | 15 | 5 | Compare against global time / cadence timer (15). |
| `T.IDLE` | Idle/gap detection | I | 21 | 5 | Idle detection = wait-for-edge with timeout taken as 'gap' (21); same mechanism as T.TOUT. |
| `T.LONG` | Long duration | H | 72 | 22 | Wide counter (>= 27 bits for the longest intervals) or prescaler; 72 protocols exceed 16 bits. |
| `T.FOLW` | Follow partner clock | I | 16 | 6 | Edge waits on a synchronised partner clock (16). |
| `T.ASYNC` | Start-edge sync + mid-bit sampling | P | 31 | 1 | Start-edge wait + half-bit delay; 31 protocols, only 1 tight -> program idiom. |
| `T.DPLL` | Clock recovery | H for tight / P otherwise | 11 | 7 | Clock recovery needed in hardware for USB, CAN, CAN FD, 10BASE-T, S/PDIF, AES3, 1553 (7 tight). |
| `T.DVAR` | Data-dependent duration (TX) | I | 26 | 3 | Delay chosen by data: either jump-on-shifted-bit with two delay constants or delay-from-register (26). |
| `T.CLS` | Duration classification (RX) | I | 15 | 2 | Compare measured value with thresholds held in registers (15). |
| `T.LRN` | Rate learning | I | 6 | 0 | Program writes a measured value into the clock divider (6). |
| `T.FILT` | Glitch filter / debounce | H | 7 | 1 | Per-input glitch filter / debounce (7) - also needed for I2C 50 ns spike rejection. |
| `T.RSW` | Rate switch mid-stream | I | 9 | 6 | Divider writable from the program mid-frame (9). |
| `T.KEEP` | Bounded stall / continuous stream | H | 16 | 9 | Configurable stall state: what the pins do when an engine stalls on FIFO (16 protocols cannot tolerate an arbitrary pause). |
| `B.SHO` | Shift out | I | 109 | 39 | Shift-out with automatic refill (109). |
| `B.SHI` | Shift in | I | 111 | 34 | Shift-in with automatic flush (111). |
| `B.ORD` | Bit order control | H | 95 | 26 | Shift direction per engine + bit-reverse on a field (ARINC label, mixed-order fields). |
| `B.CNT` | Count bits/bytes/loops | I | 129 | 46 | Loop counters / bit counters (129). |
| `B.NRZI` | NRZI | H for tight / P otherwise | 3 | 2 | Line-coder mode; hardware for USB (40 ticks/bit). |
| `B.MAN` | Manchester / bi-phase-L | H for tight / P otherwise | 7 | 1 | Line-coder mode; hardware for 10BASE-T (6 ticks/bit); program for DALI, RC-5, PSI5. |
| `B.BMC` | Biphase-mark / differential Manchester | H for tight / P otherwise | 3 | 2 | Line-coder mode; hardware for S/PDIF, AES3 (14.6 ticks per half-cell). |
| `B.RZ` | Return-to-zero / pulse-per-bit | P | 3 | 0 | 3 protocols, none tight. |
| `B.BLK` | Block code / table code | P | 3 | 0 | Table code via jump table or host (3, none tight). |
| `B.STF` | Bit stuffing | H for tight / P otherwise | 5 | 4 | Stuffing in hardware for USB, CAN, CAN FD; program for slow HDLC. |
| `B.ESC` | Byte stuffing / escaping | P | 1 | 0 | 1 protocol (PPP), byte-level compare. |
| `B.CAR` | Carrier modulation | P | 4 | 0 | Carrier from a second engine or PWM output gated by the data engine (4, none tight). |
| `B.RB` | Read-back compare | I | 16 | 3 | Read the pad while driving it (needs pad read-back, verify in gate-level sim) and branch on mismatch (16). |
| `B.MSYM` | Non-binary / special symbols | P | 22 | 5 | Special symbols are just different timing/pin sequences in program (22). |
| `B.PSEL` | Value selects pin | P | 2 | 0 | Value selects pin: output mapping or branch (2). |
| `I.PAR` | Parity | H | 33 | 5 | Parity = 1-bit CRC; reuse the CRC unit (33). |
| `I.CRC` | CRC | H | 33 | 15 | Programmable CRC unit in the shift path (33, 15 tight). |
| `I.SUM` | Arithmetic checksum | P | 11 | 0 | Byte sums: ALU add (11, none tight). |
| `I.XOR` | XOR checksum | P | 6 | 0 | XOR checksums: ALU xor (6, none tight). |
| `I.CPL` | Complement / redundancy check | P | 6 | 3 | Complement checks: ALU (6). |
| `F.STB` | Start bit | P | 37 | 3 | Program idiom (37). |
| `F.STP` | Stop bit / guard time | P | 34 | 3 | Program idiom (34). |
| `F.COND` | Bus condition by pin relation | I | 17 | 5 | Uses the condition unit (T.WPAT) - START/STOP must be watched while shifting (17). |
| `F.BRK` | Break | P | 9 | 0 | Long low + measurement (9). |
| `F.PRE` | Preamble / sync pattern / delimiter word | H for tight / P otherwise | 52 | 19 | Sliding pattern match on the raw stream for HDLC flags, E1 FAS, USB SYNC, SFD; program compare elsewhere (52). |
| `F.RST` | Reset / init / latch pulse | P | 20 | 7 | Program idiom (20). |
| `F.CS` | Select / strobe / latch line | I | 18 | 16 | Strobe/select via side-set (18). |
| `F.LEN` | Length field | P | 9 | 3 | Counter loaded from a field (9). |
| `F.TERM` | Terminator / end symbol | P | 17 | 6 | Compare (17). |
| `F.GAP` | Gap-delimited | I | 15 | 1 | Same as T.IDLE (15). |
| `F.FIX` | Fixed length | P | 17 | 5 | Counter (17). |
| `F.HIER` | Multi-level framing | P | 12 | 5 | Nested counters (12). |
| `C.BR` | Branch on received data | I | 41 | 13 | Conditional jump on received data / pin (41). |
| `C.ADR` | Address / ID filter | I | 22 | 3 | Compare register with received field (22). |
| `C.TURN` | Ownership turnaround | P | 33 | 11 | Ordering of direction changes (33). |
| `C.RESP` | Response deadline | S | 20 | 6 | Autonomous reply from preloaded data; deadline 120-12000 ticks for 20 protocols. |
| `C.INBIT` | In-bit response | P | 8 | 3 | Inside-bit reaction in program; must fit the bit budget (8). |
| `C.HS` | Ready/busy handshake | I | 22 | 9 | Wait on partner level (22). |
| `C.ARB` | Arbitration / collision handling | P | 14 | 3 | Read-back + branch (14). |
| `C.SEQ` | Scripted multi-step sequence | S | 32 | 18 | Host-level scripts (32). |
| `C.CMD` | Host command transaction | I | 39 | 16 | Computed jump from command word (39). |
| `C.IRQ` | Notify host | I | 25 | 10 | Raise host interrupt / status (25). |
| `C.MENG` | Multiple timelines | S | 26 | 11 | Number of engines + inter-engine flags (26 need >= 2 timelines). |
| `D.FIFO` | Stream via FIFO | H | 134 | 48 | TX/RX FIFOs per engine (134). |
| `D.BUF` | On-chip buffer | S | 19 | 15 | Shared SRAM buffer for frames/tables (19). |
| `D.PRL` | Pre-loaded response | S | 12 | 3 | FIFO/buffer preloaded by host before the partner asks (12). |
| `D.LUT` | Lookup table | I | 7 | 2 | Jump table or small table read (7). |
| `D.ARITH` | Arithmetic / compare | I | 20 | 9 | Add/subtract/compare on registers and timestamps (20). |

## Tier totals

| Tier | Primitives |
|---|---|
| H | 23 |
| I | 31 |
| P | 21 |
| S | 5 |

('H for tight / P otherwise' counted under H.)
