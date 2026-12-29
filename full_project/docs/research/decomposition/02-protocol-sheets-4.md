# Protocol decomposition sheets, IDs 103-134

Codes are defined in 01-vocabulary.md. Ticks are 60 MHz ticks (16.67 ns).


## 103. SENT (SAE J2716)

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Receive or send |
| Timing reference | DUR |
| Symbol code | PD MULTI |
| Electrical mode | IN PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 180 ticks/unit; 1 pin events; 3 data ops; 0 branches -> pin 180.0, software 45.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 138240 ticks (18 bits) |
| Framing | unit tick 3 us (3-90 us, +-20% clock tolerance); every pulse falling-edge to falling-edge; low part >= 4 ticks; sync/calibration 56 ticks \| status nibble \| 1-6 data nibbles (12+v ticks each) \| CRC nibble \| optional pause pulse |
| Integrity | CRC-4 (x^4+x^3+x^2+1, seed 0101) over data nibbles; slow-channel serial messages over 16/18 frames with own CRC |
| Hierarchy | nibble -> frame -> slow-channel message |
| Micro-sequence | RX: WEDG fall \| TS \| period \| first: sync (56 units) -> learn unit = period/56 (LRN) \| each next: nibble = round(period/unit) - 12 (CLS by arithmetic, 16 levels) \| CRC. TX: DRV low 5 units \| high rest \| period = (12+v) units (DVAR). |
| Primitives (18) | `P.DRV` `P.SMP` `T.CLS` `T.DVAR` `T.LONG` `T.LRN` `T.MEAS` `T.TS` `T.WEDG` `B.CNT` `B.MSYM` `B.SHI` `B.SHO` `I.CRC` `F.FIX` `F.PRE` `D.ARITH` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K20 Long-interval timing |
| Engine vs host | engine: period capture and nibble conversion. host: signals. |
| Notes | 16-level duration code: classification is scale-and-subtract, not a threshold; needs division or ratio by the learned unit. |

## 104. PSI5

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Receive (ECU side) |
| Timing reference | RECOV ABS |
| Symbol code | MAN |
| Electrical mode | XCVR |
| Interaction | SIMPLEX |
| Value carried by | value->transition |
| Budget | 480 ticks/unit; 2 pin events; 2 data ops; 0 branches -> pin 240.0, software 120.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 30000 ticks (15 bits) |
| Framing | sensor -> ECU current-modulated Manchester 125 (189) kbit/s via interface IC; ECU sync pulse by voltage modulation; frame: 2 start bits \| 10-28 data bits LSB first \| parity or CRC-3; time slots after sync |
| Integrity | even parity or CRC-3 (x^3+x+1, seed 111) |
| Hierarchy | bit -> frame -> slot schedule |
| Micro-sequence | T.SCHED sync pulse \| for each slot: WEDG start \| Manchester decode (DPLL) \| SHI \| CRC-3. |
| Primitives (15) | `P.DRV` `P.SMP` `T.DLY` `T.DPLL` `T.SCHED` `T.WEDG` `B.CNT` `B.MAN` `B.ORD` `B.SHI` `I.CRC` `I.PAR` `F.FIX` `F.PRE` `D.FIFO` |
| Bricks | K08 Self-clocked line code, K10 Integrity accumulator, K11 Delimiter detect/generate, K22 Scheduled / absolute-time output |
| Engine vs host | engine: decode. host: values. |
| Notes | Low confidence on details (see protocols/ref). |

## 105. J1850 VPW

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Node |
| Timing reference | DUR |
| Symbol code | PW MULTI |
| Electrical mode | XCVR |
| Interaction | HALF MMASTER |
| Value carried by | value->duration |
| Budget | 3840 ticks/unit; 1 pin events; 2 data ops; 1 branches -> pin 3840.0, software 1280.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 12000 ticks (200.00 us) |
| Longest interval | 16800 ticks (15 bits) |
| Framing | 10.4 kbit/s VPW: symbols short 64 us / long 128 us, alternating active/passive; 1 = short active or long passive, 0 = long active or short passive; SOF active 200 us; EOD passive 200 us; EOF passive 280 us; header 1/3 B; CRC-8; optional in-frame response (IFR) after EOD |
| Integrity | CRC-8 SAE J1850 (verified) |
| Hierarchy | symbol -> bit -> byte -> frame (+IFR) |
| Micro-sequence | TX: x{ DRV level (alternates) \| DLY duration from (bit, level) (DVAR) \| RB (arbitration: active wins) }. RX: WEDG \| TS \| MEAS \| CLS with current level -> bit or SOF/EOD/EOF. |
| Primitives (22) | `P.DRV` `P.SHR` `P.SMP` `T.CLS` `T.DVAR` `T.IDLE` `T.MEAS` `T.TS` `T.WEDG` `B.CNT` `B.MSYM` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.CRC` `F.PRE` `F.TERM` `C.ARB` `C.BR` `C.RESP` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K15 Arbitration / read-back |
| Engine vs host | engine: symbol codec, arbitration. host: messages. |
| Notes | Bit value depends on (level, duration) pair. |

## 106. J1850 PWM

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Node |
| Timing reference | OWN DUR |
| Symbol code | PW MULTI |
| Electrical mode | XCVR |
| Interaction | HALF MMASTER |
| Value carried by | value->duration |
| Budget | 1440 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 720.0, software 360.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 12000 ticks (200.00 us) |
| Longest interval | 4320 ticks (13 bits) |
| Framing | 41.6 kbit/s: bit 24 us, 1 = active 8 us, 0 = active 16 us; SOF active 32 us + passive to 48 us; EOD 48 us; EOF 72 us; differential bus; CRC-8; IFR |
| Integrity | CRC-8 SAE J1850 |
| Hierarchy | bit -> byte -> frame |
| Micro-sequence | TX: DRV active \| DLY (bit ? 8 : 16 us) \| DRV passive \| RB \| DLY rest. RX: WEDG \| DLY 12 us \| SMP (active still = 0). |
| Primitives (20) | `P.DRV` `P.SHR` `P.SMP` `T.DLY` `T.DVAR` `T.IDLE` `T.WEDG` `B.CNT` `B.MSYM` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.CRC` `F.PRE` `F.TERM` `C.ARB` `C.BR` `C.RESP` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K10 Integrity accumulator, K11 Delimiter detect/generate, K15 Arbitration / read-back |
| Engine vs host | as VPW |
| Notes | - |

## 107. CAN FD (2 Mbit/s data phase)

| Field | Value |
|---|---|
| Catalogue | Automotive; fit Tight; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Node |
| Timing reference | RECOV |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | MMASTER BCAST INBIT |
| Value carried by | value->level |
| Budget | 30 ticks/unit; 3 pin events; 4 data ops; 2 branches -> pin 10.0, software 4.29 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 6 ticks (0.10 us) |
| Longest interval | 1500 ticks (11 bits) |
| Framing | Classical CAN arbitration at 500k-1M then BRS switches to 2 Mbit/s data phase until CRC delimiter; FDF/res/BRS/ESI bits; DLC 9-15 -> 12-64 bytes; stuff count field; fixed stuff bits in CRC field; CRC-17 / CRC-21 |
| Integrity | CRC-17 (0x1685B) / CRC-21 (0x102899), stuff count with parity |
| Hierarchy | bit (two rates) -> frame |
| Micro-sequence | as CAN, plus at BRS sample point: RSW to data rate; transmitter delay compensation: secondary sample point = measured TXD->RXD loop delay + offset (MEAS once per frame). |
| Primitives (26) | `P.DRV` `P.SMP` `T.DPLL` `T.IDLE` `T.MEAS` `T.RATE` `T.RSW` `T.WEDG` `B.CNT` `B.RB` `B.SHI` `B.SHO` `B.STF` `I.CRC` `F.LEN` `F.PRE` `F.TERM` `C.ADR` `C.ARB` `C.BR` `C.INBIT` `C.IRQ` `C.RESP` `D.BUF` `D.FIFO` `D.LUT` |
| Bricks | K08 Self-clocked line code, K09 Stuffing / escaping, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K14 Autonomous target response, K15 Arbitration / read-back, K19 Mid-stream rate/mode switch |
| Engine vs host | as CAN |
| Notes | Read-back compare point moves by a measured delay -> sample point must be data-driven. |

## 108. DALI / DALI-2

| Field | Value |
|---|---|
| Catalogue | Lighting; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller (and gear emulation) |
| Timing reference | RECOV ASYNC |
| Symbol code | MAN |
| Electrical mode | XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->transition |
| Budget | 50000 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 25000.0, software 16666.67 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 180000 ticks (3000.00 us) |
| Longest interval | 562500 ticks (20 bits) |
| Framing | 1200 bit/s Manchester, Te = 416.7 us; forward frame: start (1) + 16 bits (24 for DALI-2 input devices) + >= 4 Te idle stop; backward frame: start + 8 bits, sent 2.9-9.2 ms after forward; config commands sent twice within 100 ms; DALI-2 collision detection |
| Integrity | send-twice redundancy for configuration commands; no checksum |
| Hierarchy | half-bit -> bit -> forward/backward frame -> command |
| Micro-sequence | TX: x(bits){ DRV ~b \| DLY Te \| DRV b \| DLY Te } \| idle. RX: WEDG start \| DLY 3/4 bit \| SMP (Manchester by delayed sampling) per bit \| gap -> end. backward: TOUT window. |
| Primitives (21) | `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.IDLE` `T.LONG` `T.TOUT` `T.WEDG` `B.CNT` `B.MAN` `B.ORD` `B.RB` `B.SHI` `B.SHO` `I.CPL` `F.GAP` `F.STB` `C.ADR` `C.BR` `C.RESP` `D.FIFO` |
| Bricks | K03 Async character, K08 Self-clocked line code, K10 Integrity accumulator, K11 Delimiter detect/generate, K14 Autonomous target response, K15 Arbitration / read-back, K20 Long-interval timing |
| Engine vs host | engine: Manchester frames. host: commands. |
| Notes | Manchester with a start bit can be decoded with edge-sync + delayed sampling (no DPLL needed at low rate). |

## 109. ARINC 429

| Field | Value |
|---|---|
| Catalogue | Avionics; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | TX+RX |
| Timing reference | RECOV |
| Symbol code | RZ |
| Electrical mode | CMP IN XCVR |
| Interaction | SIMPLEX |
| Value carried by | value->pin/lane, value->pulse presence |
| Budget | 600 ticks/unit; 2 pin events; 2 data ops; 0 branches -> pin 300.0, software 150.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 2400 ticks (12 bits) |
| Framing | 32-bit words, bipolar RZ: each bit HI (1) or LO (0) for half a bit then NULL; 100 kbit/s or 12.5 kbit/s; >= 4 bit-times NULL between words; bit 1 first; label bits 1-8 sent with label MSB first (reversed vs data); SDI, data, SSM, odd parity |
| Integrity | odd parity bit 32 |
| Hierarchy | bit -> 32-bit word |
| Micro-sequence | TX: x(32){ CMP drive line A (1) or B (0) (PSEL) \| DLY Tb/2 \| CMP NULL \| DLY Tb/2 } \| NULL 4 bits. RX: WPAT ONE or ZERO input active \| which -> bit \| SHI \| gap -> word end. |
| Primitives (17) | `P.CMP` `P.DRV` `P.SMP` `T.IDLE` `T.RATE` `T.WEDG` `T.WPAT` `B.CNT` `B.ORD` `B.PSEL` `B.RZ` `B.SHI` `B.SHO` `I.PAR` `F.FIX` `F.GAP` `D.FIFO` |
| Bricks | K10 Integrity accumulator, K11 Delimiter detect/generate, K21 Modulated / multi-pin symbol drive |
| Engine vs host | engine: word codec. host: labels. |
| Notes | Per-field bit order (label reversed) -> bit-reverse on a sub-field. |

## 110. MIL-STD-1553B

| Field | Value |
|---|---|
| Catalogue | Avionics; fit Tight; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | BC or RT |
| Timing reference | RECOV |
| Symbol code | MAN MULTI |
| Electrical mode | CMP XCVR |
| Interaction | HALF MDROP |
| Value carried by | value->transition |
| Budget | 60 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 30.0, software 15.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 240 ticks (4.00 us) |
| Longest interval | 840 ticks (10 bits) |
| Framing | 1 Mbit/s Manchester II; 20-bit words: 3-bit-time sync (command/status: + then -, data: - then +) \| 16 bits MSB first \| odd parity; RT response 4-12 us; gap >= 4 us; no-response timeout 14 us |
| Integrity | odd parity per word |
| Hierarchy | half-bit -> word (with sync type) -> message (command, data, status) |
| Micro-sequence | TX: CMP sync pattern (MSYM) \| x(17){ CMP ~b 30 ticks \| CMP b 30 ticks }. RX: WPAT sync (1.5 us level) -> word type \| Manchester decode (DPLL) \| parity. RT role: ADR + auto status word within 4-12 us. |
| Primitives (25) | `P.CMP` `P.DE` `P.DRV` `P.SMP` `T.DPLL` `T.IDLE` `T.MEAS` `T.RATE` `T.TOUT` `T.WEDG` `B.CNT` `B.MAN` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.FIX` `F.PRE` `C.ADR` `C.BR` `C.RESP` `C.TURN` `D.FIFO` `D.PRL` |
| Bricks | K05 Line turnaround, K08 Self-clocked line code, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K14 Autonomous target response, K21 Modulated / multi-pin symbol drive |
| Engine vs host | engine: words, response timing. host: message semantics. |
| Notes | Sync symbol = deliberate Manchester violation (non-binary symbol). RT reply deadline 240-720 ticks -> autonomous. |

## 111. BiSS-C encoders

| Field | Value |
|---|---|
| Catalogue | Motion; fit Tight; problem statement —; HFT relevance 1; pins 4 |
| Role(s) analysed | Master |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN XCVR |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 12 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 6.0, software 3.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 1200 ticks (11 bits) |
| Framing | MA idle high, SLO idle high; master clocks; slave ACK (SLO low, possibly several clocks = processing/line delay) \| start 1 \| CDS \| data MSB first \| nE \| nW \| CRC-6 inverted; then timeout (SLO low then high); CDM via MA level during timeout |
| Integrity | CRC-6 (x^6+x+1) inverted |
| Hierarchy | bit -> frame -> control-channel message (CDS/CDM over many frames) |
| Micro-sequence | x{ clock MA \| SMP SLO } until start bit (clock-until-pattern, counts line delay) \| x(n){ clock \| SMP -> SHI } \| stop clock \| WLV SLO high (TOUT) with MA = CDM. |
| Primitives (15) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.MEAS` `T.RATE` `T.TOUT` `T.WLV` `B.CNT` `B.ORD` `B.SHI` `I.CRC` `F.PRE` `C.BR` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure |
| Engine vs host | engine: frame. host: register channel. |
| Notes | 'Keep clocking until a pattern appears' is a loop that must emit a clock edge on each iteration. |

## 112. SSI absolute encoders

| Field | Value |
|---|---|
| Catalogue | Motion; fit Comfortable; problem statement —; HFT relevance 1; pins 4 |
| Role(s) analysed | Master |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN XCVR |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 30 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 15.0, software 10.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 1500 ticks (11 bits) |
| Framing | clock bursts; first falling edge latches position; data MSB first (Gray or binary); monoflop time 15-25 us before next frame |
| Integrity | optional parity/error bit |
| Hierarchy | bit -> position word |
| Micro-sequence | x(n){ CLK low \| DLY \| CLK high \| SMP -> SHI } \| DLY tm. |
| Primitives (11) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.RATE` `B.CNT` `B.ORD` `B.SHI` `I.PAR` `D.FIFO` `D.LUT` |
| Bricks | K01 Clocked shift, own clock, K10 Integrity accumulator |
| Engine vs host | engine: read. host: Gray decode. |
| Notes | - |

## 113. EnDat 2.2 (reduced clock)

| Field | Value |
|---|---|
| Catalogue | Motion; fit Tight; problem statement —; HFT relevance 1; pins 4 |
| Role(s) analysed | Master |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP TA XCVR |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 30 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 15.0, software 7.50 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 1500 ticks (11 bits) |
| Framing | CLOCK + DATA via RS-485 (DE); idle CLOCK high, DATA low; 2 clocks \| mode 3 bits + inverted 3 bits \| encoder calc time \| start \| F1 (F2) \| position LSB first \| CRC-5 \| recovery time; propagation delay measured and compensated |
| Integrity | CRC-5 (params to verify); inverted mode bits |
| Hierarchy | bit -> frame -> mode command |
| Micro-sequence | x(8){ DRV DATA, clock } \| DE off (DIR) \| clock until start bit (MEAS delay) \| x(n){ clock \| SMP -> SHI } \| CRC \| DLY recovery. |
| Primitives (20) | `P.CLKO` `P.DE` `P.DIR` `P.DRV` `P.SMP` `T.DLY` `T.MEAS` `T.RATE` `T.TOUT` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CPL` `I.CRC` `F.PRE` `C.BR` `C.SEQ` `C.TURN` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K05 Line turnaround, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure |
| Engine vs host | engine: frame + delay compensation. host: commands. |
| Notes | Same 'clock until start bit' pattern as BiSS-C. |

## 114. Tamagawa T-format

| Field | Value |
|---|---|
| Catalogue | Motion; fit Comfortable; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Master (or encoder emulation) |
| Timing reference | ASYNC |
| Symbol code | NRZ |
| Electrical mode | XCVR |
| Interaction | HALF |
| Value carried by | value->level |
| Budget | 24 ticks/unit; 1 pin events; 2 data ops; 0 branches -> pin 24.0, software 8.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 120 ticks (2.00 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | 2.5 Mbit/s RS-485 half-duplex; 10-bit UART-like fields; CF = sync 010 + data ID + parity; reply CF \| SF \| DF0..n \| CRC-8; reply within a few us |
| Integrity | ID parity; CRC-8 |
| Hierarchy | bit -> field -> request/reply |
| Micro-sequence | DE \| TX CF \| DE off \| RX reply fields (count by ID: LEN) \| CRC. |
| Primitives (22) | `P.DE` `P.DRV` `P.SMP` `T.ASYNC` `T.DLY` `T.RATE` `T.TOUT` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `I.PAR` `F.LEN` `F.STB` `F.STP` `C.BR` `C.RESP` `C.TURN` `D.FIFO` `D.PRL` |
| Bricks | K03 Async character, K05 Line turnaround, K10 Integrity accumulator, K14 Autonomous target response |
| Engine vs host | engine: request/reply. host: positions. |
| Notes | Encoder-emulation reply deadline ~2 us -> autonomous. |

## 115. USB Power Delivery BMC (CC line)

| Field | Value |
|---|---|
| Catalogue | USB; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Source/sink (via CC front end) |
| Timing reference | RECOV |
| Symbol code | BMC BLK MULTI |
| Electrical mode | XCVR |
| Interaction | HALF |
| Value carried by | value->transition, value->duration |
| Budget | 200 ticks/unit; 2 pin events; 3 data ops; 1 branches -> pin 100.0, software 40.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 11700 ticks (195.00 us) |
| Longest interval | 66000 ticks (17 bits) |
| Framing | 300 kbit/s BMC; preamble 64 alternating bits \| SOP (Sync-1 x3, Sync-2) \| header 16 b \| data objects \| CRC-32 \| EOP; 4b5b coded LSB first; GoodCRC within tTransmit; retries after tReceive 0.9-1.1 ms |
| Integrity | CRC-32; 4b5b code validity |
| Hierarchy | half-cell -> bit -> 5b symbol -> 4b nibble -> message |
| Micro-sequence | TX: x(bits){ toggle \| DLY 100 \| (bit ? toggle) \| DLY 100 }. RX: WEDG \| MEAS (100 or 200 ticks) \| CLS -> bit (DPLL) \| 5b -> LUT -> nibble \| K-code detect \| CRC. |
| Primitives (25) | `P.DE` `P.DRV` `P.SMP` `T.CLS` `T.DPLL` `T.IDLE` `T.LONG` `T.MEAS` `T.TOUT` `T.WEDG` `B.BLK` `B.BMC` `B.CNT` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `F.PRE` `F.TERM` `C.RESP` `C.TURN` `D.FIFO` `D.LUT` `D.PRL` |
| Bricks | K05 Line turnaround, K07 Duration-coded receive, K08 Self-clocked line code, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K14 Autonomous target response, K20 Long-interval timing |
| Engine vs host | engine: BMC + 4b5b + CRC + GoodCRC. host: policy. |
| Notes | - |

## 116. IR remote: NEC

| Field | Value |
|---|---|
| Catalogue | Infrared; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | TX (and RX via demodulating receiver) |
| Timing reference | DUR |
| Symbol code | PD MULTI |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->duration, value->carrier on/off |
| Budget | 33750 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 16875.0, software 11250.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 540000 ticks (20 bits) |
| Framing | 38 kHz carrier; leader 9 ms mark + 4.5 ms space; bit = 562.5 us mark + 562.5 (0) or 1687.5 us (1) space; 32 bits LSB first: addr, ~addr, cmd, ~cmd; stop mark; repeat code every 108 ms |
| Integrity | complement fields |
| Hierarchy | bit -> frame -> repeats |
| Micro-sequence | TX: x(bits){ CAR on DLY 562.5 us \| CAR off DLY (bit ? 1687.5 : 562.5) us }. RX: WEDG \| TS \| MEAS space \| CLS. |
| Primitives (21) | `P.DRV` `P.SMP` `T.CLS` `T.DVAR` `T.FRAC` `T.LONG` `T.MEAS` `T.SCHED` `T.TS` `T.WEDG` `B.CAR` `B.CNT` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `I.CPL` `F.GAP` `F.PRE` `C.MENG` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K18 Multiple timelines, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive, K22 Scheduled / absolute-time output |
| Engine vs host | engine: modulation/decode. host: codes. |
| Notes | Carrier gating = a second timeline (carrier generator) controlled by the data engine. |

## 117. IR remote: RC-5

| Field | Value |
|---|---|
| Catalogue | Infrared; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | TX/RX |
| Timing reference | DUR RECOV |
| Symbol code | MAN |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->transition, value->carrier on/off |
| Budget | 53340 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 26670.0, software 17780.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 106680 ticks (17 bits) |
| Framing | 36 kHz carrier; bit 1.778 ms Manchester (1 = space then mark); 14 bits MSB first: S1, S2/field, toggle, 5 addr, 6 cmd; repeat 113.8 ms |
| Integrity | none |
| Hierarchy | bit -> frame |
| Micro-sequence | TX: x(14){ CAR ~b half \| CAR b half }. RX: WEDG first \| DLY 3/4 bit \| SMP per bit. |
| Primitives (16) | `P.DRV` `P.SMP` `T.DLY` `T.FRAC` `T.LONG` `T.WEDG` `B.CAR` `B.CNT` `B.MAN` `B.ORD` `B.SHI` `B.SHO` `F.GAP` `F.STB` `C.MENG` `D.FIFO` |
| Bricks | K08 Self-clocked line code, K11 Delimiter detect/generate, K18 Multiple timelines, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive |
| Engine vs host | engine: codec. host: codes. |
| Notes | - |

## 118. IR remote: RC-6

| Field | Value |
|---|---|
| Catalogue | Infrared; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | TX/RX |
| Timing reference | DUR RECOV |
| Symbol code | MAN MULTI |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->transition, value->duration, value->carrier on/off |
| Budget | 26640 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 13320.0, software 8880.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 159840 ticks (18 bits) |
| Framing | 36 kHz; t = 444 us; leader 6t mark + 2t space; start bit; mode 3 bits; trailer bit double width; 8 addr + 8 cmd; Manchester with 1 = mark then space |
| Integrity | none |
| Hierarchy | bit -> frame |
| Micro-sequence | as RC-5 plus leader and double-width trailer symbol. |
| Primitives (19) | `P.DRV` `P.SMP` `T.DLY` `T.DVAR` `T.FRAC` `T.LONG` `T.MEAS` `T.WEDG` `B.CAR` `B.CNT` `B.MAN` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `F.GAP` `F.PRE` `C.MENG` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K08 Self-clocked line code, K11 Delimiter detect/generate, K12 Event timestamp / measure, K18 Multiple timelines, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive |
| Engine vs host | as RC-5 |
| Notes | Mixed symbol widths inside one Manchester frame. |

## 119. IR remote: Sony SIRC

| Field | Value |
|---|---|
| Catalogue | Infrared; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | TX/RX |
| Timing reference | DUR |
| Symbol code | PW MULTI |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->duration, value->carrier on/off |
| Budget | 36000 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 18000.0, software 12000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 144000 ticks (18 bits) |
| Framing | 40 kHz; leader 2.4 ms mark; each bit 0.6 ms space + mark 1.2 ms (1) or 0.6 ms (0); 12/15/20 bits LSB first; repeat every 45 ms |
| Integrity | none |
| Hierarchy | bit -> frame |
| Micro-sequence | TX: leader \| x(bits){ space 0.6 ms \| CAR mark (bit ? 1.2 : 0.6 ms) }. RX: MEAS mark widths. |
| Primitives (20) | `P.DRV` `P.SMP` `T.CLS` `T.DVAR` `T.FRAC` `T.LONG` `T.MEAS` `T.SCHED` `T.TS` `T.WEDG` `B.CAR` `B.CNT` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `F.GAP` `F.PRE` `C.MENG` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K11 Delimiter detect/generate, K12 Event timestamp / measure, K18 Multiple timelines, K20 Long-interval timing, K21 Modulated / multi-pin symbol drive, K22 Scheduled / absolute-time output |
| Engine vs host | engine: codec. host: codes. |
| Notes | - |

## 120. 433 MHz OOK remotes (EV1527 / PT2262)

| Field | Value |
|---|---|
| Catalogue | RF; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Receive (and send) |
| Timing reference | DUR |
| Symbol code | PW MULTI |
| Electrical mode | IN PP |
| Interaction | SIMPLEX |
| Value carried by | value->duration |
| Budget | 18000 ticks/unit; 2 pin events; 2 data ops; 1 branches -> pin 9000.0, software 4500.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | none for the engine |
| Longest interval | 600000 ticks (20 bits) |
| Framing | EV1527: sync 1T high + 31T low, bits 1 = 3T/1T, 0 = 1T/3T, 24 bits; PT2262: tri-state digits from two pulses each (0, 1, F), sync 4a/124a; repeated frames |
| Integrity | none (repeats) |
| Hierarchy | pulse pair -> digit -> frame |
| Micro-sequence | WEDG \| TS \| MEAS high and low \| learn unit T from sync (LRN) \| CLS ratio -> bit/tri-state \| gap -> frame. |
| Primitives (18) | `P.DRV` `P.SMP` `T.CLS` `T.DVAR` `T.FILT` `T.LONG` `T.LRN` `T.MEAS` `T.TS` `T.WEDG` `B.CNT` `B.MSYM` `B.SHI` `B.SHO` `F.GAP` `F.PRE` `D.ARITH` `D.FIFO` |
| Bricks | K06 Duration-coded transmit, K07 Duration-coded receive, K11 Delimiter detect/generate, K12 Event timestamp / measure, K20 Long-interval timing |
| Engine vs host | engine: pulse classification. host: codes. |
| Notes | Ratio classification relative to a learned unit (clock tolerance large). |

## 121. HDMI-CEC

| Field | Value |
|---|---|
| Catalogue | Consumer; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Initiator and follower |
| Timing reference | DUR |
| Symbol code | PW MULTI |
| Electrical mode | OD |
| Interaction | HALF MDROP MMASTER BCAST INBIT |
| Value carried by | value->duration |
| Budget | 144000 ticks/unit; 3 pin events; 1 data ops; 1 branches -> pin 48000.0, software 36000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 21000 ticks (350.00 us) |
| Longest interval | 270000 ticks (19 bits) |
| Framing | start bit: low 3.7 ms, total 4.5 ms; data bit 2.4 ms: 0 = 1.5 ms low, 1 = 0.6 ms low; sample at 1.05 ms; blocks: 8 bits + EOM + ACK; follower ACKs by extending low in the ACK bit; arbitration on initiator bits; signal-free time 3/5/7 bit periods |
| Integrity | none (ACK, retries) |
| Hierarchy | bit -> block -> message |
| Micro-sequence | TX bit: WLV idle \| OD low \| DLY (bit ? 0.6 : 1.5 ms) \| release \| at 1.05 ms SMP (RB: arbitration) \| DLY to 2.4 ms. RX bit: WEDG fall \| DLY 1.05 ms \| SMP \| in ACK bit if addressed: OD low until 1.5 ms (in-bit). |
| Primitives (21) | `P.OD` `P.SMP` `T.DLY` `T.DVAR` `T.IDLE` `T.LONG` `T.WEDG` `T.WLV` `B.CNT` `B.MSYM` `B.ORD` `B.RB` `B.SHI` `B.SHO` `F.STB` `F.TERM` `C.ADR` `C.ARB` `C.BR` `C.INBIT` `D.FIFO` |
| Bricks | K04 Open-drain bit with feedback, K06 Duration-coded transmit, K11 Delimiter detect/generate, K14 Autonomous target response, K15 Arbitration / read-back, K20 Long-interval timing |
| Engine vs host | engine: bit timing, ACK, arbitration. host: opcodes. |
| Notes | In-bit ACK: a follower extends the initiator's own bit. |

## 122. Apple Desktop Bus (ADB)

| Field | Value |
|---|---|
| Catalogue | Legacy input; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Host |
| Timing reference | DUR |
| Symbol code | PW MULTI |
| Electrical mode | OD |
| Interaction | HALF MDROP INBIT |
| Value carried by | value->duration |
| Budget | 6000 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 3000.0, software 2000.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 15600 ticks (260.00 us) |
| Longest interval | 180000 ticks (18 bits) |
| Framing | attention low 800 us, sync high 65 us, command 8 bits (bit cell 100 us: 0 = 65 low/35 high, 1 = 35 low/65 high), stop bit; Tlt 140-260 us; device: start bit + 2-8 bytes + stop; SRQ: device holds stop bit low ~300 us; reset low >= 3 ms |
| Integrity | none |
| Hierarchy | bit -> command/data -> polling loop |
| Micro-sequence | OD low 800 us \| release 65 us \| x(8){ OD low (bit ? 35 : 65 us) \| release \| DLY rest } \| stop \| MEAS stop-bit low (SRQ) \| WEDG device start (TOUT 260 us) \| x(bits){ WEDG fall \| DLY 50 us \| SMP }. |
| Primitives (21) | `P.OD` `P.SMP` `T.DLY` `T.DVAR` `T.LONG` `T.MEAS` `T.TOUT` `T.WEDG` `B.CNT` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `F.RST` `F.STB` `F.STP` `C.BR` `C.CMD` `C.INBIT` `C.TURN` `D.FIFO` |
| Bricks | K04 Open-drain bit with feedback, K05 Line turnaround, K06 Duration-coded transmit, K07 Duration-coded receive, K12 Event timestamp / measure, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: frames. host: device polling. |
| Notes | - |

## 123. NES / SNES controllers

| Field | Value |
|---|---|
| Catalogue | Legacy input; fit Comfortable; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Host (or pad emulation) |
| Timing reference | OWN FOLLOW |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 720 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 360.0, software 240.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 120 ticks (2.00 us) |
| Longest interval | 720 ticks (10 bits) |
| Framing | LATCH high 12 us, then 8 (NES) or 16 (SNES) CLK pulses (6 us half-periods); DATA active-low, next button on each CLK rise |
| Integrity | none |
| Hierarchy | bit -> button word |
| Micro-sequence | host: DRV LATCH pulse \| x(n){ SMP DATA -> SHI \| CLK low \| DLY \| CLK high \| DLY }. pad: WEDG LATCH -> load preloaded word \| x(n){ DRV bit \| WEDG CLK rise }. |
| Primitives (13) | `P.CLKO` `P.DRV` `P.SMP` `T.DLY` `T.FOLW` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `D.FIFO` `D.PRL` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K14 Autonomous target response |
| Engine vs host | engine: read or emulate. host: buttons. |
| Notes | - |

## 124. N64 / GameCube Joybus

| Field | Value |
|---|---|
| Catalogue | Legacy input; fit Comfortable; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | Console or controller emulation |
| Timing reference | DUR |
| Symbol code | PW MULTI |
| Electrical mode | OD |
| Interaction | HALF |
| Value carried by | value->duration |
| Budget | 240 ticks/unit; 2 pin events; 1 data ops; 1 branches -> pin 120.0, software 80.00 ticks/op (D: >= 10 ticks - comfortable) |
| Deadline | 180 ticks (3.00 us) |
| Longest interval | 360 ticks (9 bits) |
| Framing | ~250 kbit/s single OD wire; bit 4 us: 0 = 3 us low + 1 us high, 1 = 1 us low + 3 us high; console stop 1 us low, controller stop 2 us low; commands 0x00 info, 0x01 poll (N64), 0x40 0x03 rr (GC); controller replies ~2-4 us after |
| Integrity | accessory CRC-8 (N64) |
| Hierarchy | bit -> byte -> command/response |
| Micro-sequence | TX: x(bits){ OD low \| DLY (bit ? 60 : 180) \| release \| DLY rest } \| stop. RX: x{ WEDG fall \| DLY 120 (2 us) \| SMP -> SHI } until stop. Emulation: reply within ~2-4 us from preloaded buffer. |
| Primitives (16) | `P.OD` `P.SMP` `T.DLY` `T.DVAR` `T.TOUT` `T.WEDG` `B.CNT` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `C.RESP` `C.TURN` `D.FIFO` `D.PRL` |
| Bricks | K04 Open-drain bit with feedback, K05 Line turnaround, K06 Duration-coded transmit, K10 Integrity accumulator, K14 Autonomous target response |
| Engine vs host | engine: codec + fast reply. host: state. |
| Notes | - |

## 125. I2S audio

| Field | Value |
|---|---|
| Catalogue | Audio; fit Tight; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Master or slave |
| Timing reference | OWN FOLLOW |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX FULL |
| Value carried by | value->level |
| Budget | 20 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 10.0, software 6.67 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 9 ticks (0.15 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | SCK (BCLK), WS (LRCLK: 0 left), SD; MSB first, data starts 1 SCK after WS change (Philips), left-/right-justified variants; continuous |
| Integrity | none |
| Hierarchy | bit -> sample -> stereo frame |
| Micro-sequence | master: x{ DRV SD=SHO, WS (edge one bit early), SCK low \| SCK high } (NCO for 3.072 MHz). slave: WEDG SCK fall: DRV / rise: SMP. |
| Primitives (14) | `P.CLKO` `P.DRV` `P.SMP` `T.FOLW` `T.FRAC` `T.KEEP` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K17 No-underrun stream |
| Engine vs host | engine: stream. host: audio (bandwidth-limited). |
| Notes | Continuous stream: underrun = audible glitch (T.KEEP). Frame signal changes one bit before data (offset framing). |

## 126. TDM audio (4 channels)

| Field | Value |
|---|---|
| Catalogue | Audio; fit Tight; problem statement —; HFT relevance 1; pins 3 |
| Role(s) analysed | Master or slave |
| Timing reference | OWN FOLLOW |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 10 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 5.0, software 3.33 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 5 ticks (0.08 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | BCLK, frame sync pulse at frame start (1 BCLK or 50%), N slots x 32 bits, DSP mode A/B offset |
| Integrity | none |
| Hierarchy | bit -> slot -> frame |
| Micro-sequence | as I2S with slot counting. |
| Primitives (14) | `P.CLKO` `P.DRV` `P.SMP` `T.FOLW` `T.FRAC` `T.KEEP` `T.RATE` `T.WEDG` `B.CNT` `B.ORD` `B.SHI` `B.SHO` `F.CS` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K17 No-underrun stream |
| Engine vs host | as I2S |
| Notes | - |

## 127. PDM microphones

| Field | Value |
|---|---|
| Catalogue | Audio; fit Tight; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | Controller |
| Timing reference | OWN |
| Symbol code | NRZ |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->level |
| Budget | 20 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 10.0, software 6.67 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | 9 ticks (0.15 us) |
| Longest interval | 1000 ticks (10 bits) |
| Framing | CLK 1-3.2 MHz out; two mics share DATA: one drives after rising edge, the other after falling edge; 1-bit sigma-delta stream; decimation (CIC + FIR) to PCM |
| Integrity | none |
| Hierarchy | bit -> PCM sample (after decimation) |
| Micro-sequence | x{ CLK high \| DLY \| SMP DATA (ch A) \| CLK low \| DLY \| SMP DATA (ch B) } -> 2 streams \| CIC accumulate (on chip) or stream raw. |
| Primitives (10) | `P.CLKO` `P.DRV` `P.SMP` `T.FRAC` `T.KEEP` `T.RATE` `B.CNT` `B.SHI` `D.ARITH` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K17 No-underrun stream |
| Engine vs host | engine: sampling (+CIC). host: filtering. |
| Notes | Sample on both clock phases into two streams; raw rate 3 Mbit/s x 2 -> decimate on chip. |

## 128. S/PDIF (32 kHz, biphase-mark)

| Field | Value |
|---|---|
| Catalogue | Audio; fit Tight; problem statement —; HFT relevance 1; pins 1 |
| Role(s) analysed | TX/RX |
| Timing reference | RECOV |
| Symbol code | BMC MULTI |
| Electrical mode | PP IN |
| Interaction | SIMPLEX |
| Value carried by | value->transition, value->duration |
| Budget | 29 ticks/unit; 2 pin events; 2 data ops; 0 branches -> pin 14.5, software 7.25 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | biphase-mark, 64 bits/frame at 32 kHz = 2.048 Mbit/s (half-cell 14.65 ticks); preambles B/M/W violate BMC; subframe: 4 preamble + 4 aux + 20 audio LSB first + V U C P; 192-frame channel-status block |
| Integrity | even parity per subframe |
| Hierarchy | half-cell -> bit -> subframe -> frame -> block |
| Micro-sequence | TX: x(bits){ toggle \| DLY half \| (bit ? toggle) \| DLY half } with NCO. RX: WEDG \| MEAS (1T/2T/3T) \| CLS -> bits / preamble (3T) \| SHI. |
| Primitives (19) | `P.DRV` `P.SMP` `T.CLS` `T.DPLL` `T.FRAC` `T.KEEP` `T.MEAS` `T.WEDG` `B.BMC` `B.CNT` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `I.PAR` `F.FIX` `F.HIER` `F.PRE` `D.FIFO` |
| Bricks | K07 Duration-coded receive, K08 Self-clocked line code, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K17 No-underrun stream |
| Engine vs host | engine: BMC + preambles. host: audio. |
| Notes | 14.6 ticks per half-cell -> BMC codec should be hardware (line coder), preamble = special symbol. |

## 129. AES3 (32 kHz)

| Field | Value |
|---|---|
| Catalogue | Audio; fit Tight; problem statement —; HFT relevance 1; pins 2 |
| Role(s) analysed | TX/RX |
| Timing reference | RECOV |
| Symbol code | BMC MULTI |
| Electrical mode | XCVR |
| Interaction | SIMPLEX |
| Value carried by | value->transition, value->duration |
| Budget | 29 ticks/unit; 2 pin events; 2 data ops; 0 branches -> pin 14.5, software 7.25 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | as S/PDIF; professional channel status with CRC-8 in byte 23; 110-ohm balanced |
| Integrity | parity + channel-status CRC-8 |
| Hierarchy | as S/PDIF |
| Micro-sequence | as S/PDIF. |
| Primitives (20) | `P.DRV` `P.SMP` `T.CLS` `T.DPLL` `T.FRAC` `T.KEEP` `T.MEAS` `T.WEDG` `B.BMC` `B.CNT` `B.MSYM` `B.ORD` `B.SHI` `B.SHO` `I.CRC` `I.PAR` `F.FIX` `F.HIER` `F.PRE` `D.FIFO` |
| Bricks | K07 Duration-coded receive, K08 Self-clocked line code, K10 Integrity accumulator, K11 Delimiter detect/generate, K12 Event timestamp / measure, K17 No-underrun stream |
| Engine vs host | as S/PDIF |
| Notes | - |

## 130. HD44780 character LCD (4/8-bit)

| Field | Value |
|---|---|
| Catalogue | Displays; fit Comfortable; problem statement —; HFT relevance 1; pins 7 |
| Role(s) analysed | Controller |
| Timing reference | STROBE |
| Symbol code | PAR |
| Electrical mode | PP TA PARB |
| Interaction | SIMPLEX HALF |
| Value carried by | value->pin/lane |
| Budget | 27 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 13.5, software 9.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 2400000 ticks (22 bits) |
| Framing | RS, R/W, E, DB7-DB4 (4-bit) or DB7-DB0; data latched on E falling, E high >= 450 ns; init: > 40 ms, 0x3 x3 with 4.1 ms/100 us waits, 0x2, function set...; busy flag on DB7 (read) |
| Integrity | none |
| Hierarchy | nibble -> byte -> instruction/data |
| Micro-sequence | x(nibbles){ DRV RS, D[7:4]=SHO(4) \| E high DLY 27 \| E low } \| DLY 37 us or poll busy (DIR in, E, SMP DB7). |
| Primitives (14) | `P.DIR` `P.DRV` `P.PAR` `P.SMP` `T.DLY` `T.LONG` `T.WLV` `B.CNT` `B.SHO` `F.CS` `C.CMD` `C.HS` `C.SEQ` `D.FIFO` |
| Bricks | K05 Line turnaround, K13 Parallel lanes, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: strobes, delays. host: text. |
| Notes | Control bit (RS) travels with each data word. |

## 131. 8080 / 6800 parallel LCD bus

| Field | Value |
|---|---|
| Catalogue | Displays; fit Tight; problem statement —; HFT relevance 1; pins 12 |
| Role(s) analysed | Controller |
| Timing reference | STROBE |
| Symbol code | PAR |
| Electrical mode | PP TA PARB |
| Interaction | SIMPLEX HALF |
| Value carried by | value->pin/lane |
| Budget | 18 ticks/unit; 2 pin events; 1 data ops; 0 branches -> pin 9.0, software 6.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 7200000 ticks (23 bits) |
| Framing | 8080: CS#, D/C#, WR#, RD#, D[7:0]; write latched on WR# rise (twc >= 66 ns); 6800: E, R/W#; DCS commands then pixel streams |
| Integrity | none |
| Hierarchy | word -> command/parameters -> pixel stream |
| Micro-sequence | x(words){ DRV D/C, D[7:0]=SHO(8), WR low \| DLY \| WR high }. |
| Primitives (13) | `P.DIR` `P.DRV` `P.PAR` `P.SMP` `T.DLY` `T.LONG` `B.CNT` `B.SHO` `F.CS` `C.CMD` `C.SEQ` `D.BUF` `D.FIFO` |
| Bricks | K05 Line turnaround, K13 Parallel lanes, K16 Host command transaction, K20 Long-interval timing |
| Engine vs host | engine: bus cycles. host: graphics. |
| Notes | 8 data lanes + per-word control bit. |

## 132. IEEE 1284 parallel port (compatibility mode)

| Field | Value |
|---|---|
| Catalogue | Legacy; fit Tight; problem statement —; HFT relevance 1; pins 17 |
| Role(s) analysed | Host |
| Timing reference | STROBE |
| Symbol code | PAR |
| Electrical mode | PP IN PARB |
| Interaction | SIMPLEX |
| Value carried by | value->pin/lane |
| Budget | 30 ticks/unit; 3 pin events; 1 data ops; 1 branches -> pin 10.0, software 7.50 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 600 ticks (10 bits) |
| Framing | wait BUSY low; data setup >= 0.5 us; nStrobe low 0.5-500 us; data hold; printer raises BUSY, pulses nACK, drops BUSY |
| Integrity | none |
| Hierarchy | byte -> stream |
| Micro-sequence | x(bytes){ WLV BUSY low (TOUT) \| DRV D[7:0]=SHO(8) \| DLY 0.5 us \| nStrobe low DLY 0.5 us \| high \| WEDG nACK or BUSY }. |
| Primitives (12) | `P.DRV` `P.PAR` `P.SMP` `T.DLY` `T.TOUT` `T.WEDG` `T.WLV` `B.CNT` `B.SHO` `F.CS` `C.HS` `D.FIFO` |
| Bricks | K13 Parallel lanes |
| Engine vs host | engine: handshake. host: data. |
| Notes | Pure handshake pacing (no clock). |

## 133. VGA (640×480 timing, low horizontal resolution)

| Field | Value |
|---|---|
| Catalogue | Video; fit Tight; problem statement —; HFT relevance 1; pins 5 |
| Role(s) analysed | Generator |
| Timing reference | OWN ABS |
| Symbol code | PAR |
| Electrical mode | PP PARB |
| Interaction | SIMPLEX |
| Value carried by | value->pin/lane |
| Budget | 2 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 2.0, software 1.00 ticks/op (B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | 640x480@60: H 640+16+96+48 = 800 px (31.78 us), V 480+10+2+33 = 525 lines; HSYNC/VSYNC negative; pixel clock 25.175 MHz (2.38 ticks) |
| Integrity | none |
| Hierarchy | pixel -> line -> frame |
| Micro-sequence | line: DRV HSYNC low DLY 229 \| porch 114 \| x(pixels){ DRV RGB=SHO(3-6) DLY ~4.8 } \| porch 38 ; frame: line count, VSYNC on lines 490-491. |
| Primitives (13) | `P.DRV` `P.PAR` `T.DLY` `T.FRAC` `T.KEEP` `T.RATE` `T.SCHED` `B.CNT` `B.SHO` `F.HIER` `C.MENG` `D.BUF` `D.FIFO` |
| Bricks | K13 Parallel lanes, K17 No-underrun stream, K18 Multiple timelines, K22 Scheduled / absolute-time output |
| Engine vs host | engine: timing + pixel stream. host: image. |
| Notes | Nested counters (pixel, line, frame); never stall (monitor loses sync). |

## 134. Parallel camera (DVP, slow PCLK)

| Field | Value |
|---|---|
| Catalogue | Video; fit Tight; problem statement —; HFT relevance 1; pins 11 |
| Role(s) analysed | Capture |
| Timing reference | FOLLOW |
| Symbol code | PAR |
| Electrical mode | IN PP PARB |
| Interaction | SIMPLEX |
| Value carried by | value->pin/lane |
| Budget | 10 ticks/unit; 1 pin events; 1 data ops; 0 branches -> pin 10.0, software 5.00 ticks/op (C: 3-10 ticks - tight, every instruction must do pin + data work) |
| Deadline | none for the engine |
| Longest interval | 1000 ticks (10 bits) |
| Framing | XCLK out to camera; PCLK in; HREF (line valid), VSYNC (frame); D[7:0] sampled on PCLK rise; RGB565/YUV422 2 bytes/pixel; control via SCCB |
| Integrity | none |
| Hierarchy | byte -> pixel -> line -> frame |
| Micro-sequence | XCLK continuous (second timeline) \| WEDG VSYNC \| x(lines){ WLV HREF \| x{ WEDG PCLK rise \| SMP D[7:0] -> SHI(8) } } \| decimate. |
| Primitives (15) | `P.CLKO` `P.PAR` `P.SMP` `T.FOLW` `T.WEDG` `T.WLV` `T.WPAT` `B.CNT` `B.SHI` `F.CS` `F.HIER` `C.MENG` `D.ARITH` `D.BUF` `D.FIFO` |
| Bricks | K01 Clocked shift, own clock, K02 Clocked shift, partner clock, K13 Parallel lanes, K18 Multiple timelines |
| Engine vs host | engine: capture + reduction. host: image. |
| Notes | Sample gated by a qualifier line (HREF) -> conditional sampling. |
