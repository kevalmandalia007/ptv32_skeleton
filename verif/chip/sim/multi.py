"""Several different protocols at the same time on one chip, through one host on four wires. The chip is the real top level in lock-step with the
whole-chip simulator; the other side of every protocol is an independent chip in the plain simulator or a signal model.  usage: multi.py [NAME ...]"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lockhost, protocols, board, regress, random
from board import Board, load, rel, rev8, rev32
from regress import bytes_, crc_bits, can_frame, host_bits
from lockhost import Dut, Peer, TOTAL
S = {}
def scenario(f): S[f.__name__] = f; return f
class Bench(Board):
    """chip 0 is the device under test, all others are peers"""
    baud = int(os.environ.get("BAUD", 460800))
    def __init__(s, filt=0): super().__init__(); s.checks = []; s.filt = filt
    def chip(s):
        board.Host = Dut if not s.chips else Peer; k = super().chip(); board.Host = Dut
        if k == 0: s.hosts[0].filt = s.filt; s.hosts[0].rx_first = True
        return k
    def check(s, name, f): s.checks.append((name, f))
    def done(s):
        out = []
        for n, f in s.checks: assert f(), f"{n}: wrong data"; out.append(n)
        i = s.hosts[0].rtl; sim = i.both.sim; assert not sim.etx and not sim.emem, "error bit set"; return ", ".join(out)

# ------------------------------------------------------------ protocols with free pads; D = the chip under test
def uart(b, i, o, seed, n=12, baud=None):
    """full duplex without gaps; the peer uses the same program at 0.7 % other speed"""
    tx = [bytes_(n, seed), bytes_(n, seed + 50)]; rx = []; P = b.chip(); div = 1.5e6 / (baud or b.baud)
    for c, a, z, d, q in ((0, i, o, div, tx[0]), (P, 0, 13, div * 1.007, tx[1])):
        w, l = load("uart_fd", N=4, W0=4, NB=8); rx.append(b.eng(c, w, [z], [x << 1 | 1 << 9 for x in q], in_base=a, out_base=z, set_base=z, autopush=(9, False), rev_push=True, init_val={z: 1}, wrap=(l["top"], len(w) - 1), div=d)[1])
    b.net(f"u{o}", (0, o), (P, 0)); b.net(f"v{o}", (P, 13), (0, i)); dec = lambda r: [x >> 23 & 255 for x in r]; b.check("UART both ways", lambda: dec(rx[0]) == tx[1] and dec(rx[1]) == tx[0])
def i2c(b, sda, role="controller", div=3.75):
    P = b.chip(); C, T_ = (0, P) if role == "controller" else (P, 0); c0, t0 = (sda, 5) if role == "controller" else (5, sda); w, l = load("i2c_ctrl", QL=4, QH=5, T=4000); W = lambda c, d=0: l[c] | rev8(d) << 7
    cmds = [W("start"), W("write", 0xA0), W("write", 0x11), W("write", 0x22), W("start"), W("write", 0xA1), W("read"), l["read"] | 1 << 7, W("stop"), W("start"), W("write", 0xB0), W("stop")]
    def ctrl(): return b.eng(C, w, [c0, c0 + 1], cmds, in_base=c0, out_base=c0, set_base=c0, side_base=c0 + 1, side_count=1, div=div, od=3 << c0, init_val={c0: 1, c0 + 1: 1})[1]
    def tgt(): v, _ = load("i2c_target", ADDR=0x50); return b.eng(T_, v, [t0], [0xC5 << 24, 0x3E << 24], in_base=t0, out_base=t0, set_base=t0, rev_pull=True, od=1 << t0, init_val={t0: 1}, evA=("rel", 0, "fall", 1, 1))[1]
    ra, rb = ctrl(), tgt(); b.net("sda", (C, c0), (T_, t0)); b.net("scl", (C, c0 + 1), (T_, t0 + 1))
    b.check("I2C " + role, lambda: [x & 255 for x in ra] == [0, 0, 0, 0, 0xC5, 0x3E, 1] and [x & 255 for x in rb] == [0x11, 0x22])
def spi(b, i, o, role="controller", D=4, n=16):
    """controller: MISO on i, MOSI / SCK / CS on o..o+2; target: MOSI / SCK / CS on i..i+2, MISO on the uio pad o. The target cannot make the bus wait,
    so it moves four bytes per word: single bytes would need a word every 110 clocks, the host link carries one per 133"""
    P = b.chip(); C, T_ = (0, P) if role == "controller" else (P, 0); ci, co, ti, to = (i, o, 0, 5) if role == "controller" else (0, 13, i, o); tx, rep = bytes_(n, 3), bytes_(n, 4); w, l = load("spi_ctrl", D=D)
    def ctrl(): return b.eng(C, w, [co, co + 1, co + 2], [rev32(n * 8 - 1)] + [x << 24 for x in tx], in_base=ci, out_base=co, set_base=co + 2, side_base=co + 1, side_count=1, rev_pull=True, autopull=(8, True), autopush=(8, True), wrap=(l["loop"], len(w) - 1), init_val={co + 2: 1})[1]
    def tgt():
        v, m = load("spi_tgt"); th = 32 if role == "target" else 8; pack = lambda q: [int.from_bytes(bytes(q[k:k + 4]), "big") for k in range(0, len(q), 4)] if th == 32 else [x << 24 for x in q]; e, r = b.eng(T_, v, [to], pack(rep)[2:], in_base=ti, out_base=to, set_base=to, rev_pull=True, autopull=(th, False), autopush=(th, False), side_base=to, side_count=1, side_roles=[1, 0, 0, 0, 0], wrap=(m["bit"], m["desel"] - 1), evA=rel(2, "rise"))
        e.txf += pack(rep)[:2]; b.want = pack(tx) if th == 32 else tx; return r
    ra, rb = ctrl(), tgt()
    for k, nm in enumerate(("mosi", "sck", "cs")): b.net(nm, (C, co + k), (T_, ti + k))
    b.net("miso", (T_, to), (C, ci)); b.check("SPI " + role, lambda: ra == rep and rb == b.want)
def ws2812(b, o):
    P = b.chip(); px = [random.Random(k).randrange(1 << 24) for k in range(6)]; w, _ = load("ws2812", T1=3, T2=4, T3=3); b.eng(0, w, [o], [p << 8 for p in px], side_base=o, side_count=1, rev_pull=True, autopull=(24, True), div=7.5)
    w, _ = load("ws2812_rx", SAMPLE=33, RESET=2400); _, rx = b.eng(P, w, in_base=0, autopush=(24, False)); b.net("led", (0, o), (P, 0)); b.check("WS2812 LEDs", lambda: [x & 0xFFFFFF for x in rx] == px)
def pps(b, o):
    P_, W_ = 3000, 400; P = b.chip(); w, _ = load("pps_gen"); e, _ = b.eng(0, w, [o], set_base=o); e.r[:2] = P_ - W_ - 6, W_ - 3; w, _ = load("pps_rx"); _, rx = b.eng(P, w, in_base=0, autopush=(32, True)); b.net("pps", (0, o), (P, 0))
    ts = lambda: [rx[k] | rx[k + 1] << 32 for k in range(0, len(rx) - 1, 2)]; b.check("exact pulse", lambda: len(ts()) > 3 and {y - x for x, y in zip(ts(), ts()[1:])} == {P_})
JT = [0x4BA00477, 0x1234A0F7]
def jtag_words():
    bits = lambda v, n: [v >> i & 1 for i in range(n)]; c, marks = [(1, 0)] * 5 + [(0, 0)], []
    def shift(ir, bs): c.extend([(1, 0)] + [(1, 0)] * ir + [(0, 0)] * 2); marks.append((len(c), len(bs))); c.extend((int(i == len(bs) - 1), x) for i, x in enumerate(bs)); c.extend([(1, 0), (0, 0)])
    shift(0, [0] * 64); shift(1, bits(15, 4) + bits(8, 4)); shift(0, [0] + bits(0xA5, 8)); shift(0, [0] + bits(0x3C, 8)); shift(1, bits(255, 8)); shift(0, bits(0b1011001, 7) + [0, 0])
    return c, marks, [len(c) - 1] + [sum((t | d << 1) << 2 * i for i, (t, d) in enumerate(c[k:k + 16])) for k in range(0, len(c), 16)]
def jtag(b, role, i=0, o=13):
    """probe: TDO on i, TMS / TDI / TCK on o..o+2, a chain of two devices; device: TDI / TCK / TMS on i..i+2, TDO on the uio pad o, second in the chain"""
    c, marks, words = jtag_words(); D = 4; hc, hi, ho = (0, i, o) if role == "probe" else (b.chip(), 0, 13)
    w, l = load("jtag_host", D=D); _, rx = b.eng(hc, w, [ho, ho + 1, ho + 2], words, in_base=hi, out_base=ho, out_count=2, side_base=ho + 2, side_count=1, autopull=(32, True), autopush=(32, True), div=3, wrap=(l["loop"], len(w) - 1))
    def tap(k, ib, op, idc): v, _ = load("jtag_tap", IDM=rev32(idc)); b.eng(k, v, [op], in_base=ib, out_base=op, paired=True, evA=rel(1, "rise"), evB=rel(1, "fall"), init_val={op: 1}, init_dir={op: 1})
    B = b.chip(); tap(B, 1, 6, JT[0]); C, ci, co = (0, i, o) if role == "device" else (b.chip(), 1, 6); tap(C, ci, co, JT[1])
    b.net("tms", (hc, ho), (B, 3), (C, ci + 2)); b.net("tck", (hc, ho + 2), (B, 2), (C, ci + 1)); b.net("tdi", (hc, ho + 1), (B, 1)); b.net("mid", (B, 6), (C, ci)); b.net("tdo", (C, co), (hc, hi))
    def ok():
        tdo = []
        for k, v in enumerate(rx): n = 32 if k < len(rx) - 1 else len(c) - 32 * (len(rx) - 1); tdo += [v >> n - 1 - j & 1 for j in range(n)]
        sh = [sum(x << j for j, x in enumerate(tdo[a:a + n])) for a, n in marks]; return sh[0] == JT[1] | JT[0] << 32 and sh[1] == 0x11 and sh[3] >> 1 & 255 == 0xA5 and sh[5] == 0b1011001 << 2
    b.check("JTAG " + role, ok)
def swd(b, dio, ck):
    par = lambda v: bin(v).count("1") & 1; ID = 0x2BA01477; P = b.chip()
    def req(ap, r, a, bad=0): a2, a3 = a >> 2 & 1, a >> 3 & 1; return 1 | ap << 1 | r << 2 | a2 << 3 | a3 << 4 | ((ap + r + a2 + a3) & 1 ^ bad) << 5 | 128
    s = [0, req(0, 1, 0), req(0, 0, 4), 0x50000000, par(0x50000000), req(0, 1, 4)]; w, _ = load("swd_host", D=9)
    _, rx = b.eng(0, w, [dio, ck], s, in_base=dio, out_base=dio, set_base=dio, side_base=ck, side_count=2, side_roles=[0, 2, 0, 0, 0], autopull=(32, True), rev_push=True, init_dir={dio: 1}); w, _ = load("swd_tgt", DPIDR=ID)
    b.eng(P, w, [5], in_base=5, out_base=5, set_base=5, side_base=5, side_count=1, side_roles=[2, 0, 0, 0, 0], paired=True, evA=rel(1, "rise"), crc=dict(width=1, poly=1, init=0, src="out"))
    b.net("dio", (0, dio), (P, 5)); b.net("swck", (0, ck), (P, 6)); b.check("SWD probe", lambda: [rev32(x) if k in (0, 3, 4) else x for k, x in enumerate(rx)][:4] == [4, ID, par(ID) << 31, 4])
CRC15 = dict(width=15, poly=0x4599, init=0)
def can(b, i, o, role):
    """1 Mbit/s; rx: the chip receives and acknowledges, tx: it sends and gets the acknowledge"""
    BT, TS = 60, 45; P = b.chip(); f, g = can_frame(0x155, [0xA5, 0x5A, 3]); (tc, ti, to), (rc, ri, ro) = ((0, i, o), (P, 0, 13)) if role == "sender" else ((P, 0, 13), (0, i, o))
    def snd(): w, _ = load("can_tx", TS=TS, TR=BT - TS - 6, BT=BT, IDLE=11 * BT); return b.eng(tc, w, [to], host_bits(f), out_base=to, set_base=to, in_base=ti, autopull=(32, True), crc=dict(CRC15, src="out"), init_val={to: 1}, init_dir={to: 1})[1]
    def rcv(): w, _ = load("can_rx", BT=BT, TS=TS, HS=5, RS=5, IDLE=10 * BT + BT // 2); return b.eng(rc, w, [ro], in_base=ri, set_base=ro, autopush=(32, False), paired=True, evA=rel(0, "fall"), crc=dict(CRC15, src="in"), init_val={ro: 1})[1]
    ra, rb = snd(), rcv(); val = lambda bs: int("".join(map(str, bs)), 2); b.net("canbus", (tc, to), (tc, ti), (rc, ro), (rc, ri)); b.check("CAN " + role, lambda: ra == [0] and rb == [val(g[:32]), val(g[32:]), 0])
def usb(b, o):
    """low speed, one packet, sampled in the middle of every bit"""
    bs = [x >> i & 1 for x in [0x80, 0x4B, 0xFF, 0xFF, 0x7F] for i in range(8)]; w, _ = load("usb_ls_tx"); b.eng(0, w, [o, o + 1], host_bits(bs), out_base=o, out_count=2, set_base=o, set_count=2, div=4, autopull=(32, True), init_val={o: 0, o + 1: 1})
    b.net("dp", (0, o)); b.net("dn", (0, o + 1)); lv_, t0 = [], []
    def smp(c, lv):
        if not t0 and lv["dp"] and not lv["dn"]: t0.append(c)
        if t0 and (c - t0[0]) % 40 == 20: lv_.append((lv["dp"], lv["dn"]))
    def ok():
        out, ones, prev = [], 0, (0, 1)
        for x in lv_:
            if x == (0, 0): break
            y = int(x == prev); prev = x
            if ones == 6:
                if y: return False
                ones = 0; continue
            out.append(y); ones = ones + 1 if y else 0
        return out == bs
    b.model(smp); b.check("USB low speed", ok)
def eth10(b, o):
    import zlib
    body = bytes(range(20)); fr = b"\x55" * 3 + b"\xd5" + body + zlib.crc32(body).to_bytes(4, "little"); bs = [x >> i & 1 for x in fr for i in range(8)]; enc = [sum(x << 2 * i | (1 - x) << 2 * i + 1 for i, x in enumerate(bs[k:k + 16])) for k in range(0, len(bs), 16)]
    P = b.chip(); w, _ = load("eth10_tx", NLP=20, IFG=200); e, _ = b.eng(0, w, [o, o + 1], [len(enc) - 1], out_base=o, out_count=2, set_base=o, set_count=2, paired=True); w, l2 = load("eth10_rx", T=8)
    for i, v in enumerate(enc + [0]): e.mem[64 + i] = v
    _, rx = b.eng(P, w, in_base=0, autopush=(32, False), rev_push=True, wrap=(l2["w0"], l2["eop"] - 1)); b.net("ep", (0, o), (P, 0)); b.net("en", (0, o + 1)); full = len(bs) // 32
    b.check("10BASE-T frame", lambda: any(rx[i:i + full] == [int.from_bytes(fr[4 * k:4 * k + 4], "little") for k in range(full)] for i in range(len(rx))))

# ------------------------------------------------------------ what runs together
@scenario
def the_three_required():
    """UART + I2C + SPI + LEDs, spike filter on the I2C pads"""
    b = Bench(filt=1); b.chip(); uart(b, 0, 13, 1); i2c(b, 5); spi(b, 1, 14); ws2812(b, 17); b.run(16000); return b.done()
@scenario
def target_roles():
    """the chip plays the device in I2C and SPI, beside a UART and an exact pulse"""
    b = Bench(filt=1); b.chip(); uart(b, 0, 13, 2); i2c(b, 5, "target"); spi(b, 1, 9, "target", D=6); pps(b, 14); b.run(16000); return b.done()
@scenario
def debug_probe():
    """JTAG + SWD probes with a serial console and a CAN sender"""
    b = Bench(); b.chip(); uart(b, 1, 18, 3); jtag(b, "probe", 0, 13); swd(b, 5, 16); can(b, 2, 8, "sender"); b.run(16000); return b.done()
@scenario
def two_long_programs():
    """CAN receiver (87 words) and JTAG device (73 words), each with its neighbour's memory"""
    b = Bench(); b.chip(); can(b, 0, 13, "receiver"); jtag(b, "device", 1, 5); b.run(9000); return b.done()
@scenario
def stretch_goals():
    """10BASE-T sender with a borrowed memory + USB low speed + UART"""
    b = Bench(); b.chip(); eth10(b, 13); usb(b, 15); uart(b, 0, 17, 4); b.run(9000); return b.done()
if __name__ == "__main__":
    bad = 0; t00 = time.time()
    for nm in sys.argv[1:] or S:
        t0 = time.time(); n0 = TOTAL["clocks"]; TOTAL["undefined"].clear(); protocols.STAT.clear()
        try: r = "PASS  " + S[nm]()
        except AssertionError as e: r = f"FAIL  {e}"; bad += 1
        except Exception as e: import traceback; r = f"FAIL  {type(e).__name__}: {str(e)[:500]} {traceback.extract_tb(e.__traceback__)[-1]}"; bad += 1
        print(f"{nm:20s} {r}  ({protocols.STAT.get('words', 0)} host words, {TOTAL['clocks'] - n0:,} clocks equal{', then undefined: ' + TOTAL['undefined'][0] if TOTAL['undefined'] else ''}, {time.time() - t0:.0f} s)", flush=True)
    print("failures:", bad); sys.exit(bad)
