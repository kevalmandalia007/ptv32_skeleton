# Final review before the freeze (28 Dec 2026)

**Added 29 Dec: the official layout passes in two versions, with 31,782 (v1) and 31,689 cells (v2) before fill; this review estimated 29,293. Still under 32K, but with no room for more logic. All numbers: design/versions.md.** The numbers in section 1 are the estimates of 28 Dec.

**Result: the chip does what the architecture promises, sits under 32K cells, and all 134 catalogue protocols have a program that ran on the final RTL behind four host wires.** Every one of the 28 families and every ID is covered; a few IDs with the same signals share a test (MDIO 22/45, the time codes, IRIG, USB host/device). "Ran" means: real top level, 60 MHz, 64-word programs (or one borrowed memory), 2-word FIFOs, the 20 protocol pads, a host with a 15 MHz link; the partner is a model in Python or one of our own programs. It does not mean a real device: that starts with the FPGA. **Largest gap: USB low speed (6, 7) ran as single packets in both directions, not as a device that answers a token in time.**

## 1. Cells
| | Before the review | Final |
|---|---|---|
| Synthesis, LibreLane's own script | 358,960 um2 | 359,714 um2, 84 clock gates |
| **Placed with clock tree, buffers, hold cells and 8 SRAM macros** | 33,191 cells | **29,293 cells** (pessimistic run: 29,581) |
| Area placed | 470,017 um2 | 458,463 um2 |
| Setup, slow corner, global routes | +3.4 ns | +4.2 ns (pessimistic wires and 5 % derate: +3.4) |
| Hold, fast corner, global routes | +0.04 ns | +0.06 ns (pessimistic +0.06) |
| Planned routing overflow | 0 | 0, Metal3 39 % |

The old figure was a mistake in my study script: it forbade the delay cells that the official flow uses for hold repair, so the tool chained ordinary buffers. No function was removed. These are estimates with workspace tools; the official run decides (about 2,700 cells of room).

## 2. Promises against the chip
| Promise (architecture v1 with amendments A1-A21) | State | Evidence |
|---|---|---|
| 4 equal engines, ISA v1.3, 64 x 32 SRAM each, borrowing to 128 words | kept | lock-step, formal proofs; the longest program is 123 words (CAN FD) |
| 20 protocol pads, any engine reads any pad, open drain, filter on uio | kept | mapping proven, tests with FILTER=1 |
| Host: 4 wires, 15 MHz read and write, load / start one engine while others run, interrupt causes | kept | host/README.md; all memories load in 0.55 ms |
| SPI controller 15 MHz, modes 0-3 | kept, now shown for all modes | cat 2 |
| SPI target 5-7 MHz, modes 0-3 | kept | spi, cat 3 |
| UART full duplex on one engine to 1 Mbaud | kept; behind the host next to three other protocols 460,800 in all mixes, 921,600 in 4 of 5 | uart, multi.py |
| I2C 100 k / 400 k / 1 M / 3.4 M, both roles, arbitration, stretching, timeout | kept | i2c, i2c_hs, cat 28-39 |
| CAN 1 Mbit/s, CAN FD 2 Mbit/s, 10BASE-T; USB low speed | kept; USB: packets only | can, canfd, usb_ls, eth10 |
| Reply without the host (ACK, preloaded, tables) | kept; not shown for USB | can, joybus, nes, m1553 |
| Time stamps of 1 clock, 48-bit time base | kept | pps, cat 22 (50 ppm measured as 50.0) |
| Own clock can pause | **was broken for SD / eMMC read programs at 15 MHz, repaired at 10 MHz** | sd4, emmc8, cat 48, 49 |
| Helper pool, captures, compares, READ_MEM, READ_CFG, per-pad inversion | left out on purpose (A11, A18, A19); no protocol here needs them | table below |

## 3. Found and repaired in this review
| What | Repair |
|---|---|
| Clash bit after an illegal word (D75) | two gates in ptv_mempair.v, proven; the exception in the comparison is gone |
| sd4_rd sampled one period late and lost data when the host paused | samples inside the same period, 6 clocks per bit (10 MHz) |
| i3c_tgt made a false START when the controller paused in the ACK bit | direction before drive mode |
| dht could take the line as released too early | waits for the released line |
| A SPI loop that shifts out before it samples loses a bit when the host is late | new `spi_any`: waits before the clock edge |
Three old tests still fail behind the host (sd, quadrature, dvp) because they expect a host without any delay; cat 47, 97 and 134 replace them.

## 4. Limits
- **USB low speed is a stretch goal of the competition and only its packets are shown.** Missing: one program that compares the token, sends DATA / NAK / ACK within 7.5 bit times (300 clocks) and checks CRC-16. Room: up to 128 words with a borrowed memory. First job of build 5.
- **Time scaling:** slow protocols ran faster than real (column "conditions"; the engine test nec too, 1:20); on the chip only the divider changes.
- **The host does part of the work:** frame search, bit stuffing and CRC of T1 and HDLC, 4b5b and CRC-32 of USB PD, S/PDIF and IR decoding from time stamps, address filters of field buses.
- **Entry sequences** of cJTAG and Spy-Bi-Wire were not run, only the packets after them. eMMC / SD: 1-bit writes, 4-bit reads; no 4-bit write.
- Quadrature: A and B, not the Z pulse. J1850: sending and receiving, no arbitration test. ISO 7816: error signal and T=1 not run.
- **Camera:** 1.2 MHz pixel clock without pause; 6 MHz only in lines of up to 256 bytes that go through a memory. Partner-timed streams above about 10 Mbit/s cannot reach the host continuously.
- SPI target: 2 words of buffer; with one word per byte the host needs about 6 us between bytes (use 32-bit words).
- Engine slots count both sides if a test uses our program for both roles on one chip.
- No pad delays, no real devices, no FPGA yet.

## 5. All 134
Tests "cat N": `chip/sim/catalogue.py`; other names: `sim/regress.py`, `risk.py`, `families.py`, run through `chip/sim/lockhost.py`. Run again: `pypy3 chip/sim/catalogue.py [ID ...]`. Table: `chip/sim/coverage.py`.

| ID | Protocol | Family | Test | Engine slots | Longest program, words | Conditions of the test |
|---|---|---|---|---|---|---|
| 1 | UART (8N1, parity, 1–2 stop) | F2 | uart | 1 | 22 |  |
| 2 | SPI controller, modes 0–3 | F1 | cat 2 | 1 | 33 | all four modes, full duplex: 15 MHz with spi_any, 7.5 MHz with seq |
| 3 | SPI target, modes 0–3 | F20 | cat 3 | 1 | 16 | all four modes at 5 MHz against a controller with ideal timing, two selections, 13 us between bytes (one word per byte) |
| 4 | I2C controller (100 / 400 kHz) | F3 | i2c | 1 | 40 |  |
| 5 | I2C target | F3 | i2c | 1 | 40 |  |
| 6 | USB low-speed device | F8 | usb_ls usb_ls_rx | 1 | 30 | packets only, sent and received; the answer to a token within 7.5 bit times is not run |
| 7 | USB low-speed host | F8 | usb_ls usb_ls_rx | 1 | 30 | packets only, as 6 |
| 8 | 10BASE-T Ethernet | F21 | eth10 | 2 | 31 |  |
| 9 | JTAG (IEEE 1149.1) | F1 | jtag | 2 | 73 |  |
| 10 | ARM SWD | F1 | swd | 2 | 99 |  |
| 11 | PS/2 keyboard / mouse | F4 | ps2 | 1 | 52 |  |
| 12 | CAN 2.0A/B | F8 | can | 2 | 90 |  |
| 13 | 1PPS output + edge timestamping | F5 | pps | 1 | 9 |  |
| 14 | IRIG-B DCLS (B00x) | F6 | irig | 1 | 10 |  |
| 15 | IRIG-A DCLS | F6 | irig | 1 | 10 |  |
| 16 | IRIG-G DCLS | F6 | irig | 1 | 10 |  |
| 17 | NMEA-0183 time of day (ZDA/RMC, OCP $GxUTC) | F2 | cat 17 | 2 | 13 | slowest part 20 times faster than real time |
| 18 | ToD messages (ITU-T G.8271 / CCSA style) | F2 | cat 18 | 2 | 13 | slowest part 10 times faster than real time |
| 19 | DCF77 time code (demodulated) | F6 | cat 19 | 3 | 7 | time scaled 1:2000, one minute of each code |
| 20 | WWVB time code (demodulated) | F6 | cat 20 | 3 | 7 | time scaled 1:2000, one minute of each code |
| 21 | MSF / JJY time codes (demodulated) | F6 | cat 21 | 3 | 7 | time scaled 1:2000, one minute of each code |
| 22 | 10 MHz reference monitor (frequency/phase) | F5 | cat 22 | 1 | 6 | 10 MHz + 50 ppm: time stamp of every 1000th edge |
| 23 | PPS-to-PPS interval / drift logger | F5 | cat 23 | 2 | 6 | time scaled 1:1000 |
| 24 | E1 framing (2.048 Mbit/s, via LIU) | F7 | e1 | 1 | 26 |  |
| 25 | T1 framing (1.544 Mbit/s, via LIU) | F7 | cat 25 | 1 | 3 | raw bit stream both ways on the clock of the line unit; frame search and CRC-6 in the host, as for E1 |
| 26 | MDIO Clause 22 | F1 | cat 26 | 1 | 33 | 2.5 MHz; clause 22 write and read, clause 45 address, write and read |
| 27 | MDIO Clause 45 | F1 | cat 27 | 1 | 33 | 2.5 MHz; clause 22 write and read, clause 45 address, write and read |
| 28 | SFP/SFP+ management (SFF-8472) | F3 | cat 28 | 1 | 40 |  |
| 29 | QSFP management (SFF-8636) | F3 | cat 29 | 1 | 40 |  |
| 30 | CMIS (QSFP-DD / OSFP) | F3 | cat 30 | 1 | 40 |  |
| 31 | Optic module control pins (TX_DISABLE, LOS, MOD_ABS, RESET, LPMODE, INT) | F5 | cat 31 | 3 | 7 | TX_DISABLE pulse out; LOS and MOD_ABS edges logged with time |
| 32 | SMBus (PEC, ALERT, timeouts) | F3 | cat 32 | 2 | 40 |  |
| 33 | PMBus 1.3 | F3 | cat 33 | 1 | 40 |  |
| 34 | IPMB | F3 | cat 34 | 1 | 34 |  |
| 35 | I2C Fast-mode Plus (1 MHz) | F3 | cat 35 | 1 | 40 |  |
| 36 | I2C High-speed mode (3.4 MHz) | F3 | i2c_hs | 1 | 40 |  |
| 37 | I3C SDR (reduced clock) | F3 | cat 37 | 1 | 51 | controller against an independent target, 4 MHz |
| 38 | DDC / EDID | F3 | cat 38 | 1 | 40 |  |
| 39 | SCCB (camera control) | F3 | cat 39 | 1 | 40 |  |
| 40 | MII (10 Mbit/s mode) to external PHY | F7 | mii | 1 | 23 |  |
| 41 | RMII (10 Mbit/s mode) to external PHY | F7 | rmii_rx | 1 | 14 |  |
| 42 | AMD/Xilinx slave-serial configuration | F1 | cat 42 | 1 | 33 |  |
| 43 | Intel passive-serial configuration | F1 | cat 43 | 1 | 33 |  |
| 44 | Lattice sysCONFIG slave SPI | F1 | cat 44 | 1 | 33 |  |
| 45 | SPI NOR flash | F1 | cat 45 | 1 | 33 | 10 MHz with return path; write at up to 15 MHz |
| 46 | Dual / Quad-SPI flash | F1 | cat 46 | 1 | 23 | quad output read 6Bh, quad I/O read EBh, quad page program 32h, 10 MHz |
| 47 | SD card, SPI mode | F1 | cat 47 | 1 | 62 | sd_host against an independent card: CMD0, CMD8 with CRC-7, block read with CRC-16 checked by the engine |
| 48 | SD card, native 1-bit / 4-bit | F4 | cat 48 | 1 | 33 | 10 MHz: commands with CRC-7, 4-bit block read with CRC-16 per line, 1-bit block write |
| 49 | eMMC legacy 1-bit (reduced clock) | F4 | cat 49 | 1 | 33 | 10 MHz, 1 bit: commands, block read and write with CRC |
| 50 | cJTAG (IEEE 1149.7, 2-wire) | F1 | cat 50 | 1 | 13 | OScan1 packets after the activation sequence, 5 MHz TCKC |
| 51 | SWO trace capture (UART / Manchester) | F2 | cat 51 | 2 | 13 | NRZ (UART) encoding at 2 Mbit/s |
| 52 | TI Spy-Bi-Wire | F1 | cat 52 | 1 | 13 | TMS / TDI / TDO slots at 1 MHz, after the entry sequence |
| 53 | AVR ISP (SPI programming) | F1 | cat 53 | 1 | 33 |  |
| 54 | AVR UPDI | F4 | cat 54 | 2 | 13 |  |
| 55 | Atmel PDI | F1 | cat 55 | 1 | 33 |  |
| 56 | debugWIRE | F4 | cat 56 | 2 | 13 | slowest part 2 times faster than real time |
| 57 | PIC ICSP | F1 | cat 57 | 1 | 33 |  |
| 58 | Logic analyser / sniffer (8 channels) | F15 | logic_analyser | 3 | 11 |  |
| 59 | Pattern generator / replay | F10 | pattern_gen | 3 | 5 |  |
| 60 | PWM generation + frequency / period counter | F5 | cat 60 | 3 | 7 |  |
| 61 | 4-wire fan PWM (25 kHz) + tachometer | F5 | cat 61 | 2 | 7 | 25 kHz PWM and tachometer |
| 62 | 1-Wire (standard speed) | F16 | onewire | 1 | 44 |  |
| 63 | 1-Wire overdrive | F16 | cat 63 | 1 | 30 |  |
| 64 | RS-232 | F2 | cat 64 | 2 | 13 | slowest part 5 times faster than real time |
| 65 | RS-422 | F2 | cat 65 | 2 | 13 |  |
| 66 | RS-485 (half-duplex) | F2 | cat 66 | 2 | 13 | slowest part 10 times faster than real time |
| 67 | LIN | F2 | cat 67 | 2 | 13 | slowest part 5 times faster than real time |
| 68 | DMX512 / RDM | F2 | cat 68 | 2 | 13 |  |
| 69 | MIDI | F2 | cat 69 | 2 | 13 | slowest part 4 times faster than real time |
| 70 | Modbus RTU | F2 | cat 70 | 2 | 13 | slowest part 10 times faster than real time |
| 71 | Modbus ASCII | F2 | cat 71 | 2 | 13 | slowest part 5 times faster than real time |
| 72 | BACnet MS/TP | F2 | cat 72 | 2 | 13 |  |
| 73 | OSDP (access control) | F2 | cat 73 | 2 | 13 | slowest part 10 times faster than real time |
| 74 | IrDA SIR | F2 | cat 74 | 2 | 12 |  |
| 75 | ISO 7816-3 smart card (T=0 / T=1) | F4 | cat 75 | 3 | 13 | card clock 3.57 MHz real, bits 20 times faster; ATR, command, answer |
| 76 | S.BUS (RC receivers) | F2 | cat 76 | 2 | 13 |  |
| 77 | SDI-12 | F4 | cat 77 | 2 | 13 | slowest part 100 times faster than real time |
| 78 | J1708 / J1587 | F2 | cat 78 | 2 | 13 | 10 times faster; two nodes start together, both outcomes |
| 79 | K-Line (ISO 9141 / 14230) | F4 | cat 79 | 2 | 13 | 25 times faster; fast init pattern, request, answer |
| 80 | KNX TP1 | F2 | cat 80 | 2 | 12 | 10 times faster; logic side of the transceiver, 35 us pulse = 0 |
| 81 | M-Bus (meter bus) | F2 | cat 81 | 2 | 13 | slowest part 50 times faster than real time |
| 82 | HART (via modem IC) | F2 | cat 82 | 2 | 13 | slowest part 100 times faster than real time |
| 83 | IO-Link (COM3) | F2 | cat 83 | 2 | 13 |  |
| 84 | Profibus DP (1.5 Mbit/s) | F2 | cat 84 | 2 | 13 |  |
| 85 | PPP in HDLC-like framing (async) | F2 | cat 85 | 2 | 13 |  |
| 86 | HDLC / SDLC (synchronous) | F7 | cat 86 | 1 | 3 | 1 Mbit/s; flags, zero insertion and CRC-16 in the host |
| 87 | Wiegand | F17 | wiegand | 1 | 18 | time scaled 1:20 |
| 88 | WS2812B / SK6812 LEDs | F11 | ws2812 | 1 | 11 |  |
| 89 | WS2811 LEDs (400 kHz) | F11 | cat 89 | 1 | 4 | 400 kHz |
| 90 | APA102 / SK9822 LEDs | F22 | cat 90 | 1 | 33 |  |
| 91 | HUB75 RGB LED matrix | F10 | hub75 | 1 | 7 |  |
| 92 | DHT11 / DHT22 sensors | F23 | dht22 | 1 | 23 |  |
| 93 | HX711 load-cell ADC | F1 | cat 93 | 1 | 33 |  |
| 94 | TM1637 / TM1638 display drivers | F1 | cat 94 | 1 | 33 | TM1637 with ACK, TM1638 with key scan |
| 95 | 74HC595 / 74HC165 shift-register expanders | F1 | cat 95 | 1 | 33 |  |
| 96 | HC-SR04 ultrasonic ranging | F5 | cat 96 | 2 | 7 |  |
| 97 | Quadrature encoder (A/B/Z) | F24 | cat 97 | 1 | 32 | 5 MHz edges |
| 98 | Step / direction motion control | F18 | stepper | 1 | 5 |  |
| 99 | RC servo PWM | F18 | servo | 1 | 7 |  |
| 100 | RC PPM | F5 | cat 100 | 2 | 7 | time scaled 1:10 |
| 101 | DShot600 (ESC) | F25 | dshot | 1 | 11 |  |
| 102 | NMRA DCC (model railway) | F11 | dcc | 1 | 9 |  |
| 103 | SENT (SAE J2716) | F6 | sent | 1 | 27 |  |
| 104 | PSI5 | F12 | cat 104 | 2 | 17 | 125 kbit/s data; the sync pulse is a timed pulse |
| 105 | J1850 VPW | F13 | cat 105 | 2 | 7 | transmit and receive; the bus level is not checked bit by bit against other senders |
| 106 | J1850 PWM | F13 | cat 106 | 2 | 7 |  |
| 107 | CAN FD (2 Mbit/s data phase) | F8 | canfd canfd_rx | 2 | 123 |  |
| 108 | DALI / DALI-2 | F26 | dali | 2 | 15 |  |
| 109 | ARINC 429 | F17 | arinc429 | 1 | 18 |  |
| 110 | MIL-STD-1553B | F19 | m1553 | 2 | 50 |  |
| 111 | BiSS-C encoders | F1 | biss | 1 | 21 |  |
| 112 | SSI absolute encoders | F1 | cat 112 | 1 | 33 | 13 + 12 bits, 1.5 MHz and 100 kHz |
| 113 | EnDat 2.2 (reduced clock) | F1 | endat | 1 | 22 |  |
| 114 | Tamagawa T-format | F2 | cat 114 | 2 | 13 |  |
| 115 | USB Power Delivery BMC (CC line) | F19 | cat 115 | 2 | 20 | 300 kbit/s, both directions; 4b5b and CRC-32 in the host |
| 116 | IR remote: NEC | F9 | nec | 1 | 30 | time scaled 1:20 |
| 117 | IR remote: RC-5 | F9 | cat 117 | 2 | 7 | time scaled 1:10 |
| 118 | IR remote: RC-6 | F9 | cat 118 | 2 | 7 | time scaled 1:10 |
| 119 | IR remote: Sony SIRC | F9 | cat 119 | 2 | 7 | time scaled 1:10 |
| 120 | 433 MHz OOK remotes (EV1527 / PT2262) | F6 | cat 120 | 2 | 7 |  |
| 121 | HDMI-CEC | F13 | cec | 1 | 33 |  |
| 122 | Apple Desktop Bus (ADB) | F4 | cat 122 | 2 | 7 |  |
| 123 | NES / SNES controllers | F1 | cat 123 | 1 | 33 |  |
| 124 | N64 / GameCube Joybus | F27 | joybus | 1 | 27 |  |
| 125 | I2S audio | F1 | cat 125 | 1 | 9 | controller, 48 kHz, 2 x 32 bits, both channels |
| 126 | TDM audio (4 channels) | F1 | tdm | 1 | 6 |  |
| 127 | PDM microphones | F28 | pdm | 1 | 2 |  |
| 128 | S/PDIF (32 kHz, biphase-mark) | F12 | spdif_rx | 1 | 32 |  |
| 129 | AES3 (32 kHz) | F12 | cat 129 | 1 | 1 | transmitter at 32 kHz with preambles; receiver: test spdif_rx |
| 130 | HD44780 character LCD (4/8-bit) | F14 | hd44780 | 1 | 20 |  |
| 131 | 8080 / 6800 parallel LCD bus | F14 | i8080 | 1 | 2 |  |
| 132 | IEEE 1284 parallel port (compatibility mode) | F14 | ieee1284 | 1 | 8 |  |
| 133 | VGA (640×480 timing, low horizontal resolution) | F10 | vga | 1 | 39 |  |
| 134 | Parallel camera (DVP, slow PCLK) | F15 | cat 134 | 3 | 11 | 1.2 MHz pixel clock without pause (one endless read transaction); 6 MHz with a line buffer in the memory of an engine pair |

134 protocols, 28 families: F1 (25), F2 (24), F3 (13), F4 (9), F5 (8), F6 (8), F7 (5), F8 (4), F9 (4), F10 (3), F11 (3), F12 (3), F13 (3), F14 (3), F15 (2), F16 (2), F17 (2), F18 (2), F19 (2), F20 (1), F21 (1), F22 (1), F23 (1), F24 (1), F25 (1), F26 (1), F27 (1), F28 (1)
