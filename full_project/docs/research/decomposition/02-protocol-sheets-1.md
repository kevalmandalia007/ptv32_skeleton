# Protocol decomposition sheets, IDs 1-34

Codes are defined in 01-vocabulary.md. Ticks are 60 MHz ticks (16.67 ns).


## 1. UART (8N1, parity, 1–2 stop)

| Field | Value |
|---|---|
| Catalogue | Async serial; fit Comfortable; problem statement Required; HFT relevance 2; pins 2 |
| Role(s) analysed | TX+RX (symmetric) |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | FULL |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 60.0, software 30.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 50000 ticks (16 bits) |
| Framing | idle high; start bit 0; 5-9 data bits LSB first; optional parity (even/odd/mark/space); 1, 1.5 or 2 stop bits (1); break = low longer than a frame |
| Integrity | optional parity; framing error from stop sample; break detect |
| Hierarchy | bit -> character; everything above the character is host-defined |
| Micro-sequence | TX: DRV 0 (start) \| DLY Tb \| x(n){ SHO 1 bit -> DRV \| DLY Tb } \| [DRV parity \| DLY Tb] \| DRV 1 \| DLY Tb*stop. RX: WEDG fall \| DLY Tb/2 \| SMP (still 0? else glitch -> restart) \| x(n){ DLY Tb \| SMP -> SHI } \| [DLY Tb \| SMP parity] \| DLY Tb \| SMP stop (0 = framing error, all-0 = break) \| push |
| Primitives (18) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.FRAC` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.BRK` `F.STB` `F.STP` `C.IRQ` `C.MENG` `D.FIFO` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K18 Multiple timelines |
| Engine vs host | engine: bit timing, start detect, sampling, parity, framing/break flags. host: bytes and meaning. |
| Notes | Full duplex = two independent timelines (a byte can arrive mid-transmission) -> two sequencers or one engine with two contexts. Base of ~25 catalogue entries. 115200 baud = 520.83 ticks -> rounding 521 gives -0.03% (fine); fractional divider only matters for odd rates at low tick counts. |

## 2. SPI controller, modes 0–3

| Field | Value |
|---|---|
| Catalogue | Sync serial; fit Tight; problem statement Required; HFT relevance 3; pins 4 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | FULL |
| Value carried by | value->level |
| Budget | 4 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.33 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | 2 ticks (0.03 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | CS low frames a transfer; n bits (8/16/24/32/any); CS high ends; modes 0-3 (CPOL idle level, CPHA sample edge) |
| Integrity | none in SPI itself (devices may add CRC, e.g. SD) |
| Hierarchy | bit -> word -> CS-framed transfer -> device command |
| Micro-sequence | CS low \| x(n){ DRV MOSI=SHO and SCK=leading-level (same tick) \| DLY Th \| SCK edge and SMP MISO -> SHI (sample k ticks late to cover partner tV + our 2-tick input sync) \| DLY Th } \| CS high. CPHA=0: first MOSI bit valid before first edge. |
| Primitives (12) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `C.CMD` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K16 Host command transaction |
| Engine vs host | engine: clock, shift both directions, CS. host: command bytes, device semantics. |
| Notes | Needs same-tick fusion of 'data out' with 'clock edge' (side-set). At 15 MHz SCK = 4 ticks/bit -> 2 ticks per half -> every instruction must also move the clock. Input sample delay must be programmable. |

## 3. SPI target, modes 0–3

| Field | Value |
|---|---|
| Catalogue | Sync serial; fit Tight; problem statement Required; HFT relevance 2; pins 4 |
| Role(s) analysed | Target |
| Timing reference | FOLLOW |
| Symbol code | NRZ |
| Electrical mode | IN PP TA |
| Interaction | FULL |
| Value carried by | value->level |
| Budget | 12 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 6.0, software 4.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 6 ticks (0.10 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | CS low starts; bits clocked by controller's SCK; CS high aborts at any point |
| Integrity | none |
| Hierarchy | bit -> word -> CS-framed transfer |
| Micro-sequence | WEDG CS fall (CPHA=0: DRV first MISO bit immediately) \| x(n){ WEDG SCK sample-edge: SMP MOSI -> SHI \| WEDG SCK shift-edge: DRV MISO=SHO } \| any time CS rise -> stop, release MISO (DIR in) |
| Primitives (15) | `P.DIR` `P.DRV` `P.SMP` `T.FOLW` `T.WEDG` `T.WPAT` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `C.IRQ` `C.RESP` `D.FIFO` `D.PRL` |
| Bricks | K02 Clocked shift, partner clock, K05 Line turnaround, K14 Autonomous target response |
| Engine vs host | engine: follow SCK, shift, abort on CS, MISO tri-state. host: preload replies, interpret commands. |
| Notes | Response deadline = half an SCK period minus partner setup; our latency 2 (sync) + 1 (logic) ticks + pads -> practical SCK <= 5-7 MHz. Wait-on-SCK must be abortable by CS (wait on a 2-pin condition). Reply must be preloaded. |

## 4. I2C controller (100 / 400 kHz)

| Field | Value |
|---|---|
| Catalogue | Two-wire; fit Comfortable; problem statement Required; HFT relevance 3; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MDROP MMASTER |
| Value carried by | value->level |
| Budget | 150 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 37.5, software 30.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | START (SDA falls while SCL high) \| 7-bit addr + R/W \| ACK \| bytes MSB first each + ACK/NACK \| repeated START \| STOP (SDA rises while SCL high); 10-bit addressing variant |
| Integrity | none (ACK/NACK only); SMBus adds PEC |
| Hierarchy | bit -> byte+ACK -> message (START..STOP) -> register transaction |
| Micro-sequence | START: OD SDA low (SCL high) \| DLY tHD;STA \| OD SCL low. bit: DLY hold \| OD SDA=SHO \| DLY tLOW \| release SCL \| WLV SCL high (clock stretching, TOUT) \| SMP SDA (read-back: arbitration lost if we released but read 0) -> SHI \| DLY tHIGH \| OD SCL low. ACK bit: release SDA, clock, SMP -> branch. STOP: OD SDA low \| release SCL \| WLV \| DLY tSU;STO \| release SDA. |
| Primitives (20) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `F.COND` `C.ARB` `C.BR` `C.CMD` `C.HS` `C.IRQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K15 Arbitration / read-back, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: conditions, bit timing, stretching, ACK sampling, arbitration loss. host: addresses, registers, retries. |
| Notes | Clock stretching = waiting on our own released clock line (needs read-back of an open-drain output). Same program shape serves SMBus/PMBus/IPMB/SFF/CMIS/DDC/SCCB/TM1637. |

## 5. I2C target

| Field | Value |
|---|---|
| Catalogue | Two-wire; fit Tight; problem statement Required; HFT relevance 2; pins 2 |
| Role(s) analysed | Target |
| Timing reference | FOLLOW |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 150 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 75.0, software 50.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 72 ticks (1.20 us) |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | same as controller, seen from the device side |
| Integrity | none |
| Hierarchy | bit -> byte+ACK -> message -> register map |
| Micro-sequence | background: WPAT START (SDA fall while SCL high) / STOP (SDA rise while SCL high) at ANY time -> restart state \| x(8){ WEDG SCL rise: SMP SDA -> SHI } \| ADR compare -> ACK: WEDG SCL fall \| DLY hold \| OD SDA low \| WEDG SCL fall \| release. read: x(8){ WEDG SCL fall \| DLY hold \| OD SDA=SHO \| WEDG SCL rise } \| release \| WEDG SCL rise: SMP master ACK -> branch. Not ready: hold SCL low (stretch) until host supplies byte. |
| Primitives (19) | `P.OD` `P.SMP` `T.DLY` `T.FOLW` `T.LONG` `T.WEDG` `T.WPAT` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.COND` `C.ADR` `C.BR` `C.HS` `C.IRQ` `C.RESP` `D.FIFO` `D.PRL` |
| Bricks | K02 Clocked shift, partner clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K14 Autonomous target response, K20 Long-interval timing |
| Engine vs host | engine: condition watch, address match, ACK, shifting, stretch. host: register model, data. |
| Notes | Needs a condition watcher running concurrently with shifting (START/STOP can come at any bit). Data must change only after the internal hold (~300 ns = 18 ticks) after SCL fall; deadline before next rise ~ tLOW - tSU;DAT (Fm: 1.2 us = 72 ticks) unless stretching. |

## 6. USB low-speed device

| Field | Value |
|---|---|
| Catalogue | USB; fit Tight; problem statement Stretch; HFT relevance 1; pins 2 |
| Role(s) analysed | Device |
| Timing reference | RECOV |
| Symbol code | NRZI MULTI |
| Electrical mode | TA CMP |
| Interaction | HALF MDROP |
| Value carried by | value->transition |
| Budget | 40 ticks/unit; 1 pin events; 4 data ops; 1 branches -> pin 40.0, software 8.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 300 ticks (5.00 us) |
| Longest interval | 600000 ticks (20 bits) |
| Framing | SYNC (KJKJKJKK) \| PID (4 bits + complement) \| fields \| CRC \| EOP (SE0 2 bit-times + J 1 bit-time); LSB first; tokens/data/handshake; keep-alive EOP each 1 ms; reset = SE0 >= 2.5 us detect; suspend after 3 ms idle |
| Integrity | CRC5 on tokens, CRC16 on data (residue checks), PID complement |
| Hierarchy | bit -> packet -> transaction (token, data, handshake) -> transfer (control/interrupt) -> enumeration |
| Micro-sequence | RX: WEDG J->K (start of packet) \| per bit: DPLL re-align on every transition; SMP at centre (tick 20 of 40) \| NRZI decode \| destuff (drop 0 after six 1s; seven 1s = error) \| SHI \| CRC update \| WPAT SE0 (both lines low) -> end; check residue. TX: DIR out \| x(bits){ stuff check -> NRZI -> CMP drive J/K \| DLY 40 } \| CMP SE0 x2 bits \| J 1 bit \| DIR in. |
| Primitives (31) | `P.CMP` `P.DIR` `P.DRV` `P.SMP` `T.DPLL` `T.IDLE` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `T.WPAT` `B.CNT` `B.MSYM` `B.NRZI` `B.SHI` `B.SHO` `B.STF` `I.CPL` `I.CRC` `F.COND` `F.PRE` `F.TERM` `C.ADR` `C.BR` `C.IRQ` `C.RESP` `C.SEQ` `C.TURN` `D.BUF` `D.FIFO` `D.PRL` |
| Bricks | K05 Line turnaround, K08 Self-clocked line code, K09 Stuffing / escaping, K10 Integrity accumulator, K11 Delimiter detect/generate, K14 Autonomous target response, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive |
| Engine vs host | engine: line coding, CRC, packet framing, auto ACK/NAK/DATA from preloaded endpoint buffers. host: descriptors, enumeration, SETUP handling. |
| Notes | 40 ticks/bit with 4 data ops/bit -> NRZI+stuff+CRC must be hardware. Turnaround deadline: device answers within ~7.5 bit-times of host EOP (~300 ticks), host is too slow -> autonomous response. |

## 7. USB low-speed host

| Field | Value |
|---|---|
| Catalogue | USB; fit Tight; problem statement Stretch; HFT relevance 1; pins 2 |
| Role(s) analysed | Host |
| Timing reference | RECOV ABS |
| Symbol code | NRZI MULTI |
| Electrical mode | TA CMP |
| Interaction | HALF MDROP |
| Value carried by | value->transition |
| Budget | 40 ticks/unit; 1 pin events; 4 data ops; 1 branches -> pin 40.0, software 8.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 720 ticks (12.00 us) |
| Longest interval | 600000 ticks (20 bits) |
| Framing | as device, plus host duties: SOF/keep-alive every 1 ms, reset (SE0 >= 10 ms), response timeout ~16-18 bit-times |
| Integrity | CRC5, CRC16, PID complement |
| Hierarchy | bit -> packet -> transaction -> transfer -> enumeration (host side) |
| Micro-sequence | same line coding as device \| T.SCHED keep-alive EOP each 1 ms \| T.LONG reset SE0 10 ms \| after token/data: TOUT waiting for device response, then ACK. |
| Primitives (32) | `P.CMP` `P.DIR` `P.DRV` `P.SMP` `T.DPLL` `T.IDLE` `T.KEEP` `T.LONG` `T.RATE` `T.SCHED` `T.TOUT` `T.WEDG` `T.WPAT` `B.CNT` `B.MSYM` `B.NRZI` `B.SHI` `B.SHO` `B.STF` `I.CPL` `I.CRC` `F.COND` `F.PRE` `F.TERM` `C.BR` `C.CMD` `C.IRQ` `C.RESP` `C.SEQ` `C.TURN` `D.BUF` `D.FIFO` |
| Bricks | K05 Line turnaround, K08 Self-clocked line code, K09 Stuffing / escaping, K10 Integrity accumulator, K11 Delimiter detect/generate, K16 Host command transaction, K17 No-underrun stream, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive, K22 Scheduled / absolute-time output |
| Engine vs host | engine: line code, CRC, keep-alive cadence, response timeout. host: enumeration, transfers. |
| Notes | Keep-alive is a bounded-stall constraint: device suspends after 3 ms without bus activity. |

## 8. 10BASE-T Ethernet

| Field | Value |
|---|---|
| Catalogue | Ethernet; fit Tight; problem statement Stretch; HFT relevance 2; pins 2 |
| Role(s) analysed | TX+RX |
| Timing reference | OWN RECOV |
| Symbol code | MAN |
| Electrical mode | CMP IN |
| Interaction | HALF |
| Value carried by | value->transition |
| Budget | 6 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 3.0, software 1.50 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 1440000 ticks (21 bits) |
| Framing | 7x 0x55 preamble + SFD 0xD5 \| DA SA type \| 46-1500 payload \| FCS \| TP_IDL end pulse; IFG >= 96 bit-times; NLP ~100 ns every 16+-8 ms when idle; LSB first |
| Integrity | CRC-32 FCS (residue check) |
| Hierarchy | bit -> byte -> frame; link integrity pulses |
| Micro-sequence | TX: x(bits){ CMP drive ~bit for 3 ticks \| CMP drive bit for 3 ticks (Manchester halves), optional pre-emphasis copies } \| TP_IDL \| T.SCHED NLP every 16 ms. RX: WEDG \| after a mid-bit edge ignore edges for ~4.5 ticks \| next edge = mid-bit, direction = bit -> SHI \| CRC \| carrier loss -> end. |
| Primitives (22) | `P.CMP` `P.DRV` `P.SMP` `T.DPLL` `T.IDLE` `T.KEEP` `T.LONG` `T.MEAS` `T.RATE` `T.SCHED` `T.WEDG` `B.CNT` `B.MAN` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.GAP` `F.PRE` `F.TERM` `D.BUF` `D.FIFO` |
| Bricks | K08 Self-clocked line code, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K17 No-underrun stream, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive, K22 Scheduled / absolute-time output |
| Engine vs host | engine: Manchester, CRC, preamble/SFD, NLP cadence. host: frame contents. |
| Notes | 6 ticks/bit: impossible in software (2 pin events + 2 ops per bit) -> Manchester coder and CRC-32 in hardware, frame buffer on chip (10 Mbit/s exceeds host link). Mid-frame underrun corrupts the frame (T.KEEP). |

## 9. JTAG (IEEE 1149.1)

| Field | Value |
|---|---|
| Catalogue | Debug; fit Tight; problem statement Suggested; HFT relevance 3; pins 5 |
| Role(s) analysed | Controller (probe) |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | FULL |
| Value carried by | value->level |
| Budget | 6 ticks/unit; 2 pin events; 2 data ops; 0 branches -> pin 3.0, software 1.50 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | 3 ticks (0.05 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | TAP state machine steered by TMS on TCK rise; TDI sampled on rise, TDO changes on fall; shift IR/DR LSB first; last bit with TMS=1; 5x TMS=1 resets |
| Integrity | none (IDCODE LSB=1, Capture-IR '01' as sanity checks) |
| Hierarchy | bit -> TMS path + shift -> scan (IR/DR) -> chain operations |
| Micro-sequence | x(n){ DRV TMS=bit_a, TDI=bit_b, TCK low (same tick) \| DLY Th \| TCK high \| SMP TDO (after sample delay) -> SHI \| DLY Th } ; TMS sequences: reset 11111, idle->Shift-DR 100, idle->Shift-IR 1100. |
| Primitives (13) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.RST` `C.CMD` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K16 Host command transaction |
| Engine vs host | engine: clocking with two output streams and one input stream. host: TAP navigation, chain discovery. |
| Notes | Two independent output bit streams per clock (TMS and TDI) -> shift 2 bits per step or TMS from program constants. Same shape: cJTAG(OScan1), SBW, BiSS, SSI. |

## 10. ARM SWD

| Field | Value |
|---|---|
| Catalogue | Debug; fit Tight; problem statement Suggested; HFT relevance 2; pins 2 |
| Role(s) analysed | Host |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | TA PP |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 15 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 7.5, software 3.75 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 15 ticks (0.25 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | line reset >= 50 ones \| JTAG-to-SWD 0xE79E \| line reset \| idle \| request 8 bits (start, APnDP, RnW, A[2:3], parity, stop, park) \| trn \| ACK 3 bits \| [trn] \| data 32 + parity \| [trn] |
| Integrity | request parity, data parity (even), ACK codes |
| Hierarchy | bit -> packet (request/ACK/data) -> DP/AP access -> memory access |
| Micro-sequence | x(8){ DRV SWDIO=SHO \| SWCLK low \| DLY \| SWCLK high } \| DIR in \| trn clock \| x(3){ clock \| SMP ACK } \| BR on ACK \| read: x(33){ clock \| SMP -> SHI } \| trn \| DIR out ; write: trn \| x(33){ DRV \| clock }. |
| Primitives (18) | `P.CLKO` `P.DIR` `P.DRV` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.PRE` `F.RST` `C.BR` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K16 Host command transaction |
| Engine vs host | engine: packet with turnaround, parity, ACK branch (WAIT retry). host: DP/AP/memory accesses. |
| Notes | Direction change mid-packet at fixed bit positions -> direction must be settable as cheaply as data (side-set of pindir). |

## 11. PS/2 keyboard / mouse

| Field | Value |
|---|---|
| Catalogue | Legacy input; fit Comfortable; problem statement Suggested; HFT relevance 1; pins 2 |
| Role(s) analysed | Host or device |
| Timing reference | FOLLOW OWN |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 3593 ticks/unit; 2 pin events; 2 data ops; 0 branches -> pin 1796.5, software 898.25 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 1200 ticks (20.00 us) |
| Longest interval | 600000 ticks (20 bits) |
| Framing | 11-bit frames: start 0, 8 data LSB first, odd parity, stop 1; host->device adds device ACK; device always clocks; host inhibits by holding CLK low >= 100 us; request-to-send = DATA low then release CLK |
| Integrity | odd parity |
| Hierarchy | bit -> byte -> command/response (0xFF reset -> FA AA, scan codes, mouse packets) |
| Micro-sequence | host RX: x(11){ WEDG CLK fall \| SMP DATA -> SHI } \| check start/parity/stop. host TX: OD CLK low (LONG 100 us) \| OD DATA low \| release CLK \| x(10){ WEDG CLK fall \| OD DATA=SHO } \| release DATA \| WEDG CLK fall \| SMP ACK. device: check CLK high >= 50 us \| x(11){ OD DATA=bit \| DLY 5-25 us \| OD CLK low 40 us \| release CLK \| WLV CLK high (host inhibit -> abort) }. |
| Primitives (23) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.FOLW` `T.IDLE` `T.LONG` `T.TOUT` `T.WEDG` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.RST` `F.STB` `F.STP` `C.BR` `C.CMD` `C.HS` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K04 Open-drain bit with feedback, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: bit timing, inhibit/RTS, parity. host: scan-code meaning. |
| Notes | Clock always from the device: role decides FOLLOW vs OWN. Same engine pattern as I2C target. |

## 12. CAN 2.0A/B

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Tight; problem statement Suggested; HFT relevance 1; pins 2 |
| Role(s) analysed | Node |
| Timing reference | RECOV |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | MMASTER BCAST INBIT |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 3 pin events; 4 data ops; 2 branches -> pin 20.0, software 8.57 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 12 ticks (0.20 us) |
| Longest interval | 1500 ticks (11 bits) |
| Framing | SOF \| 11-bit ID (or 29-bit with SRR/IDE) \| RTR \| IDE r0 \| DLC \| 0-8 bytes \| CRC-15 \| CRC delimiter \| ACK slot \| ACK delimiter \| EOF 7 recessive \| IFS 3; stuffing after 5 identical bits (SOF..CRC); error frames 6 dominant + 8 recessive |
| Integrity | CRC-15 (0x4599), stuff rule, form checks, ACK check, bit monitoring; error counters TEC/REC |
| Hierarchy | time quantum -> bit -> frame -> message; error confinement states |
| Micro-sequence | per bit (20 tq at 1 Mbit/s, 3 ticks each): at bit start DRV TXD=next (stuffed) bit \| during Sync/Prop: WEDG recessive->dominant -> hard sync (SOF) or resync by <= SJW \| at sample point SMP RXD \| RB compare (sent recessive read dominant in ID field = lost arbitration -> become receiver; elsewhere = bit error) \| destuff count \| SHI \| CRC update \| ACK slot: receiver with good CRC drives dominant in the same bit. |
| Primitives (23) | `P.DRV` `P.SMP` `T.DPLL` `T.IDLE` `T.RATE` `T.WEDG` `B.CNT` `B.RB` `B.SHI` `B.SHO` `B.STF` `I.CRC` `F.LEN` `F.PRE` `F.TERM` `C.ADR` `C.ARB` `C.BR` `C.INBIT` `C.IRQ` `C.RESP` `D.BUF` `D.FIFO` |
| Bricks | K08 Self-clocked line code, K09 Stuffing / escaping, K10 Integrity accumulator, K11 Delimiter detect/generate, K14 Autonomous target response, K15 Arbitration / read-back |
| Engine vs host | engine: bit timing, stuffing, CRC, arbitration, ACK, error frames. host: IDs, filters, payload. |
| Notes | Hardest per-bit coupling: resync + stuff + CRC + read-back + in-bit ACK inside one bit. At 1 Mbit/s 60 ticks/bit leaves ~12 ticks between sample point and next bit start for decisions -> helpers for stuff/CRC/compare. |

## 13. 1PPS output + edge timestamping

| Field | Value |
|---|---|
| Catalogue | Timing; fit Tight; problem statement —; HFT relevance 3; pins 1 |
| Role(s) analysed | Generator + capture |
| Timing reference | ABS |
| Symbol code | EVENT |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | event->time |
| Budget | 1 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 1.0, software 0.50 ticks/op (A: below 1 tick per operation - hardware datapath required) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | one rising edge per second (width 100 ms or us-scale); capture timestamps of external edges |
| Integrity | none |
| Hierarchy | event -> second |
| Micro-sequence | out: T.SCHED edge at next_second (counter compare, plus trim) \| DLY width \| DRV low. in: WEDG \| TS (fixed latency) \| push timestamp. |
| Primitives (10) | `P.DRV` `P.SMP` `T.DLY` `T.LONG` `T.SCHED` `T.TS` `T.WEDG` `C.IRQ` `D.ARITH` `D.FIFO` |
| Bricks | K12 Event timestamp / measure, K20 Long-interval timing, K22 Scheduled / absolute-time output |
| Engine vs host | engine: compare-and-fire, capture. host: servo, offsets. |
| Notes | Resolution requirement = 1 tick: capture must be hardware (counter latched by the input edge), not a polling loop. Needs a wide free-running counter (48 bits = 54 days). |

## 14. IRIG-B DCLS (B00x)

| Field | Value |
|---|---|
| Catalogue | Timing; fit Comfortable; problem statement —; HFT relevance 3; pins 1 |
| Role(s) analysed | Decode or generate |
| Timing reference | DUR ABS |
| Symbol code | PW MULTI |
| Electrical mode | IN PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 600000 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 300000.0, software 150000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 600000 ticks (20 bits) |
| Framing | 100 symbols/s; 3 widths: 0 = 2 ms, 1 = 5 ms, P(marker) = 8 ms; Pr + P1..P9,P0; two consecutive markers = frame start; on-time = leading edge of Pr; BCD fields LSB first; SBS 17 bits |
| Integrity | IEEE 1344/C37.118 parity in control field (optional) |
| Hierarchy | symbol -> 10-symbol group -> frame (1 s) -> time |
| Micro-sequence | RX: WEDG rise \| TS \| WEDG fall \| TS \| MEAS width \| CLS {2,5,8 ms} -> symbol \| marker pair -> frame sync, timestamp of Pr edge. TX: T.SCHED rise at symbol boundary \| DVAR width by symbol \| DRV low. |
| Primitives (20) | `P.DRV` `P.SMP` `T.CLS` `T.DVAR` `T.LONG` `T.MEAS` `T.SCHED` `T.TS` `T.WEDG` `B.CNT` `B.MSYM` `B.SHI` `B.SHO` `I.PAR` `F.FIX` `F.HIER` `F.PRE` `C.IRQ` `D.ARITH` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K20 Long-interval timing, K22 Scheduled / absolute-time output |
| Engine vs host | engine: width classification, marker sync, on-time timestamp. host: BCD decode. |
| Notes | Alphabet of 3 symbols -> symbol path wider than 1 bit (2 bits/symbol). |

## 15. IRIG-A DCLS

| Field | Value |
|---|---|
| Catalogue | Timing; fit Comfortable; problem statement —; HFT relevance 2; pins 1 |
| Role(s) analysed | Decode or generate |
| Timing reference | DUR ABS |
| Symbol code | PW MULTI |
| Electrical mode | IN PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 60000 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 30000.0, software 15000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 60000 ticks (16 bits) |
| Framing | IRIG-A: 1000 symbols/s, 0.2/0.5/0.8 ms widths, 100-symbol frame (0.1 s) |
| Integrity | optional parity |
| Hierarchy | symbol -> frame (0.1 s) |
| Micro-sequence | as IRIG-B with 10x shorter widths. |
| Primitives (19) | `P.DRV` `P.SMP` `T.CLS` `T.DVAR` `T.MEAS` `T.SCHED` `T.TS` `T.WEDG` `B.CNT` `B.MSYM` `B.SHI` `B.SHO` `I.PAR` `F.FIX` `F.HIER` `F.PRE` `C.IRQ` `D.ARITH` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K22 Scheduled / absolute-time output |
| Engine vs host | as IRIG-B |
| Notes | Same program as IRIG-B with different thresholds -> thresholds must be data/config, not code. |

## 16. IRIG-G DCLS

| Field | Value |
|---|---|
| Catalogue | Timing; fit Comfortable; problem statement —; HFT relevance 2; pins 1 |
| Role(s) analysed | Decode or generate |
| Timing reference | DUR ABS |
| Symbol code | PW MULTI |
| Electrical mode | IN PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 6000 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 3000.0, software 1500.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 6000 ticks (13 bits) |
| Framing | IRIG-G: 10 000 symbols/s, 20/50/80 us widths, 10 ms frame |
| Integrity | optional parity |
| Hierarchy | symbol -> frame (10 ms) |
| Micro-sequence | as IRIG-B with 100x shorter widths. |
| Primitives (19) | `P.DRV` `P.SMP` `T.CLS` `T.DVAR` `T.MEAS` `T.SCHED` `T.TS` `T.WEDG` `B.CNT` `B.MSYM` `B.SHI` `B.SHO` `I.PAR` `F.FIX` `F.HIER` `F.PRE` `C.IRQ` `D.ARITH` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K22 Scheduled / absolute-time output |
| Engine vs host | as IRIG-B |
| Notes | - |

## 17. NMEA-0183 time of day (ZDA/RMC, OCP $GxUTC)

| Field | Value |
|---|---|
| Catalogue | Timing; fit Comfortable; problem statement —; HFT relevance 3; pins 2 |
| Role(s) analysed | RX (GNSS -> us), TX optional |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | IN PP |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 521 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 521.0, software 173.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 12500 ticks (14 bits) |
| Framing | UART 4800-115200 8N1; ASCII sentence '$' talker+type ',' fields '*' 2 hex checksum CR LF |
| Integrity | XOR of chars between $ and * |
| Hierarchy | bit -> char -> sentence -> time message tied to PPS |
| Micro-sequence | UART RX \| char '$' starts sentence (TS of first char) \| XOR accumulate until '*' \| 2 hex digits \| CR LF. |
| Primitives (16) | `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.TS` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `I.XOR` `F.PRE` `F.STB` `F.STP` `F.TERM` `C.IRQ` `D.FIFO` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure |
| Engine vs host | engine: UART + optional XOR/'$' sync/timestamp. host: parse ASCII. |
| Notes | Pattern: async character stream + delimiter bytes + byte-level integrity. |

## 18. ToD messages (ITU-T G.8271 / CCSA style)

| Field | Value |
|---|---|
| Catalogue | Timing; fit Comfortable; problem statement —; HFT relevance 3; pins 2 |
| Role(s) analysed | RX/TX |
| Timing reference | ASYNC ABS |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 6250 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 6250.0, software 2083.33 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | 9600 baud default, one message per second starting <= 1 ms after the PPS edge; CCSA frame 'C' 'M' \| class \| id \| length (2B BE) \| payload \| FCS |
| Integrity | CRC-8 poly 0x31 init 0xFF reflected (verified vs examples) |
| Hierarchy | bit -> byte -> message (per second, tied to PPS) |
| Micro-sequence | TX: wait PPS (C.MENG with PPS engine) \| DLY < 1 ms \| UART TX message. RX: UART RX \| match 0x43 0x4D \| LEN \| CRC. |
| Primitives (20) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.LONG` `T.RATE` `T.SCHED` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.LEN` `F.PRE` `F.STB` `F.STP` `C.IRQ` `C.MENG` `D.FIFO` |
| Bricks | K03 Async character, K10 Integrity accumulator, K11 Delimiter detect/generate, K18 Multiple timelines, K20 Long-interval timing, K22 Scheduled / absolute-time output |
| Engine vs host | engine: UART, CRC, PPS alignment. host: payload. |
| Notes | Coupling between two engines (PPS and UART) by an event -> inter-engine signal. |

## 19. DCF77 time code (demodulated)

| Field | Value |
|---|---|
| Catalogue | Timing; fit Comfortable; problem statement —; HFT relevance 2; pins 1 |
| Role(s) analysed | Decode |
| Timing reference | DUR ABS |
| Symbol code | PW |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 60000000 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 30000000.0, software 15000000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 120000000 ticks (27 bits) |
| Framing | 1 symbol/s: carrier reduced 100 ms (0) or 200 ms (1); second 59 has no reduction -> minute marker; 59 bits BCD with 3 even parities |
| Integrity | even parity P1 P2 P3 |
| Hierarchy | symbol -> minute frame -> time for next minute |
| Micro-sequence | WEDG fall \| TS \| WEDG rise \| MEAS low width \| CLS (threshold 150 ms) -> SHI \| IDLE > 1.5 s -> minute marker (frame start). |
| Primitives (16) | `P.SMP` `T.CLS` `T.FILT` `T.IDLE` `T.LONG` `T.MEAS` `T.TS` `T.WEDG` `B.CNT` `B.SHI` `I.PAR` `F.FIX` `F.GAP` `F.HIER` `D.ARITH` `D.FIFO` |
| Bricks | K07 Duration-coded receive, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K20 Long-interval timing |
| Engine vs host | engine: widths, gap detection. host: BCD/parity. |
| Notes | Seconds-scale intervals (up to 2 s = 1.2e8 ticks, 27 bits). Noisy receiver output -> debounce. |

## 20. WWVB time code (demodulated)

| Field | Value |
|---|---|
| Catalogue | Timing; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Decode |
| Timing reference | DUR ABS |
| Symbol code | PW MULTI |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 60000000 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 30000000.0, software 15000000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | 1 symbol/s: power reduced 0.2 s (0), 0.5 s (1), 0.8 s (marker); markers at 0,9,19..59; two markers = minute start |
| Integrity | none (fields + DST/leap info) |
| Hierarchy | symbol -> minute frame |
| Micro-sequence | as IRIG-B with 1 s symbols. |
| Primitives (15) | `P.SMP` `T.CLS` `T.FILT` `T.LONG` `T.MEAS` `T.TS` `T.WEDG` `B.CNT` `B.MSYM` `B.SHI` `F.FIX` `F.HIER` `F.PRE` `D.ARITH` `D.FIFO` |
| Bricks | K07 Duration-coded receive, K11 Delimiter detect/generate, K12 Event timestamp / measure, K20 Long-interval timing |
| Engine vs host | engine: classification. host: fields. |
| Notes | Same 3-symbol width code as IRIG at 1000x slower -> one program, different constants. |

## 21. MSF / JJY time codes (demodulated)

| Field | Value |
|---|---|
| Catalogue | Timing; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Decode |
| Timing reference | DUR ABS |
| Symbol code | PW MULTI |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 60000000 ticks/unit; 3 pin events; 2 data ops; 1 branches -> pin 20000000.0, software 12000000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | MSF: carrier off 100/200/300 ms or off-on-off pattern -> (A,B) bit pairs; minute = 500 ms off. JJY: inverted (carrier ON 0.8/0.5/0.2 s) |
| Integrity | odd parities (MSF B bits); JJY parities |
| Hierarchy | symbol (2 bits) -> minute frame |
| Micro-sequence | WEDG \| TS \| MEAS each off/on segment within the second \| CLS pattern -> (A,B) symbol. |
| Primitives (17) | `P.INV` `P.SMP` `T.CLS` `T.FILT` `T.LONG` `T.MEAS` `T.TS` `T.WEDG` `B.CNT` `B.MSYM` `B.SHI` `I.PAR` `F.FIX` `F.HIER` `F.PRE` `D.ARITH` `D.FIFO` |
| Bricks | K07 Duration-coded receive, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K20 Long-interval timing |
| Engine vs host | engine: segment widths. host: decode. |
| Notes | MSF needs more than one pulse per symbol (pattern of widths), JJY needs inversion. |

## 22. 10 MHz reference monitor (frequency/phase)

| Field | Value |
|---|---|
| Catalogue | Timing; fit Tight; problem statement —; HFT relevance 3; pins 1 |
| Role(s) analysed | Measure |
| Timing reference | ABS |
| Symbol code | EVENT |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | event->time |
| Budget | 6 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 6.0, software 3.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | continuous 10 MHz square wave; gate from PPS or N ticks |
| Integrity | none |
| Hierarchy | edge -> gate interval -> frequency/phase |
| Micro-sequence | count edges in gate (one edge every 6 ticks) \| TS first and last edge (reciprocal counting) \| phase = TS(first edge after PPS) - TS(PPS). |
| Primitives (10) | `P.SMP` `T.LONG` `T.MEAS` `T.SCHED` `T.TS` `T.WEDG` `B.CNT` `C.MENG` `D.ARITH` `D.FIFO` |
| Bricks | K12 Event timestamp / measure, K18 Multiple timelines, K20 Long-interval timing, K22 Scheduled / absolute-time output |
| Engine vs host | engine: edge counter + captures. host: ppb arithmetic. |
| Notes | An edge every 6 ticks leaves no room for a software loop of >2 instructions per edge -> hardware edge counter / capture. |

## 23. PPS-to-PPS interval / drift logger

| Field | Value |
|---|---|
| Catalogue | Timing; fit Tight; problem statement —; HFT relevance 3; pins 2 |
| Role(s) analysed | Measure |
| Timing reference | ABS |
| Symbol code | EVENT |
| Electrical mode | IN |
| Interaction | SIMPLEX |
| Value carried by | event->time |
| Budget | 1 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 1.0, software 0.50 ticks/op (A: below 1 tick per operation - hardware datapath required) |
| Deadline | none for the engine |
| Longest interval | 60000000 ticks (26 bits) |
| Framing | two PPS inputs |
| Integrity | none |
| Hierarchy | event pair -> interval series |
| Micro-sequence | WEDG A \| TS \| WEDG B \| TS \| subtract. |
| Primitives (8) | `P.SMP` `T.LONG` `T.MEAS` `T.TS` `T.WEDG` `C.MENG` `D.ARITH` `D.FIFO` |
| Bricks | K12 Event timestamp / measure, K18 Multiple timelines, K20 Long-interval timing |
| Engine vs host | engine: two captures. host: statistics. |
| Notes | Two simultaneous captures -> two capture channels or a 2-pin wait-any with source tag. |

## 24. E1 framing (2.048 Mbit/s, via LIU)

| Field | Value |
|---|---|
| Catalogue | Telecom; fit Tight; problem statement —; HFT relevance 2; pins 4 |
| Role(s) analysed | TX+RX via LIU |
| Timing reference | FOLLOW OWN |
| Symbol code | NRZ |
| Electrical mode | IN PP |
| Interaction | SIMPLEX FULL |
| Value carried by | value->level |
| Budget | 29 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 29.0, software 9.67 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 7680 ticks (13 bits) |
| Framing | 256-bit frames (32 timeslots x 8) at 8000/s; TS0 alternates FAS x0011011 / NFAS x1A...; CRC-4 multiframe of 16 frames; TS16 CAS multiframe |
| Integrity | CRC-4 over sub-multiframe, E-bits |
| Hierarchy | bit -> timeslot -> frame -> multiframe |
| Micro-sequence | RX: x(bits){ WEDG RXC \| SMP RXD -> SHI } \| sliding FAS search (7-bit compare at every bit position until 3 confirmations) \| count 256 per frame \| CRC-4. TX: on own/LIU clock: SHO per bit. |
| Primitives (18) | `P.CLKO` `P.DRV` `P.SMP` `T.FOLW` `T.FRAC` `T.WEDG` `B.CNT` `B.SHI` `B.SHO` `I.CRC` `F.FIX` `F.HIER` `F.PRE` `C.IRQ` `C.MENG` `D.ARITH` `D.BUF` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K10 Integrity accumulator, K11 Delimiter detect/generate, K18 Multiple timelines |
| Engine vs host | engine: alignment, framing, CRC-4, TS0 extraction. host: alarms, selected timeslots. |
| Notes | Alignment = sliding pattern match on a bitstream (compare shift register with pattern every bit). Payload 2 Mbit/s exceeds host link -> process TS0 only or loop back. |

## 25. T1 framing (1.544 Mbit/s, via LIU)

| Field | Value |
|---|---|
| Catalogue | Telecom; fit Tight; problem statement —; HFT relevance 2; pins 4 |
| Role(s) analysed | TX+RX via LIU |
| Timing reference | FOLLOW OWN |
| Symbol code | NRZ |
| Electrical mode | IN PP |
| Interaction | SIMPLEX FULL |
| Value carried by | value->level |
| Budget | 39 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 39.0, software 13.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 7720 ticks (13 bits) |
| Framing | 193-bit frames (F bit + 24x8) at 8000/s; SF: Ft/Fs patterns over 12 frames; ESF: FPS 001011 over 24 frames, CRC-6, FDL |
| Integrity | CRC-6 (ESF) |
| Hierarchy | bit -> timeslot -> frame -> (extended) superframe |
| Micro-sequence | as E1: follow LIU clock, count 193, search F-bit pattern spread over frames, CRC-6. |
| Primitives (18) | `P.CLKO` `P.DRV` `P.SMP` `T.FOLW` `T.FRAC` `T.WEDG` `B.CNT` `B.SHI` `B.SHO` `I.CRC` `F.FIX` `F.HIER` `F.PRE` `C.IRQ` `C.MENG` `D.ARITH` `D.BUF` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K10 Integrity accumulator, K11 Delimiter detect/generate, K18 Multiple timelines |
| Engine vs host | as E1 |
| Notes | Framing pattern is spread one bit per frame -> pattern match across frames (state over 193-bit strides). |

## 26. MDIO Clause 22

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 3; pins 2 |
| Role(s) analysed | Controller (STA) |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP TA |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 24 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 12.0, software 8.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 18 ticks (0.30 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | PRE 32x1 \| ST 01 \| OP 10 read/01 write \| PHYAD 5 \| REGAD 5 \| TA (write 10; read Z0) \| DATA 16 \| idle Z; MSB first |
| Integrity | none |
| Hierarchy | bit -> 64-bit frame -> register access |
| Micro-sequence | x(32){ DRV 1 \| MDC pulse } \| x(14){ DRV SHO \| MDC pulse } \| read: DIR in \| 2 TA clocks \| x(16){ MDC rise \| SMP (data valid 0-300 ns after rise) -> SHI } ; write: x(18){ DRV \| MDC }. |
| Primitives (15) | `P.CLKO` `P.DIR` `P.DRV` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.FIX` `F.PRE` `C.CMD` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K11 Delimiter detect/generate, K16 Host command transaction |
| Engine vs host | engine: frame. host: PHY register semantics. |
| Notes | Clean example of 'clocked shift + turnaround at fixed bit position'. |

## 27. MDIO Clause 45

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 3; pins 2 |
| Role(s) analysed | Controller (STA) |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP TA |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 24 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 12.0, software 8.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 18 ticks (0.30 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | ST 00 \| OP 00 addr/01 write/11 read/10 read-inc \| PRTAD 5 \| DEVAD 5 \| TA \| 16 bits; two frames per access |
| Integrity | none |
| Hierarchy | bit -> frame -> address frame + data frame |
| Micro-sequence | as Clause 22 with different header constants. |
| Primitives (16) | `P.CLKO` `P.DIR` `P.DRV` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.FIX` `F.PRE` `C.CMD` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K11 Delimiter detect/generate, K16 Host command transaction |
| Engine vs host | as Clause 22 |
| Notes | Header fields are constants -> same program, different data. |

## 28. SFP/SFP+ management (SFF-8472)

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 3; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 150 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 37.5, software 30.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | I2C at 0x50 (A0h) and 0x51 (A2h); register reads of ID and diagnostics |
| Integrity | checksums CC_BASE/CC_EXT/CC_DMI (host) |
| Hierarchy | I2C message -> memory map |
| Micro-sequence | I2C controller program; host does memory-map semantics. |
| Primitives (18) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.COND` `C.BR` `C.CMD` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: I2C. host: everything else. |
| Notes | Engine-identical to I2C controller: value is in host software. |

## 29. QSFP management (SFF-8636)

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 3; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 150 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 37.5, software 30.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | I2C 0x50, lower page + paged upper pages (byte 127 page select) |
| Integrity | CC bytes (host) |
| Hierarchy | I2C -> paged memory map |
| Micro-sequence | I2C controller program. |
| Primitives (18) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.COND` `C.BR` `C.CMD` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | as SFF-8472 |
| Notes | - |

## 30. CMIS (QSFP-DD / OSFP)

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 3; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MDROP |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 4 pin events; 1 data ops; 0 branches -> pin 15.0, software 12.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | I2C 0x50 up to 1 MHz, banked/paged; module and data-path state machines polled by host |
| Integrity | none at wire level |
| Hierarchy | I2C -> paged map -> module state machine |
| Micro-sequence | I2C controller program at Fm+. |
| Primitives (18) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.LONG` `T.RATE` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.COND` `C.BR` `C.CMD` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K04 Open-drain bit with feedback, K11 Delimiter detect/generate, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | as SFF-8472 |
| Notes | - |

## 31. Optic module control pins (TX_DISABLE, LOS, MOD_ABS, RESET, LPMODE, INT)

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 3; pins 6 |
| Role(s) analysed | Controller |
| Timing reference | ABS |
| Symbol code | EVENT |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | event->time |
| Budget | 60 ticks/unit; 1 pin events; 0 data ops; 1 branches -> pin 60.0, software 60.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 600000 ticks (20 bits) |
| Framing | level pins: TX_DISABLE/ResetL/LPMode out; LOS/TX_FAULT/MOD_ABS/IntL/ModPrsL in |
| Integrity | none |
| Hierarchy | event -> host interrupt |
| Micro-sequence | outputs: DRV with timed pulses (ResetL >= 10 us). inputs: FILT \| WEDG any of several pins \| TS \| push (pin id, level, time). |
| Primitives (10) | `P.DRV` `P.SMP` `T.DLY` `T.FILT` `T.LONG` `T.TS` `T.WEDG` `T.WPAT` `C.IRQ` `D.FIFO` |
| Bricks | K12 Event timestamp / measure, K20 Long-interval timing |
| Engine vs host | engine: debounce, edge events with timestamps, timed pulses. host: policy. |
| Notes | Wait-for-any-of-N-pins with identification of which pin changed. |

## 32. SMBus (PEC, ALERT, timeouts)

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 2; pins 3 |
| Role(s) analysed | Controller and target |
| Timing reference | OWN FOLLOW |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MDROP MMASTER |
| Value carried by | value->level |
| Budget | 150 ticks/unit; 4 pin events; 2 data ops; 0 branches -> pin 37.5, software 25.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | I2C framing + SMBus protocols (quick, send/receive byte, read/write byte/word, block, process call); PEC byte; ALERT# line; clock-low timeout 25-35 ms |
| Integrity | PEC = CRC-8 poly 0x07 over all bytes incl. address |
| Hierarchy | bit -> byte -> SMBus protocol -> device command |
| Micro-sequence | I2C program + CRC-8 update per bit/byte + TOUT on SCL low > 25 ms (reset interface) + ALERT# WEDG -> IRQ. |
| Primitives (25) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.FOLW` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `T.WLV` `T.WPAT` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.CRC` `F.COND` `C.ADR` `C.ARB` `C.BR` `C.CMD` `C.HS` `C.IRQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K04 Open-drain bit with feedback, K10 Integrity accumulator, K11 Delimiter detect/generate, K15 Arbitration / read-back, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: I2C + PEC + timeouts. host: protocol semantics. |
| Notes | CRC in the shift path (bitwise update while shifting). |

## 33. PMBus 1.3

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 2; pins 3 |
| Role(s) analysed | Controller and target |
| Timing reference | OWN FOLLOW |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MDROP MMASTER |
| Value carried by | value->level |
| Budget | 60 ticks/unit; 4 pin events; 2 data ops; 0 branches -> pin 15.0, software 10.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | SMBus at 100k/400k/1M; command codes; LINEAR11/16 data formats |
| Integrity | PEC CRC-8 |
| Hierarchy | SMBus -> PMBus command -> telemetry |
| Micro-sequence | as SMBus. |
| Primitives (25) | `P.CLKO` `P.OD` `P.SMP` `T.DLY` `T.FOLW` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `T.WLV` `T.WPAT` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.CRC` `F.COND` `C.ADR` `C.ARB` `C.BR` `C.CMD` `C.HS` `C.IRQ` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K04 Open-drain bit with feedback, K10 Integrity accumulator, K11 Delimiter detect/generate, K15 Arbitration / read-back, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: SMBus. host: LINEAR11 arithmetic. |
| Notes | - |

## 34. IPMB

| Field | Value |
|---|---|
| Catalogue | Management; fit Comfortable; problem statement —; HFT relevance 2; pins 2 |
| Role(s) analysed | Controller and target (both at once) |
| Timing reference | OWN FOLLOW |
| Symbol code | NRZ |
| Electrical mode | OD |
| Interaction | HALF MMASTER |
| Value carried by | value->level |
| Budget | 600 ticks/unit; 4 pin events; 2 data ops; 0 branches -> pin 150.0, software 100.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2100000 ticks (22 bits) |
| Framing | I2C 100 kHz multi-master, write-only messages: rsSA \| netFn/LUN \| chk1 \| rqSA \| seq/LUN \| cmd \| data \| chk2 |
| Integrity | two's-complement checksums |
| Hierarchy | bit -> byte -> IPMB message (request/response pair) |
| Micro-sequence | listener (I2C target at own address) always active on the same pins + controller (to send) with arbitration; response sent later as a new controller write. |
| Primitives (27) | `P.CLKO` `P.OD` `P.SHR` `P.SMP` `T.DLY` `T.FOLW` `T.LONG` `T.RATE` `T.TOUT` `T.WEDG` `T.WLV` `T.WPAT` `B.CNT` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.SUM` `F.COND` `C.ADR` `C.ARB` `C.BR` `C.CMD` `C.HS` `C.IRQ` `C.MENG` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K04 Open-drain bit with feedback, K10 Integrity accumulator, K11 Delimiter detect/generate, K15 Arbitration / read-back, K16 Host command transaction, K18 Multiple timelines, K20 Long-interval timing |
| Engine vs host | engine: target listener + controller. host: messages. |
| Notes | Two roles on the same two wires at once -> two sequencers sharing pins (P.SHR) or one program switching roles. |
