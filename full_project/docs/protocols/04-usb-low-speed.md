# 04 — USB low-speed (1.5 Mbit/s), device and host

Status in competition: **Stretch goal**. Hardest of the required/stretch set because of turnaround timing.

## 1. Physical layer

| Item | Value |
|---|---|
| Wires | D+ and D− (half-duplex), plus VBUS and GND |
| Signal levels | Low 0.0–0.3 V, high 2.8–3.6 V (3.3 V logic works); lines are not terminated |
| Speed identification | **Low-speed device puts 1.5 kΩ pull-up on D−** (full-speed puts it on D+) |
| Host | 15 kΩ pull-downs on both lines |
| Edge rate | LS transmitters have deliberately slow edges (75–300 ns rise/fall) |
| Series resistors | Typically ~27–33 Ω per line (common practice) |
| Bit rate | 1.5 Mbit/s **±1.5 %** → exactly 40 ticks/bit at 60 MHz |

## 2. Line states (low-speed)

| State | D+ | D− | Meaning |
|---|---|---|---|
| J (idle) | low | high | Idle; NRZI level |
| K | high | low | Opposite NRZI level |
| SE0 | low | low | End of packet, reset, disconnect |
| SE1 | high | high | Illegal |

## 3. Encoding

- **NRZI:** a 0 bit = change between J and K; a 1 bit = stay.
- **Bit stuffing:** after six consecutive 1s (before NRZI), insert a 0. Receiver removes it; seven 1s = error.
- All fields **LSB first**.

## 4. Packet structure

```
SYNC (KJKJKJKK) | PID (8) | fields | CRC | EOP (SE0 for 2 bit-times, then J for 1 bit-time)
```
- SYNC decodes to `00000001`.
- **PID byte** = 4-bit PID in the low nibble, its complement in the high nibble (check both).

| Packet | PID (4-bit) | PID byte |
|---|---|---|
| OUT | 0001 | 0xE1 |
| IN | 1001 | 0x69 |
| SOF | 0101 | 0xA5 |
| SETUP | 1101 | 0x2D |
| DATA0 | 0011 | 0xC3 |
| DATA1 | 1011 | 0x4B |
| ACK | 0010 | 0xD2 |
| NAK | 1010 | 0x5A |
| STALL | 1110 | 0x1E |
| PRE | 1100 | 0x3C |

| Packet type | Contents |
|---|---|
| Token (SETUP/IN/OUT) | PID, ADDR (7), ENDP (4), CRC5 |
| Data (DATA0/1) | PID, 0–8 bytes (low-speed limit), CRC16 |
| Handshake | PID only |

**CRCs** (verified, see `00-common-building-blocks.md`): CRC5 poly 0x05, init 0x1F, residue `01100`; CRC16 poly 0x8005, init 0xFFFF, residue 0x800D. Example: token ADDR = 0, ENDP = 0 → CRC5 `00010`.

## 5. Transactions (low-speed allows only control and interrupt transfers)

```
Control write:  SETUP+DATA0(8 bytes)+ACK | OUT/DATA1+ACK ... | IN/DATA1(0 bytes)+ACK (status)
Control read:   SETUP+DATA0(8 bytes)+ACK | IN/DATA1+ACK ... | OUT/DATA1(0 bytes)+ACK (status)
Interrupt IN:   IN token → device sends DATAx (or NAK if nothing) → host ACK
```
- Data toggles DATA0/DATA1 per endpoint; a repeated packet keeps the same toggle.

## 6. Bus events

| Event | Rule |
|---|---|
| Reset | Host drives SE0 for ≥ 10 ms; a device may treat SE0 > 2.5 µs as reset |
| Suspend | Device suspends after 3 ms of idle |
| Keep-alive (LS only) | Hub sends an EOP at least once per 1 ms frame instead of SOF |
| Turnaround | The device must start responding within a few bit-times of the host's EOP, and the host times out after ~16–18 bit-times (exact limits: USB 2.0 §7.1.18; verify before final design) |

## 7. The hard part: turnaround

A device has only a few microseconds (a handful of 667 ns bit-times; 40 ticks each) to answer an IN token. The RP2350 host cannot decide in that time. Therefore:
- The engine **auto-responds**: for each endpoint, a pre-loaded DATA packet (with CRC16 already computed) or an automatic NAK if empty.
- ACK to host's DATA (OUT/SETUP) packets: sent by the engine immediately if CRC is OK and buffer is free; otherwise NAK.
- The host (RP2350 software) handles the enumeration logic (descriptors, SET_ADDRESS) using the SETUP packets that the engine forwards.

## 8. Receiver

1. Detect SOP: J→K transition.
2. Digital PLL: resync bit phase on every transition; sample at the centre (tick 20 of 40). Transitions are guaranteed at least every 7 bits (stuffing), so ±1.5 % drift stays within ~4 ticks.
3. NRZI decode, destuff, shift LSB-first.
4. Detect SE0 (both lines low, using the condition unit) → end of packet; check CRC residue.

## 9. Transmitter

Drive the NRZI-encoded, stuffed stream from a pre-built packet; finish with SE0 for 2 bit-times (80 ticks), J for 1 bit-time, then release both lines (high-Z; the pull-up holds J).

## 10. Hardware sketch

DPLL (6-bit phase counter), NRZI encoder/decoder (1 flop), stuffing counter (3 bits), CRC5/16 (shared programmable CRC), packet buffer per endpoint (8 bytes + PID), SE0 detector, response state machine.

## 11. On our engine

Needs the line-coder unit (NRZI + stuff/destuff), the CRC unit and the condition unit (SE0 = pattern "both low"). 40 ticks/bit leaves room for a few instructions per bit only if those helpers do the per-bit work. Host-side stack on the RP2350.

## 12. Verification

Python packet generator/decoder; cocotb tests per PID; sigrok `usb_signalling` and `usb_packet` decoders; final test against a real host PC on the FPGA (enumerate as a simple HID device).

## Sources

- Signalling rates and line-state table: Wikipedia "USB communications" and HandWiki mirror (10 Dec 2026 search).
- SYNC/EOP/keep-alive: USB 2.0 specification excerpts (lintech.org copy), CherryUSB docs.
- 1.5 Mbit/s ±1.5 %: Avago ADNS-7700 datasheet USB timing table.
- Reset (≥10 ms drive, >2.5 µs detect) and suspend (3 ms): USB 2.0 spec excerpt (studfile.net), TI SPRAAT5 checklist.
- CRC parameters and residues: computed and checked against published check values.
