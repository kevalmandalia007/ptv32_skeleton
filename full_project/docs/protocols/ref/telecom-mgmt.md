# Telecom framing + management buses (IDs 24–34)

## 24 E1 framing (G.704), via LIU (e.g. LIU does HDB3 + clock recovery) [K]
- 2.048 Mbit/s = 29.30 ticks/bit → our side gets NRZ data + recovered clock from LIU (sample on LIU clock edge, synchronised) or we generate TX clock via NCO (jitter ±1 tick = 16.7 ns ≈ 0.034 UI; OK for LIU jitter attenuator).
- Frame 256 bits = 32 timeslots × 8 bits, 8000 frames/s, MSB first per TS.
- TS0 even frames: FAS `x0011011` (bit1 = Si or CRC-4 C-bit). TS0 odd frames: NFAS `x1AS4…S8` (bit2 = 1, bit3 = A remote alarm, bits 4–8 Sa bits).
- CRC-4 multiframe: 16 frames (2 sub-multiframes); CRC-4 poly x^4+x+1 over previous SMF; MFAS `001011` in bit1 of NFAS frames 1,3,5,7,9,11; E-bits in frames 13,15.
- TS16: CAS multiframe (MFAS 0000 in frame 0) or data.
- Sync algorithm: find FAS, confirm NFAS bit2 = 1 next frame, confirm FAS next; loss after 3–4 consecutive FAS errors.
- AIS = all ones. Line code HDB3 (handled by LIU; if not: replace 0000 with 000V / B00V by parity of pulses since last V).

## 25 T1 (DS1) [K]
- 1.544 Mbit/s = 38.86 ticks/bit. Frame 193 bits = F bit + 24 × 8; 8000 frames/s.
- SF/D4: 12-frame superframe; Ft (odd frames) 101010, Fs (even) 001110. Robbed-bit signalling frames 6 and 12.
- ESF: 24-frame; FPS `001011` in frames 4,8,12,16,20,24; CRC-6 (x^6+x+1) bits in frames 2,6,10,14,18,22 over previous ESF; FDL (4 kbit/s) in odd frames.
- Line codes AMI/B8ZS (LIU). Yellow alarm ESF: FDL 0xFF00 pattern [K].

## 26 MDIO Clause 22 [K]
- MDC ≤ 2.5 MHz (period ≥ 400 ns), from MAC/STA. MDIO open-drain-ish (PHY tri-states; 1.5 kΩ pull-up typical).
- Frame: PRE 32×1 | ST 01 | OP 10 read / 01 write | PHYAD 5 | REGAD 5 | TA (write: 10; read: Z0, PHY drives 0) | DATA 16 | idle Z. MSB first.
- STA drives on MDC rising? → Rule: MDIO sampled by PHY on MDC **rising**; STA changes after rising (hold ≥ 10 ns, setup ≥ 10 ns). PHY read data valid 0–300 ns after MDC rising → STA samples just before next rising edge.
- At 2.5 MHz: 24 ticks/bit; sample read data at tick ~22 after rising (300 ns = 18 ticks + sync 2).
- Registers: 0 BMCR (bit15 reset, 12 AN enable, 9 restart AN, 13/6 speed, 8 duplex), 1 BMSR (bit2 link, 5 AN complete), 2–3 PHY ID, 4 ANAR, 5 ANLPAR, 13/14 MMD access (C45 via C22).

## 27 MDIO Clause 45 [K]
- ST 00. OP 00 address, 01 write, 11 read, 10 post-read-increment-address. PRTAD 5 | DEVAD 5 (1 PMA/PMD, 3 PCS, 7 AN, 30–31 vendor) | TA | 16-bit address or data.
- Two frames per access (address, then read/write).

## 28 SFF-8472 (SFP/SFP+), I2C 100 kHz (400 k optional) [K]
- A0h (7-bit 0x50): 0 identifier (0x03 SFP); 1 ext id; 2 connector; 3–10 compliance; 12 nominal rate (×100 Mbd); 20–35 vendor name (ASCII); 37–39 OUI; 40–55 PN; 56–59 rev; 60–61 wavelength; 63 CC_BASE (sum of 0–62 mod 256); 64–65 options; 68–83 SN; 84–91 date code YYMMDDLL; 92 diagnostic monitoring type (bit6 DDM implemented, bit5 internally calibrated, bit4 externally calibrated, bit2 address change required); 93 enhanced options; 94 SFF-8472 compliance; 95 CC_EXT (sum 64–94).
- A2h (0x51): 0–39 alarm/warning thresholds; 56–91 external calibration constants (floats); 95 CC_DMI; 96–97 temperature (signed, 1/256 °C); 98–99 Vcc (100 µV LSB); 100–101 TX bias (2 µA); 102–103 TX power (0.1 µW); 104–105 RX power (0.1 µW); 110 status/control (bit7 TX_DISABLE state, bit6 soft TX disable, bit1 RX_LOS, bit0 data ready bar); 112–113 alarm flags; 116–117 warning flags; 127 page select (optional); 128–247 user EEPROM.
- dBm = 10·log10(µW/1000).

## 29 SFF-8636 (QSFP+/QSFP28) [K]
- Single address 0x50, 128-byte lower page + paged upper (byte 127 = page select).
- Lower: 0 identifier (0x0C QSFP, 0x0D QSFP+, 0x11 QSFP28); 1–2 status (byte 2 bit0 data_not_ready, bit2 flat mem); 3–21 interrupt flags (LOS, fault, alarms); 22–23 temperature; 26–27 Vcc; 34–41 RX power ch1–4 (0.1 µW); 42–49 TX bias; 50–57 TX power; 86 TX disable (bits 3–0); 93 power control (bit0 power override, bit1 power set/LPMode); 119–122 password; 127 page.
- Upper page 00h: 128 identifier; 148–163 vendor name; 165–167 OUI; 168–183 PN; 184–185 rev; 191 CC_BASE; 196–211 SN; 212–219 date; 223 CC_EXT.

## 30 CMIS (QSFP-DD/OSFP), CMIS 4/5 [K — verify byte map]
- Address 0x50; lower 0–127 + banked/paged upper (126 bank, 127 page).
- 0 identifier (0x18 QSFP-DD, 0x19 OSFP); 1 revision; 2 memory model / flat; 3 module state bits 3:1 (1 LowPwr, 2 PwrUp, 3 Ready, 4 PwrDn, 5 Fault); 8–13 module flags; 14–15 temperature; 16–17 Vcc; 26 module global controls (LowPwr request sw); 85 media type; 86+ application advertising.
- Page 00h: 129–144 vendor name, 145–147 OUI, 148–163 PN, 164–165 rev, 166–181 SN, 182–189 date. Pages 10h (lane control: DataPathDeinit, TX disable), 11h (lane status/flags, per-lane monitors).
- Module state machine and DataPath state machine (host drives via page 10h). Writes may need ≥ several ms settle; poll.

## 31 Optic module control pins [K]
| Module | Pins (logic level, 3.3 V) |
|---|---|
| SFP/SFP+ | TX_DISABLE (in to module; high/open = disabled, pulled up in module), TX_FAULT (OC out), LOS (OC out), MOD_ABS (grounded in module → present = low), RS0/RS1 rate select |
| QSFP | ModSelL (low = respond to I2C), ResetL (low ≥ 10 µs), LPMode, ModPrsL (low = present), IntL (OC, low = interrupt) |
| QSFP-DD | as QSFP + InitMode |
| OSFP | LPWn/PRSn and INT/RSTn are multi-level analog pins (needs resistors/ADC) |
- Engine: GPIO + edge capture + debounce; interrupts to host.

## 32 SMBus 3.x [K]
- Classes: 100 kHz, 400 kHz, 1 MHz. Min clock 10 kHz (SMBus 2.0); clock low timeout **tTIMEOUT 25–35 ms** → device resets interface; tLOW:SEXT 25 ms cumulative target stretch per message; tLOW:MEXT 10 ms per byte (controller); bus idle tHIGH > 50 µs.
- PEC: CRC-8 poly 0x07 init 0 over all bytes incl. address bytes (with R/W) [V CRC-8/SMBUS check 0xF4].
- Protocols: Quick Command; Send Byte; Receive Byte; Write Byte/Word; Read Byte/Word (Sr between); Process Call; Block Write/Read (count byte, ≤ 32 B in 2.0, ≤ 255 in 3.0); Block Write-Block Read Process Call; Host Notify (to 0x08).
- SMBALERT# (OC, active low) → controller reads Alert Response Address 0x0C; responding device returns its address (lowest wins by arbitration).
- Reserved: 0x08 host, 0x0C ARA, 0x61 default device address (ARP).

## 33 PMBus 1.3 (on SMBus) [K]
- Commands: 0x00 PAGE, 0x01 OPERATION (0x80 on), 0x02 ON_OFF_CONFIG, 0x03 CLEAR_FAULTS, 0x10 WRITE_PROTECT, 0x19 CAPABILITY, 0x20 VOUT_MODE, 0x21 VOUT_COMMAND, 0x78 STATUS_BYTE, 0x79 STATUS_WORD, 0x7A STATUS_VOUT, 0x7B STATUS_IOUT, 0x7D STATUS_TEMPERATURE, 0x88 READ_VIN, 0x89 READ_IIN, 0x8B READ_VOUT, 0x8C READ_IOUT, 0x8D READ_TEMPERATURE_1, 0x96 READ_POUT, 0x98 PMBUS_REVISION, 0x99 MFR_ID.
- LINEAR11: [15:11] signed exponent N, [10:0] signed mantissa Y → X = Y·2^N. LINEAR16 (VOUT): 16-bit unsigned mantissa, exponent from VOUT_MODE[4:0] (signed).
- PEC optional, controlled by device; CONTROL pin; SMBALERT#.

## 34 IPMB (I2C, 100 kHz multi-controller, all writes) [K]
- Request: rsSA | netFn(6)/rsLUN(2) | chk1 | rqSA | rqSeq(6)/rqLUN(2) | cmd | data | chk2. Response: rqSA | netFn+1 / rqLUN | chk1 | rsSA | rqSeq/rsLUN | cmd | completion code | data | chk2.
- Checksums: 2's complement so sum of covered bytes (incl. checksum) = 0 mod 256. chk1 over first 2 bytes; chk2 over rqSA … data.
- Each node is both controller (to send) and target (to receive). Example: Get Device ID netFn App 0x06, cmd 0x01.
