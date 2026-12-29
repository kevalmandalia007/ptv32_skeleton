"""Directed corners that random programs reach rarely: longest and shortest times, wrap-arounds, self-modifying code, FIFOs at full rate.
Every clock is compared with the RTL. usage: extremes.py [name ...]"""
import sys
from board import *
from risk import run_all
T = {}
def test(f): T[f.__name__] = f; return f
def one(src, clocks, q=(), regs=(), tb=0, pads=None, **cfg):
    b = Board(); w = assemble(src)[0] if isinstance(src, str) else src; e, rx = b.eng(b.chip(), w, range(24), q, **cfg)
    for i, v in enumerate(regs): e.r[i] = v
    b.chips[0].sh.tb = tb
    if pads: b.net("d", (0, 0)); b.model(pads)
    b.run(clocks); return e, rx

@test
def slowest_divider():
    """65536.996 clocks per tick, then straight to one"""
    e, rx = one(" cfg DIV, x\n nop\n nop\n cfg DIV, y\n push\n mov isr, z\n push\nh: jmp h", 200000, regs=(0xFFFFFF, 0, 77)); assert len(rx) == 2 and rx[1] == 77 and e.ticks > 1000
    for d in (0x800000, 0x7FFFFF, 0x0000FF, 0x000001, 0x010000): one(" cfg DIV, x\nl: alu y, y + 1 [1]\n jmp l", 140000 if d > 0xFFFF else 5000, regs=(d,))
@test
def longest_timer():
    """2^32 - 1 ticks: counts and does not expire early; 0 and 1 are the shortest"""
    e, rx = one(" cfg TIMER, x\nl: jmp !timer, l\n push", 5000, regs=(0xFFFFFFFF,)); assert not rx and e.timer > 0xFFFFE000
    for n in (0, 1, 2, 3): one(f" set timer, {n}\n wait timer\n cfg y, TB_LO\n mov isr, y\n push\n set timer, {n}\n wait !pin1, timeout -> e\n nop\ne: cfg y, TB_LO\n mov isr, y\n push", 400); one(f" set timer, {n}\n wait timer\n in x, 32\n push", 300, div=3.5)
@test
def time_base_wraps():
    for off in range(40): e, rx = one(" cfg x, TB_LO\n cfg y, TB_HI\n mov isr, y\n push\n mov isr, x\n push\nh: jmp h", 30, tb=(5 << 32) + 0xFFFFFFFF - off); assert len(rx) == 2 and rx[0] == (5 if rx[1] > 1 << 31 else 6), (off, rx)
    for off in range(20): e, rx = one(" cfg x, TB_LO\n cfg y, TB_HI\n mov isr, y\n push\nh: jmp h", 30, tb=(1 << 48) - 1 - off); assert rx[0] in (0, 0xFFFF)
@test
def program_wraps():
    """one-word loop at every kind of address; 127 to 0 without a wrap"""
    for a in (0, 63, 64, 127):
        w = [0] * 128; w[0] = assemble(f" jmp {a}")[0][0] if a else assemble(" alu x, x + 1")[0][0]; w[a] = assemble(" alu x, x + 1")[0][0]; e, _ = one(w, 100, paired=True, wrap=(a, a)); assert e.r[0] == (96 if a else 97)
    w = assemble(" alu x, x + 1")[0] * 128; e, _ = one(w, 400, paired=True, wrap=(5, 3)); assert e.r[0] == 397
@test
def self_modifying():
    """STORE into the very next word, and into the word of the loop it runs in"""
    new = assemble(" set y, 99")[0][0]; e, _ = one(" store x, [z + 1]\n set y, 1\nh: jmp h", 40, regs=(new,)); assert e.r[1] == 99
    e, rx = one("l: store.lo x, [z + 2]\n alu x, x + 1\n set y, 0\n mov isr, y\n push\n jmp l", 400, regs=(0,)); assert rx[:20] == list(range(20)), rx[:5]
    e, _ = one(" load x, [x + 3]\n load x, [x + 0]\nh: jmp h\n .word 5\n .word 0\n .word 1234", 40, regs=(0,)); assert e.r[0] == 1234
@test
def fifo_full_rate():
    """one 32-bit word per clock in, through and out"""
    for a, p in (((32, True), (32, True)), ((32, False), (32, False)), ((8, True), (16, True)), ((1, True), (1, False)), ((31, True), (31, True))):
        q = [(i * 0x9E3779B9) & 0xFFFFFFFF for i in range(300)]
        for rev in (0, 1):
            e, rx = one(" out isr, 32\n push", 500, q, autopull=a, rev_pull=rev, rev_push=rev); e, rx = one(" out x, 32\n in x, 32", 900, q, autopull=a, autopush=p, rev_pull=rev, rev_push=rev)
            if a[0] == p[0] == 32 and a[1]: assert rx[:200] == q[:200], (a, p, rev)
            one(" out null, 32", 300, q, autopull=a); one(" in null, 32", 300, autopush=p); one(" out pins, 1", 700, q, autopull=a, out_base=20); one(" in pins, 16", 300, autopush=p, in_base=17); one(" pull\n push", 300, q); one(" pull noblock ifempty\n out null, 7\n in null, 9\n push noblock iffull", 600, q, autopull=a, autopush=p)
@test
def edges_every_clock():
    """an input that toggles on every clock: WAITs, events and pulses of one clock"""
    for per in (1, 2, 3):
        f = lambda c, lv: {"d": (c // per) & 1}
        one(" wait rise0\n alu x, x + 1\n wait fall0\n alu y, y + 1", 500, pads=f); one(" wait evA consume\n alu x, x + 1\n jmp evB, l\nl: cfg STATUS, w", 500, pads=f, regs=(0, 0, 0, 3), evA=rel(0, "rise"), evB=2); one(" jmp rise0, a consume\n jmp fall0, a\na: in pins, 1", 500, pads=f, autopush=(32, False))
        one(" wait rise0, evA -> b\n wait fall0, both -> b\nb: cfg EVA_CFG, x\n cfg WIN, y\n wait evA, timeout -> c consume\nc: nop", 500, pads=f, regs=(1 | 2 << 7, 23), evA=rel(0, "fall"))
@test
def crc_lengths():
    """all field lengths back to back, against the bit-serial CRC"""
    for wd, poly in ((32, 0x04C11DB7), (17, 0x1685B), (16, 0x1021), (8, 0x31), (5, 5), (1, 1)):
        for refl in (0, 1):
            ref = 0; m = (1 << wd) - 1; pr = int(f"{poly:0{wd}b}"[::-1], 2) if refl is not None else 0; q = [(i * 0x6C8E9CF5 + 7) & 0xFFFFFFFF for i in range(1, 40)]; src = ""; bits = []; k = 0
            for n in range(1, 33): src += f" pull\n out null, {n}\n"; bits += [(q[n - 1] >> i) & 1 for i in range(n)]
            src += " cfg x, CRC_VAL\nh: jmp h"; P = pr if not refl else poly; c = 0
            for x in bits: c = (c >> 1) ^ (P if (c ^ x) & 1 else 0)
            e, _ = one(src, 1500, q, crc=dict(width=wd, poly=poly, init=0, reflect=bool(refl), src="out"), paired=True); assert e.r[0] == c, (wd, refl, hex(e.r[0]), hex(c))
@test
def windows_everywhere():
    """every base and count of the OUT, SET and side-set windows"""
    for base in range(24):
        for cnt in (1, 2, 5, 8, 15, 16): one(" mov pins, x\n mov pindirs, y\n out pins, 16 side 21\n set pins, 0x5A5A side 10\n set pindirs, 0x3C3C\n cfg PINMODE, x\n out pindirs, 9\n mov pins, ~x side 31", 30, [0xA5A5A5A5], regs=(0x9669, 0xF00F), out_base=base, out_count=cnt, set_base=(base * 5) % 24, set_count=cnt, side_base=(base * 7) % 24, side_count=5, side_roles=[0, 1, 2, 0, 1], autopull=(32, False))
if __name__ == "__main__": run_all(T)
