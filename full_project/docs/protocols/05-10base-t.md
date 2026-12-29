# 05 — 10BASE-T Ethernet

Status in competition: **Stretch goal**. Tightest timing in our required/stretch set: 6 ticks per bit.

## 1. Physical layer

| Item | Value |
|---|---|
| Medium | Two twisted pairs: TD± (transmit), RD± (receive), 100 Ω |
| Isolation | **Magnetics (1:1 transformer) required** on both pairs |
| Transmit | Differential, roughly ±2.5 V peak into 100 Ω. Hobby designs drive the transformer from two (or four, with pre-emphasis) logic pins through resistors |
| Pre-emphasis | Classic PHYs add a second signal pair delayed by 50 ns (half a bit). At 60 MHz, **50 ns is exactly 3 ticks** |
| Receive | Differential comparator / line receiver needed (our pads are single-ended) |
| Clock accuracy | **±100 ppm** (board's RP2350 clock measured +92 ppm → use a dedicated oscillator) |

## 2. Encoding

- **Manchester**: every 100 ns bit has a mid-bit transition; the direction encodes the value (IEEE 802.3 convention: 1 = low→high in the middle; check polarity on the bench).
- Half-bit = 50 ns = **3 ticks**.
- Bytes are sent **LSB first**.

## 3. Frame

```
Preamble 7×0x55 | SFD 0xD5 | DA 6 | SA 6 | Type/Length 2 | Payload 46–1500 | FCS 4 | (start of idle)
```
| Field | Notes |
|---|---|
| Preamble | 56 bits of 1010… for receiver lock |
| SFD | 0xD5: last bits `…10101011` on the wire |
| Payload | Pad to 46 bytes minimum (frame ≥ 64 bytes excluding preamble) |
| FCS | CRC-32 (poly 0x04C11DB7, reflected, init and xorout 0xFFFFFFFF), sent LSB first; receiver residue 0xC704DD7B (register form) |
| Inter-frame gap | ≥ 96 bit-times = 9.6 µs = 576 ticks |
| End of frame | "Start of idle" (TP_IDL): a final positive pulse of about 2.5–4.5 bit-times, then 0 V |

## 4. Link integrity

- With no traffic, send a **Normal Link Pulse** (≈ 100 ns positive pulse) every **16 ± 8 ms**.
- The partner declares link failure if it sees neither pulses nor data for a while (link-loss timer, tens of milliseconds; check clause 14).
- A partner that autonegotiates falls back to "parallel detection" on seeing plain NLPs and runs 10 Mbit/s **half-duplex**. Full duplex needs autonegotiation's Fast Link Pulse bursts (verify FLP timing before attempting).
- Jabber: transmitter must stop after ~20–150 ms of continuous transmission (one PHY uses 26 ms).

## 5. Transmitter

1. Wait for inter-frame gap.
2. Send preamble + SFD + frame bytes + FCS, each bit as two 3-tick halves.
3. Send TP_IDL pulse, return to 0 V.
4. Keep the NLP timer running whenever idle.

**Data supply:** 10 Mbit/s = 1.25 MB/s; a 32-bit word every 3.2 µs. Our host link may not keep up mid-frame, so **buffer the whole frame on-chip** (up to 1518 bytes needs SRAM) or limit frames to what fits.

## 6. Receiver (6 samples per bit)

1. Squelch/carrier detect: activity on RD.
2. Lock on preamble: edges every 3 ticks.
3. Decode: after each mid-bit edge, ignore edges for 4–5 ticks (boundary edges arrive at +3); the next edge after that window is the next mid-bit edge. Its direction = the bit.
4. Detect SFD, then shift bytes LSB-first, CRC-32 on the fly, check residue at end of carrier.

Margin: boundary edges at 3 ticks, mid-bit at 6; a window threshold at 4.5 ticks leaves ±1.5 ticks (±25 ns) for jitter and quantisation. Tight but plausible on short cables.

## 7. Half-duplex rules (if not full duplex)

Carrier sense before sending; collision = receiving while transmitting → send 32-bit jam, back off (truncated binary exponential), retry up to 16 times.

## 8. Hardware sketch

Manchester encoder (3-tick half-bit counter), pre-emphasis output pair, Manchester decoder with edge-window logic, CRC-32, NLP timer (≈ 1 M ticks), frame buffer, IFG counter.

## 9. On our engine

Requires the Manchester line coder and CRC unit in hardware; the engine program handles framing (preamble, SFD, length, gap). Realistic first goal: **transmit-only** UDP frames to a PC (send-only needs no receiver), then add receive.

## 10. Verification

Python frame builder (verify FCS against Python's `zlib.crc32`); simulation of the Manchester waveform; on the FPGA, a PC running Wireshark on a direct link; check link LED from NLPs alone first.

## Sources

- Frame layout, Manchester at 20 Mbaud half-bits, link pulse every 16 ms: PoC||GTFO 17:05 (10BASE-T article).
- NLP 16 ± 8 ms: UNH-IOL 10BASE-T MAU notes.
- 100 ns pulse, 26 ms jabber, 50 ns pre-emphasis: US patent 5,754,764 (PHY description).
- TP_IDL 2.5–4.5 BT: US patent 6,222,852.
- CRC-32 parameters and residue: computed, checked against published check value.
- ±100 ppm and board clock +92 ppm: Jane Street competition post.
