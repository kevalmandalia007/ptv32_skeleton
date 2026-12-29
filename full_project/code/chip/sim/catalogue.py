"""Protocols of the catalogue that had no test of their own, one by one on the final chip: the programs run on the RTL of the real top level behind a host on four
wires, in lock-step with the whole-chip simulator; the partner of every protocol is a signal model in Python, written from the protocol notes.
    catalogue.py [iss] [ID ...]      iss: plain simulator only (quick, for writing programs)          T(ID) without a model of its own: see DONE"""
import os, re, sys, random, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", ".."); sys.path[:0] = [HERE, os.path.join(ROOT, "sim"), os.path.join(ROOT, "host", "sim")]
import board; _run, _step = board.Board.run, board.Board.step
import cosim, lockhost, protocols, ptv
from board import Board, SRC, load, rel, rev8, rev32
from ptv import assemble
from regress import crc_bits, can_frame
from risk import Wave, levels, bitsof, msb, val
C = {}; NOTE = {}; SCALE = []
def cat(ids, note=""):
    def d(f):
        for i in ids if isinstance(ids, tuple) else (ids,): C[i] = f; NOTE[i] = note
        return f
    return d
ANY = 1 | 2 << 7                                        # event: any edge of IN pin0
def G(name, S="!pin0", I="pin0", H="pin1", L="!pin1", **par):
    t = SRC[name]
    for k, v in (("@S", S), ("@I", I), ("@H", H), ("@L", L)): t = t.replace(k, v)
    return assemble(t, par)[:2]
bits_of = lambda bs: sum(b << i for i, b in enumerate(bs))
def pack(bs, n=32): return [bits_of(bs[k:k + n]) for k in range(0, len(bs), n)]
def at(t, fn):                                          # model that watches levels with the time
    return lambda c, lv: fn(c, lv)
class Edges:
    """records the edges of a net: [(clock, level)]"""
    def __init__(s, b, net): s.e = []; s.p = None; s.n = net; b.model(s)
    def __call__(s, c, lv):
        if lv[s.n] != s.p: s.p = lv[s.n]; s.e.append((c, s.p))
    def steps(s): return [(lv, t2 - t) for (t, lv), (t2, _) in zip(s.e, s.e[1:])]

# ============================================================ F2 and the async part of F4: atx + arx against a UART model with its own clock
def ch(v, bits=8, par="N", stops=1): d = [v >> i & 1 for i in range(bits)]; return [0] + d + ([] if par == "N" else [sum(d) & 1 ^ (par == "O")]) + [1] * stops
def tx_words(raws, inv=0): return [len(r) - 1 | bits_of([x ^ inv for x in r]) << 5 for r in raws]
class Peer:
    """receives characters from net a, hands every frame (silence of gap bits) to react(list of raw characters, breaks as [0]); plays the answer on net z"""
    def __init__(s, b, a, z, T, n, react=None, inv=0, gap=3.0, od=False, delay=5.0): s.a, s.z, s.T, s.n, s.react, s.inv, s.gap, s.od, s.delay = a, z, T, n, react, inv, gap, od, delay; s.cur = None; s.fr = []; s.last = None; s.q = []; s.all = []; s.out = 1; b.model(s)
    def play(s, c, raws):
        t = c + s.delay * s.T
        for r in raws:
            for x in r: s.q.append((t, x)); t += s.T
        s.q.append((t, 1))
    def __call__(s, c, lv):
        me = bool(s.q); v = lv[s.a] ^ s.inv
        while s.q and s.q[0][0] <= c: s.out = s.q.pop(0)[1]
        if not me or not s.od:
            if s.cur is None and v == 0 and s.prev == 1: s.cur = [c, []]
            if s.cur and c >= s.cur[0] + (len(s.cur[1]) + .5) * s.T:
                s.cur[1].append(v)
                if len(s.cur[1]) == s.n: s.fr.append(s.cur[1] if any(s.cur[1]) else [0]); s.all.append(s.fr[-1]); s.wait = not v; s.cur = None; s.last = c
            if s.last and (v == 0 or s.cur): s.last = c
            if s.last and c - s.last > s.gap * s.T:
                s.last = None; f, s.fr = s.fr, []; r = s.react(f) if s.react else None
                if r: s.play(c, r)
        s.prev = v; return {s.z: (None if s.od and s.out else s.out ^ s.inv)} if s.z else None
    prev = 1; wait = False
def uart(baud, fmt, tx=(), reply=None, wire="duplex", inv=0, gap=3.0, scale=1, ppm=5000, first=None, extra=0, react=None, delay=5.0, rx_only=None):
    """tx: list of raw characters from the chip; reply: raw characters the peer answers. Returns after checking both directions."""
    SCALE.append(scale); bits, par, stops = fmt; n = 1 + bits + (par != "N") + stops; T = 60e6 / baud / scale; Tp = T * (1 + ppm * 1e-6); b = Board(); A = b.chip(); div = T / 16; NB = n - stops; act = "pin0" if inv else "!pin0"; idle = "!pin0" if inv else "pin0"
    od = wire == "od"; tp = 5 if od else 13; w, _ = G("atx"); b.eng(A, w, [tp] + ([] if od else [14]), tx_words(tx, inv), out_base=tp, side_base=14, side_count=0 if od else 1, div=div, init_val={tp: 1 ^ inv}, od=32 if od else 0)
    w, l = G("arx", S=act, I=idle, NB=NB, GAP=int(16 * gap)); _, rx = b.eng(A, w, [], in_base=5 if od else 0, div=div)
    if od: b.net("bus", (A, 5)); P = Peer(b, "bus", "bus", Tp, n, react or (lambda f: reply), 0, gap, True, delay)
    else:
        b.net("tx", (A, 13), pull=1 ^ inv); b.net("de", (A, 14)); b.net("rx", (A, 0), pull=1 ^ inv); P = Peer(b, "tx", "rx", Tp, n, react or (lambda f: reply), inv, gap, False, delay); clash = []
        if wire == "de": b.model(lambda c, lv: clash.append(c) if lv["de"] and P.q and P.q[0][0] <= c else None)
    if rx_only: P.play(100, rx_only)
    total = sum(len(r) for r in list(tx) + list(reply or []) + list(rx_only or [])); b.run((total + 60 + extra + delay + gap * 3) * Tp + 600)
    words = [x for x in rx]; got = [msb(x, NB) for x in words if x != 0xFFFFFFFF]; gaps = words.count(0xFFFFFFFF)
    if inv: got = [[1 - y for y in x] for x in got]
    want = [r[1:NB + 1] if any(r) else [0] * NB for r in (list(tx) if od else []) + list(reply or []) + list(rx_only or [])]
    assert P.all == [list(r) if any(r[:n]) else [0] for r in (x[:n] for x in tx)] or first == "break", ("peer", P.all[:4], list(tx)[:4]); assert got == want, ("chip", got[:6], want[:6]); assert gaps >= 1, "no frame end seen"
    if wire == "de": assert not clash, "driver still on when the answer came"
    return P, got
raws = lambda data, *f: [ch(v, *f) for v in data]
def crc16(d, poly=0xA001, c=0xFFFF):
    for x in d:
        c ^= x
        for _ in range(8): c = c >> 1 ^ (poly if c & 1 else 0)
    return c
le = lambda v: [v & 255, v >> 8]
@cat(17)
def nmea(): s = "GPZDA,172809.00,28,12,2026,00,00"; x = 0; [x := x ^ ord(k) for k in s]; t = f"${s}*{x:02X}\r\n"; _, g = uart(115200, (8, "N", 1), rx_only=raws(t.encode())); assert bytes(bits_of(c[:8]) for c in g).decode() == t; uart(4800, (8, "N", 1), rx_only=raws(t.encode()[:6]), scale=20)
@cat(18)
def tod(): m = [0x43, 0x4D, 1, 0x20, 0, 4, 0x12, 0x34, 0x56, 0x78]; m.append(sum(m[2:]) & 255); uart(115200, (8, "N", 1), raws(m), raws(m[::-1])); uart(9600, (8, "N", 1), rx_only=raws(m), scale=10)
@cat(51, "NRZ (UART) encoding at 2 Mbit/s")
def swo(): uart(2e6, (8, "N", 1), rx_only=raws([0x01, 0x41, 0x03, 0xDE, 0xAD, 0xBE, 0xEF, 0x70]), ppm=2000)
@cat(64)
def rs232(): uart(115200, (8, "N", 1), raws(b"AT\r"), raws(b"OK\r\n")); uart(19200, (7, "E", 1), raws(b"hi", 7, "E"), raws(b"yo", 7, "E"), scale=5)
@cat(65)
def rs422(): uart(1e6, (8, "N", 1), raws([1, 2, 0xFF, 0]), raws([0x55, 0xAA, 9]))
@cat(66)
def rs485(): uart(1e6, (8, "N", 1), raws([1, 2, 0xFF, 0]), raws([0x55, 0xAA, 9]), wire="de"); uart(9600, (8, "O", 1), raws([7, 8], 8, "O"), raws([9], 8, "O"), wire="de", scale=10)
@cat(67)
def lin():
    pid = lambda i: i | ((i ^ i >> 1 ^ i >> 2 ^ i >> 4) & 1) << 6 | (~(i >> 1 ^ i >> 3 ^ i >> 4 ^ i >> 5) & 1) << 7; d = [0x12, 0x9A, 0x40]; c = pid(0x23)
    for x in d: c += x; c = (c & 255) + (c >> 8)
    uart(19200, (8, "N", 1), [[0] * 13 + [1]] + raws([0x55, pid(0x23)]), raws(d + [255 - c]), wire="od", scale=5, first="break", ppm=10000)
@cat(68)
def dmx(): slots = [0] + [random.Random(5).randrange(256) for _ in range(24)]; uart(250e3, (8, "N", 2), [[0] * 23 + [1] * 3] + raws(slots, 8, "N", 2), raws([0xCC, 1, 24, 0x7F], 8, "N", 2), wire="de", first="break", gap=8, delay=44)
@cat(69)
def midi(): uart(31250, (8, "N", 1), raws([0x90, 60, 100, 64, 101]), raws([0x80, 60, 0]), scale=4)
@cat(70)
def modbus():
    q = [0x11, 3, 0, 0x6B, 0, 3]; a = [0x11, 3, 6, 2, 0x2B, 0, 0, 0, 0x64]; q += le(crc16(q)); a += le(crc16(a)); assert q[-2:] == [0x76, 0x87]
    uart(115200, (8, "E", 1), raws(q, 8, "E"), raws(a, 8, "E"), wire="de", gap=38.5, delay=40); uart(9600, (8, "E", 1), raws(q[:3], 8, "E"), raws(a[:3], 8, "E"), wire="de", gap=38.5, delay=40, scale=10)
@cat(71)
def modbus_ascii(): f = lambda d: (":" + "".join("%02X" % x for x in d + [-sum(d) & 255]) + "\r\n").encode(); uart(19200, (7, "E", 1), raws(f([0x11, 3, 0]), 7, "E"), raws(f([0x11, 3, 6, 2]), 7, "E"), wire="de", scale=5)
@cat(72)
def mstp():
    def hcrc(d):
        c = 0xFF
        for x in d: v = c ^ x; v ^= v << 1 ^ v << 2 ^ v << 3 ^ v << 4 ^ v << 5 ^ v << 6 ^ v << 7; c = v & 0xFE ^ v >> 8 & 1
        return ~c & 255
    f = lambda t, d, s: [0x55, 0xFF, t, d, s, 0, 0, hcrc([t, d, s, 0, 0])]; assert hcrc([0, 0x10, 5, 0, 0]) == 0x8C; uart(76800, (8, "N", 1), raws(f(0, 0x10, 5)), raws(f(1, 5, 0x10)), wire="de", gap=20, delay=40)
@cat(73)
def osdp(): c = lambda d: d + list(reversed(divmod(int("".join(map(str, crc_bits([x >> 7 - i & 1 for x in d for i in range(8)], 0x1021, 16, 0x1D0F) and [])) or "0", 2) or crc_bits([x >> 7 - i & 1 for x in d for i in range(8)], 0x1021, 16, 0x1D0F), 256))); uart(9600, (8, "N", 1), raws([0xFF] + c([0x53, 0, 8, 0, 4, 0x60])), raws(c([0x53, 0x80, 8, 0, 4, 0x40])), wire="de", scale=10, gap=20, delay=30)
@cat(76)
def sbus(): f = [0x0F] + [random.Random(7).randrange(256) for _ in range(22)] + [0, 0]; uart(100e3, (8, "E", 2), rx_only=raws(f, 8, "E", 2), inv=1, gap=20)
@cat(81)
def mbus(): uart(2400, (8, "E", 1), raws([0x10, 0x5B, 1, 0x5C, 0x16], 8, "E"), raws([0x68, 3, 3, 0x68, 8, 1, 0x72, 0x7B, 0x16], 8, "E"), scale=50, gap=11, delay=12)
@cat(82)
def hart(): x = lambda d: d + [__import__("functools").reduce(lambda a, y: a ^ y, d)]; uart(1200, (8, "O", 1), raws([0xFF] * 5 + x([2, 0x80, 0, 0]), 8, "O"), raws([0xFF] * 5 + x([6, 0x80, 0, 2, 0, 0]), 8, "O"), wire="de", scale=100, gap=20, delay=24)
@cat(83)
def iolink(): uart(230400, (8, "E", 1), raws([0xA2, 0x1F], 8, "E"), raws([0x2C], 8, "E"), wire="de", ppm=8000, gap=1.5, delay=2.5)
@cat(84)
def profibus(): fcs = lambda d: sum(d) & 255; uart(1.5e6, (8, "E", 1), raws([0x10, 5, 2, 0x49, fcs([5, 2, 0x49]), 0x16], 8, "E"), raws([0x10, 2, 5, 0, fcs([2, 5, 0]), 0x16], 8, "E"), wire="de", ppm=3000, gap=8, delay=12)
@cat(85)
def ppp():
    def f(d): d = d + le(crc16(d, 0x8408) ^ 0xFFFF); return [0x7E] + [y for x in d for y in ([0x7D, x ^ 32] if x in (0x7E, 0x7D) or x < 32 else [x])] + [0x7E]
    uart(115200, (8, "N", 1), raws(f([0xFF, 3, 0xC0, 0x21, 1, 1, 0, 4])), raws(f([0xFF, 3, 0xC0, 0x21, 2, 1, 0, 4])))
@cat(114)
def tformat():
    cf = 0x1A; d = [0x1A, 0, 0x56, 0x34, 0x12, 0x17, 0x78, 0, 0, 0]; c = 0
    for x in d: c ^= x
    uart(2.5e6, (8, "N", 1), raws([cf]), raws(d + [c]), wire="de", ppm=2000, gap=3, delay=7.5)
@cat(54)
def updi(): uart(225e3, (8, "E", 2), [[0] * 26 + [1]] + raws([0x55, 0x80], 8, "E", 2), raws([0x30], 8, "E", 2), wire="od", first="break", gap=4, delay=6)
@cat(56)
def debugwire(): uart(62500, (8, "N", 1), [[0] * 26 + [1]] + raws([0xF3]), raws([0x95, 0x0F]), wire="od", first="break", scale=2, ppm=10000)
@cat(77)
def sdi12(): uart(1200, (7, "E", 1), [[0] * 15 + [1] * 10] + raws(b"0M!", 7, "E"), raws(b"00013\r\n", 7, "E"), wire="od", scale=100, first="break", gap=12, delay=14)
@cat(79, "25 times faster; fast init pattern, request, answer")
def kline(): uart(10400, (8, "N", 1), [[0] * 26] * 10 + [[1] * 26] * 10 + raws([0xC1, 0x33, 0xF1, 0x81, 0x66]), raws([0x83, 0xF1, 0x11, 0xC1, 0xEF, 0x8F, 0xC4]), wire="od", scale=25, first="kline", gap=30, delay=32) if 0 else kline2()
def kline2():
    T = 60e6 / 10400 / 25; b = Board(); A = b.chip(); w, _ = G("atx"); q = raws([0xC1, 0x33, 0xF1, 0x81, 0x66]); a = raws([0x83, 0xF1, 0x11, 0xC1, 0xEF, 0x8F, 0xC4]); b.eng(A, w, [5], tx_words([[0] * 26] * 10 + [[1] * 26] * 10 + q), out_base=5, side_count=0, div=T / 16, init_val={5: 1}, od=32)
    w, _ = G("arx", NB=9, GAP=400); _, rx = b.eng(A, w, in_base=5, div=T / 16); b.net("k", (A, 5)); ed = Edges(b, "k"); st = dict(P=None)
    def ecu(c, lv):                                      # wakes up on the fast init pattern only
        if st["P"] is None and len(ed.e) >= 3: lo, hi = ed.steps()[1][1], ed.steps()[2][1] if len(ed.steps()) > 2 else 0; st["P"] = Peer(b, "k", "k", T * 1.005, 10, lambda f: a if f == q else None, 0, 30, True, 32) if hi and abs(lo / T - 260) < 13 and abs(hi / T - 260) < 13 else None; b.models.remove(st["P"]) if st["P"] else None
        if st["P"] and c > ed.steps()[2][1]: return st["P"](c, lv)
    b.model(ecu); w0 = 600 * T; b.run(w0 + 260 * T); got = [msb(x, 9) for x in rx if x != 0xFFFFFFFF]; assert got[-len(a):] == [r[1:10] for r in a], (got, ed.steps()[:4])
@cat(75, "card clock 3.57 MHz real, bits 20 times faster; ATR, command, answer")
def iso7816():
    """card clock from one engine, half duplex on one line from two others; TS and an ATR, then a command with a NAK (error signal) from the card"""
    etu = 372; ck = 60 / 3.57; b = Board(); A = b.chip(); w, _ = G("toggle"); b.eng(A, w, [13], set_base=13, div=ck / 2); T = etu * ck; sc = 20; T /= sc; atr = raws([0x3B, 0x90, 0x11, 0], 8, "E", 2); cmd = raws([0, 0xA4, 0, 0, 2], 8, "E", 2)
    w, _ = G("atx"); b.eng(A, w, [5], [], out_base=5, side_count=0, div=T / 16, init_val={5: 1}, od=32); w, _ = G("arx", NB=10, GAP=16 * 12); _, rx = b.eng(A, w, in_base=5, div=T / 16); b.net("io", (A, 5)); b.net("clk", (A, 13)); P = Peer(b, "io", "io", T * 1.004, 12, lambda f: raws([0xA4, 0x90, 0], 8, "E", 2), 0, 12, True, 16); P.play(200, atr); ed = Edges(b, "clk")
    b.run(70 * T, lambda: False); b.hosts[0].q[1] += tx_words(cmd); b.run(170 * T); got = [msb(x, 10) for x in rx if x != 0xFFFFFFFF]; want = [r[1:11] for r in atr + cmd + raws([0xA4, 0x90, 0], 8, "E", 2)]; assert got == want, (len(got), len(want), got[:5]); f = 60 * (len(ed.e) - 1) / 2 / (ed.e[-1][0] - ed.e[0][0]); assert abs(f - 3.57) < .01, f
@cat(78, "10 times faster; two nodes start together, both outcomes")
def j1708():
    """two nodes start together: the lower message ID wins, the loser sees it in its echo"""
    T = 60e6 / 9600 / 10
    for mine, other, win in ((0x80, 0xAC, True), (0xAC, 0x80, False)):
        b = Board(); A = b.chip(); w, _ = G("atx"); b.eng(A, w, [5], tx_words([[1] * 12] + raws([mine])), out_base=5, side_count=0, div=T / 16, init_val={5: 1}, od=32); w, _ = G("arx", NB=9, GAP=16 * 12); _, rx = b.eng(A, w, in_base=5, div=T / 16); b.net("bus", (A, 5)); ed = Edges(b, "bus"); P = Peer(b, "bus", "bus", T, 10, None, 0, 12, True, 0)
        def node(c, lv):
            if not P.q and P.out and len(ed.e) == 2 and not getattr(P, "go", 0): P.go = 1; P.play(c, raws([other]))
        b.model(node); b.run(60 * T); got = [x >> 1 for x in rx if x != 0xFFFFFFFF]; assert (rev8(got[0]) == mine) == win and rev8(got[0]) == (mine & other), (got, mine, other)
def pulse_async(baud, P_, data, fmt, scale=1, pol=1, wid=None):
    """IrDA SIR / KNX: independent decoder looks for pulses in bit windows"""
    T = 60e6 / baud / scale; b = Board(); A = b.chip(); w, _ = G("sirtx", P=P_, V=pol); r = raws(data, *fmt); b.eng(A, w, [13], tx_words(r), out_base=13, set_base=13, div=T / 16, init_val={13: 1 - pol}); n = len(r[0]); w, _ = G("sirrx", NB=n - 1); _, rx = b.eng(A, w, in_base=0, div=T / 16, evA=rel(0, "rise" if pol else "fall"))
    b.net("tx", (A, 13), pull=1 - pol); b.net("rx", (A, 0), pull=1 - pol); ed = Edges(b, "tx"); ev = []; t = 300
    for c in raws(data[::-1], *fmt):
        for x in c:
            if not x: ev += [(t + 7 * T / 16, {"rx": pol}), (t + (7 + P_) * T / 16, {"rx": 1 - pol})]
            t += T * 1.005
        t += 2 * T
    b.model(Wave([(0, {"rx": 1 - pol})] + ev)); b.run(t + 40 * T); got = [msb(x, n - 1) for x in rx]; assert got == [c[1:] for c in raws(data[::-1], *fmt)], got
    up = [c for c, v in ed.e if v == pol][0 if ed.e[0][1] != pol else 1:]; w_ = [d for v, d in ed.steps() if v == pol]; out = []
    while up:
        t0 = up[0]; cur = [min((abs(u - t0 - k * T) for u in up), default=9e9) > T / 4 for k in range(n)]; out.append([int(x) for x in cur]); up = [u for u in up if u > t0 + (n - .5) * T]
    assert out == r, (out, r); assert all(abs(x - P_ * T / 16) < 3 for x in w_), w_[:4]
@cat(74)
def irda(): pulse_async(115200, 3, [0xC0, 0x55, 0x12, 0xC1], (8, "N", 1))
@cat(80, "10 times faster; logic side of the transceiver, 35 us pulse = 0")
def knx(): pulse_async(9600, 5, [0xBC, 0x11, 0x01, 0xCC], (8, "E", 1), scale=10)

# ============================================================ F3: I2C family against a register-file target
class I2c:
    """7-bit targets with 256 registers each, optional clock stretching, no-ACK (SCCB) and packet error code"""
    def __init__(s, b, regs, sda="sda", scl="scl", stretch=0, ack=True, pec=False, block=None): s.regs, s.a, s.k, s.st, s.ack, s.pec, s.block = regs, sda, scl, stretch, ack, pec, block or {}; s.p = (1, 1); s.on = 0; s.sda = s.hold = 0; s.ptr = 0; s.log = []; s.up = []; s.crc = 0; b.model(s)
    def feed(s, v): s.crc = pec8([v], s.crc)
    def __call__(s, c, lv):
        a, k = lv[s.a], lv[s.k]; pa, pk = s.p; s.p = (a, k)
        if k and pk and pa and not a: s.on = 1; s.n = 0; s.sh = 0; s.phase = "addr"; s.sda = 0; s.crc = s.crc if s.log and s.log[-1][0] == "w" and s.live else 0; s.live = 1; s.first = 1; return s.drive(c)
        if k and pk and not pa and a: s.on = s.live = 0; s.sda = 0; return s.drive(c)
        if not s.on: return s.drive(c)
        if k and not pk:
            s.up.append(c); s.n += 1
            if s.n <= 8 and s.phase != "read": s.sh = s.sh << 1 & 255 | a
            if s.n == 9 and s.phase == "read" and a: s.phase = "off"
        if not k and pk:
            if s.n == 8:
                s.hold = c + s.st
                if s.phase == "addr":
                    dev = s.sh >> 1; s.me = dev in s.regs; s.rd = s.sh & 1; s.sda = int(s.me and s.ack); s.dev = dev
                    if s.me: s.feed(s.sh)
                    s.log.append(("r" if s.rd else "w", dev))
                elif s.phase == "write" and s.me: s.sda = int(s.ack); s.take(s.sh); s.feed(s.sh)
                else: s.sda = 0
            elif s.n == 9:
                s.n = 0; s.sda = 0
                if s.phase == "addr": s.phase = "off" if not s.me else "read" if s.rd else "write"; s.idx = 0
                if s.phase == "read": s.load()
            if s.phase == "read" and s.n < 8: s.sda = int(not s.out >> 7 - s.n & 1)
        return s.drive(c)
    def take(s, v):
        if s.first: s.ptr = v; s.first = 0; s.cnt = 0
        else: s.regs[s.dev][s.ptr] = v; s.ptr = s.ptr + 1 & 255; s.cnt += 1
    def load(s):
        blk = s.block.get(s.ptr)
        if blk is not None: q = [len(blk)] + list(blk); s.out = q[s.idx] if s.idx < len(q) else s.crc if s.idx == len(q) else 255
        elif s.pec and s.idx == s.pec: s.out = s.crc
        else: s.out = s.regs[s.dev][s.ptr]; s.ptr = s.ptr + 1 & 255
        s.idx += 1; s.feed(s.out)
    def drive(s, c): return {s.a: 0 if s.sda else None, s.k: 0 if c < s.hold else None}
    live = 0
def pec8(d, c=0):
    for x in d:
        c ^= x
        for _ in range(8): c = (c << 1 ^ (7 if c & 128 else 0)) & 255
    return c
def i2c(khz, ops, regs, alert=False, **dev):
    """ops: ("w", dev, [bytes]) / ("r", dev, n) joined by repeated START; "p" = STOP. Returns the read bytes and ACK bits."""
    b = Board(); A = b.chip(); div = 60000 / khz / 16.9; w, l = assemble(SRC["i2c_ctrl"], dict(QL=4, QH=5, T=4000))[:2]; W = lambda c, d=0: l[c] | rev8(d) << 7; q = []; kind = []
    for o in ops:
        if o == "p": q.append(W("stop")); continue
        q += [W("start"), W("write", o[1] << 1 | (o[0] == "r"))]; kind.append("a")
        if o[0] == "w": q += [W("write", x) for x in o[2]]; kind += ["a"] * len(o[2])
        else: q += [l["read"] | (k == o[2] - 1) << 7 for k in range(o[2])]; kind += ["d"] * o[2]
    _, rx = b.eng(A, w, [5, 6], q, in_base=5, out_base=5, set_base=5, side_base=6, side_count=1, div=div, od=0x60, init_val={5: 1, 6: 1}); b.net("sda", (A, 5)); b.net("scl", (A, 6)); m = I2c(b, regs, **dev); b.run((len(kind) + 3) * 9 * 60000 / khz * 1.5 + 2000 + len(kind) * m.st)
    assert len(rx) == len(kind), (len(rx), len(kind)); per = min(y - x for x, y in zip(m.up, m.up[1:])); assert 60000 / per <= khz * 1.01, f"SCL {60000 / per:.0f} kHz"; assert dev.get("stretch") or 60000 / per > .7 * khz, f"only {60000 / per:.0f} kHz"
    return [x & 255 for x, k in zip(rx, kind) if k == "d"], [x & 1 for x, k in zip(rx, kind) if k == "a"], m
def regs(seed): r = random.Random(seed); return [r.randrange(256) for _ in range(256)]
@cat(28)
def sfp(): R = {0x50: regs(1), 0x51: regs(2)}; d, a, _ = i2c(400, [("w", 0x50, [20]), ("r", 0x50, 8), "p", ("w", 0x51, [96]), ("r", 0x51, 6), "p", ("w", 0x52, []), "p"], R); assert d == R[0x50][20:28] + R[0x51][96:102] and a == [0, 0, 0, 0, 0, 0, 1], a
@cat(29)
def qsfp(): R = {0x50: regs(3)}; d, a, m = i2c(400, [("w", 0x50, [127, 3]), "p", ("w", 0x50, [128]), ("r", 0x50, 12), "p"], R, stretch=300); assert d == R[0x50][128:140] and R[0x50][127] == 3 and not any(a)
@cat(30)
def cmis(): R = {0x50: regs(4)}; d, a, m = i2c(1000, [("w", 0x50, [126, 0, 0x10]), "p", ("w", 0x50, [128]), ("r", 0x50, 10), "p"], R); assert d == R[0x50][128:138] and R[0x50][127] == 0x10
@cat(35)
def fmplus(): R = {0x20: regs(5)}; d, a, m = i2c(1000, [("w", 0x20, [7, 1, 2, 3]), "p", ("w", 0x20, [7]), ("r", 0x20, 3), "p"], R); assert d == [1, 2, 3]
@cat(38)
def ddc(): e = regs(6); e[:8] = [0, 255, 255, 255, 255, 255, 255, 0]; e[127] = -sum(e[:127]) & 255; d, a, m = i2c(100, [("w", 0x50, [0]), ("r", 0x50, 128), "p"], {0x50: e}); assert sum(d) & 255 == 0 and d[:8] == [0] + [255] * 6 + [0]
@cat(39)
def sccb(): R = {0x21: regs(7)}; d, a, m = i2c(400, [("w", 0x21, [0x12, 0x80]), "p", ("w", 0x21, [0x0A]), "p", ("r", 0x21, 1), "p"], R, ack=False); assert R[0x21][0x12] == 0x80 and d == [R[0x21][0x0A]] and all(a)
@cat(32)
def smbus():
    R = {0x18: regs(8)}; w = [0x05, 0x34, 0x12]; w.append(pec8([0x30] + w)); d, a, m = i2c(100, [("w", 0x18, w), "p", ("w", 0x18, [0x05]), ("r", 0x18, 3), "p"], R, pec=2); assert d[:2] == [0x34, 0x12] and d[2] == pec8([0x30, 5, 0x31, 0x34, 0x12]) and not any(a), (d, hex(pec8([0x30, 5, 0x31, 0x34, 0x12])))
    b = Board(); A = b.chip(); w, l = assemble(SRC["i2c_ctrl"], dict(QL=4, QH=5, T=560))[:2]; b.eng(A, w, [5, 6], [l["start"], l["write"] | 0x18 << 7], in_base=5, out_base=5, set_base=5, side_base=6, side_count=1, div=15, od=0x60, init_val={5: 1, 6: 1}); b.net("sda", (A, 5)); b.net("scl", (A, 6)); st = {}      # clock held low: timeout (35 ms scaled 1:250)
    def stuck(c, lv):
        if not lv["scl"]: st.setdefault("t", c)
        return {"scl": 0 if "t" in st else None}
    b.model(stuck); w2, _ = G("edge_rx"); _, al = b.eng(A, w2, in_base=0, evA=rel(0, "fall")); b.net("alert", (A, 0)); b.model(lambda c, lv: {"alert": 0 if c > 500 else 1}); b.run(560 * 15 * 1.5 + 3000); assert (0, 1) in [i[:2] for i in b.chips[0].sh.irq] and len(al) == 1, (b.chips[0].sh.irq, al)
@cat(33)
def pmbus(): blk = [0x54, 0x49, 0x21, 0x60]; d, a, m = i2c(1000, [("w", 0x40, [0xAD]), ("r", 0x40, 6), "p"], {0x40: regs(9)}, block={0xAD: blk}); assert d == [4] + blk + [pec8([0x80, 0xAD, 0x81, 4] + blk)], d
@cat(34)
def ipmb():
    """two controllers: bus busy, then both start; the lower address wins"""
    msg = [0x20, 0x18, 0xC8, 0x81, 0x04, 0x01, 0x7A]
    for other, win in ((0x40, True), (0x10, False)):
        b = Board(); A = b.chip(); w, _ = G("i2c_multi", QL=4, QH=5, FREE=60); q = []; n = len(msg); bs = [y for i, x in enumerate(msg) for y in msb(x, 8) + [int(i < n - 1)]]; b.eng(A, w, [5, 6], pack(bs, 27), in_base=5, out_base=5, set_base=5, side_base=6, side_count=1, div=15, od=0x60, init_val={5: 1, 6: 1}, autopull=(27, True)); b.net("sda", (A, 5)); b.net("scl", (A, 6)); R = {0x10: [0] * 256, 0x20: [0] * 256, 0x08: [0] * 256}; m = I2c(b, R); ed = []; st = dict(p=(1, 1), i=-1, on=0, drv=None); ob = msb(other, 8)
        def rival(c, lv):                                # a second controller that joins the same START and backs off when it loses
            a, k = lv["sda"], lv["scl"]; pa, pk = st["p"]; st["p"] = (a, k)
            if k and pk and pa and not a and not st["on"]: st["on"] = 1; st["i"] = 0
            if st["on"] == 1:
                if not k and pk and st["i"] < 8: st["drv"] = None if ob[st["i"]] else 0; st["i"] += 1
                elif not k and pk: st["on"] = 2; st["drv"] = None
                if k and not pk and st["i"] and ob[st["i"] - 1] and not a: st["on"] = 2; st["drv"] = None
            return {"sda": st["drv"]}
        b.model(rival); b.run(60 * 15 + 9 * 8 * 620 + 3000); rx = b.hosts[0].rx[0]
        if win: assert rx and rx[-1] != 0xFFFFFFFF and R[0x10][0x18:0x18 + 5] == msg[2:7] and rx[-1] & 0x7F == 0, (rx, R[0x10][0x18:0x20])
        else: assert rx == [0xFFFFFFFF] and (0, 3) in [i[:2] for i in b.chips[0].sh.irq], (rx, b.chips[0].sh.irq)

@cat(37, "controller against an independent target, 4 MHz")
def i3c():
    DA = 11; odd = lambda v: 1 ^ bin(v).count("1") & 1; b = Board(); A = b.chip(); w, l = assemble(SRC["i3c_ctrl"], dict(Q=4, QO=9))[:2]; W = lambda e, v=0: l[e] | v << 7; q = [W("start"), W("addr", rev8(0xFC)), W("sr"), W("addr", rev8(DA << 1)), W("wbyte", rev8(0x5A) | odd(0x5A) << 8), W("wbyte", rev8(0xC3) | odd(0xC3) << 8), W("sr"), W("addr", rev8(DA << 1 | 1)), W("rbyte"), W("rbyte"), W("stop"), W("start"), W("addr", rev8(0x44)), W("stop")]
    _, rx = b.eng(A, w, [5, 13], q, in_base=5, out_base=5, set_base=5, side_base=13, side_count=1, init_val={5: 1, 13: 1}, od=32); b.net("sda", (A, 5)); b.net("scl", (A, 13)); s = dict(p=(1, 1), on=0, n=0, sh=0, ph="", drv=None, got=[], par=[], rd=[0x3C, 0xA5], k=0, late=[])
    def tgt(c, lv):
        a, k = lv["sda"], lv["scl"]; pa, pk = s["p"]; s["p"] = (a, k)
        if k and pk and pa and not a: s.update(on=1, n=0, sh=0, ph="addr", drv=None)
        elif k and pk and a and not pa: s.update(on=0, drv=None)
        elif s["on"] and k and not pk:
            s["n"] += 1
            if s["n"] <= 8: s["sh"] = (s["sh"] << 1 | a) & 255
            elif s["ph"] == "w": s["got"].append(s["sh"]); s["par"].append(a == odd(s["sh"]))
        elif s["on"] and not k and pk:
            if s["n"] == 8 and s["ph"] == "addr": s["me"] = s["sh"] in (0xFC, DA << 1, DA << 1 | 1); s["late"].append((c + 2, 0 if s["me"] else None))
            elif s["n"] == 9:
                s["n"] = 0; s["late"].append((c + 2, None))
                if s["ph"] == "addr": s["ph"] = "" if not s["me"] or s["sh"] == 0xFC else "r" if s["sh"] & 1 else "w"
            if s["ph"] == "r" and s["k"] < 2:
                v = s["rd"][s["k"]]
                if s["n"] < 8: s["late"].append((c + 2, v >> 7 - s["n"] & 1))
                else: s["k"] += 1; s["late"].append((c + 2, 1 if s["k"] < 2 else 0))
        while s["late"] and s["late"][0][0] <= c: s["drv"] = s["late"].pop(0)[1]
        return {"sda": s["drv"]}
    b.model(tgt); b.run(4200); assert [x & 511 for x in rx] == [0, 0, 0, 0x3C << 1 | 1, 0xA5 << 1, 1] and s["got"] == [0x5A, 0xC3] and all(s["par"]), ([hex(x) for x in rx], s["got"], s["par"])

# ============================================================ F1 and relatives: seq, qspi, oscan against devices with their own shift registers
def seq(b, ops, D, bidir=False, mode=0, R=1, idle=0xFFFF, div=1, NO=1, NI=1, M=1, H="pin1", L="!pin1", od=0, **cfg):
    """nets d0..d5 (d0 = data), clk, in, st. mode: SPI mode for wr and xf. idle: level of the lines before the first command"""
    A_, B_, E_ = [(0, 1, 0), (1, 0, 0), (1, 0, 1), (0, 1, 1)][mode]; A = b.chip(); w, l = G("seq", H=H, L=L, D=D, X=max(D - 3, 0), A=A_, B=B_, E=E_, R=R, NO=NO, NI=NI, M=M); q = []; base = 5 if bidir else 13
    for o in ops:
        k, v = o[0], o[1] if len(o) > 1 else 0
        if k == "l": q.append(l["lines"] | v << 7 | (o[2] if len(o) > 2 else 0) << 13)
        elif k == "w": q += [l["wr"] | len(v) // NO - 1 << 7] + pack(v)
        elif k == "x": q += [l["xf"] | len(v) - 1 << 7] + pack(v)
        elif k == "r": q.append(l["rd"] | v - 1 << 7)
        else: q.append(l[k])
    n = 6; pads = [base + i for i in range(n)]; _, rx = b.eng(A, w, pads + [19], q, in_base=5 if bidir else 0, out_base=base, out_count=6, set_base=base, set_count=M.bit_length(), side_base=19, side_count=1, div=div, od=od, init_val={**{base + i: idle >> i & 1 for i in range(n)}, 19: E_}, init_dir={base + i: 1 for i in range(n)} if bidir else {}, **cfg)
    for i in range(n): b.net(f"d{i}", (A, base + i))
    b.net("clk", (A, 19), pull=E_)
    if not bidir: b.net("in", (A, 0)); b.net("st", (A, 1))
    return rx
M8 = lambda *v: [x for y in v for x in msb(y, 8)]; L8 = lambda *v: [x for y in v for x in bitsof(y, 8)]
class SpiDev:
    """full-duplex SPI device, any mode; cb(index, byte or None) is called with every byte and gives the next byte to send"""
    def __init__(s, b, cb, mode=0, cs="d1", mosi="d0", miso="in", clk="clk", lag=1): s.cb, s.m, s.cs, s.i, s.o, s.k, s.lag = cb, mode, cs, mosi, miso, clk, lag; s.p = (mode >> 1, 1); s.out = None; s.late = []; s.v = None; s.t = []; b.model(s)
    def put(s, c, v): s.late.append((c + s.lag, v))
    def __call__(s, c, lv):
        k, n = lv[s.k], lv[s.cs] if s.cs else 0; pk, pn = s.p; s.p = (k, n)
        if not n and pn: s.n = s.sh = s.idx = 0; s.nx = s.cb(-1, None); s.first = 1; (s.put(c, s.nx >> 7 & 1 if s.nx is not None else None) if not s.m & 1 else None)
        if n and not pn: s.put(c, None)
        if not n and k != pk:
            lead = k != s.m >> 1; sample = lead == (not s.m & 1)
            if sample:
                s.t.append(c); s.sh = s.sh << 1 & 255 | lv[s.i]; s.n += 1
                if s.n == 8: s.nx = s.cb(s.idx, s.sh); s.idx += 1; s.n = 0
            else: s.put(c, s.nx >> 7 - s.n & 1 if s.nx is not None else None)
        while s.late and s.late[0][0] <= c: s.v = s.late.pop(0)[1]
        return {s.o: s.v} if s.o else None
@cat(2, "all four modes, full duplex: 15 MHz with spi_any, 7.5 MHz with seq")
def spi4():
    for mode in range(8):
        fast = mode < 4; mode &= 3; r = random.Random(mode); a, z = [r.randrange(256) for _ in range(8)], [r.randrange(256) for _ in range(8)]; b = Board(); got = []
        if fast:
            A_, B_, E_ = [(0, 1, 0), (1, 0, 0), (1, 0, 1), (0, 1, 1)][mode]; A = b.chip(); w, l = G("spi_any", D=1, A=A_, B=B_, E=E_); _, rx = b.eng(A, w, [13, 14, 19], [63] + pack(M8(*a)), in_base=0, out_base=13, set_base=14, side_base=19, side_count=1, autopush=(32, True), wrap=(l["loop"], len(w) - 1), init_val={14: 1, 19: E_}); [b.net(n, (A, p), pull=v) for n, p, v in (("d0", 13, 1), ("d1", 14, 1), ("clk", 19, E_), ("in", 0, 1))]
        else: rx = seq(b, [("l", 0b01), ("x", M8(*a[:4])), ("x", M8(*a[4:])), ("l", 0b11)], 3, mode=mode)
        def cb(i, v):
            if i >= 0: got.append(v)
            return z[i + 1] if i < 7 else 0
        m = SpiDev(b, cb, mode, lag=int(os.environ.get('LAG', 1))); b.run(1100); assert got == a and rx == [int.from_bytes(bytes(z[i:i + 4]), "big") for i in (0, 4)], (fast, mode, got, a, [hex(x) for x in rx], bytes(z).hex()); assert min(y - x for x, y in zip(m.t, m.t[1:])) == (4 if fast else 8)
@cat(3, "all four modes at 5 MHz against a controller with ideal timing, two selections, 13 us between bytes (one word per byte)")
def tgt4():
    for mode in range(4):
        r = random.Random(mode); a, z = [r.randrange(256) for _ in range(6)], [r.randrange(256) for _ in range(6)]; H = 6; ci = mode >> 1; F_, T_ = ("rise1", "fall1") if not ci else ("fall1", "rise1"); t = SRC["spi_tgt1"].replace("@F", F_).replace("@T", T_) if mode & 1 else SRC["spi_tgt"].replace("rise1", "@A").replace("fall1", T_).replace("@A", F_); w, l, _ = assemble(t, {}); b = Board(); A = b.chip()
        _, rx = b.eng(A, w, [5], [x << 24 for x in z], in_base=0, out_base=5, set_base=5, rev_pull=True, autopull=(8, False), autopush=(8, False), side_base=5, side_count=1, side_roles=[1, 0, 0, 0, 0], wrap=(l["bit"], l["desel"] - 1), evA=rel(2, "rise")); [b.net(n, (A, p), pull=v) for n, p, v in (("mosi", 0, 1), ("sck", 1, ci), ("cs", 2, 1), ("miso", 5, 1))]; ev = [(0, {"cs": 1, "sck": ci, "mosi": 1})]; smp = []; c = 1500
        for grp in ((0, 1, 2), (3, 4, 5)):
            ev.append((c, {"cs": 0})); c += 2 * H
            for i in grp:
                for x in msb(a[i], 8):
                    if mode & 1: ev += [(c, {"sck": 1 - ci, "mosi": x}), (c + H, {"sck": ci})]; smp.append(c + H)
                    else: ev += [(c, {"mosi": x}), (c + H, {"sck": 1 - ci}), (c + 2 * H, {"sck": ci})]; smp.append(c + H)
                    c += 2 * H
                c += 800                                  # the host needs about 6 us for a lone word
            c += 2 * H; ev.append((c, {"cs": 1})); c += 900
        got = []; b.model(Wave(ev))
        def m(k, lv):
            while smp and smp[0] <= k: got.append(lv["miso"]); smp.pop(0)
        b.model(m); b.run(c + 600); g = [val(got[i:i + 8]) for i in range(0, 48, 8)]; assert [x & 255 for x in rx] == a and g == z, (mode, [hex(x) for x in rx], [hex(x) for x in a], [hex(x) for x in g], [hex(x) for x in z])
class Flash:
    def __init__(s, seed=1): s.mem = bytearray(random.Random(seed).randbytes(512)); s.wel = 0; s.busy = 0; s.cmd = None
    def __call__(s, i, v):
        if i == -1: s.a = 0; return 255
        if i == 0: s.cmd = v; s.wel = 1 if v == 6 else s.wel
        elif i <= 3 and s.cmd in (3, 2): s.a = (s.a << 8 | v) & 511
        elif s.cmd == 2 and s.wel: s.mem[s.a] = v; s.a += 1; s.busy = 2
        if s.cmd == 0x9F: return [0xEF, 0x40, 0x18, 0][min(i, 3)]
        if s.cmd == 5: s.busy = max(0, s.busy - (i > 0)); return int(s.busy > 0) | s.wel << 1
        if s.cmd == 3 and i >= 3: x = s.mem[s.a]; s.a = s.a + 1 & 511; return x
        return 255
@cat(45, "10 MHz with return path; write at up to 15 MHz")
def nor():
    f = Flash(); m0 = bytes(f.mem); b = Board(); on, off = ("l", 0b01), ("l", 0b11, 10); rx = seq(b, [on, ("w", M8(0x9F)), ("r", 24), off, on, ("w", M8(3, 0, 0, 0x40)), ("r", 32), ("r", 32), off, on, ("w", M8(6)), off, on, ("w", M8(2, 0, 0, 0x80, 0xDE, 0xAD, 0xBE, 0xEF)), off, on, ("w", M8(5)), ("r", 8), ("r", 8), ("r", 8), off, on, ("w", M8(3, 0, 0, 0x7E)), ("r", 32), ("r", 32), off], 2); SpiDev(b, f); b.run(4500)
    assert rx[0] == 0xEF4018 and b"".join(x.to_bytes(4, "big") for x in rx[1:3]) == m0[0x40:0x48] and [x & 1 for x in rx[3:6]] == [1, 1, 0] and b"".join(x.to_bytes(4, "big") for x in rx[6:8]) == m0[0x7E:0x80] + b"\xDE\xAD\xBE\xEF" + m0[0x84:0x86], [hex(x) for x in rx]
@cat(42)
def xilinx():
    r = random.Random(42); bs = [0xFF] * 4 + [0xAA, 0x99, 0x55, 0x66] + [r.randrange(256) for _ in range(120)]; b = Board(); rx = seq(b, [("l", 0b00, 300), ("l", 0b10), ("hi",), ("w", M8(*bs)), ("w", [1] * 32), ("r", 1)], 1); s = dict(p=0, got=[], low=0, init=1, done=0, t=[])
    def fpga(c, lv):
        if not lv["d1"]: s["low"] += 1; s["init"] = 0; s["rise"] = c
        elif s["low"] >= 300 and c - s["rise"] > 400: s["init"] = 1
        if lv["clk"] and not s["p"] and lv["d1"] and s["init"] and s["low"]: s["got"].append(lv["d0"]); s["t"].append(c)
        s["p"] = lv["clk"]; w = s["got"]; s["done"] = int(len(w) >= len(bs) * 8 and w[:len(bs) * 8] == M8(*bs)); return {"st": s["init"], "in": s["done"]}
    b.model(fpga); b.run(9000); assert rx == [1], (rx, len(s["got"])); assert min(y - x for x, y in zip(s["t"], s["t"][1:])) == 4
@cat(43)
def altera():
    r = random.Random(43); bs = [0xFF] * 4 + [r.randrange(256) for _ in range(120)]; b = Board(); rx = seq(b, [("l", 0b00, 200), ("lo",), ("l", 0b10), ("hi",), ("w", L8(*bs)), ("w", [1] * 8), ("r", 1)], 1); s = dict(p=0, got=[], st=1)
    def fpga(c, lv):
        if not lv["d1"]: s["rise"] = c; s["st"] = 0
        elif c - s.get("rise", c) > 300: s["st"] = 1
        if lv["clk"] and not s["p"] and s["st"] and lv["d1"]: s["got"].append(lv["d0"])
        s["p"] = lv["clk"]; return {"st": s["st"], "in": int(s["got"][:len(bs) * 8] == L8(*bs))}
    b.model(fpga); b.run(9000); assert rx == [1], (rx, len(s["got"]))
@cat(44)
def lattice():
    IDC = [0x01, 0x2B, 0xA0, 0x43]; r = random.Random(4); bs = [r.randrange(256) for _ in range(64)]; st = dict(en=0, got=[], cmd=None); on, off = ("l", 0b01), ("l", 0b11, 20); b = Board(); rx = seq(b, [on, ("w", M8(0xE0, 0, 0, 0)), ("r", 32), off, on, ("w", M8(0xC6, 0, 0, 0)), off, on, ("w", M8(0x7A, 0, 0, 0, *bs)), off, on, ("w", M8(0x3C, 0, 0, 0)), ("r", 32), off], 2)
    def cb(i, v):
        if i == 0: st["cmd"] = v; st["en"] |= v == 0xC6
        if i > 3 and st["cmd"] == 0x7A and st["en"]: st["got"].append(v)
        return 255 if i < 3 else IDC[(i - 3) % 4] if st["cmd"] == 0xE0 else [0, 0, int(st["got"] == bs), 0][(i - 3) % 4] if st["cmd"] == 0x3C else 255
    SpiDev(b, cb); b.run(6500); assert rx == [0x012BA043, 0x100], [hex(x) for x in rx]
@cat(90)
def apa102(): px = [0xE0000000 | random.Random(i).getrandbits(29) for i in range(12)]; b = Board(); seq(b, [("w", [0] * 32 + [x for p in px for x in msb(p, 32)] + [1] * 32)], 1); s = []; b.model(lambda c, lv, p=[0]: (s.append(lv["d0"]) if lv["clk"] and not p[0] else None, p.__setitem__(0, lv["clk"]))[2:] and None); b.run(14 * 32 * 4 + 1500); assert s == [0] * 32 + [x for p in px for x in msb(p, 32)] + [1] * 32, len(s)
@cat(53)
def avrisp():
    sig = [0x1E, 0x95, 0x0F]; st = dict(en=0, c=[0, 0, 0, 0], w={}); b = Board(); ops = [("l", 0b11, 200), ("l", 0b01, 200)] + [("x", M8(*c)) for c in ([0xAC, 0x53, 0, 0], [0x30, 0, 0, 0], [0x30, 0, 1, 0], [0x30, 0, 2, 0], [0x40, 0, 5, 0xA7], [0x20, 0, 5, 0])]; rx = seq(b, ops, 14, div=2)
    def cb(i, v):
        if i < 0: return 0
        k = i % 4; c = st["c"]; c[k] = v
        if k == 1: st["en"] |= c[:2] == [0xAC, 0x53]
        if k == 3 and c[0] == 0x40: st["w"][c[2]] = v
        return 0 if k == 3 else sig[c[2] & 3] if k == 2 and c[0] == 0x30 and st["en"] else st["w"].get(c[2], 255) if k == 2 and c[0] == 0x20 else c[k]
    SpiDev(b, cb); b.run(15500); assert rx[0] >> 8 & 255 == 0x53 and [x & 255 for x in rx[1:4]] == sig and rx[5] & 255 == 0xA7, [hex(x) for x in rx]
@cat((26, 27), "2.5 MHz; clause 22 write and read, clause 45 address, write and read")
def mdio():
    reg = {}; bs = lambda v, n: msb(v, n); pre = [1] * 32; ops = [("w", pre + bs(0b0101, 4) + bs(5, 5) + bs(4, 5) + [1, 0] + bs(0xBEE1, 16)), ("w", pre + bs(0b0110, 4) + bs(5, 5) + bs(4, 5)), ("r", 18), ("w", pre + bs(0, 4) + bs(5, 5) + bs(3, 5) + [1, 0] + bs(0x9001, 16)), ("w", pre + bs(1, 4) + bs(5, 5) + bs(3, 5) + [1, 0] + bs(0x1234, 16)), ("w", pre + bs(3, 4) + bs(5, 5) + bs(3, 5)), ("r", 18), ("w", pre + bs(0b0110, 4) + bs(9, 5) + bs(4, 5)), ("r", 18)]; b = Board(); rx = seq(b, ops, 11, bidir=True, R=0); s = dict(p=0, n=0, ones=0, h=[], v=None, q=[], t=[], ad=0)
    def phy(c, lv):
        if lv["clk"] and not s["p"]:
            s["t"].append(c); x = lv["d0"]; h = s["h"]
            if not h: (h.append(0) if not x and s["ones"] >= 32 else None); s["ones"] = s["ones"] + 1 if x else 0
            else:
                h.append(x)
                if len(h) >= 14:
                    st_, op, pa, ra = val(h[:2]), val(h[2:4]), val(h[4:9]), val(h[9:14]); c45 = st_ == 0; rd = op == (3 if c45 else 2) and pa == 5; key = (ra, s["ad"]) if c45 else ra
                    if rd: k = len(h) - 14; s["q"].append((c + 12, 0 if k == 1 else msb(reg.get(key, 0), 16)[k - 2] if 2 <= k <= 17 else None))      # up to 300 ns after the rising edge, here 200
                    if len(h) == 32:
                        d = val(h[16:32])
                        if pa == 5 and c45 and op == 0: s["ad"] = d
                        elif pa == 5 and op == 1: reg[key] = d
                        s["h"] = []; s["ones"] = 0
        s["p"] = lv["clk"]
        while s["q"] and s["q"][0][0] <= c: s["v"] = s["q"].pop(0)[1]
        return {"d0": s["v"]}
    b.model(phy); b.run(7 * 64 * 24 + 3500); assert [x & 0x3FFFF for x in rx] == [0x20000 | 0xBEE1, 0x20000 | 0x1234, 0x3FFFF], ([hex(x) for x in rx], reg); assert min(y - x for x, y in zip(s["t"], s["t"][1:])) == 24
@cat(57)
def icsp():
    st = dict(p=0, sh=[], on=0, cmd=None, pc=0, v=None, mem={0: 0x1234, 1: 0x2AAA}); b = Board(); key = bitsof(0x4D434850, 32); ops = [("l", 0b10, 100), ("l", 0b00, 100), ("w", key + [0]), ("w", bitsof(4, 6)), ("r", 16), ("w", bitsof(6, 6)), ("w", bitsof(4, 6)), ("r", 16)]; rx = seq(b, ops, 14, bidir=True, mode=1, R=1, div=2)
    def pic(c, lv):
        if lv["d1"]: st["on"] = 0; st["sh"] = []
        if lv["clk"] and not st["p"] and st["cmd"] == 4: k = len(st["sh"]); st["v"] = 0 if k in (0, 15) else bitsof(st["mem"][st["pc"]], 14)[k - 1]
        if not lv["clk"] and st["p"]:
            st["sh"].append(lv["d0"])
            if not st["on"] and len(st["sh"]) == 33: st["on"] = st["sh"][:32] == key; st["sh"] = []
            elif st["on"] and st["cmd"] is None and len(st["sh"]) == 6: x = bits_of(st["sh"]); st["pc"] += x == 6; st["cmd"] = 4 if x == 4 else None; st["sh"] = []
            elif st["cmd"] == 4 and len(st["sh"]) == 16: st["cmd"] = st["v"] = None; st["sh"] = []
        st["p"] = lv["clk"]; return {"d0": st["v"]}
    b.model(pic); b.run(9000); assert [bits_of(msb(x, 16)[1:15]) for x in rx] == [0x1234, 0x2AAA], ([hex(x) for x in rx], st)
@cat(55)
def pdi():
    fr = lambda v: [0] + bitsof(v, 8) + [bin(v).count("1") & 1, 1, 1]; b = Board(); rx = seq(b, [("l", 0b1, 60), ("w", [1] * 16 + fr(0xC2) + fr(0x5A) + fr(0x82)), ("r", 32)], 14, bidir=True, mode=0, R=1, div=2); s = dict(p=0, idle=0, sh=[], got=[], reg={}, tx=[], v=None)
    def x(c, lv):
        if lv["clk"] and not s["p"]:
            d = lv["d0"]
            if not s["sh"]: s["idle"] = s["idle"] + 1 if d else s["idle"]
            if s["sh"] or not d and s["idle"] >= 2: s["sh"].append(d)
            if len(s["sh"]) == 12 and not s["tx"]:
                assert s["sh"] == fr(bits_of(s["sh"][1:9])), s["sh"]; v = bits_of(s["sh"][1:9]); s["got"].append(v); s["sh"] = []
                if len(s["got"]) > 1 and s["got"][-2] & 0xF0 == 0xC0: s["reg"][s["got"][-2] & 15] = v
                elif v & 0xF0 == 0x80: s["tx"] = [None] * 3 + fr(s["reg"].get(v & 15, 0)) + [None]
        if not lv["clk"] and s["p"] and s["tx"]: s["v"] = s["tx"].pop(0); s["idle"] = 0
        s["p"] = lv["clk"]; return {"d0": s["v"]}
    b.model(x); b.run(7500); m = msb(rx[0], 32); i = m.index(0); assert m[i:i + 12] == fr(0x5A) and s["got"] == [0xC2, 0x5A, 0x82], (m, s["got"])
@cat(93)
def hx711():
    v = 0xA5C3F1; b = Board(); rx = seq(b, [("lo",), ("r", 25), ("lo",), ("r", 25)], 14, L="!pin0", R=1, div=2); s = dict(n=99, p=0, rdy=700, v=1)
    def adc(c, lv):
        if c >= s["rdy"]: s["rdy"] = 9e9; s["n"] = 0; s["v"] = 0
        if lv["clk"] and not s["p"] and s["n"] < 25:
            s["n"] += 1; s["v"] = msb(v, 24)[s["n"] - 1] if s["n"] <= 24 else 1
            if s["n"] == 25: s["rdy"] = c + 1500
        s["p"] = lv["clk"]; return {"in": s["v"]}
    b.model(adc); b.run(6500); assert [x & 0x1FFFFFF for x in rx] == [v << 1 | 1] * 2, [hex(x) for x in rx]
@cat(94, "TM1637 with ACK, TM1638 with key scan")
def tm163x():
    b = Board(); by = lambda v: [("w", L8(v)), ("r", 1)]; st_ = [("l", 0b0, 60)]; sp = [("w", [0]), ("l", 0b1, 60)]; ops = [("l", 1, 100)] + st_ + by(0x40) + sp + st_ + by(0xC0) + by(0x06) + by(0x5B) + sp + st_ + by(0x8F) + sp; rx = seq(b, ops, 14, bidir=True, mode=3, R=0, div=4, od=32); s = dict(p=(1, 1), sh=None, f=[], a=None)
    def tm(c, lv):
        d, k = lv["d0"], lv["clk"]; pd, pk = s["p"]; s["p"] = (d, k)
        if k and pk and pd and not d: s["sh"] = []; s["f"].append([])
        elif k and pk and d and not pd: s["sh"] = None
        elif s["sh"] is not None and k and not pk: s["sh"].append(d)
        elif s["sh"] is not None and pk and not k:
            if len(s["sh"]) == 8: s["f"][-1].append(bits_of(s["sh"])); s["a"] = 0
            elif len(s["sh"]) == 9: s["sh"] = []; s["a"] = None
        return {"d0": s["a"]}
    b.model(tm); b.run(14000); assert s["f"] == [[0x40], [0xC0, 6, 0x5B], [0x8F]] and [x & 1 for x in rx] == [0] * 5, (s["f"], rx)
    keys = [0x01, 0x10, 0x00, 0x11]; b = Board(); rx = seq(b, [("l", 0b01), ("w", L8(0x40)), ("l", 0b11, 20), ("l", 0b01), ("w", L8(0xC0, 1, 2, 3)), ("l", 0b11, 20), ("l", 0b01), ("w", L8(0x42)), ("l", 0b01, 60), ("r", 32), ("l", 0b11)], 14, bidir=True, mode=3, R=0, div=2, od=32); u = dict(p=1, sh=[], f=[], k=None, v=None, cs=1)
    def t8(c, lv):
        if lv["d1"]: u["sh"] = []; u["k"] = u["v"] = None
        elif u["cs"]: u["f"].append([])
        if lv["clk"] and not u["p"] and not lv["d1"] and u["k"] is None:
            u["sh"].append(lv["d0"])
            if len(u["sh"]) == 8: u["f"][-1].append(bits_of(u["sh"])); u["sh"] = []; u["k"] = 0 if u["f"][-1] == [0x42] else None
        if not lv["clk"] and u["p"] and u["k"] is not None and u["k"] < 32: u["v"] = L8(*keys)[u["k"]]; u["k"] += 1
        u["p"], u["cs"] = lv["clk"], lv["d1"]; return {"d0": 0 if u["v"] == 0 else None}
    b.model(t8); b.run(9000); assert u["f"] == [[0x40], [0xC0, 1, 2, 3], [0x42]] and msb(rx[0], 32) == L8(*keys), (u["f"], [hex(x) for x in rx])
@cat(95)
def shiftreg():
    r = random.Random(95); a, z = r.getrandbits(32), r.getrandbits(32); b = Board(); rx = seq(b, [("l", 0b000), ("l", 0b100), ("x", msb(a, 32)), ("l", 0b110), ("l", 0b100)], 2); s = dict(p=0, r=0, sr=[0] * 32, q=[], pi=[0] * 32)
    def m(c, lv):
        if not lv["d2"]: s["pi"] = msb(z, 32)
        if lv["clk"] and not s["p"]: s["sr"] = s["sr"][1:] + [lv["d0"]]; s["pi"] = s["pi"][1:] + [0] if lv["d2"] else s["pi"]
        if lv["d1"] and not s["r"]: s["q"].append(val(s["sr"]))
        s["p"], s["r"] = lv["clk"], lv["d1"]; return {"in": s["pi"][0]}
    b.model(m); b.run(900); assert rx == [z] and s["q"][-1] == a, (rx, z, s["q"], a)
@cat(112, "13 + 12 bits, 1.5 MHz and 100 kHz")
def ssi():
    for D, div, half in ((14, 1.333, 20), (14, 20, 300)):
        v = random.Random(D + half).getrandbits(25); b = Board(); rx = seq(b, [("l", 63), ("r", 26), ("l", 63, 60)], D, mode=3, R=0, div=div); s = dict(p=1, n=0, v=1, t=0, d=[])
        def enc(c, lv):
            if not lv["clk"] and s["p"] and s["n"] == 0: s["d"] = msb(v, 25)
            if lv["clk"] and not s["p"]: s["n"] += 1; s["t"] = c; s["v"] = s["d"][s["n"] - 1] if s["n"] <= 25 else 0
            if s["n"] and lv["clk"] and c - s["t"] > 1200: s["n"] = 0; s["v"] = 1
            s["p"] = lv["clk"]; return {"in": s["v"]}
        b.model(enc); b.run(27 * 2 * half * 1.05 + 1500); assert [x & 0x1FFFFFF for x in rx] == [v], (hex(v), [hex(x) for x in rx])
@cat(123)
def nes():
    btn = [1, 0, 0, 1, 1, 1, 0, 1] + [1] * 8; b = Board(); rx = seq(b, [("l", 0b10, 15), ("l", 0b00, 7), ("r", 16)], 14, mode=3, R=0, idle=0, div=24); s = dict(p=1, r=[1] * 17)
    def pad(c, lv):
        if lv["d1"]: s["r"] = list(btn)
        elif lv["clk"] and not s["p"]: s["r"] = s["r"][1:] + [1]
        s["p"] = lv["clk"]; return {"in": s["r"][0]}
    b.model(pad); b.run(14000); assert rx and msb(rx[0], 16) == btn, rx
@cat(46, "quad output read 6Bh, quad I/O read EBh, quad page program 32h, 10 MHz")
def quadspi():
    f = Flash(46); m0 = bytes(f.mem); b = Board(); A = b.chip(); w, l = G("qspi", D=2); ln = lambda v, t=0: l["lines"] | v << 7 | t << 12; dr = lambda v: l["dirs"] | v << 7; one = lambda *v: [l["w1"] | len(v) * 8 - 1 << 7] + pack(M8(*v)); four = lambda *v: [l["w4"] | len(v) * 2 - 1 << 7] + [int("".join(f"{x:02x}" for x in v[k:k + 4])[::-1], 16) for k in range(0, len(v), 4)]; CS = 16; on, off = ln(12), ln(CS | 12, 8)
    q = [ln(CS | 12), dr(0x1D), on, *one(0x6B, 0, 0, 0x20, 0), dr(CS), l["r4"] | 15 << 7, off, dr(0x1D), on, *one(0xEB), dr(0x1F), *four(0, 0, 0x90, 0), dr(CS), l["r4"] | 23 << 7, off, dr(0x1D), on, *one(6), off, on, *one(0x32, 0, 0, 0xA0), dr(0x1F), *four(0x11, 0x22, 0x33, 0x44, 0x5A), dr(0x1D), off]
    _, rx = b.eng(A, w, list(range(5, 10)) + [13], q, in_base=5, out_base=5, out_count=5, set_base=5, side_base=13, side_count=1, init_val={9: 1}, autopush=(32, True)); [b.net(f"io{i}", (A, 5 + i)) for i in range(4)]; b.net("cs", (A, 9)); b.net("clk", (A, 13)); s = dict(p=0, cs=1, n=0, sh=0, cmd=None, a=0, o=None, late=[])
    def dev(c, lv):
        k, cs = lv["clk"], lv["cs"]; io = [lv[f"io{i}"] for i in range(4)]
        if cs: s.update(n=0, sh=0, cmd=None, a=0, p=k, late=[(c, None)] if s["o"] is not None else [])
        elif k and not s["p"]:
            n = s["n"]; s["n"] += 1
            if n < 8: s["sh"] = s["sh"] << 1 | io[0]; s["cmd"] = s["sh"] if n == 7 else None; f.wel |= s["cmd"] == 6
            elif s["cmd"] in (0x6B, 0x32) and n < 32: s["a"] = s["a"] << 1 | io[0]
            elif s["cmd"] == 0xEB and n < 14: s["a"] = s["a"] << 4 | bits_of(io)
            elif s["cmd"] == 0x32 and f.wel: i = n - 32; x = bits_of(io); a = s["a"] + i // 2; f.mem[a] = f.mem[a] & (15 if not i & 1 else 240) | x << 4 * (1 - i % 2)
        elif not k and s["p"]:
            i = s["n"] - {0x6B: 40, 0xEB: 20}.get(s["cmd"], 999)
            if i >= 0: x = m0[s["a"] + i // 2]; s["late"].append((c + 1, x >> 4 if not i & 1 else x & 15))
        s["p"] = k
        while s["late"] and s["late"][0][0] <= c: s["o"] = s["late"].pop(0)[1]
        return {f"io{i}": None if s["o"] is None else s["o"] >> i & 1 for i in range(4)}
    b.model(dev); b.run(4000); assert [x.to_bytes(4, "big") for x in rx[:2]] == [m0[0x20:0x24], m0[0x24:0x28]], ([hex(x) for x in rx], m0[0x20:0x28].hex()); assert b"".join(x.to_bytes(4, "big") for x in rx[2:5])[2:12] == m0[0x90:0x9A], ([hex(x) for x in rx[2:]], m0[0x90:0x9A].hex()); assert bytes(f.mem[0xA0:0xA5]) == bytes([0x11, 0x22, 0x33, 0x44, 0x5A]), f.mem[0xA0:0xA6].hex()
class Tap:
    """TAP controller with IDCODE and a 32-bit data register behind instruction 0xA"""
    N = {"R": "IR", "I": "ID", "D": ("CD", "SI"), "CD": ("SD", "E1D"), "SD": ("SD", "E1D"), "E1D": ("PD", "UD"), "PD": ("PD", "E2D"), "E2D": ("SD", "UD"), "UD": ("I", "D"), "SI": ("CI", "R"), "CI": ("SH", "E1I"), "SH": ("SH", "E1I"), "E1I": ("PI", "UI"), "PI": ("PI", "E2I"), "E2I": ("SH", "UI"), "UI": ("I", "D")}
    def __init__(s, idc, irlen=4): s.st = "R"; s.ir = 0xE; s.idc = idc; s.sr = []; s.dr = 0; s.n = irlen; s.tdo = 1
    def clock(s, tms, tdi):
        if s.st in ("SD", "SH"): s.sr = s.sr[1:] + [tdi]
        nx = {"R": ("I", "R"), "I": ("I", "D")}.get(s.st) or s.N[s.st]; s.st = nx[tms]
        if s.st == "CD": s.sr = bitsof(s.idc if s.ir == 0xE else s.dr if s.ir == 0xA else 0, 32)
        if s.st == "CI": s.sr = bitsof(1, s.n)
        if s.st == "UI": s.ir = bits_of(s.sr)
        if s.st == "UD" and s.ir == 0xA: s.dr = bits_of(s.sr)
        s.tdo = s.sr[0] if s.st in ("SD", "SH") else 1
def scan(ir=None, dr=None):
    """list of (tms, tdi), and the places where TDO of the data register appears"""
    o = []; pos = []
    if ir is not None: o += [(1, 1), (1, 1), (0, 1), (0, 1)] + [(int(i == 3), ir >> i & 1) for i in range(4)] + [(1, 1), (0, 1)]
    if dr is not None: o += [(1, 1), (0, 1), (0, 1)]; pos = [len(o) + i for i in range(32)]; o += [(int(i == 31), dr >> i & 1) for i in range(32)] + [(1, 1), (0, 1)]
    return o, pos
def two_wire(D, div, I, swap, idc):
    o = [(1, 1)] * 5 + [(0, 1)]; a, pa = scan(None, 0); pa = [p + len(o) for p in pa]; o += a; a, _ = scan(0xA, 0xCAFE1234); o += a; a, pb = scan(None, 0x55); pb = [p + len(o) for p in pb]; o += a; bs = []
    for tms, tdi in o: bs += [1 - tdi, tms] if swap else [tms, tdi]
    b = Board(); A = b.chip(); w, _ = G("oscan", D=D, P=I); _, rx = b.eng(A, w, [5, 13], [len(o) - 1] + pack(bs), in_base=5, out_base=5, set_base=5, side_base=13, side_count=1, div=div, init_val={13: I, 5: 1}, autopush=(32, True)); b.net("d", (A, 5)); b.net("clk", (A, 13), pull=I); t = Tap(idc); s = dict(p=I, n=0, b=[], v=None, tdo=1); edge = 1 - I
    def dev(c, lv):
        k = lv["clk"]
        if k != s["p"]:
            if k == edge:                                # the active edge samples TMS and TDI; in the third slot the device answers
                if s["n"] < 2: s["b"].append(lv["d"])
                if I and s["n"] == 2: s["v"] = t.tdo
                s["n"] += 1
                if s["n"] == 3: s["n"] = 0; x, y = s["b"]; s["b"] = []; tms, tdi = (y, 1 - x) if swap else (x, y); t.clock(tms, tdi); s["r"] = 1
            else: s["v"] = t.tdo if not I and s["n"] == 2 else None
        s["p"] = k; return {"d": s["v"]}
    b.model(dev); b.run(len(o) * 6 * (D + 1) * div + 2000); m = [y for x in rx[:len(o) // 32] for y in msb(x, 32)] + msb(rx[-1], len(o) % 32); assert bits_of([m[p] for p in pa]) == idc and bits_of([m[p] for p in pb]) == 0xCAFE1234, (hex(bits_of([m[p] for p in pa])), hex(bits_of([m[p] for p in pb])))
@cat(50, "OScan1 packets after the activation sequence, 5 MHz TCKC")
def cjtag(): two_wire(5, 1, 0, True, 0x4BA00477)
@cat(52, "TMS / TDI / TDO slots at 1 MHz, after the entry sequence")
def sbw(): two_wire(14, 2, 1, False, 0x0BA00891 | 1)

# ============================================================ the rest: pulses, events, streams
def play(steps, per):
    """steps: [(levels, ticks)] -> words for pulse_tx"""
    h = [(v | max(0, t - 1) << 2) for v, t in steps]; return [h[k] | (h[k + 1] if k + 1 < len(h) else (h[k] & 3)) << 16 for k in range(0, len(h), 2)]
def runs(rx): return [(x & 1, (y - x >> 1) & 0x7FFFFFFF) for x, y in zip(rx, rx[1:])]
def wavein(b, net, steps, t0=300, idle=0, unit=1.0):
    ev = [(0, {net: idle})]; t = t0
    for v, d in steps: ev.append((t, {net: v})); t += d * unit
    ev.append((t, {net: idle})); b.model(Wave(ev)); return t
def near(got, want, tol): return len(got) == len(want) and all(g[0] == w[0] and abs(g[1] - w[1]) <= tol for g, w in zip(got, want))
def timed(tx=(), rx=(), unit=60, idle=0, od=False, tol=None, rx_t0=300, after=False):
    """sends steps with pulse_tx on one pad and logs others with edge_rx; both compared in time. unit: clocks per tick"""
    b = Board(); A = b.chip(); tol = tol or unit * .1 + 4; pt, pr = (5, 5) if od else (13, 0)
    if tx: w, _ = G("pulse_tx"); b.eng(A, w, [pt], play(tx, 1), out_base=pt, div=unit, init_val={pt: idle}, od=32 if od else 0)
    w, _ = G("edge_rx"); _, r = b.eng(A, w, in_base=pr, evA=ANY if not od else rel(0, "fall")[:0] or ("abs", 5) if 0 else ANY)
    b.net("a", (A, pt), pull=idle)
    if not od: b.net("z", (A, pr), pull=idle)
    e = Edges(b, "a"); T = sum(t for _, t in tx) * unit; t = wavein(b, "a" if od else "z", rx, 300 + (T if after else 0) + rx_t0, idle, unit) if rx else 0
    if od and rx: m = b.models.pop(); b.models.append(lambda c, lv: {"a": 0 if m(c, lv)["a"] == 0 else None})
    b.run(max(T, t) + 1500); st = e.steps(); st = st[1:] if st and st[0][0] == idle else st
    return st, runs(r), tol
def merge(s):
    o = []
    for v, d in s:
        if o and o[-1][0] == v: o[-1][1] += d
        else: o.append([v, d])
    return [tuple(x) for x in o]
def both(tx, rx, unit, idle=0, **k):
    st, r, tol = timed(tx, rx, unit, idle, **k); w = [(v, d * unit) for v, d in merge(tx)]; w = w[:-1] if w and w[-1][0] == idle else w
    if tx: assert near(st[:len(w)], w, tol), (st[:6], w[:6])
    w = [(v, d * unit) for v, d in merge(rx)]; w = w[:-1] if w and w[-1][0] == idle else w; assert near(r[:len(w)], w, tol), (r[:6], w[:6])
@cat((19, 20, 21), "time scaled 1:2000, one minute of each code")
def timecodes():
    r = random.Random(19); bits = [r.randrange(2) for _ in range(60)]; dcf = [s for i, x in enumerate(bits) if i < 59 for s in ((1, 200 if x else 100), (0, 800 if x else 900))] + [(0, 1000)]; wwvb = [s for i, x in enumerate(bits) for m in [800 if i % 10 == 9 or i == 0 else 500 if x else 200] for s in ((1, m), (0, 1000 - m))]
    msf = [(1, 500), (0, 500)] + [s for x in bits[1:] for m in [300 if x else 100] for s in ((1, m), (0, 1000 - m))]; b = Board(); A = b.chip(); logs = []
    for i, sg in enumerate((dcf, wwvb, msf)): w, _ = G("edge_rx"); logs.append(b.eng(A, w, in_base=i, evA=ANY)[1]); b.net(f"z{i}", (A, i), pull=0); t = wavein(b, f"z{i}", sg, 300 + 100 * i, 0, 30)
    b.run(t + 900)
    for lg, sg in zip(logs, (dcf, wwvb, msf)): w = [(v, d * 30) for v, d in merge(sg)]; g = runs(lg); assert near(g, w[:len(g)], 4) and len(g) >= 116, (len(g), g[:4], w[:4])
@cat(31, "TX_DISABLE pulse out; LOS and MOD_ABS edges logged with time")
def optics():
    b = Board(); A = b.chip(); w, _ = G("pulse_tx"); b.eng(A, w, [13, 14], play([(1, 600), (0, 1200), (2, 100), (0, 100)], 1), out_base=13, out_count=2, div=1); logs = []
    for i, nm in enumerate(("los", "abs")): w, _ = G("edge_rx"); logs.append(b.eng(A, w, in_base=i, evA=ANY)[1]); b.net(nm, (A, i))
    b.net("dis", (A, 13), pull=0); b.net("rst", (A, 14), pull=0); e, f = Edges(b, "dis"), Edges(b, "rst"); wavein(b, "los", [(0, 700), (1, 900), (0, 300)], 400, 1); wavein(b, "abs", [(0, 1500)], 500, 1); b.run(4000); d = [x for x in e.steps() if x[0]]; assert abs(d[0][1] - 600) < 4 and [abs(x[1] - 100) < 4 for x in f.steps() if x[0]] == [True], (e.steps(), f.steps()); assert near(runs(logs[0]), [(0, 700), (1, 900), (0, 300)], 2) and near(runs(logs[1]), [(0, 1500)], 2), (runs(logs[0]), runs(logs[1]))
@cat(96)
def hcsr04(): both([(1, 10), (0, 20)], [(1, 580)], 60, rx_t0=1200, after=True)
@cat(100, "time scaled 1:10")
def ppm(): f = lambda c: [s for x in c for s in ((0, 300), (1, x - 300))] + [(0, 300), (1, 2000)]; both(f([1000, 1500, 2000, 1200]), f([1700, 1100, 1300, 1900]), 6, idle=1)
@cat(105, "transmit and receive; the bus level is not checked bit by bit against other senders")
def vpw():
    def fr(d):
        s = [(1, 200)]; lv = 0
        for x in M8(*d): s.append((lv, (128 if x else 64) if not lv else (64 if x else 128))); lv ^= 1
        return s + ([(1, 1)] if 0 else []) + [(0, 200)]
    both(fr([0x68, 0x6A, 0xF1, 1]), fr([0x48, 0x6B, 0x10, 0x41]), 60, tol=300)
@cat(106)
def jpwm(): f = lambda d: [(1, 32), (0, 16)] + [s for x in M8(*d) for s in ((1, 8 if x else 16), (0, 16 if x else 8))]; both(f([0x61, 0x6A, 0xF1]), f([0x41, 0x6B]), 60, tol=60)
@cat(120)
def ook(): r = random.Random(120); f = lambda v: [(1, 350), (0, 31 * 350)] + [s for x in msb(v, 24) for s in ((1, 1050 if x else 350), (0, 350 if x else 1050))] + [(1, 350), (0, 350)]; both(f(r.getrandbits(24)), f(r.getrandbits(24)), 6)
@cat(122)
def adb():
    cell = lambda x: [(0, 35 if x else 65), (1, 65 if x else 35)]; tx = [(0, 800), (1, 65)] + [s for x in msb(0x3C, 8) + [0] for s in cell(x)] + [(1, 20)]; ans = [s for x in [1] + msb(0x8280, 16) + [0] for s in cell(x)]
    st, r, tol = timed(tx, ans, 60, 1, od=True, after=True, rx_t0=160 * 60, tol=250); w = [(v, d * 60) for v, d in merge(tx)][:-1]; assert near(r[:len(w)], w, tol), (r[:5], w[:5]); w = [(v, d * 60) for v, d in merge(ans)][:-1]; assert near(r[-len(w):], w, tol), (r[-5:], w[-5:])
def ir(env, unit, fc):
    """carrier bursts out, demodulated signal in. env: [(on, us)]; everything 10 times faster than real"""
    env = merge(env); div = 6e7 / fc / 30; cyc = [(round(env[i][1] * fc / 1e6), env[i + 1][1] if i + 1 < len(env) else 3000) for i in range(0, len(env), 2)]; q = [n - 1 | round(sp * 3 * fc / 1e6) - 4 << 16 for n, sp in cyc]; b = Board(); A = b.chip(); w, _ = G("ir_tx"); b.eng(A, w, [13], q, side_base=13, side_count=1, div=div); w, _ = G("edge_rx"); _, r = b.eng(A, w, in_base=0, evA=ANY); b.net("led", (A, 13), pull=0); b.net("det", (A, 0)); e = Edges(b, "led"); wavein(b, "det", [(1 - v, t) for v, t in env], 400, 1, 6); T = sum(t for _, t in env) * 6; b.run(T * 1.1 + 2500)
    up = [c for c, v in e.e if v][0 if e.e[0][1] == 0 else 0:]; bur = []; P = 3 * div
    for c in up:
        if bur and c - bur[-1][1] < 1.6 * P: bur[-1][1] = c
        else: bur.append([c, c])
    want = [t * 6 for v, t in env]; g = [];
    for i, (x, y) in enumerate(bur): g += [y - x + P] + ([bur[i + 1][0] - y - P] if i + 1 < len(bur) else [])
    want = want[:len(g)]; assert len(g) >= len(env) - 1 and all(abs(x - y) <= 1.6 * P for x, y in zip(g, want)), (g[:6], want[:6], len(g), len(env)); w = [(1 - v, t * 6) for v, t in env]; assert near(runs(r)[:len(w) - 1], w[:-1], 6), (runs(r)[:4], w[:4])
@cat(117, "time scaled 1:10")
def rc5(): ir([s for x in [1, 1, 0] + msb(5, 5) + msb(35, 6) for s in ((0, 889), (1, 889))[::1 if x else -1]][1:], 889, 36000)
@cat(118, "time scaled 1:10")
def rc6(): h = lambda x, k=1: [(1, 444 * k), (0, 444 * k)][::1 if x else -1]; ir([(1, 2666), (0, 889)] + [s for x in (1, 0, 0, 0) for s in h(x)] + h(0, 2) + [s for x in msb(0x0412, 16) for s in h(x)], 444, 36000)
@cat(119, "time scaled 1:10")
def sirc(): ir([(1, 2400), (0, 600)] + [s for x in bitsof(0x95, 7) + bitsof(1, 5) for s in ((1, 1200 if x else 600), (0, 600))], 600, 40000)
@cat(22, "10 MHz + 50 ppm: time stamp of every 1000th edge")
def ref10():
    f = 10e6 * (1 + 50e-6) / 60e6; b = Board(); w, _ = G("count", N=1000); _, rx = b.eng(b.chip(), w, in_base=0, evA=rel(0, "rise")); b.net("ref", (0, 0)); b.model(lambda c, lv: {"ref": int(c * f % 1 < .5)}); b.run(130000); n = len(rx) - 1; ppm = (n * 1000 / (rx[-1] - rx[0]) * 6 - 1) * 1e6; assert n >= 20 and abs(ppm - 50) < 12, (n, ppm); return f"{ppm:.1f} ppm measured after {130000 / 6e4:.1f} ms, better with time"
@cat(23, "time scaled 1:1000")
def ppsdrift():
    b = Board(); A = b.chip(); logs = []
    for i, per in enumerate((60000.0, 60003.0)): w, _ = G("count", N=1); logs.append(b.eng(A, w, in_base=i, evA=rel(0, "rise"))[1]); b.net(f"p{i}", (A, i), pull=0); b.model(Wave([x for k in range(6) for x in ((500 + 37 * i + k * per, {f"p{i}": 1}), (700 + 37 * i + k * per, {f"p{i}": 0}))]))
    b.run(310000); d = [y - x for x, y in zip(*logs)]; assert d == [37 + 3 * k for k in range(6)], d
@cat(60)
def pwm():
    b = Board(); A = b.chip(); w, _ = load("servo"); e, _ = b.eng(A, w, [13], [70], side_base=13, side_count=1); e.r[3] = 600; w, _ = G("edge_rx"); _, r = b.eng(A, w, in_base=0, evA=ANY); w, _ = G("count", N=100); _, k = b.eng(A, w, in_base=1, evA=rel(0, "rise")); b.net("p", (A, 13), pull=0); b.net("a", (A, 0), pull=0); b.net("f", (A, 1), pull=0); e2 = Edges(b, "p"); b.model(Wave([x for i in range(12) for x in ((900 + 2000 * i, {"a": 1}), (900 + 2000 * i + 730, {"a": 0}))])); b.model(lambda c, lv: {"f": int(c * 7.5 / 60 % 1 < .5)}); b.run(26000)
    hi = [d for v, d in e2.steps() if v]; assert all(abs(x - 70) < 5 for x in hi[1:]) and len(hi) > 30 and {round(x + y, -1) for (_, x), (_, y) in zip(e2.steps()[1:9:2], e2.steps()[2:10:2])} == {600}, e2.steps()[:6]; assert all(abs(d - (730 if v else 1270)) < 2 for v, d in runs(r)) and all(y - x == 800 for x, y in zip(k, k[1:])) and len(k) > 25, (runs(r)[:4], k[:3])
@cat(61, "25 kHz PWM and tachometer")
def fan():
    b = Board(); A = b.chip(); w, _ = load("servo"); e, _ = b.eng(A, w, [13], [900], side_base=13, side_count=1); e.r[3] = 2400; w, _ = G("count", N=2); _, k = b.eng(A, w, in_base=0, evA=rel(0, "fall")); b.net("p", (A, 13), pull=0); b.net("tach", (A, 0)); e2 = Edges(b, "p"); b.model(lambda c, lv: {"tach": int(c % 6000 < 3000)}); b.run(60000); s = e2.steps()[2:]; assert all(abs(d - (900 if v else 1500)) < 6 for v, d in s) and len(s) > 40, s[:5]; assert all(y - x == 12000 for x, y in zip(k, k[1:])) and len(k) >= 4, k
@cat(63)
def owod():
    rom = [0x28, 1, 2, 3, 4, 5, 6]; c8 = 0
    for x in rom:
        c8 ^= x
        for _ in range(8): c8 = c8 >> 1 ^ (0x8C if c8 & 1 else 0)
    rom.append(c8); b = Board(); A = b.chip(); w, l = G("ow", RL=280, PS=34, RR=160, W0=30, W1=3, REC=10, RS=2); _, rx = b.eng(A, w, [5], [l["reset"], l["wbyte"] | 0x33 << 7] + [l["rbyte"]] * 8, in_base=5, out_base=5, set_base=5, div=15, od=32, init_val={5: 1}); b.net("dq", (A, 5)); s = dict(p=1, t=0, on=0, sh=[], out=[], lo=(0, 0)); U = 60
    def dev(c, lv):
        d = lv["dq"]; me = s["lo"][0] <= c < s["lo"][1]
        if s["p"] and not d and not me:
            s["t"] = c
            if s["on"] and len(s["sh"]) == 8 and s["out"]: s["lo"] = (c, c + 3 * U) if s["out"].pop(0) == 0 else (0, 0); s["rd"] = 1
        if d and not s["p"]:
            n = (c - s["t"]) / U
            if 48 <= n <= 80: s.update(on=1, sh=[], rd=0, lo=(c + 3 * U, c + 13 * U), out=[y for x in rom for y in bitsof(x, 8)])
            elif s["on"] and len(s["sh"]) < 8 and c > s["lo"][1] + 5: s["sh"].append(int(n < 2)); assert n < 2 or 6 <= n < 16, n
        s["p"] = d; return {"dq": 0 if s["lo"][0] <= c < s["lo"][1] else None}
    b.model(dev); b.run(60 * (120 + 9 * 8 * 11 + 60)); assert rx[0] & 1 == 0 and bits_of(s["sh"]) == 0x33 and [bits_of(msb(x, 8)) for x in rx[1:]] == rom, (rx, s["sh"], rom)
@cat(89, "400 kHz")
def ws2811():
    px = [random.Random(i).randrange(1 << 24) for i in range(4)]; b = Board(); A = b.chip(); w, _ = load("ws2812", T1=3, T2=4, T3=3); b.eng(A, w, [13], [p << 8 for p in px], side_base=13, side_count=1, rev_pull=True, autopull=(24, True), div=15); b.net("d", (A, 13), pull=0); e = Edges(b, "d"); b.run(4 * 24 * 152 + 1500); s = [d for v, d in e.steps() if v]; assert [val([int(d > 70) for d in s[k:k + 24]]) for k in range(0, 96, 24)] == px, len(s); assert all(abs(d - (105 if d > 70 else 45)) < 4 for d in s), set(s); return "T0H 0.75 us, T1H 1.75 us" 
@cat(125, "controller, 48 kHz, 2 x 32 bits, both channels")
def i2s():
    r = random.Random(125); d = [r.getrandbits(32) for _ in range(12)]; b = Board(); A = b.chip(); w, _ = G("i2s", D=1); b.eng(A, w, [13, 14, 15], [rev32(x) for x in d], out_base=13, side_base=14, side_count=2, div=60 / 3.072 / 4, autopull=(32, True)); [b.net(n, (A, p), pull=0) for n, p in (("sd", 13), ("ck", 14), ("ws", 15))]; s = dict(p=0, w=0, cur=[], out=[], t=[])
    def dac(c, lv):
        if lv["ck"] and not s["p"]:
            s["t"].append(c); s["cur"].append(lv["sd"])
            if lv["ws"] != s["w"]: s["out"].append((s["w"], val(s["cur"]), len(s["cur"]))); s["cur"] = []
            s["w"] = lv["ws"]
        s["p"] = lv["ck"]
    b.model(dac); b.run(12 * 32 * 19.6 + 900); assert s["out"][:11] == [(i & 1, x, 32) for i, x in enumerate(d[:11])], (s["out"][:3], [hex(x) for x in d[:3]]); f = (len(s["t"]) - 1) / (s["t"][-1] - s["t"][0]) * 60; assert abs(f - 3.072) < .02, f
def clocked(mhz, tx, rx, od=0):
    b = Board(); A = b.chip(); P = 60 / mhz; w, _ = G("ckio"); _, r = b.eng(A, w, [13], pack(tx + [1] * (-len(tx) % 32)), in_base=0, out_base=13, autopull=(32, False), autopush=(32, False)); [b.net(n, (A, p), pull=0) for n, p in (("d", 0), ("ck", 1), ("o", 13))]; got = []; s = dict(p=0); n = max(len(tx), len(rx)) + 40
    def m(c, lv):
        t = (c - 300) / P; k = int(t) if t >= 0 else -1; ck = int(t >= 0 and t % 1 >= .5)
        if ck and not s["p"]: got.append(lv["o"])
        s["p"] = ck; return {"ck": ck, "d": rx[k] if 0 <= k < len(rx) else 1}
    b.model(m); b.run(300 + n * P + 600); g = [y for x in r for y in msb(x, 32)]; assert g[:len(rx)] == rx[:len(g)] and len(g) >= len(rx) // 32 * 32, (g[:16], rx[:16]); i = next((i for i in range(3) if got[i:i + len(tx)] == tx), None); assert i is not None, (got[:20], tx[:20])
@cat(25, "raw bit stream both ways on the clock of the line unit; frame search and CRC-6 in the host, as for E1")
def t1(): r = random.Random(25); f = lambda s: [x for k in range(3) for x in [(0, 1, 0)[k]] + [r.randrange(2) for _ in range(192)]]; clocked(1.544, f(1), f(2))
@cat(86, "1 Mbit/s; flags, zero insertion and CRC-16 in the host")
def hdlc():
    def fr(d):
        d = d + le(crc16(d, 0x8408) ^ 0xFFFF); o = []; n = 0
        for x in L8(*d):
            o.append(x); n = n + 1 if x else 0
            if n == 5: o.append(0); n = 0
        return L8(0x7E) + o + L8(0x7E)
    clocked(1.0, fr([3, 0x3F, 0xFF, 0xFE, 0x7E]), fr([1, 0x73, 0xFF, 0xFF, 0]))
def bmc(bs, lv=0):
    o = []
    for x in bs: lv ^= 1; o.append(lv); lv ^= x; o.append(lv)
    return o
def unbmc(e, T, t_end):
    """decoder with its own idea of time: distances between edges, T = one bit"""
    d = [b2 - a for a, b2 in zip(e, e[1:])]; o = []; i = 0
    while i < len(d):
        if d[i] > .75 * T: o.append(0); i += 1
        else: o.append(1); i += 2
    return o
@cat(115, "300 kbit/s, both directions; 4b5b and CRC-32 in the host")
def usbpd():
    r = random.Random(115); f = lambda: [0, 1] * 32 + [r.randrange(2) for _ in range(100)] + [0, 1, 1, 0, 1]; t, z = f(), f(); b = Board(); A = b.chip(); w, _ = G("raw_tx"); hb = bmc(t); b.eng(A, w, [13], pack(hb + [hb[-1]] * (-len(hb) % 32)), out_base=13, div=100, autopull=(32, True)); w, _ = G("bmc_rx", Q=150); _, rx = b.eng(A, w, in_base=0, evA=ANY); b.net("cc", (A, 13), pull=0); b.net("rx", (A, 0), pull=0); e = Edges(b, "cc"); ev = levels(bmc(z), 400, 100.8, "rx"); b.model(Wave([(0, {"rx": 0})] + ev, 0, 3)); b.run(len(hb) * 100 + 2500)
    ed = [c for c, v in e.e]; ed = ed[1:] if e.e[0][1] == 0 else ed; g = unbmc(ed, 200, 0); assert g[:len(t) - 1] == t[:-1], (g[:20], t[:20]); n = rx[-1]; m = [y for x in rx[:-2] for y in msb(x, 32)] + msb(rx[-2], n % 32 or 32); assert abs(n - len(z)) <= 1 and m[:len(z) - 1] == z[:-1], (n, len(z), m[:20], z[:20])
@cat(129, "transmitter at 32 kHz with preambles; receiver: test spdif_rx")
def aes3():
    r = random.Random(129); PRE = {"B": "11101000", "M": "11100010", "W": "11100100"}; hb = []; lv = 0; sub = []
    for k in range(8):
        pre = "B" if k == 0 else "W" if k & 1 else "M"; p = [int(x) ^ lv for x in PRE[pre]]; hb += p; lv = p[-1]; d = [r.randrange(2) for _ in range(27)]; d.append(sum(d) & 1); s = bmc(d, lv); hb += s; lv = s[-1]; sub.append((pre, d))
    b = Board(); A = b.chip(); w, _ = G("raw_tx"); T = 60 / 4.096; b.eng(A, w, [13], pack(hb), out_base=13, div=T, autopull=(32, True)); b.net("o", (A, 13), pull=0); e = Edges(b, "o"); b.run(len(hb) * T + 900); ed = [c for c, v in e.e][1:]; n = [round((y - x) / T) for x, y in zip(ed, ed[1:])]; assert set(n) <= {1, 2, 3} and all(abs((y - x) / T - k) < .15 for (x, y), k in zip(zip(ed, ed[1:]), n)), set(n); lvl = 1; h = []
    for k in n: h += [lvl] * k; lvl ^= 1
    assert h == hb[:len(h)] and len(h) >= len(hb) - 4 and len(ed) > 100, (h[:20], hb[:20])
@cat(104, "125 kbit/s data; the sync pulse is a timed pulse")
def psi5():
    r = random.Random(104); fr = [0, 0] + [r.randrange(2) for _ in range(10)]; fr.append(sum(fr[2:]) & 1); b = Board(); A = b.chip(); w, _ = G("pulse_tx"); b.eng(A, w, [13], play([(1, 27), (0, 100)], 1), out_base=13, div=60); w, _ = G("man_rx", Q=360); _, rx = b.eng(A, w, in_base=0, evA=ANY); b.net("sync", (A, 13), pull=0); b.net("i", (A, 0), pull=0); e = Edges(b, "sync"); b.model(Wave([(0, {"i": 0})] + levels([y for x in fr for y in (x, 1 - x)] + [0], 60 * 60, 242, "i"), 0, 8)); b.run(60 * 60 + 13 * 484 + 2500)
    p = [d for v, d in e.steps() if v]; assert abs(p[0] - 27 * 60) < 70, p; assert rx[-1] == 13 and [1 - x for x in msb(rx[-2], 13)] == fr, (rx, fr)

# ============================================================ storage, and the four tests of the older files that expected a host without any delay
def crc7(bs): c = val(crc_bits(bs, 9, 7)) if isinstance(crc_bits(bs, 9, 7), list) else crc_bits(bs, 9, 7); return c
class SdCard:
    """SD / eMMC card, native bus: answers every command, reads give a block on n lines, writes take one on DAT0"""
    def __init__(s, b, lanes, blk): s.l = lanes; s.blk = blk; s.p = 0; s.cmd = []; s.r = []; s.d = []; s.q = []; s.v = [None] * 5; s.log = []; s.w = None; s.wr = []; s.t = []; s.crc_ok = None; b.model(s)
    def __call__(s, c, lv):
        k = lv["clk"]
        if k and not s.p:
            s.t.append(c); x = lv["d0"]
            if s.cmd or not x and not s.r:
                s.cmd.append(x)
                if len(s.cmd) == 48:
                    q = s.cmd; s.cmd = []; assert q[1] == 1 and val(q[40:47]) == crc7(q[:40]), "command CRC"; n, a = val(q[2:8]), val(q[8:40]); s.log.append(n); h = [0, 0] + msb(n, 6) + msb(0x900, 32); s.r = [None] * 5 + h + msb(crc7(h), 7) + [1]
                    if n == 17:
                        L = [[] for _ in range(s.l)]
                        for i, y in enumerate(M8(*s.blk)): L[s.l - 1 - i % s.l].append(y)
                        L = [[0] + z + msb(crc_bits(z, 0x1021, 16), 16) + [1] for z in L]; s.d = [[None] * s.l] * 60 + [list(z) for z in zip(*L)]
                    if n == 24: s.w = []
            if s.w is not None and not s.r and (s.w or not lv["d1"]):
                s.w.append(lv["d1"])
                if len(s.w) == 1 + 8 * len(s.blk) + 17: z = s.w[1:-17]; s.crc_ok = val(s.w[-17:-1]) == crc_bits(z, 0x1021, 16); s.wr = [val(z[i:i + 8]) for i in range(0, len(z), 8)]; s.w = None
        if not k and s.p: r = s.r.pop(0) if s.r else None; d = s.d.pop(0) if s.d else [None] * s.l; s.q.append((c + 1, [r] + d))
        s.p = k
        while s.q and s.q[0][0] <= c: s.v = s.q.pop(0)[1]
        return {f"d{i}": s.v[i] if i < len(s.v) else None for i in range(6)}
def sdnat(lanes, first):
    blk = [random.Random(lanes).randrange(256) for _ in range(64)]; new = [x ^ 0x5A for x in blk]; b = Board(); cm = lambda n, a: (lambda h: [y for x in h + msb(crc7(h), 7) + [1] for y in (x, 1)])([0, 1] + msb(n, 6) + msb(a, 32)); z = M8(*new); dat = [y for x in [0] + z + msb(crc_bits(z, 0x1021, 16), 16) + [1] for y in (1, x)]; ops = [("w", [1] * 160)]
    for n, a in first: ops += [("w", cm(n, a)), ("r", 60)]
    nd = 1 + 512 // lanes + 17; ops += [("w", cm(17, 5)), ("r", 60 + nd + 24), ("w", cm(24, 6)), ("r", 60), ("w", [1] * 16 + dat + [1] * 16)]; NI = lanes + 1; th = 32 // NI * NI; rx = seq(b, ops, 2, bidir=True, R=1, NO=2, NI=NI, M=3, idle=0x3F, autopush=(th, True)); m = SdCard(b, lanes, blk); T = sum(len(o[1]) // 2 * 6 if o[0] == "w" else o[1] * 6 + o[1] * NI / th * 600 for o in ops) + 3000; b.run(T); W = list(rx); out = []
    for o in ops:
        if o[0] == "r":
            n = o[1] * NI; g = []
            while n > 0: k = min(n, th); g += msb(W.pop(0), k); n -= k
            if o[1] * NI % th == 0: W.pop(0)
            out.append([g[i:i + NI][::-1] for i in range(0, len(g), NI)])
    for (n, a), g in zip(first + [(17, 5)], out): r = [x[0] for x in g]; i = r.index(0); h = r[i:i + 48]; assert val(h[2:8]) == n and val(h[40:47]) == crc7(h[:40]), (n, h)
    g = [x[1:] for x in out[len(first)]]; i = next(i for i, x in enumerate(g) if x[0] == 0); L = list(zip(*g[i + 1:i + nd - 1])); assert all(val(x[-16:]) == crc_bits(list(x[:-16]), 0x1021, 16) for x in L); bs = [x for t in zip(*[y[:-16] for y in L[::-1]]) for x in t]; assert [val(bs[i:i + 8]) for i in range(0, 512, 8)] == blk; assert m.wr == new and m.crc_ok and m.log == [n for n, _ in first] + [17, 24], (m.log, m.wr[:4], new[:4]); assert min(y - x for x, y in zip(m.t, m.t[1:])) == 6
@cat(48, "10 MHz: commands with CRC-7, 4-bit block read with CRC-16 per line, 1-bit block write")
def sdnative(): sdnat(4, [(0, 0), (8, 0x1AA), (55, 0), (41, 0x40FF8000), (7, 0x10000), (55, 0), (6, 2)])
@cat(49, "10 MHz, 1 bit: commands, block read and write with CRC")
def emmc(): sdnat(1, [(0, 0), (1, 0x40FF8080), (3, 0x10000), (7, 0x10000)])
@cat(47, "sd_host against an independent card: CMD0, CMD8 with CRC-7, block read with CRC-16 checked by the engine")
def sdspi():
    D, NW = 2, 16; b = Board(); A = b.chip(); w, l = load("sd_host", D=D, NW=NW); C_ = lambda e, a=0: rev32(l[e] | a << 7); r = random.Random(47); blk = [r.randrange(256) for _ in range(4 * NW)]
    def cmd(n, a, tail): h = M8(0x40 | n, *a.to_bytes(4, "big")); f = h + msb(crc7(h), 7) + [1]; return [C_("cmd", tail), val(f[:32]), val(f[32:]) << 16]
    q = [C_("speed", 256 * 20), C_("clocks", 79), C_("speed", 256)] + cmd(0, 0, 0) + cmd(8, 0x1AA, 1) + cmd(17, 9, 0) + [C_("rblock", 30)]; st = dict(n=0, sh=[], out=[], v=1, p=0, q=[], pre=0, log=[])
    _, rx = b.eng(A, w, [13, 14, 15], q, in_base=0, out_base=13, set_base=13, set_count=2, side_base=15, side_count=1, rev_pull=True, autopull=(32, True), crc=dict(width=16, poly=0x1021, init=0, src="in"), init_val={13: 1, 14: 1}); [b.net(n, (A, p)) for n, p in (("mosi", 13), ("cs", 14), ("sck", 15), ("miso", 0))]
    def card(c, lv):
        k = lv["sck"]
        if k and not st["p"]:
            if lv["cs"]: st["pre"] += 1
            elif st["sh"] or not lv["mosi"]:
                st["sh"].append(lv["mosi"])
                if len(st["sh"]) == 48:
                    f = st["sh"]; st["sh"] = []; n = val(f[2:8]); assert val(f[40:47]) == crc7(f[:40]) and st["pre"] >= 74, "CRC-7 or too few clocks"; st["log"].append(n); st["out"] += M8(255, 1 if n != 17 else 0) + (M8(0, 0, 1, 0xAA) if n == 8 else M8(255, 255, 255, 0xFE, *blk) + msb(crc_bits(M8(*blk), 0x1021, 16), 16) if n == 17 else [])
        if not k and st["p"]: st["q"].append((c + 1, st["out"].pop(0) if st["out"] and not st["sh"] else 1))
        st["p"] = k
        while st["q"] and st["q"][0][0] <= c: st["v"] = st["q"].pop(0)[1]
        return {"miso": st["v"]}
    b.model(card); b.run(30000); assert rx[:4] == [1, 1, 0x1AA, 0] and b"".join(x.to_bytes(4, "big") for x in rx[4:4 + NW]) == bytes(blk) and rx[4 + NW] == 0, ([hex(x) for x in rx[:6]], st["log"], len(rx))
@cat(97, "5 MHz edges")
def quadenc():
    r = random.Random(97); s4 = [0, 1, 3, 2]; pos = 0; ev = [(0, {"a": 0, "b": 0})]; t = 200
    for k in range(400): pos += 1 if (k // 60) % 2 == 0 or r.random() < .1 else -1; ev.append((t, {"a": s4[pos % 4] & 1, "b": s4[pos % 4] >> 1})); t += 12
    b = Board(); w, l = load("quad"); _, rx = b.eng(b.chip(), w, in_base=0, evA=1 | 2 << 7, evB=1 | 1 << 3 | 2 << 7, wrap=(0, l["tab"] - 1)); b.net("a", (0, 0), pull=0); b.net("b", (0, 1), pull=0); W = Wave(ev); b.model(W); b.run(t + 50); b.hosts[0].q[0].append(0); b.run(1500); n = s4[(pos + 1) % 4]; W.ev.append((b.clk + 5, {"a": n & 1, "b": n >> 1})); b.run(2000); assert [x & 0xFFFFFFFF for x in rx] == [(pos + 1) & 0xFFFFFFFF], (rx, pos)
def camera(mhz, buffered):
    r = random.Random(134); P = 60 / mhz; N = 128 if not buffered else 64; px = [r.randrange(256) for _ in range(2 * N)]; ev = [(0, {**{f"d{i}": 0 for i in range(8)}, "ck": 0, "h": 0})]; t = 200; k = 0
    for ln in range(2):
        for i in range(N + 8 + (int(14000 / P) if buffered else 0)): act = 4 <= i < N + 4; v = px[k] if act else 0xEE; k += act; ev += [(t, {"ck": 0, "h": int(act), **{f"d{j}": v >> j & 1 for j in range(8)}}), (t + P / 2, {"ck": 1})]; t += P
    b = Board(); A = b.chip(); w, _ = load("dvp"); e, rx = b.eng(A, w, in_base=0, autopush=(32, bool(buffered)), **(dict(route=2) if buffered else {}))
    if buffered:
        t2 = SRC["la_store"].replace("set x, 63\ns:", f"top: set x, {N // 4 - 1}\ns:", 1).replace("d: set x, 63", f"d: set x, {N // 4 - 1}").replace("h: jmp h", "h: jmp top"); w = assemble(t2, {})[0]; _, rx = b.eng(A, w, autopull=(32, True), paired=True)
    [b.net(f"d{i}", (0, i), pull=0) for i in range(8)]; b.net("ck", (0, 8), pull=0); b.net("h", (0, 9), pull=0); b.model(Wave(ev)); b.run(t + 9000); assert b"".join(x.to_bytes(4, "big") for x in rx) == bytes(px), (len(rx), "missing words", [i for i in range(N // 2) if int.from_bytes(bytes(px[4 * i:4 * i + 4]), "big") not in rx])
@cat(134, "1.2 MHz pixel clock without pause (one endless read transaction); 6 MHz with a line buffer in the memory of an engine pair")
def dvp2(): protocols.KIND = "R"; camera(1.2, False); protocols.KIND = "A"; camera(6, True)

# IDs that the tests of the engine cover: name in sim/regress.py, risk.py, families.py
DONE = {1: "uart", 4: "i2c", 5: "i2c", 6: "usb_ls usb_ls_rx", 7: "usb_ls usb_ls_rx", 8: "eth10", 9: "jtag", 10: "swd", 11: "ps2", 12: "can", 13: "pps", 14: "irig", 15: "irig", 16: "irig", 24: "e1", 36: "i2c_hs", 40: "mii", 41: "rmii_rx", 58: "logic_analyser", 59: "pattern_gen", 62: "onewire", 87: "wiegand", 88: "ws2812", 91: "hub75", 92: "dht22", 98: "stepper", 99: "servo", 101: "dshot", 102: "dcc", 103: "sent", 107: "canfd canfd_rx", 108: "dali", 109: "arinc429", 110: "m1553", 111: "biss", 113: "endat", 116: "nec", 121: "cec", 124: "joybus", 126: "tdm", 127: "pdm", 128: "spdif_rx", 130: "hd44780", 131: "i8080", 132: "ieee1284", 133: "vga"}
NOTE.update({6: "packets only, sent and received; the answer to a token within 7.5 bit times is not run", 7: "packets only, as 6", 116: "time scaled 1:20", 87: "time scaled 1:20"})
def main():
    a = sys.argv[1:]; iss = "iss" in a; a = [int(x) for x in a if x != "iss"]
    if iss: board.Board.step, board.Board.run = _step, _run; cosim.Host = board.Host = lockhost.Iss_host; board.Board.cosim = False
    ids = a or sorted(C); seen = {}; ok = 0; t00 = time.time()
    for i in ids:
        f = C[i]
        if f not in seen:
            protocols.EXTRA = protocols.FULL; protocols.KIND = "A"; protocols.STAT.clear(); lockhost.TOTAL["undefined"].clear(); n0 = lockhost.TOTAL["clocks"]; t0 = time.time()
            try: x = f(); r = "PASS" + (f"  {x}" if isinstance(x, str) else "")
            except protocols.Unsupported as e: r = f"N/A   {e}"
            except cosim.Mismatch as e: r = f"DIFFERENCE {str(e)[:400]}"
            except Exception as e:
                import traceback; tb = traceback.extract_tb(e.__traceback__)[-1]; r = f"FAIL  {type(e).__name__} line {tb.lineno}: {str(e)[:int(os.environ.get('LONG', 260))]}"
            seen[f] = r + f"  ({lockhost.TOTAL['clocks'] - n0:,} clocks equal, {time.time() - t0:.0f} s)" + (" UNDEFINED " + lockhost.TOTAL["undefined"][0] if lockhost.TOTAL["undefined"] else "")
        r = seen[f]; ok += r.startswith("PASS"); print(f"{i:3d} {f.__name__:13s} {r}" + (f"  [{NOTE[i]}]" if NOTE[i] else ""), flush=True)
    print(f"{ok} of {len(ids)} pass; {lockhost.TOTAL['clocks']:,} chip clocks compared; {time.time() - t00:.0f} s; with the tests of the engine {len(set(C) | set(DONE))} of 134")
if __name__ == "__main__": main()
