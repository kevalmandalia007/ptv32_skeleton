# Board and host-link verification (17 Dec 2026)

Sources checked directly:
- Jane Street post (problem statement).
- Tiny Tapeout MicroPython firmware source (github.com/TinyTapeout/tt-micropython-firmware): ttboard/mode.py, pins/pins.py, pins/standard.py, pins/gpio_map.py, pins/gpio_map_dbv3.py, util/platform/rp2350.py.
- Demo-board KiCad PCB netlist (github.com/TinyTapeout/tt-demo-pcb, ETR DBv3, last commit 29 Aug 2026).
- IHP SG13G2 I/O pad Verilog model (IHP-Open-PDK, sg13g2_io.v).
- RP2350 PIO GPIOBASE docs.

## 1. What the problem statement says (and doesn't)
- Says: the RP2350 on the demo board generates the clock (60 MHz confirmed); 24 digital pins (8 in, 8 out, 8 bidir) plus clk and rst_n; loading the program is part of the design; the demo-board MCU is the natural host, any documented host OK; reset by button or software; deselection loses state.
- Does NOT say: how the RP2350 is wired, or how many pins the host link uses. The 4-pin host link is our design choice.

## 2. RP2350 wiring (DBv3 netlist + firmware map; firmware uses GPIOMapTTDBv3)
| Signal | RP2350 GPIO | Also connected to |
|---|---|---|
| ui_in[0..7] | GPIO17..24 | DIP switch SW1 (other side: 1 kOhm to 3V3), INPUT Pmod J14, breakout; ui_in[3:0] also header J10 |
| uio[0..7] | GPIO25..32 | BIDIR Pmod J15, breakout; uio[2:0] header J6, uio[3] header J9 |
| uo_out[0..7] | GPIO33..40 | OUTPUT Pmod J16, breakout; 7-segment via bridged solder jumpers JP2..JP9 + 510 Ohm (uo_out[7] = decimal point) |
| clk | GPIO16 (PWM) | JP1 bridged; external clock header via JP1 |
| rst_n | GPIO14 | via 1 kOhm, reset header J9 |
| mux ctrl | GPIO0 (ena), 1 (sel_rst_n), 2 (sel_inc) | always RP outputs |

Consequences:
- No series resistors between RP2350 and ui_in/uio/uo_out: a driver conflict is a direct short (RP drive strength limits it).
- DIP switch ON = ui_in pulled to 3V3 through 1 kOhm. DIP switches for ui_in[7:5] (host link) must be OFF. In ASIC_RP_CONTROL the firmware refuses to drive any ui_in that reads HIGH at start ("possible contention").
- uo_out pins drive the 7-segment LEDs (~2.5 mA each). Harmless; cut JP2..JP9 if a protocol needs unloaded outputs. With IRQ-on-MISO, the decimal point lights when IRQ is pending.
- No on-board pull-ups on uio: I2C/1-Wire need Pmod pull-ups. RP2350 internal pull-ups (~50 kOhm, per pin via tt.pins) are a fallback for slow buses only.

## 3. Firmware modes (mode.py, pins.py)
| Mode | RP2350 drives | Notes |
|---|---|---|
| SAFE (default) | nothing except mux ctrl/LED | all user pins inputs |
| ASIC_RP_CONTROL | all ui_in + clk | skips ui_in pins reading HIGH |
| ASIC_MANUAL_INPUTS | mux ctrl only; clk and rst released | DIP/Pmod drive ui_in |
| STANDALONE (dev) | uo_out | no ASIC present only |
- Per-pin direction: CONFIRMED. Each pin is a StandardPin; `tt.pins.ui_in3.mode = Pin.IN` calls raw_pin.init(). So option A = ASIC_RP_CONTROL, then set ui_in[4:0] to Pin.IN (keeps clk driven). ASIC_MANUAL_INPUTS is unsuitable (releases clk).
- uo_out are always RP inputs except STANDALONE. uio are RP inputs by default (safe_bidir); RP can drive uio via tt.uio_oe_pico.

## 4. Host-link implementation on the RP2350
- Our pins: CS ui_in[7]=GPIO24, SCK ui_in[6]=GPIO23, MOSI ui_in[5]=GPIO22, MISO/IRQ uo_out[7]=GPIO40.
- Hardware SPI: does not match (GPIO24 and GPIO40 are not SPI0 pins; standard RP2 function table, not re-verified for GPIO32-47). Not needed.
- PIO: CONFIRMED usable. RP2350 PIO addresses a 32-pin window; GPIOBASE = 16 gives GP16..GP47, covering all four pins. MicroPython: rp2.PIO(n).gpio_base(16). PIO at 150 MHz sys clock easily makes 15 MHz SCK and can watch MISO for IRQ.

## 5. Chip side
- uio read-back while driving: CONFIRMED at pad-model level. sg13g2_IOPadInOut4mA: `assign pad = c2p_en ? c2p : 1'bz; assign p2c = pad;` so uio_in always shows the real pad level. (Remaining assumption: the TT mux passes p2c to uio_in regardless of oe; consistent with TT factory test.)

## 6. Still unconfirmed
- Pad + mux delay and jitter (JS estimate ~10 ns round trip; no CMOS5L silicon yet).
- That the March 2027 IHP shuttle ships on the DBv3 board (very likely: JS names the RP2350 board).
- MicroPython per-transaction overhead (measure; use PIO + DMA for streaming).
