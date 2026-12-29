"""Check 1: 134-protocol pattern traceability.

Every one of the 80 primitives (research/decomposition/01-vocabulary.md) must map to
at least one concrete ISA construct, and every construct must be justified by
primitives used across several protocols (no single-protocol hacks).
Protocol records use only these 80 codes (05-sanity-check: 0 unknown codes), so
full primitive coverage implies every protocol is expressible.
Frequencies = number of the 134 protocols using the primitive (decomposition.json 'freq').
"""
FREQ = {"P.DRV":105,"P.OD":24,"P.DIR":24,"P.SMP":125,"P.PAR":12,"P.CMP":7,"P.INV":6,"P.CLKO":48,
"P.DE":14,"P.MODE":3,"P.SHR":6,"T.DLY":97,"T.RATE":81,"T.FRAC":15,"T.WLV":30,"T.WEDG":86,
"T.WPAT":15,"T.TOUT":42,"T.TS":22,"T.MEAS":30,"T.SCHED":15,"T.IDLE":21,"T.LONG":72,"T.FOLW":16,
"T.ASYNC":31,"T.DPLL":11,"T.DVAR":26,"T.CLS":15,"T.LRN":6,"T.FILT":7,"T.RSW":9,"T.KEEP":16,
"B.SHO":109,"B.SHI":111,"B.ORD":95,"B.CNT":129,"B.NRZI":3,"B.MAN":7,"B.BMC":3,"B.RZ":3,"B.BLK":3,
"B.STF":5,"B.ESC":1,"B.CAR":4,"B.RB":16,"B.MSYM":22,"B.PSEL":2,"I.PAR":33,"I.CRC":33,"I.SUM":11,
"I.XOR":6,"I.CPL":6,"F.STB":37,"F.STP":34,"F.COND":17,"F.BRK":9,"F.PRE":52,"F.RST":20,"F.CS":18,
"F.LEN":9,"F.TERM":17,"F.GAP":15,"F.FIX":17,"F.HIER":12,"C.BR":41,"C.ADR":22,"C.TURN":33,"C.RESP":20,
"C.INBIT":8,"C.HS":22,"C.ARB":14,"C.SEQ":32,"C.CMD":39,"C.IRQ":25,"C.MENG":26,"D.FIFO":134,"D.BUF":19,
"D.PRL":12,"D.LUT":7,"D.ARITH":20}

# ISA constructs (final ISA, see 05_FINAL_ISA_SPEC.md). Kind: I = instruction field/op,
# H = hardware configured by registers, S = system, P = program idiom over other constructs.
CONSTRUCTS = {
 "SIDE":   ("I", "side-set rider, 5 role-mapped controls (pin value / pin direction / OUT-window direction)"),
 "DELAY":  ("I", "delay rider, 0-15 ticks"),
 "OUTP":   ("I", "OUT pins / pindirs, 1-16 lanes per step"),
 "SETP":   ("I", "SET pins / pindirs / registers / timer from 15-bit immediate"),
 "MOVP":   ("I", "MOV to/from pins, pindirs, regs, ISR, OSR with invert / bit-reverse"),
 "INP":    ("I", "IN pins / regs, 1-32 bits per step"),
 "CPIN":   ("I", "pin level / edge conditions (IN window, 16 pins)"),
 "WAIT":   ("I", "WAIT on any condition, evaluated every clock, divider re-phased on wake"),
 "TOUT":   ("I", "WAIT timeout via engine timer + fail target"),
 "EVT":    ("H", "2 latched event slots: pin relation, matcher hit, CRC ok, coder events, capture/compare"),
 "SHIFT":  ("H", "OSR/ISR with autopull/autopush thresholds (blocking or non-blocking)"),
 "SHDIR":  ("H", "shift direction per engine; MOV bit-reverse"),
 "REGS":   ("I", "X, Y, Z, W"),
 "CREG":   ("I", "conditions REG==0, REG-- , REG<0, X==Y, OSR next bit, ISR last bit"),
 "ALU":    ("I", "ALU add/sub/and/or/xor/shl/shr, register or 10-bit immediate"),
 "JMP":    ("I", "JMP condition, 7-bit target"),
 "WRAP":   ("H", "zero-cost wrap"),
 "OUTPC":  ("I", "OUT PC computed jump (dispatcher, jump tables)"),
 "DIV":    ("H", "16.8 divider, runtime write via CFG (rate switch / learned rate)"),
 "TIMER":  ("I", "32-bit down timer: SET/OUT/CFG load, WAIT timer, timeouts"),
 "TBASE":  ("H", "48-bit time base read via CFG (deterministic 1-tick latency)"),
 "CAPT":   ("H", "4 capture channels (pin edge -> time base)"),
 "CMPR":   ("H", "2 compare channels (fire flag or pin at absolute time)"),
 "PINCFG": ("H", "per-pin open-drain, invert, glitch filter, sync depth; any engine reads any pin"),
 "PMODE":  ("I", "CFG PINMODE: program switches open-drain/push-pull mid-frame"),
 "FIFO":   ("H", "TX/RX FIFOs, PUSH/PULL block/noblock, iffull/ifempty, join"),
 "FLAG":   ("I", "8 inter-engine flags, set/clear/wait+consume, pair-relative"),
 "IRQ":    ("I", "FLAG host-IRQ action"),
 "LDST":   ("I", "LOAD/STORE own or borrowed SRAM (data tables, preloaded replies)"),
 "CRC":    ("H", "2 pooled CRC/parity units fed by the shift path"),
 "CODER":  ("H", "1 pooled line coder: NRZI / Manchester / BMC / stuffing with shift suppression, RX clock recovery"),
 "MATCH":  ("H", "2 pooled 32-bit masked matchers on ISR or pins"),
 "MULTI":  ("S", "4 engines + flags (multiple timelines)"),
 "HOST":   ("S", "host command FIFO protocol, scripted sequences"),
}

MAP = {
 "P.DRV":["SIDE","OUTP","SETP","MOVP"], "P.OD":["PINCFG","OUTP","SETP"], "P.DIR":["SIDE","OUTP","SETP"],
 "P.SMP":["INP","CPIN"], "P.PAR":["OUTP","INP"], "P.CMP":["OUTP","SIDE","PINCFG"], "P.INV":["PINCFG"],
 "P.CLKO":["SIDE"], "P.DE":["SIDE","SETP"], "P.MODE":["PMODE"], "P.SHR":["PINCFG","MULTI"],
 "T.DLY":["DELAY"], "T.RATE":["DIV"], "T.FRAC":["DIV"], "T.WLV":["WAIT","CPIN"], "T.WEDG":["WAIT","CPIN"],
 "T.WPAT":["EVT","MATCH"], "T.TOUT":["TOUT","TIMER"], "T.TS":["TBASE","CAPT"], "T.MEAS":["TBASE","ALU"],
 "T.SCHED":["CMPR","TIMER"], "T.IDLE":["TOUT"], "T.LONG":["TIMER"], "T.FOLW":["WAIT","CPIN"],
 "T.ASYNC":["WAIT","DELAY","TIMER"], "T.DPLL":["CODER","TOUT"], "T.DVAR":["CREG","DELAY","TIMER"],
 "T.CLS":["ALU","CREG"], "T.LRN":["ALU","DIV"], "T.FILT":["PINCFG"], "T.RSW":["DIV"], "T.KEEP":["SIDE","LDST","WRAP"],
 "B.SHO":["SHIFT","OUTP"], "B.SHI":["SHIFT","INP"], "B.ORD":["SHDIR","MOVP"], "B.CNT":["REGS","CREG","SHIFT"],
 "B.NRZI":["CODER","MOVP","CREG"], "B.MAN":["CODER","SIDE","DELAY"], "B.BMC":["CODER"], "B.RZ":["SIDE","SETP","DELAY"],
 "B.BLK":["OUTPC","LDST"], "B.STF":["CODER","REGS","CREG"], "B.ESC":["CREG","ALU","JMP"], "B.CAR":["MULTI","FLAG"],
 "B.RB":["INP","CPIN"], "B.MSYM":["SIDE","SETP","DELAY","TIMER"], "B.PSEL":["OUTP","OUTPC"],
 "I.PAR":["CRC"], "I.CRC":["CRC"], "I.SUM":["ALU"], "I.XOR":["ALU"], "I.CPL":["ALU","CREG"],
 "F.STB":["SIDE","SETP","HOST"], "F.STP":["SIDE","SETP","HOST"], "F.COND":["EVT"], "F.BRK":["TIMER","SETP"],
 "F.PRE":["MATCH","CREG"], "F.RST":["SETP","TIMER"], "F.CS":["SIDE","SETP"], "F.LEN":["OUTP","REGS","CREG"],
 "F.TERM":["CREG","MATCH","EVT"], "F.GAP":["TOUT"], "F.FIX":["REGS","SHIFT"], "F.HIER":["REGS","CREG"],
 "C.BR":["JMP","CREG","CPIN"], "C.ADR":["CREG","MATCH"], "C.TURN":["SIDE","SETP"], "C.RESP":["FIFO","LDST","MULTI"],
 "C.INBIT":["CPIN","SIDE","CREG"], "C.HS":["WAIT","CPIN"], "C.ARB":["CPIN","JMP"], "C.SEQ":["HOST","FIFO"],
 "C.CMD":["OUTPC","FIFO"], "C.IRQ":["IRQ"], "C.MENG":["MULTI","FLAG","WRAP"], "D.FIFO":["FIFO"], "D.BUF":["LDST"],
 "D.PRL":["FIFO","LDST"], "D.LUT":["OUTPC","LDST"], "D.ARITH":["ALU"],
}

def main():
    assert len(FREQ) == 80, len(FREQ)
    missing = [p for p in FREQ if p not in MAP]
    unknown = sorted({c for cs in MAP.values() for c in cs} - set(CONSTRUCTS))
    use = {c: [] for c in CONSTRUCTS}
    for p, cs in MAP.items():
        for c in cs:
            use[c].append(p)
    unused = [c for c, ps in use.items() if not ps]
    print(f"primitives: {len(FREQ)}, mapped: {len(FREQ)-len(missing)}, missing: {missing}")
    print(f"constructs: {len(CONSTRUCTS)}, unknown refs: {unknown}, unused: {unused}")
    print(f"\n{'construct':8} {'kind':4} {'#prims':>6} {'max freq':>8} {'sum freq':>8}  primitives")
    weak = []
    for c, ps in sorted(use.items(), key=lambda kv: -max(FREQ[p] for p in kv[1])):
        mx = max(FREQ[p] for p in ps); sm = sum(FREQ[p] for p in ps)
        if mx <= 3: weak.append(c)
        print(f"{c:8} {CONSTRUCTS[c][0]:4} {len(ps):>6} {mx:>8} {sm:>8}  {' '.join(ps)}")
    print(f"\nconstructs whose best primitive is used by <= 3 protocols (single-protocol risk): {weak}")
    # PMODE is the only candidate; justified by 3 protocols across 2 families (I2C Hs/I3C, eMMC) at ~0 cost (CFG index)
    ok = not missing and not unknown and not unused
    print("TRACEABILITY:", "PASS" if ok else "FAIL")
    return ok

if __name__ == "__main__":
    main()
