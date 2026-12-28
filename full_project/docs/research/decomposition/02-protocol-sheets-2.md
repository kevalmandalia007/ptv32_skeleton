# Protocol decomposition sheets, IDs 35-68

Codes are defined in 01-vocabulary.md. Ticks are 60 MHz ticks (16.67 ns).


## 35. I2C Fast-mode Plus (1 MHz)

| Field | Value |
|---|---|
| Catalogue | Two-wire; fit Comfortable; problem statement —; HFT relevance 2; pins 2 |
| Role(s) analysed | Controller and target |
| Timing reference | OWN FOLLOW |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 15.0, software 12.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 30 ticks (0.50 us) |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | I2C framing at 1 MHz |
| Integrity | none |
| Hierarchy | as I2C |
| Micro-sequence | as I2C controller with tLOW 30 ticks, tHIGH 16 ticks (+ rise time margin). |
| Primitives (23) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.FOLW` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `T.WLV` `T.WPAT` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `F.COND` `C.ADR` `C.BR` `C.CMD` `C.HS` `C.IRQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K15 Arbitration / read-back, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | as I2C |
| Notes | Rise-time limited: 'release then WLV high' keeps timing correct regardless of pull-up. |

## 36. I2C High-speed mode (3.4 MHz)

| Field | Value |
|---|---|
| Catalogue | Two-wire; fit Tight; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD PP |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 18 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 4.5, software 3.60 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 9 ticks (0.15 us) |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | enter: Fm START + master code 00001xxx + NACK + Sr; then Hs transfers until STOP; SCL push-pull (current-source pull-up) in Hs |
| Integrity | none |
| Hierarchy | Fm header -> Hs message |
| Micro-sequence | Fm phase (150 ticks/bit) \| switch rate (T.RSW) and SCL mode (P.MODE) \| Hs bits: 10 ticks low, 7 high \| STOP -> back to Fm. |
| Primitives (18) | `P.CLKO` `P.DRV` `P.MODE` `P.OD` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.RSW` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.COND` `C.BR` `C.CMD` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K16 Host command transaction, K19 Mid-stream rate/mode switch, K20 Long-interval timing |
| Engine vs host | engine: both phases. host: data. |
| Notes | Mid-message rate and pin-mode switch. 18 ticks/bit with 4 events -> ~4 ticks per event (tight). |

## 37. I3C SDR (reduced clock)

| Field | Value |
|---|---|
| Catalogue | Two-wire; fit Tight; problem statement —; HFT relevance 2; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD PP TA |
| Interaction | HALF MDROP MMASTER INBIT |
| Value carried by | value->level |
| Budget | 15 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 7.5, software 3.75 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 2 ticks (0.03 us) |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | S \| 7E/W (open-drain, arbitration) \| ACK \| Sr \| addr R/W \| ACK \| data bytes with T-bit (write: odd parity; read: end-of-data, controller may abort) \| P; CCCs (ENTDAA dynamic addressing with 48-bit PID+BCR+DCR arbitration), IBI (target pulls SDA low while idle) |
| Integrity | T-bit odd parity on write data; ENTDAA address parity |
| Hierarchy | bit -> byte+T -> message -> CCC / private transfer -> bus initialisation (DAA) |
| Micro-sequence | OD phase: OD SDA \| SCL low >= 12 ticks \| SCL high 2 ticks (<= 41 ns) \| SMP (RB arbitration). PP phase: DRV SDA=SHO with SCL (9 low / 6 high ticks) \| T-bit: read: target drives T, controller SMP and may drive Sr inside the T-bit. |
| Primitives (25) | `P.CLKO` `P.DIR` `P.DRV` `P.MODE` `P.OD` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.RSW` `T.WLV` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.PAR` `F.COND` `C.ARB` `C.BR` `C.CMD` `C.INBIT` `C.IRQ` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K15 Arbitration / read-back, K16 Host command transaction, K19 Mid-stream rate/mode switch, K20 Long-interval timing |
| Engine vs host | engine: OD/PP switching, T-bit, arbitration, IBI detection. host: CCCs, DAA bookkeeping. |
| Notes | Pin mode changes inside a byte; 2-tick highs need exact tick placement. Only pure-I3C buses at reduced rate. |

## 38. DDC / EDID

| Field | Value |
|---|---|
| Catalogue | Two-wire; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller (read EDID) or target (emulate monitor) |
| Timing reference | OWN FOLLOW |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 600 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 150.0, software 120.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 72 ticks (1.20 us) |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | I2C 100 kHz at 5 V; EDID EEPROM 0x50 (128-byte blocks), segment pointer 0x30; HPD pin |
| Integrity | block checksum (sum = 0 mod 256, host) |
| Hierarchy | I2C -> EDID blocks |
| Micro-sequence | controller: I2C read. target: I2C target answering from a 256-byte table + HPD DRV. |
| Primitives (22) | `P.CLKO` `P.DRV` `P.OD` `P.SMP` `T.DLY` `T.FOLW` `T.LONG` `T.RATE` `T.WEDG` `T.WLV` `T.WPAT` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.COND` `C.ADR` `C.BR` `C.RESP` `D.BUF` `D.FIFO` `D.PRL` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K14 Autonomous target response, K20 Long-interval timing |
| Engine vs host | engine: I2C (+ table for target). host: EDID content. |
| Notes | Target role reads a table by address -> small on-chip buffer avoids host round trips. |

## 39. SCCB (camera control)

| Field | Value |
|---|---|
| Catalogue | Two-wire; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 150 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 37.5, software 30.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | I2C-like; 9th bit don't-care; read = 2-phase write then 2-phase read with STOP between (no Sr) |
| Integrity | none |
| Hierarchy | bit -> byte -> register access |
| Micro-sequence | I2C controller program without ACK branching. |
| Primitives (13) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.RATE` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.COND` `C.CMD` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K16 Host command transaction |
| Engine vs host | engine: bits. host: registers. |
| Notes | - |

## 40. MII (10 Mbit/s mode) to external PHY

| Field | Value |
|---|---|
| Catalogue | Ethernet; fit Tight; problem statement —; HFT relevance 2; pins 12 |
| Role(s) analysed | MAC side |
| Timing reference | FOLLOW |
| Symbol code | PAR |
| Electrical mode | IN PP TA PARB |
| Interaction | FULL |
| Value carried by | value->pin/lane |
| Budget | 24 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 24.0, software 8.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | TX_CLK/RX_CLK 2.5 MHz from PHY; TXD[3:0]+TX_EN, RXD[3:0]+RX_DV(+RX_ER,CRS,COL); nibbles low first; preamble 5x15 + SFD D; FCS; plus MDIO management |
| Integrity | CRC-32 |
| Hierarchy | nibble -> byte -> frame; MDIO separately |
| Micro-sequence | TX: x(nibbles){ WEDG TX_CLK rise \| DRV TXD=SHO(4) with TX_EN } . RX: WLV RX_DV \| x{ WEDG RX_CLK rise \| SMP RXD(4) -> SHI } \| RX_DV low -> end \| CRC. |
| Primitives (15) | `P.DIR` `P.DRV` `P.PAR` `P.SMP` `T.FOLW` `T.WEDG` `B.CNT` `B.SHI` `B.SHO` `I.CRC` `F.CS` `F.PRE` `C.MENG` `D.BUF` `D.FIFO` |
| Bricks | K02 Clocked shift, partner clock, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K13 Parallel lanes, K18 Multiple timelines |
| Engine vs host | engine: TX path, RX path, MDIO (3 timelines). host: frame contents. |
| Notes | 4-bit shift width; three independent timelines (TX clock, RX clock, MDIO). |

## 41. RMII (10 Mbit/s mode) to external PHY

| Field | Value |
|---|---|
| Catalogue | Ethernet; fit Tight; problem statement —; HFT relevance 2; pins 8 |
| Role(s) analysed | MAC side |
| Timing reference | OWN |
| Symbol code | PAR |
| Electrical mode | IN PP TA PARB |
| Interaction | FULL |
| Value carried by | value->pin/lane |
| Budget | 10 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 10.0, software 3.33 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | REF_CLK 50 MHz shared; 10 Mbit/s: each dibit held for 10 REF_CLK cycles; TXD[1:0]+TX_EN, RXD[1:0]+CRS_DV; plus MDIO |
| Integrity | CRC-32 |
| Hierarchy | dibit -> byte -> frame |
| Micro-sequence | TX: x{ DRV TXD=SHO(2) \| DLY 10 }. RX: WLV CRS_DV \| x{ DLY 10 \| SMP RXD(2) -> SHI } \| CRS_DV toggling at end. |
| Primitives (15) | `P.DIR` `P.DRV` `P.PAR` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.SHI` `B.SHO` `I.CRC` `F.CS` `F.PRE` `C.MENG` `D.BUF` `D.FIFO` |
| Bricks | K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K13 Parallel lanes, K18 Multiple timelines |
| Engine vs host | engine: dibit path. host: frames. |
| Notes | System constraint: engine clock must be REF_CLK (50 MHz). |

## 42. AMD/Xilinx slave-serial configuration

| Field | Value |
|---|---|
| Catalogue | Programming; fit Tight; problem statement —; HFT relevance 3; pins 5 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.33 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 6000000 ticks (23 bits) |
| Framing | PROG_B low pulse; wait INIT_B high; stream bitstream MSB first per byte on DIN sampled at CCLK rise; clock until DONE high |
| Integrity | CRC inside bitstream (checked by FPGA; INIT_B low = error) |
| Hierarchy | bit -> byte -> bitstream |
| Micro-sequence | DRV PROG_B low \| DLY \| high \| WLV INIT_B high (TOUT) \| x(bits){ DRV DIN=SHO, CCLK low \| DLY \| CCLK high } \| WLV DONE high (+extra clocks). |
| Primitives (15) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHO` `F.RST` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K20 Long-interval timing |
| Engine vs host | engine: shift stream. host: bitstream source. |
| Notes | Throughput-bound: MBytes through the host link; underrun just pauses CCLK (safe). |

## 43. Intel passive-serial configuration

| Field | Value |
|---|---|
| Catalogue | Programming; fit Tight; problem statement —; HFT relevance 3; pins 5 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.33 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 6000000 ticks (23 bits) |
| Framing | nCONFIG pulse; nSTATUS high; DATA0 at DCLK rise, LSB first per byte; CONF_DONE then extra DCLKs |
| Integrity | nSTATUS low = error |
| Hierarchy | bit -> byte -> bitstream |
| Micro-sequence | as slave serial, LSB first. |
| Primitives (15) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHO` `F.RST` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K20 Long-interval timing |
| Engine vs host | as slave serial |
| Notes | Only the bit order differs from Xilinx -> configurable order. |

## 44. Lattice sysCONFIG slave SPI

| Field | Value |
|---|---|
| Catalogue | Programming; fit Tight; problem statement —; HFT relevance 2; pins 4 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX HALF |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.33 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 72000 ticks (17 bits) |
| Framing | iCE40: CRESET_B low >= 200 ns with SS low, release, wait >= 1200 us, SPI mode 3 bitstream, >= 49-100 dummy clocks, CDONE high. ECP5: SPI command opcodes |
| Integrity | none (device checks) |
| Hierarchy | bit -> byte -> command/bitstream |
| Micro-sequence | DRV CRESET low \| DLY \| release \| DLY 1.2 ms (LONG) \| SPI stream \| dummy clocks \| WLV CDONE. |
| Primitives (17) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `F.RST` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K20 Long-interval timing |
| Engine vs host | engine: SPI. host: sequence. |
| Notes | - |

## 45. SPI NOR flash

| Field | Value |
|---|---|
| Catalogue | Storage; fit Tight; problem statement —; HFT relevance 3; pins 4 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.33 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | 2 ticks (0.03 us) |
| Longest interval | 24000000 ticks (25 bits) |
| Framing | CS-framed commands: opcode \| 3/4-byte address \| dummy \| data; status polling WIP |
| Integrity | none (SFDP tables) |
| Hierarchy | bit -> byte -> command phase -> operation (read/program/erase) |
| Micro-sequence | SPI controller program; program/erase = WREN, command, then poll RDSR until WIP = 0 (ms to s). |
| Primitives (15) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `C.CMD` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: SPI. host: commands, polling policy. |
| Notes | Polling a status bit could be an engine loop (C.HS) to avoid host round trips. |

## 46. Dual / Quad-SPI flash

| Field | Value |
|---|---|
| Catalogue | Storage; fit Tight; problem statement —; HFT relevance 2; pins 6 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ PAR |
| Electrical mode | PP TA PARB |
| Interaction | HALF |
| Value carried by | value->level, value->pin/lane |
| Budget | 4 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.33 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | 2 ticks (0.03 us) |
| Longest interval | 24000000 ticks (25 bits) |
| Framing | opcode on 1 lane, address/mode/dummy on 4 lanes (0xEB), data on 4 lanes; IO2/IO3 are WP#/HOLD# when QE=0 |
| Integrity | none |
| Hierarchy | nibble -> byte -> command phases |
| Micro-sequence | x{ DRV IO[3:0]=SHO(4), SCK low \| SCK high } \| DIR in after dummy \| x{ SCK \| SMP IO[3:0] -> SHI(4) }. |
| Primitives (17) | `P.CLKO` `P.DIR` `P.DRV` `P.PAR` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K13 Parallel lanes, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: lane width per phase, turnaround. host: commands. |
| Notes | Shift width changes per phase (1 -> 4 lanes) and direction flips mid-command. |

## 47. SD card, SPI mode

| Field | Value |
|---|---|
| Catalogue | Storage; fit Tight; problem statement —; HFT relevance 1; pins 4 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 2.0, software 1.00 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | >= 74 clocks CS high at <= 400 kHz; 6-byte commands with CRC7; R1 responses within 0-8 bytes; data token 0xFE + 512 B + CRC16; write data response xxx0sss1 then busy (MISO low) |
| Integrity | CRC7 commands (0x09), CRC16 data (0x1021), tokens |
| Hierarchy | bit -> byte -> command/response/data block -> init state machine |
| Micro-sequence | init clocks \| CMD0 \| CMD8 \| loop{CMD55, ACMD41} \| CMD58 \| rate switch \| CMD17: poll for 0xFE (TOUT) \| x(512) bytes \| CRC16 ; CMD24: token, data, CRC, data response, WLV MISO high (busy). |
| Primitives (22) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.RSW` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.CS` `F.PRE` `F.RST` `C.BR` `C.CMD` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K10 Integrity accumulator, K11 Delimiter detect/generate, K16 Host command transaction, K19 Mid-stream rate/mode switch, K20 Long-interval timing |
| Engine vs host | engine: SPI + CRC + token wait + busy wait. host: init flow, block data. |
| Notes | Wait-for-byte-value (token) while clocking = clock-until-pattern. |

## 48. SD card, native 1-bit / 4-bit

| Field | Value |
|---|---|
| Catalogue | Storage; fit Tight; problem statement —; HFT relevance 1; pins 6 |
| Role(s) analysed | Host |
| Timing reference | OWN |
| Symbol code | NRZ PAR |
| Electrical mode | PP TA PARB |
| Interaction | HALF |
| Value carried by | value->level, value->pin/lane |
| Budget | 4 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 2.0, software 1.00 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | CMD line: 48-bit commands (start 0, dir, index, arg, CRC7, end 1), responses 48/136 bits after NCR; DAT0-3: start 0, data, per-line CRC16, end 1; write CRC status token on DAT0, busy on DAT0 |
| Integrity | CRC7 on CMD, CRC16 per DAT line (4 independent CRCs in 4-bit mode) |
| Hierarchy | bit -> command/response \| data block -> init/transfer state machine |
| Micro-sequence | CMD: x(48){ DRV CMD=SHO, CLK } \| DIR in \| clock until start bit (TOUT) \| x(n){ SMP CMD } ; DAT: clock until start bit on DAT0 \| x{ SMP DAT[3:0] -> SHI(4), 4x CRC16 } \| end bit. |
| Primitives (27) | `P.CLKO` `P.DIR` `P.DRV` `P.PAR` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.RSW` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.PRE` `F.STB` `F.STP` `C.BR` `C.CMD` `C.HS` `C.MENG` `C.SEQ` `C.TURN` `D.BUF` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K13 Parallel lanes, K16 Host command transaction, K18 Multiple timelines, K19 Mid-stream rate/mode switch, K20 Long-interval timing |
| Engine vs host | engine: CMD and DAT framing, CRCs. host: card state machine. |
| Notes | Per-lane CRC (4 parallel CRC16s); CMD and DAT are separate streams sharing CLK. |

## 49. eMMC legacy 1-bit (reduced clock)

| Field | Value |
|---|---|
| Catalogue | Storage; fit Tight; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Host |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD PP TA |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 2.0, software 1.00 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | CMD open-drain during identification then push-pull; CMD1 op-cond loop; CMD8 EXT_CSD 512 B; 1-bit data |
| Integrity | CRC7, CRC16 |
| Hierarchy | as SD |
| Micro-sequence | as SD 1-bit with P.MODE switch on CMD after identification. |
| Primitives (24) | `P.CLKO` `P.DIR` `P.DRV` `P.MODE` `P.OD` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.RSW` `T.TOUT` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.STB` `F.STP` `C.BR` `C.CMD` `C.HS` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K05 Line turnaround, K10 Integrity accumulator, K16 Host command transaction, K19 Mid-stream rate/mode switch, K20 Long-interval timing |
| Engine vs host | as SD |
| Notes | - |

## 50. cJTAG (IEEE 1149.7, 2-wire)

| Field | Value |
|---|---|
| Catalogue | Debug; fit Tight; problem statement —; HFT relevance 2; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ MULTI |
| Electrical mode | PP TA |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 12 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 6.0, software 4.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 6 ticks (0.10 us) |
| Longest interval | 6000 ticks (13 bits) |
| Framing | escape = count TMSC toggles while TCKC high (>=8 reset, 6-7 select, 4-5 deselect); activation codes; OScan1: 3 TCKC per TCK: nTDI (host), TMS (host), TDO (target) |
| Integrity | none |
| Hierarchy | TCKC slot -> TCK bit -> JTAG scans |
| Micro-sequence | escape: TCKC high \| x(k){ toggle TMSC } \| TCKC low. OScan1: x(bits){ DRV ~TDI, clock \| DRV TMS, clock \| DIR in, clock, SMP TDO, DIR out }. |
| Primitives (18) | `P.CLKO` `P.DIR` `P.DRV` `P.INV` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.MSYM` `B.SHI` `B.SHO` `F.COND` `F.PRE` `F.RST` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K11 Delimiter detect/generate, K16 Host command transaction |
| Engine vs host | engine: escapes, OScan1 slots. host: TAP.7 commands. |
| Notes | Direction flips every third clock -> direction must ride along with data/clock (side-set of pindir). |

## 51. SWO trace capture (UART / Manchester)

| Field | Value |
|---|---|
| Catalogue | Debug; fit Comfortable; problem statement —; HFT relevance 2; pins 1 |
| Role(s) analysed | Capture |
| Timing reference | ASYNC RECOV |
| Symbol code | NRZ MAN |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | value->level, value->transition |
| Budget | 30 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 30.0, software 10.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | TPIU/ITM output: UART 8N1 at TRACECLK/(ACPR+1), or Manchester; ITM packets (sync, stimulus headers, timestamps) |
| Integrity | none |
| Hierarchy | bit -> byte -> ITM packet |
| Micro-sequence | UART RX or Manchester RX (DPLL). |
| Primitives (12) | `P.SMP` `T.ASYNC` `T.DPLL` `T.RATE` `T.WEDG` `B.CNT` `B.MAN` `B.ORD` `B.SHI` `F.STB` `F.STP` `D.FIFO` |
| Bricks | K03 Async character, K08 Self-clocked line code |
| Engine vs host | engine: bytes. host: ITM decode. |
| Notes | Up to ~2 Mbit/s continuous -> host link throughput. |

## 52. TI Spy-Bi-Wire

| Field | Value |
|---|---|
| Catalogue | Programming; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP TA |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 30 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 15.0, software 10.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 2 ticks (0.03 us) |
| Longest interval | 900 ticks (10 bits) |
| Framing | SBWTCK + SBWTDIO; 3 slots per JTAG clock: TMS, TDI, TDO (target drives in TDO slot); SBWTCK low must stay <= 15 us or SBW exits; entry sequence |
| Integrity | none |
| Hierarchy | slot -> JTAG bit -> JTAG/JSTATE commands |
| Micro-sequence | x{ DRV TMS, clock \| DRV TDI, clock \| DIR in, clock low: SMP TDO, DIR out } ; never stall with SBWTCK low. |
| Primitives (15) | `P.CLKO` `P.DIR` `P.DRV` `P.SMP` `T.DLY` `T.KEEP` `T.RATE` `B.CNT` `B.SHI` `B.SHO` `F.RST` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K16 Host command transaction, K17 No-underrun stream |
| Engine vs host | engine: slots, keep-alive. host: MSP430 JTAG function sequences. |
| Notes | Bounded stall: a FIFO underrun must stall with SBWTCK HIGH (safe state) -> stall-state control matters. |

## 53. AVR ISP (SPI programming)

| Field | Value |
|---|---|
| Catalogue | Programming; fit Comfortable; problem statement —; HFT relevance 1; pins 4 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 30.0, software 20.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 600000 ticks (20 bits) |
| Framing | RESET held low; SPI mode 0 <= f_cpu/4; 4-byte instructions; programming enable echo 0x53 in byte 3; poll RDY |
| Integrity | none (echo check) |
| Hierarchy | bit -> byte -> 4-byte instruction -> memory programming |
| Micro-sequence | DRV RESET low \| DLY \| SPI 4 bytes \| check echo (C.BR) \| ... \| poll F0 until ready. |
| Primitives (16) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.RST` `C.BR` `C.CMD` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: SPI. host: sequence. |
| Notes | - |

## 54. AVR UPDI

| Field | Value |
|---|---|
| Catalogue | Programming; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Programmer |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | TA |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 267 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 267.0, software 89.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 120000 ticks (17 bits) |
| Framing | single pin half-duplex UART 8E2; SYNC 0x55 before each instruction (auto-baud); BREAK = 12+ low bits resets; guard time between directions; ACK 0x40; keys |
| Integrity | even parity |
| Hierarchy | bit -> char -> instruction (LDS/STS/LD/ST/LDCS/STCS/REPEAT/KEY) -> NVM programming |
| Micro-sequence | DRV low (enable pulse) \| TX 0x55 + instruction bytes (8E2) \| DIR in \| RX response (guard time) \| DIR out. |
| Primitives (25) | `P.DIR` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.FRAC` `T.LONG` `T.LRN` `T.RATE` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.BRK` `F.PRE` `F.STB` `F.STP` `C.BR` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: half-duplex UART. host: instruction sequences. |
| Notes | - |

## 55. Atmel PDI

| Field | Value |
|---|---|
| Catalogue | Programming; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Programmer |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP TA |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 2 pin events; 2 data ops; 0 branches -> pin 30.0, software 15.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 60 ticks (1.00 us) |
| Longest interval | 6000 ticks (13 bits) |
| Framing | PDI_CLK (on RESET) driven by us; PDI_DATA bidirectional; synchronous 8E2 frames (start, 8 data, even parity, 2 stop) clocked; guard time; keep clock running |
| Integrity | even parity |
| Hierarchy | bit -> frame -> instruction -> NVM |
| Micro-sequence | x(frames){ x(12){ DRV DATA, CLK } } \| DIR in \| clock until start bit \| x(11){ CLK, SMP } \| DIR out. |
| Primitives (20) | `P.CLKO` `P.DIR` `P.DRV` `P.SMP` `T.DLY` `T.KEEP` `T.RATE` `T.TOUT` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.PRE` `F.STB` `F.STP` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K16 Host command transaction, K17 No-underrun stream |
| Engine vs host | engine: framed sync serial. host: NVM ops. |
| Notes | Start/stop bits on a clocked line (async framing reused synchronously). |

## 56. debugWIRE

| Field | Value |
|---|---|
| Catalogue | Debug; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Debugger |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 960 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 960.0, software 480.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 120000 ticks (17 bits) |
| Framing | RESET pin as single open-drain wire; baud = f_cpu/128; BREAK -> target replies 0x55 (learn baud); commands by instruction injection |
| Integrity | none |
| Hierarchy | bit -> byte -> debug command |
| Micro-sequence | OD BREAK \| RX 0x55: MEAS bit length (T.LRN) \| TX/RX bytes 8N1 half-duplex. |
| Primitives (20) | `P.OD` `P.SMP` `T.ASYNC` `T.FRAC` `T.LONG` `T.LRN` `T.MEAS` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.BRK` `F.STB` `F.STP` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K04 Open-drain bit with feedback, K05 Line turnaround, K11 Delimiter detect/generate, K12 Event timestamp / measure, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: auto-baud UART. host: commands. |
| Notes | Rate is learned at run time -> divider must be writable from a measurement. |

## 57. PIC ICSP

| Field | Value |
|---|---|
| Catalogue | Programming; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Programmer |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP TA |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 30.0, software 20.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 600000 ticks (20 bits) |
| Framing | MCLR to Vpp or LVP key 'MCHP' (32 bits); 6-bit (old) or 8-bit (new) commands; 14/16/24-bit payloads framed by start/stop bits; ms programming delays |
| Integrity | none |
| Hierarchy | bit -> command+payload -> program memory |
| Micro-sequence | DRV MCLR \| key \| x{ cmd bits, CLK } \| payload (DIR in for reads) \| DLY programming time. |
| Primitives (17) | `P.CLKO` `P.DIR` `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.PRE` `F.RST` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K11 Delimiter detect/generate, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: framed clocked serial. host: device tables. |
| Notes | Device-family variation is in data (widths, order), not structure. |

## 58. Logic analyser / sniffer (8 channels)

| Field | Value |
|---|---|
| Catalogue | Instrument; fit Tight; problem statement —; HFT relevance 2; pins 8 |
| Role(s) analysed | Capture |
| Timing reference | OWN |
| Symbol code | PAR EVENT |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | value->pin/lane, event->time |
| Budget | 1 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 1.0, software 0.50 ticks/op (A: below 1 tick per operation - hardware datapath required) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | sample up to 8 inputs every N ticks or on change (store value + time); trigger on value/mask, edge, or sequence; pre-trigger ring buffer |
| Integrity | none |
| Hierarchy | sample -> capture record |
| Micro-sequence | x{ SMP 8 pins -> SHI(8) every tick } or { WPAT any change \| TS \| push (value, dt) } ; trigger WPAT value/mask. |
| Primitives (14) | `P.PAR` `P.SMP` `T.LONG` `T.RATE` `T.TS` `T.WEDG` `T.WPAT` `B.CNT` `B.SHI` `C.IRQ` `C.MENG` `D.ARITH` `D.BUF` `D.FIFO` |
| Bricks | K12 Event timestamp / measure, K13 Parallel lanes, K18 Multiple timelines, K20 Long-interval timing |
| Engine vs host | engine: sampling, trigger, compression. host: display. |
| Notes | 1 sample per tick -> storage path must accept 8 bits/tick (hardware), program only configures. |

## 59. Pattern generator / replay

| Field | Value |
|---|---|
| Catalogue | Instrument; fit Tight; problem statement —; HFT relevance 2; pins 8 |
| Role(s) analysed | Generate |
| Timing reference | OWN |
| Symbol code | PAR |
| Electrical mode | PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration, value->pin/lane |
| Budget | 1 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 1.0, software 0.50 ticks/op (A: below 1 tick per operation - hardware datapath required) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | play (value, duration) pairs or raw words on up to 8 outputs; loop; trigger in |
| Integrity | none |
| Hierarchy | word -> pattern |
| Micro-sequence | x{ PULL (value,dur) \| DRV pins=value \| DLY dur } ; WLV trigger. |
| Primitives (11) | `P.DRV` `P.PAR` `T.DLY` `T.DVAR` `T.LONG` `T.WLV` `B.CNT` `B.SHO` `C.MENG` `D.BUF` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K13 Parallel lanes, K18 Multiple timelines, K20 Long-interval timing |
| Engine vs host | engine: playback. host: patterns. |
| Notes | Delay from data (duration operand from FIFO/register). |

## 60. PWM generation + frequency / period counter

| Field | Value |
|---|---|
| Catalogue | Instrument; fit Tight; problem statement —; HFT relevance 2; pins 2 |
| Role(s) analysed | Generate + measure |
| Timing reference | OWN ABS |
| Symbol code | PW EVENT |
| Electrical mode | PP IN CMP |
| Interaction | SIMPLEX |
| Value carried by | value->duration, event->time |
| Budget | 2 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.00 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | PWM outputs with duty/period registers, optional complementary with dead time; frequency/period/duty counter on input |
| Integrity | none |
| Hierarchy | period -> measurement |
| Micro-sequence | PWM: DRV 1 \| DLY duty \| DRV 0 \| DLY period-duty. counter: WEDG \| TS ... reciprocal. |
| Primitives (13) | `P.CMP` `P.DRV` `P.SMP` `T.DLY` `T.DVAR` `T.LONG` `T.MEAS` `T.RATE` `T.TS` `T.WEDG` `B.CNT` `D.ARITH` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K12 Event timestamp / measure, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive |
| Engine vs host | engine: waveform/capture. host: values. |
| Notes | At ~30 MHz output, highs/lows are 1 tick: only a hardware PWM or 1-tick instructions. |

## 61. 4-wire fan PWM (25 kHz) + tachometer

| Field | Value |
|---|---|
| Catalogue | Board; fit Comfortable; problem statement —; HFT relevance 2; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | PW |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 2400 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 1200.0, software 800.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 6000000 ticks (23 bits) |
| Framing | 25 kHz PWM out; open-collector tach in, 2 pulses/rev |
| Integrity | none |
| Hierarchy | period -> RPM |
| Micro-sequence | PWM loop \| tach: FILT \| WEDG \| TS \| MEAS period. |
| Primitives (13) | `P.DRV` `P.SMP` `T.DLY` `T.DVAR` `T.FILT` `T.LONG` `T.MEAS` `T.TS` `T.WEDG` `B.CNT` `C.MENG` `D.ARITH` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K12 Event timestamp / measure, K18 Multiple timelines, K20 Long-interval timing |
| Engine vs host | engine: both. host: control loop. |
| Notes | PWM output and tach measurement are two timelines. |

## 62. 1-Wire (standard speed)

| Field | Value |
|---|---|
| Catalogue | Single-wire; fit Comfortable; problem statement —; HFT relevance 2; pins 1 |
| Role(s) analysed | Controller (and device emulation) |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | OD |
| Interaction | HALF MDROP INBIT |
| Value carried by | value->duration |
| Budget | 4200 ticks/unit; 3 pin events; 1 data ops; 1 branches -> pin 1400.0, software 1050.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 540 ticks (9.00 us) |
| Longest interval | 28800 ticks (15 bits) |
| Framing | reset: low 480 us, release, presence sample at +70 us; write-1: low 6 us; write-0: low 60 us; read: low 6 us, release, sample at +9 us; slot ~70 us; LSB first; ROM commands; search ROM (bit, complement, choose) |
| Integrity | CRC-8 Maxim (0x31 reflected) |
| Hierarchy | slot -> byte -> ROM/function command -> device transaction |
| Micro-sequence | write bit: OD low \| DLY (bit ? 6 : 60) us (DVAR) \| release \| DLY rest. read bit: OD low 6 \| release \| DLY 9 \| SMP -> SHI \| DLY 55. search bit: read \| read \| BR(00 conflict / 01 / 10 / 11 none) \| write chosen. |
| Primitives (17) | `P.OD` `P.SMP` `T.DLY` `T.DVAR` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.RST` `C.ADR` `C.BR` `C.CMD` `C.INBIT` `C.SEQ` `D.FIFO` |
| Bricks | K04 Open-drain bit with feedback, K06 Duration-coded transmit, K10 Integrity accumulator, K14 Autonomous target response, K16 Host command transaction |
| Engine vs host | engine: slots, reset/presence, search step. host: ROM ids. |
| Notes | Device emulation must pull the line inside the controller's slot (in-bit). Search ROM = 2 reads + decision + write per bit. |

## 63. 1-Wire overdrive

| Field | Value |
|---|---|
| Catalogue | Single-wire; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Controller |
| Timing reference | DUR |
| Symbol code | PW |
| Electrical mode | OD |
| Interaction | HALF MDROP INBIT |
| Value carried by | value->duration |
| Budget | 600 ticks/unit; 3 pin events; 1 data ops; 1 branches -> pin 200.0, software 150.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 60 ticks (1.00 us) |
| Longest interval | 4200 ticks (13 bits) |
| Framing | overdrive: reset 70 us, presence 8.5 us, write-1 1 us, write-0 7.5 us, read sample at ~2 us |
| Integrity | CRC-8 Maxim |
| Hierarchy | as 1-Wire |
| Micro-sequence | as 1-Wire with ~8x shorter constants. |
| Primitives (17) | `P.OD` `P.SMP` `T.DLY` `T.DVAR` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.RST` `C.ADR` `C.BR` `C.CMD` `C.INBIT` `C.SEQ` `D.FIFO` |
| Bricks | K04 Open-drain bit with feedback, K06 Duration-coded transmit, K10 Integrity accumulator, K14 Autonomous target response, K16 Host command transaction |
| Engine vs host | as 1-Wire |
| Notes | Same program, constants change -> timing constants should be data (registers), not hard-coded in instructions. |

## 64. RS-232

| Field | Value |
|---|---|
| Catalogue | Async serial; fit Comfortable; problem statement —; HFT relevance 2; pins 2 |
| Role(s) analysed | TX+RX |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | FULL |
| Value carried by | value->level |
| Budget | 521 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 521.0, software 260.50 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 50000 ticks (16 bits) |
| Framing | UART via level shifter; optional RTS/CTS |
| Integrity | parity optional |
| Hierarchy | as UART |
| Micro-sequence | UART + optional CTS gating of TX (WLV CTS before each char). |
| Primitives (18) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.WEDG` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.BRK` `F.STB` `F.STP` `C.HS` `C.MENG` `D.FIFO` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K18 Multiple timelines |
| Engine vs host | as UART |
| Notes | - |

## 65. RS-422

| Field | Value |
|---|---|
| Catalogue | Async serial; fit Comfortable; problem statement —; HFT relevance 2; pins 2 |
| Role(s) analysed | TX+RX |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | FULL |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 60.0, software 30.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 50000 ticks (16 bits) |
| Framing | UART via differential driver/receiver |
| Integrity | parity optional |
| Hierarchy | as UART |
| Micro-sequence | UART. |
| Primitives (16) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.BRK` `F.STB` `F.STP` `C.MENG` `D.FIFO` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K18 Multiple timelines |
| Engine vs host | as UART |
| Notes | - |

## 66. RS-485 (half-duplex)

| Field | Value |
|---|---|
| Catalogue | Async serial; fit Comfortable; problem statement —; HFT relevance 2; pins 3 |
| Role(s) analysed | Node |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 60.0, software 30.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 50000 ticks (16 bits) |
| Framing | UART on a shared differential pair; DE asserted >= 1 bit before start, released after the last stop bit has fully left |
| Integrity | parity optional |
| Hierarchy | as UART |
| Micro-sequence | DRV DE \| DLY Tb \| UART TX \| DLY until last stop bit complete \| release DE \| RX. |
| Primitives (16) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.STB` `F.STP` `C.TURN` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator |
| Engine vs host | engine: UART + DE timing. host: data. |
| Notes | DE release must be timed from the END of the last stop bit, not from FIFO empty. |

## 67. LIN

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Master and slave |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 3125 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 3125.0, software 1041.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 3125 ticks (52.08 us) |
| Longest interval | 60000 ticks (16 bits) |
| Framing | header: break >= 13 dominant bits + delimiter, sync 0x55, protected ID (6-bit ID + 2 parity bits); response 1-8 data + checksum (classic or enhanced); slave syncs on 0x55 |
| Integrity | PID parity P0/P1; inverted carry-wrap sum checksum |
| Hierarchy | bit -> byte -> frame -> schedule table |
| Micro-sequence | master: T.SCHED frame slot \| BRK \| 0x55 \| PID \| [response]. slave: detect BRK (>= 11 dominant) \| MEAS 0x55 -> learn rate \| RX PID \| ADR -> respond or listen \| bit monitoring (RB of own TX). |
| Primitives (27) | `P.DRV` `P.SHR` `P.SMP` `T.ASYNC` `T.DLY` `T.LRN` `T.MEAS` `T.RATE` `T.SCHED` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.PAR` `I.SUM` `F.BRK` `F.PRE` `F.STB` `F.STP` `C.ADR` `C.BR` `C.RESP` `D.FIFO` `D.PRL` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K14 Autonomous target response, K15 Arbitration / read-back, K22 Scheduled / absolute-time output |
| Engine vs host | engine: break, sync, PID, checksum, response. host: schedule/LDF. |
| Notes | Single-wire echo: our TX appears on RX -> bit monitoring by read-back. |

## 68. DMX512 / RDM

| Field | Value |
|---|---|
| Catalogue | Lighting; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller (and RDM responder) |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | SIMPLEX HALF MDROP |
| Value carried by | value->level |
| Budget | 240 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 240.0, software 120.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 10560 ticks (176.00 us) |
| Longest interval | 12000 ticks (14 bits) |
| Framing | break >= 92 us + MAB >= 12 us + start code + <= 512 slots, 250 kbaud 8N2, refreshed continuously; RDM: start 0xCC, UIDs, 16-bit sum, discovery response with preamble and encoded EUID, turnaround windows |
| Integrity | RDM 16-bit additive checksum |
| Hierarchy | bit -> slot -> packet (universe) -> RDM transaction |
| Micro-sequence | DRV low (break) DLY 176 us \| DRV high (MAB) DLY 12 us \| x(513) UART TX bytes \| repeat (T.KEEP refresh). RDM: DE turnaround, RX within window (TOUT). |
| Primitives (25) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.KEEP` `T.MEAS` `T.RATE` `T.TOUT` `T.WEDG` `B.BLK` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.SUM` `F.BRK` `F.PRE` `F.STB` `F.STP` `C.BR` `C.RESP` `C.TURN` `D.BUF` `D.FIFO` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K17 No-underrun stream |
| Engine vs host | engine: break/MAB, slot stream, RDM framing. host: levels, RDM. |
| Notes | 512-slot universe resent ~44 times/s -> 513-byte buffer avoids host streaming; RDM response window ~176 us. |
