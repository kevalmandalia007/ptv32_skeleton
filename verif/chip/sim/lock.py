"""Lock-step of the RTL of the whole chip (real top level, chip/rtl/project.v) with the whole-chip simulator (chipsim.py).
Both get the same pads on every clock, from reset on; after every clock the 24 output bits, the synchronised and filtered pads, the flags and the
state of all four engines must be equal, and the memories at the end. A simulated RP2350 on the four host wires starts, stops, resets, pauses,
steps and reloads engines, moves words, changes owners and filters, sets flags and sometimes breaks the rules, while four random programs run,
in half of the pairs with a borrowed memory.          usage: lock.py SEED SECONDS [LIB]        a failing episode is printed as seed.episode"""
import collections, ctypes, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", ".."); sys.path[:0] = [HERE, os.path.join(ROOT, "sim"), os.path.join(ROOT, "host", "sim")]
import cosim, fuzz, ptv, rp2350
from cosim import NAMES, Mismatch
from chipsim import ChipSim, Undefined
from ptv import assemble, setup_words
U32 = ctypes.c_uint32; COV = collections.Counter()

class Rtl:
    deep = True                                        # the inside of the chip can be compared too; False: pads only (cocotb, netlist)
    def __init__(s, lib=None):
        L = s.L = ctypes.CDLL(os.path.abspath(lib or os.path.join(HERE, "build", "liblock.so"))); L.c_new.restype = ctypes.c_void_p; L.c_rd.restype = U32
        L.c_wr.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, U32]; s.h = ctypes.c_void_p(L.c_new()); s.o = (U32 * 9)(); s.st = (U32 * 48)()
    def __del__(s): s.L.c_del(s.h)
    def clock(s, ui, uio, rst_n=1): s.L.c_step(s.h, ui, uio, rst_n, s.o); return s.o
    def state(s, k): s.L.c_state(s.h, k, s.st); return s.st

class Probe(cosim.Rtl):
    """comparison of one engine, taken from sim/cosim.py"""
    def __init__(s, e): s.e = e; s.hist = []; s.clk = 0; s.rev = e.cfg["rev_pull"]; s.st = None
    def __del__(s): pass

class Both:
    """RTL and simulator side by side"""
    def __init__(s, lib=None, rtl=None): s.rtl = rtl or Rtl(lib); s.sim = ChipSim(); s.p = [Probe(e) for e in s.sim.eng]; s.t = 0; s.o = (0, 0, 0); s.fell = [-9] * 4
    def poke(s, k, a, words):
        for i, w in enumerate(words): s.sim.mem[k][a + i] = w; s.rtl.L.c_wr(s.rtl.h, k, a + i, w)
    def clock(s, ui, uio):
        s.t += 1; q = [len(e.txf) for e in s.sim.eng]; o = s.rtl.clock(ui, uio); want = s.o = s.sim.clock(ui, uio)
        for k, e in enumerate(s.sim.eng):
            p = s.p[k]
            if p.e is not e: p.e = e; p.rev = e.cfg["rev_pull"]
            if e.cfg["rev_pull"] != p.rev:
                if q[k] or e.txf: raise Undefined("bit order changed with words in the FIFO")
                p.rev = e.cfg["rev_pull"]
            if max(e.cfg["in_base"], e.cfg["out_base"], e.cfg["set_base"], e.cfg["side_base"]) > 23: raise Undefined("window base")
        for k, e in enumerate(s.sim.eng): s.fell[k] = s.fell[k] if e.halted else s.t + 1
        if s.rtl.deep and o[6] != s.sim.emem:
            raise Mismatch(f"clock {s.t}: clash bit rtl {o[6]} sim {s.sim.emem}, halted since {s.fell}")
        got = (o[0], o[1] & o[2], o[2]); w = (want[0], want[1] & want[2], want[2])
        if got != w: raise Mismatch(f"clock {s.t}: pads (uo, uio, oe) rtl {[hex(v) for v in got]} sim {[hex(v) for v in w]}")
        if s.rtl.deep and o[3] != s.sim.pads(): raise Mismatch(f"clock {s.t}: synchronised pads rtl {o[3]:#x} sim {s.sim.pads():#x}")
        if s.rtl.deep and o[4] != s.sim.sh.flags: raise Mismatch(f"clock {s.t}: flags rtl {o[4]:#x} sim {s.sim.sh.flags:#x}")
        if s.rtl.deep:
            if o[7] | o[8] << 32 != s.sim.sh.tb: raise Mismatch(f"clock {s.t}: time base rtl {o[7] | o[8] << 32} sim {s.sim.sh.tb}")
            for k, p in enumerate(s.p): p.clk = s.t; p.st = s.rtl.state(k); p.compare()
            if s.t & 1023 == 0: s.memories()
        return s.o
    def memories(s):
        for k in range(4):
            for a in range(64):
                v = s.rtl.L.c_rd(s.rtl.h, k, a)
                if v != s.sim.mem[k][a]: raise Mismatch(f"clock {s.t}: memory {k} word {a}: rtl {v:#x} sim {s.sim.mem[k][a]:#x}")

# ------------------------------------------------------------ random programs
def program(r, borrow):
    """128 words if the neighbour lends its memory, otherwise 64 words that stay at home"""
    n = 128 if borrow else 64; focus = [r.choice([0, 1, 1, 3, 6]) + .05 for _ in range(11)]; focus[4] += r.choice([0, 3]); tight = r.random() < .4; size = r.randrange(2, 9) if tight else n; base = r.randrange(n - size + 1) if tight else 0
    if tight: focus = [1, 1, 5, 5, 4, 2, 1, 1, 1, .5 * borrow, .7]
    m = []
    while len(m) < n:
        w = fuzz.instr(r, focus); op = w >> 28
        if op in (0, 1): w = w & ~(127 << 4) | (base + r.randrange(size)) << 4
        if op == 3 and not borrow and w >> 14 & 15 == 6: continue                                     # out pc: anywhere in 128 words
        if op == 9 and not borrow:                                                                    # keep the address in the own memory
            x = w >> 13 & 3; m.append(7 << 28 | x << 16 | x << 14 | 2 << 11 | 1 << 10 | 63); w &= ~(127 << 6)
        if op == 10 and not w >> 17 & 1 and w >> 10 & 31 in (4, 5, 6) and r.random() < .9: continue   # new windows, modes and wraps end most episodes
        if op == 4 and not w >> 17 & 1 and r.random() < .7: w = w & ~(31 << 10) | r.choice([1, 2, 4, 8, 16, 16, 31, 0]) << 10
        m.append(w)
    m = m[:n]; m[n - 1] = r.randrange(n) << 4
    if tight: m[0] = base << 4
    return m, ((base, base + size - 1) if tight else (r.randrange(n), r.randrange(n)))

def boot_words(e):
    """two programs that bring a reset engine into the configuration of e, with all values in memory (no host words)"""
    g = lambda v, idx: sum(v[p] << i for i, p in enumerate(idx)); WIN = 5 << 5 | 16 << 20
    v1 = [WIN, g(e.pin_val, range(5, 21)), sum((e.pinmode_od >> p & 1) << i for i, p in enumerate(range(5, 21))), g(e.pin_dir, range(5, 13)), *e.r[1:], e.isr]
    c = ["cfg WIN, x", "mov osr, x\n out pins, 16", "cfg PINMODE, x", "mov osr, x\n out pindirs, 8"]; b = 22; src = "\n".join(f" set x, 0\n load x, [x + {b + i}]\n {t}" for i, t in enumerate(c))
    src += f"\n set x, 0\n load y, [x + {b + 4}]\n load z, [x + {b + 5}]\n load w, [x + {b + 6}]\n load x, [x + {b + 7}]\n mov isr, x\n mov osr, null\nh: jmp h"
    p1 = assemble(src)[0]; assert len(p1) == b, len(p1)
    late = ("DIV", "WRAP"); items = sorted(setup_words(e), key=lambda i: late.index(i[0]) if i[0] in late else -1); n = len(items); top = dict(items)["WRAP"] & 127
    pad = next(k for k in range(5) if top not in range(3 * n + k, 3 * n + 3 + k)); b = 3 * n + 3 + pad
    code = [ln for k, (nm, _) in enumerate(items) for ln in ([" nop"] * pad if nm == "WRAP" else []) + [" set x, 0", f" load x, [x + {b + k}]", f" cfg {nm}, x"]]
    p2 = assemble("\n".join(code + [" set x, 0", f" load x, [x + {b + n}]", "h: jmp h"]))[0]; assert len(p2) == b
    return p1 + v1, p2 + [v for _, v in items] + [e.r[0]]

class World:
    """everything outside the chip: noise on the free pads"""
    def __init__(s, r): s.r = r; s.v = r.getrandbits(13); s.p = [r.choice([0, .01, .05, .2, .5]) for _ in range(13)]
    def pads(s, out, oe):
        for i, p in enumerate(s.p):
            if p and s.r.random() < p: s.v ^= 1 << i
        n = s.v >> 5; return s.v & 31, out & oe | n & ~oe & 255

def session(r, both, link, api, length):
    """the RP2350: set up four engines, then do whatever it likes"""
    a, l = api, link; sim = both.sim; cfgs = []; borrow = [r.random() < .5, r.random() < .5]; lender = [borrow[k >> 1] and k & 1 for k in range(4)]
    if r.random() < .5: lender = [borrow[k >> 1] and not k & 1 for k in range(4)]
    for k in range(4):
        m, wrap = program(r, borrow[k >> 1]); c = fuzz.config(r); c["wrap"] = wrap; c["route"] = r.choice([16, 1 << r.randrange(4), r.randrange(32)])
        e = ptv.Engine([], c, ptv.Shared()); e.r[:] = [fuzz.value(r) for _ in range(4)]; e.isr = fuzz.value(r); cfgs.append((m, *boot_words(e)))
    alive = sum(1 << k for k in range(4) if not lender[k]); yield l.wait(6); a.owner = 0
    for part in (1, 2):
        for k in range(4): both.poke(k, 0, cfgs[k][part]) if not lender[k] else None
        yield from a.set_ctrl(on=alive | r.getrandbits(4), run=alive); yield l.wait(90 if part == 1 else 420); yield from a.set_ctrl(run=0)
    own = lambda: r.getrandbits(32) if r.random() < .3 else r.randrange(4) << 30 | sum(r.choice([k for k in range(4) if not lender[k]]) << 2 * i for i in range(15))
    yield from a.set_owner(own())
    def load(k, wires):
        m = cfgs[k][0]
        if wires: yield from a.load(k, m[:64]); COV["loads over the wires"] += 1
        else: both.poke(k, 0, m[:64])
        if len(m) > 64:
            if wires: yield from a.load(k ^ 1, m[64:])
            else: both.poke(k ^ 1, 0, m[64:])
    for k in range(4):
        if not lender[k]: yield from load(k, r.random() < .06)
    if r.random() < .5: yield from a.set_ctrl(irq_rx=r.getrandbits(4), irq_tx=r.getrandbits(4))
    yield from a.set_ctrl(run=alive); end = l.t + length; st = l.state; calm = r.random() < .6; COV["borrowing"] += sum(borrow)
    while l.t < end:
        x = r.random()
        if not calm and r.random() < .35: x = .92 + r.random() * .065                                  # a rough host: pauses, restarts, resets, reloads
        if x < .72:                                                # move words, as the state in the header allows, up to a burst
            k = r.randrange(4); d = st[k]["rx"] * 4 | (st[k]["tx"] < 2) * 8
            if not d: st = yield from a.peek(); continue
            if d == 12: d = r.choice([4, 8, 12])
            st = yield from l.begin(1 | d, k << 6); rude = not calm and d == 8 and r.random() < .05
            for _ in range(r.choice([1, 2, 5, 12])):
                if not (yield from l.ready()) and not rude: break
                yield from l.bits(r.getrandbits(32), 32); COV["host words"] += 1
            yield from l.end()
        elif x < .78: st = yield from a.status()
        elif x < .80: yield from a.info()
        elif x < .82: yield from a.pcs()
        elif x < .85: yield from a.flags(r.getrandbits(8) & r.getrandbits(8), r.getrandbits(8) & r.getrandbits(8))
        elif x < .89: yield from a.set_owner(own())
        elif x < .92: yield from a.set_ctrl(irq_rx=r.getrandbits(4), irq_tx=r.getrandbits(4))
        elif x < .95 and not calm: p = r.getrandbits(4) & r.getrandbits(4); yield from a.set_ctrl(pause=p, step=r.getrandbits(4)); COV["pause or step"] += 1
        elif x < .98 and not calm:                                 # stop, perhaps reset or reload, start again
            k = r.choice([k for k in range(4) if not lender[k]]); b = 1 << k; yield from a.set_ctrl(run=a.ctrl & 15 & ~b); COV["restarts"] += 1
            if r.random() < .3: yield from a.set_ctrl(on=a.ctrl >> 8 & 15 & ~b); COV["resets"] += 1
            if r.random() < .5: yield from load(k, r.random() < .1)
            yield from a.set_ctrl(on=a.ctrl >> 8 & 15 | b, run=a.ctrl & 15 | b)
        elif not calm and x < .985:                                # memory write to a running engine: ignored and reported
            k = r.choice([k for k in range(4) if not lender[k]]); yield from a.xfer(0x0A, k << 6 | r.randrange(64), [r.getrandbits(32)]); COV["writes to a running engine"] += 1
        else: yield l.wait(r.random() * 200)
        if x >= .72: st = l.state

def episode(seed, lib=None):
    r = random.Random(seed); b = Both(lib); w = World(r); T = r.choice([4.0, 4.0, 4.37, 5.1, 7.3]); l = rp2350.Link(T, 88, r.choice([0, 0, 150]), seed); a = rp2350.Api(l); g = session(r, b, l, a, r.choice([3000, 8000])); wake = l.t; why = "end"
    try:
        while True:
            while wake <= b.t + 1: wake = next(g)
            cs, sck, mosi = l.pads(b.t + 1); ui, uio = w.pads(b.o[1], b.o[2]); o = b.clock(ui | mosi << 5 | sck << 6 | cs << 7, uio); l.miso(b.t, o[0] >> 7)
    except StopIteration: b.memories()
    except Undefined as x: why = str(x)
    COV["episode: " + why] += 1; COV["clocks"] += b.t; COV["halted engines at the end"] += sum(e.halted for e in b.sim.eng); COV["clash bit"] += b.sim.emem; COV["dropped bit"] += b.sim.etx
    return b.t

if __name__ == "__main__":
    seed, secs = int(sys.argv[1]), float(sys.argv[2]); lib = sys.argv[3] if len(sys.argv) > 3 else None; t0 = time.time(); ep = 0
    while time.time() - t0 < secs:
        try: episode(seed * 1000003 + ep, lib)
        except Mismatch as x: print(f"FAIL {seed}.{ep}: {str(x)[:900]}"); sys.exit(1)
        ep += 1
    print(f"seed {seed}: {ep} episodes, {COV['clocks']:,} chip clocks = {4 * COV['clocks']:,} engine clocks, 0 differences\n   " + ", ".join(f"{k} {v:,}" for k, v in sorted(COV.items()) if k != "clocks"))
