# Timing family (IDs 13–23) — HFT-relevant

## 13 1PPS out + edge timestamping
- Out: rising edge = top of second; width commonly 100 ms or 20–200 µs (configurable) [K]. Generate from a free-running 60 MHz counter: compare against `next_sec` (ticks), add 60 000 000 per second (+ trim register for ppm correction; board clock +92 ppm [V, competition post]).
- In: timestamp capture = latch free-running counter on synchronised edge. Resolution 16.67 ns; fixed latency 2–3 ticks (sync+edge detect) → subtract constant. Sub-tick: not available (no TDC); could sample on both clk edges only if DDR flops allowed (no) → keep 1-tick.
- Capture FIFO entries: {channel, edge, 48-bit counter}. 48 bits @60 MHz = 54 days wrap.
- Servo: host computes offset/drift from PPS captures and writes trim (phase step + rate accumulator).

## 14–16 IRIG A/B/G, DCLS (unmodulated, TTL level) [K: IRIG 200-16]
| Code | Bit rate | Bit period | Frame | Marker / "1" / "0" high time |
|---|---|---|---|---|
| A | 1000 pps | 1 ms | 0.1 s (100 bits) | 0.8 / 0.5 / 0.2 ms |
| B | 100 pps | 10 ms | 1 s | 8 / 5 / 2 ms |
| G | 10 kpps | 100 µs | 10 ms | 80 / 50 / 20 µs |
- Pulse starts on bit boundary (rising edge = on-time); width encodes value (0.2/0.5/0.8 of bit).
- Frame: Pr (reference marker) at bit 0, position identifiers P1…P9 at bits 9,19,…,89, P0 at bit 99. **Two consecutive markers (P0 then Pr)** = frame start; on-time point = leading edge of Pr.
- IRIG-B fields (LSB first within each BCD group): seconds bits 1–4 (units), 6–8 (tens); minutes 10–13, 15–17; hours 20–23, 25–26; day-of-year 30–33, 35–38, 40–41; tenths of second 45–48 (B only, often 0); year 50–53, 55–58 (B004–B007); control functions 60–88 (IEEE 1344/C37.118 uses: leap-second pending, DST, UTC offset, time quality, parity); straight binary seconds (SBS) 80–88 + 90–97 (17 bits, LSB first).
- Bit index n starts at n × bit period after Pr edge. Format number Bxyz: x=0 DCLS (1 = AM 1 kHz carrier), y,z = which fields present.
- RX: measure each high pulse width in ticks; classify with thresholds at 0.35 and 0.65 of bit period; lock when M,M seen; check 100 bits; output time + on-time edge timestamp. TX: trivial width modulator.
- IRIG-G 100 µs bit = 6000 ticks: comfortable.

## 17 NMEA-0183 time of day [K]
- UART 4800 8N1 default (GNSS modules: 9600/115200). Sentences `$`…`*HH\r\n`, checksum = XOR of chars between `$` and `*`, two uppercase hex digits.
- `$GPZDA,hhmmss.ss,dd,mm,yyyy,zh,zm*CS` (UTC time, day, month, year, local zone). `$GPRMC,hhmmss.ss,A,lat,N,lon,E,spd,cog,ddmmyy,mag,E,mode*CS` (A = valid, V = invalid).
- Talker IDs: GP, GN, GL, GA, BD/GB. The sentence describes the **preceding or following PPS** — receiver-dependent (u-blox: ZDA refers to PPS already output) → configurable.
- OCP Time Card interfaces include PPS + ToD over UART; formats vary [K].
- Engine: UART RX + byte-stream into FIFO; parsing (ASCII) on host. Optional hardware: checksum XOR accumulator, `$`-sync, and timestamp of first byte.

## 18 ToD messages (G.8271 / CCSA China Mobile) [V partially]
- Sent once per second, 9600 baud default, no parity, start within 1 ms after the PPS rising edge, finish within 500 ms; content = time of the PPS that just started [V Calnex].
- CCSA frame: `0x43 0x4D` ("CM") | header: class, ID (2 B) | length (2 B, big-endian) | payload | FCS (1 B) [V].
- FCS = CRC-8 poly 0x31, init 0xFF, reflected in/out, xor 0, over header+length+payload [V computed vs 2 examples].
- Examples [V]: `43 4D 01 20 00 10 | 00 02 FF 45 00 00 00 00 06 16 0F 00 FF 00 00 00 | 17` and `43 4D 01 03 00 10 | 02 00 03 00×13 | F7`.
- G.8271 Annex A.1.3: message types time event, time announce, GNSS status [V]; exact field layout → fetch G.8271 before implementing.

## 19 DCF77 (demodulated, from a receiver module) [K]
- 1 pulse/s: carrier reduced at start of each second for 100 ms (0) or 200 ms (1). Second 59: no reduction → minute marker (next reduction = second 0).
- Bits: 0 = 0 (start of minute); 1–14 civil warning/weather; 15 call bit; 16 A1 (summer-time change pending); 17–18 Z1/Z2 (CEST 10, CET 01); 19 A2 leap second pending; 20 = 1 (start of time); 21–27 minutes BCD (1,2,4,8,10,20,40); 28 P1 even parity; 29–34 hours (1,2,4,8,10,20); 35 P2; 36–41 day of month; 42–44 weekday (1=Mon); 45–49 month; 50–57 year (00–99); 58 P3 even parity over 36–57. Info valid for the **next** minute.
- RX: measure low (reduced) width; threshold 150 ms; gap > 1.5 s = minute marker.

## 20 WWVB (legacy AM/PWM) [K, structure V via ITU-R TF.583 fig.]
- Power reduced at start of each second: 0 = 0.2 s, 1 = 0.5 s, marker = 0.8 s reduced [V].
- Markers at seconds 0 (Pr), 9, 19, 29, 39, 49, 59. Two consecutive markers 59→0 mark minute start.
- Fields [K, check NIST SP 432 table]: minutes 1–8 (40,20,10,–,8,4,2,1, MSB first); hours 12–18; day-of-year 22–33; UT1 sign 36–38; UT1 value 40–43; year 45–53; leap-year 55; leap-second warning 56; DST 57–58.
- Newer PM (phase) code exists; ignore (receiver gives AM only).

## 21 MSF / JJY [K]
- MSF: carrier OFF at start of second: 100 ms → A=0,B=0; 200 ms → A=1,B=0; 300 ms → A=1,B=1; 100 off+100 on+100 off → A=0,B=1. Minute marker: 500 ms off. A bits 17–24 year, 25–29 month, 30–35 day, 36–38 weekday, 39–44 hour, 45–51 minute (BCD, MSB first); B bits 54–57 odd parities, 58 BST. Time is for the following minute.
- JJY: inverted sense — carrier **ON** for 0.8 s = 0, 0.5 s = 1, 0.2 s = marker (P), markers at 0 (M), 9,19,29,39,49,59. Minutes 1–8, hours 12–18, day of year 22–33, parity 36–37, year 41–48, weekday 50–52, leap 53–54.

## 22 10 MHz reference monitor
- Input 10 MHz square (via comparator/buffer for sine). At 60 MHz sampling = 6 samples/cycle → can count edges reliably (Nyquist margin OK only if duty ~50% and edges clean).
- Frequency: count rising edges in a gate defined by our PPS or by N × 60 MHz ticks → error in ppb = (count − 10^7·gate)/... Resolution 1 count per gate → 100 ppb per 1 s gate; better: reciprocal counting (timestamp first and last edge with 60 MHz counter) → ±1 tick over 1 s = 16.7 ppb.
- Phase vs PPS: timestamp first 10 MHz edge after PPS edge; quantised 16.7 ns.
- Option: use 10 MHz (×6 via external PLL) as chip clock — then everything is disciplined (board-level choice).

## 23 PPS-to-PPS interval / drift logger
- Timestamp two PPS inputs (or PPS vs our generated PPS); host logs difference; MTIE/TDEV on host. Hardware = 2 capture channels + FIFO.

## Sources
IRIG 200 standard (structure, [K]); Calnex KB pages on CCSA/G.8271 ToD (frame, FCS settings, examples); ITU-R TF.583 figures (WWVB marker/0/1 widths, MSF/JJY presence); BIPM time-signals 2020 (DCF-style descriptions); NIST WWVB pages.
