# CAN FD, lighting, avionics, encoder interfaces (IDs 107–114)

## 107 CAN FD (ISO 11898-1:2015), 2 Mbit/s data phase [K — verify CRC init / stuff count]
- Base = protocols/09-can.md. Control field (11-bit ID): RRS (dominant, replaces RTR) | IDE | **FDF** (recessive = FD) | res (dominant) | **BRS** (recessive = switch to data rate at its sample point) | **ESI** (recessive = error passive) | DLC.
- DLC 0–8 → 0–8 B; 9→12, 10→16, 11→20, 12→24, 13→32, 14→48, 15→64.
- After data: **stuff count** (3-bit Gray code of dynamic stuff bits mod 8 + parity) preceded by a fixed stuff bit; CRC field uses **fixed stuff bits** (complement of previous bit) every 4 bits; CRC delimiter may be 1–2 bits.
- CRC-17 poly 0x1685B (≤ 16 B), CRC-21 poly 0x102899 (> 16 B); computed over SOF…data incl. dynamic stuff bits; ISO init = 1 followed by zeros (non-ISO "Bosch FD" init 0, no stuff count) [K verify both].
- Data-phase timing at 60 MHz, 2 Mbit/s: tq = 16.7 ns (presc 1), 30 tq = 1 + 23 + 6 (SP 80%). Arbitration 500 kbit/s: presc 5 config from 09-can.
- **Transmitter delay compensation**: own-bit check at secondary sample point = measured loop delay (TXD→RXD at FDF/res edge) + offset; loop delay (transceiver ~ 100–250 ns + our 2-tick sync + pads) can exceed half a 500 ns bit → required.
- Transceiver must be CAN FD rated (MCP2562FD, TJA1051T/3 etc).

## 108 DALI / DALI-2 (IEC 62386) [K]
- 1200 bit/s ±10%, Manchester; Te = 416.7 µs (25 000 ticks); bit = 2 Te. Bus idle = high (≥ 9.5 V via interface); logic 1 = low→high at mid-bit, 0 = high→low (IEC convention; verify polarity at interface output).
- Forward frame: start bit (1) + 16 bits (address, opcode; DALI-2 input devices use 24-bit) MSB first + stop = ≥ 4 Te idle. Backward frame: start + 8 bits + stop, sent 7–22 Te (2.9–9.2 ms) after forward frame end. Min gap between forward frames ~22 Te [verify].
- Address byte: `0AAAAAAS` short (0–63), `100GGGGS` group, `1111111S` broadcast, `1111110S` broadcast unaddressed; S = 0 → second byte is direct arc power, S = 1 → command. Special commands `101CCCC1`/`110CCCC1` (e.g. INITIALISE 0xA5, RANDOMISE 0xA7, COMPARE 0xA9, PROGRAM SHORT ADDRESS 0xB7).
- Commands: 0x00 OFF, 0x05 RECALL MAX, 0x06 RECALL MIN, 0x90 QUERY STATUS, 0xA0 QUERY ACTUAL LEVEL; config commands must be sent twice within 100 ms.

## 109 ARINC 429 [K]
- 32-bit word, bipolar RZ: HI / NULL / LO; each bit cell: first half HI (1) or LO (0), second half NULL. Rates: high 100 kbit/s ±1% (600 ticks/bit), low 12–14.5 kbit/s. ≥ 4 bit-times NULL between words.
- Bit order on wire: bit 1 first. Bits 1–8 label (label is octal and its **MSB is bit 1**, i.e. label bits are reversed vs data), 9–10 SDI, 11–29 data (BNR: bit 29 = MSB, sign in bit 29 or SSM; BCD digits), 30–31 SSM, 32 **odd parity**.
- Line driver/receiver (HI-8586 driver: inputs DATA A/B logic; HI-8588 receiver: outputs ONE/ZERO). Our logic: TX (A,B) = (1,0) HI, (0,1) LO, (0,0) NULL. RX: two logic inputs; recover clock from RZ (every bit has return to NULL).

## 110 MIL-STD-1553B [K]
- 1 Mbit/s Manchester II bi-phase (1 = high→low at mid-bit... "logic 1 = positive then negative half"), transformer-coupled; transceiver (HI-1573/HI-1574) gives TX/TX̄ and RX/RX̄ logic. Bit = 60 ticks, half 30.
- Word = 20 bit-times: sync 3 bit-times (invalid Manchester: command/status = 1.5 µs positive then 1.5 µs negative; data = negative then positive) + 16 bits MSB first + odd parity.
- Command word: RT address 5 | T/R | subaddress/mode 5 (0 or 31 → mode code) | word count/mode code 5 (0 = 32 words).
- Status word: RT address 5 | message error | instrumentation | service request | reserved 3 | broadcast command received | busy | subsystem flag | dynamic bus control acceptance | terminal flag.
- RT response time 4–12 µs (mid-parity of last word to mid-sync of status); intermessage gap ≥ 4 µs; no-response timeout 14 µs.
- Message formats: BC→RT (cmd + data words → status), RT→BC (cmd → status + data), RT→RT, mode codes, broadcast (RT 31).

## 111 BiSS-C (point-to-point, unidirectional sensor mode) [V]
- MA (clock from master, RS-422) idle high; SLO idle high [V TI].
- Frame: master starts clocking MA (first falling edge); slave answers on **2nd rising edge** with SLO low = ACK (may last several clocks = processing/line delay); then **Start bit = 1**, **CDS** bit, then data MSB first, then **nE** (error, active low), **nW** (warning, active low), then **CRC-6 MSB first, inverted** [V TI, RLS].
- CRC-6 poly 0x43 (x^6+x+1), start value 0, computed over data bits incl. nE/nW, transmitted inverted [V iC-Haus AN3, RLS, Zettlex].
- After last bit master stops clock (MA high); slave holds SLO low for the **timeout** (zettlex 15–20 µs) then SLO high = ready [V]. CDM (one control bit per frame) is sent by master as MA level during the timeout [V Microchip, TI].
- Clock 600 kHz–2 MHz typical for that encoder (up to 10 MHz in spec); RLS recommends 280/560 kHz [V].
- Parse rule [V ST forum/RLS]: find `0 1 x` (ACK end, Start, CDS) in the SLO stream then read fixed-length data per encoder config (e.g. 26 + 2 + 6). Line-delay compensation = count clocks until start bit.

## 112 SSI [K]
- Clock (RS-422) idle high; first falling edge freezes position; data shifted out MSB first, valid on/after each rising edge (master samples on rising, or falling with delay compensation); after last bit, monoflop time tm 15–25 µs (data low then high) before next frame. 13/25-bit typical, Gray or binary, optional parity/error bit. Clock 100 kHz–1.5 MHz depending on cable.

## 113 EnDat 2.2 [V partial]
- CLOCK and DATA (RS-485), idle: CLOCK high, DATA low [V ADI].
- Master: 2 clocks, then **mode command 6 bits = M2 M1 M0 sent non-inverted then inverted** (position read = 000 111) [V ADI, TI]; then encoder calculation time tcal; then **start bit S, error bit F1 (F2 in 2.2), position LSB first, CRC 5 bits** [V TI/scribd fig: S S F1 F1 D… CRC]; then recovery time tm (1.25–3.75 µs in 2.2) [V Heidenhain].
- Clock up to 16 MHz in 2.2 [V]; EnDat 2.1 100 kHz–2 MHz [K]. Propagation delay compensation: after ~10 clocks measure delay to start-bit rising edge, ≥ 3 times [V TI].
- CRC-5 polynomial and initial value: **not yet verified** (do not guess; fetch Heidenhain EnDat 2.2 tech info or TI TIDM EnDat docs). Additional information (2.2) adds fields after position.

## 114 Tamagawa T-format [V partial]
- RS-485 half-duplex, 2.5 Mbit/s [V ADI, TI] = 24 ticks/bit.
- Every transaction: master sends Control Field (CF), encoder replies with frame starting with CF [V Microchip]. Each field = UART-like 10 bits (start 0, 8 bits LSB first, stop 1) [K].
- CF byte = sync code `010` (bits 0–2) | data ID DI0–DI3 (bits 3–6) | ID parity (bit 7). Computed CF values: ID0 0x02, ID1 0x8A, ID2 0x92, ID3 0x1A, ID7 0xBA, ID8 0xC2, IDC 0x62 [K, consistent with parity rule]. Microchip IP error "bad start sequence — `0010` not received" = start bit + sync [V].
- Commands [V Microchip table]: ID0 rotor angle (3 data fields: ABS0–2), ID1 multiturn (3), ID2 encoder ID (1), ID3 angle + multiturn (8: ABS0–2, ENID, ABM0–2, ALMC), ID7/8/C reset variants (3).
- Reply: CF | SF (status: ea/ca alarm bits) | DF0…DFn | CRC (8-bit; poly believed x^8+1 [K verify]; Microchip IP feeds bit-reversed CRC generator output [V]).
- TX enable timing: master releases bus after CF; reply starts within a few µs.
