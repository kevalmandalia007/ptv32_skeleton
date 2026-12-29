# 09 — CAN 2.0A/B (Classical CAN)

Status in competition: **Suggested**. The hardest "slow" protocol: bit-level arbitration, resynchronisation, bit stuffing, CRC-15, ACK-in-frame and error confinement. Also the core for CANopen, J1939, DeviceNet and (as a stretch) CAN FD arbitration phase.

## 1. Physical layer

| Item | Value |
|---|---|
| Bus | Differential pair CANH/CANL, 120 Ω termination at both ends |
| Our side | Logic-level **TXD/RXD** through a transceiver (e.g. MCP2562/TJA1051-class, 3.3 V I/O) on a Pmod |
| Levels | **Dominant = logic 0** (driven), **recessive = logic 1** (released). Dominant always wins (wired-AND) |
| Rates | 125 k, 250 k, 500 k, 1 Mbit/s typical |
| Transceiver loop delay | TXD → bus → RXD, typically ≲ 250 ns (datasheet); must fit inside the propagation segment |

## 2. Bit timing

A bit is divided into time quanta (tq):
```
| Sync_Seg (1) | Prop_Seg (1–8) | Phase_Seg1 (1–8) | ↑ sample | Phase_Seg2 (1–8) |
```
- **Hard sync** at the start-of-frame edge; **resync** on later recessive→dominant edges, shifting PS1/PS2 by at most **SJW** tq.

Configurations computed for 60 MHz:

| Bit rate | Prescaler | tq | tq/bit | Sync + (Prop+PS1) + PS2 | Sample point |
|---|---|---|---|---|---|
| 1 Mbit/s | 3 | 50 ns | 20 | 1 + 15 + 4 | 80 % |
| 500 kbit/s | 5 | 83.3 ns | 24 | 1 + 18 + 5 | 79.2 % |
| 250 kbit/s | 10 | 167 ns | 24 | 1 + 18 + 5 | 79.2 % |
| 125 kbit/s | 20 | 333 ns | 24 | 1 + 18 + 5 | 79.2 % |

Check at 1 Mbit/s: Prop_Seg must cover 2 × (bus delay + transceiver loop + our I/O ≈ 2 ticks + pads). With 15 tq (750 ns) for Prop+PS1 there is room on a short bench bus.

## 3. Frames

**Data frame, standard (11-bit ID):**
```
SOF(0) | ID[10:0] | RTR | IDE(0) | r0 | DLC[3:0] | DATA 0–8 bytes | CRC[14:0] | CRC delim(1) | ACK slot | ACK delim(1) | EOF 7×1 | IFS 3×1
```
**Extended (29-bit ID):** `SOF | ID[28:18] | SRR(1) | IDE(1) | ID[17:0] | RTR | r1 | r0 | DLC | …`

- Fields are **MSB first**.
- RTR = 0 data frame, 1 remote frame.
- DLC > 8 means 8 bytes in Classical CAN.
- **CRC-15**: poly 0x4599, init 0, over SOF through data (destuffed bits). Check value 0x059E for "123456789" (verified).
- **Bit stuffing**: after 5 identical bits, insert the complement, from SOF through the CRC sequence. CRC delimiter, ACK and EOF are not stuffed.

## 4. Arbitration

Every transmitter reads back each bit it sends. Sent recessive (1) but read dominant (0) during the ID/RTR field → lost arbitration: stop transmitting, become a receiver, retry later. Lower ID = higher priority. A data frame beats a remote frame with the same ID.

## 5. Acknowledge

The transmitter sends the ACK slot recessive. **Every receiver that got a correct CRC drives it dominant.** No dominant ACK → ACK error at the transmitter (with no other node on the bus, our transmitter will see ACK errors forever: for a lone demo, run a second node or loop with ACK enabled).

## 6. Error handling

| Error | Detected by |
|---|---|
| Bit error | Transmitter reads a different value than it sent (outside arbitration/ACK) |
| Stuff error | Six identical bits in a stuffed field |
| CRC error | CRC mismatch (reported after ACK delimiter) |
| Form error | Fixed-format bit (delimiters, EOF) wrong |
| ACK error | Transmitter sees no dominant ACK |

- **Error frame**: active error flag = 6 dominant bits (deliberately breaks stuffing so everyone notices), then 8 recessive delimiter bits. Error-passive nodes send 6 recessive bits instead.
- **Fault confinement**: transmit (TEC) and receive (REC) error counters. Error-active while both < 128; error-passive when either ≥ 128; **bus-off** when TEC > 255. Recovery from bus-off: 128 occurrences of 11 consecutive recessive bits.

## 7. Receiver/transmitter design

1. Bit-timing unit: tq counter, segment state, sample at end of PS1, resync on edges (SJW limit).
2. Destuffer/stuffer (run counter 3 bits).
3. Frame FSM following the field layout; DLC sets the data length.
4. CRC-15 on the fly.
5. Transmit path compares TX vs RX at every sample point (arbitration and bit error).
6. ACK insertion when receiving a correct frame.
7. Error counters and error-frame generator.

## 8. On our engine

Hard to do purely in software at 1 Mbit/s with only 20 tq per bit, because arbitration, stuffing, CRC and resync all act every bit. Plan: line-coder unit in "CAN mode" (stuff/destuff + compare), CRC unit with 15-bit poly, condition unit for "TX ≠ RX". The engine program then handles fields, DLC and ACK. Run 125–500 kbit/s first.

## 9. Verification

Python CAN frame builder (stuffing + CRC); cocotb two-node arbitration tests; error-frame injection; real bus with a USB-CAN adapter or a second MCU with CAN and transceivers; sigrok `can` decoder.

## Sources

Bit-timing segments, SJW, stuffing, CRC-15 polynomial: Bosch CAN 2.0 specification as summarised in the competition research notes; error-counter thresholds and bus-off recovery: CAN 2.0 / ISO 11898-1 standard behaviour. Bit-timing table and CRC check value computed in our script (10 Dec 2026).
