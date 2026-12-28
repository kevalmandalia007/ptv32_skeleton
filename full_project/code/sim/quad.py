"""Four engines and the real engine link in one RTL model, clock by clock against the simulator's whole chip: engine states, flags, link
order, pads. Random programs with a lot of traffic between the engines. usage: quad.py SEED SECONDS"""
import sys, time, random, ctypes, os, subprocess
import cosim, fuzz, ptv
from cosim import HERE, NAMES, DRV, Mismatch, Undefined, U32
lib = os.path.join(HERE, "build4", "libquad.so")
if not os.path.exists(lib):
    subprocess.run("verilator --cc --build -j 2 -O3 --noassert -Wno-fatal -Wno-lint --public-flat-rw --top-module quad_tb -CFLAGS '-fPIC -O1' -LDFLAGS -shared -I../rtl quad_tb.v ../rtl/ptv_*.v quad.cpp "
                   "--exe -o libquad.so --Mdir build4 > build4.log 2>&1", shell=True, check=True, cwd=HERE)
Q = ctypes.CDLL(lib); Q.q_new.restype = ctypes.c_void_p; Q.q_memr.restype = U32

class Port(cosim.Rtl):
    """engine k of the four, with the boot sequence and the comparison of cosim.Rtl"""
    def __init__(s, chip, k, e):
        s.chip, s.k, s.e = chip, k, e; s.st = (U32 * 48)(); s.hist = []; s.clk = 0; s.rev = e.cfg["rev_pull"]; s.on = 0; s.boot()
        for w in e.txf: s.raw(tx=int(w))
        s.shadow = [None] * 128; s.sync_mem()
    def __del__(s): pass
    def raw(s, pads=0, tx=None, pop=0):
        s.chip.step(run=s.on << s.k, we=(tx is not None) << s.k, pop=pop << s.k, tx=[tx or 0] * 4); return s.state()
    def state(s): Q.q_state(s.chip.h, s.k, s.st); return dict(zip(NAMES, s.st))
class Shim:
    """cosim.Rtl talks to a library with one engine; this turns its calls into calls for engine k"""
    def eng_mem(s, h, a, v): Q.q_mem(h.chip.h, h.k, a, v)
    def eng_memr(s, h, a): return Q.q_memr(h.chip.h, h.k, a)
    def eng_run(s, h, on): h.on = on & 1
cosim.L = Shim(); Port.h = property(lambda s: s)

class Four:
    def __init__(s, chip):
        s.h = ctypes.c_void_p(Q.q_new()); s.i = (U32 * 10)(); s.o = (U32 * 5)(); s.c = chip; s.p = [Port(s, k, e) for k, e in enumerate(chip.engines)]
        ids = {id(e): k for k, e in enumerate(chip.engines)}; own = sum(ids[id(e)] << 2 * p for p, e in chip.owner.items()); Q.q_own(s.h, sum(1 << p for p in chip.owner), own & 0xFFFFFFFF, own >> 32)
        s.level = sum(v << p for p, v in enumerate(chip.pad))
        for _ in range(3): s.step(pads=s.level)
    def __del__(s): Q.q_del(s.h)
    def step(s, run=0, we=0, pop=0, tx=(0, 0, 0, 0), pads=0, tb=0): s.i[:] = [run, we, pop, *tx, pads, tb & 0xFFFFFFFF, tb >> 32]; Q.q_step(s.h, s.i, s.o)

class Host(cosim.Host):
    def __init__(s, chip): super().__init__(chip, False); s.four = Four(chip)
    def step(s):
        c, E = s.c, s.c.engines; n0 = [len(e.txf) for e in E]; q0 = [len(q) for q in s.q]; r0 = [len(r) for r in s.rx]; nirq = len(c.sh.irq); nxt = [q[0] if q else 0 for q in s.q]
        for p in s.four.p: p.sync_mem()
        super().step(); push = [len(q) < n for q, n in zip(s.q, q0)]; pop = [len(r) > n for r, n in zip(s.rx, r0)]
        s.four.step(run=sum(int(e.run) << k for k, e in enumerate(E)), we=sum(v << k for k, v in enumerate(push)), pop=sum(v << k for k, v in enumerate(pop)), tx=nxt, pads=sum(v << p for p, v in enumerate(c.pad)), tb=c.sh.tb); o = s.four.o
        for p in s.four.p:
            p.clk += 1; p.state(); e = p.e
            if e.cfg["rev_pull"] != p.rev:
                if e.txf or (c.bus and p.k in c.bus[1]): raise Undefined
                p.rev = e.cfg["rev_pull"]
            if any(e.cfg[k] > 23 for k in ("in_base", "out_base", "set_base", "side_base")): raise Undefined
            p.compare()
            if e.mem != p.shadow:
                for a, v in enumerate(e.mem):
                    if v != p.shadow[a]:
                        if Q.q_memr(s.four.h, p.k, a) != v: p.fail([(f"mem[{a}]", Q.q_memr(s.four.h, p.k, a), v)])
                        p.shadow[a] = v
        want = sorted((i[0], i[1]) for i in c.sh.irq[nirq:] if i[1] != "error"); got = [(k, o[1] >> 3 * k & 7) for k in range(4) if o[0] >> k & 1]
        if got != want: raise Mismatch(f"irq {got} {want}")
        if o[4] != c.sh.flags: raise Mismatch(f"flags {o[4]:#x} {c.sh.flags:#x}")
        for p, x in enumerate(c.out_reg):
            on = bool(x and x[1])
            if (o[3] >> p & 1) != on or on and (o[2] >> p & 1) != x[0]: raise Mismatch(f"pad {p}: rtl {o[2] >> p & 1},{o[3] >> p & 1} iss {x}")

def episode(seed, clocks):
    r = random.Random(seed); chip = ptv.Chip(); traffic = r.random() < .6
    for k in range(4):
        focus = [r.choice([0, 1, 1, 3, 6]) + .05 for _ in range(11)]; focus[4] += r.choice([0, 4]); mem = [fuzz.instr(r, focus) for _ in range(128)]; cfg = fuzz.config(r); cfg["route"] = r.choice([16, 1 << r.randrange(4), r.randrange(1, 32)])
        if traffic:                                         # a loop that forwards, creates and merges words as fast as it can
            n = r.randrange(2, 7); pool = [" pull block", " pull noblock", " mov isr, osr", " in osr, 32", " alu x, x + 1", " in x, 16", " out y, 32", " push noblock", f" jmp !txne, {r.randrange(n)}", " wait txne, timeout -> 0"]
            src = [" push " + r.choice(["block", "block", "noblock"]) + " -> " + ",".join(r.sample(["e0", "e1", "e2", "e3", "host"], r.choice([1, 1, 2, 5]))) if j == 0 or r.random() < .4 else r.choice(pool) for j in range(n)]
            if r.random() < .8: src += [" pull noblock"] * 2; n += 2        # somebody has to empty the queues
            mem[:n] = ptv.assemble("\n".join(src))[0]; cfg["wrap"] = (0, n - 1); cfg["div"] = r.choice([1, 1, 1, 2, 5.5])
        elif r.random() < .5: fuzz.tight(r, mem, cfg)
        e = chip.add([], cfg, [p for p in range(24) if p % 4 == k]); e.mem[:] = mem; e.cfg["wrap"] = cfg["wrap"]; e.r[:] = [fuzz.value(r) for _ in range(4)]; e.isr = fuzz.value(r)
    chip.ext.append(fuzz.Noise(r)); chip.sh.tb = r.getrandbits(48); h = Host(chip); h.q = [[r.getrandbits(32) for _ in range(r.choice([0, 3, 20, 60]) if traffic else clocks)] for _ in range(4)]; busy = [r.choice([.3, 1] if traffic else [0, .02, .3, 1]) for _ in range(4)]; moved = 0; n = 0
    for n in range(clocks):
        for k in range(4): h.ready[k] = r.random() < busy[k]
        try: h.step()
        except Undefined: break
        moved += len(chip.bus[1]) if chip.bus else 0
        if all(e.halted for e in chip.engines): break
    return n + 1, moved

if __name__ == "__main__":
    seed, secs = int(sys.argv[1]), float(sys.argv[2]); t0 = time.time(); ep = tot = moved = 0
    while time.time() - t0 < secs:
        try: a, m = episode(seed * 1000003 + ep, 400)
        except Mismatch as x: print(f"FAIL seed {seed} episode {ep}: {str(x)[:700]}"); sys.exit(1)
        tot += a; moved += m; ep += 1
    print(f"seed {seed}: {ep} episodes, {tot} chip clocks = {4 * tot} engine clocks, {moved} words delivered between engines, 0 differences")
