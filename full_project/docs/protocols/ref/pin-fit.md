# Pin-fit check for the 135 protocols (10 Dec 2026)

Budget after host link (ui_in[7:5] + uo_out[7:6]): ui_in[4:0] 5 inputs, uo_out[5:0] 6 outputs, uio[7:0] 8 bidir = 19.
Rules: lines that drive and listen on one wire (open-drain, turnaround) must be on uio. Option A: external inputs may use ui_in[4:0]. Option B (safer, RP2350 owns ui_in): external inputs only on uio.
Greedy assignment: bidir → uio; inputs → ui_in (A) then uio; outputs → uo_out then uio. Script: pinfit.py.

## Result
- All protocols with ≤ 4 pins (≈ 115 of 135) fit under both options; max bidir need among them is 3.
- Tight but fit under both: HUB75 1/32 scan (14 outputs: all of uo_out[5:0] + uio), 8080 LCD (12), HD44780 8-bit with busy read (uses all 8 uio), MII 10M minimal (exactly 8 uio + 6 uo_out under B), QSPI, SD 4-bit, SFP mgmt + module pins (8).
- Need option A (ui_in for external inputs): MII 10M with CRS/COL/RX_ER, IEEE 1284 host with full status (B: Busy + nAck only), IEEE 1284 printer side, DVP camera + SCCB, GPIB listener-only.
- Does not fit at all: **GPIB full talker/listener/controller** (16 bidirectional lines on the logic side of 75160/75161 vs 8 uio). **Removed from the catalogue 10 Dec** (listener-only variant judged not worth keeping). Catalogue now 134 entries; VGA = 133, DVP = 134.
- Rule adopted: a protocol stays only if it fits the 19 pins left after the host link. Entries that need external inputs on ui_in (option A) are flagged in the catalogue's "Main challenge" column: MII full set, IEEE 1284 full status, DVP camera.

| Protocol | (bidir, in, out) | Total | Option A uio used | Option B uio used |
|---|---|---|---|---|
| MII 10M + MDIO (no CRS/COL/RX_ER) | (1,7,6) | 14 | 3 | 8 |
| MII 10M full | (1,10,6) | 17 | 6 | NO |
| RMII 10M + MDIO (REF_CLK on clk pin) | (1,3,4) | 8 | 1 | 4 |
| QSPI flash | (4,0,2) | 6 | 4 | 4 |
| SD 4-bit | (5,0,1) | 6 | 5 | 5 |
| SFP mgmt + module pins | (2,3,3) | 8 | 2 | 5 |
| Logic analyser 8 ch | (0,8,0) | 8 | 3 | 8 |
| Pattern generator 8 ch | (0,0,8) | 8 | 2 | 2 |
| HUB75 1/32 scan | (0,0,14) | 14 | 8 | 8 |
| HD44780 8-bit + busy read | (8,0,3) | 11 | 8 | 8 |
| 8080 LCD read+write | (8,0,4) | 12 | 8 | 8 |
| 8080 LCD write-only | (0,0,12) | 12 | 6 | 6 |
| IEEE 1284 host, full status | (0,5,12) | 17 | 6 | NO |
| IEEE 1284 host, Busy + nAck | (0,2,12) | 14 | 6 | 8 |
| IEEE 1284 printer side | (0,12,5) | 17 | 7 | NO |
| GPIB full | (16,0,3) | 19 | NO | NO |
| GPIB listener-only (ext. OC drivers) | (0,11,2) | 13 | 6 | NO |
| VGA RGB222 | (0,0,8) | 8 | 2 | 2 |
| DVP camera + SCCB | (2,11,1) | 14 | 8 | NO |

## Consequences for the ISA and crossbar
1. One engine must be able to own up to **14 pins** (HUB75, MII, 1284, DVP). The pin window an instruction addresses (OUT/IN base + count) needs ≥ 14, practically 16.
2. Instructions must control **direction per pin** (uio_oe) at runtime: SD/QSPI turnaround, SWDIO, open-drain emulation.
3. Crossbar must map an engine's consecutive logical pins onto a mix of uo_out and uio (and ui_in under option A).
4. Big-pin protocols run alone; concurrency demos should pair ≤ 4-pin protocols.
5. Option A vs B is a real trade-off now: A unlocks DVP, full MII, 1284 status, GPIB-listener; B removes ui_in contention risk. Decide with the board facts (can the RP2350 leave ui_in[4:0] undriven per pin?).
