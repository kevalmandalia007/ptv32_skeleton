"""PTV-32 ISA v1.3: encoding tables, assembler, decoder, clock-exact simulator (ISS).

The ISS executes only decoded 32-bit words, so every program run also tests the encoding.
Word layout, all opcodes:  [31:28] opcode  [27] E  [26:22] side-set  [21:18] delay  [17:0] operand

v1.3 (26 Dec 2026) = v1.2 with the points that RTL cannot or should not copy settled (DECISIONS D54-D61):
engine set-up through CFG registers 4-7, start on clock 4 at any divider, registered flags, latched TB_HI,
encoded event sources, one CRC unit per engine that works at one bit per clock.  v1.2 programs assemble to the same words.
"""
import re

MASK = 0xFFFFFFFF
def rev32(v): return int(f"{v & MASK:032b}"[::-1], 2)
NPINS = 24
DEPTH = 2                                           # TX and RX FIFO depth (D50)
INPUT_ONLY = {0, 1, 2, 3, 4, 20, 21, 22}            # ui_in
OUTPUT_ONLY = {13, 14, 15, 16, 17, 18, 19, 23}      # uo_out
# ------------------------------------------------------------------ tables
OP = dict(JMP=0, WAIT=1, IN=2, OUT=3, PP=4, MOV=5, SET=6, ALU=7, FLAG=8, LDST=9, CFG=10)
OPNAME = {v: k for k, v in OP.items()}
REG = dict(x=0, y=1, z=2, w=3)
IN_SRC = dict(pins=0, x=1, y=2, z=3, w=4, null=5, isr=6, osr=7)
OUT_DST = dict(pins=0, x=1, y=2, z=3, w=4, pindirs=5, pc=6, null=7, timer=8, isr=9)
MOV_DST = dict(pins=0, x=1, y=2, z=3, w=4, pindirs=5, isr=6, osr=7)
MOV_SRC = IN_SRC
MOV_OP = {"": 0, "~": 1, "::": 2}
SET_DST = dict(pins=0, x=1, y=2, z=3, w=4, pindirs=5, timer=6)
ALU_OP = {"+": 0, "-": 1, "&": 2, "|": 3, "^": 4, "<<": 5, ">>": 6}
FLAG_ACT = dict(set=0, clr=1, irq=2)
LD_SIZE = {"": 0, ".lo": 1, ".hi": 2}
SPR = dict(DIV=0, TIMER=1, TB_LO=2, TB_HI=3, WIN=4, MODE=5, WRAP=6, CRC_POLY=7,
           PINMODE=10, EVA_CFG=11, EVB_CFG=12, STATUS=13, CRC_CTL=14, CRC_VAL=15, SHIFTCTL=19)
SPR_R = {1, 2, 3, 13, 15}
SPR_W = {0, 1, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15, 19}        # 13 = write-1-to-clear
EDGE = dict(rise=0, fall=1, any=2, lvl0=3, lvl1=3)

def cond_code(tok):
    """condition token -> (inv, code6)."""
    t = tok.strip()
    if t in ("", "always"): return 0, 0x00
    m = re.fullmatch(r"(!?)([xyzw])", t)
    if m: return (0 if m.group(1) else 1), 0x04 + REG[m.group(2)]        # !x -> x==0 ; x -> x!=0
    m = re.fullmatch(r"([xyzw])--", t)
    if m: return 0, 0x08 + REG[m.group(1)]
    m = re.fullmatch(r"([xyzw])(<0|>=0)", t)
    if m: return (0 if m.group(2) == "<0" else 1), 0x0C + REG[m.group(1)]
    m = re.fullmatch(r"(!?)pin(\d+)", t)
    if m and int(m.group(2)) < 16: return (1 if m.group(1) else 0), 0x10 + int(m.group(2))
    m = re.fullmatch(r"(rise|fall)(\d+)", t)
    if m and int(m.group(2)) < 16: return (0 if m.group(1) == "rise" else 1), 0x20 + int(m.group(2))
    m = re.fullmatch(r"(!?)flag([0-7])", t)
    if m: return (1 if m.group(1) else 0), 0x30 + int(m.group(2))
    simple = {"osrbit": 1, "isrbit": 2, "timer": 0x38, "x==y": 0x39, "osre": 0x3A, "isrf": 0x3B, "txne": 0x3C, "rxf": 0x3D, "evA": 0x3E, "evB": 0x3F}
    if t in simple: return 0, simple[t]
    if t.startswith("!") and t[1:] in simple: return 1, simple[t[1:]]
    if t == "x!=y": return 1, 0x39
    raise ValueError("bad condition " + tok)

# ------------------------------------------------------------------ assembler
class AsmError(Exception): pass

def assemble(text, params=None):
    """Returns (words, labels, listing)."""
    params = dict(params or {}); lines, labels = [], {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split(";")[0].strip()
        while True:
            m = re.match(r"^(\w+):\s*(.*)$", line)
            if not m: break
            labels[m.group(1)] = len(lines); line = m.group(2).strip()
        if line: lines.append((lineno, line))
    env = dict(params, **labels)
    ev = lambda e: int(eval(e, {"__builtins__": {}}, env))
    words, listing = [], []
    for lineno, line in lines:
        try: w = _enc_line(line, ev, labels)
        except Exception as e: raise AsmError(f"line {lineno}: {line!r}: {e}")
        words.append(w); listing.append((len(words) - 1, w, line))
    if len(words) > 128: raise AsmError("program longer than 128 words")
    return words, labels, listing

def _enc_line(line, ev, labels):
    delay, side, E = 0, 0, 0
    m = re.search(r"\[([^\]]+)\]\s*$", line)
    if m and not re.search(r"\[\s*[xyzw]", m.group(0)):        # not a LOAD/STORE address
        delay = ev(m.group(1)); line = line[:m.start()].strip()
    m = re.search(r"\bside\s+(\S+)\s*$", line)
    if m: side = ev(m.group(1)); E = 1; line = line[:m.start()].strip()
    if not 0 <= delay <= 15: raise ValueError("delay out of range 0-15")
    if not 0 <= side <= 31: raise ValueError("side-set out of range")
    parts = line.split(None, 1)
    mn = parts[0].lower(); rest = parts[1].strip() if len(parts) > 1 else ""
    if mn == ".word": return ev(rest) & MASK
    args = [a.strip() for a in rest.split(",")] if rest else []
    def rng(v, hi, what):
        if not 0 <= v <= hi: raise ValueError(f"{what} out of range 0-{hi}")
        return v
    def target(t): return rng(labels[t] if t in labels else ev(t), 127, "target")
    def count(t):
        v = ev(t)
        if not 1 <= v <= 32: raise ValueError("bit count out of range 1-32")
        return v & 31
    if mn == "nop":
        op, opd = OP["MOV"], (MOV_DST["y"] << 15) | (MOV_SRC["y"] << 12)
    elif mn == "jmp":
        consume = 0
        if args[-1].endswith(" consume"): args[-1] = args[-1][:-8].strip(); consume = 1
        c, t = ("always", args[0]) if len(args) == 1 else (args[0], args[1])
        inv, code = cond_code(c)
        op, opd = OP["JMP"], (inv << 17) | (code << 11) | (target(t) << 4) | (consume << 3)
    elif mn == "wait":                    # wait <cond> [, timeout|evA|both -> label] [consume]
        consume, txt = 0, rest
        if txt.endswith(" consume"): txt = txt[:-8].strip(); consume = 1
        esc, tgt = 0, 0
        m = re.match(r"^(.*?),\s*(timeout|evA|both)\s*->\s*(\w+)$", txt)
        if m: txt = m.group(1).strip(); esc = {"timeout": 1, "evA": 2, "both": 3}[m.group(2)]; tgt = target(m.group(3))
        inv, code = cond_code(txt)
        op, opd = OP["WAIT"], (inv << 17) | (code << 11) | (tgt << 4) | (esc << 2) | (consume << 1)
    elif mn == "in":  op, opd = OP["IN"], (IN_SRC[args[0]] << 15) | (count(args[1]) << 10)
    elif mn == "out": op, opd = OP["OUT"], (OUT_DST[args[0]] << 14) | (count(args[1]) << 9)
    elif mn in ("push", "pull"):          # push ... -> e1,e3,host  (D49; none = default route)
        rest, _, dest = rest.partition("->"); flags = rest.split(); dv = 0
        for x in dest.split(","):
            if x.strip(): dv |= 1 << dict(e0=0, e1=1, e2=2, e3=3, host=4)[x.strip()]
        if dv and mn == "pull": raise ValueError("PULL has no destination")
        op, opd = OP["PP"], ((mn == "pull") << 17) | (("noblock" not in flags) << 16) | (("iffull" in flags or "ifempty" in flags) << 15) | (dv << 10)
    elif mn == "mov":
        src = args[1]; mop = ""
        for p in ("::", "~"):
            if src.startswith(p): mop, src = p, src[len(p):]
        op, opd = OP["MOV"], (MOV_DST[args[0]] << 15) | (MOV_SRC[src] << 12) | (MOV_OP[mop] << 10)
    elif mn == "set": op, opd = OP["SET"], (SET_DST[args[0]] << 15) | rng(ev(args[1]), 32767, "SET immediate")
    elif mn == "alu":
        m = re.fullmatch(r"([xyzw])\s*(\+|-|&|\||\^|<<|>>)\s*(.+)", args[1])
        if not m: raise ValueError("alu syntax: alu d, a op b")
        a, o, b = m.group(1), m.group(2), m.group(3).strip()
        bi, bv = (0, REG[b]) if b in REG else (1, rng(ev(b), 1023, "ALU immediate"))
        op, opd = OP["ALU"], (REG[args[0]] << 16) | (REG[a] << 14) | (ALU_OP[o] << 11) | (bi << 10) | bv
    elif mn == "flag":
        act, n = rest.split(); op, opd = OP["FLAG"], (FLAG_ACT[act] << 16) | (rng(ev(n), 7, "flag") << 13)
    elif mn.partition(".")[0] in ("load", "store"):
        base, _, sz = mn.partition("."); sz = "." + sz if sz else ""
        m = re.fullmatch(r"([xyzw])\s*,\s*\[\s*([xyzw])\s*(?:\+\s*(.+?))?\s*\]", rest)
        if not m: raise ValueError("load/store syntax: load r, [ar + off]")
        off = rng(ev(m.group(3)) if m.group(3) else 0, 127, "offset")
        op, opd = OP["LDST"], ((base == "store") << 17) | (REG[m.group(1)] << 15) | (REG[m.group(2)] << 13) | (off << 6) | (LD_SIZE[sz] << 4)
    elif mn == "cfg":
        a, b = args
        op, opd = OP["CFG"], ((1 << 17) | (REG[a] << 15) | (SPR[b] << 10)) if a in REG else ((REG[b] << 15) | (SPR[a] << 10))
    else: raise ValueError("unknown mnemonic " + mn)
    return (op << 28) | (E << 27) | (side << 22) | (delay << 18) | opd

# ------------------------------------------------------------------ decoder
class Illegal(Exception): pass

def decode(w):
    """32-bit word -> dict of fields. Raises Illegal for reserved encodings."""
    op = (w >> 28) & 0xF; o = w & 0x3FFFF
    d = dict(op=op, E=(w >> 27) & 1, side=(w >> 22) & 31, delay=(w >> 18) & 15)
    if not d["E"] and d["side"]: raise Illegal("side-set bits set with E = 0")
    def bad(c, why="reserved encoding"):
        if c: raise Illegal(f"{OPNAME.get(op, op)}: {why}")
    if op in (0, 1):
        d.update(inv=(o >> 17) & 1, cond=(o >> 11) & 63, target=(o >> 4) & 127)
        bad(d["cond"] == 3 or (op == 1 and 8 <= d["cond"] <= 11), "condition")
        if op == 0: d["consume"] = (o >> 3) & 1; bad(o & 7)
        else: d["esc"] = (o >> 2) & 3; d["consume"] = (o >> 1) & 1; bad(o & 1)
    elif op == 2: d.update(src=(o >> 15) & 7, n=((o >> 10) & 31) or 32); bad(o & 0x3FF)
    elif op == 3: d.update(dst=(o >> 14) & 15, n=((o >> 9) & 31) or 32); bad(o & 0x1FF or d["dst"] > 9)
    elif op == 4: d.update(pull=(o >> 17) & 1, block=(o >> 16) & 1, iff=(o >> 15) & 1, dest=(o >> 10) & 31); bad(o & (0x7FFF if d["pull"] else 0x3FF))
    elif op == 5: d.update(dst=(o >> 15) & 7, src=(o >> 12) & 7, mop=(o >> 10) & 3); bad(o & 0x3FF or d["mop"] == 3)
    elif op == 6: d.update(dst=(o >> 15) & 7, imm=o & 0x7FFF); bad(d["dst"] == 7)
    elif op == 7: d.update(d=(o >> 16) & 3, a=(o >> 14) & 3, aop=(o >> 11) & 7, bi=(o >> 10) & 1, b=o & 0x3FF); bad(d["aop"] == 7 or (not d["bi"] and d["b"] > 3))
    elif op == 8: d.update(act=(o >> 16) & 3, n=(o >> 13) & 7); bad(o & 0x1FFF or d["act"] == 3)
    elif op == 9: d.update(st=(o >> 17) & 1, r=(o >> 15) & 3, ar=(o >> 13) & 3, off=(o >> 6) & 127, size=(o >> 4) & 3); bad(o & 15 or d["size"] == 3)
    elif op == 10: d.update(rd=(o >> 17) & 1, r=(o >> 15) & 3, spr=(o >> 10) & 31); bad(o & 0x3FF or d["spr"] not in (SPR_R if d["rd"] else SPR_W), "special register")
    else: bad(True, "opcode")
    return d

# ------------------------------------------------------------------ host-side encoders of the set-up registers
def ev_word(e):
    """("rel", a, edge, b, blevel) or ("change",) or an integer -> EVx_CFG word."""
    if not e: return 0
    if isinstance(e, int): return e
    if e[0] == "change": return 2
    _, a, edge, b, bl = e
    return 1 | (a << 3) | (EDGE[edge] << 7) | ((edge == "lvl1") << 9) | (b << 10) | (1 << 14) | (bl << 15)

def crc_words(c):
    """dict(width, poly, init, reflect) -> (CRC_POLY, init-with-ones bit, first CRC_VAL or None).
    The unit always shifts right: an MSB-first CRC is given bit-reversed, so CRC_VAL[0] is the next bit on the wire."""
    w = c["width"]; m = (1 << w) - 1
    r = (lambda v: v) if c.get("reflect") else (lambda v: int(f"{v & m:0{w}b}"[::-1], 2))
    init = r(c.get("init", 0))
    return r(c["poly"]), int(init == m), (None if init in (0, m) else init)

def ones_below(poly):
    """every bit up to the top bit of the polynomial = the CRC's width"""
    return (1 << poly.bit_length()) - 1

class Shared:
    """Flags, 48-bit time base, host IRQ list. Flag writes of one clock are applied together at its end; set beats clear (D56)."""
    def __init__(s): s.flags = 0; s.tb = 0; s.irq = []; s.fset = 0; s.fclr = 0
    def commit(s): s.flags = (s.flags & ~s.fclr) | s.fset; s.fset = s.fclr = 0

class Divider:
    """Tick every D/256 clocks. `left` < 0 marks a tick, as in the RTL (one adder, tick is a flop)."""
    def __init__(s, div=1.0): s.D = max(256, int(round(div * 256))); s.left = -1
    def rephase(s): s.left = -1
    def step(s):
        t = s.left < 0
        s.left += (s.D if t else 0) - 256
        return t

class Word(int):
    """FIFO word with its remaining destinations: bits 0-3 engines, bit 4 host (D49)"""
    def __new__(c, v, tag): w = int.__new__(c, v); w.tag = tag; return w

# ------------------------------------------------------------------ engine
class Engine:
    def __init__(s, words, cfg, shared, eid=0):
        s.mem = list(words) + [None] * (128 - len(words))   # None = never written
        c = s.cfg = dict(in_base=0, out_base=0, out_count=1, set_base=0, set_count=1, side_base=0, side_count=0, side_roles=[0] * 5,
                     rev_pull=False, rev_push=False, autopull=None, autopush=None, wrap=(0, len(words) - 1), div=1.0, flagxor=0,
                     evA=None, evB=None, crc=None, od=0, init_val={}, init_dir={}, paired=False, route=16)
        c.update(cfg)
        c["side_roles"] = [r if i < c["side_count"] else 3 for i, r in enumerate(c["side_roles"])]     # 3 = control not used
        if len(words) > 64 and not c["paired"]: raise ValueError(f"{len(words)} words need paired=True (a stopped neighbour's SRAM)")
        s.sh = shared; s.eid = eid; s.div = Divider(c["div"])
        s.pull_en, s.pull_block = bool(c["autopull"]), bool(c["autopull"] and c["autopull"][1])
        s.push_en, s.push_block = bool(c["autopush"]), bool(c["autopush"] and c["autopush"][1])
        s.pull_thr = c["autopull"][0] if c["autopull"] else 32
        s.push_thr = c["autopush"][0] if c["autopush"] else 32
        s.route = c["route"]; s.ev_cfg = [ev_word(c["evA"]), ev_word(c["evB"])]
        s.pc = 0; s.r = [0, 0, 0, 0]; s.osr = s.isr = 0; s.osr_cnt = 32; s.isr_cnt = 0
        s.delay = 0; s.timer = 0; s.txf, s.rxf = [], []
        s.waiting = False; s.pend = False; s.halted = False; s.status = set(); s.age = 0
        s.pin_val = [0] * NPINS; s.pin_dir = [0] * NPINS
        for p, v in c["init_val"].items(): s.pin_val[p] = v
        for p, v in c["init_dir"].items(): s.pin_dir[p] = v
        s.pinmode_od = c["od"]; s.evlatch = [0, 0]; s.snap = [1] * NPINS; s.prev_snap = [1] * NPINS; s.win_moved = False
        s.poly = s.crcv = 0; s.crc_ones = 0; s.crc_on = False; s.crc_in = False; s.crc_busy = 0; s.lo_msb = 0
        if c["crc"]:
            s.poly, s.crc_ones, first = crc_words(c["crc"]); s.crc_in = c["crc"].get("src") == "in"; s.crc_on = True
            s.crcv = first if first is not None else s.crc_init()
        s.turn = sum(1 << (p - 5) for p in s.win(c["out_base"], c["out_count"]) if 5 <= p <= 12)     # uio pads that role 2 turns round
        s.run = True; s.pause = s.step = s.stepped = s.paused = s.fin = False; s.ticks = 0; s.cur = None; s.nxt = 0

    def crc_init(s): return ones_below(s.poly) if s.crc_ones else 0
    def win(s, base, n): return [(base + i) % NPINS for i in range(min(n, 16))]      # no window is wider than 16 pins
    def pin(s, i): return s.snap[(s.cfg["in_base"] + i) % NPINS]
    def pins16(s): return sum(s.pin(i) << i for i in range(16))
    def osr_empty(s): return s.osr_cnt >= (s.pull_thr if s.pull_en else 32)
    def isr_full(s): return s.isr_cnt >= (s.push_thr if s.push_en else 32)

    def cond(s, inv, code):
        if code == 0x00: v = True
        elif code == 0x01: v = bool(s.osr & 1)
        elif code == 0x02: v = bool(s.isr & 1)
        elif code <= 0x07: v = s.r[code - 4] == 0
        elif code <= 0x0B: v = s.r[code - 8] != 0          # decrement done by the caller
        elif code <= 0x0F: v = bool(s.r[code - 12] >> 31)
        elif code <= 0x1F: v = s.pin(code - 0x10) == 1
        elif code <= 0x2F:
            p = (s.cfg["in_base"] + code - 0x20) % NPINS; a, b = s.prev_snap[p], s.snap[p]
            return (a == 1 and b == 0) if inv else (a == 0 and b == 1)
        elif code <= 0x37: v = bool((s.sh.flags >> ((code - 0x30) ^ s.cfg["flagxor"])) & 1)
        elif code == 0x38: v = s.timer == 0
        elif code == 0x39: v = s.r[0] == s.r[1]
        elif code == 0x3A: v = s.osr_empty()
        elif code == 0x3B: v = s.isr_full()
        elif code == 0x3C: v = len(s.txf) > 0
        elif code == 0x3D: v = len(s.rxf) >= DEPTH
        else: v = bool(s.evlatch[code - 0x3E])
        return (not v) if inv else v

    def consume(s, code):
        if code >= 0x3E: s.evlatch[code - 0x3E] = 0
        elif 0x30 <= code <= 0x37: s.sh.fclr |= 1 << ((code - 0x30) ^ s.cfg["flagxor"])

    def update_events(s):
        for k, c in enumerate(s.ev_cfg):
            src = c & 3                                      # 0 and 3: off; bit 2 is not used
            if src == 1:
                a, mode, pol, b = (c >> 3) & 15, (c >> 7) & 3, (c >> 9) & 1, (c >> 10) & 15
                pa = (s.cfg["in_base"] + a) % NPINS; x0, x1 = s.prev_snap[pa], s.snap[pa]
                hit = [x1 and not x0, x0 and not x1, x0 != x1, x1 == pol][mode]
                if (c >> 14) & 1: hit = hit and s.pin(b) == (c >> 15) & 1
            elif src == 2: hit = any(s.prev_snap[p] != s.snap[p] for p in s.win(s.cfg["in_base"], 16))
            else: hit = False
            if hit: s.evlatch[k] = 1

    def crc_feed(s, bits, n):
        v = s.crcv ^ (bits & ((1 << n) - 1))
        for _ in range(n): v = (v >> 1) ^ (s.poly if v & 1 else 0)
        s.crcv = v; s.crc_busy = n                          # one bit per clock; ready for the next access n clocks later

    # --- one system clock
    def clock(s, snap):
        """The debugger freezes an engine behind an instruction (D63): pause = level, step = one more instruction."""
        s.fin = False
        if s.run and s.paused and s.age >= 3 and not s.halted:
            s.prev_snap, s.snap = s.snap, list(snap); s.win_moved = False; s.div.step(); s.crc_busy = max(0, s.crc_busy - 1)
        else: s.active_clock(snap)
        s.paused = s.pause and (True if not s.run else not s.step if s.paused else s.fin); s.stepped = s.step; s.step = False

    def active_clock(s, snap):
        if not s.run:                                       # stopped: back to address 0; registers, FIFOs and set-up stay (D60)
            s.pc = s.delay = s.age = 0; s.waiting = s.pend = s.halted = s.win_moved = False; s.evlatch = [0, 0]; s.div.rephase()
            s.prev_snap, s.snap = s.snap, list(snap); s.crc_busy = max(0, s.crc_busy - 1); return
        if s.crc_busy: s.crc_busy -= 1
        if s.halted: return
        s.prev_snap, s.snap = s.snap, list(snap); s.age += 1
        if s.age <= 3:                                      # D44: start after the synchronisers have settled
            s.prev_snap = s.snap; s.evlatch = [0, 0]; return
        if s.win_moved: s.prev_snap = s.snap; s.win_moved = False   # a moved IN window has no edge history (D54)
        s.update_events()
        en = s.div.step()
        if s.waiting:
            d = s.cur; ok = s.cond(d["inv"], d["cond"])
            esc = not ok and s.escape(d)
            if en and s.timer: s.timer -= 1
            if ok or esc:
                s.waiting = False; s.fin = True
                if ok and d["consume"]: s.consume(d["cond"])
                s.pc = d["target"] if esc else s.nxt; s.delay = d["delay"]
                s.div.rephase()                             # clock-exact wake: the next clock is a tick
            return
        if not en: return
        s.ticks += 1
        if s.pend:                                          # IN whose autopush found the RX FIFO full
            if s.timer: s.timer -= 1
            if s._push(True): s.pend = False; s.fin = True; s.pc = s.nxt; s.delay = s.cur["delay"]
            return
        if s.delay:
            s.delay -= 1
            if s.timer: s.timer -= 1
            return
        w = s.mem[s.pc]
        if w is None: s.halt("fetch of unwritten word"); return
        try: d = decode(w)
        except Illegal as e: s.halt(str(e)); return
        s.cur = d
        if d["E"]: s.apply_side(d["side"])
        s.nxt = s.cfg["wrap"][0] if s.pc == s.cfg["wrap"][1] else (s.pc + 1) % 128
        done = s.execute(d)
        if done != "timer" and s.timer: s.timer -= 1
        if done is True or done == "timer": s.fin = True; s.pc = s.nxt; s.delay = d["delay"] + (d["op"] == 9)
        elif done == "wait": s.waiting = True

    def escape(s, d): return bool(((d["esc"] & 1) and s.timer == 0) or ((d["esc"] & 2) and s.evlatch[0]))
    def halt(s, why): s.halted = True; s.status.add("illegal:" + why); s.sh.irq.append((s.eid, "error", s.sh.tb))

    def apply_side(s, v):
        c = s.cfg; roles = c["side_roles"]
        if 2 in roles:                                      # the turnaround group first, then the single pins (D57)
            b = int(any(r == 2 and (v >> i) & 1 for i, r in enumerate(roles)))
            for q in range(8):
                if (s.turn >> q) & 1: s.pin_dir[5 + q] = b
        for i, role in enumerate(roles):
            p = (c["side_base"] + i) % NPINS
            if role == 0: s.pin_val[p] = (v >> i) & 1
            elif role == 1: s.pin_dir[p] = (v >> i) & 1

    def write_pins(s, base, n, val, dirs=False):
        for i, p in enumerate(s.win(base, n)): (s.pin_dir if dirs else s.pin_val)[p] = (val >> i) & 1

    def pull_word(s):
        if not s.txf: return False
        w = s.txf.pop(0); s.osr = rev32(w) if s.cfg["rev_pull"] else int(w); s.osr_cnt = 0
        return True

    def _push(s, block, dest=0):
        full = len(s.rxf) >= DEPTH
        if full and block: return False
        if full: s.status.add("rx_overflow")
        else: s.rxf.append(Word(rev32(s.isr) if s.cfg["rev_push"] else s.isr, dest or s.route))
        s.isr = 0; s.isr_cnt = 0
        return True

    def source(s, src): return [s.pins16, lambda: s.r[0], lambda: s.r[1], lambda: s.r[2], lambda: s.r[3], lambda: 0, lambda: s.isr, lambda: s.osr][src]()

    def execute(s, d):
        op = d["op"]; c = s.cfg; r = s.r
        if op == 0:     # JMP
            ok = s.cond(d["inv"], d["cond"])
            if 0x08 <= d["cond"] <= 0x0B: r[d["cond"] - 8] = (r[d["cond"] - 8] - 1) & MASK
            if ok:
                if d["consume"]: s.consume(d["cond"])
                s.nxt = d["target"]
            return True
        if op == 1:     # WAIT
            if s.cond(d["inv"], d["cond"]):
                if d["consume"]: s.consume(d["cond"])
                return True
            if s.escape(d): s.nxt = d["target"]; return True
            return "wait"
        if op == 2:     # IN: always shifts left; the sample is taken at issue
            n = d["n"]; feed = s.crc_on and s.crc_in
            if feed and s.crc_busy: return False
            bits = s.source(d["src"]) & ((1 << n) - 1)
            if feed: s.crc_feed(bits, n)
            s.isr = ((s.isr << n) | bits) & MASK; s.isr_cnt = min(32, s.isr_cnt + n)
            if s.push_en and s.isr_cnt >= s.push_thr and not s._push(s.push_block): s.pend = True; return "pend"
            return True
        if op == 3:     # OUT: always shifts right
            n = d["n"]; feed = s.crc_on and not s.crc_in
            if feed and s.crc_busy: return False
            if s.pull_en and s.osr_cnt >= s.pull_thr and not s.pull_word():
                if s.pull_block: return False
                s.status.add("tx_underflow")
            data = s.osr & ((1 << n) - 1); s.osr >>= n; s.osr_cnt = min(32, s.osr_cnt + n)
            if s.pull_en and s.osr_cnt >= s.pull_thr: s.pull_word()          # D40 eager refill
            if feed: s.crc_feed(data, n)
            dst = d["dst"]
            if dst == 0: s.write_pins(c["out_base"], n, data)
            elif dst <= 4: r[dst - 1] = data
            elif dst == 5: s.write_pins(c["out_base"], n, data, dirs=True)
            elif dst == 6: s.nxt = data & 127
            elif dst == 8: s.timer = data; return "timer"
            elif dst == 9: s.isr = data; s.isr_cnt = n
            return True
        if op == 4:     # PUSH / PULL
            if d["pull"]:
                if d["iff"] and not s.osr_empty(): return True
                if s.pull_word(): return True
                if d["block"]: return False
                s.osr = r[0]; s.osr_cnt = 0; s.status.add("tx_underflow"); return True
            if d["iff"] and not s.isr_full(): return True
            return s._push(d["block"], d["dest"])
        if op == 5:     # MOV
            v = s.source(d["src"])
            if d["mop"] == 1: v = ~v & MASK
            elif d["mop"] == 2: v = rev32(v)
            dst = d["dst"]
            if dst == 0: s.write_pins(c["out_base"], c["out_count"], v)
            elif dst <= 4: r[dst - 1] = v
            elif dst == 5: s.write_pins(c["out_base"], c["out_count"], v, dirs=True)
            elif dst == 6: s.isr = v; s.isr_cnt = 0
            else: s.osr = v; s.osr_cnt = 0
            return True
        if op == 6:     # SET
            dst, imm = d["dst"], d["imm"]
            if dst == 0: s.write_pins(c["set_base"], c["set_count"], imm)
            elif dst <= 4: r[dst - 1] = imm
            elif dst == 5: s.write_pins(c["set_base"], c["set_count"], imm, dirs=True)
            else: s.timer = imm; return "timer"
            return True
        if op == 7:     # ALU
            a = r[d["a"]]; b = d["b"] if d["bi"] else r[d["b"]]; k = b & 31
            r[d["d"]] = [a + b, a - b, a & b, a | b, a ^ b, a << k, a >> k][d["aop"]] & MASK
            return True
        if op == 8:     # FLAG
            n = 1 << (d["n"] ^ c["flagxor"])
            if d["act"] == 0: s.sh.fset |= n
            elif d["act"] == 1: s.sh.fclr |= n
            else: s.sh.irq.append((s.eid, d["n"], s.sh.tb))
            return True
        if op == 9:     # LOAD / STORE, 2 ticks
            addr = (r[d["ar"]] + d["off"]) & 127
            if d["st"]:
                old = s.mem[addr] or 0; v = r[d["r"]]
                s.mem[addr] = [v, (old & 0xFFFF0000) | (v & 0xFFFF), (old & 0xFFFF) | ((v & 0xFFFF) << 16)][d["size"]]
            else:
                m = s.mem[addr]
                if m is None: s.halt("load of unwritten word"); return False
                r[d["r"]] = [m, m & 0xFFFF, m >> 16][d["size"]]
            return True
        # CFG
        spr = d["spr"]; k = d["r"]
        if spr in (7, 14, 15) and s.crc_busy: return False
        if d["rd"]:
            if spr == 1: v = s.timer
            elif spr == 2: v = s.sh.tb & MASK; s.lo_msb = v >> 31
            elif spr == 3: v = ((s.sh.tb >> 32) - (s.lo_msb and not (s.sh.tb >> 31) & 1)) & 0xFFFF   # value at the TB_LO read (D58)
            elif spr == 15: v = s.crcv
            else: v = s.evlatch[0] | s.evlatch[1] << 1 | ("tx_underflow" in s.status) << 2 | ("rx_overflow" in s.status) << 3 | len(s.txf) << 4 | len(s.rxf) << 7
            r[k] = v; return True
        v = r[k]; f = lambda lo, n: (v >> lo) & ((1 << n) - 1)
        if spr == 0: s.div.D = (v & 0xFFFFFF) + 256; s.div.rephase()          # DIV = period - 1.0 clock (D59)
        elif spr == 1: s.timer = v; return "timer"
        elif spr == 4:
            c.update(in_base=f(0, 5), out_base=f(5, 5), set_base=f(10, 5), side_base=f(15, 5), out_count=f(20, 5), set_count=f(25, 5)); s.win_moved = True
        elif spr == 5:
            c.update(rev_pull=f(0, 1), rev_push=f(1, 1), flagxor=f(6, 3), side_roles=[f(16 + 2 * i, 2) for i in range(5)])
            s.pull_en, s.pull_block, s.push_en, s.push_block = (bool(f(i, 1)) for i in (2, 3, 4, 5))
            s.route = f(9, 5); s.crc_in = bool(f(14, 1)); s.crc_ones = f(15, 1)
        elif spr == 6: c["wrap"] = (f(7, 7), f(0, 7)); s.turn = f(14, 8)
        elif spr == 7: s.poly = v
        elif spr == 10:
            for i, p in enumerate(s.win(c["out_base"], c["out_count"])): s.pinmode_od = (s.pinmode_od & ~(1 << p)) | (f(i, 1) << p)
        elif spr in (11, 12): s.ev_cfg[spr - 11] = v & 0xFFFF
        elif spr == 13:
            for i in (0, 1):
                if f(i, 1): s.evlatch[i] = 0
            if v & 4: s.status.discard("tx_underflow")
            if v & 8: s.status.discard("rx_overflow")
        elif spr == 14:
            s.crc_on = bool(v & 1)
            if v & 2: s.crcv = s.crc_init()
        elif spr == 15: s.crcv = v
        else: s.push_thr = f(0, 5) or 32; s.pull_thr = f(5, 5) or 32
        return True

def setup_words(e):
    """Values of the set-up registers that give a reset engine the configuration of ISS engine `e` (what the host library loads)."""
    c = e.cfg; out = [("WIN", c["in_base"] | c["out_base"] << 5 | c["set_base"] << 10 | c["side_base"] << 15 | c["out_count"] << 20 | c["set_count"] << 25),
         ("MODE", int(c["rev_pull"]) | int(c["rev_push"]) << 1 | e.pull_en << 2 | e.pull_block << 3 | e.push_en << 4 | e.push_block << 5 | c["flagxor"] << 6 |
                  e.route << 9 | e.crc_in << 14 | e.crc_ones << 15 | sum(r << (16 + 2 * i) for i, r in enumerate(c["side_roles"]))),
         ("WRAP", c["wrap"][1] | c["wrap"][0] << 7 | e.turn << 14), ("DIV", e.div.D - 256), ("SHIFTCTL", (e.push_thr & 31) | (e.pull_thr & 31) << 5),
         ("EVA_CFG", e.ev_cfg[0]), ("EVB_CFG", e.ev_cfg[1])]
    if c["crc"]: out += [("CRC_POLY", e.poly), ("CRC_CTL", int(e.crc_on)), ("CRC_VAL", e.crcv)]
    return out

# ------------------------------------------------------------------ chip + pads
class Chip:
    """Engines + shared state + pad model. A drive request reaches the pad 1 clock later; engines see pads `sync` clocks late.
    External models drive pads too (0 wins, then 1, else pull-up)."""
    def __init__(s, sync=2):
        s.sh = Shared(); s.engines = []; s.owner = {}; s.sync = sync
        s.pullup = set(range(NPINS)) - OUTPUT_ONLY; s.ext = []; s.clk = 0
        s.out_reg = [None] * NPINS; s.hist = [[1] * NPINS for _ in range(sync + 1)]
        s.bus = None; s.last = 0; s.hold = False
        s.pad = [0 if p in OUTPUT_ONLY else 1 for p in range(NPINS)]
    def add(s, words, cfg, owns=()):
        e = Engine(words, cfg, s.sh, eid=len(s.engines)); s.engines.append(e)
        for p in owns:
            s.owner[p] = e
            if p in OUTPUT_ONLY: s.pad[p] = e.pin_val[p]; s.out_reg[p] = (e.pin_val[p], 1)
        s.hist = [list(s.pad) for _ in range(s.sync + 1)]
        return e
    def step(s):
        s.clk += 1; s.sh.tb = (s.sh.tb + 1) & 0xFFFFFFFFFFFF
        drivers = [[] for _ in range(NPINS)]
        for p, o in enumerate(s.out_reg):
            if o and o[1]: drivers[p].append(o[0])
        for x in s.ext:
            for p, v in x.drive(s.clk, s.pad).items():
                if v is not None: drivers[p].append(v)
        for p, dv in enumerate(drivers): s.pad[p] = 0 if 0 in dv else 1 if 1 in dv else int(p in s.pullup)
        s.hist.append(list(s.pad)); s.hist.pop(0); snap = s.hist[0]
        E = s.engines; bus, s.bus = s.bus, None; go = None         # engine link: arbitrate on the state before this clock
        for k in () if s.hold else (1, 2, 3, 0):                   # the host uses the same data register and goes first
            i = (s.last + k) & 3
            if i < len(E) and E[i].rxf and getattr(E[i].rxf[0], "tag", 16) & 15:
                w = E[i].rxf[0]
                dst = [d for d in range(len(E)) if (w.tag >> d) & 1 and len(E[d].txf) + (1 if bus and d in bus[1] else 0) < DEPTH]
                if dst: go = (i, w, dst); break
        nowhere = [e for e in E if e.rxf and getattr(e.rxf[0], "tag", 16) == 0]     # default route 0: the word is dropped
        for e in E: e.clock(snap)
        s.sh.commit()
        for e in nowhere: e.rxf.pop(0)
        if bus:
            for d in bus[1]: E[d].txf.append(bus[0])
        if go:
            i, w, dst = go; s.last = i; s.bus = (int(w), dst); left = w.tag & ~sum(1 << d for d in dst)
            if left: E[i].rxf[0] = Word(w, left)
            else: E[i].rxf.pop(0)
        for p in range(NPINS):
            e = s.owner.get(p)
            if not e or p in INPUT_ONLY: s.out_reg[p] = None
            elif (e.pinmode_od >> p) & 1: s.out_reg[p] = (0, int(e.pin_val[p] == 0))
            else: s.out_reg[p] = (e.pin_val[p], 1 if p in OUTPUT_ONLY else e.pin_dir[p])
        for x in s.ext:
            if hasattr(x, "observe"): x.observe(s.clk, s.pad)
