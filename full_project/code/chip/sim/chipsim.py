"""PTV-32, the whole chip as a clock-exact simulator: pads in, pads out, from reset, no RTL needed.

    ui[7:0], uio[7:0] -> 2 synchroniser flops -> spike filter -> host link, registers, flags -> four ISS engines (isa/ptv.py) -> owner / open drain -> pads
                                                                  one bus: host words and engine-to-engine words; memories lent to the pair neighbour

Built from the contracts, not from the RTL: engines from isa/ptv.py, serial link and bus from host/sim/model.py (written from the register map),
pads and filter from register-map.md section 2. chip/sim/lock.py compares it with the RTL on every clock."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "isa"))
import ptv
from ptv import Engine, Shared, Word, DEPTH
REG, FIFO, MEM = 0, 1, 2
EMPTY = 0xF0000BAD                                     # word of a memory nobody has written: a reserved opcode, halts the engine

class Undefined(Exception):
    """somebody did what the specification leaves undefined: the comparison ends here"""

class View:
    """what engine k sees as its 128 words: its own memory, then the one of its pair neighbour"""
    def __init__(s, chip, k): s.c, s.k = chip, k
    def bank(s, a):
        if a >> 6 and s.c.run >> (s.k ^ 1) & 1: raise Undefined("memory of a running neighbour")
        return s.c.mem[s.k ^ (a >> 6)]
    def __getitem__(s, a): return s.bank(a)[a & 63]
    def __setitem__(s, a, v): s.bank(a)[a & 63] = v

class Filter:
    """a uio pad: a level is taken over after 4 equal clocks"""
    def __init__(s): s.q = s.n = 0
    def clock(s, x):
        if x == s.q: s.n = 0
        else:
            s.n += 1
            if s.n == 4: s.q, s.n = x, 0

class ChipSim:
    def __init__(s):
        s.mem = [[EMPTY] * 64 for _ in range(4)]; s.reset()
    def reset(s):
        """rst_n low: everything but the memories"""
        s.sh = Shared(); s.eng = [None] * 4; s.wake = 2; s.sync = [0x400000, 0x400000]; s.filt = [Filter() for _ in range(8)]
        s.run = s.pause = s.on = s.irq_rx = s.irq_tx = s.owner = 0; s.pend = [0] * 4; s.cause = [0] * 4; s.etx = s.emem = s.line = 0; s.last = 0
        s.prev = 0; s.bits = []; s.open = False; s.cmd = s.addr = s.advance = 0; s.evt = []; s.wrote = None; s.flight = None; s.stream = [0] * 32; s.mosi_d = 0
        for k in range(4): s.fresh(k)
    def fresh(s, k):
        """engine k as ON = 0 or a reset leaves it: every register and set-up register at its reset value, both FIFOs empty"""
        e = s.eng[k] = Engine([], dict(out_count=0, set_count=0, wrap=(0, 127), paired=True), s.sh, eid=k); e.mem = View(s, k); e.run = False
    # ------------------------------------------------------------ pads
    def drive(s):
        """(out, oe) of the 15 protocol pads P5-P19, bit 0 = P5, from the pin latches of their owners"""
        out = oe = 0
        for i in range(15):
            e = s.eng[s.owner >> 2 * i & 3]; p = 5 + i; v = e.pin_val[p]
            if e.pinmode_od >> p & 1: d = 1 - v; v = 0
            else: d = e.pin_dir[p]
            out |= v << i; oe |= (d if i < 8 else 1) << i
        return out, oe
    def pads(s):
        """the 24 pads as engines and host block see them in this clock"""
        v = s.sync[1]
        for i, f in enumerate(s.filt):
            if s.owner >> 30 + (i >> 2) & 1: v = v & ~(1 << 5 + i) | f.q << 5 + i
        return v
    def room(s, k): return len(s.eng[k].txf) + (1 if s.flight and k in s.flight[1] else 0) < DEPTH
    def host_word(s, k): r = s.eng[k].rxf; return int(bool(r and r[0].tag & 16))
    def halted(s): return sum(int(e.halted) << k for k, e in enumerate(s.eng))
    def status(s): return sum(s.host_word(k) << 28 + k | len(e.txf) << 20 + 2 * k | s.pend[k] << 16 + k | int(e.halted) << 12 + k | s.cause[k] << 3 * k for k, e in enumerate(s.eng))
    def miso(s, pads):
        if pads >> 22 & 1: return s.line
        if s.open and not s.bits and not pads >> 21 & 1:
            k = s.addr >> 6; return int(s.cmd & 3 != FIFO or ((not s.cmd & 8 or s.room(k)) and (not s.cmd & 4 or bool(s.host_word(k)))))
        return s.stream[0]
    def outputs(s):
        out, oe = s.drive(); m = s.miso(s.pads())
        if m is None: raise Undefined("read of an empty FIFO")
        return m << 7 | out >> 8, out & 255, oe & 255
    # ------------------------------------------------------------ one clock
    def clock(s, ui, uio):
        """ui, uio: levels on the input pads before the edge (uio: the wire, whoever drives it). Returns (uo_out, uio_out, uio_oe) after it."""
        if s.wake: s.wake -= 1; return s.outputs()             # the reset synchroniser lets go after two clocks
        pads = s.pads(); cs, sck, mosi = pads >> 22 & 1, pads >> 21 & 1, pads >> 20 & 1; miso = s.miso(pads); out, _ = s.drive(); E = s.eng
        if miso is None: raise Undefined("read of an empty FIFO")
        R, W, sp = s.cmd >> 2 & 1, s.cmd >> 3 & 1, s.cmd & 3; eng = s.addr >> 6; between = s.open and not s.bits; halted = s.halted()
        # ---- a host word completed one clock ago takes effect now, in memory two clocks later
        take = None; push = None; store = None; ctl = own = None; step = 0
        for e in list(s.evt):
            if e[0] == 1:
                take = e
                if e[1] == "word" and e[3] & 8:
                    _, _, w, c, a = e
                    if c & 3 == REG:
                        if a & 3 == 0: ctl = w; step = w >> 12 & 15
                        if a & 3 == 1: own = w
                        if a & 3 == 2: s.sh.fset |= w & 255; s.sh.fclr |= w >> 8 & 255
                    if c & 3 == FIFO: push = (w, [a >> 6])
            if e[0] == 2:
                if e[1] == "word" and e[3] & 8 and e[3] & 3 == MEM: store = (e[4] >> 6, e[4] & 63, e[2])
                s.evt.remove(e); s.advance = e[1] == "word"
        # ---- serial side: what the first edge of a word fetches
        rise = sck and not s.prev and not cs; pop = None; clear = None; load = None; reading = between and R
        if rise and not s.open and not s.bits: load = s.status()
        if rise and reading:
            load = 0
            if sp == FIFO: load = int(E[eng].rxf[0]) if E[eng].rxf else None; pop = eng
            if sp == REG:
                a = s.addr & 3
                if a == 0: load = s.status(); clear = "irq"
                if a == 1: load = sum((e.pc | int(e.paused) << 7) << 8 * k for k, e in enumerate(E))
                if a == 2: load = s.sh.flags | s.etx << 8 | s.emem << 9 | 0x3213 << 16; clear = "err"
        # ---- one word between engines, not in a clock that the host uses
        serve = None
        if take is None and pop is None:
            for d in range(1, 5):
                k = s.last + d & 3; q = E[k].rxf; t = [j for j in range(4) if q and q[0].tag >> j & 1 and s.room(j)]
                if t: serve = (k, t, int(q[0])); break
        line = int(bool(any(s.pend) or halted or s.etx or s.emem or any(s.host_word(k) and s.irq_rx >> k & 1 or s.room(k) and s.irq_tx >> k & 1 for k in range(4))))
        head = [e.rxf[0] if e.rxf else None for e in E]; full = [len(e.txf) == DEPTH for e in E]; clash = int(s.wrote is not None and s.run >> s.wrote & 1)
        s.wrote = store and store[0]
        if store and s.run >> store[0] & 1: store = None        # the host writes the memory of a running engine: ignored, reported one clock later
        # ======== the clock edge: engines on the state before it
        snap = [pads >> p & 1 for p in range(24)]; nirq = len(s.sh.irq)
        for k, e in enumerate(E):
            if s.on >> k & 1: e.run = bool(s.run >> k & 1); e.pause = bool(s.pause >> k & 1); e.step = bool(step >> k & 1); e.clock(snap)
        s.sh.commit(); s.sh.tb = s.sh.tb + 1 & 0xFFFFFFFFFFFF
        if store:
            k = store[0]; n = E[k ^ 1]
            if s.run >> (k ^ 1) & 1 and s.on >> (k ^ 1) & 1 and not n.halted and n.pc >= 64: raise Undefined("host writes a borrowed memory")
            s.mem[k][store[1]] = store[2]
        for k, e in enumerate(E):
            got = [i for i in s.sh.irq[nirq:] if i[0] == k and i[1] != "error"]; s.pend[k] = 1 if got else 0 if clear == "irq" else s.pend[k]
            if got: s.cause[k] = got[-1][1]
            t = head[k]
            if t is not None:                                   # destinations of the RX head that were served in this clock
                left = t.tag & ~(sum(1 << j for j in serve[1]) if serve and serve[0] == k else 0) & ~(16 if pop == k else 0)
                if left: e.rxf[0] = Word(t, left)
                else: e.rxf.pop(0)
        over = 0
        if s.flight:
            for k in s.flight[1]:
                if full[k]: over = 1
                elif s.on >> k & 1: E[k].txf.append(s.flight[0])
        s.etx = int(over or (s.etx and clear != "err")); s.emem = int(clash or (s.emem and clear != "err")); s.line = line
        if serve: s.last = serve[0]
        s.flight = push or (serve and (serve[2], serve[1]))
        if ctl is not None: s.run, s.pause, s.on, s.irq_rx, s.irq_tx = ctl & 15, ctl >> 4 & 15, ctl >> 8 & 15, ctl >> 16 & 15, ctl >> 20 & 15
        if own is not None: s.owner = own
        for k in range(4):
            if not s.on >> k & 1: s.fresh(k)
        # ---- serial side
        for e in s.evt: e[0] += 1
        if s.advance: s.addr = (s.addr & 0xC0 | s.addr + 1 & 63) if sp == FIFO else s.addr + 1 & 255; s.advance = 0
        opened = s.open
        if take and take[1] == "head": s.cmd, s.addr = take[2] >> 16 & 15, take[2] & 255; opened = True
        if rise:
            s.stream = s.stream[1:] + [s.mosi_d]
            if load is not None or reading: s.stream = [None] * 32 if load is None else [load >> 31 - k & 1 for k in range(32)]
            s.mosi_d = mosi; s.bits.append(mosi)
            if len(s.bits) == (32 if s.open else 24):
                w = 0
                for b in s.bits: w = w << 1 | b
                s.evt.append([1, "word" if s.open else "head", w, s.cmd, s.addr]); s.bits = []
        if cs: s.bits = []; opened = False
        s.open = opened; s.prev = sck
        # ---- pads
        for i, f in enumerate(s.filt): f.clock(s.sync[1] >> 5 + i & 1)
        s.sync = [miso << 23 | ui >> 5 << 20 | (out >> 8) << 13 | uio << 5 | ui & 31, s.sync[0]]
        for k, e in enumerate(E):                               # next word would come from a neighbour that is running
            if e.run and not e.halted and s.on >> k & 1 and e.pc >= 64 and s.run >> (k ^ 1) & 1: raise Undefined("memory of a running neighbour")
        return s.outputs()
