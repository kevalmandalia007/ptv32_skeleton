from rec import P
# IDs 1-34. Micro-sequence notation: steps separated by ' | '; DLY Tb = wait one bit time; x(n) = repeat n times.

P(1, "TX+RX (symmetric)", "ASYNC", "NRZ", "PP IN", "FULL", 60, 1, 1, 0, None, 50000,
  "idle high; start bit 0; 5-9 data bits LSB first; optional parity (even/odd/mark/space); 1, 1.5 or 2 stop bits (1); break = low longer than a frame",
  "optional parity; framing error from stop sample; break detect",
  "bit -> character; everything above the character is host-defined",
  "TX: DRV 0 (start) | DLY Tb | x(n){ SHO 1 bit -> DRV | DLY Tb } | [DRV parity | DLY Tb] | DRV 1 | DLY Tb*stop. "
  "RX: WEDG fall | DLY Tb/2 | SMP (still 0? else glitch -> restart) | x(n){ DLY Tb | SMP -> SHI } | [DLY Tb | SMP parity] | DLY Tb | SMP stop (0 = framing error, all-0 = break) | push",
  "P.DRV P.SMP T.RATE T.FRAC T.WEDG T.DLY T.ASYNC B.SHO B.SHI B.ORD B.CNT I.PAR F.STB F.STP F.BRK D.FIFO C.MENG C.IRQ",
  "engine: bit timing, start detect, sampling, parity, framing/break flags. host: bytes and meaning.",
  "Full duplex = two independent timelines (a byte can arrive mid-transmission) -> two sequencers or one engine with two contexts. Base of ~25 catalogue entries. 115200 baud = 520.83 ticks -> rounding 521 gives -0.03% (fine); fractional divider only matters for odd rates at low tick counts.")

P(2, "Controller", "OWN", "NRZ", "PP IN", "FULL", 4, 2, 1, 0, 2, 1000,
  "CS low frames a transfer; n bits (8/16/24/32/any); CS high ends; modes 0-3 (CPOL idle level, CPHA sample edge)",
  "none in SPI itself (devices may add CRC, e.g. SD)",
  "bit -> word -> CS-framed transfer -> device command",
  "CS low | x(n){ DRV MOSI=SHO and SCK=leading-level (same tick) | DLY Th | SCK edge and SMP MISO -> SHI (sample k ticks late to cover partner tV + our 2-tick input sync) | DLY Th } | CS high. CPHA=0: first MOSI bit valid before first edge.",
  "P.DRV P.SMP P.CLKO T.DLY T.RATE B.SHO B.SHI B.ORD B.CNT F.CS C.CMD D.FIFO",
  "engine: clock, shift both directions, CS. host: command bytes, device semantics.",
  "Needs same-tick fusion of 'data out' with 'clock edge' (side-set). At 15 MHz SCK = 4 ticks/bit -> 2 ticks per half -> every instruction must also move the clock. Input sample delay must be programmable.")

P(3, "Target", "FOLLOW", "NRZ", "IN PP TA", "FULL", 12, 2, 1, 0, 6, 1000,
  "CS low starts; bits clocked by controller's SCK; CS high aborts at any point",
  "none",
  "bit -> word -> CS-framed transfer",
  "WEDG CS fall (CPHA=0: DRV first MISO bit immediately) | x(n){ WEDG SCK sample-edge: SMP MOSI -> SHI | WEDG SCK shift-edge: DRV MISO=SHO } | any time CS rise -> stop, release MISO (DIR in)",
  "P.DRV P.SMP P.DIR T.FOLW T.WEDG T.WPAT B.SHO B.SHI B.ORD B.CNT F.CS C.RESP D.PRL D.FIFO C.IRQ",
  "engine: follow SCK, shift, abort on CS, MISO tri-state. host: preload replies, interpret commands.",
  "Response deadline = half an SCK period minus partner setup; our latency 2 (sync) + 1 (logic) ticks + pads -> practical SCK <= 5-7 MHz. Wait-on-SCK must be abortable by CS (wait on a 2-pin condition). Reply must be preloaded.")

P(4, "Controller", "OWN", "NRZ", "OD", "HALF MDROP MMASTER", 150, 4, 1, 0, None, 2100000,
  "START (SDA falls while SCL high) | 7-bit addr + R/W | ACK | bytes MSB first each + ACK/NACK | repeated START | STOP (SDA rises while SCL high); 10-bit addressing variant",
  "none (ACK/NACK only); SMBus adds PEC",
  "bit -> byte+ACK -> message (START..STOP) -> register transaction",
  "START: OD SDA low (SCL high) | DLY tHD;STA | OD SCL low. "
  "bit: DLY hold | OD SDA=SHO | DLY tLOW | release SCL | WLV SCL high (clock stretching, TOUT) | SMP SDA (read-back: arbitration lost if we released but read 0) -> SHI | DLY tHIGH | OD SCL low. "
  "ACK bit: release SDA, clock, SMP -> branch. STOP: OD SDA low | release SCL | WLV | DLY tSU;STO | release SDA.",
  "P.OD P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT B.SHO B.SHI B.ORD B.CNT B.RB F.COND C.BR C.HS C.ARB C.CMD D.FIFO C.IRQ",
  "engine: conditions, bit timing, stretching, ACK sampling, arbitration loss. host: addresses, registers, retries.",
  "Clock stretching = waiting on our own released clock line (needs read-back of an open-drain output). Same program shape serves SMBus/PMBus/IPMB/SFF/CMIS/DDC/SCCB/TM1637.")

P(5, "Target", "FOLLOW", "NRZ", "OD", "HALF MDROP", 150, 2, 1, 1, 72, 2100000,
  "same as controller, seen from the device side",
  "none",
  "bit -> byte+ACK -> message -> register map",
  "background: WPAT START (SDA fall while SCL high) / STOP (SDA rise while SCL high) at ANY time -> restart state | x(8){ WEDG SCL rise: SMP SDA -> SHI } | ADR compare -> ACK: WEDG SCL fall | DLY hold | OD SDA low | WEDG SCL fall | release. "
  "read: x(8){ WEDG SCL fall | DLY hold | OD SDA=SHO | WEDG SCL rise } | release | WEDG SCL rise: SMP master ACK -> branch. Not ready: hold SCL low (stretch) until host supplies byte.",
  "P.OD P.SMP T.FOLW T.WEDG T.WPAT T.DLY B.SHO B.SHI B.ORD B.CNT F.COND C.ADR C.BR C.HS C.RESP D.PRL D.FIFO C.IRQ",
  "engine: condition watch, address match, ACK, shifting, stretch. host: register model, data.",
  "Needs a condition watcher running concurrently with shifting (START/STOP can come at any bit). Data must change only after the internal hold (~300 ns = 18 ticks) after SCL fall; deadline before next rise ~ tLOW - tSU;DAT (Fm: 1.2 us = 72 ticks) unless stretching.")

P(6, "Device", "RECOV", "NRZI MULTI", "TA CMP", "HALF MDROP", 40, 1, 4, 1, 300, 600000,
  "SYNC (KJKJKJKK) | PID (4 bits + complement) | fields | CRC | EOP (SE0 2 bit-times + J 1 bit-time); LSB first; tokens/data/handshake; keep-alive EOP each 1 ms; reset = SE0 >= 2.5 us detect; suspend after 3 ms idle",
  "CRC5 on tokens, CRC16 on data (residue checks), PID complement",
  "bit -> packet -> transaction (token, data, handshake) -> transfer (control/interrupt) -> enumeration",
  "RX: WEDG J->K (start of packet) | per bit: DPLL re-align on every transition; SMP at centre (tick 20 of 40) | NRZI decode | destuff (drop 0 after six 1s; seven 1s = error) | SHI | CRC update | WPAT SE0 (both lines low) -> end; check residue. "
  "TX: DIR out | x(bits){ stuff check -> NRZI -> CMP drive J/K | DLY 40 } | CMP SE0 x2 bits | J 1 bit | DIR in.",
  "P.DRV P.CMP P.DIR P.SMP T.DPLL T.RATE T.WEDG T.WPAT T.TOUT T.IDLE B.SHO B.SHI B.NRZI B.STF B.CNT B.MSYM I.CRC I.CPL F.PRE F.COND F.TERM C.BR C.ADR C.RESP C.TURN C.SEQ D.PRL D.BUF D.FIFO C.IRQ",
  "engine: line coding, CRC, packet framing, auto ACK/NAK/DATA from preloaded endpoint buffers. host: descriptors, enumeration, SETUP handling.",
  "40 ticks/bit with 4 data ops/bit -> NRZI+stuff+CRC must be hardware. Turnaround deadline: device answers within ~7.5 bit-times of host EOP (~300 ticks), host is too slow -> autonomous response.")

P(7, "Host", "RECOV ABS", "NRZI MULTI", "TA CMP", "HALF MDROP", 40, 1, 4, 1, 720, 600000,
  "as device, plus host duties: SOF/keep-alive every 1 ms, reset (SE0 >= 10 ms), response timeout ~16-18 bit-times",
  "CRC5, CRC16, PID complement",
  "bit -> packet -> transaction -> transfer -> enumeration (host side)",
  "same line coding as device | T.SCHED keep-alive EOP each 1 ms | T.LONG reset SE0 10 ms | after token/data: TOUT waiting for device response, then ACK.",
  "P.DRV P.CMP P.DIR P.SMP T.DPLL T.RATE T.WEDG T.WPAT T.TOUT T.SCHED T.LONG T.IDLE B.SHO B.SHI B.NRZI B.STF B.CNT B.MSYM I.CRC I.CPL F.PRE F.COND F.TERM C.BR C.RESP C.TURN C.SEQ C.CMD D.BUF D.FIFO C.IRQ T.KEEP",
  "engine: line code, CRC, keep-alive cadence, response timeout. host: enumeration, transfers.",
  "Keep-alive is a bounded-stall constraint: device suspends after 3 ms without bus activity.")

P(8, "TX+RX", "OWN RECOV", "MAN", "CMP IN", "HALF", 6, 2, 2, 1, None, 1440000,
  "7x 0x55 preamble + SFD 0xD5 | DA SA type | 46-1500 payload | FCS | TP_IDL end pulse; IFG >= 96 bit-times; NLP ~100 ns every 16+-8 ms when idle; LSB first",
  "CRC-32 FCS (residue check)",
  "bit -> byte -> frame; link integrity pulses",
  "TX: x(bits){ CMP drive ~bit for 3 ticks | CMP drive bit for 3 ticks (Manchester halves), optional pre-emphasis copies } | TP_IDL | T.SCHED NLP every 16 ms. "
  "RX: WEDG | after a mid-bit edge ignore edges for ~4.5 ticks | next edge = mid-bit, direction = bit -> SHI | CRC | carrier loss -> end.",
  "P.CMP P.DRV P.SMP T.RATE T.DPLL T.WEDG T.MEAS T.LONG T.SCHED T.IDLE B.MAN B.SHO B.SHI B.ORD B.CNT I.CRC F.PRE F.TERM F.GAP D.BUF D.FIFO T.KEEP",
  "engine: Manchester, CRC, preamble/SFD, NLP cadence. host: frame contents.",
  "6 ticks/bit: impossible in software (2 pin events + 2 ops per bit) -> Manchester coder and CRC-32 in hardware, frame buffer on chip (10 Mbit/s exceeds host link). Mid-frame underrun corrupts the frame (T.KEEP).")

P(9, "Controller (probe)", "OWN", "NRZ", "PP IN", "FULL", 6, 2, 2, 0, 3, 1000,
  "TAP state machine steered by TMS on TCK rise; TDI sampled on rise, TDO changes on fall; shift IR/DR LSB first; last bit with TMS=1; 5x TMS=1 resets",
  "none (IDCODE LSB=1, Capture-IR '01' as sanity checks)",
  "bit -> TMS path + shift -> scan (IR/DR) -> chain operations",
  "x(n){ DRV TMS=bit_a, TDI=bit_b, TCK low (same tick) | DLY Th | TCK high | SMP TDO (after sample delay) -> SHI | DLY Th } ; TMS sequences: reset 11111, idle->Shift-DR 100, idle->Shift-IR 1100.",
  "P.DRV P.SMP P.CLKO T.DLY T.RATE B.SHO B.SHI B.ORD B.CNT F.RST C.SEQ C.CMD D.FIFO",
  "engine: clocking with two output streams and one input stream. host: TAP navigation, chain discovery.",
  "Two independent output bit streams per clock (TMS and TDI) -> shift 2 bits per step or TMS from program constants. Same shape: cJTAG(OScan1), SBW, BiSS, SSI.")

P(10, "Host", "OWN", "NRZ", "TA PP", "HALF", 15, 2, 2, 1, 15, 1000,
  "line reset >= 50 ones | JTAG-to-SWD 0xE79E | line reset | idle | request 8 bits (start, APnDP, RnW, A[2:3], parity, stop, park) | trn | ACK 3 bits | [trn] | data 32 + parity | [trn]",
  "request parity, data parity (even), ACK codes",
  "bit -> packet (request/ACK/data) -> DP/AP access -> memory access",
  "x(8){ DRV SWDIO=SHO | SWCLK low | DLY | SWCLK high } | DIR in | trn clock | x(3){ clock | SMP ACK } | BR on ACK | read: x(33){ clock | SMP -> SHI } | trn | DIR out ; write: trn | x(33){ DRV | clock }.",
  "P.DRV P.DIR P.SMP P.CLKO T.DLY T.RATE B.SHO B.SHI B.ORD B.CNT I.PAR F.RST F.PRE C.BR C.TURN C.SEQ C.CMD D.FIFO",
  "engine: packet with turnaround, parity, ACK branch (WAIT retry). host: DP/AP/memory accesses.",
  "Direction change mid-packet at fixed bit positions -> direction must be settable as cheaply as data (side-set of pindir).")

P(11, "Host or device", "FOLLOW OWN", "NRZ", "OD", "HALF", 3593, 2, 2, 0, 1200, 600000,
  "11-bit frames: start 0, 8 data LSB first, odd parity, stop 1; host->device adds device ACK; device always clocks; host inhibits by holding CLK low >= 100 us; request-to-send = DATA low then release CLK",
  "odd parity",
  "bit -> byte -> command/response (0xFF reset -> FA AA, scan codes, mouse packets)",
  "host RX: x(11){ WEDG CLK fall | SMP DATA -> SHI } | check start/parity/stop. "
  "host TX: OD CLK low (LONG 100 us) | OD DATA low | release CLK | x(10){ WEDG CLK fall | OD DATA=SHO } | release DATA | WEDG CLK fall | SMP ACK. "
  "device: check CLK high >= 50 us | x(11){ OD DATA=bit | DLY 5-25 us | OD CLK low 40 us | release CLK | WLV CLK high (host inhibit -> abort) }.",
  "P.OD P.SMP T.FOLW T.WEDG T.WLV T.DLY T.LONG T.TOUT T.IDLE B.SHO B.SHI B.ORD B.CNT I.PAR F.STB F.STP F.RST C.HS C.TURN C.BR C.CMD D.FIFO",
  "engine: bit timing, inhibit/RTS, parity. host: scan-code meaning.",
  "Clock always from the device: role decides FOLLOW vs OWN. Same engine pattern as I2C target.")

P(12, "Node", "RECOV", "NRZ", "XCVR", "MMASTER BCAST INBIT", 60, 3, 4, 2, 12, 1500,
  "SOF | 11-bit ID (or 29-bit with SRR/IDE) | RTR | IDE r0 | DLC | 0-8 bytes | CRC-15 | CRC delimiter | ACK slot | ACK delimiter | EOF 7 recessive | IFS 3; stuffing after 5 identical bits (SOF..CRC); error frames 6 dominant + 8 recessive",
  "CRC-15 (0x4599), stuff rule, form checks, ACK check, bit monitoring; error counters TEC/REC",
  "time quantum -> bit -> frame -> message; error confinement states",
  "per bit (20 tq at 1 Mbit/s, 3 ticks each): at bit start DRV TXD=next (stuffed) bit | during Sync/Prop: WEDG recessive->dominant -> hard sync (SOF) or resync by <= SJW | at sample point SMP RXD | RB compare (sent recessive read dominant in ID field = lost arbitration -> become receiver; elsewhere = bit error) | destuff count | SHI | CRC update | ACK slot: receiver with good CRC drives dominant in the same bit.",
  "P.DRV P.SMP T.RATE T.DPLL T.WEDG T.IDLE B.SHO B.SHI B.STF B.RB B.CNT I.CRC F.PRE F.LEN F.TERM C.INBIT C.ARB C.ADR C.BR C.RESP D.BUF D.FIFO C.IRQ",
  "engine: bit timing, stuffing, CRC, arbitration, ACK, error frames. host: IDs, filters, payload.",
  "Hardest per-bit coupling: resync + stuff + CRC + read-back + in-bit ACK inside one bit. At 1 Mbit/s 60 ticks/bit leaves ~12 ticks between sample point and next bit start for decisions -> helpers for stuff/CRC/compare.")

P(13, "Generator + capture", "ABS", "EVENT", "PP IN", "SIMPLEX", 1, 1, 1, 0, None, 60000000,
  "one rising edge per second (width 100 ms or us-scale); capture timestamps of external edges",
  "none",
  "event -> second",
  "out: T.SCHED edge at next_second (counter compare, plus trim) | DLY width | DRV low. in: WEDG | TS (fixed latency) | push timestamp.",
  "P.DRV P.SMP T.SCHED T.TS T.WEDG T.LONG T.DLY D.FIFO D.ARITH C.IRQ",
  "engine: compare-and-fire, capture. host: servo, offsets.",
  "Resolution requirement = 1 tick: capture must be hardware (counter latched by the input edge), not a polling loop. Needs a wide free-running counter (48 bits = 54 days).")

P(14, "Decode or generate", "DUR ABS", "PW MULTI", "IN PP", "SIMPLEX", 600000, 2, 2, 1, None, 600000,
  "100 symbols/s; 3 widths: 0 = 2 ms, 1 = 5 ms, P(marker) = 8 ms; Pr + P1..P9,P0; two consecutive markers = frame start; on-time = leading edge of Pr; BCD fields LSB first; SBS 17 bits",
  "IEEE 1344/C37.118 parity in control field (optional)",
  "symbol -> 10-symbol group -> frame (1 s) -> time",
  "RX: WEDG rise | TS | WEDG fall | TS | MEAS width | CLS {2,5,8 ms} -> symbol | marker pair -> frame sync, timestamp of Pr edge. TX: T.SCHED rise at symbol boundary | DVAR width by symbol | DRV low.",
  "P.DRV P.SMP T.WEDG T.TS T.MEAS T.CLS T.DVAR T.SCHED T.LONG B.MSYM B.SHI B.SHO B.CNT F.PRE F.HIER F.FIX I.PAR D.FIFO D.ARITH C.IRQ",
  "engine: width classification, marker sync, on-time timestamp. host: BCD decode.",
  "Alphabet of 3 symbols -> symbol path wider than 1 bit (2 bits/symbol).")

P(15, "Decode or generate", "DUR ABS", "PW MULTI", "IN PP", "SIMPLEX", 60000, 2, 2, 1, None, 60000,
  "IRIG-A: 1000 symbols/s, 0.2/0.5/0.8 ms widths, 100-symbol frame (0.1 s)", "optional parity", "symbol -> frame (0.1 s)",
  "as IRIG-B with 10x shorter widths.", "P.DRV P.SMP T.WEDG T.TS T.MEAS T.CLS T.DVAR T.SCHED T.LONG B.MSYM B.SHI B.SHO B.CNT F.PRE F.HIER F.FIX I.PAR D.FIFO D.ARITH C.IRQ",
  "as IRIG-B", "Same program as IRIG-B with different thresholds -> thresholds must be data/config, not code.")

P(16, "Decode or generate", "DUR ABS", "PW MULTI", "IN PP", "SIMPLEX", 6000, 2, 2, 1, None, 6000,
  "IRIG-G: 10 000 symbols/s, 20/50/80 us widths, 10 ms frame", "optional parity", "symbol -> frame (10 ms)",
  "as IRIG-B with 100x shorter widths.", "P.DRV P.SMP T.WEDG T.TS T.MEAS T.CLS T.DVAR T.SCHED B.MSYM B.SHI B.SHO B.CNT F.PRE F.HIER F.FIX I.PAR D.FIFO D.ARITH C.IRQ",
  "as IRIG-B", "")

P(17, "RX (GNSS -> us), TX optional", "ASYNC", "NRZ", "IN PP", "SIMPLEX", 521, 1, 2, 0, None, 12500,
  "UART 4800-115200 8N1; ASCII sentence '$' talker+type ',' fields '*' 2 hex checksum CR LF",
  "XOR of chars between $ and *",
  "bit -> char -> sentence -> time message tied to PPS",
  "UART RX | char '$' starts sentence (TS of first char) | XOR accumulate until '*' | 2 hex digits | CR LF.",
  "P.SMP T.RATE T.WEDG T.DLY T.ASYNC T.TS B.SHI B.ORD B.CNT F.STB F.STP F.PRE F.TERM I.XOR D.FIFO C.IRQ",
  "engine: UART + optional XOR/'$' sync/timestamp. host: parse ASCII.",
  "Pattern: async character stream + delimiter bytes + byte-level integrity.")

P(18, "RX/TX", "ASYNC ABS", "NRZ", "XCVR", "SIMPLEX", 6250, 1, 2, 0, None, 60000000,
  "9600 baud default, one message per second starting <= 1 ms after the PPS edge; CCSA frame 'C' 'M' | class | id | length (2B BE) | payload | FCS",
  "CRC-8 poly 0x31 init 0xFF reflected (verified vs examples)",
  "bit -> byte -> message (per second, tied to PPS)",
  "TX: wait PPS (C.MENG with PPS engine) | DLY < 1 ms | UART TX message. RX: UART RX | match 0x43 0x4D | LEN | CRC.",
  "P.DRV P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.SCHED T.LONG B.SHO B.SHI B.ORD B.CNT F.STB F.STP F.PRE F.LEN I.CRC D.FIFO C.MENG C.IRQ",
  "engine: UART, CRC, PPS alignment. host: payload.",
  "Coupling between two engines (PPS and UART) by an event -> inter-engine signal.")

P(19, "Decode", "DUR ABS", "PW", "IN", "SIMPLEX", 60000000, 2, 2, 1, None, 120000000,
  "1 symbol/s: carrier reduced 100 ms (0) or 200 ms (1); second 59 has no reduction -> minute marker; 59 bits BCD with 3 even parities",
  "even parity P1 P2 P3",
  "symbol -> minute frame -> time for next minute",
  "WEDG fall | TS | WEDG rise | MEAS low width | CLS (threshold 150 ms) -> SHI | IDLE > 1.5 s -> minute marker (frame start).",
  "P.SMP T.WEDG T.TS T.MEAS T.CLS T.LONG T.IDLE T.FILT B.SHI B.CNT I.PAR F.GAP F.FIX F.HIER D.FIFO D.ARITH",
  "engine: widths, gap detection. host: BCD/parity.",
  "Seconds-scale intervals (up to 2 s = 1.2e8 ticks, 27 bits). Noisy receiver output -> debounce.")

P(20, "Decode", "DUR ABS", "PW MULTI", "IN", "SIMPLEX", 60000000, 2, 2, 1, None, 60000000,
  "1 symbol/s: power reduced 0.2 s (0), 0.5 s (1), 0.8 s (marker); markers at 0,9,19..59; two markers = minute start",
  "none (fields + DST/leap info)", "symbol -> minute frame",
  "as IRIG-B with 1 s symbols.", "P.SMP T.WEDG T.TS T.MEAS T.CLS T.LONG T.FILT B.MSYM B.SHI B.CNT F.PRE F.FIX F.HIER D.FIFO D.ARITH",
  "engine: classification. host: fields.", "Same 3-symbol width code as IRIG at 1000x slower -> one program, different constants.")

P(21, "Decode", "DUR ABS", "PW MULTI", "IN", "SIMPLEX", 60000000, 3, 2, 1, None, 60000000,
  "MSF: carrier off 100/200/300 ms or off-on-off pattern -> (A,B) bit pairs; minute = 500 ms off. JJY: inverted (carrier ON 0.8/0.5/0.2 s)",
  "odd parities (MSF B bits); JJY parities", "symbol (2 bits) -> minute frame",
  "WEDG | TS | MEAS each off/on segment within the second | CLS pattern -> (A,B) symbol.",
  "P.SMP P.INV T.WEDG T.TS T.MEAS T.CLS T.LONG T.FILT B.MSYM B.SHI B.CNT I.PAR F.PRE F.FIX F.HIER D.FIFO D.ARITH",
  "engine: segment widths. host: decode.", "MSF needs more than one pulse per symbol (pattern of widths), JJY needs inversion.")

P(22, "Measure", "ABS", "EVENT", "IN", "SIMPLEX", 6, 1, 1, 0, None, 60000000,
  "continuous 10 MHz square wave; gate from PPS or N ticks",
  "none", "edge -> gate interval -> frequency/phase",
  "count edges in gate (one edge every 6 ticks) | TS first and last edge (reciprocal counting) | phase = TS(first edge after PPS) - TS(PPS).",
  "P.SMP T.WEDG T.TS T.MEAS T.SCHED T.LONG B.CNT D.ARITH D.FIFO C.MENG",
  "engine: edge counter + captures. host: ppb arithmetic.",
  "An edge every 6 ticks leaves no room for a software loop of >2 instructions per edge -> hardware edge counter / capture.")

P(23, "Measure", "ABS", "EVENT", "IN", "SIMPLEX", 1, 1, 1, 0, None, 60000000,
  "two PPS inputs", "none", "event pair -> interval series",
  "WEDG A | TS | WEDG B | TS | subtract.", "P.SMP T.WEDG T.TS T.MEAS T.LONG D.ARITH D.FIFO C.MENG",
  "engine: two captures. host: statistics.", "Two simultaneous captures -> two capture channels or a 2-pin wait-any with source tag.")

P(24, "TX+RX via LIU", "FOLLOW OWN", "NRZ", "IN PP", "SIMPLEX FULL", 29, 1, 2, 0, None, 7680,
  "256-bit frames (32 timeslots x 8) at 8000/s; TS0 alternates FAS x0011011 / NFAS x1A...; CRC-4 multiframe of 16 frames; TS16 CAS multiframe",
  "CRC-4 over sub-multiframe, E-bits",
  "bit -> timeslot -> frame -> multiframe",
  "RX: x(bits){ WEDG RXC | SMP RXD -> SHI } | sliding FAS search (7-bit compare at every bit position until 3 confirmations) | count 256 per frame | CRC-4. TX: on own/LIU clock: SHO per bit.",
  "P.SMP P.DRV T.FOLW T.WEDG T.FRAC B.SHI B.SHO B.CNT F.PRE F.HIER F.FIX I.CRC D.ARITH D.BUF D.FIFO C.IRQ C.MENG",
  "engine: alignment, framing, CRC-4, TS0 extraction. host: alarms, selected timeslots.",
  "Alignment = sliding pattern match on a bitstream (compare shift register with pattern every bit). Payload 2 Mbit/s exceeds host link -> process TS0 only or loop back.")

P(25, "TX+RX via LIU", "FOLLOW OWN", "NRZ", "IN PP", "SIMPLEX FULL", 39, 1, 2, 0, None, 7720,
  "193-bit frames (F bit + 24x8) at 8000/s; SF: Ft/Fs patterns over 12 frames; ESF: FPS 001011 over 24 frames, CRC-6, FDL",
  "CRC-6 (ESF)", "bit -> timeslot -> frame -> (extended) superframe",
  "as E1: follow LIU clock, count 193, search F-bit pattern spread over frames, CRC-6.",
  "P.SMP P.DRV T.FOLW T.WEDG T.FRAC B.SHI B.SHO B.CNT F.PRE F.HIER F.FIX I.CRC D.ARITH D.BUF D.FIFO C.IRQ C.MENG",
  "as E1", "Framing pattern is spread one bit per frame -> pattern match across frames (state over 193-bit strides).")

P(26, "Controller (STA)", "OWN", "NRZ", "PP TA", "HALF MDROP", 24, 2, 1, 0, 18, 1000,
  "PRE 32x1 | ST 01 | OP 10 read/01 write | PHYAD 5 | REGAD 5 | TA (write 10; read Z0) | DATA 16 | idle Z; MSB first",
  "none", "bit -> 64-bit frame -> register access",
  "x(32){ DRV 1 | MDC pulse } | x(14){ DRV SHO | MDC pulse } | read: DIR in | 2 TA clocks | x(16){ MDC rise | SMP (data valid 0-300 ns after rise) -> SHI } ; write: x(18){ DRV | MDC }.",
  "P.DRV P.DIR P.SMP P.CLKO T.DLY T.RATE B.SHO B.SHI B.ORD B.CNT F.PRE F.FIX C.TURN C.CMD D.FIFO",
  "engine: frame. host: PHY register semantics.", "Clean example of 'clocked shift + turnaround at fixed bit position'.")

P(27, "Controller (STA)", "OWN", "NRZ", "PP TA", "HALF MDROP", 24, 2, 1, 0, 18, 1000,
  "ST 00 | OP 00 addr/01 write/11 read/10 read-inc | PRTAD 5 | DEVAD 5 | TA | 16 bits; two frames per access",
  "none", "bit -> frame -> address frame + data frame",
  "as Clause 22 with different header constants.", "P.DRV P.DIR P.SMP P.CLKO T.DLY T.RATE B.SHO B.SHI B.ORD B.CNT F.PRE F.FIX C.TURN C.CMD C.SEQ D.FIFO",
  "as Clause 22", "Header fields are constants -> same program, different data.")

P(28, "Controller", "OWN", "NRZ", "OD", "HALF MDROP", 150, 4, 1, 0, None, 2100000,
  "I2C at 0x50 (A0h) and 0x51 (A2h); register reads of ID and diagnostics", "checksums CC_BASE/CC_EXT/CC_DMI (host)",
  "I2C message -> memory map", "I2C controller program; host does memory-map semantics.",
  "P.OD P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT B.SHO B.SHI B.ORD B.CNT F.COND C.BR C.HS C.CMD C.SEQ D.FIFO",
  "engine: I2C. host: everything else.", "Engine-identical to I2C controller: value is in host software.")
P(29, "Controller", "OWN", "NRZ", "OD", "HALF MDROP", 150, 4, 1, 0, None, 2100000,
  "I2C 0x50, lower page + paged upper pages (byte 127 page select)", "CC bytes (host)", "I2C -> paged memory map",
  "I2C controller program.", "P.OD P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT B.SHO B.SHI B.ORD B.CNT F.COND C.BR C.HS C.CMD C.SEQ D.FIFO",
  "as SFF-8472", "")
P(30, "Controller", "OWN", "NRZ", "OD", "HALF MDROP", 60, 4, 1, 0, None, 2100000,
  "I2C 0x50 up to 1 MHz, banked/paged; module and data-path state machines polled by host", "none at wire level", "I2C -> paged map -> module state machine",
  "I2C controller program at Fm+.", "P.OD P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT B.SHO B.SHI B.ORD B.CNT F.COND C.BR C.HS C.CMD C.SEQ D.FIFO",
  "as SFF-8472", "")
P(31, "Controller", "ABS", "EVENT", "PP IN", "SIMPLEX", 60, 1, 0, 1, None, 600000,
  "level pins: TX_DISABLE/ResetL/LPMode out; LOS/TX_FAULT/MOD_ABS/IntL/ModPrsL in", "none", "event -> host interrupt",
  "outputs: DRV with timed pulses (ResetL >= 10 us). inputs: FILT | WEDG any of several pins | TS | push (pin id, level, time).",
  "P.DRV P.SMP T.WEDG T.WPAT T.FILT T.DLY T.LONG T.TS C.IRQ D.FIFO",
  "engine: debounce, edge events with timestamps, timed pulses. host: policy.", "Wait-for-any-of-N-pins with identification of which pin changed.")

P(32, "Controller and target", "OWN FOLLOW", "NRZ", "OD", "HALF MDROP MMASTER", 150, 4, 2, 0, None, 2100000,
  "I2C framing + SMBus protocols (quick, send/receive byte, read/write byte/word, block, process call); PEC byte; ALERT# line; clock-low timeout 25-35 ms",
  "PEC = CRC-8 poly 0x07 over all bytes incl. address", "bit -> byte -> SMBus protocol -> device command",
  "I2C program + CRC-8 update per bit/byte + TOUT on SCL low > 25 ms (reset interface) + ALERT# WEDG -> IRQ.",
  "P.OD P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT T.LONG T.FOLW T.WEDG T.WPAT B.SHO B.SHI B.ORD B.CNT B.RB I.CRC F.COND C.BR C.ADR C.HS C.ARB C.CMD D.FIFO C.IRQ",
  "engine: I2C + PEC + timeouts. host: protocol semantics.", "CRC in the shift path (bitwise update while shifting).")
P(33, "Controller and target", "OWN FOLLOW", "NRZ", "OD", "HALF MDROP", 60, 4, 2, 0, None, 2100000,
  "SMBus at 100k/400k/1M; command codes; LINEAR11/16 data formats", "PEC CRC-8", "SMBus -> PMBus command -> telemetry",
  "as SMBus.", "P.OD P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT T.LONG T.FOLW T.WEDG T.WPAT B.SHO B.SHI B.ORD B.CNT B.RB I.CRC F.COND C.BR C.ADR C.HS C.ARB C.CMD D.FIFO C.IRQ",
  "engine: SMBus. host: LINEAR11 arithmetic.", "")
P(34, "Controller and target (both at once)", "OWN FOLLOW", "NRZ", "OD", "HALF MMASTER", 600, 4, 2, 0, None, 2100000,
  "I2C 100 kHz multi-master, write-only messages: rsSA | netFn/LUN | chk1 | rqSA | seq/LUN | cmd | data | chk2",
  "two's-complement checksums", "bit -> byte -> IPMB message (request/response pair)",
  "listener (I2C target at own address) always active on the same pins + controller (to send) with arbitration; response sent later as a new controller write.",
  "P.OD P.SMP P.CLKO P.SHR T.DLY T.RATE T.WLV T.TOUT T.FOLW T.WEDG T.WPAT B.SHO B.SHI B.ORD B.CNT B.RB I.SUM F.COND C.ADR C.BR C.HS C.ARB C.CMD C.MENG D.FIFO C.IRQ",
  "engine: target listener + controller. host: messages.", "Two roles on the same two wires at once -> two sequencers sharing pins (P.SHR) or one program switching roles.")
