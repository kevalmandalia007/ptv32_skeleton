# protocols/ref — implementation reference (working notes for Claude)

Dense notes for writing RTL, engine programs and testbenches. Not for presentation.
Batch-1 deep dossiers: protocols/00–09. This folder covers catalogue IDs 13–134 (134 protocols after full GPIB was removed on 10 Dec for exceeding the pin budget; see pin-fit.md).

Tags: [V] = verified this session (source seen or computed against a known vector).
[K] = from memory/standard practice; check vs datasheet/spec before RTL freeze.
Clock: 60 MHz, 1 tick = 16.667 ns. Input path: 2-flop sync (2 ticks) + pad ≈ 5 ns.

## Files
| File | Catalogue IDs |
|---|---|
| timing.md | 13–23 (PPS, IRIG A/B/G, NMEA, ToD, DCF77/WWVB/MSF/JJY, 10 MHz, PPS logger) |
| telecom-mgmt.md | 24–34 (E1/T1, MDIO C22/C45, SFF-8472/8636/CMIS, module pins, SMBus/PMBus/IPMB) |
| two-wire-eth.md | 35–41 (I2C Fm+/Hs, I3C, DDC/EDID, SCCB, MII/RMII 10M) |
| prog-storage-debug.md | 42–57 (FPGA config, SPI/QSPI flash, SD, eMMC, cJTAG, SWO, SBW, AVR ISP/UPDI/PDI/dW, PIC ICSP) |
| async-family.md | 62–87 (1-Wire, RS-232/422/485, LIN, DMX/RDM, MIDI, Modbus, MS/TP, OSDP, IrDA, ISO7816, S.BUS, SDI-12, J1708, K-Line, KNX, M-Bus, HART, IO-Link, Profibus, PPP, HDLC, Wiegand) |
| pulse-family.md | 88–106, 115–124 (LEDs, sensors, displays, shift regs, motion/hobby, DShot, DCC, SENT, PSI5, J1850, USB-PD, IR, OOK, CEC, ADB, game pads) |
| fieldbus-encoders.md | 107–114 (CAN FD, DALI, ARINC 429, 1553B, BiSS-C, SSI, EnDat, T-format) |
| audio-video-parallel.md | 58–61, 125–134 (LA/pattern/PWM/fan, I2S/TDM/PDM/S-PDIF/AES3, HD44780, 8080/6800, 1284, VGA, DVP) |
| pin-fit.md / pinfit.py | Pin budget check by direction for all protocols |
| checks2.py | Verification script (CRCs, checksums, ticks) |

## Verified check values (checks2.py, 10 Dec 2026)
| Item | Params | Result |
|---|---|---|
| 1-Wire CRC-8/MAXIM | poly 0x31, init 0, refin/out, xor 0 | "123456789" → 0xA1 ✓ |
| J1850 CRC-8/SAE | poly 0x1D, init 0xFF, no refl, xor 0xFF | 0x4B ✓ |
| OSDP CRC-16 | poly 0x1021, init 0x1D0F, no refl, xor 0 (=AUG-CCITT), sent LSB byte first | POLL `53 05 08 00 04 60` → `BC 89` ✓ (matches osdp crate test) |
| CCSA/China-Mobile ToD FCS | CRC-8 poly 0x31, init 0xFF, refin/out, xor 0, over header+length+payload | both Calnex examples (0x17, 0xF7) ✓ |
| IO-Link CKT/CKS | XOR all octets (checksum bits = 0) with seed 0x52 → 8→6 compression: D5=d7^d5^d3^d1, D4=d6^d4^d2^d0, D3=d7^d6, D2=d5^d4, D1=d3^d2, D0=d1^d0 | MC A2/CKT 00 ✓; device reply `40 6D` ✓ (real capture) |
| LIN PID | P0=ID0^ID1^ID2^ID4, P1=¬(ID1^ID3^ID4^ID5) | 0x3C→0x3C, 0x3D→0x7D, 0x10→0x50 ✓ |
| BACnet MS/TP header CRC | x^8+x^7+1; Annex-G style code = CRC-8 poly 0x81 refl, init FF, xor FF | token DA 0x10 SA 0x05 → 0x8C (computed; cross-check Annex G) |

## Ticks per bit (computed)
I2C Hs 3.4M 17.65 · I3C 4M 15 · MDIO 2.5M 24 · E1 29.30 · T1 38.86 · Profibus 1.5M 40 · CAN FD 2M 30 · 1553 1M 60 (half 30) · T-format 2.5M 24 · WS2812 75 · DShot600 100 · S/PDIF 32k cell 14.65 · I2S 48k×64 19.53 · USB-PD 200 · IRIG-G 6000 · VGA pixel 2.38 (→ low horizontal res only).
Non-integer rates → NCO (32-bit phase accumulator), ±1 tick edge jitter.

## Cross-cutting conclusions
- Hardware helpers needed by many families: programmable CRC (width ≤ 32, refin/refout), line coder (NRZI/stuff, Manchester, biphase-mark, 4b5b), NCO, timestamp capture, open-drain pins, timeout counter.
- Anything ≥ 5 MHz with an external clock in target mode (SPI target, SD as card, I3C target) is marginal: 2-tick input sync.
- Analogue/high-voltage PHYs (CAN, RS-485, LIN, 1553, ARINC, KNX, M-Bus, IO-Link, DALI, HART, CEC 5 V tolerance, PS/2 5 V, USB-PD CC, E1/T1 LIU, Ethernet magnetics) go on Pmods; our side is always logic-level.
