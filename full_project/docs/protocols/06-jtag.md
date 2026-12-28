# 06 — JTAG (IEEE 1149.1), host/probe side and target side

Status in competition: **Suggested**. Also the base for boundary scan, FPGA configuration over JTAG, ARM/RISC-V debug transport, cJTAG-lite variants.

## 1. Physical layer

| Signal | Probe | Target | Notes |
|---|---|---|---|
| TCK | out | in | Clock; frequency limited by the target (typ. 1–30 MHz) |
| TMS | out | in | Steers the state machine; sampled on TCK **rising** |
| TDI | out | in | Data into target; sampled on TCK **rising** |
| TDO | in | out | Data out of target; changes on TCK **falling**; tri-stated outside Shift states |
| TRST# (optional) | out | in | Asynchronous reset of the TAP |

Targets usually have pull-ups on TMS/TDI, so an idle (unclocked or TMS = 1) TAP drifts to reset.

## 2. The TAP state machine (16 states)

Transitions on each TCK rising edge, by the value of TMS:

| State | TMS = 0 → | TMS = 1 → |
|---|---|---|
| Test-Logic-Reset | Run-Test/Idle | Test-Logic-Reset |
| Run-Test/Idle | Run-Test/Idle | Select-DR-Scan |
| Select-DR-Scan | Capture-DR | Select-IR-Scan |
| Capture-DR | Shift-DR | Exit1-DR |
| Shift-DR | Shift-DR | Exit1-DR |
| Exit1-DR | Pause-DR | Update-DR |
| Pause-DR | Pause-DR | Exit2-DR |
| Exit2-DR | Shift-DR | Update-DR |
| Update-DR | Run-Test/Idle | Select-DR-Scan |
| Select-IR-Scan | Capture-IR | Test-Logic-Reset |
| Capture-IR | Shift-IR | Exit1-IR |
| Shift-IR | Shift-IR | Exit1-IR |
| Exit1-IR | Pause-IR | Update-IR |
| Pause-IR | Pause-IR | Exit2-IR |
| Exit2-IR | Shift-IR | Update-IR |
| Update-IR | Run-Test/Idle | Select-DR-Scan |

Useful sequences:
- **Reset from anywhere:** 5 TCKs with TMS = 1.
- Run-Test/Idle → Shift-IR: TMS = 1, 1, 0, 0.
- Run-Test/Idle → Shift-DR: TMS = 1, 0, 0.
- Shifting n bits: TMS = 0 for the first n−1 bits, **TMS = 1 on the last bit** (moves to Exit1 while shifting it), then TMS = 1, 0 → Update → Run-Test/Idle.

## 3. Registers

| Register | Facts |
|---|---|
| IR | Length is device-specific (e.g. 4, 5, 6, 10 bits). Capture-IR loads `…01` in the two LSBs (spec requirement), which helps count IR lengths in a chain |
| BYPASS | 1 bit. Selected by IR = all ones. Captures 0 |
| IDCODE | 32 bits, **LSB = 1**. After Test-Logic-Reset, the DR is IDCODE if the device has one (else BYPASS, which shifts out a 0 first) |
| Boundary scan | One cell per pin; length from the device's BSDL file |

Data shifts **LSB first** through TDI → register → TDO.

## 4. Chain discovery (what our probe program should do)

1. Reset (TMS = 1 × 5), go to Shift-DR, shift out 32 × k bits with TDI = 1.
2. Parse: a 1 bit starts a 32-bit IDCODE; a 0 bit is a BYPASS device (1 bit). Stop when you read the 1s you shifted in.
3. Shift IR with all 1s (everyone to BYPASS) and count the pattern to find total IR length.

## 5. Probe (host-side) design

- TCK half-period N ticks: 10 MHz → N = 3 (6 ticks/bit); 5 MHz → N = 6.
- Drive TMS/TDI while TCK is low (target samples on rising). Sample TDO on the **next rising edge** (it changed on the falling edge, so it has had half a period to settle, minus our input latency).
- At 10 MHz: half-period 50 ns; target's TDO delay (often 10–25 ns) + pad (~5 ns) + synchroniser (2 ticks, 33 ns) may exceed 50 ns. Use a configurable **sample delay** (as SPI) or run ≤ 5 MHz until measured.

## 6. Target (emulating a TAP) design

Synchronise TCK, act on its rising edge (shift TDI, step state), update TDO after the falling edge. Feasible to ~5 MHz TCK. A small emulated TAP (IDCODE + BYPASS + one user register) is a good demo of **target-side** emulation.

## 7. Hardware sketch

4-bit state register + next-state table (16 entries), IR/DR shift registers, TCK divider, bit counter. Or (our approach) the TMS sequence is just data bits shifted out alongside TDI.

## 8. On our engine

Probe: two OUT streams (TMS and TDI) + one IN stream (TDO) per bit; side-set drives TCK. Command-driven program: `RESET`, `SHIFT_IR(n, data)`, `SHIFT_DR(n, data)`, `IDLE(cycles)`. The host computes TMS patterns.

## 9. Verification

cocotb TAP model (or a real FPGA's JTAG port: read its IDCODE and compare with the vendor value); OpenOCD-compatible bit-bang mode as a stretch; sigrok `jtag` decoder.

## Sources

IEEE 1149.1 TAP state diagram and signal timing (sampling on rising, TDO on falling, 5 × TMS = 1 reset), as summarised by vendor app notes and the competition research notes; IDCODE LSB = 1 and Capture-IR `01` are standard 1149.1 requirements.
