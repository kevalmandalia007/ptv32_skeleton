# Area and Pin Budget — measured, 10 Dec 2026

Numbers below come from synthesising our own building blocks with Yosys 0.33 against IHP's real **sg13cmos5l** standard-cell library (typical corner, 1.20 V, 25 °C) from the IHP Open PDK. They are pre-layout estimates: LibreLane adds clock-tree buffers, hold-fix buffers and fill, and our engine is still a UART-subset sketch. Treat as ±30 %.

Reproduce: `yosys -p "read_verilog -sv blocks.v engine.v; synth -top <block> -flatten; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB"`

## 1. What a "cell" costs (real library areas)

| Cell | What it is | Area (µm²) | In NAND2-equivalents |
|---|---|---|---|
| `inv_1` | Inverter | 5.4 | 0.75 |
| `nand2_1` | 2-input NAND | 7.3 | 1 |
| `xor2_1` | XOR | 14.5 | 2 |
| `mux2_1` | 2:1 multiplexer | 18.1 | 2.5 |
| `mux4_1` | 4:1 multiplexer | 38.1 | 5.2 |
| `dfrbp_1` | Flip-flop with reset | 52.6 | 7.2 |

**Lesson:** cells are not equal. One stored bit (a flop) costs as much as ~7 simple gates. Budget by bits first.

## 2. Geometry

| Quantity | Value |
|---|---|
| One tile | 202 × 155 µm = 31,310 µm² |
| 32 tiles (8×4) | 1,001,920 µm² ≈ 1.0 mm² |
| Assumed placement density | 60 % (our assumption; leaves room for wiring) |
| Usable cell area | ≈ 601,000 µm² ≈ 18,800 µm² per tile |
| JS rule "1K cells per tile" | ⇒ average cell ≈ 19 µm²; consistent with our measured mixes (13–34 µm²) |

## 3. Measured building blocks

| Block | What it is | Cells | Flops | Area (µm²) | Tiles (at 60 %) |
|---|---|---|---|---|---|
| Flop | 1 bit with reset | 2 | 1 | 58 | 0.003 |
| Program memory 32×16, 1 read port | Flops + read mux | 1,244 | 512 | 41,169 | 2.19 |
| Program memory 32×16, 4 read ports | Shared by 4 engines | 1,773 | 512 | 60,332 | 3.21 |
| Program memory 64×16, 1 read port | Flops | 2,485 | 1,024 | 82,365 | 4.38 |
| SRAM macro 64×16 (single port) | IHP prefab | 1 macro | — | 15,240 | 0.81 |
| 32-bit shift register, shift by 1 | | 160 | 32 | 2,729 | 0.15 |
| 32-bit shift register, shift by any n | Barrel shifter | 322 | 32 | 5,403 | 0.29 |
| FIFO 4 × 32-bit | | 332 | 136 | 10,556 | 0.56 |
| Clock divider 16-bit | | 92 | 16 | 1,501 | 0.08 |
| Programmable CRC/LFSR 32-bit | poly reg + state | 351 | 64 | 5,975 | 0.32 |
| Pin crossbar 24 pins × 32 sources | 5-bit select per pin | 730 | 120 | 18,344 | 0.98 |
| Engine core (UART-subset sketch) | `engine.v` | 1,283 | 98 | 16,813 | 0.89 |

## 4. Lessons from the numbers

1. **Memory dominates.** 32 instructions in flops cost 2.2 tiles; giving 4 engines their own read port adds ~46 %.
2. **SRAM is ~5.4× denser** (64×16: 15,240 vs 82,365 µm²) but is **single-port** (one read per clock) and the smallest macro is already ~half a tile. A shared SRAM cannot feed 4 engines one instruction per clock each → use one SRAM per engine, or flops.
3. **FIFOs are expensive.** Two 4×32 FIFOs (21,112 µm²) cost more than the engine core. Narrower (8/16-bit) or shallower FIFOs are the easiest saving.
4. **Barrel shifters double shifter cost** (2,729 → 5,403). Restricting shift counts (e.g. 1, 8, 32) saves area if needed.
5. **The CRC unit is cheap** (~6,000 µm², 0.3 tile). Worth including.
6. **The crossbar is ~1 tile.** Full flexibility of pin mapping is affordable.

## 5. Full-chip budget vs number of engines

Engine bundle = core + clock divider + 2 FIFOs + CRC = 2,390 cells, 45,401 µm². Loader + host SPI + config assumed 800 cells, 15,000 µm² (estimate). Program memory scaled crudely from the 4-port figure.

| Engines | Cells (of ~32K) | Area (µm²) | % of usable area | Tiles used (at 60 %) | Verdict |
|---|---|---|---|---|---|
| 2 | 7,196 (22 %) | 154,312 | 26 % | 8.2 | Safe, but weak on concurrency |
| **4** | **12,863 (40 %)** | **275,280** | **46 %** | **14.7** | **Recommended target** |
| 6 | 18,530 (58 %) | 396,248 | 66 % | 21.1 | Possible if the full ISA stays small |
| 8 | 24,196 (76 %) | 517,216 | 86 % | 27.5 | Too tight once clock tree and full ISA are added |

Design for 4 engines with the count as a parameter; harden early to replace estimates with real figures.

## 6. Pins — the physical facts

| Port | Direction | Count | Notes |
|---|---|---|---|
| `ui_in[7:0]` | In | 8 | Always inputs |
| `uo_out[7:0]` | Out | 8 | Always outputs |
| `uio_in/out/oe[7:0]` | Both | 8 | Per pin: `uio_oe[i]`=1 drive `uio_out[i]`; 0 = release and listen |
| `clk` | In | 1 | 60 MHz on demo board |
| `rst_n` | In | 1 | Low = reset |
| `ena` | In | 1 (internal) | Always 1 when powered |

### How one `uio` pin behaves

| Want | `uio_oe[i]` | `uio_out[i]` | Wire |
|---|---|---|---|
| Drive high | 1 | 1 | High |
| Drive low | 1 | 0 | Low |
| Release / listen | 0 | don't care | Pulled up externally, or driven by another device |
| **Open-drain "0"** | 1 | 0 | Low |
| **Open-drain "1"** | 0 | 0 | Released → pull-up makes it high |

Open-drain recipe: for data bit d, set `uio_out = 0` and `uio_oe = ~d`.

### Proposed allocation

| Pin | Use | Why |
|---|---|---|
| `ui_in[7]` | HOST_CS (low = host is talking) | Host link; RP2350 drives inputs |
| `ui_in[6]` | HOST_SCK | Host link |
| `ui_in[5]` | HOST_MOSI | Host link |
| `uo_out[7]` | HOST_MISO | Host reads results |
| `uo_out[6]` | HOST_IRQ (data ready / error) | Optional; saves polling |
| `ui_in[4:0]` | Protocol inputs IN0–IN4 | Any engine via crossbar |
| `uo_out[5:0]` | Protocol outputs OUT0–OUT5 | Any engine via crossbar |
| `uio[3:0]` | Bidirectional, Pmod row A | Matches TT standard Pmod top row |
| `uio[7:4]` | Bidirectional, Pmod row B | Matches TT standard Pmod bottom row |

Total: 5 host + 19 protocol + clk + rst_n = 26. `ui_in[3]` (RX) and `uo_out[4]` (TX) are kept free because Tiny Tapeout's convention routes those to the demo board's USB serial bridge.

### Example: four protocols at once

| Engine | Protocol | Pins | Matches TT convention |
|---|---|---|---|
| 0 | UART to PC | RX `ui_in[3]`, TX `uo_out[4]` | UART-via-MCU option A |
| 1 | I2C controller | SCL `uio[2]`, SDA `uio[3]` (open-drain) | I2C Pmod top row |
| 2 | SPI controller | CS `uio[4]`, MOSI `uio[5]`, MISO `uio[6]`, SCK `uio[7]` | SPI Pmod bottom row |
| 3 | Logic-analyser capture | `ui_in[2:0]` | — |

## 7. Open decisions

- Host link: 4 pins + IRQ (proposed) vs 3 pins (no IRQ, poll status).
- Can protocol engines also read the host pins? (Useful for sniffing the host link; costs crossbar inputs.)
- Does `uio_in[i]` read back our own driven value? Needed for I2C arbitration and clock stretching. Confirm in gate-level simulation and TT docs.
- Per-pin synchroniser bypass for fast SPI target.
- Program memory: flops (simple, multi-port) vs one SRAM per engine (denser, more flow work).
