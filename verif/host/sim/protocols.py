"""The protocol tests of the engine, with every chip replaced by the RTL of the whole chip and every host by a simulated RP2350 on four wires.
usage: protocols.py [NAME[:KIND] ...]   KIND: how the host serves the FIFOs. A = asks STATUS and stays in a burst while READY (default);
W / R / X = one endless write, read or full-duplex transaction on engine 0. T=clocks per SCK period, J=longest pause of the host in clocks."""
import ctypes, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "sim"))
import cosim, board, ptv, rp2350
from rp2350 import Link, Api, Rtl
KIND = "A"; T = float(os.environ.get("T", 4)); J = float(os.environ.get("J", 0)); EXTRA = FULL = int(os.environ.get("EXTRA", 60000)); STAT = {}
class Unsupported(Exception): pass
class Host:
    """stands in for cosim.Host: same lists q (to the TX FIFOs) and rx, but the words travel over the pads of an RTL chip"""
    def __init__(s, chip, cosim=True): s.c = chip; s.q = [[] for _ in chip.engines]; s.rx = [[] for _ in chip.engines]; s.ready = []; s.rtl = None
    def pads(s, out):
        c = s.c; drv = [[] for _ in range(24)]
        for p in range(5, 13):
            if out[2] >> p - 5 & 1: drv[p].append(out[1] >> p - 5 & 1)
        for p in range(13, 20): drv[p].append(out[0] >> p - 13 & 1)
        for x in c.ext:
            for p, v in x.drive(c.clk, c.pad).items():
                if v is not None: drv[p].append(v)
        for p, d in enumerate(drv): c.pad[p] = 0 if 0 in d else 1 if 1 in d else int(p in c.pullup)
        return sum(c.pad[p] << p for p in range(5)), sum(c.pad[p + 5] << p for p in range(8))
    def note(s, o):                                    # what the board sees of this chip after the clock
        for p in range(5, 20):
            if p in s.c.owner: s.c.out_reg[p] = (o[1] >> p - 5 & 1, o[2] >> p - 5 & 1) if p <= 12 else (o[0] >> p - 13 & 1, 1)
    def start(s):
        """load, boot and start; ends in the clock in which the run bits rise"""
        for e, q in zip(s.c.engines, s.q): q[:0] = [int(w) for w in e.txf]; e.txf.clear()
        c = s.c; s.link = Link(T, 88, J, len(c.engines)); s.api = Api(s.link); s.rtl = Rtl(); s.tsk = s.setup(); s.wake = s.link.t
        big = [len(e.mem) > 64 and any(v is not None for v in e.mem[64:]) or getattr(e, "paired", False) or e.cfg.get("paired", False) for e in c.engines]; n = len(big)
        s.at = list(range(n))                          # engine of the test -> engine of the chip: a borrower needs its pair neighbour stopped
        if any(b and k ^ 1 < n for k, b in enumerate(big)):
            if n > 2: raise Unsupported("more memory than the chip has")
            s.at = [0, 2]
        for e in c.engines:
            if s.at != list(range(n)): e.route = s.moved(e.route); e.mem = [s.repush(v) for v in e.mem]
        s.shadow = [list(e.mem) for e in c.engines]; s.rtl_tb = c.sh.tb
        if set(c.owner) & {23, 20, 21, 22}: raise Unsupported("uses the host pins")
        while True:
            s.host(); o = s.rtl.clock(s.link, *s.pads(s.rtl.o))
            if o[3] == s.mask() and s.go: break
        s.rtl.L.tb_time(s.rtl.h, ctypes.c_uint64(s.rtl_tb))      # tests preset the time base
    go = False
    def mask(s): return sum(1 << p for p in s.at)
    def moved(s, mask): return mask & 16 | sum(1 << s.at[k] for k in range(len(s.at)) if mask >> k & 1)
    def repush(s, v): return v if v is None or v >> 28 != 4 or v >> 17 & 1 else v & ~(31 << 10) | s.moved(v >> 10 & 31) << 10
    def host(s):
        while s.wake <= s.rtl.t + 1: s.wake = next(s.tsk)
    def setup(s):
        a, c = s.api, s.c; own = 0
        for p, e in c.owner.items(): own |= s.at[e.eid] << 2 * (p - 5)
        yield from a.set_owner(own)
        for k, e in enumerate(c.engines):
            P = s.at[k]; yield from a.boot(P, e); top = max(i for i, v in enumerate(e.mem) if v is not None) + 1; m = [0 if v is None else v for v in e.mem[:top]]
            yield from a.load(P, m[:64])
            if top > 64: yield from a.load(P ^ 1, m[64:])
        for k in range(len(c.engines)):
            n = [s.q[k].pop(0) for _ in range(min(2, len(s.q[k])))]
            if n: yield from a.push(s.at[k], n)
        s.go = True; s.tx_on = sum(1 << P for P, q in zip(s.at, s.q) if q); yield from a.set_ctrl(run=s.mask(), irq_rx=s.mask(), irq_tx=s.tx_on)
        yield from (s.serve_all() if KIND == "A" else s.stream())
    def irqs(s, st):
        for k, q in enumerate(st):
            if q["irq"]: s.c.sh.irq.append((s.at.index(k), q["cause"]))
            if q["halted"]: s.c.engines[s.at.index(k)].halted = True
    def serve_all(s):
        """sleeps on the interrupt line; every header brings the state that decides about the next transaction"""
        a, l = s.api, s.link; n = len(s.c.engines); last = 0; st = l.state; tx_on = s.tx_on
        while True:
            for e, old in zip(s.c.engines, s.shadow):  # a test changed program memory: write it over the link
                new = [i for i, (x, y) in enumerate(zip(e.mem, old)) if x != y]
                if new: P = s.at[e.eid] ^ (new[0] >> 6); yield from a.load(P, e.mem[new[0]:new[-1] + 1], new[0] & 63); old[:] = e.mem
            pick = None
            for i in range(1, n + 1):
                j = (last + i) % n; q = st[s.at[j]]; d = q["rx"] * 4 | (q["tx"] < 2 and bool(s.q[j])) * 8
                if d: pick = j; break
            if pick is None or any(q["irq"] for q in st):
                todo = [bool(q) for q in s.q]; want = sum(1 << s.at[k] for k in range(n) if todo[k])
                if want != tx_on and pick is None: tx_on = want; yield from a.set_ctrl(irq_tx=want)       # wake me when one of these has room
                while pick is None and not l.look() and [bool(q) for q in s.q] == todo: yield l.wait(4)
                st = yield from a.peek()                                          # a header alone shows the state
                if any(q["irq"] or q["halted"] for q in st): st = yield from a.status(); s.irqs(st)
                continue
            last = pick; P = s.at[pick]; st = yield from l.begin(1 | d, P << 6); linger = 200 if n == 1 and (d == 8 or not s.q[0]) else 0     # one stream only: stay
            while d & 8 == 0 or s.q[pick]:
                t0 = l.t
                while not (yield from l.ready()) and l.t < t0 + linger: pass
                if not l.look(): break
                x = yield from l.bits(s.q[pick].pop(0) if d & 8 else 0, 32); STAT["words"] = STAT.get("words", 0) + 1
                if d & 4: s.rx[pick].append(x)
            st[P]["rx"], st[P]["tx"] = 0, 2
            yield from l.end()
    def stream(s):
        l = s.link
        while True:
            d = 8 if KIND == "W" else 4 if KIND == "R" else 12 if s.q[0] else 4
            if KIND == "W" and not s.q[0]: yield l.wait(50); continue
            yield from l.begin(1 | d, 0)
            while d & 8 == 0 or s.q[0]:
                while not (yield from l.ready()): pass
                x = yield from l.bits(s.q[0].pop(0) if d & 8 else 0, 32); STAT["words"] = STAT.get("words", 0) + 1
                if d & 4: s.rx[0].append(x)
            yield from l.end()
    def finish(s):                                     # tests look into the simulator's memory: give it the chip's
        for e in s.c.engines:
            for a in range(128 if len(s.at) < 3 else 64):
                v = s.rtl.L.tb_mem(s.rtl.h, s.at[e.eid] ^ (a >> 6), a & 63)
                if a < len(e.mem) and (e.mem[a] is not None or a >= 64): e.mem[a] = v
        s.shadow = [list(e.mem) for e in s.c.engines]
    def step(s):
        c = s.c; c.clk += 1
        s.host(); o = s.rtl.clock(s.link, *s.pads(s.rtl.o)); s.note(o)
        for x in c.ext:
            if hasattr(x, "observe"): x.observe(c.clk, c.pad)
cosim.Host = board.Host = Host
_step = board.Board.step
def bstep(b):
    if b.clk == 0:
        b.snaps = [list(c.out_reg) for c in b.chips]; b.drv = {}
        for h in b.hosts: h.start(); h.note(h.rtl.o)
    _step(b)
board.Board.step = bstep
def run(b, n, until=None):
    for _ in range(int(n)):
        b.step()
        if until and until(): break
    idle = 0                                           # let the link deliver the last words
    for _ in range(EXTRA):
        x = [len(q) + len(r) * 1000 for h in b.hosts for q, r in zip(h.q, h.rx)]; b.step(); idle = 0 if x != [len(q) + len(r) * 1000 for h in b.hosts for q, r in zip(h.q, h.rx)] else idle + 1
        if idle > 1500: break
    for h in b.hosts: h.finish()
    for h in b.hosts: assert not any(e.halted for e in h.c.engines), 'halted'
board.Board.run = run
STREAM = {"tdm": "X", "uart": "X", "spi": "X", "vga": "W"}
if __name__ == "__main__":
    import regress, risk, families
    tests = {**regress.T, **risk.T, **families.T}; names = sys.argv[1:] or list(tests); ok = 0
    for nm in names:
        nm, _, kd = nm.partition(":"); EXTRA = 0 if nm == "pdm" else FULL; KIND = kd or STREAM.get(nm, "A"); STAT.clear(); t0 = time.time()
        try: tests[nm](); r = "PASS"; ok += 1
        except Unsupported as e: r = f"N/A   {e}"
        except Exception as e: r = f"FAIL  {type(e).__name__}: {str(e)[:150]}"
        print(f"{nm:14s} {KIND} {r}  ({STAT.get('words', 0)} words, {time.time() - t0:.0f} s)", flush=True)
    print(ok, "of", len(names))
