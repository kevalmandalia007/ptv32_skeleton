"""RTL of host block + bus + FIFOs against sim/model.py, every output on every clock. usage: lockstep.py SEED SECONDS [LIB]
Half of the traffic is a well-behaved host, the rest breaks rules: no wait for READY, random CS, stuck lines, reserved commands."""
import ctypes, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from model import Model, FIFO, REG, MEM
class Tb:
    def __init__(s, lib=None):
        s.L = ctypes.CDLL(os.path.join(HERE, lib or "build_host/libhost.so")); s.L.tb_new.restype = ctypes.c_void_p; s.h = ctypes.c_void_p(s.L.tb_new()); s.i = (ctypes.c_uint32 * 16)(); s.o = (ctypes.c_uint32 * 17)()
    def __del__(s): s.L.tb_del(s.h)
    def clock(s, i):
        s.i[:] = [i["cs"] | i["sck"] << 1 | i["mosi"] << 2, i["push"], i["eat"], *i["din"], i["dtag"], i["irq"], i["halted"], i["paused"], i["cause"], i["pc"], i["clash"], i["fset"], i["fclr"]]; s.L.tb_step(s.h, s.i, s.o)
        return dict(zip("miso run pause step on mem_we mem_addr owner bus flags txl rxl tags".split(), s.o)), s.o[13:17]
def wave(r, state):
    """endless serial host at clock level: yields (cs, sck, mosi); reads state['miso'] for READY"""
    while True:
        good = r.random() < .6; hi = lambda: 2 if good and r.random() < .7 else r.randrange(1, 5)
        yield from ((1, r.random() < .1 and not good, r.getrandbits(1)) for _ in range(r.randrange(2, 12) if r.random() < .7 else r.randrange(20, 90)))
        for _ in range(r.randrange(1, 4)): yield (0, 0, 0)
        cmd = r.choice((8, 4, 12, 9, 5, 13, 10, 9, 5, 13)) if r.random() < .93 else r.getrandbits(8); ad = r.getrandbits(16) if r.random() < .6 else r.choice((0, 1, 2, 63, 62, 127, 255, 254)); stuck = r.random() < .02 and r.getrandbits(1)
        n = r.choice((1, 2, 3, 5, 12, 70 if r.random() < .1 else 4)); cut = r.random() < .1
        for w in range(-1, n):
            v = (cmd << 16 | ad) if w < 0 else r.getrandbits(32); ln = 24 if w < 0 else 32
            if stuck is not False: v = stuck * 0xFFFFFFFF
            if w >= 0 and good:
                for _ in range(4): yield (0, 0, 0)
                for _ in range(400):
                    if state["miso"]: break
                    yield (0, 0, r.getrandbits(1))
            for b in range(ln - 1, -1, -1):
                if cut and w == n - 1 and r.random() < .05: break
                for _ in range(hi()): yield (0, 0, v >> b & 1)
                for _ in range(hi()): yield (0, 1, v >> b & 1)
        for _ in range(r.randrange(0, 4)): yield (0, r.getrandbits(1) if not good else 0, 0)
class Diff(Exception): pass
def run(seed, clocks, lib=None, cov=None):
    r = random.Random(seed); t = Tb(lib); m = Model(); st = {"miso": 1}; g = wave(r, st); hist = []
    pp, pe, pi = r.choice((.005, .05, .4)), r.choice((.005, .05, .4)), r.choice((0, 0, .001, .05)); halted = 0; calm = pi == 0
    for n in range(clocks):
        cs, sck, mosi = next(g); rb = lambda p: sum((r.random() < p) << k for k in range(4))
        if r.random() < .001 and not calm: halted = rb(.2)
        aim = not calm and m.open and not m.bits and m.cmd & 7 == 4 and m.addr & 3 == 0 and sck                  # an interrupt in the clock of the STATUS read
        i = dict(cs=int(cs), sck=int(sck), mosi=int(mosi), push=rb(pp), eat=rb(pe), din=[r.getrandbits(32) for _ in range(4)], dtag=sum((r.choice((16, 16, 1, 2, 4, 8, 31, 17, 0, r.randrange(32)))) << 5 * k for k in range(4)), irq=rb(.3 if aim else pi), halted=halted,
                 paused=r.getrandbits(4), cause=r.getrandbits(12), pc=r.getrandbits(28), clash=int(r.random() < pi / 9), fset=r.getrandbits(8) & r.getrandbits(8) if r.random() < .02 else 0, fclr=r.getrandbits(8) if r.random() < .02 else 0)
        w = m.clock(i); q, tx = t.clock(i); st["miso"] = q["miso"]; bad = [(k, q[k], w[k]) for k in ("run", "pause", "step", "on", "owner", "flags") if q[k] != w[k]]
        if w["miso"] is not None and q["miso"] != w["miso"]: bad.append(("miso", q["miso"], w["miso"]))
        if w["bus"] is not None and q["bus"] != w["bus"]: bad.append(("bus", q["bus"], w["bus"]))
        mem = q["mem_we"] and (q["mem_we"].bit_length() - 1 << 6 | q["mem_addr"], q["bus"]) or None
        if mem != w["mem"] or bin(q["mem_we"]).count("1") > 1: bad.append(("mem", mem, w["mem"]))
        for k in range(4):
            if (q["txl"] >> 2 * k & 3, q["rxl"] >> 2 * k & 3, q["tags"] >> 5 * k & 31) != (w["txl"][k], w["rxl"][k], w["tags"][k]): bad.append((f"fifo{k}", (q["txl"] >> 2 * k & 3, q["rxl"] >> 2 * k & 3, q["tags"] >> 5 * k & 31), (w["txl"][k], w["rxl"][k], w["tags"][k])))
            if w["heads"][k] is not None and tx[k] != w["heads"][k]: bad.append((f"tx{k}", tx[k], w["heads"][k]))
        if cov is not None:
            for k in ("mem", "step"): cov[k] = cov.get(k, 0) + bool(w[k])
            cov["push"] = cov.get("push", 0) + bool(m.flight and w["bus"]); cov["err"] = cov.get("err", 0) + m.etx
        hist.append((cs, sck, mosi)); hist = hist[-6:]
        if bad: raise Diff(f"seed {seed} clock {n}: (name, rtl, model) {bad} cmd {m.cmd:#x} addr {m.addr:#x} bits {len(m.bits)} {hist}")
if __name__ == "__main__":
    seed, sec = int(sys.argv[1]), float(sys.argv[2]); lib = sys.argv[3] if len(sys.argv) > 3 else None; t0 = time.time(); n = 0; cov = {}
    while time.time() - t0 < sec: run(seed + n, 20000, lib, cov); n += 1
    print(f"{n * 20000:,} clocks, 0 differences; {cov}")
