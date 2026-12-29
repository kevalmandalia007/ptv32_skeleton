# 00 — Common building blocks (read first)

Every protocol dossier refers back to these blocks. Numbers assume our 60 MHz engine clock: **1 tick = 16.667 ns**.

## 1. Bringing an outside signal in: synchronise, filter, detect edges

**Problem.** An outside pin changes at any moment, unrelated to our clock. If a flip-flop samples it mid-transition, its output can hang between 0 and 1 (metastability) and different gates may read different values.

**Circuit.**
```
pin ─► FF1 ─► FF2 ─► (clean, synchronous) ─► FF3 ─► edge detect
                         │                   │
                         └── rise = FF2 & ~FF3, fall = ~FF2 & FF3
```
- Two flip-flops in series (FF1, FF2) give FF1 a full clock period to settle. Cost: **2 ticks of latency** on every input.
- Edge detect needs one more stored copy (FF3).
- **Glitch filter** (I2C needs ≤ 50 ns spike rejection, `tSP`): accept a new level only after it is stable for N ticks. N = 3 ticks = 50 ns.

**Consequence.** Everything we read is at least 2 ticks (33 ns) old, plus pad delay (~5 ns each way). This matters for anything that must answer quickly (SPI target, USB turnaround, fast JTAG TDO sampling).

## 2. Generating bit timing

| Need | Circuit | Accuracy |
|---|---|---|
| Rate that divides 60 MHz exactly (e.g. 1.5 Mbit/s = 40 ticks) | Down-counter reloaded with N−1; `tick_en` when it hits 0 | Exact |
| Rate that doesn't divide exactly (e.g. 115 200 baud = 520.83 ticks) | Round to nearest integer: 521 → 115 163 baud, −0.03 % | Usually fine for UART |
| Odd rates where rounding error is too large (I2S 3.072 MHz = 19.53 ticks) | **Phase accumulator (NCO)**: each tick add `inc = rate × 2^32 / 60 MHz`; carry-out = bit tick | Exact on average; each edge jitters by up to 1 tick (16.7 ns) |

## 3. Sampling an asynchronous serial stream (UART-style)

1. Wait for the start edge.
2. Re-check the line at the middle of the start bit (rejects glitches).
3. Sample each following bit at its centre: times 1.5, 2.5, 3.5 … bit-times after the edge.
4. Optionally take 3 samples around the centre and majority-vote.

**Clock tolerance.** The last sample (the stop bit, at 9.5 bit-times for 8N1) must stay inside its bit. With edge-detection uncertainty ≈ 1.5 ticks, computed tolerance on the **combined** mismatch of both ends' clocks:

| Ticks per bit | Combined tolerance |
|---|---|
| 521 (115 200 baud) | ±5.23 % |
| 60 (1 Mbaud) | ±5.00 % |
| 16 | ±4.28 % |
| 8 | ±3.29 % |

## 4. Recovering a clock from data (self-clocking codes)

USB (NRZI), Manchester (10BASE-T, DALI) and CAN carry no clock wire. A **digital PLL** keeps a bit-phase counter and nudges it on every received edge:
- On an edge, compare where the counter is with where the edge should be; move the counter by the error (or by at most a "jump width", as CAN's SJW).
- Sample when the counter reaches the bit centre (or the configured sample point).
- Codes guarantee edges often enough: USB at least every 7 bits (bit stuffing); Manchester every bit.

## 5. Line codes

| Code | Rule | Used by |
|---|---|---|
| NRZ | High = 1, low = 0 | UART, SPI, I2C data |
| NRZI (USB form) | **0 = change level, 1 = keep level** | USB |
| Manchester (IEEE 802.3 form) | Every bit has a mid-bit transition; direction gives the value (802.3: 1 = low→high in the middle, 0 = high→low — verify polarity against the bench) | 10BASE-T, also DALI, RC-5 (their own polarity conventions) |
| Biphase-mark | Transition at every bit boundary; extra mid-bit transition for 1 | S/PDIF, AES3 |
| Pulse-width / pulse-distance | Value is a pulse length or a gap length | WS2812, IR remotes, SENT, IRIG |

## 6. Bit stuffing

Inserts a forced bit so a self-clocked line never goes too long without an edge.

| Protocol | Rule | Receiver error |
|---|---|---|
| USB | After **six** consecutive 1s (before NRZI), insert a 0 | Seven 1s in a row |
| CAN | After **five** identical bits, insert the complement (SOF … CRC field) | Six identical bits |
| HDLC | After five consecutive 1s, insert a 0 (flags 0x7E are exempt) | Six 1s outside a flag |

Circuit: a run counter (3 bits) and a comparator. Transmit side stalls the data shift for one bit-time when it inserts; receive side drops the stuffed bit and doesn't clock it into the shift register or CRC.

## 7. CRC in hardware

**Per-bit update (one LFSR step):**
```
fb  = in_bit XOR reg[w-1]
reg = ((reg << 1) & mask) XOR (fb ? POLY : 0)
```
- **"Reflected" CRCs** (USB, Ethernet, Modbus, HDLC) use the same circuit; the bits simply arrive LSB-first, and the result is bit-reversed before it is sent.
- **Receiver check:** run the CRC over the message *and* the received CRC. A correct frame leaves a fixed **residue** in the register; compare against it instead of recomputing.

**Verified parameter table** (computed by our script; every check value matches the published one for the ASCII string `123456789`):

| CRC | Width | Poly | Init | Reflected | XorOut | Check | Residue (register) |
|---|---|---|---|---|---|---|---|
| CRC-5/USB | 5 | 0x05 | 0x1F | yes | 0x1F | 0x19 | 0b01100 |
| CRC-16/USB | 16 | 0x8005 | 0xFFFF | yes | 0xFFFF | 0xB4C8 | 0x800D |
| CRC-32 (Ethernet FCS) | 32 | 0x04C11DB7 | 0xFFFFFFFF | yes | 0xFFFFFFFF | 0xCBF43926 | 0xC704DD7B |
| CRC-15/CAN | 15 | 0x4599 | 0 | no | 0 | 0x059E | 0 |
| CRC-8/SMBUS (PEC) | 8 | 0x07 | 0 | no | 0 | 0xF4 | 0 |
| CRC-16/MODBUS | 16 | 0x8005 | 0xFFFF | yes | 0 | 0x4B37 | 0 |
| CRC-7/MMC (SD commands) | 7 | 0x09 | 0 | no | 0 | 0x75 | 0 |
| CRC-16/XMODEM (SD data) | 16 | 0x1021 | 0 | no | 0 | 0x31C3 | 0 |
| CRC-16/IBM-SDLC (HDLC, PPP) | 16 | 0x1021 | 0xFFFF | yes | 0xFFFF | 0x906E | 0x1D0F |

USB example (computed): token with ADDR = 0, ENDP = 0 → CRC5 = `00010`.

Hardware cost (measured earlier): a programmable 32-bit CRC ≈ 351 cells, ~6,000 µm².

## 8. Parity

Even parity bit = XOR of all data bits; odd parity = its inverse. One flip-flop toggled per 1-bit. (A CRC unit set to width 1, poly 1 computes the same.)

## 9. Open-drain lines

Used by I2C, SMBus, PS/2, 1-Wire, HDMI-CEC, SWD's shared line (partly), CAN's transceiver logic.

| Want | `uio_oe` | `uio_out` |
|---|---|---|
| Pull low ("0") | 1 | 0 |
| Release ("1") | 0 | 0 |

- **Read-back is essential.** After releasing, read the line. If it is still low, someone else holds it: clock stretching (I2C), arbitration loss (I2C, CAN), or a target's ACK.
- **Rise time is slow**: a released line rises through the pull-up's RC (I2C allows up to 1 µs in Standard-mode). Wait for the line to *actually* be high (`WAIT pin`) instead of assuming it.

## 10. Timeouts

Every wait on an outside event needs a timeout, or a dead peer hangs the engine. Examples: SMBus clock-low timeout (25–35 ms), PS/2 request-to-send must be seen within 10 ms, USB device responds within a few bit-times, 10BASE-T link loss. Circuit: a down-counter loaded at the start of the wait; when it hits 0, jump to an error routine.

## 11. Host data path conventions (all dossiers)

- TX FIFO: host → engine, command words or raw bytes.
- RX FIFO: engine → host, received data plus status flags (framing error, parity error, NACK, CRC error, timeout).
- Fast-turnaround protocols (USB device, SPI target, I2C target read data) need **pre-loaded responses**, because the host is microseconds to milliseconds away.
