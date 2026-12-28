from rec import P
# IDs 69-102

P(69, "TX+RX", "ASYNC", "NRZ", "PP IN", "FULL", 1920, 1, 1, 0, None, 1920,
  "31 250 baud 8N1 current loop (opto input); status bytes >= 0x80, data bytes < 0x80; running status; real-time bytes may interleave; SysEx F0..F7", "none", "bit -> byte -> message",
  "UART.", "P.DRV P.SMP T.RATE T.ASYNC T.WEDG T.DLY B.SHO B.SHI B.ORD B.CNT F.STB F.STP D.FIFO C.MENG",
  "engine: UART. host: messages.", "")
P(70, "Master and slave", "ASYNC", "NRZ", "XCVR", "HALF MDROP", 521, 1, 2, 0, None, 210000,
  "frames separated by >= 3.5 char silence, inter-char gap <= 1.5 char (fixed 1.75 ms / 0.75 ms above 19200); addr | func | data | CRC16 (low byte first); 8E1 default",
  "CRC-16/MODBUS", "bit -> char -> frame (gap-delimited) -> request/response",
  "TX: DE | chars | DE off. RX: chars, after each char restart IDLE timer; IDLE >= 3.5 char -> frame end; check CRC; ADR filter.",
  "P.DRV P.DE P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.IDLE B.SHO B.SHI B.ORD B.CNT I.PAR I.CRC F.STB F.STP F.GAP C.ADR C.TURN D.FIFO C.IRQ",
  "engine: UART + gap timer + CRC. host: function codes.", "Frame delimitation by silence -> idle timer restarted by every character.")
P(71, "Master and slave", "ASYNC", "NRZ", "XCVR", "HALF MDROP", 521, 1, 2, 0, None, 50000,
  "7E1; ':' + hex ASCII addr/func/data + LRC + CR LF", "LRC (two's complement of byte sum)", "bit -> char -> frame",
  "UART + ':' start match + CRLF end + LRC (host or engine).", "P.DRV P.DE P.SMP T.RATE T.ASYNC T.WEDG T.DLY B.SHO B.SHI B.ORD B.CNT I.PAR I.SUM F.STB F.STP F.PRE F.TERM C.TURN D.FIFO",
  "engine: UART. host: hex/LRC.", "")
P(72, "Node", "ASYNC", "NRZ", "XCVR", "HALF MDROP MMASTER", 521, 1, 2, 0, 600000, 30000000,
  "preamble 0x55 0xFF | type | dest | src | length (2B) | header CRC-8 | [data | data CRC-16]; token passing with timers (Tno_token 500 ms, Treply 255 ms, Tusage 20 ms, Tslot 10 ms)",
  "header CRC-8 (x^8+x^7+1), data CRC-16", "bit -> byte -> frame -> token ring",
  "UART + preamble match + header CRC + length + data CRC; token timers; DE control.", "P.DRV P.DE P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.TOUT T.IDLE T.LONG B.SHO B.SHI B.ORD B.CNT I.CRC F.STB F.STP F.PRE F.LEN C.ARB C.ADR C.RESP C.TURN D.FIFO",
  "engine: framing, CRCs, token timing. host: APDUs.", "")
P(73, "Control panel or reader", "ASYNC", "NRZ", "XCVR", "HALF MDROP", 6250, 1, 2, 0, None, 12000000,
  "[0xFF] 0x53 SOM | ADDR | LEN (2B LE) | CTRL | [SCB] | CMD/REPLY | DATA | [MAC] | CRC-16 LE or checksum", "CRC-16 poly 0x1021 init 0x1D0F (verified)", "bit -> byte -> packet -> command/reply",
  "UART + SOM match + LEN + CRC; DE turnaround.", "P.DRV P.DE P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.TOUT B.SHO B.SHI B.ORD B.CNT I.CRC I.SUM F.STB F.STP F.PRE F.LEN C.ADR C.TURN D.FIFO",
  "engine: framing + CRC. host: secure channel.", "")
P(74, "TX+RX", "ASYNC", "NRZ RZ", "PP IN", "HALF", 521, 2, 1, 0, None, 50000,
  "UART framing; 0 bit = IR pulse of 3/16 bit-time (or 1.63 us); 1 bit = no pulse", "parity optional", "as UART",
  "TX: per 0 bit DRV pulse 3/16 Tb then idle. RX: pulse present in bit -> 0 (stretch).", "P.DRV P.SMP T.RATE T.ASYNC T.WEDG T.DLY B.SHO B.SHI B.ORD B.CNT B.RZ F.STB F.STP D.FIFO",
  "engine: pulse shaping + UART. host: data.", "")
P(75, "Reader", "OWN ASYNC", "NRZ", "PP OD TA", "HALF INBIT", 5952, 1, 2, 1, 5952, 2400000,
  "CLK 1-5 MHz from reader; ETU = F/D clocks (372 initially); char = start + 8 data + even parity, guard >= 2 ETU; receiver signals parity error by pulling I/O low at 10.5 ETU; ATR within 400-40000 clocks after RST; TS 3B/3F convention; PPS rate change; T=0/T=1",
  "even parity per char with retransmission; T=1 LRC/CRC", "clock -> ETU bit -> char -> TPDU/block -> APDU",
  "CLK continuous (second timeline) | RST sequence | RX ATR chars (TOUT window) | TX: chars; after parity SMP I/O at 10.5 ETU: low = error -> retransmit | RX: on parity error pull I/O low 1-2 ETU (in-character).",
  "P.DRV P.OD P.DIR P.SMP P.CLKO P.INV T.RATE T.ASYNC T.WEDG T.DLY T.TOUT T.LONG T.RSW B.SHO B.SHI B.ORD B.CNT I.PAR I.SUM I.CRC F.STB F.STP F.RST C.INBIT C.BR C.TURN C.SEQ C.CMD D.FIFO C.MENG",
  "engine: clock, ETU timing, error signalling. host: ATR parsing, APDUs.", "Card clock runs continuously while the data engine works -> clock generator as separate timeline/hardware divider. Bit time counted in card clocks.")
P(76, "Receive", "ASYNC", "NRZ", "IN", "SIMPLEX", 600, 1, 2, 0, None, 600000,
  "100 000 baud 8E2 inverted; 25-byte frame 0x0F | 22 bytes = 16 x 11-bit channels | flags | 0x00; frames every 7 or 14 ms (gap-delimited)", "even parity", "bit -> byte -> frame -> channels",
  "INV RX UART | IDLE gap -> frame start | 25 bytes.", "P.SMP P.INV T.RATE T.ASYNC T.WEDG T.DLY T.IDLE B.SHI B.ORD B.CNT I.PAR F.STB F.STP F.PRE F.GAP F.FIX D.FIFO",
  "engine: inverted UART + gap sync. host: 11-bit unpacking.", "")
P(77, "Data recorder", "ASYNC", "NRZ", "TA", "HALF MDROP", 50000, 1, 2, 0, 900000, 900000,
  "1200 baud 7E1, inverted logic, single line; break >= 12 ms spacing, marking 8.33 ms, then ASCII command 'a...!'; sensor responds within 15 ms; CRLF",
  "even parity; optional CRC-16 encoded as 3 ASCII chars", "bit -> char -> command/response -> measurement",
  "DRV break 12 ms (LONG) | mark 8.33 ms | TX command | DIR in | RX response (TOUT 15 ms) | DIR out.", "P.DRV P.DIR P.SMP P.INV T.RATE T.ASYNC T.WEDG T.DLY T.LONG T.TOUT B.SHO B.SHI B.ORD B.CNT I.PAR F.STB F.STP F.BRK F.TERM C.TURN C.CMD D.FIFO",
  "engine: break + half-duplex UART. host: ASCII.", "")
P(78, "Node", "ASYNC", "NRZ", "XCVR", "HALF MMASTER", 6250, 1, 2, 0, None, 150000,
  "9600 8N1; MID | data | checksum (2's complement sum), <= 21 bytes; bus idle >= 10 + 2 x priority bit-times before TX; inter-char <= 2 bit-times; collision detect by echo",
  "two's complement checksum", "bit -> byte -> message",
  "WLV idle for (10+2p) bit-times (IDLE) | TX with read-back of each char (RB) -> collision: stop, back off | RX: IDLE > 2 bit-times = message end.",
  "P.DRV P.DE P.SMP P.SHR T.RATE T.ASYNC T.WEDG T.DLY T.IDLE B.SHO B.SHI B.ORD B.CNT B.RB I.SUM F.STB F.STP F.GAP C.ARB D.FIFO",
  "engine: access timing, collision. host: J1587 parameters.", "")
P(79, "Tester", "ASYNC", "NRZ", "XCVR", "HALF", 5769, 1, 2, 0, None, 12000000,
  "10 400 baud 8N1 single wire; 5-baud init (address at 5 bit/s, ECU sync 0x55 + keywords, inverted echoes) or fast init (25 ms low / 25 ms high + StartCommunication); KWP2000 header/len/checksum; inter-byte timing P1-P4",
  "8-bit sum checksum; inverted-byte echoes", "bit -> byte -> message -> diagnostic session",
  "5-baud: TX 0x33 at 5 baud (RSW, 200 ms bits) | RX 0x55 (learn rate) | KW1 KW2 | TX ~KW2 | RX ~addr. fast: DRV low 25 ms | high 25 ms | TX request. Own TX echoes on RX -> discard/verify.",
  "P.DRV P.SMP P.SHR T.RATE T.RSW T.ASYNC T.WEDG T.DLY T.LONG T.TOUT T.LRN B.SHO B.SHI B.ORD B.CNT B.RB I.SUM I.CPL F.STB F.STP F.BRK F.RST C.BR C.SEQ C.CMD D.FIFO",
  "engine: init waveforms, UART, timing. host: services.", "Rate switch from 5 baud to 10400 inside one session; very long bit (12M ticks).")
P(80, "Node", "ASYNC", "RZ", "XCVR", "HALF MMASTER", 6250, 2, 2, 0, 93750, 312500,
  "9600 bit/s; char = start + 8 data + even parity + stop; logic 0 = 35 us active pulse; 1 = idle; telegram: control | src | dst | len | TPCI/APCI | data | NOT-XOR checksum; ACK/NAK/BUSY 15 bit-times after; CSMA/CA bitwise (0 dominant), wait 50 bit-times idle",
  "even parity per char, NOT-XOR checksum", "bit -> char -> telegram -> ACK",
  "TX: per 0 bit DRV pulse 35 us | per bit RB (collision -> stop) | RX: pulse in bit -> 0 | after telegram, send ACK 15 bit-times later (RESP).",
  "P.DRV P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.IDLE B.SHO B.SHI B.ORD B.CNT B.RZ B.RB I.PAR I.XOR F.STB F.STP F.GAP C.ARB C.ADR C.RESP D.PRL D.FIFO",
  "engine: pulse code, arbitration, ACK. host: application layer.", "Often a TP-UART transceiver removes the bit level; bit-level variant shown.")
P(81, "Master", "ASYNC", "NRZ", "XCVR", "HALF MDROP", 25000, 1, 2, 0, None, 1000000,
  "2400 baud 8E1 via transceiver; single char E5 | short 10 C A CS 16 | long 68 L L 68 C A CI data CS 16", "even parity; CS = byte sum", "bit -> char -> frame -> REQ/RSP",
  "UART + start-byte dispatch (BR on first byte) + L field + sum + 0x16.", "P.DRV P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.TOUT B.SHO B.SHI B.ORD B.CNT I.PAR I.SUM F.STB F.STP F.PRE F.LEN F.TERM C.BR C.ADR D.FIFO",
  "engine: UART (+framing). host: data records.", "")
P(82, "Master", "ASYNC", "NRZ", "XCVR", "HALF MDROP", 50000, 1, 2, 0, None, 30000000,
  "Bell-202 FSK via modem: UART 1200 8O1 + RTS + carrier detect; preamble 0xFF x5-20 | delimiter | address 1/5 B | command | byte count | [status 2B] | data | XOR checksum", "odd parity; XOR checksum", "bit -> char -> frame -> command",
  "DRV RTS | DLY | TX preambles + frame | release RTS | WLV CD | RX.", "P.DRV P.DE P.SMP T.RATE T.ASYNC T.WEDG T.WLV T.DLY T.TOUT T.LONG B.SHO B.SHI B.ORD B.CNT I.PAR I.XOR F.STB F.STP F.PRE F.LEN C.TURN C.ADR D.FIFO",
  "engine: UART + RTS/CD. host: commands.", "")
P(83, "Master", "ASYNC ABS", "NRZ", "XCVR", "HALF", 260, 1, 2, 0, 2600, 480000,
  "COM3 230.4k (COM2 38.4k, COM1 4.8k) 8E1 via transceiver; wake-up request ~80 us; M-sequence: MC | CKT | [PD/OD] -> device reply [PD/OD] | CKS; 6-bit compressed XOR checksum seed 0x52; cyclic exchange at MinCycleTime",
  "even parity; 6-bit checksum (verified)", "bit -> octet -> M-sequence -> cycle",
  "WURQ: DRV pulse 80 us | try COM3/2/1 (RSW) | cyclic: T.SCHED cycle | TX MC CKT | DE off | RX reply within T_A (TOUT) | checksum.",
  "P.DRV P.DE P.SMP T.RATE T.RSW T.ASYNC T.WEDG T.DLY T.SCHED T.TOUT B.SHO B.SHI B.ORD B.CNT I.PAR I.XOR D.LUT F.STB F.STP F.RST C.TURN C.RESP C.SEQ D.FIFO",
  "engine: wake-up, cycle timing, checksum. host: parameters.", "Checksum = XOR + bit compression (custom combine) -> generic XOR-fold helper or host.")
P(84, "Master (and slave)", "ASYNC", "NRZ", "XCVR", "HALF MDROP MMASTER", 40, 1, 2, 0, 440, 1320,
  "1.5 Mbaud 8E1; sync time >= 33 bit idle before request; SD1 10 | SD2 68 LE LEr 68 | SD3 A2 | SD4 DC token | SC E5; FCS = byte sum; ED 16; slave response after tSDR 11-60 bit-times",
  "even parity; byte-sum FCS", "bit -> char -> telegram -> DP state machine",
  "WLV idle 33 bits (IDLE) | TX telegram | DE off | RX response (start within tSDR) ; slave role: auto-respond within 11 bit-times.",
  "P.DRV P.DE P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.IDLE T.TOUT B.SHO B.SHI B.ORD B.CNT I.PAR I.SUM F.STB F.STP F.PRE F.LEN F.TERM C.BR C.ADR C.TURN C.RESP C.ARB D.PRL D.FIFO",
  "engine: telegram framing, timing. host: DP state machine.", "Slave role reply deadline 11 bit-times = 440 ticks -> autonomous response.")
P(85, "Peer", "ASYNC", "NRZ", "PP IN", "FULL", 521, 1, 3, 1, None, 50000,
  "UART; flag 0x7E; escape 0x7D + (byte ^ 0x20) for 0x7E, 0x7D and ACCM bytes; addr FF, ctrl 03, protocol, info, FCS-16/32", "FCS-16 (CRC-16/IBM-SDLC) or FCS-32", "bit -> char -> (un)escaped byte -> frame",
  "RX: UART | 0x7E -> frame boundary | 0x7D -> next ^ 0x20 | CRC over unescaped bytes. TX: escape as needed.", "P.DRV P.SMP T.RATE T.ASYNC T.WEDG T.DLY B.SHO B.SHI B.ORD B.CNT B.ESC I.CRC F.STB F.STP F.PRE F.TERM D.LUT D.FIFO C.MENG",
  "engine: escaping + FCS. host: PPP.", "Byte stuffing needs compare + conditional insert per byte.")
P(86, "Peer", "FOLLOW OWN", "NRZ NRZI", "PP IN", "FULL", 60, 1, 3, 1, None, 1000,
  "clocked (RXC/TXC from modem, or our own); flags 0x7E; zero insertion after five 1s; abort = 7+ ones; FCS-16; LSB first; idle flags/marks",
  "FCS-16 (CRC-16/IBM-SDLC) or CRC-32", "bit -> (destuffed) byte -> frame",
  "RX: x{ WEDG RXC | SMP -> NRZI decode | flag detect on raw stream (01111110) | destuff | SHI | CRC }. TX: SHO | stuff after 5 ones | NRZI | DRV on TXC.",
  "P.DRV P.SMP T.FOLW T.WEDG T.RATE B.SHO B.SHI B.STF B.NRZI B.ORD B.CNT I.CRC F.PRE F.TERM D.BUF D.FIFO C.MENG",
  "engine: stuffing, flags, CRC. host: frames.", "Pattern detection must run on the raw (stuffed) stream while data path sees destuffed bits.")
P(87, "Reader side (receive) or card side (send)", "DUR", "PW", "IN PP", "SIMPLEX", 3000, 2, 1, 0, None, 1500000,
  "two lines D0/D1 idle high; bit 0 = pulse on D0, bit 1 = pulse on D1 (20-100 us); interval 0.2-20 ms; frame ends after ~25 ms silence; 26-bit format with even/odd parity",
  "even + odd parity over halves", "pulse -> bit -> card number",
  "RX: WPAT (D0 low OR D1 low) | which line -> bit (PSEL) | SHI | IDLE > 25 ms -> frame end. TX: pulse the line chosen by the bit.",
  "P.DRV P.SMP T.WPAT T.WEDG T.DLY T.IDLE T.LONG B.PSEL B.SHI B.SHO B.CNT I.PAR F.GAP D.FIFO",
  "engine: pulses, gap. host: format.", "Value carried by which pin pulses (spatial code).")
P(88, "Controller", "DUR", "PW", "PP", "SIMPLEX", 75, 2, 1, 1, None, 18000,
  "800 kbit/s: 0 = 0.40 us high + 0.85 us low, 1 = 0.80 us high + 0.45 us low (+-150 ns); 24 bits GRB (32 for RGBW) MSB first per LED; latch = low >= 280 us",
  "none", "bit -> LED colour -> chain frame",
  "x(bits){ DRV 1 | DLY T0H (24 ticks) | DRV bit (stays 1 for a 1) | DLY T1H-T0H (24) | DRV 0 | DLY rest (27) } | DLY 300 us latch.",
  "P.DRV T.DVAR T.DLY T.LONG T.KEEP B.SHO B.ORD B.CNT F.RST D.FIFO",
  "engine: bits. host: colours.", "Canonical bit->time conversion (3 instructions per bit in PIO). A pause > ~50 us mid-frame latches early -> underrun must not happen (preload frame or stall-safe design).")
P(89, "Controller", "DUR", "PW", "PP", "SIMPLEX", 150, 2, 1, 1, None, 18000,
  "400 kbit/s: 0 = 0.5 us high + 2.0 us low, 1 = 1.2 us high + 1.3 us low; RGB order", "none", "as WS2812",
  "as WS2812 with different constants.", "P.DRV T.DVAR T.DLY T.LONG T.KEEP B.SHO B.ORD B.CNT F.RST D.FIFO", "as WS2812", "")
P(90, "Controller", "OWN", "NRZ", "PP", "SIMPLEX", 4, 2, 1, 0, None, 1000,
  "clock + data; start frame 32 x 0; per LED 111 + 5-bit brightness + B G R; end frame >= n/2 clock edges (SK9822: extra 32-bit zero frame)", "none", "bit -> LED frame -> chain",
  "SPI-like shift out of words with constant headers.", "P.DRV P.CLKO T.DLY T.RATE B.SHO B.ORD B.CNT F.PRE F.TERM D.FIFO",
  "engine: shift. host: frames.", "")
P(91, "Controller", "OWN", "PAR", "PP PARB", "SIMPLEX", 8, 2, 1, 0, None, 600000,
  "per row pair: shift W pixels x 6 colour bits (R1G1B1R2G2B2) on CLK, OE high, set row address (A-E), LAT pulse, OE low for 2^k units (bit-plane k); scan all rows per plane",
  "none", "pixel -> row -> bit-plane -> frame",
  "x(W){ DRV RGB6=SHO(6), CLK low | CLK high } | OE high | DRV address | LAT pulse | OE low DLY plane_time (DVAR) ; repeat rows, planes (T.KEEP refresh).",
  "P.PAR P.DRV P.CLKO T.DLY T.DVAR T.RATE T.KEEP B.SHO B.CNT F.CS D.BUF D.FIFO C.MENG",
  "engine: scan. host: image.", "OE on-time overlaps shifting of the next row -> two timelines (or hardware PWM on OE). Frame buffer on chip.")
P(92, "Controller", "DUR", "PW", "OD", "HALF", 4200, 2, 2, 1, None, 1080000,
  "host start: low >= 18 ms (DHT11) / >= 1 ms (DHT22), release; sensor: low 80 us, high 80 us; 40 bits: 50 us low + high 26-28 us (0) or 70 us (1); checksum byte",
  "8-bit sum checksum", "bit -> byte -> reading",
  "OD low LONG | release | WLV low | WLV high | WLV low | x(40){ WEDG rise | DLY 40 us | SMP -> SHI (high still = 1) | WEDG fall }.",
  "P.OD P.SMP T.LONG T.DLY T.WLV T.WEDG T.TOUT B.SHI B.ORD B.CNT I.SUM F.RST D.FIFO",
  "engine: decode. host: values.", "Two-width code decoded as 'edge-synchronised delayed sample' (no measurement needed).")
P(93, "Controller", "OWN", "NRZ", "PP IN", "SIMPLEX", 60, 2, 1, 0, None, 3600,
  "DOUT low = ready; 24 PD_SCK pulses MSB first two's complement; 1-3 extra pulses select next gain/channel; PD_SCK high > 60 us = power down", "none", "bit -> 24-bit sample",
  "WLV DOUT low | x(24){ CLK high | DLY | SMP -> SHI | CLK low } | x(k){ CLK pulse }.", "P.DRV P.SMP P.CLKO T.DLY T.WLV T.KEEP B.SHI B.ORD B.CNT C.HS D.FIFO",
  "engine: read. host: scaling.", "Clock-high must stay < 50 us -> a stall must happen with clock low (stall-state).")
P(94, "Controller", "OWN", "NRZ", "OD PP TA", "HALF", 120, 4, 1, 0, None, 1000,
  "TM1637: I2C-like START/STOP, LSB first, ACK on 9th clock, no address; TM1638: STB-framed 3-wire, LSB first, data on rising, key read with DIO direction change", "none", "bit -> byte -> command",
  "as I2C controller with LSB first; TM1638 as SPI with STB.", "P.OD P.DRV P.DIR P.SMP P.CLKO T.DLY T.RATE B.SHO B.SHI B.ORD B.CNT F.COND F.CS C.BR C.CMD D.FIFO",
  "engine: bits. host: segments.", "")
P(95, "Controller", "OWN", "NRZ", "PP IN", "SIMPLEX", 4, 2, 1, 0, None, 1000,
  "595: SER, SRCLK rise shifts, RCLK rise latches; 165: SH/LD low loads, CLK rise shifts, QH out; chained", "none", "bit -> chain word -> latch",
  "595: x(n){ DRV SER=SHO, SRCLK low | high } | RCLK pulse. 165: SH/LD pulse | x(n){ SMP QH -> SHI | CLK pulse }.", "P.DRV P.SMP P.CLKO T.DLY T.RATE B.SHO B.SHI B.ORD B.CNT F.CS D.FIFO",
  "engine: shift + latch. host: bits.", "")
P(96, "Controller", "DUR", "PW", "PP IN", "SIMPLEX", 60, 2, 1, 0, None, 2280000,
  "TRIG >= 10 us; ECHO high for round-trip time; no echo -> ~38 ms", "none", "pulse -> distance",
  "DRV TRIG 10 us | WEDG ECHO rise (TOUT) | TS | WEDG fall (TOUT 38 ms) | TS | MEAS.", "P.DRV P.SMP T.DLY T.WEDG T.TS T.MEAS T.TOUT T.LONG D.ARITH D.FIFO",
  "engine: measure. host: cm.", "")
P(97, "Receive", "DUR", "EVENT", "IN", "SIMPLEX", 12, 1, 2, 1, None, 60000000,
  "A/B quadrature (Gray), optional Z index; 4x decoding", "illegal transitions (both change) = error", "edge -> count",
  "WPAT any change on A/B | FILT | LUT(prev,curr) -> +1/-1/0/err | count | Z: TS/latch.", "P.SMP T.WPAT T.FILT T.TS B.CNT D.LUT D.ARITH C.IRQ D.FIFO",
  "engine: counter. host: position.", "Edges up to ~5 MHz -> 12 ticks per edge: decode table + counter in 1-2 instructions or hardware.")
P(98, "Controller", "DUR", "PW", "PP", "SIMPLEX", 60, 2, 1, 0, None, 60000000,
  "STEP pulses (min 1-2 us high/low), DIR setup 200-650 ns; interval per step from motion profile", "none", "pulse -> move",
  "x{ PULL interval | DRV STEP 1 | DLY 2 us | DRV 0 | DLY interval (DVAR) }.", "P.DRV T.DLY T.DVAR T.LONG B.CNT D.FIFO",
  "engine: pulse train. host: profile.", "Duration operand from FIFO.")
P(99, "Controller", "ABS", "PW", "PP", "SIMPLEX", 60, 2, 0, 0, None, 1200000,
  "20 ms frame, 1.0-2.0 ms pulse", "none", "frame", "T.SCHED frame | DRV 1 | DLY width (DVAR) | DRV 0.",
  "P.DRV T.DLY T.DVAR T.SCHED T.LONG D.FIFO", "engine: pulses. host: positions.", "")
P(100, "Receive or send", "DUR", "PD", "IN PP", "SIMPLEX", 60, 1, 2, 1, None, 1350000,
  "pulse train: N channels as intervals between separator pulses; sync gap > 2.5-3 ms; frame ~22.5 ms", "none", "interval -> channel -> frame",
  "RX: WEDG | TS | MEAS interval | CLS (sync if > 3 ms) | push. TX: DVAR intervals.", "P.SMP P.DRV T.WEDG T.TS T.MEAS T.CLS T.DVAR T.LONG B.CNT F.GAP D.FIFO",
  "engine: intervals. host: channels.", "")
P(101, "Controller (+ bidirectional telemetry)", "DUR", "PW BLK", "PP TA", "SIMPLEX HALF", 100, 2, 1, 1, 1800, 6000,
  "DShot600: bit 1.667 us; 1 = 1.25 us high, 0 = 0.625 us high; 16-bit frame: 11-bit value | telemetry | CRC4; bidirectional: inverted, ESC replies ~30 us later with GCR eRPM at 5/4 rate",
  "4-bit XOR-fold CRC (inverted in bidirectional mode)", "bit -> 16-bit frame",
  "x(16){ DRV 1 | DLY (bit ? 75 : 37) | DRV 0 | DLY rest }. bidi: INV, DIR in, RX GCR frame (DPLL/ASYNC), decode table.", "P.DRV P.DIR P.SMP P.INV T.DVAR T.DLY T.ASYNC T.TOUT B.SHO B.SHI B.ORD B.CNT B.BLK I.XOR D.LUT C.TURN D.FIFO",
  "engine: frames (+telemetry RX). host: throttle.", "")
P(102, "Command station", "DUR", "PW", "CMP", "SIMPLEX", 3480, 2, 1, 1, None, 6000,
  "bipolar: 1 = two halves of 58 us, 0 = halves >= 100 us; preamble >= 14 ones | 0 | address | 0 | instruction | 0 | error byte (XOR) | 1", "XOR error byte", "half-bit -> bit -> packet",
  "x(bits){ CMP polarity A | DLY (bit ? 58 : 100 us) | CMP polarity B | DLY same }.", "P.CMP P.DRV T.DVAR T.DLY T.KEEP B.SHO B.ORD B.CNT F.PRE I.XOR D.FIFO",
  "engine: waveform (+idle packets when FIFO empty). host: packets.", "Track must always be powered with a valid waveform -> generate idle packets on underrun.")
