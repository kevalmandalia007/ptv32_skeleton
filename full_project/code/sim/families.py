"""One protocol for every catalogue family and singleton that regress.py and risk.py leave out, each against an independent model.
Slow protocols run time-scaled: programs count ticks, the divider sets the real time. usage: families.py [iss] [name ...]"""
import sys, random, time, zlib
from board import *
from risk import Wave, levels, bitsof, msb, val, run_all
T = {}
def test(f): T[f.__name__] = f; return f
def pulses(tr):
    """level trace -> [(level, length)]"""
    out = []
    for v in tr:
        if out and out[-1][0] == v: out[-1][1] += 1
        else: out.append([v, 1])
    return out
def trace(b, *nets):
    tr = []; b.model(lambda c, lv: tr.append(tuple(lv[n] for n in nets) if len(nets) > 1 else lv[nets[0]])); return tr

@test
def irig():
    """transmitter into receiver, +-0.5 % clock error on the receiver's side"""
    r = random.Random(1); U = 40; sy = [2] + [2 if i % 10 == 9 else r.randrange(2) for i in range(95)]
    for div in (3, 3 * 1.005, 3 * .995):
        b = Board(); A, B = b.chip(), b.chip(); w, l = load("irig_tx", U=U); q = [sum(s << 2 * i for i, s in enumerate(sy[k:k + 16])) for k in range(0, 96, 16)]
        e, _ = b.eng(A, w, [13], q, side_base=13, side_count=1, autopull=(32, True), wrap=(0, l["tab"] - 1), div=3); e.r[3] = 10 * U
        w, _ = load("irig_rx", U=U); _, rx = b.eng(B, w, in_base=0, autopush=(32, False), div=div); b.net("d", (A, 13), (B, 0), pull=0); tr = trace(b, "d"); b.run(96 * 10 * U * 3 + 3000)
        got = [x >> (30 - 2 * i) & 3 for x in rx for i in range(16)]; assert got == sy, (div, got[:20], sy[:20])
        p = pulses(tr)[1:-1]; hi = [n for v, n in p if v]; assert all(abs(h - (2, 5, 8)[s] * U * 3) <= 3 for h, s in zip(hi, sy)), hi[:5]; per = [x[1] + y[1] for x, y in zip(p[0::2], p[1::2])]; assert max(per) - min(per) <= 6

@test
def sent():
    """transmitter clock 18 % slow to 18 % fast: the program learns the rate"""
    r = random.Random(2)
    for tick in (180, 180 * 1.18, 180 * .82):
        fr = [[r.randrange(16) for _ in range(8)] for _ in range(6)]; t = 500; ev = [(0, {"d": 1})]
        for f in fr:
            for n in [44] + f: ev += [(t, {"d": 0}), (t + 5 * tick, {"d": 1})]; t += (12 + n) * tick
        ev += [(t, {"d": 0}), (t + 5 * tick, {"d": 1})]; b = Board(); w, _ = load("sent_rx"); _, rx = b.eng(b.chip(), w, in_base=0, autopush=(32, False)); b.net("d", (0, 0)); b.model(Wave(ev, 0, 6)); b.run(t + 900)
        assert rx == [val([x for n in f for x in msb(n, 4)]) for f in fr], (tick, [hex(x) for x in rx], fr[0])

@test
def cec():
    """two initiators start together, the lower address wins; the follower acknowledges, a message for somebody else is ignored"""
    TT = 40; b = Board(); w, _ = load("cec_tx", T=TT); hd = lambda d, eom: (d << 1 | eom) << 23
    cfg = dict(in_base=5, side_base=5, side_count=1, rev_pull=True, init_val={5: 1}, init_dir={5: 1}, od=1 << 5); c = [b.chip() for _ in range(3)]
    m1 = [hd(0x45, 0), hd(0x8F, 1), hd(0x47, 0), hd(0x36, 1)]; _, r1 = b.eng(c[0], w, [5], m1, **cfg); _, r2 = b.eng(c[1], w, [5], [hd(0x85, 0), hd(0x11, 1)], **cfg)
    w, _ = load("cec_rx", T=TT, ADDR=5); _, r3 = b.eng(c[2], w, [5], **{**cfg, "rev_pull": False}); b.net("cec", *[(k, 5) for k in c]); tr = trace(b, "cec"); b.run((45 + 2 * 10 * 24) * TT * 2 + 24 * TT * 4)
    assert r1 == [0, 0, 1, 1] and r3 == [0x45 << 1, 0x8F << 1 | 1] and r2 == [] and [i[1] for i in b.chips[c[1]].sh.irq] == [2], (r1, r2, [hex(x) for x in r3]); p = pulses(tr); lo = [n / TT for v, n in p if not v]; assert abs(lo[0] - 37) < .4 and all(min(abs(x - 6), abs(x - 15)) < .5 for x in lo[1:20]), lo[:20]

@test
def hd44780():
    msg = [0x38, 0x0C, 0x01] + [0x100 | c for c in b"PTV-32"]; b = Board(); w, _ = load("lcd44780"); e, _ = b.eng(b.chip(), w, [*range(5, 13), 13, 14, 15], msg, in_base=12, out_base=5, out_count=8, side_base=13, side_count=2, side_roles=[0, 2, 0, 0, 0], set_base=14, set_count=2)
    for i in range(8): b.net(f"d{i}", (0, 5 + i))
    b.net("e", (0, 13)); b.net("rw", (0, 14)); b.net("rs", (0, 15)); s = dict(p=0, t=0, ctl=0, d=0, dt=0, busy=0, last=(0, 0)); got = []; polls = [0]
    def lcd(c, lv):
        if c < 4: return
        ctl = (lv["rw"], lv["rs"]); d = sum(lv[f"d{i}"] << i for i in range(8))
        if ctl != s["last"]: assert not lv["e"] and not s["p"], "control lines moved while E is high"; s["last"] = ctl; s["ctl"] = c
        if d != s["d"]: s["d"] = d; s["dt"] = c
        if lv["e"] and not s["p"]: assert c - s["ctl"] >= 4, "address set-up"; assert s["t"] == 0 or c - s["t"] >= 60, "E cycle"; s["t"] = c
        if s["p"] and not lv["e"]:
            assert c - s["t"] >= 27, "E width"
            if not lv["rw"]: assert c - s["dt"] >= 12 and c >= s["busy"], "data set-up or controller busy"; got.append(d | lv["rs"] << 8); s["busy"] = c + 2200
            else: polls[0] += 1
        s["p"] = lv["e"]
        if lv["rw"] and lv["e"] and c - s["t"] >= 20: assert sum(e.pin_dir[5:13]) == 0, "bus fight"; return {"d7": int(c < s["busy"]), "d0": 1}
    b.model(lcd); b.run(9 * 2500); assert got == msg and polls[0] > 50, ([hex(x) for x in got], polls)

@test
def i8080():
    r = random.Random(4); d = [r.randrange(512) for _ in range(300)]; b = Board(); w, _ = load("i8080_wr"); b.eng(b.chip(), w, range(5, 15), [sum(x << 9 * i for i, x in enumerate(d[k:k + 3])) for k in range(0, 300, 3)], out_base=5, out_count=9, side_base=14, side_count=1, autopull=(27, True), init_val={14: 1}, init_dir={p: 1 for p in range(5, 13)})
    for p in range(5, 15): b.net(f"p{p}", (0, p))
    tr = trace(b, *[f"p{p}" for p in range(5, 15)]); b.run(1300); up = [i for i in range(1, len(tr)) if tr[i][9] and not tr[i - 1][9]]; assert [sum(x << k for k, x in enumerate(tr[i][:9])) for i in up] == d and all(tr[i][:9] == tr[i - 1][:9] == tr[i - 2][:9] == tr[i + 1][:9] for i in up[:-1]); assert min(y - x for x, y in zip(up, up[1:])) == 4

@test
def ieee1284():
    d = [0x50, 0x54, 0x56, 0x0A, 0xFF, 0x00]; b = Board(); w, _ = load("spp_tx"); b.eng(b.chip(), w, range(5, 14), d, in_base=0, out_base=5, side_base=13, side_count=1, autopull=(8, True), init_val={13: 1}, init_dir={p: 1 for p in range(5, 13)}, evA=rel(1, "fall"))
    for i in range(8): b.net(f"d{i}", (0, 5 + i))
    b.net("stb", (0, 13)); b.net("busy", (0, 0), pull=0); b.net("ack", (0, 1)); s = dict(p=1, t=-99, b=0, dt=0, d=0); got = []
    def pr(c, lv):
        v = sum(lv[f"d{i}"] << i for i in range(8))
        if v != s["d"]: assert lv["stb"] and c - s["t"] > 30; s["d"] = v; s["dt"] = c
        if s["p"] and not lv["stb"]: assert c - s["dt"] >= 30 and c >= s["b"]; got.append(v); s["b"] = c + 700
        if lv["stb"] and not s["p"]: assert c - (s["b"] - 700) >= 30; s["t"] = c
        s["p"] = lv["stb"]; return {"busy": int(c < s["b"]), "ack": int(not s["b"] - 60 <= c < s["b"])}
    b.model(pr); b.run(6000); assert got == d, got

@test
def arinc429():
    r = random.Random(5); d = [r.getrandbits(32) for _ in range(5)]; H = 75
    for div in (4, 4.04, 3.96):
        b = Board(); A, B = b.chip(), b.chip(); w, _ = load("arinc_tx", H=H); b.eng(A, w, [13, 14], d, out_base=13, out_count=2, set_base=13, set_count=2, autopull=(32, True), div=4); w, l = load("pair_rx", IDLE=0, LINE1=0, GAP=H * 5 // 2)
        _, rx = b.eng(B, w, in_base=0, evA=2, div=div, wrap=(l["bit"], len(w) - 1)); b.net("a", (A, 13), (B, 0), pull=0); b.net("b", (A, 14), (B, 1), pull=0); tr = trace(b, "a", "b"); b.run(5 * 36 * 2 * H * 4 + 2000); assert rx == [rev32(x) for x in d], (div, [hex(x) for x in rx], [hex(rev32(x)) for x in d])
        assert (1, 1) not in tr; p = pulses(tr)[1:60]; assert all(abs(n - H * 4) <= 8 for v, n in p), p[:6]

@test
def wiegand():
    """26 bits, 50 us pulses every 2 ms, scaled 1:20"""
    r = random.Random(6); d = [[r.randrange(2) for _ in range(n)] for n in (26, 34 - 2, 26)]; ev = [(0, {"d0": 1, "d1": 1})]; t = 400
    for f in d:
        for x in f: ev += [(t, {f"d{x}": 0}), (t + 150, {f"d{x}": 1})]; t += 6000 // 4
        t += 12000
    b = Board(); w, l = load("pair_rx", IDLE=1, LINE1=1, GAP=800); _, rx = b.eng(b.chip(), w, in_base=0, evA=2, div=4, wrap=(l["bit"], len(w) - 1)); b.net("d0", (0, 0)); b.net("d1", (0, 1)); b.model(Wave(ev)); b.run(t); assert rx == [val(f) for f in d], ([hex(x) for x in rx], [hex(val(f)) for f in d])

@test
def stepper():
    r = random.Random(7); st = [(r.randrange(2), r.randrange(40, 600)) for _ in range(40)]; b = Board(); w, _ = load("stepdir"); b.eng(b.chip(), w, [13, 14], [d | n << 1 for d, n in st], out_base=13, side_base=14, side_count=1, autopull=(32, True), div=2); b.net("dir", (0, 13)); b.net("step", (0, 14)); tr = trace(b, "dir", "step"); b.run(sum(n for _, n in st) * 2 + 3000)
    up = [i for i in range(1, len(tr)) if tr[i][1] and not tr[i - 1][1]]; assert len(up) == 40 and all(tr[i][0] == tr[i - 4][0] == d for i, (d, _) in zip(up, st)); assert all(abs(y - x - 2 * n) <= 3 for x, y, (_, n) in zip(up, up[1:], st)), [(y - x, n) for x, y, (_, n) in zip(up, up[1:], st)][:5]

@test
def servo():
    b = Board(); w, _ = load("servo"); e, _ = b.eng(b.chip(), w, [13], [1500], side_base=13, side_count=1, div=1); e.r[3] = 5000; b.net("p", (0, 13)); tr = trace(b, "p"); b.run(16000); b.hosts[0].q[0].append(2000); b.run(16000); p = pulses(tr)[2:-1]
    hi = [n for v, n in p if v]; assert hi[0] in range(1500, 1504) and hi[-1] in range(2000, 2004) and set(h // 500 for h in hi) == {3, 4}, hi; per = [x[1] + y[1] for x, y in zip(p[0::2], p[1::2])]; assert max(per) - min(per) <= 2 and abs(per[0] - 5000) < 6, per

@test
def dshot():
    fr = [0x8B29, 0x0000, 0xFFFF, 0x5AA5]; b = Board(); w, _ = load("dshot600"); b.eng(b.chip(), w, [13], [f << 16 for f in fr], rev_pull=True, out_base=13, side_base=13, side_count=1); b.net("d", (0, 13)); tr = trace(b, "d"); b.run(7500); p = pulses(tr[tr.index(0):])[1:]; hi = [n for v, n in p if v]; assert len(hi) == 64
    assert [val([int(n > 56) for n in hi[k:k + 16]]) for k in range(0, 64, 16)] == fr; assert all(abs(n - (75 if n > 56 else 37.5)) <= 1.5 for n in hi), set(hi); per = [p[i][1] + p[i + 1][1] for i in range(0, 30, 2)]; assert set(per) == {100}, per

@test
def dht22():
    r = random.Random(9); d = [r.randrange(2) for _ in range(40)]; D = 5; b = Board(); w, _ = load("dht"); _, rx = b.eng(b.chip(), w, [5], [0], in_base=5, side_base=5, side_count=1, od=1 << 5, init_val={5: 1}, init_dir={5: 1}, autopush=(32, False), div=D); b.net("d", (0, 5)); s = dict(p=1, t=0, q=[])
    def sensor(c, lv):
        if not s["q"]:
            if s["p"] and not lv["d"]: s["t"] = c
            if lv["d"] and not s["p"] and c - s["t"] > 1000 * D:
                t = c + 30 * D
                for x in [(80, 80)] + [(50, 70 if x else 26) for x in d] + [(50, 0)]: s["q"].append((t, t + x[0] * D)); t += sum(x) * D
        s["p"] = lv["d"]; return {"d": 0 if any(a <= c < z for a, z in s["q"]) else None}
    b.model(sensor); b.run(6500 * D); assert rx == [val(d[:32]), val(d[32:])] and [i[1] for i in b.chips[0].sh.irq] == [3], (rx, d)
    b = Board(); _, rx = b.eng(b.chip(), w, [5], [0], in_base=5, side_base=5, side_count=1, od=1 << 5, init_val={5: 1}, init_dir={5: 1}, div=D); b.net("d", (0, 5)); b.run(1300 * D); assert rx == [] and [i[1] for i in b.chips[0].sh.irq] == [3]       # no sensor: error, no hang

@test
def dali():
    H = 16; D = 12.5; b = Board(); c = b.chip(); w, _ = load("dali_tx", H=H); f = [1] + msb(0x9A3C, 16); b.eng(c, w, [13], [val(f) << 15], rev_pull=True, out_base=13, set_base=13, init_val={13: 1}, div=D); b.net("tx", (c, 13)); tr = trace(b, "tx")
    w, l = load("dali_rx", H=H); _, rx = b.eng(c, w, in_base=0, evA=1 | 2 << 7, div=D, wrap=(0, len(w) - 1)); r = random.Random(10); back = [0x5A, 0x00, 0xFF, 0x81]; seq = []
    for x in back: seq += [1] * 8 + [v for y in [1] + msb(x, 8) for v in (1 - y, y)] + [1] * 4
    b.net("rx", (c, 0)); b.model(Wave(levels(seq, 100, H * D, "rx"), 15000, 20)); b.run(len(seq) * H * D * 1.02 + 500); assert [x & 255 for x in rx] == back, [hex(x) for x in rx]
    i = tr.index(0); assert [(tr[int(i + (2 * k + .5) * H * D)], tr[int(i + (2 * k + 1.5) * H * D)]) for k in range(17)] == [(1 - x, x) for x in f]

@test
def joybus():
    U = 60; reply = 0x80C1_7F00; b = Board(); w, _ = load("joybus", U=U); b.eng(b.chip(), w, [5], [reply], rev_pull=True, in_base=5, out_base=5, side_base=5, side_count=1, od=1 << 5, init_val={5: 1}, init_dir={5: 1}); b.net("d", (0, 5)); q = []; t = 300
    for cmd in (0xFF, 0x01):
        for x in msb(cmd, 8) + [1]: q.append((t, t + (1 if x else 3) * U)); t += 4 * U
        t += 20 * U
    end = q[-1][1]; b.model(lambda c, lv: {"d": 0 if any(a <= c < z for a, z in q) else None}); tr = trace(b, "d"); b.run(end + 40 * 4 * U); k = pulses(tr[end + 2:]); assert k[0][1] < 4 * U, k[0]
    lo = [n for v, n in k[1:] if not v]; assert len(lo) == 33 and val([int(n < 2 * U) for n in lo[:32]]) == reply and abs(lo[32] - 2 * U) < 4, (len(lo), lo[:4]); assert all(abs(n - U) < 5 or abs(n - 3 * U) < 5 for n in lo[:32]), set(lo); per = [k[i][1] + k[i + 1][1] for i in range(1, 60, 2)]; assert all(abs(p - 4 * U) <= 2 for p in per), set(per)

@test
def pdm():
    r = random.Random(12); L, R = ([r.randrange(2) for _ in range(200)] for _ in range(2)); b = Board(); w, _ = load("pdm"); _, rx = b.eng(b.chip(), w, [13], in_base=0, side_base=13, side_count=1, autopush=(32, False)); b.net("ck", (0, 13)); b.net("d", (0, 0)); s = dict(p=0, i=-1, j=-1, q=[], v=0)
    def mics(c, lv):
        if c > 3 and lv["ck"] != s["p"]:
            s["p"] = lv["ck"]; k = "i" if lv["ck"] else "j"; s[k] += 1; s["q"].append((c + 5, (L if lv["ck"] else R)[min(s[k], 199)]))        # valid 80 ns after its edge
        while s["q"] and s["q"][0][0] <= c: s["v"] = s["q"].pop(0)[1]
        return {"d": s["v"]}
    b.model(mics); b.run(24 * 150); got = [x for v in rx for x in msb(v, 32)][1:]; want = [x for p in zip(L, R) for x in p][:len(got)]; assert len(got) > 250 and got == want, (got[:12], want[:12])

@test
def dcc():
    pre = [1] * 14; f = pre + [0] + msb(0x03, 8) + [0] + msb(0x74, 8) + [0] + msb(0x77, 8) + [1]; f += [1] * (64 - len(f)); b = Board(); w, l = load("dcc", H0=100, H1=58); e, _ = b.eng(b.chip(), w, [13, 14], side_base=13, side_count=2, div=4, wrap=(0, l["tab"] - 1)); e.r[0] = 0xFFFFFFFF
    b.net("a", (0, 13)); b.net("b", (0, 14)); tr = trace(b, "a", "b"); b.run(40 * 58 * 8); b.hosts[0].q[0] += [rev32(val(f[:32])), rev32(val(f[32:]))]; b.run(200 * 100 * 8 * .8); p = pulses(tr)[2:-1]; assert all(v[0] != v[1] for v, _ in p); h = [n / 4 for _, n in p]
    assert all(abs(x - 58) < 1.5 or abs(x - 100) < 1.5 for x in h), sorted(set(h)); bits = [int(x < 80) for x in h[0::2]]; assert bits == [int(x < 80) for x in h[1::2]][:len(bits)] or abs(len(bits) * 2 - len(h)) <= 1; s = "".join(map(str, bits)); assert "".join(map(str, f)) in s and s.startswith("1" * 20) and s.endswith("1" * 20)

@test
def mii():
    """transmit with the CRC-32 made on the chip; a second chip receives and checks it"""
    r = random.Random(14); d = bytes(r.randrange(256) for _ in range(64)); fcs = zlib.crc32(d).to_bytes(4, "little"); b = Board(); A, B = b.chip(), b.chip(); w, _ = load("mii_tx"); crc = dict(width=32, poly=0xEDB88320, init=0xFFFFFFFF, reflect=True)
    hdr = 15 | 127 << 8; wire = bytes([0x55] * 7 + [0xD5]) + d; q = [hdr] + [int.from_bytes(wire[i:i + 4], "little") for i in range(0, 72, 4)]; e, _ = b.eng(A, w, [13, 14, 15, 16, 17], q, in_base=0, out_base=13, set_base=17, autopull=(32, True), crc=dict(crc, src="out")); e.crc_on = False
    w, _ = load("mii_rx"); from ptv import Engine, Shared, setup_words; e, rx = b.eng(B, w, in_base=0, crc=dict(crc, src="in")); e.crc_on = False; e.r[3] = dict(setup_words(Engine(w, dict(in_base=0, autopush=(32, False), crc=dict(crc, src="in")), Shared())))["MODE"]
    for i in range(4): b.net(f"d{i}", (A, 13 + i), (B, i), pull=0)
    b.net("dv", (A, 17), (B, 5), pull=0); b.net("ck", (A, 0), (B, 4), pull=0); b.model(lambda c, lv: {"ck": int(c % 24 >= 12)}); b.run(24 * 200); got = [x for v in rx[:17] for k in range(28, -1, -4) for x in [v >> k & 15]]; by = bytes(lo | hi << 4 for lo, hi in zip(got[0::2], got[1::2])); assert by == d + fcs, (by.hex(), (d + fcs).hex()); assert rx[17] == 0xDEBB20E3 or rx[18] == 0xDEBB20E3, [hex(x) for x in rx[17:]]

@test
def emmc8():
    r = random.Random(15); d = bytes(r.randrange(256) for _ in range(128)); b = Board(); w, _ = load("sd4_rd", N=8); _, rx = b.eng(b.chip(), w, [13], [127], in_base=5, side_base=13, side_count=1, autopull=(32, True), autopush=(32, True))
    for i in range(8): b.net(f"d{i}", (0, 5 + i))
    b.net("ck", (0, 13)); s = dict(p=0, k=-9, q=[], v=255)
    def card(c, lv):
        if s["p"] and not lv["ck"]: s["k"] += 1; s["q"].append((c + 1, 0 if s["k"] == 0 else d[s["k"] - 1] if 1 <= s["k"] <= 128 else 255))
        s["p"] = lv["ck"]
        while s["q"] and s["q"][0][0] <= c: s["v"] = s["q"].pop(0)[1]
        return {f"d{i}": s["v"] >> i & 1 for i in range(8)}
    b.model(card); b.run(1000); assert b"".join(x.to_bytes(4, "big") for x in rx) == d

@test
def endat():
    r = random.Random(16); P = 0b1011
    for cable in (2, 25, 60):                       # up to a microsecond of cable and encoder delay
        d = [r.randrange(2) for _ in range(30)]; mode = [0, 0, 0, 1, 1, 1]; b = Board(); w, _ = load("endat"); e, rx = b.eng(b.chip(), w, [5, 13, 14], [29 | sum(x << 8 + i for i, x in enumerate(mode))], in_base=5, out_base=5, side_base=13, side_count=2, side_roles=[0, 0, 0, 0, 0], init_val={13: 1}, autopush=(32, False))
        e.cfg["side_roles"] = [0, 0, 2, 3, 3]; b.net("ck", (0, 13)); b.net("de", (0, 14)); b.net("d", (0, 5)); s = dict(p=1, n=0, q=[], v=None, rx=[]); stream = [0] * 5 + [1] + d
        def enc(c, lv):
            if lv["ck"] != s["p"]:
                s["p"] = lv["ck"]
                if not lv["ck"]:
                    s["n"] += 1
                    if 3 <= s["n"] <= 8: assert lv["de"]; s["rx"].append(lv["d"])
                elif s["n"] >= 10: k = s["n"] - 10; s["q"].append((c + cable, stream[k] if k < len(stream) else 0))
            while s["q"] and s["q"][0][0] <= c: s["v"] = s["q"].pop(0)[1]
            if s["v"] is not None and not s["q"] and s["n"] < 3: s["v"] = None
            if s["v"] is not None: assert not e.pin_dir[5], "bus fight"
            return {"d": s["v"]}
        b.model(enc); b.run(2600); assert s["rx"] == mode and rx and rx[0] & (1 << 30) - 1 == val(d), (cable, s["rx"], [hex(x) for x in rx], hex(val(d)))

def fd_frame(ident, data):
    """bits on the wire of a CAN FD base frame with bit-rate switch -> (nominal part with BRS, data-rate part with CRC delimiter, stuffed bits before the CRC field)"""
    dlc = {n: i for i, n in enumerate([*range(9), 12, 16, 20, 24, 32, 48, 64])}[len(data)]; head = [0] + msb(ident, 11) + [0, 0, 1, 0, 1]; body = head + [0] + msb(dlc, 4) + [b for x in data for b in msb(x, 8)]
    wire, run, last, stuffed, cut = [], 0, None, 0, 0
    for i, x in enumerate(body):
        if run == 5: wire.append(1 - last); stuffed += 1; last = 1 - last; run = 1
        wire.append(x); run = run + 1 if x == last else 1; last = x
        if i == 16: cut = len(wire)
    g = stuffed & 7; g ^= g >> 1; sbc = msb(g, 3); sbc.append(sum(sbc) & 1); raw = len(wire); wire.append(1 - wire[-1]); wire += sbc
    c = 1 << 16                                                     # CRC-17 over everything but the fixed stuff bits
    for x in wire[:raw] + sbc: c = (c << 1 & 0x1FFFF) ^ (0x1685B if (c >> 16) ^ x else 0)
    for i, x in enumerate(msb(c, 17)):
        if i % 4 == 0: wire.append(1 - wire[-1])
        wire.append(x)
    return wire[:cut], wire[cut:] + [1], raw, wire[raw + 1: raw + 5] + msb(c, 17)

@test
def canfd():
    """whole frames of 0 to 64 bytes, 500 kbit/s and 2 Mbit/s, receiver clock off by up to 0.4 %; a damaged frame is not acknowledged"""
    r = random.Random(20); BN, SN, BD, SD = 120, 90, 30, 21; par = dict(BN=BN, SN=SN, BD=BD, SD=SD); b = Board(); A, B = b.chip(), b.chip(); frames = [(r.getrandbits(11), [r.choice([0, 255, r.randrange(256), r.randrange(256)]) for _ in range(n)]) for n in (0, 1, 3, 8, 12, 24, 64, 5)]
    for ppm in (0, 4000, -4000):
        ev = [(0, {"tx": 1})]; t = 2000.3; want = []; acks = []; irq = []
        for k, (i, d) in enumerate(frames):
            n, f, raw, tail = fd_frame(i, d); broken = k == 7; full = n + f
            if broken: f = list(f); f[20] ^= 1; 
            for x in n: ev.append((t, {"tx": x})); t += BN
            t += -BN + SN + BD - SD
            for x in f: ev.append((t, {"tx": x})); t += BD
            t += -BD + SD + BN - SN; ev.append((t, {"tx": 1})); acks.append((t, not broken)); t += BN * 24
            if not broken: want += [val(full[i:i + 32]) for i in range(0, raw - 31, 32)] + ([val(full[raw // 32 * 32:raw])] if raw % 32 else [0]) + [val(tail)]; irq.append(1)
        b = Board(); w, l = load("canfd_node", **par); _, rx = b.eng(b.chip(), w, [13], in_base=0, side_base=13, side_count=1, init_val={13: 1}, evA=rel(0, "fall"), autopush=(32, True), paired=True, crc=dict(width=17, poly=0x1685B, init=1 << 16, src="in"))
        b.net("tx", (0, 0)); b.net("ack", (0, 13)); b.model(Wave(ev, ppm)); tr = trace(b, "ack"); b.run(t * (1 + ppm * 1e-6)); f = 1 + ppm * 1e-6; got = rx[:len(want)]; assert got == want, (ppm, len(rx), len(want), next(((i, hex(x), hex(y)) for i, (x, y) in enumerate(zip(rx, want)) if x != y), None)); q = [i[1] for i in b.chips[0].sh.irq]; assert q[:7] == irq and 1 not in q[7:], q
        for a, ok in acks: a = int(a * f); assert set(tr[a + 25:a + 100]) == {0 if ok else 1}, (ppm, a, ok)
    n, f, raw, tail = fd_frame(*frames[5]); b = Board(); w, _ = load("canfd_tx", **par); s = n + f + [1] * 9; s += [1] * (-len(s) % 32); b.eng(b.chip(), w, [13], [len(n) - 1 | len(f) - 1 << 8 | 8 << 20] + [rev32(val(s[i:i + 32])) for i in range(0, len(s), 32)], out_base=13, init_val={13: 1}, autopull=(32, True)); b.net("d", (0, 13)); tr = trace(b, "d"); b.run(12000)
    t = tr.index(0); at = []
    for i, x in enumerate(n + f): at.append((t, x)); t += BN if i < len(n) - 1 else SN + BD - SD if i == len(n) - 1 else BD
    bad = [(i, a) for i, (a, x) in enumerate(at) if tr[a + 3] != x or tr[a + (BN if i < len(n) else BD) - 3] != x and i != len(n) - 1]; assert not bad, bad[:5]

if __name__ == "__main__": run_all(T)
