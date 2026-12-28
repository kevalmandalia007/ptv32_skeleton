"""Sweep: oversampling N, first-sample offset W0, partner baud error.
Reports the error-free window of partner baud error for each (N, W0),
over several seeds, with gaps and back-to-back traffic."""
import math
from test_uart_fd import run

ERRS = [e / 1000 for e in range(-80, 81, 5)]       # -8% .. +8% in 0.5% steps
SEEDS = (1, 2, 3)


def window(N, W0, div=1.0, sync=2):
    ok = {}
    for e in ERRS:
        ok[e] = all(run(N, W0, err=e, div=div, seed=s, gaps=g, nbytes=80, sync=sync)["ok"]
                    for s in SEEDS for g in (True, False))
    # contiguous window around 0
    if not ok[0.0]:
        return None
    lo = hi = 0.0
    for e in sorted(x for x in ERRS if x < 0)[::-1]:
        if ok[e]: lo = e
        else: break
    for e in sorted(x for x in ERRS if x > 0):
        if ok[e]: hi = e
        else: break
    return lo, hi


if __name__ == "__main__":
    print(f"{'N':>2} {'W0':>3} {'ticks/bit':>9} {'max baud':>10} {'ok window':>18}")
    for N in (3, 4, 6, 8):
        base = 1.5 * N - 1.5
        for W0 in sorted({math.floor(base), math.ceil(base)}):
            w = window(N, W0)
            tb = N * 10
            ws = "FAIL at 0%" if w is None else f"{w[0]*100:+.1f}% .. {w[1]*100:+.1f}%"
            print(f"{N:>2} {W0:>3} {tb:>9} {60e6/tb/1e6:>7.3f} M {ws:>18}", flush=True)
