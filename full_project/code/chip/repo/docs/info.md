<!---
This file is used to generate your project datasheet.
-->

## How it works

PTV-32 has no UART, SPI or I2C block. It has four identical small processors ("engines") made for one job: reading pins, writing pins,
counting clocks and reacting on the exact clock. A protocol is a program of 10 to 120 instructions, loaded after power-up.

- **Engine:** 32-bit instructions, one per clock, no pipeline, so every program has exact timing. Four registers, two shift registers with
  automatic refill, a 32-bit timer, a fractional clock divider, two edge detectors, a CRC unit for any polynomial up to 32 bits, and a
  "side-set" that moves up to five pins together with any instruction.
- **Program memory:** 64 words per engine in IHP SRAM. A stopped neighbour (0-1, 2-3) lends its 64 words to a longer program.
- **Pins:** each engine sees 24 pins through movable windows and may use up to 16 of them. Every output pad belongs to one engine at a time.
  The eight `uio` pads can work open drain and have a filter for spikes up to 50 ns.
- **Working together:** engines send each other words and share eight flags and a 48-bit time base.
- **Host link:** four wires, SPI style, up to 15 MHz. 8 bits command, 16 bits address, then 32-bit words in both directions at once. MISO
  shows READY between words and is the interrupt line while CS is high. The first 24 bits of every answer are the state of all engines.

| Command | Meaning |
|---|---|
| 0x0A | write program memory, address = engine x 64 + word |
| 0x09 / 0x05 / 0x0D | write to / read from / both with the FIFO of an engine (address bits 7:6) |
| 0x08 / 0x04 | write / read a register: 0 control and status, 1 pad owner and program counters, 2 flags, errors and chip ID |

MOSI is taken on the rising SCK edge. MISO changes after the rising edge: sample it 64 to 112 ns later at 15 MHz.

## How to test

1. Select the project, run the clock at 60 MHz, hold `rst_n` low for a few clocks. All protocol pads are released.
2. With CS high, SCK low: send `04 0002` and read one word. The upper half must be `0x3213`, the chip ID.
3. Load a program with 0x0A, give its engine the pads (register 1), start it (register 0), exchange data through its FIFO.

`verif/host/sim/first.py` does this for a full-duplex UART and `verif/host/sim/rp2350.py` is the host library as a model. `make` in `test/`
runs identification, debugging functions, a UART, then UART + I2C + SPI + LED strip at the same time, and 10BASE-T + USB low speed + UART,
all through the four host wires and compared on every clock with a simulator of the whole chip.

After the project was deselected everything is lost: load again.

## External hardware

None for the first test: the RP2350 of the demo board is the host. I/O is 3.3 V, not 5 V tolerant. For real buses add what the bus needs on a
Pmod: pull-ups (I2C, 1-Wire, PS/2), a transceiver (CAN, RS-485), a magnetics module (Ethernet), 1.5 kOhm on D- (USB low speed device).
10BASE-T asks for a 100 ppm clock, better than the demo board guarantees: use a crystal oscillator for it.
