"""Protocol tests on the real top level in lock-step with the whole-chip simulator, behind a simulated RP2350 on four wires.
    lockhost.py [NAME ...]          the tests of sim/regress.py, risk.py, families.py: every chip on the board is RTL + simulator, compared on every clock
Options from the environment: T, J (host/sim/protocols.py), FILTER=1: spike filter on for all uio pads, RISE=n: a pulled-up pad reads 1 only n clocks after its release"""
import ctypes, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", ".."); sys.path[:0] = [HERE, os.path.join(ROOT, "sim"), os.path.join(ROOT, "host", "sim")]
import cosim; Iss_host = cosim.Host                     # the plain simulator host, before protocols.py replaces it
import board, protocols, rp2350, lock
from protocols import Unsupported
from chipsim import Undefined
FILTER, RISE = int(os.environ.get("FILTER", 0)), int(os.environ.get("RISE", 0)); LIB = os.environ.get("LIB"); TOTAL = {"clocks": 0, "undefined": []}

class Chip:
    """same interface as rp2350.Rtl; RTL and simulator run side by side"""
    def __init__(s): s.both = lock.Both(LIB); s.t = 0; s.o = [0, 0, 0, 0]; s.L = s; s.h = None; s.live = True
    def tb_mem(s, h, k, a): return s.both.rtl.L.c_rd(s.both.rtl.h, k, a)
    def tb_time(s, h, t): s.both.rtl.L.c_time(s.both.rtl.h, t); s.both.sim.sh.tb = t.value
    def clock(s, link, ui=0, uio=0):
        s.t += 1; cs, sck, mosi = link.pads(s.t); ui = ui & 31 | mosi << 5 | sck << 6 | cs << 7; TOTAL["clocks"] += s.live
        if s.live:
            try: s.both.clock(ui, uio)
            except Undefined as x: s.live = False; TOTAL["undefined"].append(str(x))     # from here on the RTL runs alone
        else: s.both.rtl.clock(ui, uio)
        o = s.both.rtl.o; s.o = [o[0], o[1], o[2], o[5]]; link.miso(s.t, o[0] >> 7); return s.o
protocols.Rtl = Chip

class Dut(protocols.Host):
    """an RTL chip; engines with a long program get a pair of their own, the others fill the rest"""
    filt = 0
    def start(s):
        c = s.c; n = len(c.engines); big = [k for k, e in enumerate(c.engines) if any(v is not None for v in e.mem[64:]) or e.cfg.get("paired")]
        if not big or n <= 2: return super().start()    # protocols.py places up to two engines
        free = [0, 1, 2, 3]; at = {}
        for k in big:
            f = next((f for f in (0, 2) if f in free and f + 1 in free), None)
            if f is None: raise Unsupported("more memory than the chip has")
            at[k] = f; free.remove(f); free.remove(f + 1)
        for k in range(n):
            if k not in at:
                if not free: raise Unsupported("more engines than the chip has")
                at[k] = free.pop(0)
        s.at = [at[k] for k in range(n)]
        for e, q in zip(c.engines, s.q): q[:0] = [int(w) for w in e.txf]; e.txf.clear(); e.route = s.moved(e.route); e.mem = [s.repush(v) for v in e.mem]
        s.link = protocols.Link(protocols.T, 88, protocols.J, n); s.api = protocols.Api(s.link); s.rtl = Chip(); s.tsk = s.setup(); s.wake = s.link.t; s.shadow = [list(e.mem) for e in c.engines]
        while True:
            s.host(); o = s.rtl.clock(s.link, *s.pads(s.rtl.o))
            if o[3] == s.mask() and s.go: break
        s.rtl.tb_time(None, ctypes.c_uint64(c.sh.tb))
    rx_first = False                                    # True: waiting RX words go before TX words, they are the ones that can get lost; engine 0 is the most urgent
    def serve_all(s):
        """as in protocols.py, with a better order for several protocols at once"""
        if not s.rx_first: yield from super().serve_all(); return
        a, l = s.api, s.link; n = len(s.c.engines); last = 0; st = l.state; tx_on = s.tx_on
        while True:
            order = [(last + i) % n for i in range(1, n + 1)]; pick = next((j for j in range(n) if st[s.at[j]]["rx"]), None); irq = any(q["irq"] or q["halted"] for q in st)
            if pick is None: pick = next((j for j in order if s.q[j] and st[s.at[j]]["tx"] < 2), None)
            if pick is None or irq:
                if irq: st = yield from a.status(); s.irqs(st); continue
                todo = [bool(q) for q in s.q]; want = sum(1 << s.at[k] for k in range(n) if todo[k])
                if want != tx_on: tx_on = want; yield from a.set_ctrl(irq_tx=want); st = l.state; continue
                while not l.look() and [bool(q) for q in s.q] == todo: yield l.wait(4)
                st = yield from a.peek(); continue
            last = pick; P = s.at[pick]; q = st[P]; d = q["rx"] * 4 | (q["tx"] < 2 and bool(s.q[pick])) * 8; st = yield from l.begin(1 | d, P << 6); k = 0; most = 1 if any(q["rx"] for j, q in enumerate(st) if j != P) else 2
            while (d & 8 == 0 or s.q[pick]) and k < most and (yield from l.ready()):       # two words at most, one if somebody else is waiting
                x = yield from l.bits(s.q[pick].pop(0) if d & 8 else 0, 32); protocols.STAT["words"] = protocols.STAT.get("words", 0) + 1; k += 1
                if d & 4: s.rx[pick].append(x)
            st[P]["rx"], st[P]["tx"] = 0, 2; yield from l.end()
    @property
    def api(s): return s._api
    @api.setter
    def api(s, a):
        s._api = a; f = a.set_owner; s.high = [0] * 24; a.set_owner = lambda v: f(v | (s.filt or 3 * FILTER) << 30)
    def pads(s, out):
        c = s.c; before = super().pads(out)
        if not RISE: return before
        for p in range(5, 13):                          # a line that nobody drives rises slowly
            driven = out[2] >> p - 5 & 1 or any(p in d and d[p] is not None for d in [x.drive(c.clk, c.pad) for x in c.ext])
            s.high[p] = 0 if not c.pad[p] else RISE if driven else s.high[p] + 1
            if c.pad[p] and s.high[p] <= RISE and not driven: c.pad[p] = 0
        return before[0], sum(c.pad[p + 5] << p for p in range(8))
class Peer(Iss_host):
    """a chip on the other side of the wires: the plain simulator with a host that is always in time"""
    def __init__(s, chip, cosim=False): super().__init__(chip, False)
    def start(s): pass
    def note(s, o): pass
    def finish(s): pass

def bstep(b):
    if b.clk == 0:
        b.snaps = [list(c.out_reg) for c in b.chips]; b.drv = {}
        for h in b.hosts:
            h.start()
            if isinstance(h, Dut): h.note(h.rtl.o)
    protocols._step(b)
board.Board.step = bstep; cosim.Host = board.Host = Dut
def tests():
    import regress, risk, families
    return {**regress.T, **risk.T, **families.T}
if __name__ == "__main__":
    T = tests(); names = sys.argv[1:] or list(T); ok = 0; t00 = time.time()
    for nm in names:
        nm, _, kd = nm.partition(":"); protocols.EXTRA = 0 if nm == "pdm" else protocols.FULL; protocols.KIND = kd or protocols.STREAM.get(nm, "A"); protocols.STAT.clear(); t0 = time.time(); n0 = TOTAL["clocks"]; TOTAL["undefined"].clear()
        try: T[nm](); r = "PASS"; ok += 1
        except Unsupported as e: r = f"N/A   {e}"
        except cosim.Mismatch as e: r = f"DIFFERENCE {str(e)[:500]}"
        except Exception as e: r = f"FAIL  {type(e).__name__}: {str(e)[:110]}"
        print(f"{nm:14s} {r}  ({protocols.STAT.get('words', 0)} words, {TOTAL['clocks'] - n0:,} clocks equal{', then undefined: ' + TOTAL['undefined'][0] if TOTAL['undefined'] else ''}, {time.time() - t0:.0f} s)", flush=True)
    print(ok, "of", len(names), f"pass; {TOTAL['clocks']:,} chip clocks compared")
