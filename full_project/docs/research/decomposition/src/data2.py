from rec import P
# IDs 35-68

P(35, "Controller and target", "OWN FOLLOW", "NRZ", "OD", "HALF MDROP", 60, 4, 1, 0, 30, 2100000,
  "I2C framing at 1 MHz", "none", "as I2C",
  "as I2C controller with tLOW 30 ticks, tHIGH 16 ticks (+ rise time margin).",
  "P.OD P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT T.FOLW T.WEDG T.WPAT B.SHO B.SHI B.ORD B.CNT B.RB F.COND C.BR C.ADR C.HS C.CMD D.FIFO C.IRQ",
  "as I2C", "Rise-time limited: 'release then WLV high' keeps timing correct regardless of pull-up.")

P(36, "Controller", "OWN", "NRZ", "OD PP", "HALF MDROP", 18, 4, 1, 0, 9, 2100000,
  "enter: Fm START + master code 00001xxx + NACK + Sr; then Hs transfers until STOP; SCL push-pull (current-source pull-up) in Hs",
  "none", "Fm header -> Hs message",
  "Fm phase (150 ticks/bit) | switch rate (T.RSW) and SCL mode (P.MODE) | Hs bits: 10 ticks low, 7 high | STOP -> back to Fm.",
  "P.OD P.DRV P.MODE P.SMP P.CLKO T.DLY T.RATE T.RSW T.WLV B.SHO B.SHI B.ORD B.CNT F.COND C.BR C.CMD D.FIFO",
  "engine: both phases. host: data.", "Mid-message rate and pin-mode switch. 18 ticks/bit with 4 events -> ~4 ticks per event (tight).")

P(37, "Controller", "OWN", "NRZ", "OD PP TA", "HALF MDROP MMASTER INBIT", 15, 2, 2, 1, 2, 2100000,
  "S | 7E/W (open-drain, arbitration) | ACK | Sr | addr R/W | ACK | data bytes with T-bit (write: odd parity; read: end-of-data, controller may abort) | P; CCCs (ENTDAA dynamic addressing with 48-bit PID+BCR+DCR arbitration), IBI (target pulls SDA low while idle)",
  "T-bit odd parity on write data; ENTDAA address parity",
  "bit -> byte+T -> message -> CCC / private transfer -> bus initialisation (DAA)",
  "OD phase: OD SDA | SCL low >= 12 ticks | SCL high 2 ticks (<= 41 ns) | SMP (RB arbitration). PP phase: DRV SDA=SHO with SCL (9 low / 6 high ticks) | T-bit: read: target drives T, controller SMP and may drive Sr inside the T-bit.",
  "P.OD P.DRV P.DIR P.MODE P.SMP P.CLKO T.DLY T.RATE T.RSW T.WLV B.SHO B.SHI B.ORD B.CNT B.RB I.PAR F.COND C.BR C.ARB C.INBIT C.CMD C.SEQ C.IRQ D.FIFO",
  "engine: OD/PP switching, T-bit, arbitration, IBI detection. host: CCCs, DAA bookkeeping.",
  "Pin mode changes inside a byte; 2-tick highs need exact tick placement. Only pure-I3C buses at reduced rate.")

P(38, "Controller (read EDID) or target (emulate monitor)", "OWN FOLLOW", "NRZ", "OD", "HALF", 600, 4, 1, 0, 72, 2100000,
  "I2C 100 kHz at 5 V; EDID EEPROM 0x50 (128-byte blocks), segment pointer 0x30; HPD pin", "block checksum (sum = 0 mod 256, host)", "I2C -> EDID blocks",
  "controller: I2C read. target: I2C target answering from a 256-byte table + HPD DRV.",
  "P.OD P.SMP P.CLKO P.DRV T.DLY T.RATE T.WLV T.FOLW T.WEDG T.WPAT B.SHO B.SHI B.ORD B.CNT F.COND C.ADR C.BR C.RESP D.PRL D.BUF D.FIFO",
  "engine: I2C (+ table for target). host: EDID content.", "Target role reads a table by address -> small on-chip buffer avoids host round trips.")

P(39, "Controller", "OWN", "NRZ", "OD", "HALF", 150, 4, 1, 0, None, 1000,
  "I2C-like; 9th bit don't-care; read = 2-phase write then 2-phase read with STOP between (no Sr)", "none", "bit -> byte -> register access",
  "I2C controller program without ACK branching.", "P.OD P.SMP P.CLKO T.DLY T.RATE T.WLV B.SHO B.SHI B.ORD B.CNT F.COND C.CMD D.FIFO",
  "engine: bits. host: registers.", "")

P(40, "MAC side", "FOLLOW", "PAR", "IN PP TA PARB", "FULL", 24, 1, 2, 0, None, 1000,
  "TX_CLK/RX_CLK 2.5 MHz from PHY; TXD[3:0]+TX_EN, RXD[3:0]+RX_DV(+RX_ER,CRS,COL); nibbles low first; preamble 5x15 + SFD D; FCS; plus MDIO management",
  "CRC-32", "nibble -> byte -> frame; MDIO separately",
  "TX: x(nibbles){ WEDG TX_CLK rise | DRV TXD=SHO(4) with TX_EN } . RX: WLV RX_DV | x{ WEDG RX_CLK rise | SMP RXD(4) -> SHI } | RX_DV low -> end | CRC.",
  "P.PAR P.DRV P.SMP P.DIR T.FOLW T.WEDG B.SHO B.SHI B.CNT F.PRE F.CS I.CRC D.BUF D.FIFO C.MENG",
  "engine: TX path, RX path, MDIO (3 timelines). host: frame contents.", "4-bit shift width; three independent timelines (TX clock, RX clock, MDIO).")

P(41, "MAC side", "OWN", "PAR", "IN PP TA PARB", "FULL", 10, 1, 2, 0, None, 1000,
  "REF_CLK 50 MHz shared; 10 Mbit/s: each dibit held for 10 REF_CLK cycles; TXD[1:0]+TX_EN, RXD[1:0]+CRS_DV; plus MDIO",
  "CRC-32", "dibit -> byte -> frame",
  "TX: x{ DRV TXD=SHO(2) | DLY 10 }. RX: WLV CRS_DV | x{ DLY 10 | SMP RXD(2) -> SHI } | CRS_DV toggling at end.",
  "P.PAR P.DRV P.SMP P.DIR T.DLY T.RATE B.SHO B.SHI B.CNT F.PRE F.CS I.CRC D.BUF D.FIFO C.MENG",
  "engine: dibit path. host: frames.", "System constraint: engine clock must be REF_CLK (50 MHz).")

P(42, "Controller", "OWN", "NRZ", "PP IN", "SIMPLEX", 4, 2, 1, 0, None, 6000000,
  "PROG_B low pulse; wait INIT_B high; stream bitstream MSB first per byte on DIN sampled at CCLK rise; clock until DONE high",
  "CRC inside bitstream (checked by FPGA; INIT_B low = error)", "bit -> byte -> bitstream",
  "DRV PROG_B low | DLY | high | WLV INIT_B high (TOUT) | x(bits){ DRV DIN=SHO, CCLK low | DLY | CCLK high } | WLV DONE high (+extra clocks).",
  "P.DRV P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT T.LONG B.SHO B.ORD B.CNT F.RST C.HS C.SEQ D.FIFO",
  "engine: shift stream. host: bitstream source.", "Throughput-bound: MBytes through the host link; underrun just pauses CCLK (safe).")
P(43, "Controller", "OWN", "NRZ", "PP IN", "SIMPLEX", 4, 2, 1, 0, None, 6000000,
  "nCONFIG pulse; nSTATUS high; DATA0 at DCLK rise, LSB first per byte; CONF_DONE then extra DCLKs", "nSTATUS low = error", "bit -> byte -> bitstream",
  "as slave serial, LSB first.", "P.DRV P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT T.LONG B.SHO B.ORD B.CNT F.RST C.HS C.SEQ D.FIFO",
  "as slave serial", "Only the bit order differs from Xilinx -> configurable order.")
P(44, "Controller", "OWN", "NRZ", "PP IN", "SIMPLEX HALF", 4, 2, 1, 0, None, 72000,
  "iCE40: CRESET_B low >= 200 ns with SS low, release, wait >= 1200 us, SPI mode 3 bitstream, >= 49-100 dummy clocks, CDONE high. ECP5: SPI command opcodes", "none (device checks)", "bit -> byte -> command/bitstream",
  "DRV CRESET low | DLY | release | DLY 1.2 ms (LONG) | SPI stream | dummy clocks | WLV CDONE.",
  "P.DRV P.SMP P.CLKO T.DLY T.RATE T.WLV T.TOUT T.LONG B.SHO B.SHI B.ORD B.CNT F.CS F.RST C.HS C.SEQ D.FIFO",
  "engine: SPI. host: sequence.", "")

P(45, "Controller", "OWN", "NRZ", "PP IN", "HALF", 4, 2, 1, 0, 2, 24000000,
  "CS-framed commands: opcode | 3/4-byte address | dummy | data; status polling WIP", "none (SFDP tables)", "bit -> byte -> command phase -> operation (read/program/erase)",
  "SPI controller program; program/erase = WREN, command, then poll RDSR until WIP = 0 (ms to s).",
  "P.DRV P.SMP P.CLKO T.DLY T.RATE T.LONG B.SHO B.SHI B.ORD B.CNT F.CS C.HS C.SEQ C.CMD D.FIFO",
  "engine: SPI. host: commands, polling policy.", "Polling a status bit could be an engine loop (C.HS) to avoid host round trips.")
P(46, "Controller", "OWN", "NRZ PAR", "PP TA PARB", "HALF", 4, 2, 1, 0, 2, 24000000,
  "opcode on 1 lane, address/mode/dummy on 4 lanes (0xEB), data on 4 lanes; IO2/IO3 are WP#/HOLD# when QE=0", "none", "nibble -> byte -> command phases",
  "x{ DRV IO[3:0]=SHO(4), SCK low | SCK high } | DIR in after dummy | x{ SCK | SMP IO[3:0] -> SHI(4) }.",
  "P.PAR P.DRV P.DIR P.SMP P.CLKO T.DLY T.RATE B.SHO B.SHI B.ORD B.CNT F.CS C.TURN C.SEQ C.CMD D.FIFO",
  "engine: lane width per phase, turnaround. host: commands.", "Shift width changes per phase (1 -> 4 lanes) and direction flips mid-command.")
P(47, "Controller", "OWN", "NRZ", "PP IN", "HALF", 4, 2, 2, 1, None, 60000000,
  ">= 74 clocks CS high at <= 400 kHz; 6-byte commands with CRC7; R1 responses within 0-8 bytes; data token 0xFE + 512 B + CRC16; write data response xxx0sss1 then busy (MISO low)",
  "CRC7 commands (0x09), CRC16 data (0x1021), tokens", "bit -> byte -> command/response/data block -> init state machine",
  "init clocks | CMD0 | CMD8 | loop{CMD55, ACMD41} | CMD58 | rate switch | CMD17: poll for 0xFE (TOUT) | x(512) bytes | CRC16 ; CMD24: token, data, CRC, data response, WLV MISO high (busy).",
  "P.DRV P.SMP P.CLKO T.DLY T.RATE T.RSW T.TOUT T.LONG T.WLV B.SHO B.SHI B.ORD B.CNT I.CRC F.CS F.PRE F.RST C.BR C.HS C.SEQ C.CMD D.FIFO",
  "engine: SPI + CRC + token wait + busy wait. host: init flow, block data.", "Wait-for-byte-value (token) while clocking = clock-until-pattern.")
P(48, "Host", "OWN", "NRZ PAR", "PP TA PARB", "HALF", 4, 2, 2, 1, None, 60000000,
  "CMD line: 48-bit commands (start 0, dir, index, arg, CRC7, end 1), responses 48/136 bits after NCR; DAT0-3: start 0, data, per-line CRC16, end 1; write CRC status token on DAT0, busy on DAT0",
  "CRC7 on CMD, CRC16 per DAT line (4 independent CRCs in 4-bit mode)", "bit -> command/response | data block -> init/transfer state machine",
  "CMD: x(48){ DRV CMD=SHO, CLK } | DIR in | clock until start bit (TOUT) | x(n){ SMP CMD } ; DAT: clock until start bit on DAT0 | x{ SMP DAT[3:0] -> SHI(4), 4x CRC16 } | end bit.",
  "P.DRV P.PAR P.DIR P.SMP P.CLKO T.DLY T.RATE T.RSW T.TOUT T.LONG T.WLV B.SHO B.SHI B.ORD B.CNT I.CRC F.STB F.STP F.PRE C.BR C.HS C.TURN C.SEQ C.CMD D.FIFO D.BUF C.MENG",
  "engine: CMD and DAT framing, CRCs. host: card state machine.", "Per-lane CRC (4 parallel CRC16s); CMD and DAT are separate streams sharing CLK.")
P(49, "Host", "OWN", "NRZ", "OD PP TA", "HALF", 4, 2, 2, 1, None, 60000000,
  "CMD open-drain during identification then push-pull; CMD1 op-cond loop; CMD8 EXT_CSD 512 B; 1-bit data", "CRC7, CRC16", "as SD",
  "as SD 1-bit with P.MODE switch on CMD after identification.",
  "P.DRV P.OD P.MODE P.DIR P.SMP P.CLKO T.DLY T.RATE T.RSW T.TOUT T.LONG B.SHO B.SHI B.ORD B.CNT I.CRC F.STB F.STP C.BR C.HS C.TURN C.SEQ C.CMD D.FIFO",
  "as SD", "")
P(50, "Controller", "OWN", "NRZ MULTI", "PP TA", "HALF", 12, 2, 1, 0, 6, 6000,
  "escape = count TMSC toggles while TCKC high (>=8 reset, 6-7 select, 4-5 deselect); activation codes; OScan1: 3 TCKC per TCK: nTDI (host), TMS (host), TDO (target)",
  "none", "TCKC slot -> TCK bit -> JTAG scans",
  "escape: TCKC high | x(k){ toggle TMSC } | TCKC low. OScan1: x(bits){ DRV ~TDI, clock | DRV TMS, clock | DIR in, clock, SMP TDO, DIR out }.",
  "P.DRV P.DIR P.SMP P.CLKO P.INV T.DLY T.RATE B.SHO B.SHI B.CNT B.MSYM F.COND F.RST F.PRE C.TURN C.SEQ C.CMD D.FIFO",
  "engine: escapes, OScan1 slots. host: TAP.7 commands.", "Direction flips every third clock -> direction must ride along with data/clock (side-set of pindir).")
P(51, "Capture", "ASYNC RECOV", "NRZ MAN", "IN", "SIMPLEX", 30, 1, 2, 0, None, 1000,
  "TPIU/ITM output: UART 8N1 at TRACECLK/(ACPR+1), or Manchester; ITM packets (sync, stimulus headers, timestamps)", "none", "bit -> byte -> ITM packet",
  "UART RX or Manchester RX (DPLL).", "P.SMP T.RATE T.ASYNC T.DPLL T.WEDG B.MAN B.SHI B.ORD B.CNT F.STB F.STP D.FIFO",
  "engine: bytes. host: ITM decode.", "Up to ~2 Mbit/s continuous -> host link throughput.")
P(52, "Controller", "OWN", "NRZ", "PP TA", "HALF", 30, 2, 1, 0, 2, 900,
  "SBWTCK + SBWTDIO; 3 slots per JTAG clock: TMS, TDI, TDO (target drives in TDO slot); SBWTCK low must stay <= 15 us or SBW exits; entry sequence",
  "none", "slot -> JTAG bit -> JTAG/JSTATE commands",
  "x{ DRV TMS, clock | DRV TDI, clock | DIR in, clock low: SMP TDO, DIR out } ; never stall with SBWTCK low.",
  "P.DRV P.DIR P.SMP P.CLKO T.DLY T.RATE T.KEEP B.SHO B.SHI B.CNT F.RST C.TURN C.SEQ C.CMD D.FIFO",
  "engine: slots, keep-alive. host: MSP430 JTAG function sequences.", "Bounded stall: a FIFO underrun must stall with SBWTCK HIGH (safe state) -> stall-state control matters.")
P(53, "Controller", "OWN", "NRZ", "PP IN", "HALF", 60, 2, 1, 1, None, 600000,
  "RESET held low; SPI mode 0 <= f_cpu/4; 4-byte instructions; programming enable echo 0x53 in byte 3; poll RDY", "none (echo check)", "bit -> byte -> 4-byte instruction -> memory programming",
  "DRV RESET low | DLY | SPI 4 bytes | check echo (C.BR) | ... | poll F0 until ready.", "P.DRV P.SMP P.CLKO T.DLY T.RATE T.LONG B.SHO B.SHI B.ORD B.CNT F.RST C.BR C.HS C.SEQ C.CMD D.FIFO",
  "engine: SPI. host: sequence.", "")
P(54, "Programmer", "ASYNC", "NRZ", "TA", "HALF", 267, 1, 2, 0, 128, 120000,
  "single pin half-duplex UART 8E2; SYNC 0x55 before each instruction (auto-baud); BREAK = 12+ low bits resets; guard time between directions; ACK 0x40; keys",
  "even parity", "bit -> char -> instruction (LDS/STS/LD/ST/LDCS/STCS/REPEAT/KEY) -> NVM programming",
  "DRV low (enable pulse) | TX 0x55 + instruction bytes (8E2) | DIR in | RX response (guard time) | DIR out.",
  "P.DRV P.DIR P.SMP T.RATE T.FRAC T.ASYNC T.WEDG T.LRN T.DLY T.TOUT B.SHO B.SHI B.ORD B.CNT I.PAR F.STB F.STP F.BRK F.PRE C.TURN C.BR C.SEQ C.CMD D.FIFO",
  "engine: half-duplex UART. host: instruction sequences.", "")
P(55, "Programmer", "OWN", "NRZ", "PP TA", "HALF", 60, 2, 2, 0, 60, 6000,
  "PDI_CLK (on RESET) driven by us; PDI_DATA bidirectional; synchronous 8E2 frames (start, 8 data, even parity, 2 stop) clocked; guard time; keep clock running", "even parity", "bit -> frame -> instruction -> NVM",
  "x(frames){ x(12){ DRV DATA, CLK } } | DIR in | clock until start bit | x(11){ CLK, SMP } | DIR out.",
  "P.DRV P.DIR P.SMP P.CLKO T.DLY T.RATE T.KEEP T.TOUT B.SHO B.SHI B.ORD B.CNT I.PAR F.STB F.STP F.PRE C.TURN C.SEQ C.CMD D.FIFO",
  "engine: framed sync serial. host: NVM ops.", "Start/stop bits on a clocked line (async framing reused synchronously).")
P(56, "Debugger", "ASYNC", "NRZ", "OD", "HALF", 960, 1, 1, 0, None, 120000,
  "RESET pin as single open-drain wire; baud = f_cpu/128; BREAK -> target replies 0x55 (learn baud); commands by instruction injection", "none", "bit -> byte -> debug command",
  "OD BREAK | RX 0x55: MEAS bit length (T.LRN) | TX/RX bytes 8N1 half-duplex.", "P.OD P.SMP T.RATE T.FRAC T.ASYNC T.LRN T.MEAS T.WEDG B.SHO B.SHI B.ORD B.CNT F.BRK F.STB F.STP C.TURN C.CMD C.SEQ D.FIFO",
  "engine: auto-baud UART. host: commands.", "Rate is learned at run time -> divider must be writable from a measurement.")
P(57, "Programmer", "OWN", "NRZ", "PP TA", "HALF", 60, 2, 1, 0, None, 600000,
  "MCLR to Vpp or LVP key 'MCHP' (32 bits); 6-bit (old) or 8-bit (new) commands; 14/16/24-bit payloads framed by start/stop bits; ms programming delays", "none", "bit -> command+payload -> program memory",
  "DRV MCLR | key | x{ cmd bits, CLK } | payload (DIR in for reads) | DLY programming time.", "P.DRV P.DIR P.SMP P.CLKO T.DLY T.RATE T.LONG B.SHO B.SHI B.ORD B.CNT F.RST F.PRE C.TURN C.SEQ C.CMD D.FIFO",
  "engine: framed clocked serial. host: device tables.", "Device-family variation is in data (widths, order), not structure.")
P(58, "Capture", "OWN", "PAR EVENT", "IN", "SIMPLEX", 1, 1, 1, 0, None, 60000000,
  "sample up to 8 inputs every N ticks or on change (store value + time); trigger on value/mask, edge, or sequence; pre-trigger ring buffer",
  "none", "sample -> capture record",
  "x{ SMP 8 pins -> SHI(8) every tick } or { WPAT any change | TS | push (value, dt) } ; trigger WPAT value/mask.", "P.PAR P.SMP T.RATE T.WPAT T.WEDG T.TS B.SHI B.CNT D.BUF D.FIFO D.ARITH C.IRQ C.MENG",
  "engine: sampling, trigger, compression. host: display.", "1 sample per tick -> storage path must accept 8 bits/tick (hardware), program only configures.")
P(59, "Generate", "OWN", "PAR", "PP", "SIMPLEX", 1, 1, 1, 0, None, 60000000,
  "play (value, duration) pairs or raw words on up to 8 outputs; loop; trigger in", "none", "word -> pattern",
  "x{ PULL (value,dur) | DRV pins=value | DLY dur } ; WLV trigger.", "P.PAR P.DRV T.DLY T.DVAR T.WLV B.SHO B.CNT D.BUF D.FIFO C.MENG",
  "engine: playback. host: patterns.", "Delay from data (duration operand from FIFO/register).")
P(60, "Generate + measure", "OWN ABS", "PW EVENT", "PP IN CMP", "SIMPLEX", 2, 1, 1, 0, None, 60000000,
  "PWM outputs with duty/period registers, optional complementary with dead time; frequency/period/duty counter on input", "none", "period -> measurement",
  "PWM: DRV 1 | DLY duty | DRV 0 | DLY period-duty. counter: WEDG | TS ... reciprocal.", "P.DRV P.CMP P.SMP T.DLY T.DVAR T.RATE T.WEDG T.TS T.MEAS B.CNT D.ARITH D.FIFO",
  "engine: waveform/capture. host: values.", "At ~30 MHz output, highs/lows are 1 tick: only a hardware PWM or 1-tick instructions.")
P(61, "Controller", "OWN", "PW", "PP IN", "SIMPLEX", 2400, 2, 1, 0, None, 6000000,
  "25 kHz PWM out; open-collector tach in, 2 pulses/rev", "none", "period -> RPM",
  "PWM loop | tach: FILT | WEDG | TS | MEAS period.", "P.DRV P.SMP T.DLY T.DVAR T.WEDG T.TS T.MEAS T.FILT B.CNT D.ARITH D.FIFO C.MENG",
  "engine: both. host: control loop.", "PWM output and tach measurement are two timelines.")
P(62, "Controller (and device emulation)", "DUR", "PW", "OD", "HALF MDROP INBIT", 4200, 3, 1, 1, 540, 28800,
  "reset: low 480 us, release, presence sample at +70 us; write-1: low 6 us; write-0: low 60 us; read: low 6 us, release, sample at +9 us; slot ~70 us; LSB first; ROM commands; search ROM (bit, complement, choose)",
  "CRC-8 Maxim (0x31 reflected)", "slot -> byte -> ROM/function command -> device transaction",
  "write bit: OD low | DLY (bit ? 6 : 60) us (DVAR) | release | DLY rest. read bit: OD low 6 | release | DLY 9 | SMP -> SHI | DLY 55. search bit: read | read | BR(00 conflict / 01 / 10 / 11 none) | write chosen.",
  "P.OD P.SMP T.DLY T.DVAR T.WLV T.LONG B.SHO B.SHI B.ORD B.CNT I.CRC F.RST C.INBIT C.BR C.ADR C.SEQ C.CMD D.FIFO",
  "engine: slots, reset/presence, search step. host: ROM ids.", "Device emulation must pull the line inside the controller's slot (in-bit). Search ROM = 2 reads + decision + write per bit.")
P(63, "Controller", "DUR", "PW", "OD", "HALF MDROP INBIT", 600, 3, 1, 1, 60, 4200,
  "overdrive: reset 70 us, presence 8.5 us, write-1 1 us, write-0 7.5 us, read sample at ~2 us", "CRC-8 Maxim", "as 1-Wire",
  "as 1-Wire with ~8x shorter constants.", "P.OD P.SMP T.DLY T.DVAR T.WLV B.SHO B.SHI B.ORD B.CNT I.CRC F.RST C.INBIT C.BR C.ADR C.SEQ C.CMD D.FIFO",
  "as 1-Wire", "Same program, constants change -> timing constants should be data (registers), not hard-coded in instructions.")
P(64, "TX+RX", "ASYNC", "NRZ", "XCVR", "FULL", 521, 1, 1, 0, None, 50000,
  "UART via level shifter; optional RTS/CTS", "parity optional", "as UART",
  "UART + optional CTS gating of TX (WLV CTS before each char).", "P.DRV P.SMP T.RATE T.WEDG T.WLV T.DLY T.ASYNC B.SHO B.SHI B.ORD B.CNT I.PAR F.STB F.STP F.BRK C.HS D.FIFO C.MENG",
  "as UART", "")
P(65, "TX+RX", "ASYNC", "NRZ", "XCVR", "FULL", 60, 1, 1, 0, None, 50000,
  "UART via differential driver/receiver", "parity optional", "as UART", "UART.",
  "P.DRV P.SMP T.RATE T.WEDG T.DLY T.ASYNC B.SHO B.SHI B.ORD B.CNT I.PAR F.STB F.STP F.BRK D.FIFO C.MENG", "as UART", "")
P(66, "Node", "ASYNC", "NRZ", "XCVR", "HALF MDROP", 60, 1, 1, 0, None, 50000,
  "UART on a shared differential pair; DE asserted >= 1 bit before start, released after the last stop bit has fully left", "parity optional", "as UART",
  "DRV DE | DLY Tb | UART TX | DLY until last stop bit complete | release DE | RX.", "P.DRV P.DE P.SMP T.RATE T.WEDG T.DLY T.ASYNC B.SHO B.SHI B.ORD B.CNT I.PAR F.STB F.STP C.TURN D.FIFO",
  "engine: UART + DE timing. host: data.", "DE release must be timed from the END of the last stop bit, not from FIFO empty.")
P(67, "Master and slave", "ASYNC", "NRZ", "XCVR", "HALF MDROP", 3125, 1, 2, 0, 3125, 60000,
  "header: break >= 13 dominant bits + delimiter, sync 0x55, protected ID (6-bit ID + 2 parity bits); response 1-8 data + checksum (classic or enhanced); slave syncs on 0x55",
  "PID parity P0/P1; inverted carry-wrap sum checksum", "bit -> byte -> frame -> schedule table",
  "master: T.SCHED frame slot | BRK | 0x55 | PID | [response]. slave: detect BRK (>= 11 dominant) | MEAS 0x55 -> learn rate | RX PID | ADR -> respond or listen | bit monitoring (RB of own TX).",
  "P.DRV P.SMP P.SHR T.RATE T.ASYNC T.WEDG T.DLY T.MEAS T.LRN T.SCHED T.TOUT B.SHO B.SHI B.ORD B.CNT B.RB I.PAR I.SUM F.STB F.STP F.BRK F.PRE C.ADR C.BR C.RESP D.PRL D.FIFO",
  "engine: break, sync, PID, checksum, response. host: schedule/LDF.", "Single-wire echo: our TX appears on RX -> bit monitoring by read-back.")
P(68, "Controller (and RDM responder)", "ASYNC", "NRZ", "XCVR", "SIMPLEX HALF MDROP", 240, 1, 1, 0, 10560, 12000,
  "break >= 92 us + MAB >= 12 us + start code + <= 512 slots, 250 kbaud 8N2, refreshed continuously; RDM: start 0xCC, UIDs, 16-bit sum, discovery response with preamble and encoded EUID, turnaround windows",
  "RDM 16-bit additive checksum", "bit -> slot -> packet (universe) -> RDM transaction",
  "DRV low (break) DLY 176 us | DRV high (MAB) DLY 12 us | x(513) UART TX bytes | repeat (T.KEEP refresh). RDM: DE turnaround, RX within window (TOUT).",
  "P.DRV P.DE P.SMP T.RATE T.ASYNC T.WEDG T.DLY T.MEAS T.TOUT T.KEEP B.SHO B.SHI B.ORD B.CNT B.BLK I.SUM F.STB F.STP F.BRK F.PRE C.TURN C.RESP C.BR D.BUF D.FIFO",
  "engine: break/MAB, slot stream, RDM framing. host: levels, RDM.", "512-slot universe resent ~44 times/s -> 513-byte buffer avoids host streaming; RDM response window ~176 us.")
