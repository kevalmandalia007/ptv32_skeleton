# Sanity check of the protocol decomposition (11 Dec 2026)

## 1. Integrity
- 134 records, 134 unique IDs (1-134), 0 unknown codes, all 80 primitives used at least once.
- Stored decomposition.json matches the source data exactly.
- Physics spot checks: WS2812 24+24+27 = 75 ticks = 1.25 us; UART 1 Mbaud 60, USB-LS 40, CAN 1 Mbit/s 60, 10BASE-T 6 ticks/bit; no record has a longest interval shorter than one bit.

## 2. Held-out test (protocols NOT used to build the vocabulary)
| Protocol | Blocks needed | Missing blocks |
|---|---|---|
| Microwire | 15 | 0 |
| Atmel TPI | 19 | 0 |
| Philips RC-MM IR (4-way duration code) | 17 | 0 |
| Sony LANC | 17 | 0 |
| STM8 SWIM | 19 | 0 |
| TI HDQ | 13 | 0 |
| Microchip UNI/O | 17 | 0 |
| MDB vending bus (9-bit) | 18 | 0 |
| SLIP | 16 | 0 |
| MAX7219 | 9 | 0 |
Result: 10/10 fully expressible; vocabulary closed on unseen protocols.

## 3. Boundary test (where the vocabulary should and does stop)
| Case | Expressible? | Why |
|---|---|---|
| USB full-speed 12 Mbit/s | Described, but fails the time budget (5 ticks/bit with ~5 ops/bit) | Vocabulary describes; budget decides feasibility |
| 100BASE-TX (MLT-3, 3 voltage levels) | No | Our pins are 2-level; needs a 3-level line (only possible with 2 pins + resistor network = complementary drive) |
| Bell-202 FSK generated directly (HART without modem) | Square-wave approximation only (data selects half-period) | Real FSK needs sine/analog filtering -> external modem |
| DTMF / AM / any amplitude-coded signal | No | Analog amplitude is outside a digital pin model |
Conclusion: the 80 blocks cover any 2-level digital protocol; multi-level and analog signalling are out of scope by design (matches the competition's digital pins).

## 4. Known weaknesses
- Per-bit counts (pin moments, data ops) are engineering estimates; block lists are solid.
- Bricks/family clustering depend on the chosen cut (0.52); families are a reading aid, not a design input.
- [K]-tagged constants in protocols/ref do not affect block lists but must be verified before RTL.
