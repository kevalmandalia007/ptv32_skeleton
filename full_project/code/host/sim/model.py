"""Clock-exact Python model of the host block, the bus and the FIFOs, written from host/register-map.md: transactions as lists of bits, FIFOs as lists.
It keeps no shift register, no address counter bits and no strobes of the RTL, only "event X happens N clocks after edge Y"."""
REG, FIFO, MEM = 0, 1, 2
M32 = 0xFFFFFFFF
class Model:
    def __init__(s):
        s.prev = 0; s.bits = []; s.open = False; s.cmd = 0; s.addr = 0; s.advance = 0; s.ctl = 0; s.owner = 0; s.flags = 0
        s.tx = [[] for _ in range(4)]; s.rx = [[] for _ in range(4)]; s.pend = [0] * 4; s.cause = [0] * 4; s.etx = s.emem = 0; s.line = 0; s.last = 0
        s.flight = None                              # (word, set of TX FIFOs) on the bus
        s.evt = []                                   # finished words: [age, ...]
        s.stream = [0] * 32                          # the last 32 bits that MISO will repeat
        s.mosi_d = 0
    def room(s, k): return len(s.tx[k]) + (1 if s.flight and k in s.flight[1] else 0) < 2
    def host_word(s, k): return bool(s.rx[k] and s.rx[k][0][1] & 16)
    def status(s, halted): return sum(s.host_word(k) << 28 + k | len(s.tx[k]) << 20 + 2 * k | s.pend[k] << 16 + k | (halted >> k & 1) << 12 + k | s.cause[k] << 3 * k for k in range(4))
    def clock(s, i):
        """i: dict of the inputs of this clock. Returns the outputs visible in this clock, then moves on."""
        sp, R, W = s.cmd & 3, s.cmd >> 2 & 1, s.cmd >> 3 & 1
        data = s.open; eng = s.addr >> 6
        between = data and not s.bits
        ready = 1
        if sp == FIFO: ready = int((not W or s.room(eng)) and (not R or s.host_word(eng)))
        miso = s.line if i["cs"] else ready if between and not i["sck"] else s.stream[0]
        o = dict(miso=miso, run=s.ctl & 15, pause=s.ctl >> 4 & 15, on=s.ctl >> 8 & 15, owner=s.owner, flags=s.flags, step=0, mem=None,
                 txl=[len(q) for q in s.tx], rxl=[len(q) for q in s.rx], tags=[q[0][1] if q else 0 for q in s.rx], heads=[q[0] if q else None for q in s.tx], bus=s.flight and s.flight[0])
        # ---- a word that was completed one clock ago is taken now; two clocks ago: in memory
        take = None; hset = hclr = 0; push = None
        for e in list(s.evt):
            if e[0] == 1:
                take = e
                if e[1] == "head": s.next_cmd = (e[2] >> 16 & 15, e[2] & 255)
                else:
                    _, _, w, c, a = e
                    if c & 8 and c & 3 == REG:
                        if a & 3 == 0: o["step"] = w >> 12 & 15; s.new_ctl = w & 0xFFF | (w >> 16 & 0xFF) << 12
                        if a & 3 == 1: s.new_owner = w
                        if a & 3 == 2: hset, hclr = w & 255, w >> 8 & 255
                    if c & 8 and c & 3 == FIFO: push = (w, {a >> 6})
            if e[0] == 2:
                if e[1] == "word" and e[3] & 8 and e[3] & 3 == MEM: o["mem"] = (e[4], e[2])
                s.evt.remove(e); s.advance = e[1] == "word"
        # ---- serial side
        rise = i["sck"] and not s.prev and not i["cs"]; pop = None; clear = None; load = None
        if rise:
            if not s.open and not s.bits: load = s.status(i["halted"])
            if between and R:                        # the read data replaces what MISO would repeat
                load = 0
                if sp == FIFO: load = s.rx[eng][0][0] if s.rx[eng] else None; pop = eng
                if sp == REG:
                    a = s.addr & 3
                    if a == 0: load = s.status(i["halted"]); clear = "irq"
                    if a == 1: load = sum(((i["pc"] >> 7 * k & 127) | (i["paused"] >> k & 1) << 7) << 8 * k for k in range(4))
                    if a == 2: load = s.flags | s.etx << 8 | s.emem << 9 | 0x3213 << 16; clear = "err"
        # ---- link between engines: round robin, not in a clock that the host uses
        serve = None
        if take is None and pop is None:
            for d in range(1, 5):
                k = (s.last + d) & 3; t = {j for j in range(4) if s.rx[k] and s.rx[k][0][1] >> j & 1 and s.room(j)}
                if t: serve = (k, t); break
        # ======== the clock edge ========
        nx_line = int(bool(any(s.pend) or i["halted"] or s.etx or s.emem or any(s.host_word(k) and s.ctl >> 12 + k & 1 for k in range(4)) or any(s.room(k) and s.ctl >> 16 + k & 1 for k in range(4))))
        for k in range(4):
            s.pend[k] = 1 if i["irq"] >> k & 1 else 0 if clear == "irq" else s.pend[k]
            if i["irq"] >> k & 1: s.cause[k] = i["cause"] >> 3 * k & 7
        full = s.flight is not None and any(len(s.tx[k]) == 2 for k in s.flight[1])
        s.etx = int(full or (s.etx and clear != "err")); s.emem = int(i["clash"] or (s.emem and clear != "err"))
        s.flags = s.flags & ~(i["fclr"] | hclr) | i["fset"] | hset
        s.line = nx_line
        bus = serve and s.rx[serve[0]][0][0]
        arrive = [s.flight and k in s.flight[1] and len(s.tx[k]) < 2 for k in range(4)]
        for k in range(4):
            if i["eat"] >> k & 1 and s.tx[k]: s.tx[k].pop(0)
            if arrive[k]: s.tx[k].append(s.flight[0])
        for k in range(4):
            q = s.rx[k]; room = len(q) < 2
            if q:
                t = q[0][1]
                if serve and serve[0] == k: t &= ~sum(1 << j for j in serve[1])
                if pop == k: t &= ~16
                q[0] = (q[0][0], t)
                if not t: q.pop(0)
            if i["push"] >> k & 1 and room: q.append((i["din"][k], i["dtag"] >> 5 * k & 31))
        if serve: s.last = serve[0]
        s.flight = push or ((bus, serve[1]) if serve else (take[2] if take[1] == "word" else None, set()) if take else None)
        if hasattr(s, "new_ctl"): s.ctl = s.new_ctl; del s.new_ctl
        if hasattr(s, "new_owner"): s.owner = s.new_owner; del s.new_owner
        for e in s.evt: e[0] += 1
        if s.advance:
            a = s.addr; s.addr = (a & 0xC0 | (a + 1) & 63) if s.cmd & 3 == FIFO else (a + 1) & 255; s.advance = 0
        opened = s.open
        if hasattr(s, "next_cmd"): s.cmd, s.addr = s.next_cmd; del s.next_cmd; opened = True
        if rise:
            s.stream = s.stream[1:] + [s.mosi_d]
            if load is not None or (between and R): s.stream = [None] * 32 if load is None else [load >> 31 - k & 1 for k in range(32)]
            s.mosi_d = i["mosi"]; s.bits.append(i["mosi"])
            if len(s.bits) == (32 if s.open else 24):
                s.evt.append([1, "word" if s.open else "head", int("".join(map(str, s.bits)), 2), s.cmd, s.addr]); s.bits = []
        if i["cs"]: s.bits = []; opened = False
        s.open = opened
        s.prev = i["sck"]
        return o
