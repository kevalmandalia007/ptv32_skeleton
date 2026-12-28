# Minimal instruction-set simulator for the protocol-engine ISA v0 (UART subset)
JMP, WAIT, IN, OUT, PUSHPULL, MOV, IRQ, SET = range(8)

def enc(op, field, operand):            # [15:13] op | [12:8] side/delay | [7:0] operand
    return (op << 13) | (field << 8) | operand

class Engine:
    def __init__(s, prog, side_count=0, side_opt=False, out_base=0, side_base=0,
                 in_base=0, wrap=(0, 0)):
        s.prog, s.sc, s.sopt = prog, side_count, side_opt
        s.out_base, s.side_base, s.in_base = out_base, side_base, in_base
        s.wrap_bottom, s.wrap_top = wrap
        s.pc = s.x = s.y = s.osr = s.isr = s.delay = 0
        s.pins_out = [1] * 8               # idle-high outputs
        s.pins_in = [1] * 8
        s.txf, s.rxf = [], []              # host <-> engine FIFOs

    def split_field(s, f):                 # side-set + delay share 5 bits
        if s.sc == 0:
            return None, f
        if s.sopt:
            en = (f >> 4) & 1
            val = (f >> (4 - s.sc)) & ((1 << s.sc) - 1)
            delay = f & ((1 << (4 - s.sc)) - 1)
            return (val if en else None), delay
        val = f >> (5 - s.sc)
        return val, f & ((1 << (5 - s.sc)) - 1)

    def tick(s):
        if s.delay:                        # still in a delay slot
            s.delay -= 1
            return
        w = s.prog[s.pc]
        op, f, a = w >> 13, (w >> 8) & 0x1F, w & 0xFF
        side, delay = s.split_field(f)
        if side is not None:               # side-set applies even while stalled
            s.pins_out[s.side_base] = side
        nxt = s.wrap_bottom if s.pc == s.wrap_top else s.pc + 1
        if op == JMP:
            cond, addr = a >> 5, a & 0x1F
            if cond == 0: taken = True
            elif cond == 1:                # X--
                taken = s.x != 0
                s.x = (s.x - 1) & 0xFFFF
            if taken: nxt = addr
        elif op == WAIT:
            pol, idx = a >> 7, a & 0x1F
            if s.pins_in[s.in_base + idx] != pol:
                return                     # stall: PC holds
        elif op == IN:
            n = a & 0x1F or 32
            bits = sum(s.pins_in[s.in_base + i] << i for i in range(n))
            s.isr = ((s.isr >> n) | (bits << (32 - n))) & 0xFFFFFFFF
        elif op == OUT:
            n = a & 0x1F or 32
            data = s.osr & ((1 << n) - 1)
            s.osr >>= n
            for i in range(n):
                s.pins_out[s.out_base + i] = (data >> i) & 1
        elif op == PUSHPULL:
            if a >> 7:                     # PULL
                if not s.txf: return       # stall until host writes
                s.osr = s.txf.pop(0)
            else:                          # PUSH
                s.rxf.append(s.isr); s.isr = 0
        elif op == SET:
            dst, imm = a >> 5, a & 0x1F
            if dst == 1: s.x = imm
            elif dst == 0: s.pins_out[s.out_base] = imm & 1
        s.pc, s.delay = nxt, delay

# --- UART TX: .side_set 1 opt -> field = [en][val][delay:3]
TX = [
    enc(PUSHPULL, 0b1_1_111, 0b1010_0000),  # 0: pull      side 1 [7]
    enc(SET,      0b1_0_111, 0b001_00111),  # 1: set x, 7  side 0 [7]
    enc(OUT,      0b0_0_000, 0b000_00001),  # 2: out pins, 1
    enc(JMP,      0b0_0_110, 0b001_00010),  # 3: jmp x--, 2 [6]
]
# --- UART RX: no side-set -> field = [delay:5]
RX = [
    enc(WAIT,     0,        0b0_00_00000),  # 0: wait 0 pin 0
    enc(SET,      10,       0b001_00111),   # 1: set x, 7  [10]
    enc(IN,       0,        0b000_00001),   # 2: in pins, 1
    enc(JMP,      6,        0b001_00010),   # 3: jmp x--, 2 [6]
    enc(PUSHPULL, 0,        0b0010_0000),   # 4: push
    enc(WAIT,     0,        0b1_00_00000),  # 5: wait 1 pin 0
]

if __name__ == "__main__":
    print("TX image:", " ".join(f"{w:04X}" for w in TX))
    print("RX image:", " ".join(f"{w:04X}" for w in RX))
    tx = Engine(TX, side_count=1, side_opt=True, wrap=(0, 3))
    rx = Engine(RX, wrap=(0, 5))
    msg = [0x55, 0x4B, 0xA3]               # 'U', 'K', arbitrary
    tx.txf = list(msg)
    wave = []
    for t in range(8 * 10 * len(msg) + 16):
        tx.tick()
        rx.pins_in[0] = tx.pins_out[0]     # loopback wire
        rx.tick()
        wave.append(tx.pins_out[0])
    # print first frame, 8 ticks per bit
    first = wave[:80]
    print("TX line, first frame (8 ticks/bit):")
    for b in range(10):
        print(f"  bit-slot {b}: {''.join(map(str, first[8*b:8*b+8]))}")
    got = [w >> 24 for w in rx.rxf]
    print("sent    :", [hex(m) for m in msg])
    print("received:", [hex(g) for g in got])
    print("PASS" if got == msg else "FAIL")
