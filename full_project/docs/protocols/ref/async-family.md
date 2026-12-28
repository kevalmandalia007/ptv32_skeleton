# UART-based and other byte-oriented serial (IDs 62–87)

Core = UART engine (protocols/01-uart.md) unless noted. Physical transceivers on Pmod.

## 62–63 1-Wire (Maxim AN126 timing, µs) [K, CRC V]
| Param | Std | Overdrive | Meaning |
|---|---|---|---|
| A | 6 | 1.0 | write-1 / read low time |
| B | 64 | 7.5 | write-1 rest of slot |
| C | 60 | 7.5 | write-0 low time |
| D | 10 | 2.5 | write-0 recovery |
| E | 9 | 1.0 | read: release → sample |
| F | 55 | 7 | read: rest of slot |
| G | 0 | 2.5 | before reset |
| H | 480 | 70 | reset low |
| I | 70 | 8.5 | release → presence sample |
| J | 410 | 40 | rest after presence |
- Open-drain, pull-up 4.7 kΩ. LSB first. ROM: 0x33 Read ROM, 0x55 Match, 0xCC Skip, 0xF0 Search, 0xEC Alarm Search, 0x3C OD Skip, 0x69 OD Match. ROM = 8-bit family + 48-bit serial + CRC-8.
- CRC-8/MAXIM poly 0x31 reflected, init 0 [V 0xA1 check]. DS18B20: 0x44 convert (750 ms @12 bit), 0xBE read scratchpad (9 B, CRC last).
- Search ROM: per bit read bit, read complement, write chosen bit (00 = conflict → branch). Engine: needs bit-level loop with jmp on 2-bit result.

## 64–66 RS-232 / RS-422 / RS-485
UART + transceiver. RS-232 inverted levels (MAX3232). RS-485 half-duplex: DE asserted ≥ 1 bit before start, released after last stop bit fully out; RE# low to receive (or keep RE# low to hear own echo = collision check).

## 67 LIN 2.x [V PID, K rest]
- 1–20 kbit/s (19.2k typ), UART 8N1 on single wire 12 V via transceiver (TJA1021, TXD/RXD).
- Header (master): break ≥ 13 dominant bits + delimiter ≥ 1 recessive bit; sync 0x55; PID (6-bit ID + P0/P1 [V]). Response (any node): 1–8 data bytes + checksum.
- Checksum: inverted 8-bit sum with carry wrap-around (add, if > 0xFF subtract 0xFF). Classic = data only (LIN 1.x, and IDs 0x3C/0x3D diagnostics); enhanced = PID + data.
- Slave clock sync on 0x55 (measure 8 bit-times between falling edges). Data length by ID (LDF). Break detection at slave: ≥ 11 dominant bits.

## 68 DMX512-A / RDM [K]
- 250 kbaud (240 ticks), 8N2, RS-485. Break ≥ 92 µs (TX typ 176 µs; RX accepts ≥ 88 µs), MAB ≥ 12 µs (TX; RX accepts ≥ 8 µs), start code, ≤ 512 slots. Start code 0x00 = dimmer data, 0xCC = RDM, 0x17 text, 0x91 manufacturer.
- RDM: `CC 01 len` dest UID(6) src UID(6) TN port/resp msg-count sub-device(2) CC(cmd class: 0x10 DISC, 0x20 GET, 0x30 SET) PID(2) PDL data checksum(2, 16-bit sum of all bytes). Discovery response: preamble 0xFE ×≤7, 0xAA, EUID 12 B (each byte split: b|0xAA, b|0x55), checksum 4 B encoded, no break.

## 69 MIDI [K]
- 31 250 baud (1920 ticks) 8N1, 5 mA current loop, opto-isolated input (6N138). Status bytes ≥ 0x80: 0x8n note off, 0x9n note on (vel 0 = off), 0xAn poly AT, 0xBn CC, 0xCn PC, 0xDn ch AT, 0xEn pitch bend (LSB, MSB); 0xF0 SysEx … 0xF7; real-time 0xF8 clock, 0xFA start, 0xFC stop (may interleave anywhere). Running status.

## 70 Modbus RTU [K, CRC V]
- 8E1 default (8N2 allowed), 9600/19200 typ. Frame: addr | func | data | CRC16 (CRC-16/MODBUS, low byte first) [V params].
- Silence ≥ 3.5 char between frames; inter-char gap ≤ 1.5 char; above 19200 baud fixed 1.75 ms / 0.75 ms. Engine: idle-timer to delimit frames (timestamp of last byte).
- Funcs: 01 coils, 02 discrete inputs, 03 holding regs, 04 input regs, 05 write coil (FF00/0000), 06 write reg, 0F write coils, 10 write regs, 17 R/W regs. Exception: func|0x80 + code (01 illegal func, 02 addr, 03 value, 04 failure). Broadcast addr 0.

## 71 Modbus ASCII [K]
- 7E1 (or 7N2). `:` addr func data LRC `CR LF`, all as hex ASCII. LRC = two's complement of 8-bit sum of binary bytes (addr..data).

## 72 BACnet MS/TP [V frame layout, K rest]
- RS-485, 9600/19200/38400/57600/76800/115200, 8N1.
- Frame: `55 FF` | frame type | DA | SA | length (2 B, MSB first) | header CRC | [data | data CRC (2 B, LSB first)] [V].
- Header CRC: x^8+x^7+1 per Annex G (computed: equals CRC-8 poly 0x81 reflected, init FF, xorout FF; token 0x10←0x05 → 0x8C) [V computed, cross-check]. Data CRC: CRC-16 CCITT reflected, init FFFF, ones-complement (X.25 style) [K].
- Types: 0 Token, 1 Poll For Master, 2 Reply To PFM, 3 Test Request, 4 Test Response, 5 Data Expecting Reply, 6 Data Not Expecting Reply, 7 Reply Postponed; 32+ COBS-encoded extended frames with CRC-32K [V types 0.., COBS exists].
- Token passing timers: Tno_token 500 ms, Treply_timeout 255 ms, Tusage_timeout 20 ms, Tslot 10 ms [K].

## 73 OSDP v2.2 [V]
- RS-485 half-duplex, 9600 default (to 115200), 8N1. Optional mark byte 0xFF before SOM.
- `53` SOM | ADDR (0x00–0x7E, 0x7F broadcast; reply sets bit7) | LEN_LSB | LEN_MSB (total packet length) | CTRL (bits 1:0 SQN, bit2 CRC (1)/checksum (0), bit3 SCB present) | [SCB] | CMND/REPLY | DATA | [MAC 4 B] | CRC-16 LE or 8-bit checksum.
- CRC: poly 0x1021, init 0x1D0F, no reflection, LE on wire [V test vector `53 05 08 00 04 60 BC 89`].
- Cmds: 0x60 POLL, 0x61 ID, 0x62 CAP, 0x64 LSTAT, 0x65 ISTAT, 0x66 OSTAT, 0x67 RSTAT, 0x68 OUT, 0x69 LED, 0x6A BUZ, 0x6B TEXT, 0x6E COMSET, 0x76 CHLNG, 0x77 SCRYPT, 0xA7 KEEPACTIVE. Replies: 0x40 ACK, 0x41 NAK, 0x45 PDID, 0x46 PDCAP, 0x50 RAW (card read), 0x76 CCRYPT. Secure channel AES-128 (host side).

## 74 IrDA SIR [K]
- UART ≤ 115.2 kbaud; 0 bit → IR pulse of 3/16 bit time (or fixed 1.63 µs); 1 bit → no pulse. RX: pulse → 0 (stretch to bit). Encoder/decoder = tiny pulse shaper around UART.

## 75 ISO 7816-3 smart card [K]
- Pins: VCC, RST, CLK (1–5 MHz from us; 60/16 = 3.75 MHz NCO or divide 60/12 = 5 MHz), I/O (open-drain bidirectional).
- ETU = F/D clocks; initial F = 372, D = 1 → at 3.75 MHz ETU = 99.2 µs. Character: start + 8 data + parity (even) = 10 ETU + guard time (≥ 2 ETU, 12 ETU total default).
- Error signalling (T=0): receiver detecting parity error pulls I/O low at 10.5 ETU for 1–2 ETU; sender repeats char.
- Cold reset: VCC, CLK, RST low ≥ 400 clocks then high → ATR within 400–40 000 clocks. TS = 0x3B direct convention, 0x3F inverse (inverted levels + MSB first). T0 = Y1|K, interface bytes TA1 (Fi/Di) … historical bytes, TCK (XOR) if T≠0 only.
- PPS: FF PPS0 [PPS1 = Fi/Di] PCK.
- T=0 TPDU: CLA INS P1 P2 P3 → procedure bytes: INS (send all), ~INS (one byte), 0x60 NULL (wait), SW1 0x6x/0x9x + SW2. T=1 blocks: NAD PCB LEN INF EDC (LRC or CRC).

## 76 S.BUS [K]
- 100 000 baud, 8E2, **inverted** TTL. 25-byte frame: 0x0F | 22 B = 16 ch × 11 bits LSB first packed | flags (bit0 ch17, bit1 ch18, bit2 frame lost, bit3 failsafe) | 0x00. Every 14 ms (7 ms high-speed). Channel 172–1811 ≈ 1000–2000 µs.

## 77 SDI-12 [K]
- 1200 baud 7E1, **negative logic** (marking = < 1 V = logic 1, spacing = > 3.5 V = 0), single 5 V line. Break ≥ 12 ms spacing, then ≥ 8.33 ms marking, then command. Sensor responds within 15 ms, releases line 7.5 ms after.
- Commands `a!` ack, `aI!` identify, `aM!` start measurement → `atttn` (seconds, count), service request `a<CR><LF>`, `aD0!` data, `?!` address query, `aAb!` change address. Responses end `<CR><LF>`. CRC variants `aMC!` (CRC-16 encoded in 3 ASCII chars).

## 78 J1708 / J1587 [K]
- 9600 baud 8N1, RS-485-like transceiver. Message: MID | data | checksum (2's complement of sum), ≤ 21 bytes. Inter-char ≤ 2 bit-times; bus idle ≥ 10 bit-times + 2 × priority (1–8) bit-times before transmitting; collision → back off.

## 79 K-Line (ISO 9141-2 / ISO 14230 KWP2000) [K]
- 10 400 baud 8N1 on single 12 V line (L9637/transceiver).
- 5-baud init: send 0x33 at 5 baud (200 ms/bit, 8N1); ECU replies 0x55 (baud sync) 20–300 ms later, keywords KW1 KW2 (e.g. 08 08 or 94 94); tester sends ~KW2 after 25–50 ms; ECU sends ~0x33 = 0xCC.
- Fast init (14230): line low 25 ms, high 25 ms (TWuP 50 ms), then StartCommunication `C1 33 F1 81 66`. KWP header: fmt (A1A0 + length) | target | source | [len] | data | checksum (8-bit sum).
- Timing P1 (inter-byte ECU) 0–20 ms, P2 response 25–50 ms, P3 ≥ 55 ms, P4 (tester inter-byte) 5–20 ms.

## 80 KNX TP1 [K]
- 9600 bit/s, char 8E1 (start, 8 data LSB first, even parity, stop), logic 0 = active pulse (35 µs) on bus, 1 = idle. Needs transceiver (NCN5120/TP-UART/Siemens TP-UART: gives UART).
- Telegram: control (standard 0xBC low prio, bit5 repeat flag) | source 2 B | dest 2 B | (addr type bit7, hop count, length) | TPCI/APCI 2 B | data | checksum = NOT(XOR of all bytes). ACK 0xCC, NAK 0x0C, BUSY 0xC0 sent 15 bit-times after telegram. Wait 50 bit-times idle before sending.

## 81 M-Bus (EN 13757-2/3) [K]
- 300–9600 baud (2400 typ), 8E1. Master→slave: voltage 36 V/24 V; slave→master: current 1.5 → 11–20 mA. Transceiver TSS721 gives UART levels.
- Frames: single char `E5` (ACK); short `10 C A CS 16`; long `68 L L 68 C A CI data CS 16`, CS = sum mod 256 of C..data. C: SND_NKE 0x40, REQ_UD2 0x5B/0x7B (FCB), RSP_UD 0x08. Secondary addressing CI 0x52.

## 82 HART (via modem IC: AD5700, DS8500) [K]
- Bell 202 FSK on 4–20 mA loop, 1200 baud: 1200 Hz = 1, 2200 Hz = 0; modem gives UART 8**O**1 (odd parity) + carrier detect + RTS.
- Frame: preamble 0xFF × 5–20 | delimiter (0x02 STX short addr, 0x82 STX long, 0x06/0x86 ACK, 0x01/0x81 BACK burst) | address (1 B or 5 B) | command | byte count | [response: 2 status bytes] | data | checksum (XOR of delimiter..data).
- Cmd 0 read unique ID (short address 0), 1 read PV, 3 read current + 4 dynamic vars.

## 83 IO-Link (IEC 61131-9), COM3 [V checksum, wake 80 µs, K rest]
- COM1 4.8k, COM2 38.4k, COM3 230.4k (260.4 ticks), UART 8E1 on 24 V C/Q line via transceiver (L6360/L6362, MAX14827).
- Wake-up request (WURQ): master drives C/Q against device for ~80 µs (current pulse) [V forum]. Then master tries COM3, COM2, COM1 with M-seq type 0 reads.
- M-sequence master message: MC (bit7 R/W 1=read, bits 6:5 channel 0 process/1 page/2 diagnosis/3 ISDU, bits 4:0 address) | CKT (bits 7:6 M-seq type, 5:0 checksum) | [OD/PD] ; device reply: [PD/OD] | CKS (bit7 event flag, bit6 PD status, 5:0 checksum).
- Checksum: XOR seed 0x52 with all octets of the message (checksum bits = 0), compress 8→6 (see README) [V real-device reply `40 6D`].
- Direct parameter page 1: 0x02 MinCycleTime (read with MC 0xA2), 0x03 M-sequence capability, 0x07–0x08 VendorID, 0x09–0x0B DeviceID.

## 84 Profibus DP (1.5 Mbaud = 40 ticks) [K]
- RS-485, UART 8**E**1 (11-bit char). Sync time: ≥ 33 bit-times idle before each request.
- SD1 `10 DA SA FC FCS 16` (no data); SD2 `68 LE LEr 68 DA SA FC [DSAP SSAP] data FCS 16` (variable; LE = DA..data length); SD3 `A2 DA SA FC data(8) FCS 16`; SD4 `DC DA SA` token; SC `E5` short ACK. FCS = sum mod 256 of DA..data.
- DP startup: Get_Diag (SAP 60), Set_Prm (61), Chk_Cfg (62), Get_Diag, then Data_Exchange (default SAP). Slave response time tSDR 11–60 bit-times (min tSDR set by master).

## 85 PPP in HDLC-like framing (RFC 1662) [K]
- Flag 0x7E; escape 0x7D then byte XOR 0x20 for 0x7E, 0x7D and bytes in ACCM (default 0x00–0x1F). Addr 0xFF, Ctrl 0x03 (compressible), protocol 2 B (0xC021 LCP, 0x8021 IPCP, 0x0021 IPv4), info, FCS-16 (CRC-16/IBM-SDLC, LSB first, residue 0xF0B8 reflected) [V params] or FCS-32.

## 86 HDLC/SDLC synchronous [K]
- Clocked (RXC/TXC) bit stream, LSB first. Flags 0x7E; zero insertion after five 1s (excluding flags); abort = ≥ 7 ones; idle = flags or marks. Addr | control (I/S/U) | info | FCS-16 (IBM-SDLC [V]) | flag. Engine: line coder stuffing (HDLC mode) + CRC.

## 87 Wiegand [K, parity V]
- D0, D1 open-collector lines, 5 V idle high. Bit 0 = pulse on D0, bit 1 = pulse on D1; pulse low 20–100 µs (50 typ), bit interval 200 µs–20 ms (1–2 ms typ).
- 26-bit H10301: P_even (over bits 2–13) | FC 8 | card 16 | P_odd (over bits 14–25). Example FC 1 card 1 → `1 00000001 0000000000000001 0` [V computed]. End of frame = gap > ~25 ms.
