# Execution, Reprogramming and Live Protocol Control — design notes, 10 Dec 2026

Status: proposal for team review. Nothing here is built yet except the UART engine sketch.

## 1. How an instruction becomes action

Each engine repeats, once per tick (clock-divider enable):

1. **Fetch** — program memory output at address `PC` is the instruction word.
2. **Decode** — opcode bits select which datapath units are enabled; operand bits supply counts, register IDs, immediates, jump targets.
3. **Side-set** — side-set bits are written straight into the pin register (even if the instruction stalls).
4. **Stall check** — `WAIT` condition false, `PULL` on empty FIFO, `PUSH` on full FIFO → hold `PC`.
5. **Execute** — enabled units update on the clock edge.
6. **Next PC + delay** — jump target, wrap address or `PC+1`; delay bits load the delay counter.

Decode table (examples):

| Instruction | Enables | Selects | Stall when |
|---|---|---|---|
| `out pins, n` | OSR shift, pin-register write for n pins | pin data = OSR low bits | — |
| `set x, imm` | X write | X input = immediate | — |
| `jmp x--, a` | X decrement | PC = a if X≠0 else PC+1 | — |
| `wait 1 pin p` | — | PC = PC | pin p ≠ 1 |
| `pull` | OSR load, FIFO pop | OSR input = FIFO head | FIFO empty |
| `push` | FIFO write, ISR clear | FIFO input = ISR | FIFO full |

## 2. Three ways to reprogram

| Level | What changes | How | Other engines |
|---|---|---|---|
| Re-configure | Clock divider, pin map, pin modes, bit order | Host writes config registers (halt engine first) | Keep running |
| Swap program | Engine's program memory slice + config | `HALT e` → `WRITE_IMEM` … → `SET_PC e` → `RUN e` | Keep running (needs per-engine memory slices) |
| Switch resident program | Only the start PC | `HALT e` → `SET_PC e, entry` → `RUN e` | Keep running (needs room for 2 programs) |

## 3. Live (command-driven) protocols

Split every protocol into:

- **Data plane** — engine program: bit timing, edges, ACK sampling (ns deadlines).
- **Control plane** — host: which transaction, which address, how many bytes, what to do on NACK (µs–ms).

The host sends **command words** into the engine's TX FIFO; the engine program is a **dispatcher** that jumps to a routine per command and pushes **result words** to the RX FIFO, optionally raising `HOST_IRQ`.

### Example command word (I2C controller), MSB-first shifting

| Bits | Field |
|---|---|
| 31:28 | Command (0 START, 1 WRITE, 2 READ, 3 STOP, 4 RESTART, 5 DELAY, 6 WAIT_PIN) |
| 27:20 | Data byte / count |
| 19 | Flag (READ: 1 = send NACK after the byte) |

Example `read_reg(dev=0x68, reg=0x0F)` = `START, WRITE 0xD0, WRITE 0x0F, RESTART, WRITE 0xD1, READ(nack), STOP` → results: `ACK, ACK, ACK, data`.

### Timing tiers

| Tier | Reaction time | Owns |
|---|---|---|
| Engine | 16.7 ns per tick | Anything due within one bit-time |
| FIFOs | buffers a few words (µs) | Smoothing host latency |
| Host (RP2350) | µs–ms per command (unmeasured) | Per-transaction decisions |
| Bridges | I2C clock stretching holds the bus while the host decides; SPI target cannot stretch → preload response FIFO |

## 4. Host control-plane commands (host link)

`WRITE_IMEM addr data`, `WRITE_CFG e reg data`, `HALT e`, `RUN e`, `STEP e`, `SET_PC e addr`, `READ_STATUS e` (PC, FIFO levels, error flags), `FIFO_WRITE e data`, `FIFO_READ e`.

## 5. ISA additions this requires (vs ISA v0)

| Addition | Needed for |
|---|---|
| `out pc, n` (computed jump into a jump table) | Command dispatch |
| `jmp x!=y` back (or compare via condition unit) | Target-mode address match |
| `jmp !fifo_empty` / non-blocking `pull` | Check for commands while busy |
| `irq host` | Notify host of results/events |
| `wait … timeout` | Stuck-bus recovery |
| Bit-reverse option on `mov` | Mixing LSB-first fields with MSB-first protocols |
| Host-visible halt / step / PC readback | Live reprogramming and debugging |
