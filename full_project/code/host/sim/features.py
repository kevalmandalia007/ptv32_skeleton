"""Every promised host function once, on the RTL of the whole chip, over the four host wires only. usage: features.py [NAME ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rp2350 import *
asm = lambda t: assemble(t)[0]
BUS_IDLE = lambda t, out, oe: 0xFF
T = {}
def test(f): T[f.__name__] = f; return f
def bench(seed=3, **k):
    chip = Rtl(); link = Link(k.pop("T", 4.0), 88, 0, seed); a = Api(link); return chip, link, a, lambda gen, **q: drive(chip, link, gen, **q)
GO = 1 << 8 | 1

@test
def identify_and_reset_state():
    c, l, a, go = bench()
    def s():
        i = yield from a.info(); assert i == dict(flags=0, dropped=0, clash=0, id=0x3213); st = yield from a.status(); assert all(v == 0 for q in st for v in q.values()); p = yield from a.pcs(); assert p == [(0, 0)] * 4
    go(s()); assert c.o[2] == 0 and c.o[0] & 127 == 0, "pads released"; return "all pads released, ID 0x3213"
@test
def dump_memory_by_neighbour():
    """replaces READ_MEM: a 6-word program in engine 1 reads the whole memory of engine 0 (stopped) and sends it to the host"""
    c, l, a, go = bench(); r = random.Random(4); img = [r.getrandbits(32) for _ in range(64)]
    def s():
        yield from a.load(0, img); yield from a.load(1, asm(" set x, 63\nn: load y, [x + 64]\n mov isr, y\n push block\n jmp x--, n\nh: jmp h")); yield from a.set_ctrl(on=2, run=2)
        got = yield from a.pop(1, 64); i = yield from a.info(); assert got[::-1] == img and not i["clash"]
    t0 = l.t; go(s()); return f"64 words read back in {(l.t - t0) / 60:.0f} us, loading included"
@test
def dump_registers():
    """debugger: pause, note pc, stop, run a small program that sends the registers; they survive the stop"""
    c, l, a, go = bench()
    def s():
        yield from a.load(2, asm(" set x, 1111\n set y, 2222\n set z, 3333\n set w, 4444\nh: nop\n nop\n jmp h")); yield from a.set_ctrl(on=4, run=4); yield from a.set_ctrl(pause=4); p = yield from a.pcs(); assert p[2][1] == 1 and 4 <= p[2][0] <= 6, p
        yield from a.set_ctrl(run=0, pause=0); yield from a.load(2, asm("\n".join(f" mov isr, {r}\n push block" for r in "xyzw") + "\nh: jmp h")); yield from a.set_ctrl(run=4); g = yield from a.pop(2, 4); assert g == [1111, 2222, 3333, 4444], g
    go(s())
@test
def pause_and_step():
    c, l, a, go = bench()
    def s():
        yield from a.load(3, asm("\n".join([" nop"] * 20) + "\nh: jmp h")); yield from a.set_ctrl(on=8, run=8, pause=8); p0 = (yield from a.pcs())[3]; assert p0[1] == 1
        for k in range(1, 9): yield from a.set_ctrl(step=8); p = (yield from a.pcs())[3]; assert p == (p0[0] + k, 1), (k, p0, p)
        yield from a.set_ctrl(pause=0); p = (yield from a.pcs())[3]; assert p == (20, 0), p
    go(s()); return "8 single steps, pc read after each"
@test
def start_on_the_same_clock():
    c, l, a, go = bench(); up = {}
    def w(t, o):
        for k in range(4):
            if o[0] >> k & 1 and k not in up: up[k] = t
    def s():
        for k in range(4): yield from a.load(k, asm(" pull block\n mov x, osr\n cfg WIN, x\n set pins, 1\nh: jmp h"))
        yield from a.set_owner(sum(k << 2 * (8 + k) for k in range(4))); yield from a.set_ctrl(on=15)
        for k in range(4): yield from a.push(k, [(13 + k) << 10 | 1 << 25])
        yield from a.set_ctrl(run=15); yield l.wait(60)
    go(s(), watch=w); assert len(up) == 4 and len(set(up.values())) == 1, up; return "four pads rise on one clock"
@test
def illegal_word_interrupts():
    c, l, a, go = bench()
    def s():
        yield from a.load(1, [0xF0000000]); yield from a.set_ctrl(on=2, run=2); yield l.wait(40); assert l.look() == 1; st = yield from a.status(); assert st[1]["halted"] and not st[0]["halted"]; yield l.wait(20); assert l.look() == 1
        yield from a.set_ctrl(run=0); yield l.wait(20); assert l.look() == 0
    go(s()); return "line stays high until the engine is stopped"
@test
def interrupt_causes():
    c, l, a, go = bench()
    def s():
        for k in range(4): yield from a.load(k, asm(f" flag irq {k + 3}\n pull block\n flag irq {k}\nh: jmp h"))
        yield from a.set_ctrl(on=15, run=15); yield l.wait(40); assert l.look(); p = yield from a.peek(); assert [q["irq"] for q in p] == [1] * 4; st = yield from a.status(); assert [(q["irq"], q["cause"]) for q in st] == [(1, k + 3) for k in range(4)], st
        yield l.wait(20); assert not l.look(); yield from a.push(2, [0]); yield l.wait(20); assert l.look(); st = yield from a.status(); assert [q["irq"] for q in st] == [0, 0, 1, 0] and st[2]["cause"] == 2
        yield from a.set_ctrl(irq_tx=1); yield l.wait(20); assert l.look(); yield from a.set_ctrl(irq_tx=0); yield l.wait(20); assert not l.look()
    go(s()); return "a header alone does not clear them, STATUS does"
@test
def long_program_and_clash():
    """a program over two memories; then the two mistakes the chip reports: starting the lender, writing its memory"""
    c, l, a, go = bench(); src = " set x, 0\n" + " alu x, x + 1\n" * 100 + " mov isr, x\n push block\n jmp 0\n"; w = asm(src.replace("jmp 0", "jmp top").replace(" set x, 0", "top: set x, 0", 1))
    def s():
        yield from a.load(2, w[:64]); yield from a.load(3, w[64:]); yield from a.set_ctrl(on=4, run=4); g = yield from a.pop(2, 5); assert g == [100] * 5, g; i = yield from a.info(); assert not i["clash"]
        yield from a.load(0, [0] * 64); yield from a.load(1, [5]); i = yield from a.info(); assert not i["clash"], "the other pair is free to load"
        yield from a.load(3, [w[64]] * 60); i = yield from a.info(); assert i["clash"]
        yield from a.set_ctrl(run=0); yield from a.info(); yield from a.load(3, w[64:]); yield from a.set_ctrl(on=12, run=12); yield l.wait(300); i = yield from a.info(); assert i["clash"]
        yield from a.set_ctrl(run=0); yield from a.info(); yield from a.set_ctrl(on=1, run=1); yield from a.xfer(0x0A, 0, [1]); i = yield from a.info(); assert i["clash"], "write to a running engine"
    go(s()); return f"{len(w)} words run at full speed over two memories"
@test
def reload_one_while_others_run():
    c, l, a, go = bench(); n = [0]
    def w(t, o): n[0] += (o[0] & 1) != n[-1] and 0; tr.append(o[0] & 1)
    tr = []
    def s():
        yield from a.load(0, asm(" pull block\n mov x, osr\n cfg WIN, x\nl: set pins, 1 [9]\n set pins, 0 [9]\n jmp l")); yield from a.set_ctrl(on=1); yield from a.push(0, [13 << 10 | 1 << 25]); yield from a.set_ctrl(run=1); yield l.wait(50); tr.clear()
        for k in (1, 2, 3): yield from a.load(k, asm(f" set isr, 1\n" if 0 else f" set x, {k * 7}\n mov isr, x\n push block\nh: jmp h")); yield from a.set_ctrl(on=a.ctrl >> 8 & 15 | 1 << k, run=a.ctrl & 15 | 1 << k); g = yield from a.pop(k, 1); assert g == [k * 7]
    go(s(), watch=w); e = [i for i in range(1, len(tr)) if tr[i] and not tr[i - 1]]; d = {y - x for x, y in zip(e, e[1:])}; assert d == {21}, d; return f"{len(e)} periods of engine 0 without a slip meanwhile"
@test
def flags_and_time_base():
    c, l, a, go = bench()
    def s():
        yield from a.flags(set=0x81); assert (yield from a.info())["flags"] == 0x81; yield from a.load(0, asm(" wait flag2 consume\n flag set 5\n cfg x, TB_LO\n mov isr, x\n push block\n cfg x, TB_HI\n mov isr, x\n push block\nh: jmp h")); yield from a.set_ctrl(on=1, run=1); yield l.wait(100)
        assert (yield from a.info())["flags"] == 0x81; yield from a.flags(set=4, clear=1); f = (yield from a.info())["flags"]; assert f == 0xA0, hex(f); lo, hi = yield from a.pop(0, 2); assert hi == 0 and abs(lo - l.t) < 1500, (lo, l.t)
    go(s()); return "host releases a waiting engine; time base read by three instructions"
@test
def dropped_word():
    c, l, a, go = bench()
    def s():
        yield from a.set_ctrl(on=1); yield from l.begin(9, 0)
        for v in (1, 2, 3): yield l.wait(5); yield from l.bits(v, 32)
        yield from l.end(); assert l.look(); i = yield from a.info(); assert i["dropped"]; i = yield from a.info(); assert not i["dropped"]; yield from a.load(0, asm("n: pull block\n mov isr, osr\n push block\n jmp n")); yield from a.set_ctrl(run=1); g = yield from a.pop(0, 2); assert g == [1, 2]
    go(s())
@test
def reset_releases_pads():
    c, l, a, go = bench()
    def s():
        yield from a.load(3, asm(" pull block\n mov x, osr\n cfg WIN, x\n pull block\n out pins, 8\n pull block\n out pindirs, 8\nh: jmp h")); yield from a.set_owner(0xFFFF); yield from a.set_ctrl(on=8, run=8); yield from a.push(3, [5 << 5 | 8 << 20, 0xA5, 0xFF]); yield l.wait(40); assert (c.o[1], c.o[2]) == (0xA5, 0xFF)
        yield from a.set_ctrl(run=0); yield l.wait(20); assert (c.o[1], c.o[2]) == (0xA5, 0xFF), "a stop keeps the pads"; yield from a.set_owner(0xFF00 | 0xC0000000 * 0); yield l.wait(20); assert c.o[2] == 0xF0; yield from a.set_ctrl(on=0); yield l.wait(20); assert c.o[2] == 0
    go(s())
@test
def spike_filter():
    """uio pads: spikes up to 50 ns must vanish, real levels pass 4 clocks later; the other nibble stays unfiltered"""
    c, l, a, go = bench(); st = dict(v=0xFF, on=0); r = random.Random(9)
    def uio(t, out, oe):
        if not st["on"]: return 0xFF
        k = t % 40; return 0xFF & ~(0x11 if k < st["on"] else 0)
    def s():
        for k, p in ((0, 5), (2, 9)): yield from a.load(k, asm(" pull block\n mov x, osr\n cfg WIN, x\n set x, 0\nn: wait fall0\n alu x, x + 1\n mov isr, x\n push noblock\n jmp n")); yield from a.set_ctrl(on=a.ctrl >> 8 & 15 | 1 << k); yield from a.push(k, [p])
        yield from a.set_owner(1 << 30); yield from a.set_ctrl(run=5)
        out = []
        for w in (1, 2, 3, 4, 6): st["on"] = 0; yield l.wait(100); yield from drain(); st["on"] = w; yield l.wait(400); st["on"] = 0; q = yield from a.status(); out.append((q[0]["rx"], q[2]["rx"]))
        assert out == [(0, 1), (0, 1), (0, 1), (1, 1), (1, 1)], out
    def drain():
        for k in (0, 2):
            while (yield from a.peek())[k]["rx"]: yield from a.pop(k, 1)
    go(s(), uio=uio); return "1-3 clock spikes gone, 4 clocks pass"
if __name__ == "__main__":
    bad = 0
    for n in sys.argv[1:] or T:
        try: print(f"{n:32s} PASS  {T[n]() or ''}", flush=True)
        except (AssertionError, RuntimeError) as e:
            import traceback; bad += 1; print(f"{n:32s} FAIL  {e!r} line {traceback.extract_tb(e.__traceback__)[-1].lineno}", flush=True)
    print("failures:", bad); sys.exit(bad)
