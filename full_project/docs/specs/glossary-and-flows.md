# Plain-Language Guide: Every Term, Spec and Flow in the Competition

Companion to `specs/competition-spec.md`. Written for someone who has never made a chip. Each term is explained with an everyday picture first, then what it means for us.

---

## Part 0 — The one-paragraph picture

Making a chip is like building a house, except the house is about 1 mm wide and you can never renovate it after it's built.

- You **describe** the house in a special language (Verilog).
- Software **chooses the bricks** (synthesis), **lays them out and runs the wiring** (place and route), and **checks the building codes** (DRC, LVS, timing).
- The result is a **final blueprint** file (GDS).
- Tiny Tapeout puts many people's small blueprints together into **one shared building** (a shuttle chip) and sends it to a **factory** (IHP).
- Months later you get the real chip on a **demo board**.
- Our chip is special: after it's built, we can still change what it does by **loading a program** into it. That's the whole point of the competition.

---

## Part 1 — The chip-making world

| Term | Everyday picture | What it actually means | Why it matters to us |
|---|---|---|---|
| **Chip / IC** (integrated circuit) | A tiny city of switches | Millions of microscopic transistors (electrical switches) and wires on a sliver of silicon | It's what we're designing |
| **ASIC** (application-specific IC) | A custom-built machine | A chip designed for one job. Its wiring is fixed forever once made | Our design becomes an ASIC, so anything not programmable at runtime is frozen |
| **FPGA** | A Lego board you can rebuild any time | A chip whose wiring can be reconfigured by loading a file. Used for prototyping | We test our design on an FPGA (e.g. Tang Nano 20K) before the ASIC exists |
| **eFPGA** (embedded FPGA) | A small Lego area inside a fixed building | A little reconfigurable FPGA fabric placed inside an ASIC | Allowed as an architecture choice, but uses lots of area |
| **Transistor** | A light switch controlled by electricity | The basic on/off element that everything is built from | We never draw these directly; the tools handle them |
| **Foundry / fab** | The factory | The company that physically manufactures chips. Here: **IHP** (a research institute in Germany) | We must follow its rules |
| **Process / process node (130 nm)** | The factory's construction technique and brick size | The manufacturing technology. "130 nm" roughly describes the size of the smallest features. Smaller = faster, denser, more expensive | 130 nm is older, cheap and slower; it sets our speed and size limits |
| **CMOS5L** | The exact recipe name | IHP's specific 130 nm CMOS process option used for this shuttle | Tools and libraries are set up for it by the template; we just select it |
| **PDK** (process design kit) | The factory's rulebook plus brick catalogue | Files describing the process: rules, standard cells, models | Comes bundled in the Tiny Tapeout flow; we don't touch it |
| **Tape-out** | Sending the final blueprint to the builder | Submitting the finished layout to the factory. (Name comes from the days designs were shipped on magnetic tape) | The prize is Jane Street paying for this |
| **Shuttle / MPW** (multi-project wafer) | A shared apartment block | Many designs share one chip run, splitting the cost | Tiny Tapeout runs shuttles; the March 2027 IHP shuttle is ours |
| **Tiny Tapeout (TT)** | The apartment-block organiser | A project that lets anyone put a small design on a real chip cheaply. Provides the template, the automated flow, the checks and the demo board | We must use its flow; it's our gateway to the factory |
| **Tile** | One apartment unit | TT's unit of chip area, about 202 µm × 155 µm | We get 8 × 4 = 32 tiles ≈ 1 mm² |
| **8x4** | A unit 8 apartments wide and 4 tall | Our tile allocation, set in `info.yaml` | Our maximum size |
| **Mux (on the TT chip)** | A building's switchboard that connects one apartment's phone line to the outside | Only one project on the shared chip is connected to the pins at a time. On this IHP chip, unselected projects are powered off | When our design is deselected it loses everything, so the program must be reloaded |
| **Die** | The bare chip | The piece of silicon cut from the wafer | Mounted on a breakout board for us |
| **Wafer** | A big pizza of chips | A round silicon disc on which many dies are made at once | Not our concern |

---

## Part 2 — Describing the design

| Term | Everyday picture | What it actually means | Why it matters to us |
|---|---|---|---|
| **RTL** (register-transfer level) | A recipe written in steps | Describing hardware as "on each clock tick, these registers get these new values" | Our main design source |
| **HDL** (hardware description language) | The language the recipe is written in | Text languages for describing hardware | We write in one |
| **Verilog / SystemVerilog** | English for hardware | The most common HDLs. The TT template uses Verilog | Our default choice |
| **Hardcaml, Amaranth, Chisel, SpinalHDL** | Other languages that translate into Verilog | Higher-level HDLs (Hardcaml is Jane Street's own, in OCaml) | Allowed; optional |
| **Module** | A Lego piece with defined studs | A reusable hardware block with inputs and outputs | Our chip is a tree of modules |
| **Top module (`tt_um_...`)** | The front door of our apartment | The outermost module the TT chip connects to. Name must start with `tt_um_` | Has exactly the 8 fixed ports listed in the spec |
| **Port** | A plug socket on the module | A named input or output wire | Ours are `ui_in`, `uo_out`, `uio_*`, `ena`, `clk`, `rst_n` |
| **Register / flip-flop (flop)** | A one-bit notepad that only updates when the bell rings | A storage element for 1 bit that changes only on a clock edge | All memory in our design that isn't SRAM |
| **Combinational logic** | A calculator that answers instantly | Gates whose output depends only on current inputs, no memory | Sits between flops |
| **Clock** | A metronome / heartbeat | A square wave that tells every flop when to update. 60 MHz = 60 million ticks per second; one tick = 16.7 ns | Sets the speed of everything. All our protocol timing is counted in clock ticks |
| **Clock edge** | The moment the metronome clicks | The instant (rising edge) when flops update | |
| **Reset** | The "start over" button | A signal that forces everything into a known starting state | Essential because flops power up in random states |
| **`rst_n`** | Same button; "_n" means pressing = low voltage | Active-low reset: 0 = reset, 1 = run | |
| **Power-up state** | A notepad found with random scribbles | Flops start with unpredictable values on an ASIC (unlike most FPGAs, which start at 0) | Must reset everything; FPGA testing can hide this bug |
| **Synchroniser** | Letting a visitor wait in the lobby before entering | Two flops in a row on any outside signal, to stop glitches from signals not aligned to our clock | Adds about 2 ticks of delay to every input we read |
| **FIFO** | A queue at a counter | A small first-in, first-out buffer | How the host and our engines pass data |
| **State machine (FSM)** | A board game: "if on square X and you roll Y, go to square Z" | Logic that moves between named states based on inputs | Protocols are naturally described this way |

---

## Part 3 — Pins and electricity

| Term | Everyday picture | What it actually means | Why it matters to us |
|---|---|---|---|
| **Pin / I/O** | A door between the chip and the world | A physical connection that carries a signal | We have 24 + clock + reset |
| **Pad** | The door frame with a security guard | The circuit at each pin that protects the chip and drives the outside wire | Adds delay (about 10 ns round trip, estimated) |
| **`ui_in[7:0]`** | 8 one-way entry doors | 8 dedicated input pins. `[7:0]` means bits numbered 7 down to 0 | |
| **`uo_out[7:0]`** | 8 one-way exit doors | 8 dedicated output pins | |
| **`uio[7:0]`** (bidirectional) | 8 revolving doors | 8 pins that can be input or output, chosen per pin | Needed for shared wires like I2C |
| **`uio_oe`** (output enable) | A per-door switch: "push out" or "let in" | 1 = we drive the pin; 0 = we let go and just listen | How we make a pin an input or output at runtime |
| **High-Z** (high impedance) | Letting go of the rope | Not driving the pin at all | |
| **Push-pull** | Actively pulling the rope up or down | The pin actively drives both high and low | UART, SPI |
| **Open-drain** | You may only pull the rope down; a spring pulls it up | The pin can only pull low or let go; a resistor pulls it high | I2C, 1-Wire, PS/2. We emulate it with `uio_oe` |
| **Pull-up resistor** | The spring | A resistor that holds a wire high when nobody pulls it down | Needed (externally) for I2C |
| **`ena`** | A "power is on" light | Always 1 when our design is powered | We can ignore it |
| **Voltage (1.2 V core, 3.3 V I/O)** | Water pressure | Our logic runs at 1.2 V inside; the board's pins outside are 3.3 V | External devices must be 3.3 V-compatible |
| **Level shifter** | An adapter plug for different countries | A circuit converting between voltage levels | Goes on a Pmod if a device needs e.g. 5 V |
| **Transceiver** | A translator at the border | A chip converting our logic signals into a bus's electrical form (e.g. CAN, RS-485) | External, on a Pmod |
| **Pmod** | A standard add-on cartridge slot | A standard small connector (6 or 12 pins) for plug-in boards | Where external parts like pull-ups and sensors go |
| **Analog pad / analog circuit** | A dimmer instead of an on/off switch | Pins or circuits working with continuous voltages | No analog pads here; analog inside the design (e.g. PLL) is allowed if it passes checks |
| **PLL** (phase-locked loop) | A gearbox for clocks | A circuit that makes a faster or precise clock from a slower one | Optional, advanced |
| **Round trip ~10 ns** | Time for a shout to go out the door and the echo to come back | Delay from our logic → pad → outside → pad → our logic | Limits how fast we can react to external signals |
| **~66 MHz max output** | How fast you can flap a flag | The fastest a pin can toggle cleanly (estimate) | About one toggle per clock at 60 MHz |
| **ppm** (parts per million) | Clock accuracy: how many seconds a watch drifts per million seconds | +92 ppm = 0.0092 % fast | Matters for protocols with no clock wire (UART, USB, Ethernet) |

---

## Part 4 — Turning the description into a blueprint (the design flow)

| Term | Everyday picture | What it actually means | Why it matters to us |
|---|---|---|---|
| **Standard cell / logic cell** | A brick from a catalogue | A pre-designed tiny circuit (AND gate, flip-flop, buffer) from the factory's library | Our design is built from ~32K of these, at most |
| **Synthesis** | Turning a recipe into a shopping list of bricks | Software (Yosys) converts our Verilog into a list of standard cells and how they connect | First step of hardening; also tells us our cell count |
| **Netlist** | The shopping list plus wiring list | The output of synthesis: every cell and every wire | Used for gate-level simulation |
| **Floorplan** | Deciding where the rooms go | Setting the chip outline, pin positions and big blocks | Fixed by TT for 8x4 |
| **Placement** | Putting each brick in its spot | Software decides where every cell sits | Automatic |
| **Routing** | Running all the electrical wiring | Software draws the metal wires connecting cells | Automatic; fails if the design is too crowded |
| **Place and route (PnR)** | Placement + routing together | The physical layout step | |
| **Clock tree** | Pipes delivering the metronome click to every room at the same time | Buffer cells that distribute the clock evenly | Takes area: leave margin |
| **Power distribution network (PDN) / power stripes** | The building's main power cables | A grid of metal wires carrying power to every cell | SRAM macros may need `ExtendPowerStripes` |
| **Timing / static timing analysis (STA)** | Checking every messenger reaches their next stop before the next bell | Software checks that every signal path finishes within one clock period | If any path is too slow, the chip fails at that clock speed |
| **Timing closure** | Getting every messenger to arrive in time | Making the design pass STA at the target clock | 60 MHz is the confirmed board clock |
| **SDC file** | The rule sheet for messengers' deadlines | A file stating the clock speed and timing rules | Optional custom one **replaces** TT's defaults entirely |
| **Corners (typical/slow)** | Checking the house in summer and winter | Timing checked across manufacturing, voltage and temperature variations | The slow corner is the worst case |
| **IR drop** | Water pressure dropping on upper floors | Voltage loss along power wires | Must be checked if adding SRAM |
| **GDS / GDSII** | The final construction blueprint | The file with every geometric shape on every layer of the chip | The deliverable that gets manufactured |
| **LEF** | An outline drawing of a prefab unit | An abstract file describing a macro's size and pin positions for PnR | Don't hand-edit it to sneak past checks |
| **Macro** | A prefab room dropped in whole | A pre-built block such as an SRAM | |
| **SRAM** | A filing cabinet: dense storage | A compact memory block, more area-efficient than flops | Good for program memory; adds setup complexity |
| **DRC** (design rule check) | The building-code inspection | Checks every shape obeys the factory's geometry rules | Done in precheck (with KLayout) |
| **LVS** (layout vs schematic) | Checking the built house matches the plan | Confirms the drawn layout is electrically the same as the netlist | Required check, especially with SRAM |
| **KLayout / Magic** | Two blueprint viewers | Layout tools. Sign-off DRC here uses KLayout | Magic warnings inside SRAM are acceptable |
| **Sign-off** | Final inspector's stamp | The last set of checks before tape-out | For us: a clean TT flow + precheck |
| **Hardening** | Turning soft clay into a fired brick | TT's word for running the whole flow from Verilog to GDS | Happens automatically on GitHub |
| **LibreLane** | An automatic construction crew | The open-source tool chain TT uses to do synthesis → PnR → checks → GDS | We don't run its steps by hand |
| **Precheck** | TT's door-check before the building goes to the factory | TT's final set of checks on our GDS | Must pass. It's a MUST deliverable |
| **GitHub Actions** | A robot that builds whenever you save | Cloud computers that run the flow automatically when we push code | Has a 6-hour limit per run |
| **Local hardening / custom GDS action (ttihp27a)** | Building it in your own garage, then sending it to the inspector | Running the flow on our own computer if it takes over 6 hours, then submitting the result | Fallback for very large designs |
| **Re-hardening** | Rebuilding with a newer crew | Running the flow again with a newer tool version | Winners may be asked to do this after the deadline |

---

## Part 5 — Checking it works (verification)

| Term | Everyday picture | What it actually means | Why it matters to us |
|---|---|---|---|
| **Verification** | Test-driving before selling | Proving the design does what we claim | Heavily judged; a write-up is required |
| **Simulation** | A flight simulator | Running the design in software and watching its signals | Our main daily tool |
| **Testbench** | A test rig | Code that feeds inputs to the design and checks outputs | Required deliverable ("tests") |
| **cocotb** | Writing the test rig in Python | A framework for writing testbenches in Python | Included in the template |
| **Icarus Verilog / Verilator** | Two flight simulators | Free Verilog simulators | Run our tests |
| **Waveform / VCD** | A seismograph trace | A recording of every signal over time | How we debug |
| **Gate-level simulation (GLS)** | Test-driving the actual built car, not the drawing | Simulating the synthesized netlist instead of our RTL | Strongly recommended. Catches reset and synthesis issues RTL simulation hides. Run with `make GATES=yes` |
| **Golden model / ISS** (instruction-set simulator) | The answer key | A simple software model of how our chip should behave (we wrote one in Python) | We compare the RTL against it cycle by cycle |
| **Co-simulation** | Grading the student against the answer key, line by line | Running the same program on the ISS and the RTL and comparing | Core of our verification story |
| **Formal verification** | A mathematical proof instead of test cases | Tools (e.g. SymbiYosys) that prove a property holds for every possible input | Optional, impressive |
| **Constrained-random testing** | Throwing thousands of random-but-valid test cases | Automatically generated random tests within rules | Finds bugs humans don't think of |
| **Coverage** | A checklist of everything tested | Measuring which parts of the design the tests exercised | Strengthens the write-up |
| **Hardware-in-the-loop (microcotb)** | Running the test rig on the real thing | Running cocotb-style tests against the actual chip from the RP2350 | After silicon arrives |
| **Bug: X / unknown values** | A notepad nobody wrote on | Signals the simulator doesn't know (e.g. unreset flops) | GLS reveals them |

---

## Part 6 — The demo board and host

| Term | Everyday picture | What it actually means | Why it matters to us |
|---|---|---|---|
| **Demo board** | The game console the cartridge plugs into | TT's board that holds the chip, supplies power and a clock, and lets you talk to it | Where winners' chips arrive |
| **RP2350** | The console's built-in computer | A Raspberry Pi microcontroller on the demo board | Our natural host: it loads our program and sends/receives data |
| **Microcontroller (MCU)** | A tiny computer on one chip | | |
| **MicroPython** | Python for tiny computers | Python that runs on the RP2350 | We write the loader script in it |
| **TT SDK / Commander** | The console's menu | Software to select a design, set the clock and toggle pins (also via a web page) | |
| **Host** | The person giving orders | The device that loads our program and exchanges data with our chip | Loading protocol is our design |
| **Program loading** | Putting a cartridge in | Sending our program into the chip's memory each time it's selected | MUST be part of our design |
| **Deselection** | Unplugging the cartridge | Switching the TT chip to another project, which powers ours off | All state lost; reload needed |

---

## Part 7 — Our chip's own vocabulary

| Term | Everyday picture | What it actually means | Why it matters to us |
|---|---|---|---|
| **Protocol** | A language with grammar for wires | Agreed rules for sending data over wires: timing, framing, order | What we emulate |
| **Bit-banging** | Sending Morse code by hand | Producing a protocol by directly toggling pins in software | What our chip does, in hardware, with precise timing |
| **Protocol emulator** | A universal translator / universal remote | A chip that can be programmed to speak many protocols | The competition's subject |
| **Controller / target** | Teacher and student | The side that starts and clocks the conversation, and the side that responds (older terms: master/slave) | Supporting both is a plus |
| **Concurrent protocols** | Several conversations at once | Running more than one protocol simultaneously | A plus |
| **ISA** (instruction set architecture) | The list of commands the machine understands | The instructions, their meaning, and their binary encoding | Must be documented |
| **Instruction / opcode** | One command, and its code number | A single operation, and the bits that identify it | |
| **Program** | A list of commands | A sequence of instructions implementing a protocol | Example programs are a MUST |
| **Assembler** | A translator from words to numbers | A tool converting `out pins, 1` into `6001` | MUST deliverable |
| **Toolchain** | The full kitchen, not just one knife | Assembler plus any compilers, simulators, loaders | |
| **Bitstream / program image** | The cartridge's contents | The binary file loaded into the chip (for FPGA-like designs, "bitstream") | What the host sends |
| **Engine / state machine (PIO-style)** | A tiny dedicated worker | A small processor that runs one protocol program | Our likely architecture |
| **PIO** | The inspiration worker | Raspberry Pi RP2040's programmable I/O state machines | Reference design |
| **PRU** | Another inspiration | Texas Instruments' small real-time cores in Sitara chips | Reference design |
| **Side-set / delay** | Doing two chores at once; waiting a set time for free | Instruction features to toggle a pin and wait N ticks within one instruction | Key to exact timing |
| **Clock divider** | A gearbox slowing the metronome | Runs an engine once every N clock ticks | Sets baud rates |
| **Flexibility** | How many new languages the translator can learn | Supporting protocols we didn't design for, just by writing programs | The main judging criterion |

---

## Part 8 — Protocol names in one line each

| Name | One-line meaning |
|---|---|
| **UART** | Two wires (TX/RX), no clock wire; both sides agree on speed (**baud rate**, bits per second) |
| **SPI** | Controller drives a clock wire plus data in/out and a chip-select; **modes 0–3** = which clock edge and idle level are used |
| **I2C** | Two shared open-drain wires (clock SCL, data SDA), devices selected by address; 100 or 400 kHz |
| **Low-speed USB** | 1.5 Mbit/s over a differential pair (D+/D−), with special encoding (NRZI, bit stuffing) and CRC checks |
| **10 Mbit Ethernet (10BASE-T)** | 10 Mbit/s with Manchester encoding over twisted pair; needs a ±100 ppm clock |
| **JTAG** | A 4–5 wire debug and test interface used to program and inspect chips |
| **SWD** | ARM's 2-wire debug interface (a slimmer JTAG alternative) |
| **PS/2** | Old keyboard/mouse interface: device-driven clock, open-drain |
| **CAN** | Robust car/industrial bus, needs a transceiver; uses bit stuffing and CRC |
| **CRC** | A checksum computed by polynomial division to detect errors |

---

## Part 9 — Admin words

| Term | Meaning |
|---|---|
| **AoE** (Anywhere on Earth) | UTC−12, the last time zone on Earth. 11:59 pm AoE on 18 Jan = 5:29 pm IST on 19 Jan |
| **Open source** | Code published with a licence letting others read, use and modify it |
| **Repository (repo)** | The project folder tracked by git on GitHub |
| **Write-up** | Our explanatory document: architecture, ISA, verification, AI use. Heavily judged |
| **`info.yaml`** | The project's ID card for TT: name, tiles, top module, files, pin names |
| **`config.json`** | Settings for the hardening flow (e.g. custom SDC paths) |

---

## Part 10 — The flows, step by step

### Flow A: Making the chip (once, before 18 Jan)

| Step | What happens | Tool | Output |
|---|---|---|---|
| 1. Write | Describe the hardware in Verilog | Text editor | `.v` files in `src/` |
| 2. Simulate | Run tests in software | cocotb + Icarus/Verilator | Pass/fail, waveforms |
| 3. Push | Upload to GitHub | git | Triggers GitHub Actions |
| 4. Synthesise | Verilog → standard cells | Yosys (inside LibreLane) | Netlist; cell count |
| 5. Place and route | Position cells, draw wires, build clock tree and power grid | OpenROAD (inside LibreLane) | Layout |
| 6. Timing check | Every path meets the clock period? | STA in LibreLane | Timing report |
| 7. Physical checks | DRC, LVS | KLayout etc. | Pass/fail |
| 8. GDS | Final blueprint | LibreLane | `.gds` file + viewer page |
| 9. Gate-level sim | Re-run tests on the real netlist | cocotb, `GATES=yes` | Pass/fail |
| 10. Precheck | TT's final acceptance check | TT precheck | Pass required |
| 11. Submit | Public repo + form | — | Entry |

### Flow B: What happens if we win (after Feb 2027)

| Step | What happens |
|---|---|
| 1 | Jane Street selects about 4 designs (early Feb) |
| 2 | Small non-functional fixes if asked (e.g. re-hardening) |
| 3 | TT combines all projects into one chip and tapes out on the March 2027 IHP shuttle |
| 4 | IHP manufactures the wafers (takes months) |
| 5 | Dies are mounted on breakout boards and demo boards |
| 6 | Winners receive the chip on a demo board |

### Flow C: Using the chip (any number of times)

| Step | What happens | Who/what |
|---|---|---|
| 1 | Write a protocol program in our assembly language | Us |
| 2 | Assemble it into a program image (numbers + settings) | Our assembler |
| 3 | Select our design on the demo board; set the clock | RP2350 SDK |
| 4 | Send the program image into the chip | RP2350 loader script → our on-chip loader |
| 5 | Start the engines | RP2350 command |
| 6 | Send and receive data through FIFOs | RP2350 ↔ our chip |
| 7 | Reload after every deselection | RP2350 |

### Flow D: Proving it works (the verification ladder)

| Rung | Runs the same program image on… | Proves |
|---|---|---|
| 1 | Python ISS (golden model) | The program and ISA are correct |
| 2 | RTL simulation | Our Verilog matches the model |
| 3 | Gate-level simulation | The synthesised chip matches, including reset behaviour |
| 4 | FPGA (Tang Nano 20K) | It works on real wires with real devices |
| 5 | Real silicon (if we win) | It works as a manufactured chip |
