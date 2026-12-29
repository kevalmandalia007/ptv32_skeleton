# 02 — SPI (controller and target)

Status in competition: **Required** (modes 0–3 suggested). Also the core for SPI flash, QSPI, SD (SPI mode), FPGA configuration, APA102, shift registers, Microwire, AVR ISP.

## 1. Physical layer

| Signal | Controller | Target | Idle |
|---|---|---|---|
| SCLK | out | in | CPOL level |
| MOSI / COPI | out | in | don't care |
| MISO / CIPO | in | out (tri-state when not selected) | high-Z |
| CS# | out | in | high (inactive) |

All push-pull at 3.3 V. A target must **release MISO** when CS# is high (multiple targets share it).

## 2. The four modes

| Mode | CPOL (idle clock) | CPHA | Data **sampled** on | Data **changed** on |
|---|---|---|---|---|
| 0 | 0 | 0 | rising (leading) edge | falling (trailing) edge |
| 1 | 0 | 1 | falling (trailing) | rising (leading) |
| 2 | 1 | 0 | falling (leading) | rising (trailing) |
| 3 | 1 | 1 | rising (trailing) | falling (leading) |

**CPHA = 0 trap:** the first bit must already be on the data line when CS# falls, before any clock edge. A target in mode 0/2 therefore puts its first MISO bit out *on CS# falling*, not on a clock edge.

Bit order is normally MSB first; LSB-first devices exist (configurable). Word length is arbitrary (8, 16, 24, 32 …).

## 3. Timing parameters (device-specific; read each datasheet)

| Parameter | Meaning |
|---|---|
| tCSS | CS# falling to first clock edge |
| tCSH | Last clock edge to CS# rising |
| tCSD (CS high time) | Minimum CS# high between frames |
| tSU / tH | Data setup/hold around the sample edge |
| tV | Clock edge to output valid (target's MISO delay) |
| tCH / tCL | Minimum clock high / low times |

## 4. Controller design

- SCLK generator: half-period = N ticks. 15 MHz → N = 2 (4 ticks/bit); 5 MHz → N = 6.
- Drive MOSI at the "change" edge, sample MISO at the "sample" edge.
- **Sample-delay compensation:** our read of MISO is ≥ 2 ticks + pad delay old, and the target's tV adds more. At fast clocks, sample MISO **k ticks after** the nominal sample edge (configurable k). Rule of thumb: k × 16.7 ns ≥ 2 ticks + 10 ns pad + target tV. Safe default: run ≤ 5 MHz until measured.
- CS# handled per transaction (command-driven: CS_LOW, XFER n, CS_HIGH).

## 5. Target design

- SCLK is asynchronous to us: synchronise it (2 ticks) and detect edges. Reliable up to roughly **SCLK ≤ 60 MHz / 8–12 ≈ 5–7 MHz**.
- On the change edge we must update MISO within half a clock period minus the controller's setup time. Our latency ≈ 2 (sync) + 1 (logic) ticks + pad ≈ 60 ns, so at 5 MHz (100 ns half-period) there is margin; at 10 MHz there is not.
- **Response must be pre-loaded:** the host cannot compute a reply between bits. Load the TX shift register before CS# falls.
- On CS# rising: abort, reset bit counter, release MISO.

## 6. Hardware sketch

Clock divider (8 bits), bit counter (5–6 bits), one shift register used for both directions (shift out MSB, shift in at LSB), CS control, edge detectors for target mode.

## 7. On our engine

- Controller mode 0: 2 instructions per bit (`out pins,1 side 0 [d]`, `in pins,1 side 1 [d]`), auto-pull/push every 8 bits.
- Modes 1–3: swap side-set polarities / which instruction samples.
- Target: `WAIT` on synchronised SCLK edges, `out`/`in` per edge; CS# via the condition unit (abort on rising).
- Dual/quad: OUT/IN of 2 or 4 bits with pin-direction switching.

## 8. Edge cases

- Mode-0 target first bit on CS# fall (see §2).
- CS# glitch during a byte: discard partial byte.
- Daisy-chained shift registers: one long CS# frame.
- 3-wire SPI (shared data line): direction switch mid-frame.

## 9. Verification

All 4 modes × both bit orders × 8/16/32-bit words, against a cocotb SPI model; sweep SCLK to find the real maximum with the sample delay; decode with sigrok `spi`.

## Sources

Mode table and CPHA behaviour: standard Motorola SPI definition as used by vendor datasheets. Latency figures from our pin analysis (`design/pin-deep-dive.md`).
