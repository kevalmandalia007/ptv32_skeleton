# Protocol decomposition sheets, IDs 69-102

Codes are defined in 01-vocabulary.md. Ticks are 60 MHz ticks (16.67 ns).


## 69. MIDI

| Field | Value |
|---|---|
| Catalogue | Audio; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | TX+RX |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | FULL |
| Value carried by | value->level |
| Budget | 1920 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 1920.0, software 960.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1920 ticks (11 bits) |
| Framing | 31 250 baud 8N1 current loop (opto input); status bytes >= 0x80, data bytes < 0x80; running status; real-time bytes may interleave; SysEx F0..F7 |
| Integrity | none |
| Hierarchy | bit -> byte -> message |
| Micro-sequence | UART. |
| Primitives (14) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.STB` `F.STP` `C.MENG` `D.FIFO` |
| Bricks | K03 Async character, K18 Multiple timelines |
| Engine vs host | engine: UART. host: messages. |
| Notes | - |

## 70. Modbus RTU

| Field | Value |
|---|---|
| Catalogue | Industrial; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Master and slave |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 521 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 521.0, software 173.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 210000 ticks (18 bits) |
| Framing | frames separated by >= 3.5 char silence, inter-char gap <= 1.5 char (fixed 1.75 ms / 0.75 ms above 19200); addr \| func \| data \| CRC16 (low byte first); 8E1 default |
| Integrity | CRC-16/MODBUS |
| Hierarchy | bit -> char -> frame (gap-delimited) -> request/response |
| Micro-sequence | TX: DE \| chars \| DE off. RX: chars, after each char restart IDLE timer; IDLE >= 3.5 char -> frame end; check CRC; ADR filter. |
| Primitives (22) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.IDLE` `T.LONG` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `I.PAR` `F.GAP` `F.STB` `F.STP` `C.ADR` `C.IRQ` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K20 Long-interval timing |
| Engine vs host | engine: UART + gap timer + CRC. host: function codes. |
| Notes | Frame delimitation by silence -> idle timer restarted by every character. |

## 71. Modbus ASCII

| Field | Value |
|---|---|
| Catalogue | Industrial; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Master and slave |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 521 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 521.0, software 173.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 50000 ticks (16 bits) |
| Framing | 7E1; ':' + hex ASCII addr/func/data + LRC + CR LF |
| Integrity | LRC (two's complement of byte sum) |
| Hierarchy | bit -> char -> frame |
| Micro-sequence | UART + ':' start match + CRLF end + LRC (host or engine). |
| Primitives (19) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `I.SUM` `F.PRE` `F.STB` `F.STP` `F.TERM` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate |
| Engine vs host | engine: UART. host: hex/LRC. |
| Notes | - |

## 72. BACnet MS/TP

| Field | Value |
|---|---|
| Catalogue | Industrial; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Node |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP MMASTER |
| Value carried by | value->level |
| Budget | 521 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 521.0, software 173.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 600000 ticks (10000.00 us) |
| Longest interval | 30000000 ticks (25 bits) |
| Framing | preamble 0x55 0xFF \| type \| dest \| src \| length (2B) \| header CRC-8 \| [data \| data CRC-16]; token passing with timers (Tno_token 500 ms, Treply 255 ms, Tusage 20 ms, Tslot 10 ms) |
| Integrity | header CRC-8 (x^8+x^7+1), data CRC-16 |
| Hierarchy | bit -> byte -> frame -> token ring |
| Micro-sequence | UART + preamble match + header CRC + length + data CRC; token timers; DE control. |
| Primitives (24) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.IDLE` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.LEN` `F.PRE` `F.STB` `F.STP` `C.ADR` `C.ARB` `C.RESP` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K14 Autonomous target response, K15 Arbitration / read-back, K20 Long-interval timing |
| Engine vs host | engine: framing, CRCs, token timing. host: APDUs. |
| Notes | - |

## 73. OSDP (access control)

| Field | Value |
|---|---|
| Catalogue | Security; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Control panel or reader |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 6250 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 6250.0, software 2083.33 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 12000000 ticks (24 bits) |
| Framing | [0xFF] 0x53 SOM \| ADDR \| LEN (2B LE) \| CTRL \| [SCB] \| CMD/REPLY \| DATA \| [MAC] \| CRC-16 LE or checksum |
| Integrity | CRC-16 poly 0x1021 init 0x1D0F (verified) |
| Hierarchy | bit -> byte -> packet -> command/reply |
| Micro-sequence | UART + SOM match + LEN + CRC; DE turnaround. |
| Primitives (22) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `I.SUM` `F.LEN` `F.PRE` `F.STB` `F.STP` `C.ADR` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K20 Long-interval timing |
| Engine vs host | engine: framing + CRC. host: secure channel. |
| Notes | - |

## 74. IrDA SIR

| Field | Value |
|---|---|
| Catalogue | Optical; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | TX+RX |
| Timing reference | ASYNC |
| Symbol code | NRZ RZ |
| Electrical mode | PP IN |
| Interaction | HALF |
| Value carried by | value->level, value->pulse presence |
| Budget | 521 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 260.5, software 173.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 50000 ticks (16 bits) |
| Framing | UART framing; 0 bit = IR pulse of 3/16 bit-time (or 1.63 us); 1 bit = no pulse |
| Integrity | parity optional |
| Hierarchy | as UART |
| Micro-sequence | TX: per 0 bit DRV pulse 3/16 Tb then idle. RX: pulse present in bit -> 0 (stretch). |
| Primitives (14) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.RZ` `B.SHI` `B.SHO` `F.STB` `F.STP` `D.FIFO` |
| Bricks | K03 Async character |
| Engine vs host | engine: pulse shaping + UART. host: data. |
| Notes | - |

## 75. ISO 7816-3 smart card (T=0 / T=1)

| Field | Value |
|---|---|
| Catalogue | Security; fit Tight; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Reader |
| Timing reference | OWN ASYNC |
| Symbol code | NRZ |
| Electrical mode | PP OD TA |
| Interaction | HALF INBIT |
| Value carried by | value->level |
| Budget | 5952 ticks/unit; 1 pin events; 2 data ops; 1 branches -> pin 5952.0, software 1984.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 5952 ticks (99.20 us) |
| Longest interval | 2400000 ticks (22 bits) |
| Framing | CLK 1-5 MHz from reader; ETU = F/D clocks (372 initially); char = start + 8 data + even parity, guard >= 2 ETU; receiver signals parity error by pulling I/O low at 10.5 ETU; ATR within 400-40000 clocks after RST; TS 3B/3F convention; PPS rate change; T=0/T=1 |
| Integrity | even parity per char with retransmission; T=1 LRC/CRC |
| Hierarchy | clock -> ETU bit -> char -> TPDU/block -> APDU |
| Micro-sequence | CLK continuous (second timeline) \| RST sequence \| RX ATR chars (TOUT window) \| TX: chars; after parity SMP I/O at 10.5 ETU: low = error -> retransmit \| RX: on parity error pull I/O low 1-2 ETU (in-character). |
| Primitives (30) | `P.CLKO` `P.DIR` `P.DRV` `P.INV` `P.OD` `P.SMP` `T.ASYNC` `T.DLY` `T.LONG` `T.RATE` `T.RSW` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `I.PAR` `I.SUM` `F.RST` `F.STB` `F.STP` `C.BR` `C.CMD` `C.INBIT` `C.MENG` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K03 Async character, K04 Open-drain bit with feedback, K05 Line turnaround, K10 Integrity accumulator, K16 Host command transaction, K18 Multiple timelines, K19 Mid-stream rate/mode switch, K20 Long-interval timing |
| Engine vs host | engine: clock, ETU timing, error signalling. host: ATR parsing, APDUs. |
| Notes | Card clock runs continuously while the data engine works -> clock generator as separate timeline/hardware divider. Bit time counted in card clocks. |

## 76. S.BUS (RC receivers)

| Field | Value |
|---|---|
| Catalogue | Hobby; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Receive |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 600 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 600.0, software 200.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 600000 ticks (20 bits) |
| Framing | 100 000 baud 8E2 inverted; 25-byte frame 0x0F \| 22 bytes = 16 x 11-bit channels \| flags \| 0x00; frames every 7 or 14 ms (gap-delimited) |
| Integrity | even parity |
| Hierarchy | bit -> byte -> frame -> channels |
| Micro-sequence | INV RX UART \| IDLE gap -> frame start \| 25 bytes. |
| Primitives (18) | `P.INV` `P.SMP` `T.ASYNC` `T.DLY` `T.IDLE` `T.LONG` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `I.PAR` `F.FIX` `F.GAP` `F.PRE` `F.STB` `F.STP` `D.FIFO` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K20 Long-interval timing |
| Engine vs host | engine: inverted UART + gap sync. host: 11-bit unpacking. |
| Notes | - |

## 77. SDI-12

| Field | Value |
|---|---|
| Catalogue | Industrial; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Data recorder |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | TA |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 50000 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 50000.0, software 16666.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 900000 ticks (20 bits) |
| Framing | 1200 baud 7E1, inverted logic, single line; break >= 12 ms spacing, marking 8.33 ms, then ASCII command 'a...!'; sensor responds within 15 ms; CRLF |
| Integrity | even parity; optional CRC-16 encoded as 3 ASCII chars |
| Hierarchy | bit -> char -> command/response -> measurement |
| Micro-sequence | DRV break 12 ms (LONG) \| mark 8.33 ms \| TX command \| DIR in \| RX response (TOUT 15 ms) \| DIR out. |
| Primitives (22) | `P.DIR` `P.DRV` `P.INV` `P.SMP` `T.ASYNC` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.BRK` `F.STB` `F.STP` `F.TERM` `C.CMD` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: break + half-duplex UART. host: ASCII. |
| Notes | - |

## 78. J1708 / J1587

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Node |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MMASTER |
| Value carried by | value->level |
| Budget | 6250 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 6250.0, software 2083.33 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 150000 ticks (18 bits) |
| Framing | 9600 8N1; MID \| data \| checksum (2's complement sum), <= 21 bytes; bus idle >= 10 + 2 x priority bit-times before TX; inter-char <= 2 bit-times; collision detect by echo |
| Integrity | two's complement checksum |
| Hierarchy | bit -> byte -> message |
| Micro-sequence | WLV idle for (10+2p) bit-times (IDLE) \| TX with read-back of each char (RB) -> collision: stop, back off \| RX: IDLE > 2 bit-times = message end. |
| Primitives (21) | `P.DE` `P.DRV` `P.SHR` `P.SMP` `T.ASYNC` `T.DLY` `T.IDLE` `T.LONG` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.SUM` `F.GAP` `F.STB` `F.STP` `C.ARB` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K15 Arbitration / read-back, K20 Long-interval timing |
| Engine vs host | engine: access timing, collision. host: J1587 parameters. |
| Notes | - |

## 79. K-Line (ISO 9141 / 14230)

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Tester |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 5769 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 5769.0, software 1923.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 12000000 ticks (24 bits) |
| Framing | 10 400 baud 8N1 single wire; 5-baud init (address at 5 bit/s, ECU sync 0x55 + keywords, inverted echoes) or fast init (25 ms low / 25 ms high + StartCommunication); KWP2000 header/len/checksum; inter-byte timing P1-P4 |
| Integrity | 8-bit sum checksum; inverted-byte echoes |
| Hierarchy | bit -> byte -> message -> diagnostic session |
| Micro-sequence | 5-baud: TX 0x33 at 5 baud (RSW, 200 ms bits) \| RX 0x55 (learn rate) \| KW1 KW2 \| TX ~KW2 \| RX ~addr. fast: DRV low 25 ms \| high 25 ms \| TX request. Own TX echoes on RX -> discard/verify. |
| Primitives (26) | `P.DRV` `P.SHR` `P.SMP` `T.ASYNC` `T.DLY` `T.LONG` `T.LRN` `T.RATE` `T.RSW` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.CPL` `I.SUM` `F.BRK` `F.RST` `F.STB` `F.STP` `C.BR` `C.CMD` `C.SEQ` `D.FIFO` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K15 Arbitration / read-back, K16 Host command transaction, K19 Mid-stream rate/mode switch, K20 Long-interval timing |
| Engine vs host | engine: init waveforms, UART, timing. host: services. |
| Notes | Rate switch from 5 baud to 10400 inside one session; very long bit (12M ticks). |

## 80. KNX TP1

| Field | Value |
|---|---|
| Catalogue | Building; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Node |
| Timing reference | ASYNC |
| Symbol code | RZ |
| Electrical mode | XCVR |
| Interaction | HALF MMASTER |
| Value carried by | value->pulse presence |
| Budget | 6250 ticks/unit; 2 pin events; 2 data ops; 0 branches -> pin 3125.0, software 1562.50 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 93750 ticks (1562.50 us) |
| Longest interval | 312500 ticks (19 bits) |
| Framing | 9600 bit/s; char = start + 8 data + even parity + stop; logic 0 = 35 us active pulse; 1 = idle; telegram: control \| src \| dst \| len \| TPCI/APCI \| data \| NOT-XOR checksum; ACK/NAK/BUSY 15 bit-times after; CSMA/CA bitwise (0 dominant), wait 50 bit-times idle |
| Integrity | even parity per char, NOT-XOR checksum |
| Hierarchy | bit -> char -> telegram -> ACK |
| Micro-sequence | TX: per 0 bit DRV pulse 35 us \| per bit RB (collision -> stop) \| RX: pulse in bit -> 0 \| after telegram, send ACK 15 bit-times later (RESP). |
| Primitives (24) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.IDLE` `T.LONG` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.RB` `B.RZ` `B.SHI` `B.SHO` `I.PAR` `I.XOR` `F.GAP` `F.STB` `F.STP` `C.ADR` `C.ARB` `C.RESP` `D.FIFO` `D.PRL` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K14 Autonomous target response, K15 Arbitration / read-back, K20 Long-interval timing |
| Engine vs host | engine: pulse code, arbitration, ACK. host: application layer. |
| Notes | Often a TP-UART transceiver removes the bit level; bit-level variant shown. |

## 81. M-Bus (meter bus)

| Field | Value |
|---|---|
| Catalogue | Metering; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Master |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 25000 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 25000.0, software 8333.33 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1000000 ticks (20 bits) |
| Framing | 2400 baud 8E1 via transceiver; single char E5 \| short 10 C A CS 16 \| long 68 L L 68 C A CI data CS 16 |
| Integrity | even parity; CS = byte sum |
| Hierarchy | bit -> char -> frame -> REQ/RSP |
| Micro-sequence | UART + start-byte dispatch (BR on first byte) + L field + sum + 0x16. |
| Primitives (22) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `I.SUM` `F.LEN` `F.PRE` `F.STB` `F.STP` `F.TERM` `C.ADR` `C.BR` `D.FIFO` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K20 Long-interval timing |
| Engine vs host | engine: UART (+framing). host: data records. |
| Notes | - |

## 82. HART (via modem IC)

| Field | Value |
|---|---|
| Catalogue | Industrial; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Master |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 50000 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 50000.0, software 16666.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 30000000 ticks (25 bits) |
| Framing | Bell-202 FSK via modem: UART 1200 8O1 + RTS + carrier detect; preamble 0xFF x5-20 \| delimiter \| address 1/5 B \| command \| byte count \| [status 2B] \| data \| XOR checksum |
| Integrity | odd parity; XOR checksum |
| Hierarchy | bit -> char -> frame -> command |
| Micro-sequence | DRV RTS \| DLY \| TX preambles + frame \| release RTS \| WLV CD \| RX. |
| Primitives (23) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `I.XOR` `F.LEN` `F.PRE` `F.STB` `F.STP` `C.ADR` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K20 Long-interval timing |
| Engine vs host | engine: UART + RTS/CD. host: commands. |
| Notes | - |

## 83. IO-Link (COM3)

| Field | Value |
|---|---|
| Catalogue | Industrial; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Master |
| Timing reference | ASYNC ABS |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 260 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 260.0, software 86.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 2600 ticks (43.33 us) |
| Longest interval | 480000 ticks (19 bits) |
| Framing | COM3 230.4k (COM2 38.4k, COM1 4.8k) 8E1 via transceiver; wake-up request ~80 us; M-sequence: MC \| CKT \| [PD/OD] -> device reply [PD/OD] \| CKS; 6-bit compressed XOR checksum seed 0x52; cyclic exchange at MinCycleTime |
| Integrity | even parity; 6-bit checksum (verified) |
| Hierarchy | bit -> octet -> M-sequence -> cycle |
| Micro-sequence | WURQ: DRV pulse 80 us \| try COM3/2/1 (RSW) \| cyclic: T.SCHED cycle \| TX MC CKT \| DE off \| RX reply within T_A (TOUT) \| checksum. |
| Primitives (25) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.LONG` `T.RATE` `T.RSW` `T.SCHED` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `I.XOR` `F.RST` `F.STB` `F.STP` `C.RESP` `C.SEQ` `C.TURN` `D.FIFO` `D.LUT` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K19 Mid-stream rate/mode switch, K20 Long-interval timing, K22 Scheduled / absolute-time output |
| Engine vs host | engine: wake-up, cycle timing, checksum. host: parameters. |
| Notes | Checksum = XOR + bit compression (custom combine) -> generic XOR-fold helper or host. |

## 84. Profibus DP (1.5 Mbit/s)

| Field | Value |
|---|---|
| Catalogue | Industrial; fit Tight; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Master (and slave) |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP MMASTER |
| Value carried by | value->level |
| Budget | 40 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 40.0, software 13.33 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 440 ticks (7.33 us) |
| Longest interval | 1320 ticks (11 bits) |
| Framing | 1.5 Mbaud 8E1; sync time >= 33 bit idle before request; SD1 10 \| SD2 68 LE LEr 68 \| SD3 A2 \| SD4 DC token \| SC E5; FCS = byte sum; ED 16; slave response after tSDR 11-60 bit-times |
| Integrity | even parity; byte-sum FCS |
| Hierarchy | bit -> char -> telegram -> DP state machine |
| Micro-sequence | WLV idle 33 bits (IDLE) \| TX telegram \| DE off \| RX response (start within tSDR) ; slave role: auto-respond within 11 bit-times. |
| Primitives (27) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.IDLE` `T.RATE` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `I.SUM` `F.LEN` `F.PRE` `F.STB` `F.STP` `F.TERM` `C.ADR` `C.ARB` `C.BR` `C.RESP` `C.TURN` `D.FIFO` `D.PRL` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K14 Autonomous target response, K15 Arbitration / read-back |
| Engine vs host | engine: telegram framing, timing. host: DP state machine. |
| Notes | Slave role reply deadline 11 bit-times = 440 ticks -> autonomous response. |

## 85. PPP in HDLC-like framing (async)

| Field | Value |
|---|---|
| Catalogue | Networking; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Peer |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | FULL |
| Value carried by | value->level |
| Budget | 521 ticks/unit; 1 pin events; 3 data ops; 1 branches -> pin 521.0, software 130.25 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 50000 ticks (16 bits) |
| Framing | UART; flag 0x7E; escape 0x7D + (byte ^ 0x20) for 0x7E, 0x7D and ACCM bytes; addr FF, ctrl 03, protocol, info, FCS-16/32 |
| Integrity | FCS-16 (CRC-16/IBM-SDLC) or FCS-32 |
| Hierarchy | bit -> char -> (un)escaped byte -> frame |
| Micro-sequence | RX: UART \| 0x7E -> frame boundary \| 0x7D -> next ^ 0x20 \| CRC over unescaped bytes. TX: escape as needed. |
| Primitives (19) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.WEDG` `B.CNT` `B.ESC` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.PRE` `F.STB` `F.STP` `F.TERM` `C.MENG` `D.FIFO` `D.LUT` |
| Bricks | K03 Async character, K09 Stuffing / escaping, K10 Integrity accumulator, K11 Delimiter detect/generate, K18 Multiple timelines |
| Engine vs host | engine: escaping + FCS. host: PPP. |
| Notes | Byte stuffing needs compare + conditional insert per byte. |

## 86. HDLC / SDLC (synchronous)

| Field | Value |
|---|---|
| Catalogue | Networking; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Peer |
| Timing reference | FOLLOW OWN |
| Symbol code | NRZ NRZI |
| Electrical mode | PP IN |
| Interaction | FULL |
| Value carried by | value->level, value->transition |
| Budget | 60 ticks/unit; 1 pin events; 3 data ops; 1 branches -> pin 60.0, software 15.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | clocked (RXC/TXC from modem, or our own); flags 0x7E; zero insertion after five 1s; abort = 7+ ones; FCS-16; LSB first; idle flags/marks |
| Integrity | FCS-16 (CRC-16/IBM-SDLC) or CRC-32 |
| Hierarchy | bit -> (destuffed) byte -> frame |
| Micro-sequence | RX: x{ WEDG RXC \| SMP -> NRZI decode \| flag detect on raw stream (01111110) \| destuff \| SHI \| CRC }. TX: SHO \| stuff after 5 ones \| NRZI \| DRV on TXC. |
| Primitives (18) | `P.CLKO` `P.DRV` `P.SMP` `T.FOLW` `T.RATE` `T.WEDG` `B.CNT` `B.NRZI` `B.ORD` `B.SHI` `B.SHO` `B.STF` `I.CRC` `F.PRE` `F.TERM` `C.MENG` `D.BUF` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K08 Self-clocked line code, K09 Stuffing / escaping, K10 Integrity accumulator, K11 Delimiter detect/generate, K18 Multiple timelines |
| Engine vs host | engine: stuffing, flags, CRC. host: frames. |
| Notes | Pattern detection must run on the raw (stuffed) stream while data path sees destuffed bits. |

## 87. Wiegand

| Field | Value |
|---|---|
| Catalogue | Security; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Reader side (receive) or card side (send) |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | IN PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration, value->pin/lane |
| Budget | 3000 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 1500.0, software 1000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1500000 ticks (21 bits) |
| Framing | two lines D0/D1 idle high; bit 0 = pulse on D0, bit 1 = pulse on D1 (20-100 us); interval 0.2-20 ms; frame ends after ~25 ms silence; 26-bit format with even/odd parity |
| Integrity | even + odd parity over halves |
| Hierarchy | pulse -> bit -> card number |
| Micro-sequence | RX: WPAT (D0 low OR D1 low) \| which line -> bit (PSEL) \| SHI \| IDLE > 25 ms -> frame end. TX: pulse the line chosen by the bit. |
| Primitives (14) | `P.DRV` `P.SMP` `T.DLY` `T.IDLE` `T.LONG` `T.WEDG` `T.WPAT` `B.CNT` `B.PSEL` `B.SHI` `B.SHO` `I.PAR` `F.GAP` `D.FIFO` |
| Bricks | K10 Integrity accumulator, K11 Delimiter detect/generate, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive |
| Engine vs host | engine: pulses, gap. host: format. |
| Notes | Value carried by which pin pulses (spatial code). |

## 88. WS2812B / SK6812 LEDs

| Field | Value |
|---|---|
| Catalogue | LEDs; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Controller |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 75 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 37.5, software 25.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 18000 ticks (15 bits) |
| Framing | 800 kbit/s: 0 = 0.40 us high + 0.85 us low, 1 = 0.80 us high + 0.45 us low (+-150 ns); 24 bits GRB (32 for RGBW) MSB first per LED; latch = low >= 280 us |
| Integrity | none |
| Hierarchy | bit -> LED colour -> chain frame |
| Micro-sequence | x(bits){ DRV 1 \| DLY T0H (24 ticks) \| DRV bit (stays 1 for a 1) \| DLY T1H-T0H (24) \| DRV 0 \| DLY rest (27) } \| DLY 300 us latch. |
| Primitives (9) | `P.DRV` `T.DLY` `T.DVAR` `T.KEEP` `B.CNT` `B.ORD` `B.SHO` `F.RST` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K17 No-underrun stream |
| Engine vs host | engine: bits. host: colours. |
| Notes | Canonical bit->time conversion (3 instructions per bit in PIO). A pause > ~50 us mid-frame latches early -> underrun must not happen (preload frame or stall-safe design). |

## 89. WS2811 LEDs (400 kHz)

| Field | Value |
|---|---|
| Catalogue | LEDs; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Controller |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 150 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 75.0, software 50.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 18000 ticks (15 bits) |
| Framing | 400 kbit/s: 0 = 0.5 us high + 2.0 us low, 1 = 1.2 us high + 1.3 us low; RGB order |
| Integrity | none |
| Hierarchy | as WS2812 |
| Micro-sequence | as WS2812 with different constants. |
| Primitives (9) | `P.DRV` `T.DLY` `T.DVAR` `T.KEEP` `B.CNT` `B.ORD` `B.SHO` `F.RST` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K17 No-underrun stream |
| Engine vs host | as WS2812 |
| Notes | - |

## 90. APA102 / SK9822 LEDs

| Field | Value |
|---|---|
| Catalogue | LEDs; fit Tight; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.33 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | clock + data; start frame 32 x 0; per LED 111 + 5-bit brightness + B G R; end frame >= n/2 clock edges (SK9822: extra 32-bit zero frame) |
| Integrity | none |
| Hierarchy | bit -> LED frame -> chain |
| Micro-sequence | SPI-like shift out of words with constant headers. |
| Primitives (10) | `P.CLKO` `P.DRV` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHO` `F.PRE` `F.TERM` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K11 Delimiter detect/generate |
| Engine vs host | engine: shift. host: frames. |
| Notes | - |

## 91. HUB75 RGB LED matrix

| Field | Value |
|---|---|
| Catalogue | LEDs; fit Tight; problem statement —; HFT relevance 1; pins 14 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | PAR |
| Electrical mode | PP PARB |
| Interaction | SIMPLEX |
| Value carried by | value->duration, value->pin/lane |
| Budget | 8 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 4.0, software 2.67 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 600000 ticks (20 bits) |
| Framing | per row pair: shift W pixels x 6 colour bits (R1G1B1R2G2B2) on CLK, OE high, set row address (A-E), LAT pulse, OE low for 2^k units (bit-plane k); scan all rows per plane |
| Integrity | none |
| Hierarchy | pixel -> row -> bit-plane -> frame |
| Micro-sequence | x(W){ DRV RGB6=SHO(6), CLK low \| CLK high } \| OE high \| DRV address \| LAT pulse \| OE low DLY plane_time (DVAR) ; repeat rows, planes (T.KEEP refresh). |
| Primitives (14) | `P.CLKO` `P.DRV` `P.PAR` `T.DLY` `T.DVAR` `T.KEEP` `T.LONG` `T.RATE` `B.CNT` `B.SHO` `F.CS` `C.MENG` `D.BUF` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K06 Duration-coded transmit, K13 Parallel lanes, K17 No-underrun stream, K18 Multiple timelines, K20 Long-interval timing |
| Engine vs host | engine: scan. host: image. |
| Notes | OE on-time overlaps shifting of the next row -> two timelines (or hardware PWM on OE). Frame buffer on chip. |

## 92. DHT11 / DHT22 sensors

| Field | Value |
|---|---|
| Catalogue | Sensors; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Controller |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | OD |
| Interaction | HALF |
| Value carried by | value->duration |
| Budget | 4200 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 2100.0, software 1050.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1080000 ticks (21 bits) |
| Framing | host start: low >= 18 ms (DHT11) / >= 1 ms (DHT22), release; sensor: low 80 us, high 80 us; 40 bits: 50 us low + high 26-28 us (0) or 70 us (1); checksum byte |
| Integrity | 8-bit sum checksum |
| Hierarchy | bit -> byte -> reading |
| Micro-sequence | OD low LONG \| release \| WLV low \| WLV high \| WLV low \| x(40){ WEDG rise \| DLY 40 us \| SMP -> SHI (high still = 1) \| WEDG fall }. |
| Primitives (13) | `P.OD` `P.SMP` `T.DLY` `T.LONG` `T.TOUT` `T.WEDG` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `I.SUM` `F.RST` `D.FIFO` |
| Bricks | K04 Open-drain bit with feedback, K10 Integrity accumulator, K20 Long-interval timing |
| Engine vs host | engine: decode. host: values. |
| Notes | Two-width code decoded as 'edge-synchronised delayed sample' (no measurement needed). |

## 93. HX711 load-cell ADC

| Field | Value |
|---|---|
| Catalogue | Sensors; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 30.0, software 20.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 3600 ticks (12 bits) |
| Framing | DOUT low = ready; 24 PD_SCK pulses MSB first two's complement; 1-3 extra pulses select next gain/channel; PD_SCK high > 60 us = power down |
| Integrity | none |
| Hierarchy | bit -> 24-bit sample |
| Micro-sequence | WLV DOUT low \| x(24){ CLK high \| DLY \| SMP -> SHI \| CLK low } \| x(k){ CLK pulse }. |
| Primitives (11) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.KEEP` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `C.HS` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K17 No-underrun stream |
| Engine vs host | engine: read. host: scaling. |
| Notes | Clock-high must stay < 50 us -> a stall must happen with clock low (stall-state). |

## 94. TM1637 / TM1638 display drivers

| Field | Value |
|---|---|
| Catalogue | Displays; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD PP TA |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 120 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 30.0, software 24.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | TM1637: I2C-like START/STOP, LSB first, ACK on 9th clock, no address; TM1638: STB-framed 3-wire, LSB first, data on rising, key read with DIO direction change |
| Integrity | none |
| Hierarchy | bit -> byte -> command |
| Micro-sequence | as I2C controller with LSB first; TM1638 as SPI with STB. |
| Primitives (16) | `P.CLKO` `P.DIR` `P.DRV` `P.OD` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.COND` `F.CS` `C.BR` `C.CMD` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K05 Line turnaround, K11 Delimiter detect/generate, K16 Host command transaction |
| Engine vs host | engine: bits. host: segments. |
| Notes | - |

## 95. 74HC595 / 74HC165 shift-register expanders

| Field | Value |
|---|---|
| Catalogue | Board; fit Tight; problem statement —; HFT relevance 1; pins 4 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.33 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | 595: SER, SRCLK rise shifts, RCLK rise latches; 165: SH/LD low loads, CLK rise shifts, QH out; chained |
| Integrity | none |
| Hierarchy | bit -> chain word -> latch |
| Micro-sequence | 595: x(n){ DRV SER=SHO, SRCLK low \| high } \| RCLK pulse. 165: SH/LD pulse \| x(n){ SMP QH -> SHI \| CLK pulse }. |
| Primitives (11) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock |
| Engine vs host | engine: shift + latch. host: bits. |
| Notes | - |

## 96. HC-SR04 ultrasonic ranging

| Field | Value |
|---|---|
| Catalogue | Sensors; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 60 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 30.0, software 20.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2280000 ticks (22 bits) |
| Framing | TRIG >= 10 us; ECHO high for round-trip time; no echo -> ~38 ms |
| Integrity | none |
| Hierarchy | pulse -> distance |
| Micro-sequence | DRV TRIG 10 us \| WEDG ECHO rise (TOUT) \| TS \| WEDG fall (TOUT 38 ms) \| TS \| MEAS. |
| Primitives (10) | `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.MEAS` `T.TOUT` `T.TS` `T.WEDG` `D.ARITH` `D.FIFO` |
| Bricks | K07 Duration-coded receive, K12 Event timestamp / measure, K20 Long-interval timing |
| Engine vs host | engine: measure. host: cm. |
| Notes | - |

## 97. Quadrature encoder (A/B/Z)

| Field | Value |
|---|---|
| Catalogue | Motion; fit Tight; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Receive |
| Timing reference | DUR |
| Symbol code | EVENT |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | event->time |
| Budget | 12 ticks/unit; 1 pin events; 2 data ops; 1 branches -> pin 12.0, software 4.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | A/B quadrature (Gray), optional Z index; 4x decoding |
| Integrity | illegal transitions (both change) = error |
| Hierarchy | edge -> count |
| Micro-sequence | WPAT any change on A/B \| FILT \| LUT(prev,curr) -> +1/-1/0/err \| count \| Z: TS/latch. |
| Primitives (9) | `P.SMP` `T.FILT` `T.TS` `T.WPAT` `B.CNT` `C.IRQ` `D.ARITH` `D.FIFO` `D.LUT` |
| Bricks | K12 Event timestamp / measure |
| Engine vs host | engine: counter. host: position. |
| Notes | Edges up to ~5 MHz -> 12 ticks per edge: decode table + counter in 1-2 instructions or hardware. |

## 98. Step / direction motion control

| Field | Value |
|---|---|
| Catalogue | Motion; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 60 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 30.0, software 20.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | STEP pulses (min 1-2 us high/low), DIR setup 200-650 ns; interval per step from motion profile |
| Integrity | none |
| Hierarchy | pulse -> move |
| Micro-sequence | x{ PULL interval \| DRV STEP 1 \| DLY 2 us \| DRV 0 \| DLY interval (DVAR) }. |
| Primitives (6) | `P.DRV` `T.DLY` `T.DVAR` `T.LONG` `B.CNT` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K20 Long-interval timing |
| Engine vs host | engine: pulse train. host: profile. |
| Notes | Duration operand from FIFO. |

## 99. RC servo PWM

| Field | Value |
|---|---|
| Catalogue | Hobby; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Controller |
| Timing reference | ABS |
| Symbol code | PW |
| Electrical mode | PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 60 ticks/unit; 2 pin events; 0 data ops; 0 branches -> pin 30.0, software 30.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1200000 ticks (21 bits) |
| Framing | 20 ms frame, 1.0-2.0 ms pulse |
| Integrity | none |
| Hierarchy | frame |
| Micro-sequence | T.SCHED frame \| DRV 1 \| DLY width (DVAR) \| DRV 0. |
| Primitives (6) | `P.DRV` `T.DLY` `T.DVAR` `T.LONG` `T.SCHED` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K20 Long-interval timing, K22 Scheduled / absolute-time output |
| Engine vs host | engine: pulses. host: positions. |
| Notes | - |

## 100. RC PPM

| Field | Value |
|---|---|
| Catalogue | Hobby; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Receive or send |
| Timing reference | DUR |
| Symbol code | PD |
| Electrical mode | IN PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 60 ticks/unit; 1 pin events; 2 data ops; 1 branches -> pin 60.0, software 20.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1350000 ticks (21 bits) |
| Framing | pulse train: N channels as intervals between separator pulses; sync gap > 2.5-3 ms; frame ~22.5 ms |
| Integrity | none |
| Hierarchy | interval -> channel -> frame |
| Micro-sequence | RX: WEDG \| TS \| MEAS interval \| CLS (sync if > 3 ms) \| push. TX: DVAR intervals. |
| Primitives (11) | `P.DRV` `P.SMP` `T.CLS` `T.DVAR` `T.LONG` `T.MEAS` `T.TS` `T.WEDG` `B.CNT` `F.GAP` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K11 Delimiter detect/generate, K12 Event timestamp / measure, K20 Long-interval timing |
| Engine vs host | engine: intervals. host: channels. |
| Notes | - |

## 101. DShot600 (ESC)

| Field | Value |
|---|---|
| Catalogue | Hobby; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Controller (+ bidirectional telemetry) |
| Timing reference | DUR ASYNC |
| Symbol code | PW BLK |
| Electrical mode | PP TA |
| Interaction | SIMPLEX HALF |
| Value carried by | value->duration |
| Budget | 100 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 50.0, software 33.33 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 1800 ticks (30.00 us) |
| Longest interval | 6000 ticks (13 bits) |
| Framing | DShot600: bit 1.667 us; 1 = 1.25 us high, 0 = 0.625 us high; 16-bit frame: 11-bit value \| telemetry \| CRC4; bidirectional: inverted, ESC replies ~30 us later with GCR eRPM at 5/4 rate |
| Integrity | 4-bit XOR-fold CRC (inverted in bidirectional mode) |
| Hierarchy | bit -> 16-bit frame |
| Micro-sequence | x(16){ DRV 1 \| DLY (bit ? 75 : 37) \| DRV 0 \| DLY rest }. bidi: INV, DIR in, RX GCR frame (DPLL/ASYNC), decode table. |
| Primitives (17) | `P.DIR` `P.DRV` `P.INV` `P.SMP` `T.ASYNC` `T.DLY` `T.DVAR` `T.TOUT` `B.BLK` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.XOR` `C.TURN` `D.FIFO` `D.LUT` |
| Bricks | K03 Async character, K05 Line turnaround, K06 Duration-coded transmit, K10 Integrity accumulator |
| Engine vs host | engine: frames (+telemetry RX). host: throttle. |
| Notes | - |

## 102. NMRA DCC (model railway)

| Field | Value |
|---|---|
| Catalogue | Hobby; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Command station |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | CMP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 3480 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 1740.0, software 1160.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 6000 ticks (13 bits) |
| Framing | bipolar: 1 = two halves of 58 us, 0 = halves >= 100 us; preamble >= 14 ones \| 0 \| address \| 0 \| instruction \| 0 \| error byte (XOR) \| 1 |
| Integrity | XOR error byte |
| Hierarchy | half-bit -> bit -> packet |
| Micro-sequence | x(bits){ CMP polarity A \| DLY (bit ? 58 : 100 us) \| CMP polarity B \| DLY same }. |
| Primitives (11) | `P.CMP` `P.DRV` `T.DLY` `T.DVAR` `T.KEEP` `B.CNT` `B.ORD` `B.SHO` `I.XOR` `F.PRE` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K10 Integrity accumulator, K11 Delimiter detect/generate, K17 No-underrun stream, K21 Modulated / multi-pin symbol drive |
| Engine vs host | engine: waveform (+idle packets when FIFO empty). host: packets. |
| Notes | Track must always be powered with a valid waveform -> generate idle packets on underrun. |
