"""Testbench: full-duplex UART on one engine vs a reference UART partner.

The partner has its own clock, off by `err` (e.g. +0.03 = 3% slow): it sends
random bytes to the engine RX pin and decodes the engine TX pin, both at its
own bit period. Traffic runs in both directions at the same time, back to back
or with random gaps. Pad model: engine outputs reach the pad 1 clock later;
the engine sees inputs SYNC clocks late.
"""
import random, sys
from collections import deque
from iss import assemble, Engine
from uart_fd import PROG

RX_PIN, TX_PIN = 0, 13          # P0 = ui_in[0], P13 = uo_out[0]


def frame_bits(b):               # start, d0..d7, stop
    return [0] + [(b >> i) & 1 for i in range(8)] + [1]


def run(N, W0, err=0.0, div=1.0, nbytes=120, gaps=True, seed=1, sync=2):
    rnd = random.Random(seed)
    prog, _ = assemble(PROG, dict(N=N, W0=W0))
    eng = Engine(prog, in_base=RX_PIN, out_base=TX_PIN, set_base=TX_PIN,
                 jmp_pin=RX_PIN, autopush=(9, False), div=div, sync=sync)
    eng.out[TX_PIN] = 1
    bit_nom = N * 10 * div                   # engine bit period in clocks
    P = bit_nom * (1 + err)                  # partner bit period

    # partner TX waveform -> engine RX pin
    to_eng = [rnd.randrange(256) for _ in range(nbytes)]
    edges, t = [], 3.0 * P
    for b in to_eng:
        edges.append((t, b))
        t += 10 * P + (rnd.choice([0, 0, 0.3, 1.7, 3.1]) * P if gaps else 0)
    t_end_rx = t

    def partner_level(tc):
        # binary search not needed: frames are sequential
        while partner_level.k + 1 < len(edges) and edges[partner_level.k + 1][0] <= tc:
            partner_level.k += 1
        t0, b = edges[partner_level.k]
        if tc < t0:
            return 1
        i = int((tc - t0) // P)
        return frame_bits(b)[i] if i < 10 else 1
    partner_level.k = 0

    # host side: keeps the engine TX FIFO topped up
    to_partner = [rnd.randrange(256) for _ in range(nbytes)]
    tx_queue = deque(to_partner)
    got_by_engine, got_by_partner, framing = [], [], 0

    # partner RX decoder state
    dec_state, dec_t0, dec_bits = "idle", 0.0, []
    hist = deque([1] * (sync + 1), maxlen=sync + 1)
    tx_pad, prev_tx = 1, 1
    total = int(max(t_end_rx, 3 * P + nbytes * 11 * bit_nom * 1.3)) + int(40 * P)
    gap_rnd = random.Random(seed + 7)
    hold_until = 0

    for clk in range(total):
        rx_level = partner_level(clk)
        hist.append(rx_level)
        eng.read_pin = lambda i: hist[0] if i == RX_PIN else 1
        # host: refill TX FIFO, sometimes pausing (gaps)
        if tx_queue and len(eng.txf) < eng.depth and clk >= hold_until:
            eng.txf.append((tx_queue.popleft() << 1) | (1 << 9))
            if gaps and gap_rnd.random() < 0.2:
                hold_until = clk + gap_rnd.randrange(int(bit_nom * 15))
        while eng.rxf:
            w = eng.rxf.pop(0)
            got_by_engine.append((w >> 23) & 0xFF)
            if not (w >> 31) & 1:
                framing += 1
        eng.tick()
        # engine output reaches the pad one clock later
        tx_pad_now = tx_pad
        tx_pad = eng.out.get(TX_PIN, 1)
        # partner decodes the pad at its own bit period
        lvl = tx_pad_now
        if dec_state == "idle":
            if prev_tx == 1 and lvl == 0:
                dec_state, dec_t0, dec_bits = "rx", clk, []
        else:
            k = len(dec_bits)
            if clk >= dec_t0 + (k + 0.5) * P:
                dec_bits.append(lvl)
                if len(dec_bits) == 10:
                    if dec_bits[0] != 0 or dec_bits[9] != 1:
                        framing += 1
                    got_by_partner.append(sum(dec_bits[1 + i] << i for i in range(8)))
                    dec_state = "wait_high"
        if dec_state == "wait_high" and lvl == 1:
            dec_state = "idle"
        prev_tx = lvl

    err_rx = sum(1 for a, b in zip(to_eng, got_by_engine) if a != b) + abs(len(to_eng) - len(got_by_engine))
    err_tx = sum(1 for a, b in zip(to_partner, got_by_partner) if a != b) + abs(len(to_partner) - len(got_by_partner))
    return dict(err_rx=err_rx, err_tx=err_tx, framing=framing, overflow=eng.rx_overflow,
                ok=(err_rx == 0 and err_tx == 0 and framing == 0 and eng.rx_overflow == 0),
                used=sorted(eng.used), max_imm=eng.max_imm, prog_len=len(prog))


if __name__ == "__main__":
    r = run(4, 4)
    print(r)
