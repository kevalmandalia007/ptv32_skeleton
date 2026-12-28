# Pulse-width / pulse-distance / simple clocked families (IDs 88–106, 115–124)

Common pattern: measure or generate pulse widths with tick counters; most are slow and Comfortable.

## 88 WS2812B / SK6812 [K]
| | T0H | T0L | T1H | T1L | Reset |
|---|---|---|---|---|---|
| WS2812B (800 kHz) | 0.40 µs | 0.85 | 0.80 | 0.45 | ≥ 50 µs (newer rev ≥ 280 µs → use 300) |
| SK6812 | 0.30 | 0.90 | 0.60 | 0.60 | ≥ 80 µs |
Tolerance ±150 ns. Ticks: T0H 24, T1H 48, period 75. Order GRB (SK6812 RGBW: GRBW), MSB first, 24/32 bits per LED. Engine: `out x,1` → `side 1 [T0H]` then conditional extend; exactly the PIO ws2812 pattern (3 instructions).
Practical decode threshold for receiving (sniffer): high > 0.55 µs → 1.

## 89 WS2811 (400 kHz slow mode) [K]
T0H 0.5 µs, T0L 2.0, T1H 1.2, T1L 1.3, reset ≥ 50 µs, RGB order.

## 90 APA102 / SK9822 [K]
- CKI/SDI (SPI mode 0-ish, data sampled on rising), up to ~10+ MHz.
- Start frame 32 × 0; per LED `111bbbbb` (5-bit global brightness) B G R; end frame: ≥ n/2 extra clock edges (send (n+15)/16 bytes of 0x00 or 0xFF). SK9822: also send a 32-bit zero "reset" frame after the end frame; brightness applied as constant-current (differs from APA102 PWM).

## 91 HUB75 [K]
- R1 G1 B1 (upper half), R2 G2 B2 (lower), A B C D [E] row select, CLK (shift on rising), LAT/STB (latch rising), OE# (low = on).
- Per row pair: shift W pixels × 6 bits, OE high, set address, LAT pulse, OE low for on-time. Colour depth via BCM: bit-plane k shown for 2^k units. 64×32 1/16 scan at 60 Hz × 8 planes → shift rate ~ W×16×8×60×(1+…) ≈ 0.5–1 Mpix/s → easy. Data source: host bandwidth/frame buffer is the limit (64×32×3 B = 6 KB → needs SRAM or host streaming).

## 92 DHT11 / DHT22 (AM2302) [K]
- Single wire OD, pull-up. Host start: low ≥ 18 ms (DHT11) / ≥ 1 ms (DHT22), release; sensor: 20–40 µs later pulls low 80 µs, high 80 µs; then 40 bits, each 50 µs low + high 26–28 µs (0) or 70 µs (1); classify high > 50 µs → 1.
- Bytes: RH int, RH dec, T int, T dec, checksum = (sum of 4) & 0xFF. DHT22: RH = 16-bit /10, T = 15-bit /10, bit15 sign. Min 2 s between reads (DHT22).

## 93 HX711 [K]
- DOUT low = conversion ready. 24 PD_SCK pulses (high 0.2–50 µs), data MSB first, two's complement, shifted on rising, read after; extra pulses select next conversion: 25 → A gain 128, 26 → B gain 32, 27 → A gain 64. PD_SCK high > 60 µs → power down. 10 or 80 SPS.

## 94 TM1637 / TM1638 [K]
- TM1637: CLK/DIO 2-wire, I2C-like START/STOP but **LSB first**, no address; chip ACKs on 9th clock (pulls DIO low). Cmds: 0x40 write auto-increment, 0x44 fixed addr, 0xC0|addr (grid 0–5) then data, 0x88|bright (0–7) display on (0x80 off). Clock ≤ 250 kHz safe.
- TM1638: STB, CLK, DIO (3-wire, LSB first, data on rising, no ACK); read keys cmd 0x42 → 4 bytes.

## 95 74HC595 / 74HC165 [K]
- 595: SER, SRCLK (shift on rising), RCLK (latch on rising), OE# , SRCLR#. Daisy chain via QH'. ≥ 20 MHz at 3.3 V... (we run ≤ 15 MHz).
- 165: SH/LD# low = load parallel (async), CLK rising shifts, CLK INH, QH serial out (first bit = H available after load).

## 96 HC-SR04 [K]
TRIG ≥ 10 µs high; ECHO high for round-trip time; distance cm = t(µs)/58; no echo → ~38 ms pulse; measurement cycle ≥ 60 ms. 5 V ECHO → divider. Engine: timestamp both ECHO edges.

## 97 Quadrature encoder A/B/Z [K]
- Gray sequence 00→01→11→10 (one direction). 4× decoding: state table (prev AB, curr AB) → +1/−1/0/error (both changed). Filter (glitch N ticks). Max edge rate ≈ 60 MHz/(sync+filter) → ~10 M counts/s.
- Index Z: latch/clear counter. Per-edge timestamps give velocity.

## 98 Step / direction [K]
- A4988: STEP high ≥ 1 µs, low ≥ 1 µs, DIR setup/hold 200 ns. DRV8825: 1.9 µs, 650 ns. TMC2209 ~100 ns.
- Profiles: trapezoidal (constant accel: step interval c_n = c_{n−1} − 2c_{n−1}/(4n+1)) → host precomputes intervals, engine plays (interval, count) pairs.

## 99 RC servo PWM [K]
Period 20 ms (50 Hz; digital servos to 333 Hz), pulse 1.0–2.0 ms (1.5 centre; extended 0.5–2.5).

## 100 RC PPM [K]
Frame ~22.5 ms; N channels; each channel = fixed separator pulse (~0.3–0.4 ms) + gap so period = 1–2 ms; sync gap > 2.5–3 ms (> 4 ms common). Polarity varies (often negative).

## 101 DShot600 [K, CRC computed]
- 600 kbit/s: bit 1.667 µs = 100 ticks; 1 = high 1.25 µs (75 ticks), 0 = high 0.625 µs (37.5 → 37/38 ticks).
- 16-bit frame MSB first: 11-bit value (0 = disarm, 1–47 special commands, 48–2047 throttle) | telemetry request bit | 4-bit CRC = (v ^ v>>4 ^ v>>8) & 0xF with v = 12-bit (value<<1|tel). Example 1046, tel 0 → 0x82C6 [V computed].
- Bidirectional DShot: inverted line, CRC inverted, ESC replies ~30 µs later with GCR-encoded eRPM at 5/4 bit rate (21-bit, GCR 4b→5b, NRZI-like) [K].

## 102 NMRA DCC [K, err byte computed]
- 1 bit: two halves of 58 µs (52–64 decoder accept); 0 bit: halves ≥ 100 µs (90–10 000). Bipolar track signal (H-bridge from our 2 pins).
- Packet: preamble ≥ 14 × 1 | 0 | address | 0 | instruction | … | 0 | error byte (XOR of all) | 1. Example addr 0x03, instr 0x6F → err 0x6C [V]. Idle `FF 00 FF`, reset `00 00 00`. Speed 28-step `01DCSSSS`, 128-step `00111111 DSSSSSSS`.

## 103 SENT (SAE J2716) [K, CRC computed]
- Tick 3 µs typ (3–90), receiver tolerance ±20%: derive tick from sync pulse.
- Every pulse: falling edge to falling edge; low ≥ 4 ticks (5 typ). Sync/calibration = 56 ticks; status nibble; 1–6 data nibbles; CRC nibble; optional pause pulse (12–768 ticks, constant frame length).
- Nibble value v → 12 + v ticks.
- CRC-4: poly x^4+x^3+x^2+1 (0xD), seed 0b0101, over data nibbles only; 2010 "recommended" method appends a zero nibble (augment) [K]. Example data 7,4,C,0,0,0 → 0x3 (augmented, computed — validate vs a published example).
- Slow serial messages: status bits 2 (data) / 3 (start marker) over 16 (short) or 18 (enhanced) frames, own CRC-4/CRC-6.

## 104 PSI5 [K, low confidence]
- Sensor → ECU by current modulation, Manchester, 125 kbit/s (or 189); ECU → sensor sync pulse by voltage modulation (synchronous modes). Frame: 2 start bits, 10–28 data bits (LSB first), even parity or CRC-3 (x^3+x+1, seed 111). Needs interface IC. Fetch PSI5 v2.x spec before attempting.

## 105 J1850 VPW (GM Class 2) [K, CRC V]
- 10.4 kbit/s average, single wire, active = high (~7 V) via transceiver. Symbols: short 64 µs, long 128 µs. SOF = active 200 µs; EOD = passive 200 µs; EOF = passive 280 µs; IFS ≥ 300 µs.
- Bit after a passive symbol is active and vice versa; value: **1 = short active or long passive; 0 = long active or short passive** (active dominates arbitration → 0 wins? check with spec).
- Header 1 or 3 bytes (priority/type, target, source), data, CRC-8 SAE (poly 0x1D, init FF, xor FF) [V check 0x4B]; optional IFR.

## 106 J1850 PWM (Ford SCP) [K]
41.6 kbit/s, differential BUS+/BUS−, bit 24 µs: 1 = active 8 µs, 0 = active 16 µs; SOF = active 32 µs then passive to 48 µs; EOD 48 µs passive, EOF 72 µs. Same CRC.

## 115 USB Power Delivery BMC (CC line) [K]
- 300 kbit/s ±10% (200 ticks); BMC: transition at every bit boundary, extra mid-bit transition for 1. Idle = no transitions.
- Packet: preamble 64 bits alternating (starts 0, ends 1) | SOP (Sync-1 ×3, Sync-2) | header 16 b | data objects 32 b × n | CRC-32 (Ethernet, over header+data, before 4b5b) | EOP. All 4b5b coded, LSB first.
- 4b5b data: 0 11110, 1 01001, 2 10100, 3 10101, 4 01010, 5 01011, 6 01110, 7 01111, 8 10010, 9 10011, A 10110, B 10111, C 11010, D 11011, E 11100, F 11101. K-codes: Sync-1 11000, Sync-2 10001, Sync-3 00110, RST-1 00111, RST-2 11001, EOP 01101. SOP' = S1 S1 S3 S3; SOP'' = S1 S3 S1 S3; Hard Reset = RST1 ×3, RST2.
- Header: [15] extended, [14:12] #data objects, [11:9] message ID, [8] power role, [7:6] spec rev (10 = PD3.0), [5] data role, [4:0] message type (control: 1 GoodCRC, 3 Accept, 6 PS_RDY, 7 Get_Source_Cap; data: 1 Source_Capabilities, 2 Request).
- Timing: GoodCRC response within tTransmit (~195 µs); retries after tReceive 0.9–1.1 ms.
- CC electrical: ~1.1 V swing → needs analog front end (comparator + driver), not a full PHY.

## 116 NEC IR [K]
38 kHz carrier (1/3 duty). Leader 9 ms mark + 4.5 ms space; bit mark 562.5 µs; 0 space 562.5, 1 space 1687.5; 32 bits LSB first: addr, ~addr (or ext addr high), cmd, ~cmd; final 562.5 µs mark. Repeat: 9 ms + 2.25 ms + 562.5 mark every 108 ms. Demodulated receiver (TSOP) output active low.

## 117 RC-5 [K]
36 kHz; bit 1.778 ms (two halves of 889 µs = 32 carrier cycles); Manchester: 1 = space→mark, 0 = mark→space; 14 bits: S1 (1), S2/field (1 = cmd < 64), toggle, 5 addr, 6 cmd, MSB first. Frame repeats every 113.8 ms.

## 118 RC-6 (mode 0) [K]
36 kHz; t = 444 µs; leader 6t mark + 2t space; start bit 1; mode 3 bits; trailer bit (double width 2t halves, toggle); 8 addr + 8 cmd; Manchester with 1 = mark→space (opposite to RC-5); signal-free ≥ 6t.

## 119 Sony SIRC [K]
40 kHz; leader 2.4 ms mark; each bit: 0.6 ms space then mark 1.2 ms (1) or 0.6 ms (0) [equivalently mark+0.6 space]; 12/15/20 bits LSB first: 7-bit command, then 5/8 address (+8 extended); repeat every 45 ms (frame start-to-start).

## 120 433 MHz OOK (EV1527 / PT2262) via receiver module [K]
- EV1527: 24 bits (20-bit ID + 4 data); T = osc unit (~300–500 µs typ); 1 = 3T high + 1T low, 0 = 1T high + 3T low; sync = 1T high + 31T low; repeated ≥ 4×. Learn T from sync.
- PT2262: 12 tri-state digits; α unit; each digit = 2 pulses: pulse "short" = 4α high 12α low, "long" = 12α high 4α low; 0 = short short, 1 = long long, F (float) = short long; sync = 4α high + 124α low.

## 121 HDMI-CEC [K]
- Single wire OD, 3.3 V, 27 kΩ pull-up. Start bit: low 3.7 ms, total 4.5 ms. Data bit total 2.4 ms: 0 = low 1.5 ms, 1 = low 0.6 ms; sample at 1.05 ms.
- Block = 8 bits MSB first + EOM + ACK. Header block = initiator(4) | destination(4). ACK slot: initiator sends 1; for directed message, follower drives 0 (ACK); for broadcast (dest 15), a 0 = NACK by some follower.
- Signal-free time before transmit: 3 bit periods (retry), 5 (new initiator), 7 (same initiator again). Retries ≤ 5. Arbitration on initiator bits (wired-AND).
- Opcodes: 0x04 Image View On, 0x36 Standby, 0x82 Active Source, 0x83 Give Physical Address, 0x84 Report Physical Address, 0x8F Give Power Status, 0x90 Report Power Status, 0x9F Get CEC Version, 0x46 Give OSD Name. Logical addresses: 0 TV, 4 playback 1, 15 broadcast.

## 122 Apple Desktop Bus [K]
- Single wire OD 5 V. Attention: low 800 µs; sync: high 65–70 µs; command 8 bits: addr(4) | cmd(2: 00 SendReset/Flush, 10 Listen, 11 Talk) | reg(2); stop bit 0. Bit cell 100 µs: 0 = 65 low + 35 high, 1 = 35 low + 65 high.
- Stop-to-start Tlt 140–260 µs, device sends start bit (1), 2–8 data bytes, stop bit. SRQ: device holds line low ~300 µs during the command stop bit. Global reset: low ≥ 3 ms. Keyboard default addr 2, mouse 3.

## 123 NES / SNES controllers [K]
LATCH high 12 µs, then CLK pulses (6 µs low/high, 12 µs per bit); DATA active-low, first bit valid after latch, next on each rising CLK. NES order: A B Select Start Up Down Left Right (8). SNES: B Y Select Start Up Down Left Right A X L R + 4 × 1 (16). 5 V (NES) — level shift.

## 124 N64 / GameCube Joybus [K]
- 3.3 V OD single line, ~250 kbit/s: bit 4 µs: 0 = 3 µs low + 1 µs high; 1 = 1 µs low + 3 µs high. Console stop bit: 1 µs low; controller stop: 2 µs low.
- N64: 0x00/0xFF info → 3 B (05 00 01/02); 0x01 poll → 4 B (16-bit buttons, int8 X, int8 Y); 0x02/0x03 accessory read/write (address CRC + data CRC-8).
- GameCube: 0x00 info → 3 B (09 00 03); 0x40 0x03 0x0r poll → 8 B; 0x41 origin → 10 B. Emulating controller = respond ~2–4 µs after console stop bit.
