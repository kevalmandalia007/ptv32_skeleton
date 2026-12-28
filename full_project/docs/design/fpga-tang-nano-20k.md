# FPGA rung: Tang Nano 20K feasibility (24 Dec 2026)

Decision (Keval, 24 Dec): put the engine on the Tang Nano 20K after the engine RTL exists. Matches rung 4 of the verification ladder (specs/glossary-and-flows.md).

Measured with Yosys 0.55 `synth_gowin -family gw2a` + nextpnr-himbaechel-gowin 0.11 for GW2AR-LV18QN88C8/I7, skeleton v5 at FILL=0 (4 engines, 8 SRAMs), wrapper with 24 pads + clk + reset:

| Resource | Used | Available | % |
|---|---|---|---|
| LUT4 | 14,126 | 20,736 | 68 |
| Flip-flops | 2,641 | 15,552 | 17 |
| Block RAM | 8 | 46 | 17 |
| Distributed RAM (FIFOs) | 64 | 648 | 10 |

Clock: 94 MHz ESTIMATE after placement (target 60). Routing had not finished after ~17 min (overuse falling 9,100 -> 6,900), so not confirmed. If 4 engines do not close at 60 MHz: try Gowin EDA, then 2 engines, then a lower clock.
Caveat: skeleton, not the real RTL; decode is simplified, so expect growth.

## Real chip in Gowin EDA (Keval, 28 Dec 2026)
chip/ptv32_synth.v, GowinSynthesis V1.9.12.04, GW2AR-LV18QN88C8/I7, synthesis only, no .sdc (tool default 100 MHz):

| Resource | Used | Available | % |
|---|---|---|---|
| Logic | 13,192 (12,713 LUT + 479 ALU) | 20,736 | 64 |
| Flip-flops | 3,105 (same count as the ASIC synthesis), 0 latches | 15,750 | 20 |
| Block RAM | 8 | 46 | 18 |

- **Fmax estimate 55.5 MHz before place and route: just under the 60 MHz target.** Worst path: threshold register -> register W of an engine, 19 logic levels. Next tries: .sdc with 16.667 ns (the default 100 MHz goal is wrong), place and route with timing effort, then a lower clock (48 or 54 MHz; bit rates change with it) or fewer engines. This says nothing about the ASIC.
- About 330 warnings NL0002 "swept in optimizing" (ptv_add32, ptv_carry): the adder was merged into the logic around it, not lost. pad[15] registers are really removed: P23 belongs to the host, nobody reads them. CV0016: `ena` is unused by design.
- Checked on Gowin's own netlist (.vg with simulation models of the cells): reset / identify and UART tests pass, 675,762 clocks of random programs equal to the chip simulator, 1,200 additions and subtractions on all four engines right.

How to port
- Only the SRAM macro changes: replace RM_IHPSG13_1P_64x16_c2 with a 64x16 synchronous-read block RAM (same ports). Keep all other RTL identical.
- Clock: 27 MHz crystal; make 60 MHz with a PLL (27 x 20 / 9).
- uio needs a tri-state wrapper (uio_oe -> inout). 3.3 V I/O; add external pull-ups for I2C / 1-Wire.
- No logic analyser on hand: use a second engine or the on-board USB-UART for capture, or buy a cheap 8-channel analyser.
- FPGA does not prove: ASIC timing, SRAM power, pad delay, SRAM macro behaviour (random content at power-up, A_DLY).
- FPGA flip-flops and RAM can power up as 0, silicon does not: reset bugs stay hidden, so gate-level simulation is still required.

Order: 1 engine (UART loopback, then UART TX to PC) -> SPI/I2C with a real part -> 4 engines concurrently.
