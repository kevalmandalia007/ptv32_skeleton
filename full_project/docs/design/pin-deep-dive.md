# Pin Deep Dive — reference, 10 Dec 2026

Sources: Tiny Tapeout IHP 25b datasheet (multiplexer and pinout sections), TT MicroPython SDK README, TT ETR demo-board guide, TT pinouts spec, Jane Street post. Items marked (verify) are conventions or older-chip facts to confirm against the 27a chip and demo-board schematics.

## 1. Inside the chip: the multiplexer

| Fact | Detail |
|---|---|
| Selection pins | `ctrl_ena`, `ctrl_sel_inc`, `ctrl_sel_rst_n` (driven by the RP2350, not by us) |
| Address counter | 10 flip-flops; `sel_rst_n` low → address 0; each `sel_inc` pulse → +1 |
| Shared "spine" | Carries `ena`, address, `ui_in` (10 bits incl. clk and rst_n), `uio_in` to every mux unit |
| Our design selected | Our `clk`, `rst_n`, `ui_in`, `uio_in` are buffered from the spine; our `uo_out`, `uio_out`, `uio_oe` drive the spine through tristate buffers |
| Our design not selected | Inputs tied to 0, outputs disconnected (IHP 25b). On the 2027 shuttle, Jane Street says deselected designs **lose power and state** |
| clk and rst_n | Internally just two more bits of the pad input bus — not a special clock pad |

## 2. Master pin table

| Our port | Dir | Package pin (IHP 25b, verify for 27a) | Demo board connections | TT convention | Our proposed use |
|---|---|---|---|---|---|
| `ui_in[0]` | in | 41 | RP2350 GPIO, DIP switch, INPUT Pmod | — | IN0 |
| `ui_in[1]` | in | 42 | same | UART RX opt. B (doc variant) | IN1 |
| `ui_in[2]` | in | 43 | same | — | IN2 |
| `ui_in[3]` | in | 44 | same | **UART RX via RP2350 (opt. A)** | IN3 / UART RX |
| `ui_in[4]` | in | 45 | same | SNES pad LATCH | IN4 |
| `ui_in[5]` | in | 46 | same | SNES pad CLOCK | HOST_MOSI |
| `ui_in[6]` | in | 47 | same | SNES pad DATA | HOST_SCK |
| `ui_in[7]` | in | 48 | same | UART RX opt. B (doc variant) | HOST_CS |
| `uo_out[0]` | out | 9 | RP2350 GPIO, 7-seg segment, OUTPUT Pmod | UART TX opt. B | OUT0 |
| `uo_out[1]`–`[3]` | out | 10–12 | same | — | OUT1–OUT3 |
| `uo_out[4]` | out | 13 | same | **UART TX via RP2350 (opt. A)** | OUT4 / UART TX |
| `uo_out[5]` | out | 14 | same | — | OUT5 |
| `uo_out[6]` | out | 15 | same | — | HOST_IRQ |
| `uo_out[7]` | out | 16 | same (7-seg decimal point, verify) | — | HOST_MISO |
| `uio[0]`–`[3]` | bidir | 33–36 | RP2350 GPIO, BIDIR Pmod top row | SPI / UART / I2C Pmod row A | Protocol bidir |
| `uio[4]`–`[7]` | bidir | 37–40 | RP2350 GPIO, BIDIR Pmod bottom row | SPI / UART / I2C Pmod row B | Protocol bidir |
| `rst_n` | in | 49 | RP2350 GPIO + reset button | — | Reset |
| `clk` | in | 50 | RP2350 PWM clock (60 MHz) | — | Clock |

The pinouts spec currently gives two different "option B" UART pairs (`ui_in[1]`/`uo_out[0]` and `ui_in[7]`/`uo_out[0]`). We use option A (`ui_in[3]`/`uo_out[4]`), which both versions agree on.

## 3. Who can drive each pin (contention rules)

| Pin group | Possible drivers | Rule |
|---|---|---|
| `ui_in` | RP2350 (in `ASIC_RP_CONTROL`), DIP switches, INPUT Pmod device | Exactly one driver per pin. DIP switches off; disconnect INPUT Pmod during shuttle detection |
| `uo_out` | Only our chip | Always safe; RP2350, 7-seg and OUTPUT Pmod only listen |
| `uio` | Our chip (`uio_oe=1`), RP2350 (`uio_oe_pico=1`), BIDIR Pmod device | Per pin, at most one active driver. Both sides must agree on direction. Open-drain lines: nobody ever drives high |
| `clk`, `rst_n` | RP2350 (+ reset button) | Never driven by us |

## 4. Design rules derived from the pins

1. Register every output, including every `uio_oe` bit (no glitches on the wire).
2. In reset, force all `uio_oe = 0` (never drive a bidir pin until configured).
3. Synchronise every input with 2 flops; the host link is asynchronous too.
4. Host-link clock ≤ clk/4 (≈ 15 MHz) for reliable oversampling; plan ~1–5 MHz.
5. Pin-remap crossbar so any engine can use any pin.
6. Treat `ena` as always 1; never rely on it.
7. Name every used pin in `info.yaml` `pinout`.
8. Confirm in gate-level simulation that `uio_in[i]` reflects the pad while we drive it (needed for I2C clock stretching and arbitration).

## 5. Open decision: where external devices plug in

| Option | Host link | External-device inputs | Trade-off |
|---|---|---|---|
| A (current plan) | `ui_in[7:5]` + `uo_out[7:6]` | `ui_in[4:0]` and `uio` | Needs the RP2350 to drive only `ui_in[7:5]` and leave `ui_in[4:0]` as inputs (per-pin control via SDK pin objects — verify) |
| B | same | `uio` only; `ui_in[4:0]` driven by the RP2350 for tests | No contention risk; external inputs limited to 8 bidir pins |
