from rec import P
# IDs 103-134

P(103, "Receive or send", "DUR", "PD MULTI", "IN PP", "SIMPLEX", 180, 1, 3, 0, None, 138240,
  "unit tick 3 us (3-90 us, +-20% clock tolerance); every pulse falling-edge to falling-edge; low part >= 4 ticks; sync/calibration 56 ticks | status nibble | 1-6 data nibbles (12+v ticks each) | CRC nibble | optional pause pulse",
  "CRC-4 (x^4+x^3+x^2+1, seed 0101) over data nibbles; slow-channel serial messages over 16/18 frames with own CRC", "nibble -> frame -> slow-channel message",
  "RX: WEDG fall | TS | period | first: sync (56 units) -> learn unit = period/56 (LRN) | each next: nibble = round(period/unit) - 12 (CLS by arithmetic, 16 levels) | CRC. TX: DRV low 5 units | high rest | period = (12+v) units (DVAR).",
  "P.DRV P.SMP T.WEDG T.TS T.MEAS T.CLS T.LRN T.DVAR B.SHI B.SHO B.CNT B.MSYM I.CRC F.PRE F.FIX D.ARITH D.FIFO",
  "engine: period capture and nibble conversion. host: signals.", "16-level duration code: classification is scale-and-subtract, not a threshold; needs division or ratio by the learned unit.")
P(104, "Receive (ECU side)", "RECOV ABS", "MAN", "XCVR", "SIMPLEX", 480, 2, 2, 0, None, 30000,
  "sensor -> ECU current-modulated Manchester 125 (189) kbit/s via interface IC; ECU sync pulse by voltage modulation; frame: 2 start bits | 10-28 data bits LSB first | parity or CRC-3; time slots after sync",
  "even parity or CRC-3 (x^3+x+1, seed 111)", "bit -> frame -> slot schedule",
  "T.SCHED sync pulse | for each slot: WEDG start | Manchester decode (DPLL) | SHI | CRC-3.", "P.DRV P.SMP T.SCHED T.DPLL T.WEDG T.DLY B.MAN B.SHI B.ORD B.CNT I.PAR I.CRC F.PRE F.FIX D.FIFO",
  "engine: decode. host: values.", "Low confidence on details (see protocols/ref).")
P(105, "Node", "DUR", "PW MULTI", "XCVR", "HALF MMASTER", 3840, 1, 2, 1, 12000, 16800,
  "10.4 kbit/s VPW: symbols short 64 us / long 128 us, alternating active/passive; 1 = short active or long passive, 0 = long active or short passive; SOF active 200 us; EOD passive 200 us; EOF passive 280 us; header 1/3 B; CRC-8; optional in-frame response (IFR) after EOD",
  "CRC-8 SAE J1850 (verified)", "symbol -> bit -> byte -> frame (+IFR)",
  "TX: x{ DRV level (alternates) | DLY duration from (bit, level) (DVAR) | RB (arbitration: active wins) }. RX: WEDG | TS | MEAS | CLS with current level -> bit or SOF/EOD/EOF.",
  "P.DRV P.SMP P.SHR T.WEDG T.TS T.MEAS T.CLS T.DVAR T.IDLE B.RB B.MSYM B.SHO B.SHI B.ORD B.CNT I.CRC F.PRE F.TERM C.ARB C.RESP C.BR D.FIFO",
  "engine: symbol codec, arbitration. host: messages.", "Bit value depends on (level, duration) pair.")
P(106, "Node", "OWN DUR", "PW", "XCVR", "HALF MMASTER", 1440, 2, 2, 1, 12000, 4320,
  "41.6 kbit/s: bit 24 us, 1 = active 8 us, 0 = active 16 us; SOF active 32 us + passive to 48 us; EOD 48 us; EOF 72 us; differential bus; CRC-8; IFR",
  "CRC-8 SAE J1850", "bit -> byte -> frame",
  "TX: DRV active | DLY (bit ? 8 : 16 us) | DRV passive | RB | DLY rest. RX: WEDG | DLY 12 us | SMP (active still = 0).", "P.DRV P.SMP P.SHR T.WEDG T.DLY T.DVAR T.IDLE B.RB B.MSYM B.SHO B.SHI B.ORD B.CNT I.CRC F.PRE F.TERM C.ARB C.RESP C.BR D.FIFO",
  "as VPW", "")
P(107, "Node", "RECOV", "NRZ", "XCVR", "MMASTER BCAST INBIT", 30, 3, 4, 2, 6, 1500,
  "Classical CAN arbitration at 500k-1M then BRS switches to 2 Mbit/s data phase until CRC delimiter; FDF/res/BRS/ESI bits; DLC 9-15 -> 12-64 bytes; stuff count field; fixed stuff bits in CRC field; CRC-17 / CRC-21",
  "CRC-17 (0x1685B) / CRC-21 (0x102899), stuff count with parity", "bit (two rates) -> frame",
  "as CAN, plus at BRS sample point: RSW to data rate; transmitter delay compensation: secondary sample point = measured TXD->RXD loop delay + offset (MEAS once per frame).",
  "P.DRV P.SMP T.RATE T.RSW T.DPLL T.WEDG T.MEAS T.IDLE B.SHO B.SHI B.STF B.RB B.CNT I.CRC D.LUT F.PRE F.LEN F.TERM C.INBIT C.ARB C.ADR C.BR C.RESP D.BUF D.FIFO C.IRQ",
  "as CAN", "Read-back compare point moves by a measured delay -> sample point must be data-driven.")
P(108, "Controller (and gear emulation)", "RECOV", "MAN", "XCVR", "HALF MDROP", 50000, 2, 1, 0, 180000, 562500,
  "1200 bit/s Manchester, Te = 416.7 us; forward frame: start (1) + 16 bits (24 for DALI-2 input devices) + >= 4 Te idle stop; backward frame: start + 8 bits, sent 2.9-9.2 ms after forward; config commands sent twice within 100 ms; DALI-2 collision detection",
  "none (send-twice redundancy for config)", "half-bit -> bit -> forward/backward frame -> command",
  "TX: x(bits){ DRV ~b | DLY Te | DRV b | DLY Te } | idle. RX: WEDG start | DLY 3/4 bit | SMP (Manchester by delayed sampling) per bit | gap -> end. backward: TOUT window.",
  "P.DRV P.SMP T.ASYNC T.WEDG T.DLY T.LONG T.IDLE T.TOUT B.MAN B.SHO B.SHI B.ORD B.CNT B.RB I.CPL F.STB F.GAP C.RESP C.BR C.ADR D.FIFO",
  "engine: Manchester frames. host: commands.", "Manchester with a start bit can be decoded with edge-sync + delayed sampling (no DPLL needed at low rate).")
P(109, "TX+RX", "RECOV", "RZ", "CMP IN XCVR", "SIMPLEX", 600, 2, 2, 0, None, 2400,
  "32-bit words, bipolar RZ: each bit HI (1) or LO (0) for half a bit then NULL; 100 kbit/s or 12.5 kbit/s; >= 4 bit-times NULL between words; bit 1 first; label bits 1-8 sent with label MSB first (reversed vs data); SDI, data, SSM, odd parity",
  "odd parity bit 32", "bit -> 32-bit word",
  "TX: x(32){ CMP drive line A (1) or B (0) (PSEL) | DLY Tb/2 | CMP NULL | DLY Tb/2 } | NULL 4 bits. RX: WPAT ONE or ZERO input active | which -> bit | SHI | gap -> word end.",
  "P.DRV P.CMP P.SMP T.RATE T.WPAT T.WEDG T.IDLE B.RZ B.PSEL B.SHO B.SHI B.ORD B.CNT I.PAR F.GAP F.FIX D.FIFO",
  "engine: word codec. host: labels.", "Per-field bit order (label reversed) -> bit-reverse on a sub-field.")
P(110, "BC or RT", "RECOV", "MAN MULTI", "CMP XCVR", "HALF MDROP", 60, 2, 2, 1, 240, 840,
  "1 Mbit/s Manchester II; 20-bit words: 3-bit-time sync (command/status: + then -, data: - then +) | 16 bits MSB first | odd parity; RT response 4-12 us; gap >= 4 us; no-response timeout 14 us",
  "odd parity per word", "half-bit -> word (with sync type) -> message (command, data, status)",
  "TX: CMP sync pattern (MSYM) | x(17){ CMP ~b 30 ticks | CMP b 30 ticks }. RX: WPAT sync (1.5 us level) -> word type | Manchester decode (DPLL) | parity. RT role: ADR + auto status word within 4-12 us.",
  "P.DRV P.CMP P.SMP P.DE T.RATE T.DPLL T.WEDG T.MEAS T.IDLE T.TOUT B.MAN B.MSYM B.SHO B.SHI B.ORD B.CNT I.PAR F.PRE F.FIX C.ADR C.BR C.RESP C.TURN D.PRL D.FIFO",
  "engine: words, response timing. host: message semantics.", "Sync symbol = deliberate Manchester violation (non-binary symbol). RT reply deadline 240-720 ticks -> autonomous.")
P(111, "Master", "OWN", "NRZ", "PP IN XCVR", "HALF", 12, 2, 2, 1, None, 1200,
  "MA idle high, SLO idle high; master clocks; slave ACK (SLO low, possibly several clocks = processing/line delay) | start 1 | CDS | data MSB first | nE | nW | CRC-6 inverted; then timeout (SLO low then high); CDM via MA level during timeout",
  "CRC-6 (x^6+x+1) inverted", "bit -> frame -> control-channel message (CDS/CDM over many frames)",
  "x{ clock MA | SMP SLO } until start bit (clock-until-pattern, counts line delay) | x(n){ clock | SMP -> SHI } | stop clock | WLV SLO high (TOUT) with MA = CDM.",
  "P.DRV P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT T.MEAS B.SHI B.ORD B.CNT I.CRC F.PRE C.BR D.FIFO",
  "engine: frame. host: register channel.", "'Keep clocking until a pattern appears' is a loop that must emit a clock edge on each iteration.")
P(112, "Master", "OWN", "NRZ", "PP IN XCVR", "SIMPLEX", 30, 2, 1, 0, None, 1500,
  "clock bursts; first falling edge latches position; data MSB first (Gray or binary); monoflop time 15-25 us before next frame", "optional parity/error bit", "bit -> position word",
  "x(n){ CLK low | DLY | CLK high | SMP -> SHI } | DLY tm.", "P.DRV P.SMP P.CLKO T.DLY T.RATE B.SHI B.ORD B.CNT I.PAR D.LUT D.FIFO",
  "engine: read. host: Gray decode.", "")
P(113, "Master", "OWN", "NRZ", "PP TA XCVR", "HALF", 30, 2, 2, 1, None, 1500,
  "CLOCK + DATA via RS-485 (DE); idle CLOCK high, DATA low; 2 clocks | mode 3 bits + inverted 3 bits | encoder calc time | start | F1 (F2) | position LSB first | CRC-5 | recovery time; propagation delay measured and compensated",
  "CRC-5 (params to verify); inverted mode bits", "bit -> frame -> mode command",
  "x(8){ DRV DATA, clock } | DE off (DIR) | clock until start bit (MEAS delay) | x(n){ clock | SMP -> SHI } | CRC | DLY recovery.",
  "P.DRV P.DE P.DIR P.SMP P.CLKO T.DLY T.RATE T.MEAS T.TOUT B.SHO B.SHI B.ORD B.CNT I.CRC I.CPL F.PRE C.TURN C.BR C.SEQ D.FIFO",
  "engine: frame + delay compensation. host: commands.", "Same 'clock until start bit' pattern as BiSS-C.")
P(114, "Master (or encoder emulation)", "ASYNC", "NRZ", "XCVR", "HALF", 24, 1, 2, 0, 120, 1000,
  "2.5 Mbit/s RS-485 half-duplex; 10-bit UART-like fields; CF = sync 010 + data ID + parity; reply CF | SF | DF0..n | CRC-8; reply within a few us",
  "ID parity; CRC-8", "bit -> field -> request/reply",
  "DE | TX CF | DE off | RX reply fields (count by ID: LEN) | CRC.", "P.DRV P.DE P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.TOUT B.SHO B.SHI B.ORD B.CNT I.PAR I.CRC F.STB F.STP F.LEN C.TURN C.BR C.RESP D.PRL D.FIFO",
  "engine: request/reply. host: positions.", "Encoder-emulation reply deadline ~2 us -> autonomous.")
P(115, "Source/sink (via CC front end)", "RECOV", "BMC BLK MULTI", "XCVR", "HALF", 200, 2, 3, 1, 11700, 66000,
  "300 kbit/s BMC; preamble 64 alternating bits | SOP (Sync-1 x3, Sync-2) | header 16 b | data objects | CRC-32 | EOP; 4b5b coded LSB first; GoodCRC within tTransmit; retries after tReceive 0.9-1.1 ms",
  "CRC-32; 4b5b code validity", "half-cell -> bit -> 5b symbol -> 4b nibble -> message",
  "TX: x(bits){ toggle | DLY 100 | (bit ? toggle) | DLY 100 }. RX: WEDG | MEAS (100 or 200 ticks) | CLS -> bit (DPLL) | 5b -> LUT -> nibble | K-code detect | CRC.",
  "P.DRV P.DE P.SMP T.DPLL T.WEDG T.MEAS T.CLS T.IDLE T.TOUT B.BMC B.BLK B.MSYM B.SHO B.SHI B.ORD B.CNT I.CRC D.LUT F.PRE F.TERM C.RESP C.TURN D.PRL D.FIFO",
  "engine: BMC + 4b5b + CRC + GoodCRC. host: policy.", "")
P(116, "TX (and RX via demodulating receiver)", "DUR", "PD MULTI", "PP IN", "SIMPLEX", 33750, 2, 1, 1, None, 540000,
  "38 kHz carrier; leader 9 ms mark + 4.5 ms space; bit = 562.5 us mark + 562.5 (0) or 1687.5 us (1) space; 32 bits LSB first: addr, ~addr, cmd, ~cmd; stop mark; repeat code every 108 ms",
  "complement fields", "bit -> frame -> repeats",
  "TX: x(bits){ CAR on DLY 562.5 us | CAR off DLY (bit ? 1687.5 : 562.5) us }. RX: WEDG | TS | MEAS space | CLS.",
  "P.DRV P.SMP T.FRAC T.DVAR T.WEDG T.TS T.MEAS T.CLS T.LONG T.SCHED B.CAR B.MSYM B.SHO B.SHI B.ORD B.CNT I.CPL F.PRE F.GAP D.FIFO C.MENG",
  "engine: modulation/decode. host: codes.", "Carrier gating = a second timeline (carrier generator) controlled by the data engine.")
P(117, "TX/RX", "DUR RECOV", "MAN", "PP IN", "SIMPLEX", 53340, 2, 1, 0, None, 106680,
  "36 kHz carrier; bit 1.778 ms Manchester (1 = space then mark); 14 bits MSB first: S1, S2/field, toggle, 5 addr, 6 cmd; repeat 113.8 ms",
  "none", "bit -> frame",
  "TX: x(14){ CAR ~b half | CAR b half }. RX: WEDG first | DLY 3/4 bit | SMP per bit.", "P.DRV P.SMP T.FRAC T.DLY T.WEDG T.LONG B.CAR B.MAN B.SHO B.SHI B.ORD B.CNT F.STB F.GAP D.FIFO C.MENG",
  "engine: codec. host: codes.", "")
P(118, "TX/RX", "DUR RECOV", "MAN MULTI", "PP IN", "SIMPLEX", 26640, 2, 1, 0, None, 159840,
  "36 kHz; t = 444 us; leader 6t mark + 2t space; start bit; mode 3 bits; trailer bit double width; 8 addr + 8 cmd; Manchester with 1 = mark then space", "none", "bit -> frame",
  "as RC-5 plus leader and double-width trailer symbol.", "P.DRV P.SMP T.FRAC T.DLY T.DVAR T.WEDG T.MEAS T.LONG B.CAR B.MAN B.MSYM B.SHO B.SHI B.ORD B.CNT F.PRE F.GAP D.FIFO C.MENG",
  "as RC-5", "Mixed symbol widths inside one Manchester frame.")
P(119, "TX/RX", "DUR", "PW MULTI", "PP IN", "SIMPLEX", 36000, 2, 1, 1, None, 144000,
  "40 kHz; leader 2.4 ms mark; each bit 0.6 ms space + mark 1.2 ms (1) or 0.6 ms (0); 12/15/20 bits LSB first; repeat every 45 ms", "none", "bit -> frame",
  "TX: leader | x(bits){ space 0.6 ms | CAR mark (bit ? 1.2 : 0.6 ms) }. RX: MEAS mark widths.", "P.DRV P.SMP T.FRAC T.DVAR T.WEDG T.TS T.MEAS T.CLS T.LONG T.SCHED B.CAR B.MSYM B.SHO B.SHI B.ORD B.CNT F.PRE F.GAP D.FIFO C.MENG",
  "engine: codec. host: codes.", "")
P(120, "Receive (and send)", "DUR", "PW MULTI", "IN PP", "SIMPLEX", 18000, 2, 2, 1, None, 600000,
  "EV1527: sync 1T high + 31T low, bits 1 = 3T/1T, 0 = 1T/3T, 24 bits; PT2262: tri-state digits from two pulses each (0, 1, F), sync 4a/124a; repeated frames", "none (repeats)", "pulse pair -> digit -> frame",
  "WEDG | TS | MEAS high and low | learn unit T from sync (LRN) | CLS ratio -> bit/tri-state | gap -> frame.", "P.SMP P.DRV T.WEDG T.TS T.MEAS T.CLS T.LRN T.DVAR T.FILT T.LONG B.MSYM B.SHI B.SHO B.CNT F.PRE F.GAP D.ARITH D.FIFO",
  "engine: pulse classification. host: codes.", "Ratio classification relative to a learned unit (clock tolerance large).")
P(121, "Initiator and follower", "DUR", "PW MULTI", "OD", "HALF MDROP MMASTER BCAST INBIT", 144000, 3, 1, 1, 21000, 270000,
  "start bit: low 3.7 ms, total 4.5 ms; data bit 2.4 ms: 0 = 1.5 ms low, 1 = 0.6 ms low; sample at 1.05 ms; blocks: 8 bits + EOM + ACK; follower ACKs by extending low in the ACK bit; arbitration on initiator bits; signal-free time 3/5/7 bit periods",
  "none (ACK, retries)", "bit -> block -> message",
  "TX bit: WLV idle | OD low | DLY (bit ? 0.6 : 1.5 ms) | release | at 1.05 ms SMP (RB: arbitration) | DLY to 2.4 ms. RX bit: WEDG fall | DLY 1.05 ms | SMP | in ACK bit if addressed: OD low until 1.5 ms (in-bit).",
  "P.OD P.SMP T.WEDG T.WLV T.DLY T.DVAR T.IDLE T.LONG B.SHO B.SHI B.RB B.MSYM B.ORD B.CNT F.STB F.TERM C.INBIT C.ARB C.ADR C.BR D.FIFO",
  "engine: bit timing, ACK, arbitration. host: opcodes.", "In-bit ACK: a follower extends the initiator's own bit.")
P(122, "Host", "DUR", "PW MULTI", "OD", "HALF MDROP", 6000, 2, 1, 1, 15600, 180000,
  "attention low 800 us, sync high 65 us, command 8 bits (bit cell 100 us: 0 = 65 low/35 high, 1 = 35 low/65 high), stop bit; Tlt 140-260 us; device: start bit + 2-8 bytes + stop; SRQ: device holds stop bit low ~300 us; reset low >= 3 ms",
  "none", "bit -> command/data -> polling loop",
  "OD low 800 us | release 65 us | x(8){ OD low (bit ? 35 : 65 us) | release | DLY rest } | stop | MEAS stop-bit low (SRQ) | WEDG device start (TOUT 260 us) | x(bits){ WEDG fall | DLY 50 us | SMP }.",
  "P.OD P.SMP T.WEDG T.DLY T.DVAR T.MEAS T.TOUT T.LONG B.SHO B.SHI B.MSYM B.ORD B.CNT F.RST F.STB F.STP C.INBIT C.BR C.TURN C.CMD D.FIFO",
  "engine: frames. host: device polling.", "")
P(123, "Host (or pad emulation)", "OWN FOLLOW", "NRZ", "PP IN", "SIMPLEX", 720, 2, 1, 0, 120, 720,
  "LATCH high 12 us, then 8 (NES) or 16 (SNES) CLK pulses (6 us half-periods); DATA active-low, next button on each CLK rise", "none", "bit -> button word",
  "host: DRV LATCH pulse | x(n){ SMP DATA -> SHI | CLK low | DLY | CLK high | DLY }. pad: WEDG LATCH -> load preloaded word | x(n){ DRV bit | WEDG CLK rise }.",
  "P.DRV P.SMP P.CLKO T.DLY T.FOLW T.WEDG B.SHO B.SHI B.ORD B.CNT F.CS D.PRL D.FIFO",
  "engine: read or emulate. host: buttons.", "")
P(124, "Console or controller emulation", "DUR", "PW MULTI", "OD", "HALF", 240, 2, 1, 1, 180, 360,
  "~250 kbit/s single OD wire; bit 4 us: 0 = 3 us low + 1 us high, 1 = 1 us low + 3 us high; console stop 1 us low, controller stop 2 us low; commands 0x00 info, 0x01 poll (N64), 0x40 0x03 rr (GC); controller replies ~2-4 us after",
  "accessory CRC-8 (N64)", "bit -> byte -> command/response",
  "TX: x(bits){ OD low | DLY (bit ? 60 : 180) | release | DLY rest } | stop. RX: x{ WEDG fall | DLY 120 (2 us) | SMP -> SHI } until stop. Emulation: reply within ~2-4 us from preloaded buffer.",
  "P.OD P.SMP T.WEDG T.DLY T.DVAR T.TOUT B.SHO B.SHI B.MSYM B.ORD B.CNT I.CRC C.TURN C.RESP D.PRL D.FIFO",
  "engine: codec + fast reply. host: state.", "")
P(125, "Master or slave", "OWN FOLLOW", "NRZ", "PP IN", "SIMPLEX FULL", 20, 2, 1, 0, 9, 1000,
  "SCK (BCLK), WS (LRCLK: 0 left), SD; MSB first, data starts 1 SCK after WS change (Philips), left-/right-justified variants; continuous", "none", "bit -> sample -> stereo frame",
  "master: x{ DRV SD=SHO, WS (edge one bit early), SCK low | SCK high } (NCO for 3.072 MHz). slave: WEDG SCK fall: DRV / rise: SMP.",
  "P.DRV P.SMP P.CLKO T.RATE T.FRAC T.FOLW T.WEDG T.KEEP B.SHO B.SHI B.ORD B.CNT F.CS D.FIFO",
  "engine: stream. host: audio (bandwidth-limited).", "Continuous stream: underrun = audible glitch (T.KEEP). Frame signal changes one bit before data (offset framing).")
P(126, "Master or slave", "OWN FOLLOW", "NRZ", "PP IN", "SIMPLEX", 10, 2, 1, 0, 5, 1000,
  "BCLK, frame sync pulse at frame start (1 BCLK or 50%), N slots x 32 bits, DSP mode A/B offset", "none", "bit -> slot -> frame",
  "as I2S with slot counting.", "P.DRV P.SMP P.CLKO T.RATE T.FRAC T.FOLW T.WEDG T.KEEP B.SHO B.SHI B.ORD B.CNT F.CS D.FIFO", "as I2S", "")
P(127, "Controller", "OWN", "NRZ", "PP IN", "SIMPLEX", 20, 2, 1, 0, 9, 1000,
  "CLK 1-3.2 MHz out; two mics share DATA: one drives after rising edge, the other after falling edge; 1-bit sigma-delta stream; decimation (CIC + FIR) to PCM", "none", "bit -> PCM sample (after decimation)",
  "x{ CLK high | DLY | SMP DATA (ch A) | CLK low | DLY | SMP DATA (ch B) } -> 2 streams | CIC accumulate (on chip) or stream raw.", "P.DRV P.SMP P.CLKO T.RATE T.FRAC T.KEEP B.SHI B.CNT D.ARITH D.FIFO",
  "engine: sampling (+CIC). host: filtering.", "Sample on both clock phases into two streams; raw rate 3 Mbit/s x 2 -> decimate on chip.")
P(128, "TX/RX", "RECOV", "BMC MULTI", "PP IN", "SIMPLEX", 29, 2, 2, 0, None, 1000,
  "biphase-mark, 64 bits/frame at 32 kHz = 2.048 Mbit/s (half-cell 14.65 ticks); preambles B/M/W violate BMC; subframe: 4 preamble + 4 aux + 20 audio LSB first + V U C P; 192-frame channel-status block",
  "even parity per subframe", "half-cell -> bit -> subframe -> frame -> block",
  "TX: x(bits){ toggle | DLY half | (bit ? toggle) | DLY half } with NCO. RX: WEDG | MEAS (1T/2T/3T) | CLS -> bits / preamble (3T) | SHI.",
  "P.DRV P.SMP T.FRAC T.DPLL T.WEDG T.MEAS T.CLS T.KEEP B.BMC B.MSYM B.SHO B.SHI B.ORD B.CNT I.PAR F.PRE F.HIER F.FIX D.FIFO",
  "engine: BMC + preambles. host: audio.", "14.6 ticks per half-cell -> BMC codec should be hardware (line coder), preamble = special symbol.")
P(129, "TX/RX", "RECOV", "BMC MULTI", "XCVR", "SIMPLEX", 29, 2, 2, 0, None, 1000,
  "as S/PDIF; professional channel status with CRC-8 in byte 23; 110-ohm balanced", "parity + channel-status CRC-8", "as S/PDIF",
  "as S/PDIF.", "P.DRV P.SMP T.FRAC T.DPLL T.WEDG T.MEAS T.CLS T.KEEP B.BMC B.MSYM B.SHO B.SHI B.ORD B.CNT I.PAR I.CRC F.PRE F.HIER F.FIX D.FIFO", "as S/PDIF", "")
P(130, "Controller", "STROBE", "PAR", "PP TA PARB", "SIMPLEX HALF", 27, 2, 1, 0, None, 2400000,
  "RS, R/W, E, DB7-DB4 (4-bit) or DB7-DB0; data latched on E falling, E high >= 450 ns; init: > 40 ms, 0x3 x3 with 4.1 ms/100 us waits, 0x2, function set...; busy flag on DB7 (read)",
  "none", "nibble -> byte -> instruction/data",
  "x(nibbles){ DRV RS, D[7:4]=SHO(4) | E high DLY 27 | E low } | DLY 37 us or poll busy (DIR in, E, SMP DB7).", "P.PAR P.DRV P.DIR P.SMP T.DLY T.LONG T.WLV B.SHO B.CNT F.CS C.HS C.SEQ C.CMD D.FIFO",
  "engine: strobes, delays. host: text.", "Control bit (RS) travels with each data word.")
P(131, "Controller", "STROBE", "PAR", "PP TA PARB", "SIMPLEX HALF", 18, 2, 1, 0, None, 7200000,
  "8080: CS#, D/C#, WR#, RD#, D[7:0]; write latched on WR# rise (twc >= 66 ns); 6800: E, R/W#; DCS commands then pixel streams", "none", "word -> command/parameters -> pixel stream",
  "x(words){ DRV D/C, D[7:0]=SHO(8), WR low | DLY | WR high }.", "P.PAR P.DRV P.DIR P.SMP T.DLY T.LONG B.SHO B.CNT F.CS C.SEQ C.CMD D.FIFO D.BUF",
  "engine: bus cycles. host: graphics.", "8 data lanes + per-word control bit.")
P(132, "Host", "STROBE", "PAR", "PP IN PARB", "SIMPLEX", 30, 3, 1, 1, None, 600,
  "wait BUSY low; data setup >= 0.5 us; nStrobe low 0.5-500 us; data hold; printer raises BUSY, pulses nACK, drops BUSY", "none", "byte -> stream",
  "x(bytes){ WLV BUSY low (TOUT) | DRV D[7:0]=SHO(8) | DLY 0.5 us | nStrobe low DLY 0.5 us | high | WEDG nACK or BUSY }.", "P.PAR P.DRV P.SMP T.DLY T.WLV T.WEDG T.TOUT B.SHO B.CNT F.CS C.HS D.FIFO",
  "engine: handshake. host: data.", "Pure handshake pacing (no clock).")
P(133, "Generator", "OWN ABS", "PAR", "PP PARB", "SIMPLEX", 2, 1, 1, 0, None, 1000,
  "640x480@60: H 640+16+96+48 = 800 px (31.78 us), V 480+10+2+33 = 525 lines; HSYNC/VSYNC negative; pixel clock 25.175 MHz (2.38 ticks)",
  "none", "pixel -> line -> frame",
  "line: DRV HSYNC low DLY 229 | porch 114 | x(pixels){ DRV RGB=SHO(3-6) DLY ~4.8 } | porch 38 ; frame: line count, VSYNC on lines 490-491.",
  "P.PAR P.DRV T.DLY T.RATE T.FRAC T.SCHED T.KEEP B.SHO B.CNT F.HIER D.BUF D.FIFO C.MENG",
  "engine: timing + pixel stream. host: image.", "Nested counters (pixel, line, frame); never stall (monitor loses sync).")
P(134, "Capture", "FOLLOW", "PAR", "IN PP PARB", "SIMPLEX", 10, 1, 1, 0, None, 1000,
  "XCLK out to camera; PCLK in; HREF (line valid), VSYNC (frame); D[7:0] sampled on PCLK rise; RGB565/YUV422 2 bytes/pixel; control via SCCB",
  "none", "byte -> pixel -> line -> frame",
  "XCLK continuous (second timeline) | WEDG VSYNC | x(lines){ WLV HREF | x{ WEDG PCLK rise | SMP D[7:0] -> SHI(8) } } | decimate.", "P.PAR P.SMP P.CLKO T.FOLW T.WEDG T.WLV T.WPAT B.SHI B.CNT F.CS F.HIER D.ARITH D.BUF D.FIFO C.MENG",
  "engine: capture + reduction. host: image.", "Sample gated by a qualifier line (HREF) -> conditional sampling.")
