# 02 Architecture candidates (Phase 2)

Check: checks/candidates.py (output checks/candidates.out). 13 kernels drawn from the decomposition patterns, each with its tick budget; per candidate the instruction count and ticks per unit from written sequences.

## 1. Candidates
| ID | Candidate | Style | Source of the idea |
|---|---|---|---|
| C0 | PRU-like RISC | conventional CPU baseline: 16 GPRs, pins as registers, compare-branch, cycle-counted timing, LOOP | TI PRU (F6) |
| C1 | PIO classic | conventional programmable-I/O baseline: RP2350 PIO semantics scaled to 32-bit words, 2 scratch registers, no ALU, no timeout | RP2040/RP2350 (F1-F5) |
| C2 | Event-timeline engine | NOVEL 1: instructions schedule pin events at absolute times (emit/sample at T), waits return timestamps, select = condition OR timer | XMOS timed ports, LOOM (F8, F10) |
| C3 | PTV fused control word | NOVEL 2: every 32-bit word fuses one Pin/Time/Value action with fixed riders (role-mapped side-set, delay), waits are clock-exact with timeout, a 64-entry condition space includes latched hardware events, helpers sit in the shift path (stuffing transparent to the program) | this project (decomposition s7, s10) |

## 2. Result
| Kernel (budget) | C0 | C1 | C2 | C3 |
|---|---|---|---|---|
| K1 SPI full-duplex bit (4) | FAIL 6t | PASS 4t | FAIL 5t | PASS 4t |
| K2 JTAG bit (6) | FAIL 8t | PASS 6t | PART | PASS 6t |
| K3 UART full duplex 1 Mbaud slot (15) | PASS | FAIL (2 SMs) | PASS | PASS 10t (proven) |
| K4 I2C bit with stretch (150) | PART (no timeout) | PART | PASS | PASS |
| K5 SPI target bit (6) | PART | PASS | PART | PASS 4t |
| K6 WS2812 bit (75) | PASS | PASS | PASS | PASS |
| K7 3-class pulse decode (600) | PASS | PART (decrement loops) | PASS | PASS |
| K8 USB-LS TX bit, NRZI + stuff (40) | PASS | FAIL (needs CPU) | PASS | PASS (software, 7 instr) |
| K9 Manchester half-bit (3) | FAIL | FAIL | FAIL | PASS (coder) |
| K10 command dispatch | PASS | PASS | PASS | PASS |
| K11 wait with timeout | PART | PART | PASS | PASS |
| K12 8-bit capture per strobe (10) | PASS | PASS | PASS | PASS |
| K13 CAN RX bit (60) | PASS | FAIL (needs CPU) | PASS | PASS |
| **Pass / part / fail** | 7 / 3 / 3 | 6 / 3 / 4 | 9 / 2 / 2 | **13 / 0 / 0** |
| IMEM words (sum over kernels) | 91 | 44 (but 4 kernels impossible) | 66 | 66 |
| Area per engine (flops x 52.6 + logic) | 66,600 um2 | 26,000 | 61,600 | 45,600 |

## 3. Why C3 wins and what it takes from the others
- Tie-break 1 (HLD compliance): C0 breaks the HLD (16 registers, no riders, CPU-style), C2 needs event comparators and queues outside the HLD's engine definition. C1 and C3 fit the frozen engine.
- Tie-break 2 (feasibility): C0 x4 = 266k um2 and C2 x4 = 246k um2 for cores alone vs the HLD budget of 136k + 12k (divider/timer): both infeasible with the frozen FIFOs, helpers and pin subsystem. C3 = 182k (about 23% over the HLD core estimate; audited in Phase 4).
- Tie-break 3 (expressibility): only C3 passes every kernel. Fairness check: giving the helper pool to C1 would fix K9 but not K3 (registers), K4/K11 (timeouts), K7 (compare), K8/K13 (ALU + counters).
- Ideas adopted from C2: absolute time is a resource the program reads (48-bit time base, captures, compares) and "wait for condition OR time" is one instruction (WAIT timeout). Rejected from C2: scheduling every pin event through comparators (fails class B, costs area).
- Ideas adopted from C0: compare via ALU + sign condition, bit-test conditions (PRU QBBS lesson: next OSR bit, last ISR bit). Rejected: register-file CPU and cycle-counted timing (fails K1/K2, area).
- Ideas kept from C1: PIO mnemonics, side-set + delay riders, autopull/autopush, wrap, out pc (the judges cite PIO as the reference).

## 4. Kernel sequences for C3 (final syntax, verified in Phase 4 where marked)
```
K1  loop: out pins, 1  side 0 [1]          ; MOSI, SCK low      (wrap, autopull/autopush)
          in  pins, 1  side 1 [1]          ; sample, SCK high
K2  loop: out pins, 2  side 0 [2]          ; TMS+TDI, TCK low
          in  pins, 1  side 1 [2]          ; TDO, TCK high
K5  bit:  wait pin 0 rise                  ; SCK rise (clock-exact)
          in   pins, 1                     ; MOSI
          wait pin 0 fall
          out  pins, 1                     ; MISO (next bit already in OSR)
K6  bit:  out  x, 1        side 1 [T0H-2]  ; high, fetch bit
          jmp  !x, zero    side 1          ;
          jmp  tail        side 1 [T1H-T0H-2]
    zero: nop              side 0 [T1H-T0H-2]
    tail: nop              side 0 [rest]   ; (assembler computes delays)
K7  sym:  wait pin 0 fall  timeout gap     ; edge or frame gap
          cfg  read y, TB_LO
          alu  x, y - z                    ; width = now - last
          mov  z, y
          alu  x, x - w                    ; w = threshold
          jmp  x<0, short                  ; classify
K9  loop: out pins, 1 [2]                  ; coder in Manchester mode emits half-symbols; wrap
K11       set timer, 2000
          wait pin 1 high timeout stuck    ; SCL released or recovery
```
