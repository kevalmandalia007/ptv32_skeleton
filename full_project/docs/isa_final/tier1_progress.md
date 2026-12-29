# Tier-1 TX + RX campaign (20 Dec 2026), progress checkpoint

Goal (user, 20 Dec): every tier-1 protocol tested in both roles on the ISS, then an ISA sanity check, changes, and a final freeze.
Local code: isa_final/programs (t1lib.py = multi-chip board with nets; test_t1_*.py). Code bundle follows at the end of the campaign.

| Protocol | Role A | Role B | Result so far |
|---|---|---|---|
| SPI | spi_ctrl.s (controller) | spi_tgt.s (target, new, 17 words) | target vs reference controller sampling on the rising edge: PASS up to 7.5 MHz (fails 10 MHz: 4-clock pad loop); board ctrl<->tgt PASS 7.5 MHz; CS abort mid-byte PASS |
| SD-SPI | sd_host.s (new, 62 words: R1/token hunting, R3/R7 tail, CRC-16 block check on chip) | sd_card.s (new, 19 words: card emulator, 0xFF fill until the firmware answers) | host vs independent card model: init CMD0/8/55/41/58 at 400 kHz with CS+MOSI high, CMD17 512-byte block at 5.45 MHz CRC OK; corrupted block flagged; bad CRC7 -> R1 0x09; board host<->card PASS |
| WS2812 | ws2812.s | ws2812_rx.s (new, 10 words) | board PASS; random spec-window source (T0H 0.25-0.55, T1H 0.65-0.95, period 0.9-1.85 us) PASS, latch IRQ per frame |
| 1-Wire | onewire.s | onewire_dev.s (new: presence, script words, event-A latched slot edge, 0.1 us ticks) | board PASS; independent master incl. 61 us slots with 1 us recovery PASS; reset keeps an unstarted script word |
| CAN | can_tx.s (58 words, fixed) | can_rx.s (new, 87 words, PAIRED SRAM: hard sync + resync on every r->d edge via event A, software destuff, IDE/RTR/DLC decode, CRC-15 on IN path, ACK) | 8 frames std/ext/RTR/DLC0/8/15 TX->RX bit-exact + ACKed at 500k and 1M, clock offsets: independent source +-1.5% PASS; corrupted frame not ACKed; 3 nodes arbitration + ACK PASS |

Bugs found and fixed on the way: can_tx eager autopull grabbed the next frame's header after the 15th CRC bit (back-to-back frames), can_tx did not wait for bus idle, can_tx lost-frame flush added; 1-Wire device missed slots at 1 us recovery (fixed with latched event A); SPI target CS-to-first-edge setup (side-set direction role on the bit wait).
ISS: programs > 64 words now require paired=True (was not enforced).
Remaining: JTAG host + TAP, SWD host + target, PS/2 device + host, NEC TX + RX, PPS gen + RX, I3C ctrl + target, 1553 BC + RT; then ISA sanity check and freeze.
