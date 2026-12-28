# I2C variants, I3C, DDC, SCCB, MII/RMII (IDs 35–41)

## 35 I2C Fm+ (1 MHz) — see protocols/03-i2c.md table [V]
tLOW ≥ 0.5 µs (30 ticks), tHIGH ≥ 0.26 µs (16), tSU;DAT ≥ 50 ns, tr/tf ≤ 120 ns → need strong pull-ups (Fm+ IOL 20 mA; ~1 kΩ at 3.3 V for 100–200 pF). Our pad sink strength must be checked (IHP IO cell drive) [K].
Split per bit 60 ticks: low 34, high 26 (leaves 10 ticks for rise).

## 36 I2C Hs-mode (3.4 MHz) [K]
- Entry: in Fm (≤400 kHz) send START + master code `00001xxx` (xxx = controller ID) → everyone NACKs → Sr → Hs addresses/data until STOP (bus returns to Fm after P).
- Hs timing (Cb ≤ 100 pF): tLOW ≥ 160 ns, tHIGH ≥ 60 ns, tSU;DAT 10 ns, tHD;DAT 0–70 ns. 3.4 MHz = 17.65 ticks/bit → tLOW 10 ticks (167 ns), tHIGH 7 ticks (117 ns) → ~3.5 MHz feasible only with active pull-up (controller drives SCL high briefly, current-source pull-up). SCL in Hs is push-pull from controller (except stretching after ACK). Mark: **likely run at ~2–3 MHz**.

## 37 I3C SDR (MIPI I3C Basic) [V timings, K protocol]
- Push-pull SCL max 12.5 MHz; PP tLOW ≥ 33 ns, tHIGH ≥ 41 ns; open-drain tLOW_OD ≥ 200 ns, tHIGH (OD) ≤ 41 ns for legacy-I2C-compatible buses; first broadcast address THIGH_INIT ≥ 200 ns [V Microchip/Intel docs].
- Why the 41–45 ns high limit: I2C devices have a 50 ns spike filter → they ignore I3C traffic [V NXP training].
- At 60 MHz (16.7 ns ticks):
  - OD phase: high 2 ticks = 33 ns (≤ 41 ns ✓), low ≥ 12 ticks = 200 ns ✓.
  - PP phase: high must be ≥ 41 ns → 3 ticks = 50 ns. On a **mixed bus** that is at the edge of the I2C 50 ns spike filter → unsafe. Pad/rise times add more.
  - Decision: support **pure I3C buses only**, reduced rate (e.g. 4 MHz PP = 15 ticks: low 9, high 6).
- Frame: S | 7E (broadcast) W | ACK (OD) | Sr | addr R/W | ACK | data … Data bytes: 8 bits + **T-bit**: on write T = odd parity of the byte; on read T = end-of-data (target drives 1→ more data? : T=1 more, T=0 last; controller may abort by driving Sr during T) [K verify].
- CCCs (after 7E/W): broadcast < 0x80, direct ≥ 0x80. RSTDAA 0x06, ENTDAA 0x07, SETDASA 0x87, SETNEWDA 0x88, ENEC 0x00/0x80, DISEC 0x01/0x81, GETPID 0x8D, GETBCR 0x8E, GETDCR 0x8F.
- ENTDAA (all OD): S 7E/W ACK, CCC 0x07, then repeat: Sr 7E/R → targets send 48-bit PID + BCR + DCR (arbitration, lowest wins) → controller sends 7-bit dynamic address + odd parity → target ACK. End when NACK on 7E/R.
- IBI: target pulls SDA low while bus idle → START, its address arbitrates in header.

## 38 DDC / EDID [K]
- I2C 100 kHz at 5 V (HDMI/DVI/VGA) → level shift. EDID EEPROM 0x50 (A0/A1), E-DDC segment pointer 0x30 (write segment, then read 0x50, no STOP between).
- Base block 128 B: header `00 FF FF FF FF FF FF 00`; 8–9 manufacturer (3×5-bit letters); 10–11 product; 12–15 serial; 16–17 week/year; 18–19 version; 54–125 four 18-byte descriptors (first = preferred timing DTD); 126 extension count; 127 checksum (sum of 128 bytes ≡ 0). HPD pin high when sink present.
- Emulating a monitor (target mode) = I2C target with 256-B table.

## 39 SCCB (OmniVision) [K]
- Like I2C, ≤ 400 kHz, 9th bit = "don't care" (X) instead of ACK; controller drives it high (NA) on reads.
- Write: S | ID(W) X | sub-addr X | data X | P. Read = 2-phase write (S ID(W) X subaddr X P) then 2-phase read (S ID(R) X data NA P). **No repeated start** (use STOP + START).
- OV7670: ID 0x42/0x43; reset reg 0x12 = 0x80.

## 40 MII, 10 Mbit/s mode [K]
- PHY supplies TX_CLK and RX_CLK = 2.5 MHz (24 ticks). Nibbles: TXD[3:0], TX_EN, (TX_ER); RXD[3:0], RX_DV, RX_ER, CRS, COL. Plus MDIO/MDC for management.
- MAC drives TXD/TX_EN on TX_CLK **rising** (PHY samples on next rising); RX valid → sample RXD/RX_DV on RX_CLK rising. Our sync delay 2 ticks ≪ 400 ns period: easy (treat clocks as slow inputs, sample with edge detect).
- Byte order: low nibble first. Preamble nibbles 0x5 × 15 + SFD 0xD (byte 0xD5 → nibbles 5, D). FCS CRC-32 (protocols/00).
- 10 Mbit throughput: 1 nibble per 400 ns → host link can't stream; frame buffer on chip.

## 41 RMII, 10 Mbit/s mode [K]
- Single REF_CLK 50 MHz for TX and RX (from oscillator or PHY). TXD[1:0], TX_EN, RXD[1:0], CRS_DV, (RX_ER).
- 10M: each dibit held for **10 REF_CLK cycles**; sample/drive once per 10 cycles. Dibit order: bits [1:0] of byte first (LSB first).
- CRS_DV: CRS and DV multiplexed; at end of frame toggles at 2-bit boundaries when CRS drops before data ends.
- **Our chip must run synchronous to REF_CLK** (50 MHz clock input instead of 60 MHz) → board/clocking decision; with 60 MHz async sampling of a 50 MHz clock = impossible. Keep as optional (TT clock pin can be fed 50 MHz).
