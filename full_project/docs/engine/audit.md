# Engine functionality audit (26 Dec 2026): everything that was asked of the engine, and where it is

Sources: requirements R1-R27 (research/decomposition/00-synthesis.md s12), high-level-architecture.md s3-s12, live-control-and-reprogramming.md, ISA spec v1.3, specs/competition-spec.md.

## Requirements R1-R27
| Req | Need | In the engine | Shown by |
|---|---|---|---|
| R1, R2 | pins and directions in the same tick as the main action | side-set, 5 controls with roles value / direction / turn group | spi_ctrl, swd, lcd44780, endat |
| R3 | delay inside a bit | 0-15 ticks on every instruction | all |
| R4 | shift, auto refill and flush, 1-32 bits per step, bit order | OSR, ISR, thresholds, REV_PULL / REV_PUSH, `mov ::` | sd4_rd (4 and 8 lanes), extremes.py fifo_full_rate |
| R5, R8 | counters, conditional jumps | 64 conditions with invert | formal proof of all 64 |
| R6, R12 | wait with timeout, long timer | WAIT with escape, 32-bit timer | i2c, dht, cec |
| R7 | relation of two pins, any change | events A, B with qualifier; value / mask compare = 2 ALU steps | i2c_target START / STOP, pair_rx |
| R9 | dispatcher | `out pc` | i2c_ctrl, canfd_node |
| R10, R22 | open drain, read-back, mode change in a frame | PINMODE, IN sees the real pad | cec (arbitration), i3c |
| R11 | fractional divider, writable | DIV 16.8 | sent_rx learns its rate, canfd_node |
| R13 | 48-bit timestamps, fixed latency | WAIT + TB_LO / TB_HI, 3 clocks | timestamps, pps |
| R14 | delay chosen by data | jump on bit, table, timer from register | irig_tx, dcc, stepdir |
| R15 | arithmetic | ADD SUB AND OR XOR SHL SHR | proven for all operands |
| R16 | CRC / parity | one unit per engine; xorout and residue compare by ALU | mii (CRC-32), canfd (CRC-17), biss (CRC-6) |
| R17, R18 | line codes, pattern search | in software (D45) | eth10, usb_ls_rx, spdif_rx, e1_rx |
| R19 | stall state | side-set holds during a stall; PULL of X as filler | dcc never stops |
| R20 | several timelines | 8 flags, tagged PUSH over ptv_link | quad.py, test gateway |
| R21 | any engine reads any pin | IN window mod 24 | formal proof. **Inversion and glitch filter: pin subsystem, step 3** |
| R23 | reply without the host | preloaded FIFO or table | joybus, m1553, spi target |
| R24 | interrupt | FLAG irq + cause, halted | regress.py |
| R25 | buffer | LOAD / STORE, borrowed SRAM | la_store, pg_read |
| R26, R27 | constants outside the code, idioms | registers, CFG, parameters | irig (A, B, G with one program) |

## Host control that was promised in the frozen architecture
| Item | State |
|---|---|
| start, stop, reset per engine; reprogram one while others run | run, rst_n per engine |
| **single-step, halt, PC readable** | **was missing, added 26 Dec (D63):** `pause` freezes behind the current instruction, `step` does one more, `pc` and `paused` are outputs |
| read registers while debugging | pause, note pc, stop, run a small program that pushes X..W, ISR; they survive a stop. To go on, start with a jump to the noted pc in word 0 |
| start at any address | jump in word 0 (D54) |

## Still outside the engine (host block and pin subsystem, steps 2 and 3)
Glitch filter, pin inversion, 1-flop fast input, owner per pad, IRQ masks, host FIFO packing, TX-overflow flag, synchronised release of reset.
The pin latch of the engine IS the output flop: behind it only the static owner and open-drain selection, no second flop (quad_tb.v), or every loop gets one clock longer than the simulator says.

## Protocol families: all 19 and the singletons have at least one program that runs clock by clock on the RTL
| Family | Program(s) |
|---|---|
| F1 own clock | spi_ctrl, jtag, swd, sd_host, biss, endat, tdm_slave |
| F2 async | uart_fd and others | 
| F3 open drain | i2c_ctrl, i2c_target, i2c_tgt_hs, i3c |
| F4 half duplex | ps2, sd4_rd (SD 4 lanes, eMMC 8 lanes, read path) |
| F5 capture | pps, timestamp, quad |
| F6 time codes | irig_tx, irig_rx, sent_rx |
| F7 partner clock | e1_rx, rmii_rx, mii_tx, mii_rx |
| F8 stuffed packets | can_tx, can_rx, canfd_tx, canfd_node, usb_ls_tx, usb_ls_rx |
| F9 IR | nec |
| F10 generators | hub75, vga, pg_read + pg_play |
| F11 pulse width | ws2812, dcc |
| F12 biphase | spdif_rx |
| F13 arbitrated pulses | cec_tx, cec_rx |
| F14 strobes | lcd44780, i8080_wr, spp_tx |
| F15 capture | la_sample + la_store, dvp |
| F16 1-Wire | onewire, onewire_dev |
| F17 value picks the pin | arinc_tx, pair_rx (ARINC and Wiegand) |
| F18 scalar pulse | stepdir, servo |
| F19 fast reply | m1553 |
| Singletons | spi target, eth10, dht, dshot600, dali_tx, dali_rx, joybus, pdm; APA102 = spi_ctrl with another frame |

Since 28 Dec all 134 catalogue protocols are run by a program (USB low speed: packets only): table and limits in design/final-review.md, programs in programs/generic.txt (chip bundle).
