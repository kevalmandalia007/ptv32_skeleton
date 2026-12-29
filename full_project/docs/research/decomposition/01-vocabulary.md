# Protocol decomposition: vocabulary (primitives, axes, bricks)

Every protocol record uses only these codes, so all cross-protocol statistics are exact counts. Generated from vocab.py.


## Pin primitives

| Code | Name | Definition | Used by |
|---|---|---|---|
| `P.DRV` | Drive level | Drive one or more pins to a value (push-pull). | 105 |
| `P.OD` | Open-drain write | Pull a shared line low or release it (wired-AND); 'release' lets a pull-up or another device decide the level. | 24 |
| `P.DIR` | Direction change | Switch a pin between driving and listening during a transaction (bus turnaround, tri-state when deselected). | 24 |
| `P.SMP` | Sample | Read the level of one or more pins into the data path. | 125 |
| `P.PAR` | Parallel lanes | Move a multi-bit word over several data pins at once (2, 4, 6, 8+ lanes). | 12 |
| `P.CMP` | Complementary / multi-phase drive | Drive two or more pins together in fixed relation (differential pair, H-bridge, bipolar A/B lines, J/K/SE0 states). | 7 |
| `P.INV` | Polarity inversion | Signal uses inverted logic on the wire; invert at the pin. | 6 |
| `P.CLKO` | Clock output | We generate the clock line (we are the timing master on a clocked bus). | 48 |
| `P.DE` | Transceiver enable | Drive an external transceiver's driver-enable/RTS/TX-inhibit line around our own transmissions. | 14 |
| `P.MODE` | Pin-mode switch | Change a pin between open-drain and push-pull (or drive strength) in the middle of a frame. | 3 |
| `P.SHR` | Shared pin, two timelines | The same wire is driven by one sequence while another sequence listens to it (e.g. transmitter + independent monitor/receiver on one line). | 6 |

## Time primitives

| Code | Name | Definition | Used by |
|---|---|---|---|
| `T.DLY` | Fixed delay | Hold the current state for N ticks. | 97 |
| `T.RATE` | Bit-rate divider | Derive the bit/symbol period from the system clock with an integer divider. | 81 |
| `T.FRAC` | Fractional rate | Bit period is not an integer number of ticks; needs a fractional divider / NCO (±1 tick jitter) or accepted rounding error that matters. | 15 |
| `T.WLV` | Wait for level | Stall until a pin reaches a level. | 30 |
| `T.WEDG` | Wait for edge | Stall until a pin changes (rising, falling or either). | 86 |
| `T.WPAT` | Wait for pin pattern | Stall until a condition over several pins (or a pin and a state) is true, e.g. SDA falls while SCL is high, both lines low (SE0), value/mask match. | 15 |
| `T.TOUT` | Timeout | Abort a wait after a bound and take an error path. | 42 |
| `T.TS` | Timestamp | Capture a free-running counter at an event (edge) with fixed latency. | 22 |
| `T.MEAS` | Measure interval | Measure the time between two events (pulse width, period). | 30 |
| `T.SCHED` | Scheduled event | Make an output change happen at an absolute/periodic time (PPS edge, frame cadence, keep-alive, poll cycle). | 15 |
| `T.IDLE` | Idle/gap detection | Detect that a line has been quiet (no edges) for at least N. | 21 |
| `T.LONG` | Long duration | A single timing interval much longer than a bit-time scale field can hold (ms to s); needs a wide timer, prescaler or nested loop. | 72 |
| `T.FOLW` | Follow partner clock | Act on edges of a clock driven by the other side. | 16 |
| `T.ASYNC` | Start-edge sync + mid-bit sampling | Asynchronous framing: synchronise on a start edge, then sample at bit centres using our own rate. | 31 |
| `T.DPLL` | Clock recovery | Recover bit timing from data transitions and keep re-aligning (digital PLL / resynchronisation). | 11 |
| `T.DVAR` | Data-dependent duration (TX) | A data value selects how long a level is held (pulse width / pulse distance / period). | 26 |
| `T.CLS` | Duration classification (RX) | Turn a measured duration into a symbol by thresholds or arithmetic. | 15 |
| `T.LRN` | Rate learning | Learn the partner's bit/tick length from a known pattern (auto-baud, calibration pulse). | 6 |
| `T.FILT` | Glitch filter / debounce | Ignore input changes shorter than N ticks. | 7 |
| `T.RSW` | Rate switch mid-stream | Change the bit rate inside a frame or between phases of one session (CAN FD BRS, SD init, Hs-mode, 5-baud init). | 9 |
| `T.KEEP` | Bounded stall / continuous stream | The waveform must never pause longer than a bound (or must keep a continuous stream); FIFO underrun or a stall must leave the line in a safe state or keep generating idle/refresh. | 16 |

## Bit primitives

| Code | Name | Definition | Used by |
|---|---|---|---|
| `B.SHO` | Shift out | Serialise bits from a register to the line (1 or more bits per step). | 109 |
| `B.SHI` | Shift in | Deserialise bits from the line into a register. | 111 |
| `B.ORD` | Bit order control | LSB-first vs MSB-first, possibly different per field (needs bit-reverse). | 95 |
| `B.CNT` | Count bits/bytes/loops | Counters for bits per word, words per frame, repeats. | 129 |
| `B.NRZI` | NRZI | Bit value carried by presence/absence of a transition. | 3 |
| `B.MAN` | Manchester / bi-phase-L | Every bit has a mid-bit transition whose direction is the value. | 7 |
| `B.BMC` | Biphase-mark / differential Manchester | Transition at every bit boundary; extra mid-bit transition encodes one value. | 3 |
| `B.RZ` | Return-to-zero / pulse-per-bit | Each bit is a pulse that returns to an idle/null level inside the bit (ARINC RZ, IrDA 3/16 pulse, KNX 35 µs pulse). | 3 |
| `B.BLK` | Block code / table code | Groups of bits map to code words through a table (4b5b, GCR, encoded EUID). | 3 |
| `B.STF` | Bit stuffing | Insert/remove an extra bit after a run of N identical bits (or N ones). | 5 |
| `B.ESC` | Byte stuffing / escaping | Insert/remove an escape byte before reserved byte values. | 1 |
| `B.CAR` | Carrier modulation | Gate a carrier frequency on/off with the data (IR 36–40 kHz). | 4 |
| `B.RB` | Read-back compare | Compare the level we are driving with the level we read on the same wire, in the same bit (arbitration, collision, bit-error). | 16 |
| `B.MSYM` | Non-binary / special symbols | Alphabet larger than {0,1}: markers, sync/leader symbols, K-codes, tri-state digits, deliberate code violations. | 22 |
| `B.PSEL` | Value selects pin | The data value selects WHICH pin pulses or is driven (Wiegand D0/D1, ARINC HI/LO lines, complementary RX outputs). | 2 |

## Integrity primitives

| Code | Name | Definition | Used by |
|---|---|---|---|
| `I.PAR` | Parity | Even/odd/mark/space parity bit(s), incl. multi-bit parity schemes over sub-fields. | 33 |
| `I.CRC` | CRC | Cyclic redundancy check of programmable width/polynomial/init/reflection, updated bit by bit. | 33 |
| `I.SUM` | Arithmetic checksum | Sum, two's-complement sum, inverted carry-wrap sum, LRC. | 11 |
| `I.XOR` | XOR checksum | Byte/nibble XOR (incl. NOT-XOR and compressed XOR). | 6 |
| `I.CPL` | Complement / redundancy check | A field followed by its inverse, or data sent twice. | 6 |

## Frame primitives

| Code | Name | Definition | Used by |
|---|---|---|---|
| `F.STB` | Start bit | Per-character start bit (async or clocked). | 37 |
| `F.STP` | Stop bit / guard time | Per-character stop bit(s) or guard interval. | 34 |
| `F.COND` | Bus condition by pin relation | Frame boundaries signalled by a relation between lines (I2C START/STOP, USB SE0, escape toggles while clock high). | 17 |
| `F.BRK` | Break | A deliberately over-long dominant/low period marks a frame start (LIN, DMX, UPDI, SDI-12, K-line). | 9 |
| `F.PRE` | Preamble / sync pattern / delimiter word | A known bit pattern or symbol marks frame start (preamble, SFD, SYNC, flag, FAS, leader, SOF). | 52 |
| `F.RST` | Reset / init / latch pulse | Special pulse or sequence that resets or selects the partner (1-Wire reset, line reset, latch gap, wake-up, entry key). | 20 |
| `F.CS` | Select / strobe / latch line | A dedicated line frames or strobes data (CS, LAT, STB, E, nStrobe, RX_DV). | 18 |
| `F.LEN` | Length field | Frame length comes from a header field. | 9 |
| `F.TERM` | Terminator / end symbol | A delimiter value or symbol ends the frame (CR LF, 0x16, EOP, EOM bit, flag). | 17 |
| `F.GAP` | Gap-delimited | Frames separated by a minimum silence. | 15 |
| `F.FIX` | Fixed length | Frame length is fixed by the protocol. | 17 |
| `F.HIER` | Multi-level framing | Frames grouped into multiframes/superframes/blocks with their own alignment. | 12 |

## Control primitives

| Code | Name | Definition | Used by |
|---|---|---|---|
| `C.BR` | Branch on received data | Next action depends on a received bit/field (ACK/NACK, opcode, PID, mode code). | 41 |
| `C.ADR` | Address / ID filter | Compare a received address/ID against our own to decide whether to respond. | 22 |
| `C.TURN` | Ownership turnaround | Protocol defines when the other side takes over the line. | 33 |
| `C.RESP` | Response deadline | We must start answering within a bounded time after the partner's frame. | 20 |
| `C.INBIT` | In-bit response | We must react inside the same bit-time as the partner (ACK slot, arbitration, read slot, error signal). | 8 |
| `C.HS` | Ready/busy handshake | Flow control by a partner level (clock stretching, BUSY, ready line, busy-on-data, status polling). | 22 |
| `C.ARB` | Arbitration / collision handling | Multiple transmitters; resolve by wired-AND priority or detect collision and back off. | 14 |
| `C.SEQ` | Scripted multi-step sequence | Long command/initialisation sequences or state machines above the frame level. | 32 |
| `C.CMD` | Host command transaction | Transactions are built live from host commands (start/write/read/stop...). | 39 |
| `C.IRQ` | Notify host | Asynchronous event/status to the host (interrupt, alert, error). | 25 |
| `C.MENG` | Multiple timelines | The protocol needs two or more independent timing sequences at once (full-duplex async, clock + data on different cadences, capture + trigger). | 26 |

## Data primitives

| Code | Name | Definition | Used by |
|---|---|---|---|
| `D.FIFO` | Stream via FIFO | Data flows between host and engine through FIFOs. | 134 |
| `D.BUF` | On-chip buffer | Needs a frame/packet/table buffer larger than a FIFO (throughput above host link, or table lookup by partner). | 19 |
| `D.PRL` | Pre-loaded response | Reply data must be staged before the partner asks (target faster than host). | 12 |
| `D.LUT` | Lookup table | Small table translation in the data path (code tables, state tables). | 7 |
| `D.ARITH` | Arithmetic / compare | Add, subtract, compare with threshold, scale, invert on data or timestamps inside the engine. | 20 |

## Axis `tr`: Timing reference: who decides when bits happen

| Value | Meaning |
|---|---|
| OWN | We generate the clock / bit timing as master (source-synchronous controller). |
| FOLLOW | Partner drives a clock; we act on its edges. |
| ASYNC | Both sides use a nominal rate; re-sync on each character's start edge. |
| RECOV | Timing recovered continuously from data transitions (self-clocked). |
| DUR | Time intervals themselves carry the data (pulse width/position/period). |
| ABS | Events must happen at absolute/periodic times (time-of-day, cadence). |
| STROBE | No fixed bit rate: each word is paced by a strobe/handshake. |

## Axis `sc`: Symbol code: bit to waveform mapping

| Value | Meaning |
|---|---|
| NRZ | Level = value for a fixed slot. |
| NRZI | Transition = value. |
| MAN | Manchester / bi-phase-L. |
| BMC | Biphase-mark / differential Manchester. |
| RZ | Return-to-zero / pulse-per-bit. |
| PW | Pulse width. |
| PD | Pulse distance / position / period. |
| PAR | Parallel word on lanes. |
| BLK | Block code (4b5b, GCR). |
| MULTI | Multi-symbol alphabet (markers, tri-state, K-codes). |
| EVENT | Single events/edges (PPS, counts). |

## Axis `em`: Electrical mode on our pins

| Value | Meaning |
|---|---|
| PP | Push-pull output. |
| IN | Input only. |
| OD | Open-drain shared line. |
| TA | Bidirectional with turnaround. |
| XCVR | External transceiver: logic TX/RX(/DE). |
| CMP | We drive complementary/multi-phase outputs. |
| PARB | Parallel bus. |

## Axis `ip`: Interaction pattern

| Value | Meaning |
|---|---|
| SIMPLEX | One direction only. |
| HALF | Request/response on shared medium. |
| FULL | Both directions at once. |
| MDROP | Multi-drop, addressed targets. |
| MMASTER | Multi-master with arbitration. |
| BCAST | Broadcast. |
| INBIT | Responses inside a bit-time. |

## Lego bricks (recurring compositions, assigned by rule)

| Brick | Name | Definition |
|---|---|---|
| K01 | Clocked shift, own clock | We toggle a clock and shift data out/in on its edges. |
| K02 | Clocked shift, partner clock | We shift on edges of the partner's clock. |
| K03 | Async character | Start-bit framed character at a nominal rate. |
| K04 | Open-drain bit with feedback | Pull low / release, then wait for or read back the real line level. |
| K05 | Line turnaround | Ownership of a wire changes inside a transaction (pin direction, transceiver enable). |
| K06 | Duration-coded transmit | Data selects how long a level is held. |
| K07 | Duration-coded receive | Edges are timed and durations turned into symbols. |
| K08 | Self-clocked line code | Transitions carry timing; receiver recovers the clock. |
| K09 | Stuffing / escaping | Extra bits or bytes inserted to keep transitions or transparency. |
| K10 | Integrity accumulator | Running parity/CRC/checksum over transmitted or received data. |
| K11 | Delimiter detect/generate | Frame boundaries by conditions, breaks, patterns or gaps. |
| K12 | Event timestamp / measure | Capture event times and measure intervals. |
| K13 | Parallel lanes | Several data pins move together. |
| K14 | Autonomous target response | Answer the partner faster than the host can (address filter + preloaded reply). |
| K15 | Arbitration / read-back | Wired-AND priority or collision detection by reading our own bits. |
| K16 | Host command transaction | Live, host-composed transactions via a dispatcher. |
| K17 | No-underrun stream | Waveform must not stall (continuous stream or bounded pause). |
| K18 | Multiple timelines | Needs more than one independent sequencer. |
| K19 | Mid-stream rate/mode switch | Bit rate or pin mode changes inside a session. |
| K20 | Long-interval timing | Intervals of ms to seconds. |
| K21 | Modulated / multi-pin symbol drive | Carrier gating, complementary drive, or value-selects-pin. |
| K22 | Scheduled / absolute-time output | Outputs tied to absolute time or fixed cadence. |

## Record fields

| Field | Meaning |
|---|---|
| bt | ticks per bit/symbol/unit at the rate we intend to run |
| st | pin-time events per unit (each needs its own moment) |
| ops | data operations per unit if done by program (shift, CRC, stuff, parity, NRZI, compare) |
| br | data-dependent decisions per unit |
| dl | tightest deadline in ticks the engine must meet (None = host-paced) |
| md | longest single interval in ticks the engine must time |
| micro | per-unit micro-sequence in primitive notation |
| split | what the engine must own vs what the host can own |

## Audit corrections applied

| ID | Field | Action | Value | Reason |
|---|---|---|---|---|
| 11 | prims | add | P.CLKO | Device role generates the PS/2 clock (open-drain). |
| 24 | prims | add | P.CLKO | TX side provides TXC to the LIU when we own timing. |
| 25 | prims | add | P.CLKO | TX side provides TXC to the LIU when we own timing. |
| 86 | prims | add | P.CLKO | When we own timing we drive TXC. |
| 101 | tr | add | ASYNC | Bidirectional DShot telemetry reply is start-synchronised. |
| 108 | tr | add | ASYNC | DALI frames start with a start bit; decoded by edge-sync + delayed sampling. |
| 106 | sc | add | MULTI | SOF/EOD/EOF are special symbols. |
| 33 | ip | add | MMASTER | PMBus inherits SMBus multi-master arbitration. |
| 122 | ip | add | INBIT | ADB service request is signalled inside the command stop bit. |
| 54 | dl | set | None | UPDI guard time is a minimum gap, not a response deadline. |
| 77 | dl | set | None | The 15 ms response limit binds the sensor, not us. |
| 97 | md | set | 1000 | Quadrature uses the free-running counter for timestamps; no long interval is timed. |
| 108 | integ | set | send-twice redundancy for configuration commands; no checksum | Text contradicted I.CPL. |
| 4 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 5 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 6 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 28 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 29 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 30 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 34 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 35 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 36 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 37 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 38 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 46 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 54 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 56 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 58 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 59 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 60 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 61 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 70 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 73 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 76 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 78 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 80 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 81 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 83 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 91 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 103 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 115 | prims | add | T.LONG | Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times). |
| 15 | prims | remove | T.LONG | Longest interval fits in 16 bits (<= 1.09 ms). |
| 62 | prims | remove | T.LONG | Longest interval fits in 16 bits (<= 1.09 ms). |
| 88 | prims | remove | T.LONG | Longest interval fits in 16 bits (<= 1.09 ms). |
| 89 | prims | remove | T.LONG | Longest interval fits in 16 bits (<= 1.09 ms). |

## Accepted exceptions

- 134: P.CLKO without timing reference OWN: XCLK is a free-running reference clock for the camera; data timing follows PCLK.
- 101: Deadline set without C.RESP: the line must be turned around (C.TURN) before the ESC replies ~30 us later.
- (61, 96, 98, 99, 100): No bit shifting: these carry one scalar per pulse (duty, distance, step interval, servo position, PPM channel) -> 'duration operand from FIFO', not a bitstream.
