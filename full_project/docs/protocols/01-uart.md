# 01 — UART (and the asynchronous-serial core)

Status in competition: **Required**. Also the core for ~25 catalogue variants (RS-232/422/485, LIN, DMX512, MIDI, Modbus, NMEA, IrDA, S.BUS, UPDI …).

## 1. Physical layer

| Signal | Direction | Idle | Notes |
|---|---|---|---|
| TX | out | high ("mark") | Push-pull, 3.3 V |
| RX | in | high | Pull-up recommended so a disconnected line reads idle |
| RTS/CTS (optional) | out/in | active-low | Hardware flow control |

- **RS-232**: same framing, inverted and at ±3…15 V. Needs a level shifter (MAX3232-class) on a Pmod.
- **RS-422/485**: differential. RS-485 is half-duplex: our engine must drive a **driver-enable (DE)** pin high before the start bit and low only after the last stop bit has fully left.

## 2. Frame

```
idle ‾‾‾‾|_start_|d0|d1|d2|d3|d4|d5|d6|d7|[parity]|‾stop‾|‾(stop2)‾|‾ idle
```
| Field | Values |
|---|---|
| Start | 1 bit, always 0 |
| Data | 5–9 bits, **LSB first** |
| Parity (optional) | even, odd, mark (always 1), space (always 0) |
| Stop | 1, 1.5 or 2 bits, always 1 |
| Break | line held low longer than a whole frame |

## 3. Timing at 60 MHz

| Baud | Exact ticks/bit | Integer divider | Rate error |
|---|---|---|---|
| 9600 | 6250 | 6250 | 0 |
| 115 200 | 520.83 | 521 | −0.03 % |
| 1 000 000 | 60 | 60 | 0 |
| 31 250 (MIDI) | 1920 | 1920 | 0 |
| 250 000 (DMX) | 240 | 240 | 0 |

Receiver tolerance (computed, combined error of both clocks, 8N1): **±5.2 %** at 115 200 baud. The board clock (+92 ppm) is irrelevant here.

## 4. Transmitter

States: `IDLE → START → DATA(×n) → PARITY? → STOP(×s) → IDLE`
- Hold each state for one bit-time (divider).
- Parity: XOR of data bits as they are shifted.
- RS-485: set DE one bit-time before START; clear after STOP ends.

## 5. Receiver

States: `IDLE → START_CHECK → DATA → PARITY? → STOP → (push byte + flags) → IDLE`
1. In IDLE, wait for a falling edge (after the 2-flop synchroniser).
2. Wait ½ bit; if the line is high again, it was a glitch: back to IDLE.
3. Sample every bit-time at the centre (optionally 3-sample majority).
4. At STOP: if the sample is 0 → **framing error**; if the whole frame plus stop was 0 → **break**.
5. Push the byte with flags: framing error, parity error, overrun (FIFO full), break.

Re-arm on the *falling* edge only after the stop sample: a new start bit can follow immediately.

## 6. Hardware sketch

| Block | Size |
|---|---|
| Baud divider or NCO | 16-bit counter (32-bit accumulator for NCO) |
| Bit counter | 4 bits |
| Shift register | 9–10 bits |
| Parity | 1 flop |
| Synchroniser + edge detect | 3 flops |
| Glitch/majority | 2–3 flops |

## 7. On our engine

Already demonstrated: TX = 4 instructions, RX = 6 instructions, loopback passes in Python model and RTL.
- Parity: XOR accumulate (CRC unit with width 1).
- Break and line-idle detection: WAIT with timeout.
- RS-485 DE: one side-set pin.
- 9-bit data / multiprocessor mode: change the bit count.

## 8. Edge cases

- **Glitch on an idle line**: the mid-start re-check rejects it.
- **Back-to-back frames** with only 1 stop bit: never require extra idle.
- **Inverted UARTs** (S.BUS, some RS-232 conversions): invert in the pin mapping, not in software.
- **1.5 stop bits**: needs half-bit timing (delay field or divider ÷2).
- **Overrun**: FIFO full when a byte completes; set a sticky flag.

## 9. Verification

- Loopback at every standard rate; random bytes; all frame formats (5–9 bits, parity types, 1/2 stop).
- Rate-mismatch sweep: send at ±1 %, ±3 %, ±5 %; expect clean receive up to the computed tolerance.
- Inject glitches, framing errors and breaks.
- Decode captures with sigrok's `uart` decoder.

## Sources

- Our measured loopback (iss.py, engine.v); rate and tolerance numbers computed in `crc_check.py` run, 10 Dec 2026.
- Standard UART practice; RS-485 DE timing is general application practice (check transceiver datasheet).
