# Concurrency pin check (10 Dec 2026)

Script: concurrency.py (minimum pin set per protocol as (bidir, in, out); exhaustive check of every 2-, 3- and 4-protocol combination). Pin budget after host link: ui_in[4:0] 5 inputs, uo_out[5:0] 6 outputs, uio 8 bidir.

## Assignment rule (minimum-pin strategy)
1. Pure outputs → uo_out first. 2. Pure inputs → ui_in first (option A only). 3. uio only for lines that are truly bidirectional (open-drain, turnaround), then overflow.
Fit test: uio needed = bidir + (inputs − 5 if A else inputs) + max(0, outputs − 6) ≤ 8.

## Minimum pins per protocol (134)
1 pin: 33 · 2 pins: 54 · 3: 20 · 4: 15 · 5: 4 · 6: 2 · 8: 1 · 12: 1 · 13: 1 · 14: 3.

## Results
| | Option A (ext. inputs on ui_in) | Option B (ext. devices on uio + uo_out) |
|---|---|---|
| Fit alone | 134/134 | 133/134 (DVP camera needs A) |
| Any 2 at once | 97.4% of 8,911 pairs | 94.0% |
| Any 3 at once | 92.4% of 392,084 | 88.9% |
| Any 4 at once | 86.8% of 12.8 M | 82.0% |
| Max at once if engines were unlimited | 19 | 14 |

Conclusion: with 4 engines, **engines are the limit, not pins**, for almost all combinations. Pins limit only the pin-heavy protocols:
| Protocol | Can pair with (A / B) |
|---|---|
| MII 10M minimal | 126 / 0 |
| IEEE 1284 host | 108 / 0 |
| DVP camera | 18 / 0 (doesn't fit alone in B) |
| HUB75 | 65 / 33 |
| 8080 LCD | 108 / 87 |
| QSPI, SD, HD44780, VGA, LA 8 ch | ≥ 128 / ≥ 128 |
Bidirectional lines are the scarcest resource: 4 I2C-type buses use all 8 uio.

## Demo sets (4 protocols, 4 engines)
| Set | (bidir, in, out) | uio used A | uio used B |
|---|---|---|---|
| UART + SPI ctrl + I2C ctrl + JTAG | 2, 3, 7 | 3/8 | 6/8 |
| UART + I2C target + SPI target + CAN | 2, 5, 3 | 2/8 | 7/8 |
| SFP I2C + MDIO + PPS timestamp + UART console | 3, 2, 3 | 3/8 | 5/8 |
| PPS + IRIG-B + NMEA ToD + 10 MHz monitor | 0, 4, 1 | 0/8 | 4/8 |
| JTAG + SWD + SWO + UART | 1, 3, 5 | 1/8 | 4/8 |
| 4 × I2C buses | 8, 0, 0 | 8/8 | 8/8 |
| QSPI + HD44780 + I2C + UART | 6, 1, 9 | 9/8 ✗ | 10/8 ✗ |

## Caveats
- Engine cost per protocol is not always 1: full-duplex async protocols (UART family) need independent TX and RX timing → 2 engines in a PIO-style design unless one engine can serve both. Half-duplex (RS-485, LIN, Modbus) and synchronous protocols (SPI, I2C, JTAG, CAN) need 1. This feeds the ISA/engine decision.
- RMII forces chip clock = 50 MHz REF_CLK; all concurrent protocols then run on 50 MHz timing.
- The UART-to-PC link via the RP2350 (ui_in[3]/uo_out[4]) may use ui_in even in option B, because the RP2350 is its partner.
- Multiple devices on one I2C or SPI bus = one protocol, one engine, same pins (extra SPI devices cost 1 CS pin each).
