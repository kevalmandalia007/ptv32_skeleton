"""Lock-step comparison of the engine RTL with the simulator: same inputs every clock, whole state compared after every clock."""
import ctypes, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "isa"))
import ptv
from ptv import DEPTH, setup_words, assemble

try: L = ctypes.CDLL(os.path.join(HERE, "build", "libengine.so")); L.eng_new.restype = ctypes.c_void_p; L.eng_memr.restype = ctypes.c_uint32
except OSError: L = None                         # no RTL library: simulator only
U32 = ctypes.c_uint32
NAMES = ("pc x y z w osr isr osr_cnt isr_cnt timer timer_zero delay waiting pend halted ev_a ev_b underflow overflow tx_level rx_level rx_data rx_tag "
         "pin_val pin_dir pin_od crc crc_busy div left ld_busy ld_reg tx_head win mode wrap thr eva evb crc_on paused").split()
DRV = [*range(5, 20), 23]                       # pads with a value latch, in the order of pin_val

class Mismatch(Exception): pass
class Undefined(Exception):
    """the program did something the ISA leaves undefined"""

class Rtl:
    """One Verilated engine that follows one ISS engine."""
    def __init__(s, e, boot=True):
        s.e = e; s.h = ctypes.c_void_p(L.eng_new()); s.i = (U32 * 8)(); s.o = (U32 * 4)(); s.st = (U32 * 48)()
        s.hist = []; s.clk = 0; s.rev = e.cfg["rev_pull"]
        if boot: s.boot()
        for w in e.txf: s.raw(tx=int(w))                 # words queued before the start
        s.shadow = [None] * 128; s.sync_mem()
        L.eng_run(s.h, 1)
    def __del__(s): L.eng_del(s.h)
    def raw(s, pads=0, tx=None, pop=0):
        s.i[:] = [pads, 0, 0, 0, tx is not None, tx or 0, 0, pop]; L.eng_step(s.h, s.i, s.o); L.eng_state(s.h, s.st); return dict(zip(NAMES, s.st))
    def exec1(s, text, tx=()):
        """run a short program that ends in 'h: jmp h'; words go through the TX FIFO"""
        words = assemble(text)[0]; tx = list(tx)
        for a, w in enumerate(words): L.eng_mem(s.h, a, w)
        L.eng_run(s.h, 1); q = s.raw()
        for _ in range(4000):
            q = s.raw(tx=tx.pop(0) if tx and q["tx_level"] < 2 else None)
            if not tx and q["pc"] == len(words) - 1 and q["tx_level"] == 0: break
        else: raise Mismatch("boot program did not finish")
        L.eng_run(s.h, 0); s.raw(); s.raw()
    def boot(s):
        e = s.e
        L.eng_run(s.h, 0); s.raw(); s.raw()
        load = lambda items: "\n".join(f" pull block\n mov x, osr\n cfg {n}, x" for n, _ in items) + "\nh: jmp h"
        # pins and open-drain through a window laid over P5.., then P23
        val = sum(e.pin_val[p] << i for i, p in enumerate(range(5, 21))); od = sum(((e.pinmode_od >> p) & 1) << i for i, p in enumerate(range(5, 21)))
        dr = sum(e.pin_dir[p] << i for i, p in enumerate(range(5, 13)))
        WIN = lambda base, n: base << 5 | n << 20
        s.exec1(" pull block\n mov x, osr\n cfg WIN, x\n pull block\n out pins, 16\n pull block\n out pindirs, 8\n pull block\n mov x, osr\n cfg PINMODE, x\n"
                " pull block\n mov x, osr\n cfg WIN, x\n pull block\n out pins, 1\n pull block\n mov x, osr\n cfg PINMODE, x\nh: jmp h",
                [WIN(5, 16), val, dr, od, WIN(23, 1), e.pin_val[23], (e.pinmode_od >> 23) & 1])
        s.exec1(" pull block\n out timer, 32\n pull block\n mov x, osr\n pull block\n mov y, osr\n pull block\n mov z, osr\n pull block\n mov w, osr\n pull block\n mov isr, osr\n"
                " pull block\n out null, 32\nh: jmp h", [0, *e.r, e.isr, 0])
        # set-up registers from a table in memory. DIV slows the engine down, so it comes late; WRAP changes the flow of this very
        # program, so it comes last and the words behind it are padded clear of the new wrap address.
        late = ("DIV", "WRAP"); items = sorted(setup_words(e), key=lambda i: late.index(i[0]) if i[0] in late else -1)
        n = len(items); top = dict(items)["WRAP"] & 127; pad = next(k for k in range(3) if top not in (3 * n + k, 3 * n + 1 + k))
        base = 3 * n + 3 + pad
        code = [ln for k, (nm, _) in enumerate(items) for ln in (["nop"] * pad if nm == "WRAP" else []) + ["set x, 0", f"load x, [x + {base + k}]", f"cfg {nm}, x"]]
        words = assemble("\n".join(code + ["set x, 0", f"load x, [x + {base + n}]", "h: jmp h"]))[0]; assert len(words) == base
        for a, w in enumerate(words + [v for _, v in items] + [e.r[0]]): L.eng_mem(s.h, a, w)
        L.eng_run(s.h, 1)
        for _ in range(200000):
            q = s.raw()
            if q["pc"] == base - 1 and not q["ld_busy"]: break
        for _ in range(3): s.raw()
        L.eng_run(s.h, 0); s.raw(); s.raw()
    def sync_mem(s):
        for a, v in enumerate(s.e.mem):
            if v != s.shadow[a]: L.eng_mem(s.h, a, v if v is not None else 0xFFFFFFFF); s.shadow[a] = v

    def step(s, snap, flags, tb, tx, served, pop):
        """after the ISS engine has done this clock (deliveries included)"""
        s.clk += 1; s.i[:] = [sum(b << k for k, b in enumerate(snap)), flags, tb & 0xFFFFFFFF, tb >> 32, tx is not None, tx or 0, served, pop]
        L.eng_run(s.h, s.e.run | s.e.pause << 1 | s.e.stepped << 2); L.eng_step(s.h, s.i, s.o); L.eng_state(s.h, s.st)
        if s.e.cfg["rev_pull"] != s.rev:              # bit order is applied when a word enters the FIFO: change it only while the FIFO is empty
            if s.e.txf: raise Undefined
            s.rev = s.e.cfg["rev_pull"]
        if any(s.e.cfg[k] > 23 for k in ("in_base", "out_base", "set_base", "side_base")): raise Undefined      # the ring has 24 pins
        s.compare()
        if s.e.mem != s.shadow:                          # STORE: the RTL must have written the same word
            for a, v in enumerate(s.e.mem):
                if v != s.shadow[a]:
                    if L.eng_memr(s.h, a) != v: s.fail([("mem[%d]" % a, L.eng_memr(s.h, a), v)])
                    s.shadow[a] = v
    def expect(s):
        e = s.e; st = e.status; bits = lambda v, idx: sum(v[p] << i for i, p in enumerate(idx))
        return dict(pc=e.pc, x=e.r[0], y=e.r[1], z=e.r[2], w=e.r[3], osr=e.osr, isr=e.isr, osr_cnt=e.osr_cnt, isr_cnt=e.isr_cnt, timer=e.timer, timer_zero=int(e.timer == 0),
            delay=e.delay, waiting=int(e.waiting), pend=int(e.pend), halted=int(e.halted), ev_a=int(e.evlatch[0]), ev_b=int(e.evlatch[1]),
            underflow=int("tx_underflow" in st), overflow=int("rx_overflow" in st), tx_level=len(e.txf), rx_level=len(e.rxf),
            rx_data=int(e.rxf[0]) if e.rxf else None, rx_tag=e.rxf[0].tag if e.rxf else 0, pin_val=bits(e.pin_val, DRV), pin_dir=bits(e.pin_dir, range(5, 13)),
            pin_od=sum(((e.pinmode_od >> p) & 1) << i for i, p in enumerate(DRV)), crc=e.crcv, crc_busy=int(e.crc_busy > 1), div=e.div.D - 256, left=e.div.left & 0x1FFFFFF,
            tx_head=(ptv.rev32(e.txf[0]) if e.cfg["rev_pull"] else int(e.txf[0])) if e.txf else None, crc_on=int(e.crc_on), paused=int(e.paused),
            thr=(e.push_thr & 31) | (e.pull_thr & 31) << 5)
    def compare(s):
        got = dict(zip(NAMES, s.st)); want = s.expect(); skip = set()
        if got["ld_busy"]: skip.add("xyzw"[got["ld_reg"]])          # LOAD data lands one clock after the ISS writes it
        if want["crc_busy"] or got["crc_busy"]: skip.add("crc")
        if want["halted"]: skip.add("left")
        bad = [(k, got[k], v) for k, v in want.items() if v is not None and k not in skip and got[k] != v]
        s.hist.append((s.clk, s.e.pc, s.e.cur and s.e.cur["op"])); s.hist = s.hist[-8:]
        if bad: s.fail(bad)
    def fail(s, bad): raise Mismatch(f"engine {s.e.eid} clock {s.clk}: " + ", ".join(f"{k}: rtl {g:#x} iss {w:#x}" for k, g, w in bad) + f"  history {s.hist}  last {s.e.cur}")

class Host:
    """Host side of a chip: refills TX FIFOs from lists, collects words tagged for the host. Decides on the state before the clock, acts at its end,
    like registered hardware; attaches one RTL engine to every ISS engine when cosim is on."""
    def __init__(s, chip, cosim=True):
        s.c = chip; s.q = [[] for _ in chip.engines]; s.rx = [[] for _ in chip.engines]; s.ready = [True] * len(chip.engines); s.rtl = None; s.cosim = cosim
    def step(s):
        c = s.c
        if s.cosim and s.rtl is None: s.rtl = [Rtl(e) for e in c.engines]
        E = c.engines; flags = c.sh.flags
        if s.rtl:
            for r in s.rtl: r.sync_mem()
        push = [q[0] if q and s.ready[k] and len(e.txf) < DEPTH and not (c.bus and k in c.bus[1]) else None for k, (e, q) in enumerate(zip(E, s.q))]
        pop = [bool(s.ready[k] and e.rxf and e.rxf[0].tag & 16) for k, e in enumerate(E)]
        head = [e.rxf[0] if e.rxf else None for e in E]; bus = c.bus; nirq = len(c.sh.irq)
        # words the bus and the host deliver never meet in one FIFO in the same clock: the host waits
        c.hold = any(x is not None for x in push); c.step(); go = c.bus
        for k, e in enumerate(E):
            if push[k] is not None: e.txf.append(s.q[k].pop(0))
            if pop[k]:
                s.rx[k].append(int(head[k])); left = head[k].tag & ~16 & ~(sum(1 << d for d in go[1]) if go and c.last == k else 0)
                if e.rxf and e.rxf[0].tag & 16 and int(e.rxf[0]) == int(head[k]):
                    if left: e.rxf[0] = ptv.Word(head[k], left)
                    else: e.rxf.pop(0)
        if s.rtl:
            fs = fc = 0
            for k, r in enumerate(s.rtl):
                tx = push[k] if push[k] is not None else bus[0] if bus and k in bus[1] else None
                r.step(E[k].snap if E[k].age and not E[k].halted else c.hist[0], flags, c.sh.tb, tx, sum(1 << d for d in go[1]) if go and c.last == k else 0, int(pop[k]))
                fs |= r.o[0]; fc |= r.o[1]
                want = [i[1] for i in c.sh.irq[nirq:] if i[0] == k and i[1] != "error"]
                if ([r.o[3]] if r.o[2] else []) != want: raise Mismatch(f"irq engine {k}: {r.o[2]},{r.o[3]} iss {want}")
            if ((flags & ~fc) | fs) != c.sh.flags: raise Mismatch(f"flags: rtl {(flags & ~fc) | fs:#x} iss {c.sh.flags:#x}")
