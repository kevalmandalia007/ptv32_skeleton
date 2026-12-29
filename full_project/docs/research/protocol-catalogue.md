# Protocol Catalogue — 45 protocols for the emulator, with HFT relevance (10 Dec 2026)

Assumptions: 60 MHz engine clock (16.7 ns tick), 24 digital pins at 3.3 V, no analog pads (transceivers / PHYs / level shifters on a Pmod), ~2-tick input-synchroniser latency, I/O toggle limit ~66 MHz (estimate).

Legend
- **Cycles/bit** = 60 MHz ÷ bit (or symbol) rate, at the rate shown.
- **Fit**: ✅ comfortable (≥ 30 cycles/bit, simple framing) · ⚠️ tight or complex (timing < 30 cycles/bit, turnaround, rate switching, heavy framing) · 🔌 needs external transceiver/PHY on a Pmod.
- **HFT**: ★★★ used directly in trading infrastructure (timing, NIC/optics/PHY management, FPGA card bring-up) · ★★ datacenter/lab operations (power, cooling, debug) · ★ flexibility demonstration only.
- Rates marked (std) are from standards verified on 10 Dec; others are common typical values.

## A. Timing and synchronisation (the HFT core)

| # | Protocol | Rate → cycles/bit | Pins / external | Fit | HFT | Why it matters / what it stresses |
|---|---|---|---|---|---|---|
| 1 | 1PPS generate + timestamp capture | 1 Hz pulse; edge resolution 1 tick = 16.7 ns | 1 (+ buffer for 50 Ω) | ✅ | ★★★ | Grandmasters, Time Cards, NIC PPS in/out; MiFID II RTS 25 needs ≤100 µs to UTC, 1 µs granularity. Stresses: timestamp capture register |
| 2 | IRIG-B DCLS (B00x) | 100 bits/s (std), pulses 2/5/8 ms → 0.6 M cycles/bit | 1 (RS-422 buffer optional) | ✅ | ★★★ | Time distribution to trading/server racks; Time Card I/O. Stresses: long pulse widths (timer/loop) |
| 3 | NMEA-0183 ToD over UART (ZDA/RMC, OCP `$GxUTC`) | 9600–115200 baud → 6250–521 | 1–2 | ✅ | ★★★ | Time-of-day paired with PPS from GNSS receivers |
| 4 | DCF77 time code (demodulated) | 1 bit/s, 100/200 ms pulses | 1 | ✅ | ★★ | Supported by OCP Time Card I/O |

## B. Network hardware management (NICs, PHYs, optics, power)

| # | Protocol | Rate → cycles/bit | Pins / external | Fit | HFT | Notes / stresses |
|---|---|---|---|---|---|---|
| 5 | MDIO Clause 22 | MDC ≤ 2.5 MHz (std) → ≥ 24 | 2 (MDIO open-drain-like + pull-up) | ✅ | ★★★ | PHY register config/status; read needs bus turnaround |
| 6 | MDIO Clause 45 | same; 64-bit frames (32-bit preamble) | 2 | ✅ | ★★★ | 10G+ PHYs and retimers on FPGA NICs |
| 7 | SFP/SFP+ management (SFF-8472, I2C A0h/A2h) | 100–400 kHz → 600–150 | 2 + pull-ups | ✅ | ★★★ | Optic ID, DDM: Tx/Rx power, temperature, bias |
| 8 | QSFP / QSFP-DD management (SFF-8636, CMIS) | 100 kHz–1 MHz → 600–60 | 2 + pull-ups | ✅ | ★★★ | Paged memory maps, module state machine |
| 9 | Module low-speed control (TX_DISABLE, LOS, MOD_ABS, RESET, LPMODE, INT) | GPIO sequencing | 3–6 | ✅ | ★★★ | Hot-plug and fault handling sequences |
| 10 | PMBus | 100 kHz / 400 kHz / 1 MHz → 600–60 | 2 (+ ALERT) | ✅ | ★★ | Power-rail telemetry on FPGA cards/servers; PEC = CRC-8 |
| 11 | SMBus (incl. PEC, ALERT, timeouts) | 10–100 kHz (std) → ≥ 600 | 2–3 | ✅ | ★★ | Server sideband, temperature sensors; 35 ms clock-low timeout |
| 12 | IPMB (I2C-based BMC messaging) | 100 kHz → 600 | 2 | ✅ | ★★ | Baseboard management in racks |
| 13 | I3C SDR (reduced speed) | full SDR 12.5 MHz (std) → 4.8 ✗; feasible ≈ 2–4 MHz → 30–15 | 2 | ⚠️ | ★★ | DDR5/new-server sideband; switches open-drain ↔ push-pull mid-transfer |

## C. FPGA and board bring-up, debug, peripherals

| # | Protocol | Rate → cycles/bit | Pins / external | Fit | HFT | Notes / stresses |
|---|---|---|---|---|---|---|
| 14 | JTAG (IEEE 1149.1) | TCK ≤ 10 MHz → ≥ 6 | 4–5 | ✅/⚠️ | ★★★ | FPGA/CPLD debug and programming; TMS state sequences |
| 15 | ARM SWD | ≤ 4–10 MHz → 15–6 | 2 | ⚠️ | ★★ | Microcontroller debug (BMCs, card MCUs); turnaround |
| 16 | FPGA slave-serial / passive-serial configuration | ≤ 15 MHz (our limit; devices accept far faster) → 4 | 3–5 (CCLK, DIN, PROG/INIT/DONE) | ⚠️ | ★★★ | Load FPGA bitstreams; host-link bandwidth is the real bottleneck |
| 17 | SPI controller, modes 0–3 | ≤ 15 MHz → ≥ 4 | 3–4 + CS | ✅ | ★★★ | Clock synthesisers / jitter attenuators, OCXO tuning DACs, ADCs |
| 18 | SPI target | ≤ ~5 MHz (sync latency) → ≥ 12 | 4 | ⚠️ | ★★ | Emulate a sensor/flash for testing; must preload MISO |
| 19 | SPI NOR flash (single-lane) | ≤ 15 MHz → 4 | 4 | ✅ | ★★★ | Read/program FPGA configuration flash |
| 20 | Quad-SPI flash | ≤ 15 MHz × 4 lanes | 6 | ⚠️ | ★★ | Faster flash access; lane direction switching |
| 21 | I2C controller (100/400 kHz/1 MHz) | 600–60 | 2 + pull-ups | ✅ | ★★★ | Base for 7, 8, 10–12 |
| 22 | I2C target | 400 kHz → 150 | 2 | ⚠️ | ★★ | Address match, clock stretching while host decides |
| 23 | UART / RS-232 / RS-485 (8N1, parity, 1–2 stop) | 9600–1 Mbaud → 6250–60 | 2 (🔌 for RS-232/485) | ✅ | ★★ | Consoles, BMC serial, GNSS modules |
| 24 | 1-Wire | 15.4 kbit/s, 60 µs slots → 3600/slot | 1 + pull-up | ✅ | ★★ | Board ID EEPROMs, temperature sensors |
| 25 | 4-wire fan PWM (25 kHz) + tachometer | 2400 cycles/period | 2 | ✅ | ★★ | Cooling FPGA cards; period measurement |
| 26 | WS2812 / APA102 status LEDs | 800 kbit/s → 75 (WS2812) | 1–2 | ✅ | ★ | Rack/board status; WS2812 T0H = 24 ticks |
| 27 | SD card (SPI mode) | init 400 kHz, then ≤ 15 MHz | 4 | ✅ | ★ | Logging; CRC7/CRC16 |

## D. Industrial, automotive, avionics, consumer (flexibility evidence)

| # | Protocol | Rate → cycles/bit | Pins / external | Fit | HFT | Notes / stresses |
|---|---|---|---|---|---|---|
| 28 | CAN 2.0A/B | 1 Mbit/s → 60 | 2 🔌 | ⚠️ | ★ | Bit stuffing (5), CRC-15, arbitration by read-back |
| 29 | CAN FD | arb ≤ 1 Mbit/s, data 2 Mbit/s → 30 (5 Mbit/s → 12) | 2 🔌 | ⚠️ | ★ | **Bit-rate switch mid-frame** |
| 30 | LIN | ≤ 20 kbit/s → 3000 | 1 🔌 | ✅ | ★ | Break field, checksum |
| 31 | SENT (SAE J2716) | tick 3–90 µs → 180–5400/tick | 1 | ✅ | ★ | Pulse-width nibbles; calibration pulse (56 ticks) |
| 32 | Modbus RTU (RS-485) | 9600–115200 → 6250–521 | 2–3 🔌 | ✅ | ★ | 3.5-character silence framing, CRC-16 |
| 33 | DMX512 | 250 kbaud → 240 | 1–2 🔌 | ✅ | ★ | Break ≥ 88 µs |
| 34 | MIDI | 31.25 kbaud → 1920 | 1–2 | ✅ | ★ | Plain UART at odd rate |
| 35 | DALI | 1200 bit/s Manchester → 50,000 | 1 🔌 | ✅ | ★ | Lighting control |
| 36 | PS/2 keyboard/mouse | 10–16.7 kHz device clock | 2 open-drain | ✅ | ★ | Device-driven clock |
| 37 | USB low-speed (device) | 1.5 Mbit/s → 40 | 2 (D+/D−) | ⚠️ | ★ | NRZI, stuffing (6), CRC5/16, SE0, fast turnaround |
| 38 | 10BASE-T Ethernet | 10 Mbit/s Manchester → 6 (3 per half-bit) | 2–4 🔌 magnetics | ⚠️ | ★★ | ±100 ppm clock, CRC-32, link pulses; out-of-band management only |
| 39 | Infrared remotes (NEC, RC-5) | 38/36 kHz carrier → ~1580/1670 per period | 1 | ✅ | ★ | Carrier generation + pulse-distance / Manchester |
| 40 | HDMI-CEC | ~2.4 ms bits | 1 open-drain | ✅ | ★ | Single-wire arbitration |
| 41 | I2S audio | BCLK 3.072 MHz (48 kHz × 64) → ~19.5 | 3 | ⚠️ | ★ | Non-integer divider → 1-tick jitter |
| 42 | PDM microphone | 1–3 MHz → 60–20 | 2 | ✅/⚠️ | ★ | Sample on alternate edges |
| 43 | Wiegand (access control) | 50 µs pulses, ~2 ms spacing | 2 | ✅ | ★ | Datacenter door readers |
| 44 | SSI / BiSS-C encoders | 1–10 MHz → 60–6 | 2–4 🔌 (RS-422) | ⚠️ | ★ | Line-delay compensation (BiSS-C) |
| 45 | ARINC 429 / MIL-STD-1553 | 100 kbit/s → 600 / 1 Mbit/s Manchester → 30 per half-bit | 2 🔌 | ✅/⚠️ | ★ | Avionics; bipolar RZ / Manchester II |

## E. Bonus measurement functions (not protocols, but HFT-relevant)

- 10 MHz reference monitoring: count edges / measure phase against the 60 MHz clock (6 samples per cycle).
- PPS-to-PPS interval and drift logging between two time sources (e.g. GNSS vs PTP NIC output).
- Logic capture / sniffing of any of the above for reverse engineering (Jane Street's stated use case).

## F. Out of reach (be explicit in the write-up)

Market data and order entry run over 10/25/100 GbE; PCIe, SGMII/RGMII/RMII-100, USB full-speed (12 Mbit/s → 5 cycles/bit), HDMI/DisplayPort, MIPI D-PHY, DDR memory and PTP hardware timestamping on gigabit links are all beyond a 60 MHz, 66 MHz-I/O chip. The emulator's HFT role is the **control plane**: timing, optics/PHY/power management, FPGA card bring-up and lab tooling.

## G. What this list demands from ISA v1

| Need | Protocols driving it | ISA feature |
|---|---|---|
| Edge timestamp capture | 1PPS, SENT, fan tach, IRIG-B decode | Free-running counter + `IN timer` / capture on condition |
| Long, exact pulse widths | IRIG-B, DCF77, DALI, HDMI-CEC | 16-bit timer + 8-bit delays + loops |
| Turnaround / direction change | MDIO read, SWD, I2C, QSPI, USB | Per-pin `pindirs` changes in one instruction |
| Open-drain ↔ push-pull switch mid-frame | I3C | `CFG pinmode` live |
| Bit-rate switch mid-frame | CAN FD, SD init | `CFG clkdiv` live |
| CRC in shift path | SMBus/PMBus PEC, CAN, USB, SD, Modbus, 10BASE-T | Programmable CRC unit |
| Line coding / stuffing | USB, CAN, HDLC, 10BASE-T, DALI, RC-5, 1553 | NRZI/Manchester + stuff/destuff |
| Carrier generation | IR remotes | Side-set toggles / second engine as carrier |
| Fractional bit timing | I2S, S/PDIF-like, odd baud rates | Fractional clock divider (or accept 1-tick jitter) |
