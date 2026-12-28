# Jane Street Protocol Emulator ASIC Competition — Complete Specification

Compiled 10 Dec 2026 from primary sources. Every item has an ID so the team can reference it ("per IF-04…").

**Source tags**
- **[JS]** Jane Street blog post: https://blog.janestreet.com/protocol-emulator-asic-competition/ (posted 10 Sep 2026, by Benjamin Devlin and Anish Singhani; includes later updates and FAQ)
- **[TT-T]** Tiny Tapeout IHP Verilog template: https://github.com/TinyTapeout/ttihp-verilog-template (`src/project.v`, `info.yaml`)
- **[TT-D]** Tiny Tapeout documentation pages (pinouts, demo board, clock, GPIO)
- **[D]** Derived by us from the above (arithmetic or direct consequence). Not stated by the organisers.
- **[?]** Not specified anywhere we found. Ask, or decide ourselves.

**Requirement levels:** MUST = entry fails without it · SHOULD = strongly recommended · MAY = optional, earns credit

---

## 1. Event and administration

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| EV-01 | Competition | Design an open-source, general-purpose protocol emulator ASIC | — | JS |
| EV-02 | Deadline | **11:59 pm AoE (UTC−12), 18 Jan 2027** | MUST | JS |
| EV-03 | Deadline in IST | = 11:59 UTC 19 Jan = **5:29 pm IST, 19 Jan 2027**. Plan internally for 18 Jan. | — | D |
| EV-04 | Days remaining (from 10 Dec) | ~39 days | — | D |
| EV-05 | Sign-up | Optional Google Form, for updates only; not a commitment; no confirmation email | MAY | JS |
| EV-06 | Final submission form | "To be added closer to the deadline" | MUST (when published) | JS |
| EV-07 | Eligibility | Students and professionals | — | JS |
| EV-08 | Team size | Any size; solo allowed; teams recommended | — | JS |
| EV-09 | Entries per team | One | MUST | JS |
| EV-10 | Countries | Tiny Tapeout ships boards worldwide; Jane Street will check uncertain countries | — | JS |
| EV-11 | Pre-deadline review | Jane Street will **not** review designs before the deadline; will answer specific questions by email | — | JS |
| EV-12 | Contact | asic-competition@janestreet.com | — | JS |
| EV-13 | Community | Tiny Tapeout Discord, competitions channel (team matching, discussion) | MAY | JS |
| EV-14 | Selection announced | Early February 2027 | — | JS |
| EV-15 | Post-deadline fixes | Winners may be asked for small **non-functional** fixes (e.g. re-hardening for a newer flow) | — | JS |

## 2. The objective

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| OB-01 | What the chip is | A small reprogrammable engine for reading pins, writing pins, counting cycles, and meeting precise timing (bit-banging protocols in hardware) | MUST | JS |
| OB-02 | Core requirement | **Flexibility:** support new protocols **after fabrication**, within the chip's timing and I/O limits | MUST | JS |
| OB-03 | Explicitly not wanted | Fixed per-protocol blocks (a UART block + SPI block + I2C block on one die) | MUST NOT | JS |
| OB-04 | Architecture freedom | Need not be a CPU. eFPGAs or other architectures are fine if reprogrammable after fabrication | MAY | JS |
| OB-05 | Reference designs | RP2040 PIO state machines; TI Sitara PRU cores ("consider what you'd do differently") | — | JS |
| OB-06 | Motivation | Useful for hardware debugging and reverse engineering | — | JS |
| OB-07 | Organisers' suggested first step | Get a UART transmitter working on a pin, then make it programmable | SHOULD | JS |

## 3. Protocol targets

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| PR-01 | Required starting points | UART, SPI, I2C | MUST (baseline) | JS |
| PR-02 | Stretch goals | Low-speed USB; 10 Mbit Ethernet (10BASE-T) | MAY | JS |
| PR-03 | Other suggestions | JTAG, SWD, PS/2, CAN bus | MAY | JS |
| PR-04 | Speed requirements | **None fixed** | — | JS |
| PR-05 | Suggested UART target | Standard baud rates | SHOULD | JS |
| PR-06 | Suggested SPI target | Modes 0–3 | SHOULD | JS |
| PR-07 | Suggested I2C target | 100 kHz and 400 kHz | SHOULD | JS |
| PR-08 | Concurrency | Running protocols concurrently is a plus, not required | MAY | JS |
| PR-09 | Roles | Supporting both controller and target roles is a plus, not required | MAY | JS |
| PR-10 | Protocol counting | Judged on protocols the chip can be reprogrammed to support, including ones it wasn't designed for | — | JS |

## 4. Process, flow and sign-off

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| FL-01 | Process | IHP 130 nm CMOS5L, via Tiny Tapeout | MUST | JS |
| FL-02 | Starting point | Tiny Tapeout IHP Verilog template; main branch targets CMOS5L (separate `cmos5l` branch no longer needed) | MUST | JS |
| FL-03 | Hardening tool | GitHub Action builds the ASIC with LibreLane; enable GitHub Pages for the results page | MUST | TT-T |
| FL-04 | Flow restriction | Use the Tiny Tapeout flow only; **no separate GDS flow** | MUST | JS |
| FL-05 | Sign-off | Clean Tiny Tapeout flow run + precheck. No extra sign-off required | MUST | JS |
| FL-06 | Precheck misses | If precheck misses something, Tiny Tapeout will work with the team on a fix | — | JS |
| FL-07 | >6 h builds | If hardening exceeds GitHub Actions' 6-hour limit: run the flow locally, submit with Tiny Tapeout's custom GDS action (**ttihp27a** release). Must still pass precheck | MAY | JS |
| FL-08 | Custom timing constraints | Set `PNR_SDC_FILE` and `SIGNOFF_SDC_FILE` in `src/config.json`. A custom SDC **replaces the defaults entirely** | MAY | JS |
| FL-09 | Floorplan stability | Tiny Tapeout does not plan changes to 8x4 (pins, power grid, floorplan) that would require re-hardening | — | JS |
| FL-10 | HDL | Any language/tools. Jane Street uses Hardcaml internally | MAY | JS |
| FL-11 | Local build | Supported; separate guide linked from the template README | MAY | TT-T |

## 5. Area and on-chip resources

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| AR-01 | Tile setting | `tiles: "8x4"` in `info.yaml` (confirmed for the March 2027 shuttle; sizes are final) | MUST | JS |
| AR-02 | Maximum size | 8x4 = 32 tiles | MUST | JS |
| AR-03 | Tile dimensions | ~202 µm × 155 µm each | — | JS / TT-T |
| AR-04 | Total area | ~1.0 mm² nominal (32 × 202 × 155 µm² ≈ 1.00 mm²) | — | JS / D |
| AR-05 | Logic budget | ~1K logic cells per tile → **~32K cells total** | — | JS / D |
| AR-06 | Smaller designs | Allowed, but a winner still occupies a full 8x4 slot | — | JS |
| AR-07 | Valid tile options (template) | 1x1, 1x2, 2x2, 3x2, 4x2, 6x2, 8x2, 3x4, 4x4, 5x4, 6x4, 8x4 | — | TT-T |
| AR-08 | Headroom | Synthesise early; leave room for clock-tree buffers and routing; check timing after place-and-route | SHOULD | JS |
| AR-09 | SRAM | IHP SRAM macros allowed, including **multiple** macros, within area and precheck limits. SRAM can be more area-efficient than flip-flops | MAY | JS |
| AR-10 | SRAM power-pin failures | Use Tiny Tapeout's `ExtendPowerStripes` step (example flow or custom `pdn_cfg.tcl`). **Do not** edit only the LEF to pass precheck. Verify LVS and the IR-drop report | MUST (if SRAM) | JS |
| AR-11 | SRAM DRC markers | Magic DRC markers inside the SRAM macro are acceptable (sign-off uses KLayout DRC) | — | JS |
| AR-12 | SRAM references | TT CMOS5L SRAM example repo; Ken Pettit's SRAM walkthrough | — | JS |
| AR-13 | Analog inside the design | Allowed (e.g. a PLL) if it passes precheck | MAY | JS |

## 6. Top-level interface (exact, from the template)

```verilog
module tt_um_<unique_name> (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);
```

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| IF-01 | Top module name | Must start with `tt_um_`; make unique (e.g. include GitHub username) | MUST | TT-T |
| IF-02 | Dedicated inputs | `ui_in[7:0]` — 8 | — | TT-T |
| IF-03 | Dedicated outputs | `uo_out[7:0]` — 8 | — | TT-T |
| IF-04 | Bidirectional | `uio_in/uio_out/uio_oe[7:0]` — 8 pins; per-bit `uio_oe`: 1 = drive (output), 0 = input/high-Z | — | TT-T |
| IF-05 | `ena` | Always 1 when powered; can be ignored | — | TT-T |
| IF-06 | `clk` | Single clock input | — | TT-T |
| IF-07 | `rst_n` | Active-low reset | — | TT-T |
| IF-08 | Total pins | 24 digital (8 in, 8 out, 8 bidir) + clk + rst_n | — | JS |
| IF-09 | Analog pads | None | — | JS |
| IF-10 | Open-drain | Not a pad feature; emulate per pin by driving `uio_out=0` with `uio_oe=1` for low, `uio_oe=0` to release | — | D |

## 7. `info.yaml` and repository fields

| ID | Field | Rule | Level | Src |
|---|---|---|---|---|
| IY-01 | `title`, `author`, `description` | Fill in | MUST | TT-T |
| IY-02 | `discord` | Optional; used for Tapeout role | MAY | TT-T |
| IY-03 | `language` | e.g. Verilog, SystemVerilog, Amaranth, VHDL | MUST | TT-T |
| IY-04 | `clock_hz` | Clock frequency in Hz (0 if not applicable) | MUST | TT-T |
| IY-05 | `tiles` | `"8x4"` | MUST | JS / TT-T |
| IY-06 | `top_module` | Your `tt_um_...` name | MUST | TT-T |
| IY-07 | `source_files` | Files must be in `./src`, listed individually, one per line | MUST | TT-T |
| IY-08 | Test Makefile | Also update `PROJECT_SOURCES` in `test/Makefile` | MUST | TT-T |
| IY-09 | `pinout` | Name every used pin (RX, TX, MOSI, SCL…); leave unused blank; **do not add or delete pins** | MUST | TT-T |
| IY-10 | `yaml_version` | 6 — do not change | MUST | TT-T |
| IY-11 | Docs page | Describe project in `docs/info.md` | MUST | TT-T |
| IY-12 | Template licence | Apache-2.0 | — | TT-T |

## 8. Electrical and I/O

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| EL-01 | Core supply | 8x4 tiles receive **1.2 V** | — | JS |
| EL-02 | Board I/O | **3.3 V** on the demo board | — | JS |
| EL-03 | External parts | Pull-ups, transceivers, level shifters go on a **Pmod** | MUST (if needed) | JS |
| EL-04 | I/O round trip | ~**10 ns** through pads and mux (estimate) | — | JS |
| EL-05 | Max output toggle | ~**66 MHz** (estimate) | — | JS |
| EL-06 | Status of I/O numbers | Unmeasured — no CMOS5L silicon back yet | — | JS |
| EL-07 | Older TT GPIO page | Describes SKY130 pads (33 MHz out, 4 mA, not 5 V tolerant). **Not authoritative for IHP**; use JS figures | — | TT-D / D |
| EL-08 | Drive strength, input thresholds, 5 V tolerance on IHP | Not specified | [?] | — |

## 9. Clock, reset and power state

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| CK-01 | Target frequency | None fixed; pick one that closes timing after place-and-route | — | JS |
| CK-02 | Confirmed acceptable | **60 MHz** on the demo board | — | JS |
| CK-03 | Demo-board clock source | RP2350: 12 MHz crystal → 120 MHz PLL → PWM ÷2 → 60 MHz, 50 % duty | — | JS |
| CK-04 | Measured accuracy | +92 ppm on the tested board | — | JS |
| CK-05 | Tight-accuracy protocols | Use a dedicated oscillator (e.g. ±100 ppm for 10BASE-T) | SHOULD (if Ethernet) | JS |
| CK-06 | Clock insertion | Pad-to-project delay; ~10 ns order per I/O estimate | — | JS / TT-D |
| RS-01 | Power-up state | Flops **do not** start at 0 | — | JS |
| RS-02 | Reset | Use `rst_n` to reach a known state; reset everything that matters | MUST | JS |
| RS-03 | Deselection | Design loses power and all state when deselected | — | JS |
| RS-04 | Consequence | Program must be **reloaded** after every reselection | MUST | JS |

## 10. Host, program loading and demo board

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| HO-01 | Program loading | Part of **our** design | MUST | JS |
| HO-02 | Host | Demo-board microcontroller is the natural host; any documented host works | — | JS |
| HO-03 | Demo-board MCU | RP2350 running MicroPython + Tiny Tapeout SDK (factory flashed) | — | TT-D |
| HO-04 | SDK abilities | Select a design; generate or manually apply a clock; toggle inputs; read outputs | — | TT-D |
| HO-05 | Access | REPL over USB-C, or Tiny Tapeout Commander web interface | — | TT-D |
| HO-06 | Hardware-in-loop tests | microcotb | MAY | TT-D |
| HO-07 | Board features | Pmod headers; DIP switches; 7-segment display; removable keyed breakout connectors | — | TT-D |
| HO-08 | Pin-to-RP2350 GPIO mapping, max host I/O rate | Not stated on the demo-board page; check schematics on GitHub | [?] | — |

## 11. Recommended pinouts (Tiny Tapeout conventions — optional)

Common pinouts are recommended (community shuttle) but **not mandatory**.

| Function | Pins | Src |
|---|---|---|
| UART to host via MCU, option A | `ui_in[3]` = RX, `uo_out[4]` = TX | TT-D |
| UART to host via MCU, option B | `ui_in[1]` = RX, `uo_out[0]` = TX | TT-D |
| SPI Pmod (top row) | `uio[0]` CS, `uio[1]` MOSI, `uio[2]` MISO, `uio[3]` SCK | TT-D |
| SPI Pmod (bottom row) | `uio[4]` CS, `uio[5]` MOSI, `uio[6]` MISO, `uio[7]` SCK | TT-D |
| UART Pmod (top row) | `uio[0]` CTS, `uio[1]` TXD, `uio[2]` RXD, `uio[3]` RTS | TT-D |
| UART Pmod (bottom row) | `uio[4]` CTS, `uio[5]` TXD, `uio[6]` RXD, `uio[7]` RTS | TT-D |
| I2C Pmod (top row) | `uio[0]` INT, `uio[1]` RESET, `uio[2]` SCL, `uio[3]` SDA | TT-D |
| I2C Pmod (bottom row) | `uio[4]` INT, `uio[5]` RESET, `uio[6]` SCL, `uio[7]` SDA | TT-D |
| RP-emulated SPI RAM | `uio[0]` CS, `uio[1]` MOSI, `uio[2]` MISO, `uio[3]` SCK | TT-D |

Implication [D]: standard Pmods put SPI/UART/I2C on `uio`, so a pin-remap crossbar lets one design match whichever Pmod is plugged in.

## 12. Verification

| ID | Item | Detail | Level | Src |
|---|---|---|---|---|
| VE-01 | Template tests | cocotb tests included; adapt per `test/README.md` | MUST (tests delivered) | TT-T / JS |
| VE-02 | Gate-level simulation | **Strongly recommended** | SHOULD | JS |
| VE-03 | Tools | Any verification tools allowed | — | JS |
| VE-04 | Methods named by JS | Formal methods, constrained-random tests, AI-assisted verification | MAY | JS |
| VE-05 | Organisers' view | Verification will matter more as AI-assisted chip design grows | — | JS |

## 13. Deliverables (the submission)

| ID | Deliverable | Level | Src |
|---|---|---|---|
| DL-01 | **Public** repository at submission (may be private until then, or built in public) | MUST | JS |
| DL-02 | Open-source licence on everything | MUST | JS |
| DL-03 | RTL | MUST | JS |
| DL-04 | Tests | MUST | JS |
| DL-05 | Passing GDS + precheck from the Tiny Tapeout flow | MUST | JS |
| DL-06 | Architecture documentation | MUST | JS |
| DL-07 | Instruction-set documentation (or equivalent programming model) | MUST | JS |
| DL-08 | Assembler or toolchain (or bitstream flow) | MUST | JS |
| DL-09 | Example programs for every supported protocol | MUST | JS |
| DL-10 | Verification write-up | MUST | JS |
| DL-11 | Description of any AI tool use, in the write-up | MUST (if AI used) | JS |
| DL-12 | Video or demo | MAY (reviewed if provided) | JS |
| DL-13 | Submission via final form (TBA) | MUST | JS |

## 14. Judging

| ID | Criterion | Notes | Src |
|---|---|---|---|
| JU-01 | Weighting | **No fixed weighting** | JS |
| JU-02 | Flexibility | **Main factor:** can it be reprogrammed for protocols it wasn't designed for? | JS |
| JU-03 | Protocols demonstrated | Breadth of working protocols | JS |
| JU-04 | Unique capabilities | Anything the architecture enables that the organisers haven't thought of | JS |
| JU-05 | Design and verification approach | Including novel design or verification methods | JS |
| JU-06 | Write-up | **Weighted heavily:** clarity; explanation of new techniques or flows | JS |
| JU-07 | Trade-off | Fewer protocols + strong architecture and verification can still be competitive | JS |

## 15. Prize

| ID | Item | Detail | Src |
|---|---|---|---|
| PZ-01 | Award | Jane Street pays to tape out the most novel designs | JS |
| PZ-02 | Number | About four | JS |
| PZ-03 | Shuttle | March 2027 IHP CMOS5L Tiny Tapeout shuttle, subject to foundry schedule | JS |
| PZ-04 | What winners receive | Fabricated chip mounted on a Tiny Tapeout demo board | JS |

## 16. Derived numbers we will design against [D]

At a 60 MHz clock:

| Protocol / setting | Bit rate | Clock cycles per bit | Note |
|---|---|---|---|
| UART 9600 | 9.6 kbit/s | 6250 | trivial |
| UART 115200 | 115.2 kbit/s | ~521 | |
| UART 1 Mbaud | 1 Mbit/s | 60 | |
| I2C standard | 100 kHz | 600 | |
| I2C fast | 400 kHz | 150 | |
| SPI 1 MHz | 1 Mbit/s | 60 | |
| SPI 10 MHz | 10 Mbit/s | 6 | input-sync latency matters |
| USB low-speed | 1.5 Mbit/s | 40 (exact) | USB LS clock tolerance ~±1.5 % (check spec) |
| 10BASE-T | 10 Mbit/s | 6 (3 per Manchester half-bit) | ±100 ppm; board is +92 ppm → marginal |

| Resource | Budget | Note |
|---|---|---|
| Logic | ~32K cells | before clock tree / routing margin |
| Pins | 24 | host link + protocol pins must share |
| Max pin toggle | ~66 MHz (est.) | ≈ one toggle per clock at 60 MHz |

## 17. Unspecified or ambiguous — decide or ask [?]

| ID | Question | Why it matters |
|---|---|---|
| Q-01 | Does a protocol "count" if only one role (e.g. controller) is shown? | Scope of PR-01 |
| Q-02 | Is gate-level simulation acceptable evidence for stretch protocols, or is hardware/FPGA demo expected? | Effort allocation |
| Q-03 | Is host-assisted framing (MCU does CRC/framing) acceptable, or does it reduce "flexibility"? | Architecture split |
| Q-04 | Required licence type? (only "open source" stated) | Repo setup |
| Q-05 | Exact submission contents of the final form (repo URL only? commit hash?) | Freeze procedure |
| Q-06 | IHP pad drive strength, input thresholds, 5 V tolerance | Pmod/level-shifter design |
| Q-07 | Demo-board pin → RP2350 GPIO map and max host-driven I/O rate | Host-link bandwidth |
| Q-08 | Can the design use multiple clock domains / an internal PLL safely in TT flow? | Clocking options |
| Q-09 | JS recommends a dedicated oscillator for tight accuracy (CK-05), but how it connects to `clk` on the demo board isn't stated | Ethernet accuracy |
