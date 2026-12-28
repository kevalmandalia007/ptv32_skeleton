"""Check: architecture candidates on a kernel cost model (Phase 2).

Each kernel is a pattern from the decomposition with its tick budget at the catalogue rate.
Per candidate: instructions (IMEM words for the kernel body) and ticks per unit, derived from
written sequences (see 02_architecture_candidates.md for the sequences), plus a status:
PASS = meets budget on one engine, no host help; PART = works with a workaround that costs a
second engine, host pre-encoding, IMEM blow-up or no recovery; FAIL = misses budget or needs a CPU.
Area proxy = per-engine flops (52.6 um2 each) + logic estimate from measured blocks (area-and-pin-budget.md).
"""
KERNELS = [  # id, name, budget ticks/unit, protocols represented
 ("K1",  "SPI ctrl full-duplex bit",           4,  "class B: SPI, flash, FPGA cfg, SD, APA102, 595"),
 ("K2",  "JTAG bit (TMS+TDI out, TDO in)",     6,  "JTAG, cJTAG, SBW, BiSS"),
 ("K3",  "UART full duplex, 1 Mbaud, 4x",      15, "UART, RS-232/422, MIDI, PPP (slot budget)"),
 ("K4",  "I2C bit with stretch + read-back",   150,"13 I2C-family protocols"),
 ("K5",  "SPI target bit (partner clock)",     6,  "SPI target, I2S/TDM slave, DVP"),
 ("K6",  "WS2812 bit (data -> duration)",      75, "26 duration-coded TX"),
 ("K7",  "3-class pulse-width decode symbol",  600,"15 classification RX (IRIG, NEC, SENT...)"),
 ("K8",  "USB-LS TX bit, NRZI + stuffing",     40, "USB-LS, HDLC, CAN TX"),
 ("K9",  "10BASE-T Manchester TX half-bit",    3,  "10BASE-T, S/PDIF, AES3"),
 ("K10", "host command dispatch",              60, "39 command protocols"),
 ("K11", "wait with timeout + recovery",       60, "42 timeout protocols"),
 ("K12", "8-bit capture per partner strobe",   10, "DVP, MII, LA"),
 ("K13", "CAN RX bit: resync, destuff, CRC",   60, "CAN, CAN FD, USB RX"),
]
# (instructions, ticks/unit, status, note)
CAND = {
 "C0 PRU-like RISC (conventional CPU)": {
  "K1": (6, 6, "FAIL", "no riders: clk write, data compute+write, read, insert, loop"),
  "K2": (8, 8, "FAIL", "two output bits + clock + input"),
  "K3": (14,14,"PASS", "cycle-counted polling loop, 16 regs"),
  "K4": (10,150,"PART","spin-wait on SCL has no timeout unless a counter loop is added"),
  "K5": (4, 6, "PART","spin-wait 1-cycle granularity + 2 sync: at budget"),
  "K6": (5, 75,"PASS", "cycle counting"),
  "K7": (8, 60,"PASS", "cycle counter + compare-branch"),
  "K8": (9, 9, "PASS", "V-USB style, 9 ops/bit within 40"),
  "K9": (3, 3, "FAIL", "needs shift+invert+write every 3 ticks with loop control"),
  "K10":(3, 3, "PASS", "jump table"),
  "K11":(3, 3, "PART","spin loop + counter, 3-cycle resolution"),
  "K12":(4, 4, "PASS", "wait strobe, read byte, store"),
  "K13":(14,14,"PASS", "software resync/destuff/CRC within 60"),
  "_flops": 16*32 + 2*32 + 120, "_logic_um2": 30000,
 },
 "C1 PIO classic (RP2350-style, 2 scratch regs, no ALU, no timeout)": {
  "K1": (2, 4, "PASS", "out side 0 [1]; in side 1 [1]; autopull/push"),
  "K2": (2, 6, "PASS", "out pins,2 side 0 [2]; in side 1 [2]"),
  "K3": (0, 0, "FAIL", "needs 4 counters: 2 state machines per UART"),
  "K4": (12,150,"PART","no timeout on stretch wait: bus hang needs a watchdog SM"),
  "K5": (3, 5, "PASS", "wait gpio; in; wait; out"),
  "K6": (4, 75,"PASS", "pico-examples ws2812"),
  "K7": (14,600,"PART","pulse width by 2-cycle decrement loops, compare only x!=y: staged loops per class"),
  "K8": (0, 0, "FAIL", "no ALU/counter room: Pico-PIO-USB pre-encodes on the CPU (we have none)"),
  "K9": (0, 0, "FAIL", "Pico-10BASE-T uses a CPU lookup table"),
  "K10":(1, 1, "PASS", "out pc"),
  "K11":(3, 4, "PART","jmp pin + x-- polling loop"),
  "K12":(3, 3, "PASS", "wait; in pins 8; autopush"),
  "K13":(0, 0, "FAIL", "can2040 needs the ARM for stuffing and CRC"),
  "_flops": 2*32 + 2*32 + 100, "_logic_um2": 14000,
 },
 "C2 Event-timeline engine (novel 1: XMOS/LOOM-style scheduled pin events)": {
  "K1": (5, 5, "FAIL", "2 timed emits + sample + 2 time adds per bit; needs wave-lane hardware"),
  "K2": (6, 6, "PART","at budget only with zero overhead"),
  "K3": (8, 8, "PASS", "two independent scheduled streams"),
  "K4": (10,150,"PASS", "select on pin OR timer"),
  "K5": (3, 6, "PART","wait-pin + emit: comparator adds a tick"),
  "K6": (3, 75,"PASS", "emit high @T, low @T+w"),
  "K7": (5, 60,"PASS", "timestamped waits: strongest case"),
  "K8": (8, 16,"PASS", "NRZI/stuff in ALU, emit per bit"),
  "K9": (0, 0, "FAIL", "one emit per half-bit at 3 ticks with time arithmetic"),
  "K10":(2, 2, "PASS", "computed jump"),
  "K11":(1, 1, "PASS", "select with timer"),
  "K12":(3, 3, "PASS", "wait strobe, sample, store"),
  "K13":(12,30,"PASS", "timestamps make resync explicit"),
  "_flops": 4*32 + 2*32 + 3*32 + 160, "_logic_um2": 38000,   # event comparators + queue
 },
 "C3 PTV fused control word (novel 2: fused pin/time/value + riders + events + coder in shift path)": {
  "K1": (2, 4, "PASS", "out pins,1 side 0 [1]; in pins,1 side 1 [1]"),
  "K2": (2, 6, "PASS", "out pins,2 side 0 [2]; in pins,1 side 1 [2]"),
  "K3": (20,10,"PASS", "proven in ISS: 10-tick constant-time slot, 1.5 Mbaud"),
  "K4": (9, 150,"PASS", "WAIT SCL high with timeout -> recovery target"),
  "K5": (4, 4, "PASS", "wait rise; in; wait fall; out: clock-exact WAIT"),
  "K6": (3, 75,"PASS", "jmp on next OSR bit + delays"),
  "K7": (6, 60,"PASS", "WAIT edge, CFG read time base, ALU sub, REG<0 branches"),
  "K8": (7, 40,"PASS", "software NRZI + stuffing (or coder, 2 instr)"),
  "K9": (1, 3, "PASS", "coder Manchester: out pins,1 [2] per half-bit, wrap"),
  "K10":(1, 1, "PASS", "out pc"),
  "K11":(1, 1, "PASS", "wait cond timeout -> target"),
  "K12":(2, 2, "PASS", "wait rise; in pins 8 (autopush)"),
  "K13":(8, 60,"PASS", "WAIT edge with timeout = soft DPLL; coder destuff; CRC in shift path"),
  "_flops": 4*32 + 2*32 + 32 + 24 + 140 + 60, "_logic_um2": 22000,
 },
}
SCORE = {"PASS": 2, "PART": 1, "FAIL": 0}

def main():
    print(f"{'kernel':5} {'budget':>6} | " + " | ".join(c.split()[0] for c in CAND))
    for k, name, budget, _ in KERNELS:
        row = []
        for c, d in CAND.items():
            ins, t, st, _ = d[k]
            row.append(f"{st:4} {ins:>2}i/{t:>3}t")
        print(f"{k:5} {budget:>6} | " + " | ".join(row))
    print()
    print(f"{'candidate':12} {'pass':>4} {'part':>4} {'fail':>4} {'score':>5} {'IMEM(sum i)':>11} {'flops/eng':>9} {'area/eng um2':>12} {'4 eng um2':>10}")
    res = []
    for c, d in CAND.items():
        sts = [d[k][2] for k, *_ in KERNELS]
        imem = sum(d[k][0] for k, *_ in KERNELS)
        area = d["_flops"] * 52.6 + d["_logic_um2"]
        s = sum(SCORE[x] for x in sts)
        res.append((s, c))
        print(f"{c.split()[0]:12} {sts.count('PASS'):>4} {sts.count('PART'):>4} {sts.count('FAIL'):>4} {s:>5} {imem:>11} {d['_flops']:>9} {area:>12,.0f} {4*area:>10,.0f}")
    print("\nwinner by expressibility score (tie-break 3, after area feasibility):", max(res)[1])

if __name__ == "__main__":
    main()
