"""Standard baud rates through the 16.8 fractional divider (N = 4, L = 10)."""
from test_uart_fd import run
F = 60e6
for baud, N, W0, nb in [(9600, 4, 4, 12), (115200, 4, 4, 40), (921600, 4, 4, 80), (1_000_000, 6, 7, 80), (1_500_000, 4, 4, 80)]:
    div = F / baud / (N * 10)
    D = round(div * 256)                    # what the 16.8 register holds
    real = F / (D / 256 * N * 10)
    res = {e: all(run(N, W0, err=e, div=div, seed=s, nbytes=nb)["ok"] for s in (1, 2)) for e in (-0.02, 0.0, 0.02)}
    print(f"{baud:>8} baud  N={N} div={D/256:8.4f} ({D>>8}+{D&255}/256)  actual {real:10.1f} ({(real/baud-1)*1e6:+.0f} ppm)  ok at -2/0/+2%: {[res[e] for e in (-0.02,0.0,0.02)]}", flush=True)
