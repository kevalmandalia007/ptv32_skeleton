# Pin architecture decision (17 Dec 2026)

Script: design/pin_choice.py (same 134-protocol minimum-pin table as design/concurrency-pin-check.py; adds engine cost: 2 engines for full-duplex async UART-type protocols: UART, RS-232, RS-422, MIDI, async PPP).

## 1. Options compared (fit % of all k-protocol combinations; 4-engine column counts engines too)

| Config | ui_in ext. inputs | uo_out for engines | k=2 | k=3 | k=4 | k=4, 4 engines | max at once (pins only) |
|---|---|---|---|---|---|---|---|
| C0 option B, SPI host + separate IRQ | 0 | 6 | 94.0 | 88.9 | 82.0 | 69.6 | 14 |
| C1 option A, SPI host + separate IRQ (old plan) | 5 | 6 | 97.4 | 92.4 | 86.8 | 73.9 | 19 |
| **C2 option A, SPI host, IRQ on MISO (chosen)** | 5 | 7 | 98.3 | 94.3 | 88.4 | 75.3 | 20 |
| C3 option A, 2-wire host (no CS), IRQ on MISO | 6 | 7 | 99.1 | 94.8 | 89.1 | 75.9 | 21 |
| C4 option A, UART-only host | 7 | 7 | 99.5 | 95.8 | 89.9 | 76.7 | 22 |
| C5 option B, IRQ on MISO | 0 | 7 | 95.3 | 89.6 | 83.3 | 70.8 | 15 |

Engine findings (C2): 4 engines 75.3% of quads; 5 engines 87.8%; 4 engines that can each run full-duplex UART alone 88.4%.
=> The biggest single lever is engine-side (full duplex in one engine: +13 points), not pins (+1.5 to +3 points).

## 2. Decision

1. Host link (default, "SPI-4"): ui_in[7] CS, ui_in[6] SCK, ui_in[5] MOSI, uo_out[7] MISO while CS low / IRQ level while CS high (SD-card-style busy signalling). Frees uo_out[6]. SCK <= 15 MHz (>= 4 samples per period at 60 MHz).
2. Host link mode "UART-only" (option, for pin-heavy demos): host on ui_in[3]/uo_out[4]; ui_in[7:5] and uo_out[7] become protocol pins. Entered by strap at reset release (proposal: CS held low while rst_n rises). Rejected as default: ~10x less live bandwidth.
3. 2-wire host without CS rejected: +0.7 points for weaker framing/resync.
4. Hardware is option-agnostic: A vs B is only who drives ui_in on the board. Option A is CONFIRMED possible (firmware per-pin mode): ASIC_RP_CONTROL, then set ui_in[4:0] to Pin.IN. DIP switches for ui_in[7:5] must be OFF (1 kOhm pull-up to 3V3; firmware refuses to drive a ui_in reading HIGH). See design/board-verification.md.
5. No pin is reserved for UART-to-PC in hardware: ui_in[3]/uo_out[4] are normal protocol pins; the TT UART convention is a default mapping only.

## 3. Unified pin space (what engine windows address)

| Index | Pad | Kind | Notes |
|---|---|---|---|
| P0-P4 | ui_in[0..4] | input | ext. inputs (option A) or RP2350 |
| P5-P12 | uio[0..7] | bidir | scarcest; open-drain capable |
| P13-P19 | uo_out[0..6] | output | uo_out[6] freed by IRQ-on-MISO |
| P20-P22 | ui_in[5..7] | input | host pins: always readable (sniff); protocol use in UART-host mode |
| P23 | uo_out[7] | output | MISO/IRQ; protocol use in UART-host mode |
| P24-P31 | - | - | read 0 (5-bit index, windows wrap mod 32) |

Order input | bidir | output: an input window starting in ui_in overflows into uio; an output window starting in uio runs into uo_out. Separate IN/OUT/SET/SIDESET/JMP-pin bases per engine (PIO-style), so a protocol's inputs and outputs need not be adjacent.

## 4. Crossbar (cheap form)
- Inputs: all engines see the full synchronised 24-bit snapshot (broadcast) through their IN base rotate. Any engine can read any pin, including pins owned by another engine (full-duplex split, CAN TX reading RX, sniffing).
- Outputs: per output-capable pin, OWNER register (enable + 2-bit engine id) selects which engine's (value, oe) drives it: a 4:1 mux per pin x 15 pins. Two engines can never fight over a pin.

## 5. Per-pin control register (~10 bits x 24)
owner enable + engine id | invert in | invert out | uio mode: push-pull / open-drain (oe = !value, out = 0) | input filter 0/2/4/16 ticks | sync depth 2 (default) / 1 (fast, metastability risk, for SPI target near 10 MHz) | idle value.
Reset state: all owners off, all uio_oe = 0 (inputs), uo_out = 0.

## 6. Pin-level performance features
- Outputs registered right before the pad: every pin of a window changes on the same tick; fixed 1-tick instruction-to-pin latency.
- Inputs: fixed 2-tick sync latency (1 in fast mode), documented so the assembler/compiler inserts the sample delay.
- Shared edge detectors (rise/fall per pin) from the snapshot: WAIT-on-edge is one instruction.
- Timestamp capture channels with pin select (48-bit counter, 1 tick).
- uio_in always visible: clock stretching and arbitration by read-back.
- No on-chip pull-ups: external on Pmod.

## 7. Allocation rule (toolchain pin allocator)
1. Drive-and-read lines -> uio (mandatory). 2. Pure outputs -> uo_out, overflow to uio. 3. Pure inputs -> ui_in[4:0] (option A), overflow to uio. 4. Keep each engine's window contiguous; pack bidir protocols from the uio ends.

## 8. Verification status (17 Dec, details in design/board-verification.md)
- CONFIRMED: RP2350 per-pin release of ui_in (firmware); RP2350 reaches all host pins via PIO with GPIOBASE 16 (GPIO22/23/24/40); uio_in reads the real pad while driving (IHP pad model p2c = pad).
- Hardware SPI peripheral does not match these pins; host side uses PIO.
- STILL OPEN: pad/mux delay vs fast-sync mode; MicroPython transaction overhead.
