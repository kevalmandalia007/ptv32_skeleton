"""Every program doing its protocol, checked for the right result and, with cosim on, clock by clock against the RTL.
usage: regress.py [iss] [name ...]"""
import sys, random, time, zlib
from board import *
from ptv import Word
T = {}
def test(f): T[f.__name__] = f; return f
rnd = random.Random(1)
bytes_ = lambda n, seed=1: [random.Random(seed * 1000 + i).randrange(256) for i in range(n)]
edges = lambda: []

@test
def uart():
    for N, W0, div, NB in ((4, 4, 1.0, 8), (3, 3, 1.0, 8), (4, 4, 2.6, 9)):
        b = Board(); tx = [bytes_(6, 1), bytes_(6, 2)]; rx = []
        for k in (0, 1):
            w, l = load("uart_fd", N=N, W0=W0, NB=NB); c = b.chip()
            rx.append(b.eng(c, w, [13], [(x << 1) | (1 << (NB + 1)) for x in tx[k]], in_base=0, out_base=13, set_base=13, autopush=(NB + 1, False), rev_push=True,
                            init_val={13: 1}, wrap=(l["top"], len(w) - 1), div=div)[1])
        b.net("a", (0, 13), (1, 0)); b.net("b", (1, 13), (0, 0)); b.run(6 * 12 * N * 10 * div + 400)
        dec = lambda r: [(x >> (31 - NB)) & ((1 << NB) - 1) for x in r]
        assert dec(rx[0]) == tx[1] and dec(rx[1]) == tx[0], (N, div)

@test
def spi():
    for D in (4, 6):
        b = Board(); n = 10; tx, rep = bytes_(n, 3), bytes_(n, 4); w, l = load("spi_ctrl", D=D); A = b.chip(); B = b.chip()
        _, ra = b.eng(A, w, [13, 14, 15], [rev32(n * 8 - 1)] + [x << 24 for x in tx], in_base=0, out_base=13, set_base=15, side_base=14, side_count=1, rev_pull=True,
                      autopull=(8, True), autopush=(8, True), wrap=(l["loop"], len(w) - 1), init_val={15: 1})
        w, l = load("spi_tgt"); e, rb = b.eng(B, w, [5], [x << 24 for x in rep[2:]], in_base=0, out_base=5, set_base=5, rev_pull=True, autopull=(8, False), autopush=(8, False),
                      side_base=5, side_count=1, side_roles=[1, 0, 0, 0, 0], wrap=(l["bit"], l["desel"] - 1), evA=rel(2, "rise"))
        e.txf += [x << 24 for x in rep[:2]]
        for nm, p, q in (("mosi", 13, 0), ("sck", 14, 1), ("cs", 15, 2)): b.net(nm, (A, p), (B, q))
        b.net("miso", (B, 5), (A, 0)); b.run(n * 16 * (D + 1) + 400)
        assert ra == rep and rb == tx, (D, ra, rep, rb, tx)

@test
def i2c():
    for div, QL, QH in ((3.75, 4, 5), (9.375, 4, 6)):
        b = Board(); A = b.chip(); B = b.chip(); w, l = load("i2c_ctrl", QL=QL, QH=QH, T=4000)
        W = lambda c, d=0: l[c] | rev8(d) << 7
        cmds = [W("start"), W("write", 0xA0), W("write", 0x11), W("write", 0x22), W("start"), W("write", 0xA1), W("read"), l["read"] | 1 << 7, W("stop"), W("start"), W("write", 0xB0), W("stop")]
        _, ra = b.eng(A, w, [5, 6], cmds, in_base=5, out_base=5, set_base=5, side_base=6, side_count=1, div=div, od=0x60, init_val={5: 1, 6: 1})
        w, _ = load("i2c_target", ADDR=0x50)
        _, rb = b.eng(B, w, [5], [0xC5 << 24, 0x3E << 24], in_base=5, out_base=5, set_base=5, rev_pull=True, od=0x20, init_val={5: 1}, evA=("rel", 0, "fall", 1, 1))
        b.net("sda", (A, 5), (B, 5)); b.net("scl", (A, 6), (B, 6)); b.run(div * 2600)
        assert [x & 255 for x in ra] == [0, 0, 0, 0, 0xC5, 0x3E, 1] and [x & 255 for x in rb] == [0x11, 0x22], (ra, rb)
    # SCL stuck low: the timeout path
    b = Board(); A = b.chip(); w, l = load("i2c_ctrl", QL=4, QH=5, T=200)
    b.eng(A, w, [5, 6], [l["start"]], in_base=5, out_base=5, set_base=5, side_base=6, side_count=1, div=2, od=0x60, init_val={5: 1, 6: 1})
    b.net("sda", (A, 5)); b.net("scl", (A, 6)); b.model(lambda c, lv: {"scl": 0}); b.run(700); assert [i[1] for i in b.chips[0].sh.irq] == [1]

@test
def ws2812():
    b = Board(); px = [random.Random(i).randrange(1 << 24) for i in range(4)]; w, _ = load("ws2812", T1=3, T2=4, T3=3); A = b.chip(); B = b.chip()
    b.eng(A, w, [13], [p << 8 for p in px], side_base=13, side_count=1, rev_pull=True, autopull=(24, True), div=7.5)
    w, _ = load("ws2812_rx", SAMPLE=33, RESET=2400); _, rx = b.eng(B, w, in_base=0, autopush=(24, False)); b.net("d", (A, 13), (B, 0)); b.run(4 * 24 * 76 + 2900)
    assert [x & 0xFFFFFF for x in rx] == px and [i[1] for i in b.chips[1].sh.irq] == [1]

@test
def onewire():
    b = Board(); A = b.chip(); B = b.chip(); w, l = load("onewire")
    _, ra = b.eng(A, w, [5], [l["reset"], l["wbyte"] | 0xBE << 7, l["rbyte"]], in_base=5, out_base=5, set_base=5, rev_push=True, div=60, od=32, init_val={5: 1})
    w, _ = load("onewire_dev", U=10); _, rb = b.eng(B, w, [5], [7 << 1, 1 | 7 << 1 | 0x71 << 6], in_base=5, set_base=5, rev_push=True, div=6, od=32, init_val={5: 1}, evA=rel(0, "fall"))
    b.net("dq", (A, 5), (B, 5)); b.run(2300 * US)
    assert ra[0] >> 31 == 0 and ra[1] >> 24 == 0x71 and rb[0] >> 24 == 0xBE, (ra, rb)

def crc_bits(bits, poly, width, init=0):
    c = init
    for x in bits: fb = (c >> (width - 1) & 1) ^ x; c = (c << 1) & ((1 << width) - 1); c ^= poly if fb else 0
    return c
def can_frame(ident, data):
    f = [0] + [(ident >> (10 - i)) & 1 for i in range(11)] + [0, 0, 0] + [(len(data) >> (3 - i)) & 1 for i in range(4)] + [(d >> (7 - i)) & 1 for d in data for i in range(8)]
    c = crc_bits(f, 0x4599, 15); return f, f + [(c >> (14 - i)) & 1 for i in range(15)]
def host_bits(bits): return [len(bits)] + [sum(x << i for i, x in enumerate(bits[k:k + 32])) for k in range(0, len(bits), 32)]

def can_one(BT, TS, ident, data, crc):
    b = Board(); A, B = b.chip(), b.chip(); f, g = can_frame(ident, data); w, _ = load("can_tx", TS=TS, TR=BT - TS - 6, BT=BT, IDLE=11 * BT)
    _, ra = b.eng(A, w, [13], host_bits(f), out_base=13, set_base=13, in_base=0, autopull=(32, True), crc=dict(crc, src="out"), init_val={13: 1})
    w, _ = load("can_rx", BT=BT, TS=TS, HS=5, RS=5, IDLE=10 * BT + BT // 2)
    _, rb = b.eng(B, w, [13], in_base=0, set_base=13, autopush=(32, False), paired=True, evA=rel(0, "fall"), crc=dict(crc, src="in"), init_val={13: 1})
    b.net("bus", *[(k, p) for k in (0, 1) for p in (13, 0)]); b.run((len(g) * 1.25 + 28) * BT); return ra == [0] and rb[-1:] == [0]

@test
def can():
    BT, TS = 60, 45; crc = dict(width=15, poly=0x4599, init=0)
    bad = [(bt, dlc, first) for bt, ts in ((60, 45), (120, 88)) for dlc in range(9) for first in (0, 0xA5) if (dlc or first) and not can_one(bt, ts, 0x155 + dlc, [first] * dlc, crc)]
    assert not bad, f"(BT, DLC, first byte) {bad}"
    b = Board(); chips = [b.chip() for _ in range(3)]; fr = [(0x123, [0x11, 0x22]), (0x120, [0x5A, 0xF0, 0x0F])]; rx = []
    for k in (0, 1):
        w, _ = load("can_tx", TS=TS, TR=BT - TS - 6, BT=BT, IDLE=11 * BT); f = [can_frame(*fr[k])[0]] + ([can_frame(0x7FF, [255, 255])[0]] if k else [])
        rx.append(b.eng(chips[k], w, [13], sum((host_bits(x) for x in f), []), out_base=13, set_base=13, in_base=0, autopull=(32, True), crc=dict(crc, src="out"), init_val={13: 1})[1])
    w, _ = load("can_rx", BT=BT, TS=TS, HS=5, RS=5, IDLE=10 * BT + BT // 2)
    _, r = b.eng(chips[2], w, [13], in_base=0, set_base=13, autopush=(32, False), paired=True, evA=rel(0, "fall"), crc=dict(crc, src="in"), init_val={13: 1})
    b.net("bus", *[(k, p) for k in range(3) for p in (13, 0)]); b.run(330 * BT)
    f = can_frame(*fr[1])[1]; g = can_frame(0x7FF, [255, 255])[1]; val = lambda bs: int("".join(map(str, bs)), 2)
    assert r == [val(f[:32]), val(f[32:]), 0, val(g[:32]), val(g[32:]), 0] and rx[1] == [0, 0] and [i[1] for i in b.chips[0].sh.irq] == [5], (r, rx)

@test
def jtag():
    IDS = [0x4BA00477, 0x1234A0F7]; bits = lambda v, n: [(v >> i) & 1 for i in range(n)]; c, marks = [(1, 0)] * 5 + [(0, 0)], []
    def shift(ir, bs):
        c.extend([(1, 0)] + [(1, 0)] * ir + [(0, 0)] * 2); marks.append((len(c), len(bs))); c.extend((int(i == len(bs) - 1), x) for i, x in enumerate(bs)); c.extend([(1, 0), (0, 0)])
    shift(0, [0] * 64); shift(1, bits(15, 4) + bits(8, 4)); shift(0, [0] + bits(0xA5, 8)); shift(0, [0] + bits(0x3C, 8)); shift(1, bits(255, 8)); shift(0, bits(0b1011001, 7) + [0, 0])
    words = [len(c) - 1] + [sum((t | d << 1) << 2 * i for i, (t, d) in enumerate(c[k:k + 16])) for k in range(0, len(c), 16)]
    b = Board(); A, B, C = b.chip(), b.chip(), b.chip(); D = 4; w, l = load("jtag_host", D=D)
    _, rx = b.eng(A, w, [13, 14, 15], words, in_base=0, out_base=13, out_count=2, side_base=15, side_count=1, autopull=(32, True), autopush=(32, True), div=3, wrap=(l["loop"], len(w) - 1))
    for k, i in ((B, IDS[0]), (C, IDS[1])):
        w, _ = load("jtag_tap", IDM=rev32(i)); b.eng(k, w, [6], in_base=1, out_base=6, paired=True, evA=rel(1, "rise"), evB=rel(1, "fall"), init_val={6: 1}, init_dir={6: 1})
    b.net("tms", (A, 13), (B, 3), (C, 3)); b.net("tck", (A, 15), (B, 2), (C, 2)); b.net("tdi", (A, 14), (B, 1)); b.net("mid", (B, 6), (C, 1)); b.net("tdo", (C, 6), (A, 0))
    b.run(len(c) * 6 * (D + 1) + 600); tdo = []
    for k, v in enumerate(rx): n = 32 if k < len(rx) - 1 else len(c) - 32 * (len(rx) - 1); tdo += [(v >> (n - 1 - j)) & 1 for j in range(n)]
    sh = [sum(x << i for i, x in enumerate(tdo[a:a + n])) for a, n in marks]
    assert sh[0] == IDS[1] | IDS[0] << 32 and sh[1] == 0x11 and sh[3] >> 1 & 255 == 0xA5 and sh[5] == 0b1011001 << 2, [hex(x) for x in sh]

@test
def swd():
    par = lambda v: bin(v).count("1") & 1; ID = 0x2BA01477
    def req(ap, r, a, bad=0): a2, a3 = a >> 2 & 1, a >> 3 & 1; return 1 | ap << 1 | r << 2 | a2 << 3 | a3 << 4 | ((ap + r + a2 + a3) & 1 ^ bad) << 5 | 128
    s = [0, req(0, 1, 0), req(0, 0, 4), 0x50000000, par(0x50000000), req(0, 1, 4), req(1, 1, 0), req(1, 0, 4), 1, 1, req(0, 1, 0, 1), 0, req(0, 1, 0), req(0, 0, 4), 0xAAAA, 1, req(0, 1, 4)]
    b = Board(); A, B = b.chip(), b.chip(); w, _ = load("swd_host", D=9)
    _, rx = b.eng(A, w, [5, 13], s, in_base=5, out_base=5, set_base=5, side_base=13, side_count=2, side_roles=[0, 2, 0, 0, 0], autopull=(32, True), rev_push=True, init_dir={5: 1})
    w, _ = load("swd_tgt", DPIDR=ID)
    b.eng(B, w, [5], in_base=5, out_base=5, set_base=5, side_base=5, side_count=1, side_roles=[2, 0, 0, 0, 0], paired=True, evA=rel(1, "rise"), crc=dict(width=1, poly=1, init=0, src="out"))
    b.net("dio", (A, 5), (B, 5)); b.net("ck", (A, 13), (B, 6)); b.run(720 * 20)
    r = [rev32(x) if i in (0, 3, 4, 7, 8, 9, 10, 13, 14) else x for i, x in enumerate(rx)]
    assert r == [4, ID, par(ID) << 31, 4, 4, 0x50000000, 0, 2, 2, 7, 4, ID, par(ID) << 31, 4, 4, 0x50000080, 1 << 31], [hex(x) for x in r]

@test
def ps2():
    odd = lambda v: 1 ^ bin(v).count("1") & 1; b = Board(); D, H = b.chip(), b.chip(); cfg = dict(in_base=5, set_base=5, out_base=5, side_base=6, side_count=1, div=60, od=0x60, init_val={5: 1, 6: 1})
    w, _ = load("ps2_dev", CL=40, CH=40); _, rd = b.eng(D, w, [5, 6], [0xAA, 0x1C], crc=dict(width=1, poly=1, init=1, src="out"), **cfg)
    w, _ = load("ps2_host"); _, rh = b.eng(H, w, [5, 6], evA=rel(1, "fall"), **cfg)
    b.net("d", (D, 5), (H, 5)); b.net("c", (D, 6), (H, 6)); b.run(2400 * US); b.hosts[1].q[0].append(0xED | odd(0xED) << 8 | 1 << 9); b.run(1300 * US)
    dec = lambda v, n: rev32(v << (32 - n)); f = [dec(x, 11) for x in rh[:2]]; g = dec(rd[0], 10)
    assert [x >> 1 & 255 for x in f] == [0xAA, 0x1C] and all(x & 1 == 0 and x >> 10 == 1 and x >> 9 & 1 == odd(x >> 1 & 255) for x in f) and rh[2] == 0xFFFFFFFE and g == 0xED | odd(0xED) << 8 | 1 << 9, (rh, rd)

@test
def nec():      # time scaled 1:20, the program only counts ticks
    fr = 0x04 | 0xFB << 8 | 0x08 << 16 | 0xF7 << 24; b = Board(); A, B = b.chip(), b.chip(); w, _ = load("nec_tx", GAP=600); b.eng(A, w, [13], [0, fr, 1], side_base=13, side_count=1, div=26.3)
    w, _ = load("nec_rx"); _, rx = b.eng(B, w, in_base=0, rev_push=True, div=30); st = [0]
    def demod(c, lv):
        if lv["led"]: st[0] = c
        return {"ir": 0 if st[0] and c - st[0] < 90 else 1}
    b.net("led", (A, 13)); b.net("ir", (B, 0)); b.model(demod); b.run(26.3 * (9000 + 2600)); assert rx == [fr] and [i[1] for i in b.chips[1].sh.irq] == [2], (rx, b.chips[1].sh.irq)

@test
def pps():
    P, W_ = 3000, 400; b = Board(); A, B = b.chip(), b.chip(); w, _ = load("pps_gen"); e, _ = b.eng(A, w, [13], set_base=13); e.r[:2] = P - W_ - 6, W_ - 3
    w, _ = load("pps_rx"); _, rx = b.eng(B, w, in_base=0, autopush=(32, True)); b.net("p", (A, 13), (B, 0)); b.chips[B].sh.tb = 0x1FFFFFFFF - 9100       # time base rolls over between edges
    b.run(4 * P); b.hosts[0].q[0].append(2500 - W_ - 6); b.run(3 * P); ts = [rx[i] | rx[i + 1] << 32 for i in range(0, len(rx) - 1, 2)]; d = [y - x for x, y in zip(ts, ts[1:])]
    assert set(d) == {3000, 2500} and len(d) >= 5, d

@test
def i3c():
    DA = 11; odd = lambda v: 1 ^ bin(v).count("1") & 1; b = Board(); A, B = b.chip(), b.chip(); w, l = load("i3c_ctrl", Q=4, QO=9); W = lambda e, v=0: l[e] | v << 7
    q = [W("start"), W("addr", rev8(0xFC)), W("sr"), W("addr", rev8(DA << 1)), W("wbyte", rev8(0x5A) | odd(0x5A) << 8), W("wbyte", rev8(0xC3) | (1 - odd(0xC3)) << 8), W("sr"),
         W("addr", rev8(DA << 1 | 1)), W("rbyte"), W("rbyte"), W("stop"), W("start"), W("addr", rev8(0x44)), W("stop")]
    _, ra = b.eng(A, w, [5, 13], q, in_base=5, out_base=5, set_base=5, side_base=13, side_count=1, init_val={5: 1, 13: 1}, od=32); w, _ = load("i3c_tgt", DA=DA)
    _, rb = b.eng(B, w, [5], [rev8(0x3C) | 256, rev8(0xA5)], in_base=5, out_base=5, set_base=5, od=32, init_val={5: 1}, evA=("rel", 0, "fall", 1, 1), evB=rel(1, "fall"), autopush=(10, False), crc=dict(width=1, poly=1, init=1, src="in"))
    b.net("sda", (A, 5), (B, 5)); b.net("scl", (A, 13), (B, 6)); b.run(3400)
    assert ra == [0, 0, 0, 0x3C << 1 | 1, 0xA5 << 1, 1] and [x >> 1 for x in rb] == [0x5A << 1 | odd(0x5A), 0xC3 << 1 | 1 - odd(0xC3)] and [x & 1 for x in rb] == [0, 1], (ra, rb)

@test
def m1553():
    r16 = lambda v: rev32(v) >> 16; word = lambda d, sync, last, wait=0: wait | last << 1 | sync << 2 | r16(d) << 3; cmd = lambda rt, tr, sa, wc: rt << 11 | tr << 10 | sa << 5 | wc
    st = 5 << 11; b = Board(); chips = b.chip(), b.chip(); rx = []; par = dict(width=1, poly=1, init=1)
    for c, rta, q in ((0, 32, [word(cmd(5, 0, 3, 1), 1, 0), word(0xBEEF, 0, 1)]), (1, 5, [word(st, 1, 1, 1), word(st, 1, 0, 1), word(0x1111, 0, 1)])):
        w, _ = load("m1553_tx", H=27, RESP=240); b.eng(c, w, [13, 14], q, out_base=13, out_count=2, crc=dict(par, src="out")); w, _ = load("m1553_rx", T1=96, BT=57, RTA=rta)
        rx.append(b.eng(c, w, in_base=0, crc=dict(par, src="in"))[1])
    for n, p in (("p", 13), ("n", 14)): b.net(n + "0", (0, p), pull=0); b.net(n + "1", (1, p), pull=0); b.net("r" + n, (0, p - 13), (1, p - 13), pull=0)
    b.model(lambda c, lv: {"rp": lv["p0"] | lv["p1"], "rn": lv["n0"] | lv["n1"]}); b.run(80 * US); b.hosts[0].q[0].append(word(cmd(5, 1, 7, 1), 1, 1)); b.run(80 * US)
    want = [(cmd(5, 0, 3, 1), 1), (0xBEEF, 0), (st, 1), (cmd(5, 1, 7, 1), 1), (st, 1), (0x1111, 0)]
    assert [(x >> 3, x >> 1 & 1) for x in rx[0]] == want and not any(x & 1 for x in rx[0]), [hex(x) for x in rx[0]]

@test
def sd():
    """SD host against a second chip as the card: one command with a 32-bit tail and one short data block with CRC-16"""
    b = Board(); A, B = b.chip(), b.chip(); D, NW = 5, 2; w, l = load("sd_host", D=D, NW=NW); C = lambda e, a=0: rev32(l[e] | a << 7); data = bytes_(4 * NW, 9)
    c16 = crc_bits([(x >> (7 - i)) & 1 for x in data for i in range(8)], 0x1021, 16)
    q = [C("speed", 128), C("clocks", 15), C("speed", 0), C("cmd", 1), 0x48000001, 0xAA870000, C("rblock", 9)]
    _, ra = b.eng(A, w, [13, 14, 15], q, in_base=0, out_base=13, set_base=13, set_count=2, side_base=15, side_count=1, rev_pull=True, autopull=(32, True), crc=dict(width=16, poly=0x1021, init=0, src="in"), init_val={13: 1, 14: 1})
    w, _ = load("sd_card"); _, rb = b.eng(B, w, [5], in_base=0, out_base=5, set_base=5, side_base=5, side_count=1, side_roles=[1, 0, 0, 0, 0], rev_pull=True, autopush=(8, False), evA=rel(2, "rise"))
    for n, p, t in (("mosi", 13, 0), ("cs", 14, 2), ("sck", 15, 1)): b.net(n, (A, p), (B, t))
    b.net("miso", (B, 5), (A, 0)); hb = b.hosts[1]
    b.run(9000, until=lambda: len(rb) >= 6); hb.q[0] += [x << 24 for x in [0xFF, 1, 0, 0, 1, 0xAA]]; b.run(1500, until=lambda: len(ra) >= 2); hb.q[0] += [x << 24 for x in [0xFF, 0xFE] + data + [c16 >> 8, c16 & 255]]; b.run(5000, until=lambda: len(ra) >= 3 + NW)
    assert [x & 255 for x in rb[:6]] == [0x48, 0, 0, 1, 0xAA, 0x87] and ra == [1, 0x1AA] + [int.from_bytes(bytes(data[4 * i:4 * i + 4]), "big") for i in range(NW)] + [0], (ra, rb)

@test
def eth10():
    body = bytes(range(20)); fr = b"\x55" * 3 + b"\xd5" + body + zlib.crc32(body).to_bytes(4, "little"); bs = [(x >> i) & 1 for x in fr for i in range(8)]
    enc = [sum(x << 2 * i | (1 - x) << (2 * i + 1) for i, x in enumerate(bs[k:k + 16])) for k in range(0, len(bs), 16)]
    b = Board(); A, B = b.chip(), b.chip(); w, l = load("eth10_tx", NLP=20, IFG=200); e, _ = b.eng(A, w, [13, 14], out_base=13, out_count=2, set_base=13, set_count=2, paired=True)
    w, l2 = load("eth10_rx", T=8); _, rx = b.eng(B, w, in_base=0, autopush=(32, False), rev_push=True, wrap=(l2["w0"], l2["eop"] - 1))
    b.net("p", (A, 13), (B, 0)); b.net("n", (A, 14)); b.run(1500)
    for i, v in enumerate(enc + [0]): e.mem[64 + i] = v
    b.hosts[0].q[0].append(len(enc) - 1); b.run(len(bs) * 6 + 700); k = rx.index(len(bs)); full = len(bs) // 32; got = rx[k - full - (1 if rx[k - 1] == 0 or len(bs) % 32 else 0):]
    want = [int.from_bytes(fr[4 * i:4 * i + 4], "little") for i in range(full)]; assert any(rx[i:i + full] == want for i in range(len(rx))), ([hex(x) for x in rx], [hex(x) for x in want])

@test
def gateway():
    text = list(b"Hi JS"); b = Board(); c = b.chip(); w0, _ = load("link_uart_rx"); w1, l1 = load("link_xform"); w2, l2 = load("spi_ctrl", D=2); w3, _ = load("link_sum"); B = b.chip()
    _, mon = b.eng(c, w0, in_base=0, div=7.5, rev_push=True); b.eng(c, w1, wrap=(l1["loop"], len(w1) - 1), rev_push=True)
    b.eng(c, w2, [13, 14, 15], in_base=1, out_base=13, set_base=15, side_base=14, side_count=1, rev_pull=True, autopull=(8, True), autopush=(8, True), wrap=(l2["loop"], len(w2) - 1), init_val={15: 1})
    _, chk = b.eng(c, w3); w, l = load("spi_tgt")
    _, rb = b.eng(B, w, [5], [], in_base=0, out_base=5, set_base=5, rev_pull=True, autopull=(8, False), autopush=(8, False), side_base=5, side_count=1, side_roles=[1, 0, 0, 0, 0], wrap=(l["bit"], l["desel"] - 1), evA=rel(2, "rise"))
    for n, p, q in (("mosi", 13, 0), ("sck", 14, 1), ("cs", 15, 2)): b.net(n, (c, p), (B, q))
    b.net("miso", (B, 5), (c, 1)); b.net("rx", (c, 0)); wave = [1] * 300 + [v for x in text for y in [0] + [(x >> i) & 1 for i in range(8)] + [1] for v in [y] * 60]
    b.model(lambda k, lv: {"rx": wave[k] if k < len(wave) else 1}); b.run(len(wave) + 700); s = 0; sums = [s := (s + (x ^ 32)) & 255 for x in text]
    assert rb == [x ^ 32 for x in text] and [x >> 24 for x in mon] == text and [x >> 24 for x in chk] == sums, (rb, mon, chk)

@test
def flags():
    b = Board(); c = b.chip(); w, l = load("flag_sync"); b.eng(c, w, [13], set_base=13); w2 = assemble(f" jmp {l['follower'] + 1}")[0]
    img = [w2[0]] + assemble(SRC["flag_sync"].replace("leader:", " nop\nleader:"))[0][1:]; b.eng(c, img, [14], set_base=14); b.net("a", (c, 13)); b.net("b", (c, 14)); b.run(60); assert b.level == {"a": 1, "b": 1} and b.chips[0].sh.flags == 0

@test
def tables():
    code = [30, 9, 20, 21, 10, 11, 14, 15, 18, 19, 22, 23, 26, 27, 28, 29]; b = Board(); w, l = load("table_4b5b"); _, rx = b.eng(b.chip(), w, q=range(16), wrap=(0, l["tbl"] - 1)); b.run(300); assert rx == code
    v = bytes_(30, 5); b = Board(); w, _ = load("table_hist"); e, rx = b.eng(b.chip(), w, q=v + [1 << 31], paired=True)
    for a in range(64, 80): e.mem[a] = 0
    b.run(900); assert rx == [sum(x >> 4 == k for x in v) for k in range(16)]

@test
def codecs():
    out = []; fr = [[0xC0, 1, 0xDB], [5, 0xC0]]; want = [0xDB, 0xDC, 1, 0xDB, 0xDD, 0xC0, 5, 0xDB, 0xDC, 0xC0]; b = Board(); w, _ = load("slip_enc"); _, rx = b.eng(b.chip(), w, q=sum((f + [1 << 31] for f in fr), [])); b.run(400); assert rx == want
    b = Board(); w, _ = load("crc_tx"); fr = [[2, 0x1C, 0xB8, 1, 0, 0, 0], [0x31]]     # Maxim application note 27: CRC 0xA2
    _, rx = b.eng(b.chip(), w, range(13, 21), sum(([len(f) - 1] + f for f in fr), []), out_base=13, out_count=8, crc=dict(width=8, poly=0x8C, init=0, reflect=True, src="out")); b.run(500); assert rx[0] == 0xA2 and len(rx) == 2, rx
    D = 7; b = Board(); w, _ = load("tpi_tx", D=D); data = bytes_(4, 6); b.eng(b.chip(), w, [13, 14], data, out_base=13, set_base=13, side_base=14, side_count=1, init_val={13: 1}, crc=dict(width=1, poly=1, init=0, src="out"))
    b.net("d", (0, 13)); b.net("c", (0, 14)); bits, p = [], [0]
    def smp(c, lv):
        if lv["c"] and not p[0] and (bits and len(bits) % 12 or not lv["d"]): bits.append(lv["d"])
        p[0] = lv["c"]
    b.model(smp); b.run(4 * 14 * 16 + 200); f = [bits[i:i + 12] for i in range(0, 48, 12)]
    assert [sum(x << i for i, x in enumerate(g[1:9])) for g in f] == data and all(g[9] == bin(d).count("1") & 1 and g[10:] == [1, 1] for g, d in zip(f, data)), f

@test
def usb_ls():
    for pl in ([0xC3, 0x5A, 0x81], [0x4B, 0xFF, 0xFF, 0x7F], [0xD2, 0xFC]):
        bs = [(x >> i) & 1 for x in [0x80] + pl for i in range(8)]; b = Board(); w, _ = load("usb_ls_tx")
        b.eng(b.chip(), w, [13, 14], host_bits(bs), out_base=13, out_count=2, set_base=13, set_count=2, div=4, autopull=(32, True), init_val={13: 0, 14: 1}); b.net("p", (0, 13)); b.net("n", (0, 14)); lv_ = []; t0 = []
        def smp(c, lv):
            if not t0 and lv["p"] and not lv["n"]: t0.append(c)
            if t0 and (c - t0[0]) % 40 == 20: lv_.append((lv["p"], lv["n"]))
        b.model(smp); b.run(len(bs) * 52 + 300); out, ones, prev = [], 0, (0, 1)
        for x in lv_:
            if x == (0, 0): break
            y = int(x == prev); prev = x
            if ones == 6: assert y == 0; ones = 0; continue
            out.append(y); ones = ones + 1 if y else 0
        assert out == bs

@test
def timestamps():
    for div in (1, 7.3, 37.5):
        t = [100 + 317 * i + i * i for i in range(12)]; b = Board(); w, _ = load("timestamp"); _, rx = b.eng(b.chip(), w, in_base=0, div=div); b.net("p", (0, 0)); b.model(lambda c, lv: {"p": sum(x <= c for x in t) & 1}); b.run(t[-1] + 300)
        assert len({a - r for a, r in zip(rx, t[::2])}) == 1 and len(rx) == 6

@test
def blind():
    b = Board(); w, l = load("hdq"); W = lambda c, x=0: l[c] | x << 7; _, rx = b.eng(b.chip(), w, [5], [W("brk"), W("wr", 0x90), W("rd", 2)], in_base=5, out_base=5, set_base=5, rev_push=True, div=12, od=32, init_val={5: 1})   # 5 x real time
    b.net("dq", (0, 5)); st = dict(p=1, t=0, b=[], tx=[], me=0); U = 12
    def gauge(c, lv):
        v = lv["dq"]; s = st
        if s["p"] and not v and not s["me"]: s["t"] = c
        if v and not s["p"] and not s["me"]:
            low = (c - s["t"]) / U; s["b"] = [] if low > 190 else s["b"] + [int(low < 50)]
            if len(s["b"]) == 16:
                s["cmd"] = s["b"]
                for i in range(8): t = c + (300 + 200 * i) * U; s["tx"].append((t, t + (40 if 0x5C >> i & 1 else 110) * U))
        s["p"] = v; s["me"] = any(a <= c < z for a, z in s["tx"]); return {"dq": 0 if s["me"] else None}
    b.model(gauge); b.run(12 * 6200); assert [x >> 24 for x in rx] == [0x5C] and sum(x << i for i, x in enumerate(st["cmd"])) == 0x90 | 2 << 8, (rx, st["b"])
    msgs = [0x1B4, 0xE27]; ev, t = [], 3000; K = 166.67                                                  # RC-MM, 10 x real time
    for m in msgs:
        ev += [(t, 0), (t + 15 * K, 1)]; t += 25 * K
        for k in range(5, -1, -1): ev += [(t, 0), (t + 6 * K, 1)]; t += (6 + [10, 16, 22, 28][m >> 2 * k & 3]) * K
        ev += [(t, 0), (t + 6 * K, 1)]; t += 200 * K
    b = Board(); w, _ = load("rcmm", T0=100); _, rx = b.eng(b.chip(), w, in_base=0, div=K); b.net("ir", (0, 0)); b.model(lambda c, lv: {"ir": [v for a, v in [(0, 1)] + ev if a <= c][-1]}); b.run(t); assert [x & 0xFFF for x in rx] == msgs, rx
    H = 10; b = Board(); w, l = load("unio", H=H, HDR=5, SB=60); fr = [(0x55, 1), (0xA0, 1), (0x6C, 0)]; _, rx = b.eng(b.chip(), w, [5], [x << 24 | m << 23 for x, m in fr], in_base=5, out_base=5, set_base=5, rev_push=True, div=6, autopush=(2, False), init_val={5: 1}, init_dir={5: 1}, wrap=(l["bit"], len(w) - 1))
    b.net("io", (0, 5)); TE = 2 * H * 6; s2 = dict(t0=None, p=1, got=[])
    def slave(c, lv):
        if s2["t0"] is None and lv["io"] and not s2["p"]: s2["t0"] = c
        s2["p"] = lv["io"]
        if s2["t0"] is None: return
        slot, ph = divmod(c - s2["t0"], TE)
        if slot < 30 and slot % 10 != 9 and ph == 3 * TE // 4: s2["got"].append(lv["io"])
        if slot in (19, 29): return {"io": int(ph >= TE // 2)}
    b.model(slave); b.run(60 * 6 + 32 * TE + 200); assert [int("".join(map(str, s2["got"][i:i + 9])), 2) for i in (0, 9, 18)] == [x << 1 | m for x, m in fr] and [x >> 30 for x in rx] == [3, 2, 2], (s2, rx)

if __name__ == "__main__":
    a = sys.argv[1:]
    if "iss" in a: a.remove("iss"); Board.cosim = False
    bad = 0; t00 = time.time()
    for n in a or T:
        t0 = time.time(); clk = 0
        try: T[n](); r = "PASS"
        except Exception as e: r = f"FAIL {type(e).__name__}: {str(e)[:600]}"; bad += 1
        print(f"{n:11s} {r}  {time.time() - t0:.1f} s", flush=True)
    if not a: print("programs not exercised:", sorted(set(SRC) - USED) or "none")
    print("FAILURES:", bad, f"{time.time() - t00:.0f} s")
