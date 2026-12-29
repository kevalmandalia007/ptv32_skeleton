"""The tightest catalogue protocols at their catalogue rates, against independent signal models (engine-rtl-plan.md, risk list).
usage: risk.py [iss] [name ...]"""
import sys, random, time
from board import *
from regress import crc_bits, host_bits
T = {}
def test(f): T[f.__name__] = f; return f
bitsof = lambda v, n: [(v >> i) & 1 for i in range(n)]
msb = lambda v, n: [(v >> (n - 1 - i)) & 1 for i in range(n)]
val = lambda bs: int("".join(map(str, bs)), 2)

class Wave:
    """list of (time in clocks, {net: level}); a clock error and edge jitter can be added"""
    def __init__(s, ev, ppm=0, jit=0, seed=1): r = random.Random(seed); s.ev = [(t * (1 + ppm * 1e-6) + r.uniform(-jit, jit), v) for t, v in ev]; s.v = {}; s.k = 0
    def __call__(s, clk, lv):
        while s.k < len(s.ev) and s.ev[s.k][0] <= clk: s.v = {**s.v, **s.ev[s.k][1]}; s.k += 1
        return s.v
def levels(seq, t0, T_, net):
    ev, p = [], None
    for i, x in enumerate(seq):
        if x != p: ev.append((t0 + i * T_, {net: x})); p = x
    return ev

@test
def spdif_rx():
    r = random.Random(3); hc = []; lv = 0; want = []; pat = {0: "11101000", 1: "11100100", 2: "11100010"}
    for k in range(9):
        ty = 0 if k == 0 else (1 if k & 1 else 2); d = r.choice([0, (1 << 27) - 1, r.getrandbits(27), r.getrandbits(27)]); b = bitsof(d, 27); b.append(sum(b) & 1); want.append(ty << 28 | val(b))
        hc += [int(c) ^ lv for c in pat[ty]]; lv = hc[-1]
        for x in b: hc += [lv ^ 1, lv ^ 1 ^ x]; lv = hc[-1]
    hc = [i & 1 for i in range(20)] + ([x for x in hc] if hc[0] == 0 else [1 - x for x in hc])        # a running stream before the first preamble
    for ppm, jit in ((0, 0), (1000, 1.2), (-1000, 1.2)):
        b = Board(); w, _ = load("spdif_rx"); _, rx = b.eng(b.chip(), w, in_base=0, evA=1 | 2 << 7, autopush=(30, False)); b.net("d", (0, 0), pull=0); b.model(Wave([(0, {"d": 0})] + levels(hc, 1, 14.648, "d") + [(1 + len(hc) * 14.648, {"d": 1 - hc[-1]})], ppm, jit))
        b.run(len(hc) * 14.65 + 400); assert rx == want, (ppm, len(rx), [hex(x) for x in rx[:4]], [hex(x) for x in want[:4]])

@test
def canfd_rx():
    r = random.Random(5); P = 0x3685B
    for ppm, seed in ((0, 1), (4000, 2), (-4000, 3)):
        r = random.Random(seed); d = [0] + [r.choice([0, 0, 1, 1, r.randrange(2)]) for _ in range(20)] + [0] * 7 + [1] * 12 + [r.randrange(2) for _ in range(60)]; wire = []; run = 0; last = None; n = 0
        for x in d:
            wire.append(x); run = run + 1 if x == last else 1; last = x
            if run == 5 and n < len(d) - 1: wire.append(1 - x); last = 1 - x; run = 1
            n += 1
        BT, TS = 30, 21; b = Board(); w, _ = load("canfd_rx", BT=BT, TS=TS); _, rx = b.eng(b.chip(), w, q=[len(d) - 1], in_base=0, autopush=(32, False), evA=rel(0, "fall"), crc=dict(width=17, poly=P & 0x1FFFF, init=1 << 16, src="in"))
        b.net("d", (0, 0)); b.model(Wave(levels(wire + [1], 300.4, BT, "d"), ppm)); b.run(300 + (len(wire) + 4) * BT); k = len(wire); c = val(crc_bits(wire, P & 0x1FFFF, 17, 1 << 16) >> i & 1 for i in range(17))
        want = [val(wire[i:i + 32]) for i in range(0, k, 32)] + [c]; assert rx == want, (ppm, [hex(x) for x in rx], [hex(x) for x in want], b.chips[0].sh.irq)

@test
def rmii_rx():
    r = random.Random(7); fr = [0x55] * 7 + [0xD5] + [r.randrange(256) for _ in range(300)]; di = [(x >> 2 * i) & 3 for x in fr for i in range(4)]
    for ppm in (0, 200, -200):
        ev = [(0, {"d0": 0, "d1": 0, "dv": 0}), (100, {"dv": 1})] + [(150 + 12 * i, {"d0": x & 1, "d1": x >> 1}) for i, x in enumerate(di)] + [(150 + 12 * len(di), {"dv": 0, "d0": 0, "d1": 0})]
        b = Board(); w, _ = load("rmii_rx"); _, rx = b.eng(b.chip(), w, in_base=0, evA=1 | 2 << 7, autopush=(32, False)); [b.net(n, (0, p), pull=0) for n, p in (("d0", 0), ("d1", 1), ("dv", 2))]; b.model(Wave(ev, ppm)); b.run(300 + 12.01 * len(di))
        got = [w >> (30 - 2 * i) & 3 for w in rx for i in range(16)][:len(di) - 32]; assert got == di[32:], (ppm, sum(a != c for a, c in zip(got, di[32:])))

@test
def sd4():
    r = random.Random(9); nib = [r.randrange(16) for _ in range(64)]; b = Board(); w, _ = load("sd4_rd", N=4); _, rx = b.eng(b.chip(), w, [13], [63], in_base=0, side_base=13, side_count=1, autopull=(32, True), autopush=(32, True))
    [b.net(f"d{i}", (0, i)) for i in range(4)]; b.net("ck", (0, 13)); s = dict(p=0, k=-6, pend=[])
    def card(c, lv):
        if s["p"] and not lv["ck"]: s["k"] += 1; s["pend"].append((c + 1, 0 if s["k"] == 0 else nib[s["k"] - 1] if 1 <= s["k"] <= 64 else 15))      # new data 1-2 clocks after the falling edge
        s["p"] = lv["ck"]
        while s["pend"] and s["pend"][0][0] <= c: s["v"] = s["pend"].pop(0)[1]
        return {f"d{i}": s.get("v", 15) >> i & 1 for i in range(4)}
    b.model(card); b.run(500); assert rx == [int("".join("%x" % x for x in nib[i:i + 8]), 16) for i in range(0, 64, 8)], [hex(x) for x in rx]

@test
def i2c_hs():
    """3.4 MHz (18 clocks per bit): existing controller and target programs"""
    b = Board(); A, B = b.chip(), b.chip(); w, l = load("i2c_ctrl", QL=4, QH=2, T=4000); W = lambda c, d=0: l[c] | rev8(d) << 7
    _, ra = b.eng(A, w, [5, 6], [W("start"), W("write", 0xA0), W("write", 0x5A), W("start"), W("write", 0xA1), W("read"), l["read"] | 1 << 7, W("stop")], in_base=5, out_base=5, set_base=5, side_base=6, side_count=1, od=0x60, init_val={5: 1, 6: 1})
    w, _ = load("i2c_tgt_hs", ADDR=0x50); _, rb = b.eng(B, w, [5], [0xC5 << 24, 0x3E << 24], in_base=5, out_base=5, set_base=5, rev_pull=True, od=0x20, init_val={5: 1}, evA=("rel", 0, "fall", 1, 1), evB=rel(1, "fall"))
    b.net("sda", (A, 5), (B, 5)); b.net("scl", (A, 6), (B, 6)); t = []; p = [1]
    def mon(c, lv):
        if lv["scl"] != p[0]: p[0] = lv["scl"]; t.append((c, lv["scl"]))
    b.model(mon); b.run(1900); rise = [c for c, v in t if v]; per = sorted(y - x for x, y in zip(rise, rise[1:])); lo = min(y - x for (x, v), (y, _) in zip(t, t[1:]) if not v); hi = min(y - x for (x, v), (y, _) in zip(t, t[1:]) if v)
    assert ra == [0, 0, 0, 0xC5, 0x3E] and rb == [0x5A], (ra, rb); assert per[0] <= 18 and lo >= 9.6 and hi >= 3.6, (per[:3], lo, hi); return f"SCL {60 / per[0]:.2f} MHz, tLOW {lo / .06:.0f} ns, tHIGH {hi / .06:.0f} ns"

@test
def quadrature():
    r = random.Random(11); seq = [0, 1, 3, 2]; pos = 0; ev = [(0, {"a": 0, "b": 0})]; t = 100
    for k in range(400): pos += 1 if (k // 60) % 2 == 0 or r.random() < .1 else -1; ev.append((t, {"a": seq[pos % 4] & 1, "b": seq[pos % 4] >> 1})); t += 12
    b = Board(); w, l = load("quad"); _, rx = b.eng(b.chip(), w, in_base=0, evA=1 | 2 << 7, evB=1 | 1 << 3 | 2 << 7, wrap=(0, l["tab"] - 1)); b.net("a", (0, 0), pull=0); b.net("b", (0, 1), pull=0); b.model(Wave(ev)); b.run(t + 50); b.hosts[0].q[0].append(0)
    n = seq[(pos + 1) % 4]; b.models[0].ev.append((t + 60, {"a": n & 1, "b": n >> 1})); b.run(120); assert [x & 0xFFFFFFFF for x in rx] == [(pos + 1) & 0xFFFFFFFF], (rx, pos)

@test
def tdm():
    r = random.Random(13); P = 9.766; di = [r.randrange(2) for _ in range(256)]; dout = [r.getrandbits(32) for _ in range(8)]; ev = [(0, {"sck": 0, "fs": 0, "sd": 0})]; smp = []
    for i in range(-1, 256): t = 200 + i * P; ev += [(t, {"sck": 0, "fs": int(i % 128 == 127), "sd": di[i] if i >= 0 else 0}), (t + P / 2, {"sck": 1})]; smp.append(t + P / 2)
    b = Board(); w, l = load("tdm_slave"); e, rx = b.eng(b.chip(), w, [13], [rev32(x) for x in dout], in_base=0, out_base=13, autopull=(32, False), autopush=(32, False), wrap=(l["bit"], 5)); [b.net(n, (0, p), pull=0) for n, p in (("sd", 0), ("sck", 1), ("fs", 2), ("out", 13))]; b.model(Wave(ev)); got = []
    def m(c, lv):
        while smp and smp[0] <= c: got.append(lv["out"]); smp.pop(0)
    b.model(m); b.run(200 + 258 * P); assert rx == [val(di[i:i + 32]) for i in range(0, 256, 32)] and got[1:] == [x for v in dout for x in msb(v, 32)], (sum(a != c for a, c in zip(got[1:], [x for v in dout for x in msb(v, 32)])), rx[0], val(di[:32]))

@test
def biss():
    r = random.Random(15); res = set()
    for k in range(4):
        d = [r.randrange(2) for _ in range(26)]; c = crc_bits(d, 3, 6) ^ 63; stream = [1, 1, 0, 0, 1, 0] + d + msb(c, 6) + [0] * 9; b = Board(); w, _ = load("biss")
        _, rx = b.eng(b.chip(), w, [13], [31], in_base=0, side_base=13, side_count=1, init_val={13: 1}, crc=dict(width=6, poly=3, init=0, src="in")); b.net("ma", (0, 13)); b.net("slo", (0, 0)); s = dict(p=1, i=0, q=[], v=1)
        def enc(c_, lv):
            if lv["ma"] and not s["p"]: s["q"].append((c_ + 4, stream[min(s["i"], len(stream) - 1)])); s["i"] += 1         # 70 ns cable and driver delay
            s["p"] = lv["ma"]
            while s["q"] and s["q"][0][0] <= c_: s["v"] = s["q"].pop(0)[1]
            return {"slo": s["v"]}
        b.model(enc); b.run(48 * 12); assert rx[0] == val(d + msb(c, 6)), (hex(rx[0]), hex(val(d + msb(c, 6)))); res.add(rx[1])
    assert len(res) == 1, res                        # one fixed remainder = CRC good

@test
def e1():
    r = random.Random(17); fr = []
    for k in range(40): fr += ([1, 0, 0, 1, 1, 0, 1, 1] if k % 2 == 0 else [1, 1, 0, 1, 1, 1, 1, 1]) + [r.randrange(2) for _ in range(248)]
    s0 = 77; P = 29.297; ev = [(0, {"ck": 0, "d": 0})] + [x for i, v in enumerate(fr[s0:]) for x in ((100 + i * P, {"d": v, "ck": 0}), (100 + i * P + P / 2, {"ck": 1}))]
    b = Board(); w, _ = load("e1_rx"); e, rx = b.eng(b.chip(), w, in_base=0); from ptv import Engine, Shared, setup_words
    e.r[3] = dict(setup_words(Engine(w, dict(in_base=0, autopush=(32, False)), Shared())))["MODE"]; b.net("d", (0, 0), pull=0); b.net("ck", (0, 1), pull=0); b.model(Wave(ev)); b.run(100 + (len(fr) - s0) * P); rx = [x for x in rx]
    pos = [i for i in range(8, len(fr) - 40, 512) if val(fr[i:i + 32]) == rx[0]] if rx else None; assert pos, (len(rx), hex(rx[0]) if rx else 0); i = pos[0]; assert rx == [val(fr[k:k + 32]) for k in range(i, i + 32 * len(rx), 32)] and len(rx) > 10

@test
def dvp():
    r = random.Random(19); px = [r.randrange(256) for _ in range(64)]; ev = [(0, {f"d{i}": 0 for i in range(8)}), (0, {"ck": 0, "h": 0})]; t = 100; k = 0
    for ln in range(2):
        for i in range(40): act = 4 <= i < 36; v = px[k] if act else 0xEE; k += act; ev += [(t, {"ck": 0, "h": int(act), **{f"d{j}": v >> j & 1 for j in range(8)}}), (t + 5, {"ck": 1})]; t += 10
    b = Board(); w, _ = load("dvp"); _, rx = b.eng(b.chip(), w, in_base=0, autopush=(32, False)); [b.net(f"d{i}", (0, i), pull=0) for i in range(8)]; b.net("ck", (0, 8), pull=0); b.net("h", (0, 9), pull=0); b.model(Wave(ev)); b.run(t + 50)
    assert rx == [int.from_bytes(bytes(px[i:i + 4]), "big") for i in range(0, 64, 4)], [hex(x) for x in rx[:3]]

@test
def hub75():
    r = random.Random(21); px = [r.randrange(64) | 9 << 6 for _ in range(128)]; q = [px[i] | px[i + 1] << 11 for i in range(0, 128, 2)]; b = Board(); w, _ = load("hub75"); b.eng(b.chip(), w, range(5, 20), q, out_base=5, out_count=11, side_base=16, side_count=1, set_base=17, set_count=2, autopull=(22, True), init_dir={p: 1 for p in range(5, 13)})
    [b.net(f"p{p}", (0, p), pull=0) for p in range(5, 20)]; got = []; rows = []; s = dict(p=0, l=0); clk = []
    def panel(c, lv):
        if lv["p16"] and not s["p"]: got.append(sum(lv[f"p{5 + i}"] << i for i in range(11))); clk.append(c)
        if lv["p17"] and not s["l"]: rows.append(len(got))
        s["p"], s["l"] = lv["p16"], lv["p17"]
    b.model(panel); b.run(1200); assert got[:128] == px and rows[:2] == [64, 128] and min(y - x for x, y in zip(clk, clk[1:])) == 8, (rows, len(got))

@test
def vga():
    VA, VF, VB = 6, 3, 4; r = random.Random(23); px = [r.randrange(8) for _ in range(80 * VA)]; q = [sum(v << 3 * i for i, v in enumerate(px[k:k + 10])) for k in range(0, len(px), 10)]; b = Board(); w, _ = load("vga", VA=VA, VF=VF, VB=VB); D = round(800 / 25.175 * 60 / 200 * 256) / 256         # the divider's nearest value: 0.02 % off the standard
    b.eng(b.chip(), w, range(13, 18), q * 2, out_base=13, set_base=13, set_count=3, side_base=16, side_count=2, autopull=(30, True), div=D, init_val={16: 1, 17: 1}); [b.net(n, (0, p)) for n, p in (("r", 13), ("g", 14), ("b", 15), ("hs", 16), ("vs", 17))]; h, v, tr = [], [], []; s = dict(h=1, v=1)
    def mon(c, lv):
        if s["h"] and not lv["hs"]: h.append(c)
        if s["v"] and not lv["vs"]: v.append(c)
        s["h"], s["v"] = lv["hs"], lv["vs"]; tr.append(lv["r"] | lv["g"] << 1 | lv["b"] << 2)
    b.model(mon); L = VA + VF + 2 + VB; b.run(200 * D * (L * 2 + 1) + 60); per = [y - x for x, y in zip(h, h[1:])]; assert max(per) - min(per) <= 1 and abs(sum(per) / len(per) - 200 * D) < .1, (min(per), max(per), 200 * D); assert abs(v[1] - v[0] - L * 200 * D) <= 1, v
    row = [tr[int(h[1] - 1 + (35.5 + 1 + 2 * i) * D)] for i in range(80)]; assert row == px[80:160], (row[:8], px[80:88]); return f"line {sum(per) / len(per) / 60:.3f} us, HS width and porches as in the timing table"

@test
def logic_analyser():
    r = random.Random(25); s = [r.randrange(256) | 1 for _ in range(700)]; ev = [(k, {f"d{i}": (s[k - 100] >> i & 1) if k >= 100 else 0 for i in range(8)}) for k in range(800)]; b = Board(); c = b.chip(); w, _ = load("la_sample"); b.eng(c, w, in_base=0, autopush=(32, True), route=2, wrap=(1, 1))
    w, _ = load("la_store"); _, rx = b.eng(c, w, autopull=(32, True), paired=True); [b.net(f"d{i}", (0, i), pull=0) for i in range(8)]; b.model(Wave(ev)); b.run(800); got = [x >> 24 - 8 * k & 255 for x in rx for k in range(4)]
    assert len(got) == 256; i = next(i for i in range(8) if s[i:i + 256] == got); return f"256 samples at 60 MS/s, first one {i} clocks after the trigger edge"

@test
def pattern_gen():
    r = random.Random(27); pat = [r.randrange(256) for _ in range(256)]; b = Board(); c = b.chip(); w, _ = load("pg_read"); e, _ = b.eng(c, w, autopush=(32, True), route=2, paired=True)
    for i in range(64): e.mem[64 + 63 - i] = int.from_bytes(bytes(pat[4 * i:4 * i + 4]), "little")
    w, _ = load("pg_play"); b.eng(c, w, range(5, 13), autopull=(32, True), out_base=5, out_count=8, wrap=(1, 1), init_dir={p: 1 for p in range(5, 13)}); [b.net(f"d{i}", (0, 5 + i)) for i in range(8)]; tr = []; b.model(lambda k, lv: tr.append(sum(lv[f"d{i}"] << i for i in range(8)))); b.run(360)
    assert any(tr[i:i + 256] == pat for i in range(100))

@test
def usb_ls_rx():
    """packets from usb_ls_tx.s on another chip, whose clock may be off by one divider step"""
    for pl, div in (([0xC3, 0x5A, 0x81, 0x7E], 4), ([0x4B, 0xFF, 0xFF, 0x7F], 4 + 4 / 256), ([0xD2, 0xFC, 0x3F], 4 - 4 / 256)):
        bs = [(x >> i) & 1 for x in [0x80] + pl for i in range(8)]; b = Board(); A, B = b.chip(), b.chip(); w, _ = load("usb_ls_tx"); b.eng(A, w, [13, 14], host_bits(bs), out_base=13, out_count=2, set_base=13, set_count=2, div=div, autopull=(32, True), init_val={13: 0, 14: 1})
        w, _ = load("usb_ls_rx"); _, rx = b.eng(B, w, in_base=0, evA=1 | 2 << 7, autopush=(32, False)); b.net("p", (A, 13), (B, 0), pull=0); b.net("n", (A, 14), (B, 1)); b.run(len(bs) * 48 + 400); k = len(bs)
        want = [val(bs[i:i + 32]) for i in range(0, k, 32)]; want += [0] if k % 32 == 0 else []; assert rx == want, (div, [hex(x) for x in rx], [hex(x) for x in want])

def run_all(T):
    a = sys.argv[1:]
    if "iss" in a: a.remove("iss"); Board.cosim = False
    bad = 0
    for n in a or T:
        t0 = time.time()
        try: r = "PASS  " + str(T[n]() or "")
        except Exception as e: r = f"FAIL {type(e).__name__}: {str(e)[:500]}"; bad += 1
        print(f"{n:15s} {r}  {time.time() - t0:.1f} s", flush=True)
    print("FAILURES:", bad)
if __name__ == "__main__": run_all(T)
