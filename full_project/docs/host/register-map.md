# Host register map, PTV-32, v1.0 FROZEN (27 Dec 2026)

**Status: FROZEN by Keval, 27 Dec 2026 (D73), together with host/rtl.** A change needs a DECISIONS.md entry and a clean run of host/sim/all.sh, sim/review.py, formal/run.py, sim/mutate.py and sim/gate.sh. Only the real layout (timing, hold) may reopen it.
The RTL equals an independent model on every clock of random traffic; the timing table and the corner cases below were checked on the RTL of the whole chip (sim/review.py).

## 1. One transaction
CS low, then `CMD (8) | ADDR (16) | word | word | ...`, MSB first, 32-bit words, any number. CS high ends it. SCK is low while idle. After a reset raise CS once before the first transaction.

| CMD | Does | ADDR |
|---|---|---|
| 0x0A | write program memory | [7:6] engine, [5:0] word; counts on through all 256 words |
| 0x09 | write words into a TX FIFO | [7:6] engine; stays on this FIFO |
| 0x05 | read words from an RX FIFO | same |
| 0x0D | **both at once:** each word out is a TX word, each word in an RX word of the same engine | same |
| 0x08 / 0x04 / 0x0C | write / read / write + read registers | [1:0] register, counts on, wraps 3 -> 0 |

CMD bits: [1:0] space (0 registers, 1 FIFO, 2 memory, 3 none), [2] read, [3] write, each decoded on its own. CMD[7:4] and unused ADDR bits are ignored: send 0. Space 3 does nothing. Memory cannot be read (0x06 returns 0; 0x0E writes it and returns 0). A line stuck at 0 or at 1 therefore changes nothing.

**READY.** Between two words, while SCK is low, MISO shows READY: 1 = the FIFO has room (write), has a word (read), or both (0x0D). Memory and registers are always ready, so their words can follow each other without looking. The RP2350 PIO waits for it before each word, so the 2-word FIFOs do not overflow (one exception: section 4, rule 3) and no status polling is needed inside a burst.

**State in every header.** While the host sends the 24 header bits, MISO returns the top 24 bits of STATUS: waiting words, FIFO levels, interrupts and halts of all engines. One transaction therefore already tells the host what to do next; no separate poll. A header alone (then CS high) is a valid 24-bit poll and clears nothing.

**Echo.** When a transaction does not read, MISO returns the previous word (in the first word: 8 bits STATUS, then the header). The host can verify a program load with no extra hardware; the last word needs one more transfer to come back (repeat it or write a spare word).

## 2. Registers
| Addr | Write | Read |
|---|---|---|
| 0 | CTRL | STATUS (clears the four IRQ bits) |
| 1 | OWNER | PC |
| 2 | FLAGS | INFO (clears the two error bits) |
| 3 | - | 0 |

Everything is 0 after reset, except the chip ID. CTRL and OWNER cannot be read back: only the host changes them, so the host library keeps a copy. **Reading clears at the first SCK edge of the word**: always read STATUS and INFO to the end, or what was in them is lost.

**CTRL**, one bit per engine in each group; engines started by the same write start on the same clock
| Bits | Name | Meaning |
|---|---|---|
| 3:0 | RUN | 1 = run, 0 = stop: pc = 0, registers and set-up are kept |
| 7:4 | PAUSE | freeze behind the current instruction. Set it in a write before RUN to stop before the first instruction; in the same write as RUN the first instruction still runs |
| 11:8 | ON | 0 = engine held in reset, its pads released (uio inputs, uo_out 0). Its FIFOs are held too: READY says yes, but words for it vanish without an error |
| 15:12 | STEP | one more instruction; write it with PAUSE still 1, to an engine that is already paused; not stored |
| 19:16 | IRQ_RX | interrupt while a word for the host waits |
| 23:20 | IRQ_TX | interrupt while the TX FIFO has room |

**STATUS**, one bit per engine in each group (engine 0 = lowest bit)
| Bits | Meaning |
|---|---|
| 31:28 | a word for the host waits in the RX FIFO |
| 27:20 | words in the TX FIFO, 2 bits per engine, 0-2 |
| 19:16 | IRQ: the program executed `flag irq` (cleared when this register is read as a word) |
| 15:12 | halted on an illegal word |
| 11:0 | cause of the IRQ, 3 bits per engine (the newest, if there were several) |

**PC**, one byte per engine: [6:0] pc, [7] paused.
**OWNER**: bits [2i+1 : 2i] = engine that drives pad P(5+i), i = 0-14 (P5-P12 uio, P13-P19 uo_out). [30] spike filter on P5-P8, [31] on P9-P12: levels shorter than 4 clocks (spikes up to 50 ns, I2C fast mode) are ignored, real ones arrive 4 clocks later. A uio pad used as an input belongs to the engine that reads it. There is no "nobody": after reset all pads belong to engine 0, so give unused pads to an engine whose windows do not touch them.
**FLAGS**: [7:0] set these flags, [15:8] clear these; set wins.
**INFO**: [7:0] flags, [8] a TX word was dropped (FIFO full), [9] memory clash (section 4), [31:16] chip ID 0x3213.

**Interrupt line** (MISO while CS is high) = any IRQ bit, any halted engine, any enabled RX / TX condition, or an error bit. A halt keeps it high until that engine is stopped. An enabled TX condition is also true for an engine that is off.

## 3. Timing (measured on the RTL, sim/review.py; pad delays are estimates: 5 ns in, 8 ns out)
| Rule | Value |
|---|---|
| SCK | up to 15 MHz, for writes and reads |
| MOSI | taken on the rising SCK edge |
| MISO | a new bit after each **rising** edge, stable 64 to 112 ns after it at 15 MHz. Sample 88 ns after the edge. Hold SCK high after bit 32 until it is sampled |
| READY | look at it 60 ns or more after SCK falls (wrong up to 45 ns, right from 50 ns) |
| Interrupt line | look at it 60 ns or more after CS rises; before that MISO still shows data |
| CS | low 50 ns before the first SCK edge; high at least 34 ns after the last rising edge; high for at least 50 ns |
| Word cut off by CS | a write is ignored; an RX word already begun is lost; STATUS and INFO are already cleared |
| Rate | 133 clocks per word incl. READY = 14.4 Mbit/s in each direction. 64-word program 0.14 ms, all memory 0.55 ms |

## 4. Rules for the host library
1. Load memory only while RUN of that engine is 0 (ON does not matter). A write to a running engine's memory is ignored and sets the memory clash bit. A halted engine still counts as running: stop it first.
2. Programs of 65-128 words use the pair 0-1 or 2-3: words 64-127 of engine e are words 0-63 of engine e xor 1. Never start the lender, never write its memory meanwhile. The chip does not prevent it (it cannot know a program's length) but sets the memory clash bit when the borrower is hit. Stop a borrower in an earlier write than the one that starts its lender, or the clash bit is set without a clash.
3. Obey READY. A TX write without room is dropped and flagged. A read without a waiting word returns undefined data, removes nothing and is not flagged. Another engine pushing into the same FIFO can still win the race for the last place.
4. Start-up: CTRL = 0 -> write boot program -> OWNER -> CTRL ON + RUN -> push the set-up words -> wait for its `flag irq` -> CTRL RUN = 0 -> write the real program -> CTRL RUN = 1 with the interrupts wanted.
5. Change protocol without disturbing a line: stop, do not switch ON off; the pads keep their level.
6. 0x0D needs room AND a waiting word. Send the first 1-2 words with 0x09, go on with 0x0D, fetch the last ones with 0x05; starting with 0x0D waits for ever unless the program sends first.
7. Serve several engines from the header state; keep one transaction open while only one FIFO is in use.
8. Programs: the last words of a frame should use `push block`. Three quick `push noblock` overflow a 2-word FIFO before any host can react (D72).

## 5. Several bytes per word: no hardware needed
Thresholds of 32 (`SHIFTCTL`) give 4 bytes per FIFO word. Rate limit of the link: one 32-bit word per 133 clocks in each direction. Protocols that need more must pause the bus or buffer on the chip.

## 6. What was left out, and what replaces it (each replacement is tested, host/sim/features.py)
| Left out | Saves (estimate) | Replacement |
|---|---|---|
| direct read of program memory | 1.0k um2 + 128 long wires | echo while loading; a 6-word dump program in the pair neighbour |
| read-back of CTRL and OWNER, host read of the time base | 0.7k um2 | copy in the host library; three instructions in any engine |
| enable bit per pad | 0.8k um2 | an engine in reset releases its pads |
| pin inversion, 1-flop fast input, filter on the ui_in pads | ~5.8k um2 | `~pins`, inverted conditions, side-set polarity in the program; late sampling. The filter was kept for the 8 uio pads, where the open-drain buses are |
| UART-host mode | not computed | the RP2350 always uses the 4 wires; 20 protocol pins |

Read data comes after the rising SCK edge (not before it, as in textbook mode 0): that makes room for READY. The RP2350 PIO program handles it; its hardware SPI does not reach these pins anyway.
