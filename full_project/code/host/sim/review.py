"""Review of the register map on the RTL: the timing table measured, and the corner cases that the map promises. usage: review.py [timing]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rp2350; from rp2350 import *; from features import bench, asm
ID = 0x3213
def talk(T=4.0, D=88, gap=60, lead=None, hold=.5, high=3.0, seed=1):
    """registers, memory echo and FIFO echo through an engine with the given timing; True if every bit is right"""
    chip = Rtl(); l = Link(T, D, 0, seed); a = Api(l); r = random.Random(seed)
    def ready(): yield l.wait(gap * NS); return l.look()
    def begin(cmd, addr): l.set(0, 0); yield l.wait((3 if lead is None else lead) - T / 2); x = yield from l.bits(cmd << 16 | addr, 24); l.state = decode(x << 8); return l.state
    def end(): yield l.wait(hold); l.set(0, 1); yield l.wait(high + l.r.random())
    l.ready, l.begin, l.end = ready, begin, end
    def s():
        yield l.wait(3); w = asm("n: pull block\n mov isr, osr\n push block\n jmp n"); yield from a.load(0, w); yield from a.set_ctrl(on=1, run=1); q = [r.getrandbits(32) for _ in range(6)]
        yield from a.push(0, q[:1]); g = yield from a.exchange(0, q[1:]); g += yield from a.pop(0, 1); i = yield from a.info(); return g == q and i == dict(flags=0, dropped=0, clash=0, id=ID)
    try: return drive(chip, l, s(), limit=30000)
    except (AssertionError, RuntimeError): return False
def slow(gap=60, seed=1, T=4.0):
    """an engine slower than the link, so READY really falls and rises: 20 words out, 20 back"""
    chip = Rtl(); l = Link(T, 88, 0, seed); a = Api(l); r = random.Random(seed)
    def ready(): yield l.wait(gap * NS); return l.look()
    l.ready = ready
    def s():
        yield from a.load(0, asm(f"n: pull block\n mov isr, osr\n set timer, {r.randrange(150, 400)}\n wait timer\n push block\n jmp n")); yield from a.set_ctrl(on=1, run=1); q = [r.getrandbits(32) for _ in range(20)]
        yield from a.push(0, q[:4]); g = yield from a.exchange(0, q[4:]); g += yield from a.pop(0, 4); return g == q and not (yield from a.info())["dropped"]
    try: return drive(chip, l, s(), limit=60000)
    except (AssertionError, RuntimeError): return False
def line(gap, seed):
    """interrupt line looked at "gap" ns after CS rises, right after a write that turns it on or off"""
    chip = Rtl(); l = Link(4.0, 88, 0, seed); a = Api(l)
    def s():
        for k in range(12):
            yield from l.begin(8, 0); yield from l.ready(); yield from l.bits((k & 1) << 20, 32); yield l.wait(.1); l.set(0, 1); yield l.wait(gap * NS)
            if l.look() != k & 1: return False
            yield l.wait(4)
        return True
    return drive(chip, l, s())
def ok(n=16, **k): return all(talk(seed=x, **k) for x in range(n))
def edge(name, vals, key, **k): print(f"{name:52s}", " ".join(f"{v}:{'ok' if ok(**{key: v}, **k) else 'FAIL'}" for v in vals), flush=True)
def timing():
    for T in (4.0, 6.0): edge(f"MISO sample point, ns after the edge, {60 / T:.0f} MHz", (56, 60, 62, 64, 70, 88, 100, 108, 110, 112, 116), "D", T=T)
    
    print("READY looked at, ns after SCK falls, slow engine    ", " ".join(f"{g}:{'ok' if all(slow(g, x) for x in range(16)) else 'FAIL'}" for g in (10, 20, 30, 40, 45, 50, 55, 60, 80)), flush=True)
    print("interrupt line, ns after CS rises                   ", " ".join(f"{g}:{'ok' if all(line(g, x) for x in range(16)) else 'FAIL'}" for g in (10, 20, 30, 40, 45, 50, 55, 60, 80)), flush=True)
    edge("CS low before the first edge, clocks", (2, 2.5, 3, 4), "lead", ) ; edge("CS high for, clocks", (1, 1.5, 2, 2.5, 3), "high")
def corner():
    c, l, a, go = bench(seed=5); r = random.Random(1)
    def s():
        # engine held in reset: words for it vanish, READY says yes
        yield from a.push(0, [7, 8, 9]); st = yield from a.status(); i = yield from a.info(); assert st[0]["tx"] == 0 and not i["dropped"]
        # all 256 words in one burst, counting on over the engines and back to word 0; loading works with ON = 0
        img = [r.getrandbits(32) for _ in range(256)]; yield from l.begin(0x0A, 0)
        for w in img: yield from l.bits(w, 32)                                                              # no look at READY: memory is always ready
        yield from l.bits(img[0], 32); yield from l.end(); yield l.wait(8)
        assert all(c.L.tb_mem(c.h, k, x) & 0xFFFFFFFF == img[64 * k + x] for k in range(4) for x in range(64))
        # pause first, then run: stops before the first instruction; both in one write: the first instruction still runs
        for k in (0, 1): yield from a.load(k, asm("\n".join([" nop"] * 9) + "\nh: jmp h"))
        yield from a.set_ctrl(on=3, pause=1); yield from a.set_ctrl(run=3, pause=3); p = yield from a.pcs(); assert p[:2] == [(0, 1), (1, 1)], p
        yield from a.set_ctrl(run=0, pause=0)
        # a read without a word: undefined data, nothing removed, nothing flagged
        yield from a.load(0, asm(" set x, 5\n mov isr, x\n pull block\n push block\nh: jmp h")); yield from a.set_ctrl(run=1); yield from l.begin(5, 0); assert not (yield from l.ready()); yield from l.bits(0, 32); yield from l.end()
        yield from a.push(0, [0]); assert (yield from a.pop(0, 1)) == [5]; assert not (yield from a.info())["dropped"]
        # a STATUS word cut off behind its first edge has already cleared the interrupt bits
        yield from a.set_ctrl(run=0); yield from a.load(0, asm(" flag irq 6\nh: jmp h")); yield from a.set_ctrl(run=1); yield l.wait(20); assert l.look(); yield from l.begin(4, 0); yield from l.ready(); yield from l.bits(0, 1); yield from l.end(); yield l.wait(8); st = yield from a.peek(); assert st[0]["irq"] == 0
        # clocks while CS is high, and CS falling while SCK is high, do nothing
        for _ in range(9): l.set(1, 1); yield l.wait(2); l.set(1, 0); yield l.wait(2)
        l.set(1, 1); yield l.wait(4); l.set(0, 0); yield l.wait(4); l.set(1, 0); yield l.wait(4); l.set(0, 1); yield l.wait(5); assert (yield from a.info())["id"] == ID
        # registers in one burst: 0, 1, 2, 3, 0
        x = yield from a.xfer(4, 0, [0] * 5); assert x[2] >> 16 == ID and x[3] == 0 and x[0] == x[4], [hex(v) for v in x]
        # stopping a borrower and starting its lender in ONE write reports a clash; in two writes it does not
        far = asm(" jmp f\n" + " nop\n" * 63 + "f: jmp f"); res = []
        for two in (0, 1):
            yield from a.set_ctrl(run=0); yield from a.load(2, far[:64]); yield from a.load(3, far[64:]); yield from a.set_ctrl(on=12, run=4); yield l.wait(30); yield from a.info()
            if two: yield from a.set_ctrl(run=0)
            yield from a.set_ctrl(run=8); yield l.wait(10); res.append((yield from a.info())["clash"])
        assert res == [1, 0], res
        # TX condition of an engine that is off; a halted engine still owns its memory; 0x0D without a first word waits, READY stays 0
        yield from a.set_ctrl(run=0, on=0, irq_tx=2); yield l.wait(8); assert l.look() == 1; yield from a.set_ctrl(irq_tx=0); yield l.wait(8); assert l.look() == 0
        yield from a.load(1, [0xF0000000, 5]); yield from a.set_ctrl(on=2, run=2); yield l.wait(20); yield from a.info(); yield from a.xfer(0x0A, 65, [6]); yield l.wait(8); assert (yield from a.info())["clash"] and c.L.tb_mem(c.h, 1, 1) == 5
        yield from a.set_ctrl(run=0); yield from a.xfer(0x0A, 65, [6]); yield l.wait(8); assert c.L.tb_mem(c.h, 1, 1) == 6 and not (yield from a.info())["clash"]
        yield from a.load(0, asm("n: pull block\n mov isr, osr\n push block\n jmp n")); yield from a.set_ctrl(on=1, run=1); yield from l.begin(13, 0)
        for _ in range(50): assert not (yield from l.ready())
        yield from l.end(); yield from a.push(0, [3]); assert (yield from a.exchange(0, [4])) == [3] and (yield from a.pop(0, 1)) == [4]
        # after reset every pad belongs to engine 0
        assert c.o[2] == 0
    go(s()); print("corner cases: all as the map says")
if __name__ == "__main__": corner(); timing() if "timing" in sys.argv else None
