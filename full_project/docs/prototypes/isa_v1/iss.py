"""Draft ISA v1 behavioural ISS (18 Dec 2026).

Purpose: test programs against a DRAFT instruction set before any bit encoding
is fixed. Semantics follow design/isa-inputs.md; every feature used is logged
so the encoding can be derived from what programs actually need.

Timing model (matches design/high-level-architecture.md):
  - one instruction per engine tick (divider enable), plus [delay] ticks
  - side-set applies on the instruction's first tick, even if it stalls
  - outputs: written at the end of the tick, reach the pad 1 clock later
  - inputs: engine sees the pad as it was SYNC clocks ago (2 normal, 1 fast)
"""
import re

MASK = 0xFFFFFFFF
REGS = ("x", "y", "z", "w")
JMP_CONDS = ("always", "!x", "x--", "!y", "y--", "!z", "z--", "!w", "w--",
             "pin", "!pin", "txne", "rxnf", "osre", "!osre", "x!=y")


class Ins:
    def __init__(s, op, args, side, delay, label, src):
        s.op, s.args, s.side, s.delay, s.label, s.src = op, args, side, delay, label, src


def assemble(text, params=None):
    """Tiny assembler. Line: [label:] op arg, arg [side v] [delay]  ; comment"""
    params = dict(params or {})
    lines, labels = [], {}
    for raw in text.splitlines():
        line = raw.split(";")[0].strip()
        if not line:
            continue
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            labels[m.group(1)] = len(lines)
            line = m.group(2).strip()
            if not line:
                continue
        lines.append(line)
    prog = []
    for i, line in enumerate(lines):
        delay = 0
        m = re.search(r"\[([^\]]+)\]\s*$", line)
        if m:
            delay = int(eval(m.group(1), {}, params))
            line = line[:m.start()].strip()
        side = None
        m = re.search(r"\bside\s+(\S+)\s*$", line)
        if m:
            side = int(eval(m.group(1), {}, params))
            line = line[:m.start()].strip()
        parts = line.split(None, 1)
        op = parts[0].lower()
        args = [a.strip() for a in parts[1].split(",")] if len(parts) > 1 else []
        prog.append(Ins(op, args, side, delay, None, line))
    for ins in prog:  # resolve labels and constant expressions
        res = []
        for a in ins.args:
            keywords = REGS + ("pins", "pindirs", "null", "isr", "osr", "pc", "block", "noblock")
            if a in labels:
                res.append(labels[a])
            elif a in JMP_CONDS or a in keywords or a.startswith("~"):
                res.append(a)
            else:
                res.append(int(eval(a, {}, params)))
        ins.args = res
    return prog, labels


class Divider:
    """16.8 fractional divider: one enable per div clocks on average."""
    def __init__(s, div=1.0):
        s.D = max(256, int(round(div * 256)))   # period in 1/256 clocks
        s.acc = 0

    def step(s):
        s.acc += 256
        if s.acc >= s.D:
            s.acc -= s.D
            return True
        return False


class Engine:
    def __init__(s, prog, *, in_base=0, out_base=0, set_base=0, jmp_pin=0,
                 side_base=0, side_count=0, wrap=None, autopush=None,
                 fifo_depth=4, div=1.0, sync=2):
        s.prog = prog
        s.in_base, s.out_base, s.set_base = in_base, out_base, set_base
        s.jmp_pin, s.side_base, s.side_count = jmp_pin, side_base, side_count
        s.wrap_bottom, s.wrap_top = wrap if wrap else (0, len(prog) - 1)
        s.autopush = autopush          # (threshold, blocking) or None
        s.depth = fifo_depth
        s.div = Divider(div)
        s.sync = sync
        s.pc = 0
        s.r = dict(x=0, y=0, z=0, w=0)
        s.osr = s.isr = 0
        s.osr_cnt = 32                 # OSR starts empty
        s.isr_cnt = 0
        s.delay = 0
        s.txf, s.rxf = [], []
        s.out = {}                     # pin -> value driven (next pad value)
        s.rx_overflow = 0
        s.used = set()                 # features used (for encoding decisions)
        s.max_imm = 0
        s.ticks = 0

    # pin read hook, set by the testbench: f(pin_index) -> level seen now
    read_pin = None

    def _pin(s, i):
        return s.read_pin(i % 24)

    def tick(s):
        if not s.div.step():
            return
        s.ticks += 1
        if s.delay:
            s.delay -= 1
            return
        ins = s.prog[s.pc]
        if ins.side is not None:
            s.used.add("side")
            for b in range(s.side_count):
                s.out[(s.side_base + b) % 24] = (ins.side >> b) & 1
        nxt = s.wrap_bottom if s.pc == s.wrap_top else s.pc + 1
        op, a = ins.op, ins.args
        s.used.add(op)
        if op == "jmp":
            cond, tgt = ("always", a[0]) if len(a) == 1 else (a[0], a[1])
            s.used.add("jmp " + cond)
            taken = s._cond(cond)
            if taken:
                nxt = tgt
        elif op == "set":
            dst, imm = a
            s.max_imm = max(s.max_imm, imm)
            if dst == "pins":
                s.out[s.set_base % 24] = imm & 1
            else:
                s.r[dst] = imm & MASK
        elif op == "mov":
            dst, src = a
            v = s._src(src)
            if dst in REGS:
                s.r[dst] = v
            elif dst == "isr":
                s.isr, s.isr_cnt = v, 0
            elif dst == "osr":
                s.osr, s.osr_cnt = v, 0
        elif op == "out":
            dst, n = a
            n = n or 32
            data = s.osr & ((1 << n) - 1) if n < 32 else s.osr
            s.osr = (s.osr >> n) & MASK if n < 32 else 0
            s.osr_cnt = min(32, s.osr_cnt + n)
            if dst == "pins":
                for b in range(n):
                    s.out[(s.out_base + b) % 24] = (data >> b) & 1
            elif dst in REGS:
                s.r[dst] = data
            elif dst == "pc":
                nxt = data
        elif op == "in":
            src, n = a
            n = n or 32
            if src == "pins":
                bits = 0
                for b in range(n):
                    bits |= s._pin(s.in_base + b) << b
            else:
                bits = s._src(src) & ((1 << n) - 1)
            s.isr = ((s.isr >> n) | (bits << (32 - n))) & MASK if n < 32 else bits
            s.isr_cnt = min(32, s.isr_cnt + n)
            if s.autopush and s.isr_cnt >= s.autopush[0]:
                s.used.add("autopush")
                if len(s.rxf) < s.depth:
                    s.rxf.append(s.isr)
                else:
                    s.rx_overflow += 1     # non-blocking autopush: drop + flag
                s.isr, s.isr_cnt = 0, 0
        elif op == "pull":
            block = (a[0] if a else "block") == "block"
            if s.txf:
                s.osr, s.osr_cnt = s.txf.pop(0), 0
            elif block:
                return                     # stall
        elif op == "push":
            block = (a[0] if a else "block") == "block"
            if len(s.rxf) < s.depth:
                s.rxf.append(s.isr)
                s.isr, s.isr_cnt = 0, 0
            elif block:
                return
        elif op == "nop":
            pass
        else:
            raise ValueError("unknown op " + op)
        s.pc, s.delay = nxt, ins.delay

    def _cond(s, c):
        r = s.r
        if c == "always":
            return True
        if c in ("!x", "!y", "!z", "!w"):
            return r[c[1]] == 0
        if c.endswith("--"):
            k = c[0]
            t = r[k] != 0                  # PIO semantics: test, then decrement
            r[k] = (r[k] - 1) & MASK
            return t
        if c == "pin":
            return s._pin(s.jmp_pin) == 1
        if c == "!pin":
            return s._pin(s.jmp_pin) == 0
        if c == "txne":
            return len(s.txf) > 0
        if c == "rxnf":
            return len(s.rxf) < s.depth
        if c == "osre":
            return s.osr_cnt >= 32
        if c == "!osre":
            return s.osr_cnt < 32
        if c == "x!=y":
            return r["x"] != r["y"]
        raise ValueError(c)

    def _src(s, src):
        inv = src.startswith("~")
        src = src.lstrip("~")
        v = {"null": 0, "isr": s.isr, "osr": s.osr}.get(src)
        if v is None:
            v = s.r[src]
        return (~v) & MASK if inv else v
