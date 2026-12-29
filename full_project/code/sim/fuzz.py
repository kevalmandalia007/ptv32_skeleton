"""Random legal programs, configurations, pins, host traffic and flags; RTL against ISS on every clock.
usage: fuzz.py SEED SECONDS [EPISODE_CLOCKS]      a failing seed is printed as  seed.episode"""
import sys, random, time, collections
from cosim import *
import ptv
from ptv import Chip, OP, SPR_R, SPR_W

COV = collections.Counter()

def instr(r, focus):
    """one random legal word; small numbers are likely, so loops end and timers expire"""
    op = r.choices(range(11), focus)[0]
    small = lambda hi: r.choice([0, 1, 2, 3, r.randrange(hi + 1), r.randrange(min(hi, 40) + 1)]) & hi
    n = lambda: r.choice([1, 1, 1, 2, 4, 8, 8, 16, 0, r.randrange(32)])
    if op in (0, 1):
        cond = r.choice([c for c in range(64) if c != 3 and not (op == 1 and 8 <= c <= 11)] + [0x38, 0x3E, 0x3F, 0x3C, 0x10, 0x11, 0x20, 0x21])
        o = r.randrange(2) << 17 | cond << 11 | r.randrange(128) << 4
        o |= r.randrange(2) << 3 if op == 0 else r.choice([0, 1, 1, 2, 3, 3]) << 2 | r.randrange(2) << 1
    elif op == 2: o = r.choice([0, 0, r.randrange(8)]) << 15 | n() << 10
    elif op == 3: o = r.choice([0, 1, 5, 7, r.randrange(10)]) << 14 | n() << 9
    elif op == 4: pull = r.randrange(2); o = pull << 17 | r.randrange(2) << 16 | r.choice([0, 0, 1]) << 15 | (0 if pull else r.choice([0, 16, r.randrange(32)]) << 10)
    elif op == 5: o = r.randrange(8) << 15 | r.randrange(8) << 12 | r.randrange(3) << 10
    elif op == 6: o = r.randrange(7) << 15 | r.choice([small(63), r.randrange(1 << 15)])
    elif op == 7:
        bi = r.randrange(2); o = r.randrange(4) << 16 | r.randrange(4) << 14 | r.randrange(7) << 11 | bi << 10 | (small(1023) if bi else r.randrange(4))
    elif op == 8: o = r.randrange(3) << 16 | r.randrange(8) << 13
    elif op == 9: o = r.randrange(2) << 17 | r.randrange(4) << 15 | r.randrange(4) << 13 | r.randrange(128) << 6 | r.randrange(3) << 4
    else:
        rd = r.randrange(2); spr = r.choice(sorted(SPR_R)) if rd else r.choice([s for s in SPR_W if s not in (0, 4, 5, 6)] * 3 + [0, 4, 5, 6])
        o = rd << 17 | r.randrange(4) << 15 | spr << 10
    E = r.random() < .3
    return op << 28 | E << 27 | (r.randrange(32) if E else 0) << 22 | r.choice([0, 0, 0, 0, 1, 2, r.randrange(16)]) << 18 | o

def tight(r, mem, cfg):
    """a loop of 1 to 8 words at full speed that lives on the FIFOs and shifters: collisions of refill, push, pop, stall and wrap"""
    n = r.randrange(1, 9); a = r.randrange(128 - n); heavy = [1, 1, 5, 5, 4, 2, 1, 1, 1, .5, .7] if r.random() < .8 else [1] * 11
    for k in range(n):
        w = instr(r, heavy)
        if w >> 28 in (0, 1): w = w & ~(127 << 4) | (a + r.randrange(n)) << 4
        if r.random() < .8: w &= ~(15 << 18)                                    # mostly no delay
        mem[a + k] = w
    mem[0] = a << 4                                                             # jmp a
    cfg["wrap"] = (a, a + n - 1)
    if r.random() < .8: cfg["div"] = 1

def value(r): return r.choice([0, 1, 2, r.randrange(8), r.randrange(64), r.randrange(1 << 16), r.getrandbits(32), 0xFFFFFFFF, 0x80000000, 1 << r.randrange(32)])

def config(r):
    thr = lambda: r.choice([1, 8, 16, 32, r.randrange(1, 33)]); w = r.choice([1, 5, 8, 15, 16, 32]); base = lambda: r.randrange(24)
    c = dict(in_base=base(), out_base=base(), set_base=base(), side_base=base(), out_count=r.choice([1, 2, 8, r.randrange(17)]), set_count=r.choice([1, 2, r.randrange(17)]),
             side_count=r.randrange(6), side_roles=[r.randrange(4) for _ in range(5)], rev_pull=r.random() < .5, rev_push=r.random() < .5, flagxor=r.randrange(8),
             wrap=(r.randrange(128), r.randrange(128)), div=r.choice([1, 1, 1, 1, 1.5, 2, 3, 7.25, 1 + r.randrange(2048) / 256]), od=r.choice([0, r.getrandbits(24)]), paired=True,
             route=r.choice([16, 16, r.randrange(1, 32)]), autopull=r.choice([None, (thr(), r.random() < .5)]), autopush=r.choice([None, (thr(), r.random() < .5)]),
             evA=r.choice([0, r.getrandbits(16), r.getrandbits(16) & ~7 | 1, r.getrandbits(16) & ~7 | 2]), evB=r.choice([0, r.getrandbits(16) & ~7 | 1]))
    if r.random() < .6: c["crc"] = dict(width=w, poly=r.getrandbits(w) | 1, init=r.choice([0, (1 << w) - 1, r.getrandbits(w)]), reflect=r.random() < .5, src=r.choice(["in", "out"]))
    c["init_val"] = {p: r.randrange(2) for p in range(24)}; c["init_dir"] = {p: r.randrange(2) for p in range(24)}
    return c

class Noise:
    """pads: each one toggles at its own rate, some stay still"""
    def __init__(s, r): s.r = r; s.v = [r.randrange(2) for _ in range(24)]; s.p = [r.choice([0, .02, .1, .5, 1]) for _ in range(24)]
    def drive(s, clk, pad):
        for i in range(24):
            if s.p[i] and s.r.random() < s.p[i]: s.v[i] ^= 1
        return {i: v for i, v in enumerate(s.v)}

def episode(seed, clocks):
    clocks = random.Random(seed).choice([clocks, clocks, clocks // 4])
    r = random.Random(seed); chip = Chip(); ne = r.choice([1, 2, 2, 3, 4]); tightly = r.random() < .5; spoil = r.choice([0, .002, .02]); COV["tight"] += tightly
    for k in range(ne):
        focus = [r.choice([0, 1, 1, 3, 6]) + .05 for _ in range(11)]; mem = [instr(r, focus) if r.random() > spoil else r.choice([r.getrandbits(32), instr(r, focus) ^ 1 << r.randrange(28)]) for _ in range(128)]
        cfg = config(r)
        if tightly: tight(r, mem, cfg)
        e = chip.add([], cfg, [p for p in range(24) if p % ne == k]); e.mem[:] = mem; e.cfg["wrap"] = cfg["wrap"]
        e.r[:] = [value(r) for _ in range(4)]; e.isr = value(r)
        for _ in range(r.randrange(3)): e.txf.append(r.getrandbits(32))
    chip.ext.append(Noise(r)); chip.sh.tb = r.choice([0, r.getrandbits(48), (r.getrandbits(16) << 32) - r.randrange(200) & (1 << 48) - 1])
    h = Host(chip); h.q = [[r.getrandbits(32) if r.random() < .7 else value(r) for _ in range(clocks)] for _ in range(ne)]; busy = [r.choice([.02, .3, 1, 1]) for _ in range(ne)]
    n = 0; stops = r.random() < .3; debug = r.random() < .2
    for n in range(clocks):
        for k in range(ne): h.ready[k] = r.random() < busy[k]
        if stops and r.random() < .01:
            e = r.choice(chip.engines); e.run = not e.run; COV["stops"] += 1
        if debug:
            e = r.choice(chip.engines)
            if r.random() < .02: e.pause = not e.pause; COV["pauses"] += 1
            if r.random() < .1: e.step = True
        try: h.step()
        except Undefined: COV["undefined"] += 1; break
        if all(e.halted for e in chip.engines): break
    for e in chip.engines: COV["halted"] += e.halted; COV["ticks"] += e.ticks
    return (n + 1) * ne

if __name__ == "__main__":
    seed, secs = int(sys.argv[1]), float(sys.argv[2]); clocks = int(sys.argv[3]) if len(sys.argv) > 3 else 400; t0 = time.time(); tot = ep = 0
    orig = ptv.Engine.execute
    def ex(s, d):
        res = orig(s, d); k = d["op"]; sub = {0: "cond", 1: "cond", 2: "src", 3: "dst", 4: "pull", 5: "dst", 6: "dst", 7: "aop", 8: "act", 9: "st", 10: "spr"}[k]
        COV[(ptv.OPNAME[k], d[sub], res if res in ("wait", "pend", False) else "done")] += 1; return res
    ptv.Engine.execute = ex
    if "." in sys.argv[1] : pass
    while time.time() - t0 < secs:
        try: tot += episode(seed * 1000003 + ep, clocks)
        except Mismatch as m: print(f"FAIL seed {seed} episode {ep}: {str(m)[:900]}"); sys.exit(1)
        ep += 1
    need = [("JMP", c, "done") for c in range(64) if c != 3] + [("WAIT", c, s) for c in range(64) if c not in (0, 3, 8, 9, 10, 11) for s in ("done", "wait")] + [("IN", s, "done") for s in range(8)] + \
           [("IN", 0, "pend"), ("IN", 0, False)] + [("OUT", s, x) for s in range(10) for x in ("done", False)] + [("PP", s, x) for s in (0, 1) for x in ("done", False)] + [("MOV", s, "done") for s in range(8)] + \
           [("SET", s, "done") for s in range(7)] + [("ALU", s, "done") for s in range(7)] + [("FLAG", s, "done") for s in range(3)] + [("LDST", s, "done") for s in (0, 1)] + \
           [("CFG", s, "done") for s in SPR_R | SPR_W] + [("CFG", 15, False)]
    hole = [x for x in need if not COV[x]]
    print(f"seed {seed}: {ep} episodes, {tot} engine clocks, {COV['ticks']} ticks, {COV['halted']} halts, {COV['stops']} stops / starts, {COV['pauses']} pauses / resumes, {sum(v for k, v in COV.items() if isinstance(k, tuple))} instructions, uncovered: {hole or 'none'}")
