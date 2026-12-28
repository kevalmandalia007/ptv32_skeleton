# Instruments, audio, displays, parallel buses, video (IDs 58–61, 125–134; GPIB removed 10 Dec: needs 16 bidirectional lines)

## 58 Logic analyser / sniffer (8 ch)
- Sample all 8 inputs every N ticks (N ≥ 1 → up to 60 MS/s) into SRAM; or **transition-compressed**: store (Δt, new value) only on change → long captures. Trigger unit: value/mask match, edge on channel, sequence of 2–4 stages, pre-trigger ring buffer.
- SRAM budget: 1 kB (e.g. 512 × 16) ≈ 512 transitions. Stream out via host link afterwards. Output sigrok-compatible (srzip) on host.

## 59 Pattern generator / replay
- Play (value, duration) pairs from SRAM/FIFO; loop counts; trigger-in. Replay of captured traffic = capture format reused.

## 60 PWM + frequency/period counter
- PWM: counter + compare per channel; phase-aligned starts; dead-time insertion for half-bridges (configurable ticks).
- Counter: reciprocal method — timestamp first and last edge in a gate → f = (n−1)/Δt, resolution ±1 tick per gate. Duty from both edges.

## 61 4-wire PC fan [K]
PWM 25 kHz (21–28 kHz), open-drain/push-pull to fan PWM pin (fan has pull-up to 5 V/3.3 V; logic low < 0.8 V). Tach: open-collector, 2 pulses/rev → RPM = 60 × f / 2. Debounce tach (noisy).

## 125 I2S [K]
- SCK (BCLK), WS (LRCLK: 0 = left, 1 = right), SD. Data MSB first, **1 SCK delay after WS edge** (Philips I2S); transmitter changes on SCK falling, receiver samples on rising. Left-justified: no delay; right-justified: LSB aligned to WS edge.
- 48 kHz × 64 fs: SCK 3.072 MHz = 19.53 ticks → NCO (jitter 16.7 ns ≈ 5% UI: fine for codecs with their own MCLK? Many codecs need MCLK = 256 fs = 12.288 MHz → generate via NCO (poor jitter) or use external audio crystal; we can be **I2S slave** to codec clocks instead (2-tick sync, 3 MHz OK).
- 32 kHz × 64 = 2.048 MHz (29.3 ticks); 44.1 kHz non-integer too.

## 126 TDM (4 channels) [K]
- Frame sync (one SCK wide pulse or 50% duty) at fs; N slots × 32 bits; DSP mode A (data 1 SCK after FS) / mode B (no delay). 4 ch × 32 × 48 kHz = 6.144 MHz SCK (9.77 ticks) → slave mode or lower fs.

## 127 PDM microphones [K]
- CLK 1–3.2 MHz from us; DATA shared by two mics: SEL/LR pin picks which clock edge the mic drives (one drives after rising, other after falling) → sample both phases. Which edge = datasheet-specific [verify per mic].
- Decimation: CIC (order 4–5, R = 64) + FIR on chip is large; alternative = stream 1-bit data to host (3 Mbit/s too fast for host link?) → do CIC on chip (accumulators ~20 bits × order × 2 ch ≈ 400–800 cells).

## 128 S/PDIF (consumer, IEC 60958) at 32 kHz [K]
- Biphase-mark: transition at every bit-cell boundary; 1 adds a mid-cell transition. 64 bits per frame (2 subframes × 32 slots) × 32 kHz = 2.048 Mbit/s → half-cell 244 ns = 14.65 ticks → NCO for TX; RX by measuring pulse widths (1T/2T/3T = 14.6/29.3/44 ticks).
- Subframe: slots 0–3 preamble (violates BMC: contains 3T pulses), 4–7 aux, 8–27 audio (LSB first, 20 bits; 24 with aux), 28 V (validity, 0 = valid), 29 U, 30 C (channel status), 31 P (even parity over 4–31).
- Preambles (if previous level low): **B** `11101000` (block start, left, every 192 frames), **M** `11100010` (left), **W** `11100100` (right); inverted if previous level high.
- Channel status block 192 bits (from C bits of one channel): byte 0 bit 0 = 0 consumer, bit 1 audio/non-audio, bit 2 copy, …; byte 3 bits 0–3 sample rate (0011 = 32 kHz, 0000 = 44.1, 0010 = 48).

## 129 AES3 (professional) at 32 kHz [K]
Same framing; channel status byte 0 bit 0 = 1 (professional); byte 23 = CRC-8 of bytes 0–22 (poly x^8+x^4+x^3+x^2+1, init 0xFF) [K]. Electrical: 110 Ω balanced, transformer, 2–7 V → RS-422 driver works on short runs.

## 130 HD44780 character LCD [K]
- RS, R/W, E, DB7–DB0 (4-bit: DB7–DB4). Write: set RS/RW, data, E high ≥ 230 ns (450 for safety), E low; cycle ≥ 500 ns (1 µs safe); data latched on **E falling**.
- Init (4-bit, by instruction): wait > 40 ms after Vcc; 0x3 (nibble) wait > 4.1 ms; 0x3 wait > 100 µs; 0x3; 0x2 (now 4-bit); 0x28 function set (2 lines, 5×8); 0x08 display off; 0x01 clear (1.52 ms); 0x06 entry mode; 0x0C display on. Commands ~37 µs except clear/home 1.52 ms; or poll busy flag (DB7 with RS=0, RW=1).
- DDRAM line 2 starts 0x40 (set address 0x80|addr). 5 V parts: RW tied low → write-only, 3.3 V logic OK for inputs (VIH 2.2 V at 5 V — marginal; many accept).

## 131 8080 / 6800 parallel LCD bus [K]
- 8080: CS#, D/C# (RS), WR#, RD#, D[7:0]/D[15:0]; write latched on **WR# rising**; ILI9341 twc ≥ 66 ns (wrl/wrh ≥ 15 ns) → we can do ~15 MHz write strobe (4 ticks). Read slower (trc ≥ 450 ns for ID).
- 6800: E (enable, data latched on E falling), R/W#, D/C.
- Common commands (MIPI DCS): 0x01 SWRESET, 0x11 SLPOUT (wait 120 ms), 0x29 DISPON, 0x2A CASET, 0x2B RASET, 0x2C RAMWR, 0x36 MADCTL, 0x3A COLMOD (0x55 = 16-bit).
- Pin budget: 8 data + 4 control = 12 pins → takes most of uio + some uo.

## 132 IEEE 1284 compatibility (Centronics) [K]
- Host: D[8], nStrobe, nInit, nAutoFd, nSelectIn; printer: Busy, nAck, PError, Select, nFault. 5 V TTL.
- Write byte: wait Busy low; data setup ≥ 0.5 µs; nStrobe low 0.5–500 µs; data hold ≥ 0.5 µs after; printer raises Busy, later pulses nAck low ~0.5–10 µs, drops Busy.
- Emulating printer side = capture bytes on nStrobe, generate Busy/nAck.

## 133 VGA 640×480@60 [K]
- Pixel clock 25.175 MHz nominal. H: 640 visible + 16 FP + 96 sync + 48 BP = 800; V: 480 + 10 + 2 + 33 = 525; HSYNC and VSYNC **negative**.
- At 60 MHz: line 31.778 µs = 1906.7 ticks → use 1907 (31.46 kHz, within monitor tolerance); sync 96 px × 2.383 = 229 ticks; FP 38, BP 114, visible 1526 ticks. Horizontal resolution limited by our pixel output rate (e.g. 160 px at 9.5 ticks each, or 320 at ~4.8). Colour: RGB 1–2 bits each via resistor DAC Pmod (TT VGA Pmod: RGB222 + syncs).
- Alternative clocking at 50 MHz doesn't help; keep low-res.

## 134 Parallel camera (DVP) [K]
- XCLK to camera (we supply, e.g. 10–24 MHz; OV7670 accepts 10–48 MHz; we can output 60/4 = 15 MHz or 60/6 = 10 MHz), PCLK from camera (prescale to slow), HREF (line valid), VSYNC (frame), D[7:0]. Sample D on PCLK rising (camera changes on falling).
- Must slow PCLK (OV7670 CLKRC reg 0x11 prescaler) to ≤ ~2–5 MHz for our 2-tick sync + edge detect; frame data rate far exceeds host link → crop/decimate/thumbnail or compute stats on chip.
- Control via SCCB (ID 39). RGB565 = 2 B/pixel, YUV422 2 B/pixel.
