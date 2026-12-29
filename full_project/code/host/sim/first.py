"""Done-when of build 2: over the four host wires only: identify, boot, load a UART, run, talk, interrupt, status."""
import sys; from rp2350 import *; sys.path.insert(0, "/".join(os.path.abspath(__file__).split("/")[:-3]) + "/sim"); from board import load; import ptv
def config(words, **k):
    c = ptv.Chip(); return c.add(words, k, [])
def main(T=4.0, jitter=0, seed=1):
    w, l = load("uart_fd", N=4, W0=4, NB=8); e = config(w, in_base=0, out_base=13, set_base=13, autopush=(9, False), rev_push=True, init_val={13: 1}, wrap=(l["top"], len(w) - 1), div=1.0)
    link = Link(T, 88, jitter, seed); a = Api(link); chip = Rtl(); line = [1]; ui = lambda t: line[0]
    log = {}
    def low(t, o): line[0] = o[0] & 1; log.setdefault("tx", []).append(line[0])            # uo_out[0] = P13 wired back to ui_in[0]: loopback
    def session():
        i = yield from a.info(); assert i == dict(flags=0, dropped=0, clash=0, id=0x3213), i
        yield from a.boot(0, e); yield from a.load(0, w); msg = b"Hello, PTV-32!"; t = [(x << 1) | 1 << 9 for x in msg]
        yield from a.push(0, t[:2]); yield from a.set_ctrl(run=1, irq_rx=1); got = []; yield from a.push(0, t[2:4])
        while not link.look(): yield link.wait(8)                                            # interrupt line: a byte is there
        got += yield from a.exchange(0, t[4:]); got += yield from a.pop(0, 4)
        st = yield from a.status(); i = yield from a.info(); return bytes(x >> 23 & 255 for x in got), st[0], i
    r = drive(chip, link, session(), ui, watch=low); return r, chip.t
if __name__ == "__main__":
    for T, j in ((4.0, 0), (4.37, 0), (6, 0), (8, 0), (4.0, 300)):
        r, t = main(T, j); print(f"SCK {60 / T:.1f} MHz, pauses up to {j / 60:.0f} us: {r[0]} {r[1]} dropped {r[2]['dropped']} clash {r[2]['clash']} in {t / 60:.0f} us")
