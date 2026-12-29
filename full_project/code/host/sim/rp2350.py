"""Host side as the RP2350 will do it: it sees and drives only CS, SCK, MOSI, MISO. Times in clocks of 16.667 ns, at any phase to the chip clock.
Every operation is a generator: "yield t" = sleep until time t. Link does the bits, Api the register map."""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "isa"))
from ptv import assemble, setup_words
NS = 1 / 16.667; PAD_IN, PAD_OUT = 5 * NS, 8 * NS
def decode(v): return [dict(rx=v >> 28 + k & 1, tx=v >> 20 + 2 * k & 3, irq=v >> 16 + k & 1, halted=v >> 12 + k & 1, cause=v >> 3 * k & 7) for k in range(4)]
class Link:
    def __init__(s, T=4.0, D=88, jitter=0, seed=0):
        s.T, s.D, s.jit = T, D * NS, jitter; s.r = random.Random(seed); s.t = 4 + s.r.random(); s.lv = [1, 0, 0]; s.ev = [(0, (1, 0, 0))]; s.hist = [(0, 0)]; s.words = 0
    # ---- called by the chip side
    def pads(s, t):                                    # what the first synchroniser flop catches at clock t
        t -= PAD_IN
        while len(s.ev) > 1 and s.ev[1][0] <= t: s.ev.pop(0)
        return s.ev[0][1]
    def miso(s, t, v):
        if v != s.hist[-1][1]: s.hist.append((t + PAD_OUT, v)); del s.hist[:-80]
    # ---- the RP2350
    def look(s): return next(v for x, v in reversed(s.hist) if x <= s.t)
    def set(s, i, v): s.lv[i] = v; s.ev.append((s.t, tuple(s.lv)))
    def wait(s, dt): s.t += dt; return s.t
    def bits(s, v, n):
        got = 0; rise = None
        for i in range(n - 1, -1, -1):
            s.set(1, 0); s.set(2, v >> i & 1); low = s.t + s.T / 2                                       # MISO of the previous bit is looked at when its time has come
            for _ in range(2):
                if rise is not None and (rise + s.D <= low or _):
                    keep = max(low, rise + s.D); s.t = rise + s.D; yield s.t; got = got << 1 | s.look(); rise = None; s.t = keep if _ else low
            if rise is not None: pass
            s.t = max(s.t, low); yield s.t; s.set(1, 1); r0 = s.t; s.t += s.T / 2; yield s.t; rise = r0
        s.t = max(s.t, rise + s.D); yield s.t; got = got << 1 | s.look(); s.set(1, 0); return got
    def begin(s, cmd, addr): s.set(0, 0); yield s.wait(3 - s.T / 2 if s.T < 6 else 0); x = yield from s.bits(cmd << 16 | addr, 24); s.state = decode(x << 8); return s.state
    def end(s): yield s.wait(.5); s.set(0, 1); yield s.wait(3 + s.r.random())
    def ready(s): yield s.wait(60 * NS); return s.look()
    def word(s, v=0):
        """waits for READY, then moves one word in each direction"""
        while not (yield from s.ready()): pass
        if s.jit and s.r.random() < .15: yield s.wait(s.r.random() * s.jit)                                # MicroPython thinks about something else
        s.words += 1; return (yield from s.bits(v, 32))
class Api:
    """the register map (host/register-map.md)"""
    def __init__(s, link): s.l = link; s.ctrl = 0; s.owner = 0
    def xfer(s, cmd, addr, words):
        yield from s.l.begin(cmd, addr); out = []
        for w in words: out.append((yield from s.l.word(w)))
        yield from s.l.end(); return out
    def load(s, engine, words, at=0):
        """program words, read back by the echo"""
        got = yield from s.xfer(0x0A, engine << 6 | at, list(words) + [words[0]]) if engine * 64 + at + len(words) == 256 else s.xfer(0x0A, engine << 6 | at, words)
        bad = [k for k in range(1, len(words)) if got[k] != words[k - 1]]; assert not bad and got[0] & 0xFFFFFF == 0x0A0000 | engine << 6 | at, ("echo", bad)
    def set_ctrl(s, run=None, pause=None, on=None, step=0, irq_rx=None, irq_tx=None):
        for sh, v in ((0, run), (4, pause), (8, on), (16, irq_rx), (20, irq_tx)):
            if v is not None: s.ctrl = s.ctrl & ~(15 << sh) | v << sh
        yield from s.xfer(0x08, 0, [s.ctrl | step << 12])
    def set_owner(s, v): s.owner = v; yield from s.xfer(0x08, 1, [v])
    def flags(s, set=0, clear=0): yield from s.xfer(0x08, 2, [set | clear << 8])
    def status(s): v, = yield from s.xfer(0x04, 0, [0]); return decode(v)
    def peek(s): x = yield from s.l.begin(0, 0); yield from s.l.end(); return x
    def pcs(s): v, = yield from s.xfer(0x04, 1, [0]); return [(v >> 8 * k & 127, v >> 8 * k + 7 & 1) for k in range(4)]
    def info(s): v, = yield from s.xfer(0x04, 2, [0]); return dict(flags=v & 255, dropped=v >> 8 & 1, clash=v >> 9 & 1, id=v >> 16)
    def push(s, engine, words): yield from s.xfer(0x09, engine << 6, words)
    def pop(s, engine, n): return (yield from s.xfer(0x05, engine << 6, [0] * n))
    def exchange(s, engine, words): return (yield from s.xfer(0x0D, engine << 6, words))
    def wait_irq(s, engine, limit=400000):
        """sleep on the interrupt line, then ask who it was"""
        t0 = s.l.t
        while s.l.t < t0 + limit:
            yield s.l.wait(4)
            if s.l.look():
                q = yield from s.status()
                if q[engine]["halted"]: raise RuntimeError("engine halted")
                if q[engine]["irq"]: return q[engine]["cause"]
        raise RuntimeError("no interrupt")
    def run_once(s, engine, words, tx=()):
        """load a set-up program that ends in 'flag irq 0', run it to its end, stop"""
        b = 1 << engine; yield from s.load(engine, words); yield from s.set_ctrl(on=s.ctrl >> 8 & 15 | b, run=s.ctrl & 15 | b)
        if tx: yield from s.push(engine, tx)
        yield from s.wait_irq(engine); yield from s.set_ctrl(run=s.ctrl & 15 & ~b)
    def boot(s, engine, e):
        """bring a reset engine into the configuration of ISS engine e (pads, registers, set-up)"""
        END = "\n flag irq 0\nh: jmp h"; WIN = lambda base, n: base << 5 | n << 20; g = lambda v, idx: sum(v[p] << i for i, p in enumerate(idx))
        yield from s.run_once(engine, assemble(" pull block\n mov x, osr\n cfg WIN, x\n pull block\n out pins, 16\n pull block\n mov x, osr\n cfg PINMODE, x\n pull block\n out pindirs, 8" + END)[0],
                              [WIN(5, 16), g(e.pin_val, range(5, 21)), sum((e.pinmode_od >> p & 1) << i for i, p in enumerate(range(5, 21))), g(e.pin_dir, range(5, 13))])
        yield from s.run_once(engine, assemble(" pull block\n out timer, 32\n" + "".join(f" pull block\n mov {r}, osr\n" for r in ("x", "y", "z", "w", "isr")) + " pull block\n out null, 32" + END)[0], [0, *e.r, e.isr, 0])
        late = ("DIV", "WRAP"); items = sorted(setup_words(e), key=lambda i: late.index(i[0]) if i[0] in late else -1)
        n = len(items); top = dict(items)["WRAP"] & 127; pad = next(k for k in range(5) if top not in range(3 * n + k, 3 * n + 3 + k)); base = 3 * n + 4 + pad
        code = [ln for k, (nm, _) in enumerate(items) for ln in (["nop"] * pad if nm == "WRAP" else []) + ["set x, 0", f"load x, [x + {base + k}]", f"cfg {nm}, x"]]
        words = assemble("\n".join(code + ["set x, 0", f"load x, [x + {base + n}]", "flag irq 0", "h: jmp h"]))[0]; assert len(words) == base
        yield from s.run_once(engine, words + [v for _, v in items] + [e.r[0]])
class Rtl:
    """the chip: pads in, pads out"""
    def __init__(s, lib="build_chip/libchip.so"):
        import ctypes
        s.L = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), lib)); s.L.tb_new.restype = ctypes.c_void_p; s.h = ctypes.c_void_p(s.L.tb_new()); s.o = (ctypes.c_uint32 * 4)(0, 0, 0, 0); s.t = 0
    def __del__(s): s.L.tb_del(s.h)
    def clock(s, link, ui=0, uio=0):
        s.t += 1; cs, sck, mosi = link.pads(s.t); s.L.tb_step(s.h, ui & 31 | mosi << 5 | sck << 6 | cs << 7, uio, s.o); link.miso(s.t, s.o[0] >> 7)
        return s.o
def drive(chip, link, gen, ui=lambda t: 0, uio=lambda t, out, oe: 0xFF, watch=None, limit=10**6):
    """run a host generator to its end, the chip beside it"""
    wake = link.t
    for _ in range(limit):
        while wake <= chip.t + 1:
            try: wake = gen.send(None)
            except StopIteration as x: return x.value
        o = chip.o; v = uio(chip.t, o[1], o[2]); v = (o[1] & o[2]) | (v & ~o[2] & 255); chip.clock(link, ui(chip.t), v)
        if watch: watch(chip.t, chip.o)
    raise RuntimeError("host did not finish")
