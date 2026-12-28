# Programming, storage, debug variants (IDs 42–57)

## 42 AMD/Xilinx slave serial (7-series) [K]
- Pins: PROG_B (in, low pulse ≥ 250 ns resets config), INIT_B (OD, goes high when ready; low after = CRC error), CCLK (in), DIN (in), DONE (OD, high when configured). M[2:0] = 111 slave serial.
- Sequence: PROG_B low → high; wait INIT_B high; clock bitstream on DIN, sampled on CCLK **rising**, **MSB first per byte** (.bit/.bin as-is); bitstream contains sync word 0xAA995566; after last byte keep clocking until DONE high (+ a few extra clocks).
- CCLK up to 100 MHz device-side; we'd run ≤ 15 MHz (4 ticks/bit) limited by host data rate (bitstream ~2–4 MB for Artix-7 → streaming from host link is the bottleneck).

## 43 Intel passive serial (Cyclone) [K]
- nCONFIG low pulse → nSTATUS goes low then high (ready); DATA0 sampled on DCLK rising, **LSB first per byte** (.rbf); after CONF_DONE goes high, clock extra DCLK cycles for init (device-specific, ~ hundreds?) [verify]; nSTATUS low = error.

## 44 Lattice slave SPI [K]
- iCE40: CRESET_B low ≥ 200 ns with SPI_SS low → release, wait ≥ 1200 µs (clears CRAM), SS high, 8 dummy clocks, SS low, send bitstream (mode 3, MSB first), SS high, ≥ 100 dummy clocks (49 min) → CDONE high.
- ECP5 sysCONFIG slave SPI commands: 0xE0 READ_ID, 0x3C LSC_READ_STATUS, 0x79 LSC_REFRESH, 0xC6 ISC_ENABLE, 0x0E ISC_ERASE, 0x7A LSC_BITSTREAM_BURST, 0x26 ISC_DISABLE, 0xFF NOOP.

## 45 SPI NOR flash [K]
| Cmd | Op |
|---|---|
| 0x9F | JEDEC ID (mfr, type, capacity) |
| 0x03 / 0x0B | Read / Fast read (+8 dummy) |
| 0x06 / 0x04 | Write enable / disable |
| 0x05 / 0x35 / 0x15 | Read SR1 (bit0 WIP, bit1 WEL) / SR2 / SR3 |
| 0x01 / 0x31 | Write SR1 / SR2 (Winbond) |
| 0x02 | Page program (≤ 256 B, wraps in page) |
| 0x20 / 0x52 / 0xD8 / 0xC7 | Erase 4 K / 32 K / 64 K / chip |
| 0xB9 / 0xAB | Power-down / release (+ID) |
| 0x66 + 0x99 | Reset enable + reset |
| 0x5A | SFDP read (3-B addr + 8 dummy) |
| 0xB7 / 0xE9 | Enter / exit 4-byte addressing (or 0x13/0x12/0x21/0xDC 4-B variants) |
- Modes 0/3, MSB first. Program/erase: WREN → cmd → poll SR1 WIP until 0 (page 0.7–3 ms, 4K erase 45–400 ms).

## 46 Dual/Quad SPI flash [K]
- 0x3B dual output (8 dummy), 0xBB dual I/O, 0x6B quad output (8 dummy), 0xEB quad I/O (addr on 4 lines + mode byte + 4 dummy clocks), 0x32 quad page program. QE bit: Winbond SR2 bit1; Macronix SR bit6; ISSI SR bit6.
- IO2/IO3 = WP#/HOLD# when QE = 0 → keep high.
- Engine: OUT/IN with 2/4-bit width, direction switch after address/dummy.

## 47 SD card, SPI mode [K]
- Power-up: ≥ 74 clocks with CS high, MOSI high, clock 100–400 kHz.
- Command: 6 bytes = `01 cmd[5:0]` | arg[31:0] | CRC7 (poly 0x09) <<1 | 1. CMD0 = `40 00 00 00 00 95`; CMD8 arg 0x000001AA → `48 00 00 01 AA 87`.
- Response R1 (bit7 = 0; bits: 0 idle, 1 erase reset, 2 illegal cmd, 3 CRC err, 4 erase seq, 5 addr, 6 param). Card responds within 0–8 bytes (NCR); send 0xFF while waiting.
- Init: CMD0 → R1 0x01; CMD8 → R7 (echo 0x1AA, else v1 card); loop {CMD55, ACMD41 arg 0x40000000} until R1 0x00 (up to 1 s); CMD58 → OCR bit30 CCS (1 = SDHC block addressing); CMD16 512 for SDSC.
- Read CMD17 (addr): wait token 0xFE, 512 B, CRC16 (CRC-16/XMODEM, poly 0x1021 init 0) [V params]. Error token 0b000xxxxx.
- Write CMD24: send 0xFF, token 0xFE, 512 B, 2 B CRC; data response `xxx0sss1`: 0x05 accepted, 0x0B CRC error, 0x0D write error; then busy (MISO low) until done.
- Multi-block: CMD18 + CMD12; CMD25 tokens 0xFC/stop 0xFD. After init clock ≤ 25 MHz.

## 48 SD native 1-bit / 4-bit [K]
- CMD line (bidirectional, push-pull in SD), CLK, DAT0–3. Commands same 48-bit format with CRC7; responses on CMD: R1/R1b/R3/R6/R7 48 bits, R2 136 bits (CID/CSD); R3 no CRC.
- Init: CMD0, CMD8, ACMD41 (arg 0x40FF8000 with HCS + voltage window), CMD2 (ALL_SEND_CID, R2), CMD3 (SEND_RELATIVE_ADDR → R6 RCA), CMD9 (CSD), CMD7 (select, R1b), ACMD6 (arg 2 = 4-bit), CMD17/18/24/25, CMD12 stop.
- Data block on each DAT line: start bit 0, data (4-bit mode: nibble per clock, MSB nibble first), **per-line CRC16**, end bit 1. Write CRC status from card on DAT0: `0 010 1` = accepted; then DAT0 low = busy.
- Timing: identification ≤ 400 kHz; default speed ≤ 25 MHz, card outputs change on falling... (default speed: card drives on falling edge, host samples rising) [K].
- At 60 MHz we'd do ≤ 10–15 MHz.

## 49 eMMC legacy 1-bit [K]
- CMD line open-drain during identification (MMC), push-pull afterwards. CMD0 (also boot), CMD1 SEND_OP_COND arg 0x40FF8080 (sector mode) repeat until bit31 ready; CMD2; CMD3 **host assigns** RCA (arg RCA<<16); CMD9; CMD7; CMD8 SEND_EXT_CSD (512 B data); CMD6 SWITCH (bus width EXT_CSD[183], HS_TIMING[185]).

## 50 cJTAG (IEEE 1149.7) [V partial]
- Pins TCKC, TMSC (bidirectional). Escape = TMSC toggles while TCKC held high; count toggles: ≥ 8 → reset; 6–7 → selection; 4–5 → deselection/custom [V J-Link: reset = ≥ 8 changes, selection used `WriteEscapeSeq(7)`].
- J-Link connect [V]: escape reset (10 edges) → ≥ 22 clocks TMS=1 (TAP reset) → TMS 0 (Idle) → escape selection (7) → 4-bit OAC 0000? (J-Link sends 0x0, 4 bits) → 4-bit EC → then CP/format select → OScan1.
- OScan1 [V]: 3 TCKC per TCK: slot 1 nTDI (inverted TDI, host drives), slot 2 TMS (host drives), slot 3 TDO (target drives).
- Before implementing: fetch the J-Link cJTAG page in full for the exact OAC/EC/CP bits and the TAP.7 command sequence for OScan1 (ZBS/store-format commands).

## 51 SWO capture [K]
- ITM/TPIU output on SWO pin: NRZ (UART 8N1, baud = TRACECLKIN/(ACPR+1)) or Manchester. Our engine = UART RX (or Manchester RX) at configured rate.
- ITM packets: sync = ≥ 47 zero bits then 1 (send `00 00 00 00 00 80`); overflow 0x70; software source (stimulus): header byte `aaaaa0ss` (a = port, ss: 01 = 1 B, 10 = 2 B, 11 = 4 B) followed by payload; hardware source (DWT) `aaaaa1ss`; local timestamp headers `1cdd0000`. Host decodes.

## 52 TI Spy-Bi-Wire [V]
- SBWTCK (= TEST pin) and SBWTDIO (= RST/NMI). 3 time slots per JTAG TCK: **TMS slot, TDI slot, TDO slot** [V TI SLAU320].
- Host sets SBWTDIO before SBWTCK falling (setup ≥ 4 ns), target captures on falling, hold after rising 19 ns [V MSP430FR2422 ds]. TDO slot: host releases SBWTDIO after rising edge of TDI slot; target drives during SBWTCK low of TDO slot, valid 31 ns after falling [V].
- **SBWTCK low time ≤ 15 µs** or SBW exits (keep clock running) [V]; f ≤ 10 MHz [V FR2533 ds].
- Entry: drive TEST/SBWTCK high, wait tSBW,En ≥ 110 µs before first clock edge [V]; specific entry sequence on RST pin per SLAU320 (fetch before implementing).
- TMS slot quirk: SBWTDIO must be low in TMS slot to keep TAP in Run-Test/Idle; TCLK via TDI slot level [V].

## 53 AVR ISP (SPI programming, ATmega/ATtiny classic) [K]
- RESET low (hold), SCK < f_cpu/4 (e.g. ≤ 250 kHz for 1 MHz default), mode 0, MSB first, 4-byte instructions.
- Programming Enable `AC 53 00 00` → 3rd byte echoes 0x53 (else pulse SCK/RESET and retry). Signature `30 00 0a 00` (a = 0,1,2) → e.g. 1E 95 0F (ATmega328P). Chip erase `AC 80 00 00` (wait 9 ms). Load page `40/48 00 aa dd` (low/high byte), write page `4C hh ll 00`, read `20/28 hh ll 00`, poll `F0 00 00 00` (bit0 busy). Fuses: read low `50 00 00 00`, write low `AC A0 00 dd`.

## 54 AVR UPDI [V framing, K instr]
- Single pin, half-duplex UART, **8E2** (even parity, 2 stop), auto-baud from SYNC 0x55 before each instruction [V]. BREAK = 12 low bits resets UPDI [V].
- Enable: drive UPDI low briefly (or HV pulse on reset-shared pins) then SYNC [V Microchip figure].
- Instructions [K]: LDS 0x00|size, STS 0x40|size, LD 0x20|ptr|size, ST 0x60|ptr|size, LDCS 0x80|addr, STCS 0xC0|addr, REPEAT 0xA0, KEY 0xE0 (send 64-bit key, LSB first), SIB 0xE5/0xE6. ACK = 0x40 after stores. Keys: "NVMProg " (chip programming), "NVMErase", "OCD     ".
- Guard time (default 128 UPDI clocks) between RX and TX direction change.

## 55 Atmel PDI (XMEGA) [K]
- PDI_CLK (RESET pin) + PDI_DATA; synchronous 8E2 frames clocked by PDI_CLK (data changes on falling, sampled rising); enable by holding DATA high ≥ 16 clocks after... ; instruction set similar to UPDI (LDS/STS/LD/ST/LDCS/STCS/REPEAT/KEY); NVM key 0x1289AB45CDD888FF [K verify]. Keep PDI_CLK running (≤ 100 µs gaps).

## 56 debugWIRE [V basics]
- RESET pin as 1-wire open-drain, async, default baud = **f_cpu/128**; BREAK → target answers 0x55 (baud detect); target sends BREAK on breakpoint hit/collision [V Wikipedia]. 8N1 [K].
- Command set reverse-engineered (RikusW, dw-link): 0x06 disable dW (back to ISP), 0x07 reset, 0x20/0x30 go/continue variants, register/SRAM via instruction injection [K — fetch dw-link docs before implementing].

## 57 PIC ICSP [K]
- MCLR to VIHH (~9 V) or LVP: MCLR low then 32-bit key "MCHP" = 0x4D434850 (MSB first on newer, LSB-first on older parts — device-specific).
- PIC16F1xxx (6-bit commands, LSB first, data in 16 clocks = start 0 + 14 bits + stop 0): Load Configuration 0x00, Load Data 0x02, Read Data 0x04, Increment Address 0x06, Reset Address 0x16, Begin Internally Timed 0x08, Bulk Erase 0x09.
- Newer (PIC16F18xxx, PIC18-Q): 8-bit commands MSB first, 24-bit payload. Data out by target on PGC rising, host samples on falling [K].
- Strong device dependence → implement as generic "clocked bit sequences" programs, per-family table on host.
