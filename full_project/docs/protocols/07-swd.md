# 07 — SWD (Arm Serial Wire Debug), host side

Status in competition: **Suggested**. Lets the chip act as a debug probe: read IDs, read/write memory, halt a CPU. Target-side emulation is possible but less useful.

## 1. Physical layer

| Signal | Host | Target | Notes |
|---|---|---|---|
| SWCLK | out | in | Host-driven clock |
| SWDIO | in/out | in/out | Bidirectional data; target has a pull-up; ownership switches during **turnaround** |
| nRESET (optional) | out (open-drain) | in | System reset |

Data is **LSB first**.

## 2. Connection sequence

1. **Line reset**: ≥ 50 SWCLK cycles with SWDIO = 1.
2. **JTAG-to-SWD select**: 16-bit value **0xE79E**, sent LSB first.
3. Line reset again (≥ 50 ones).
4. ≥ 2 idle cycles with SWDIO = 0.
5. Read **DPIDR** (DP register 0x0). Request byte = **0xA5**.

(Newer SWD v2 targets also support a dormant-state wake-up sequence; verify against ADIv5.2/ADIv6 if needed.)

## 3. Packet

```
Request (host, 8 bits) | Trn | ACK (target, 3 bits) | [Trn] | Data 32 + parity (direction depends) | [Trn]
```

**Request bits (sent in this order):**

| Bit | Field | Value |
|---|---|---|
| 0 | Start | 1 |
| 1 | APnDP | 0 = Debug Port, 1 = Access Port |
| 2 | RnW | 1 = read |
| 3–4 | A[2:3] | register address bits |
| 5 | Parity | XOR of bits 1–4 (total number of 1s in bits 1–5 is even) |
| 6 | Stop | 0 |
| 7 | Park | 1 |

Check: 0xA5 = DP read, A = 0 → bits 1, 0, 1, 0, 0, 1, 0, 1. XOR(0,1,0,0) = 1 = parity bit. ✓

**ACK (3 bits, first bit sent first):**

| Response | Bits on the wire |
|---|---|
| OK | 1, 0, 0 |
| WAIT | 0, 1, 0 |
| FAULT | 0, 0, 1 |
| No response | 1, 1, 1 (line pulled up) |

**Data:** 32 bits LSB first + **parity = XOR of the 32 bits**.

## 4. Turnaround rules (default turnaround = 1 cycle)

| Transfer | Sequence |
|---|---|
| Read, OK | Request → Trn → ACK → **Data from target** → Trn → host drives |
| Write, OK | Request → Trn → ACK → **Trn** → Data from host |
| WAIT/FAULT | Request → Trn → ACK → Trn → (no data phase, unless sticky overrun detection is on) |

During turnaround, neither side drives SWDIO for that cycle (pull-up holds it).

## 5. Clock edges

Host changes SWDIO while SWCLK is low; the target samples on SWCLK rising. The target changes its output after SWCLK rising; the host samples it before the next rising edge. (Probe implementations differ on whether they sample on the falling or rising edge; choose one and verify with a real target.)

## 6. Typical first transactions

1. Read DPIDR (check designer/part fields).
2. Write DP ABORT (0x0) to clear sticky errors.
3. Write DP CTRL/STAT with CSYSPWRUPREQ | CDBGPWRUPREQ (0x50000000), poll ACK bits.
4. Select AP with DP SELECT, read AP IDR.
5. Memory access via MEM-AP: write TAR (address), read/write DRW. **AP reads are posted**: the value of an AP read arrives with the *next* read (or read DP RDBUFF).

## 7. Hardware sketch

Bit counter, 32-bit shift register, parity flop, direction control for SWDIO (uio_oe), ACK decoder, retry counter for WAIT.

## 8. On our engine

Per-bit `out`/`in` with side-set SWCLK; `jmp` on ACK value; pin-direction switch for turnaround; host sends commands `RESET_SEQ`, `READ(ap, addr)`, `WRITE(ap, addr, data)`; engine reports ACK + data + parity error. At 60 MHz, 4 MHz SWCLK = 15 ticks/bit — plenty of instructions per bit.

## 9. Verification

Python model of the DP (DPIDR, CTRL/STAT, SELECT, RDBUFF) for simulation; real Cortex-M (RP2040/RP2350 second board or an STM32) on the FPGA: read DPIDR and a known memory word.

## Sources

Arm ADIv5 SWD protocol (request layout, ACK codes, turnaround, 0xE79E sequence, ≥ 50-cycle line reset) as summarised in vendor app notes and the competition research notes. Parity rule cross-checked against the standard DPIDR read byte 0xA5.
