"""Plants one bug at a time where the chip is put together (wiring, pads, memory ports, bus, reset); lock.py must notice each. usage: mutate.py WORKDIR SECONDS [NUMBER ...]"""
import os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..", ".."); W, SEC = os.path.abspath(sys.argv[1]), sys.argv[2]; ONLY = [int(x) for x in sys.argv[3:]]
C, P, M, B, T, H = "ptv_core.v", "ptv_pads.v", "ptv_mempair.v", "ptv_bus.v", "project.v", "ptv_host.v"
L = [(C, "tb + 48'd1", "tb + 48'd1 + {47'd0, tb[31:0] == 32'd9000}"), (C, ".pads(pads), .pin_val", ".pads({pads[23:8], pads[6], pads[7], pads[5:0]}), .pin_val"), (C, "fset[7:0] | fset[15:8] | fset[23:16] | fset[31:24]", "fset[7:0] | fset[15:8] | fset[23:16]"),
     (C, ".rx_host_pop(h_pop & h_eng == k)", ".rx_host_pop(h_pop & h_eng == (k ^ 2))"), (C, ".mem_clash(|clash)", ".mem_clash(clash[0])"), (C, "{tags[19], tags[14], tags[9], tags[4]}", "{tags[19], tags[14], tags[9], tags[3]}"), (C, ".rst_n(on[k])", ".rst_n(rn)"),
     (C, ".step(step[k])", ".step(step[k ^ 1])"), (C, ".tx_we(bus_to[k])", ".tx_we(bus_to[k] | (k == 3 & bus_to[2] & bus_to[1]))"), (C, "rs <= {rs[0], 1'b1}", "rs <= 2'b11"),
     (P, "x & (&n)", "x & n[1]"), (P, "owner[30 + p/4]", "owner[30]"), (P, "d ? !v : dir", "d ? v : dir"), (P, "assign out[p] = v & !d", "assign out[p] = v"), (P, "{miso, ui_in[7:5], out[14:8], uio_in, ui_in[4:0]}", "{miso, ui_in[7:5], out[14:9], 1'b0, uio_in, ui_in[4:0]}"),
     (M, "far[m] ? s_rdata[32*N +: 32]", "1'b0 ? s_rdata[32*N +: 32]"), (M, "we[2*m +: 2] & {2{!addr[7*m + 6]}}", "we[2*m +: 2]"), (M, "we[2*N +: 2] & {2{addr[7*N + 6]}}", "2'b00"), (M, "h_we[m] ? h_data : wdata", "1'b1 ? h_data : wdata"), (M, "h_was[m] & (run[m] | far[N])", "1'b0"),
     (B, "tx_level[2*k] & bus_to[k]", "1'b0"), (B, "h_word | h_pop", "h_word"), (T, ".A_WEN(w[5]), .A_REN(!w[5])", ".A_WEN(w[4]), .A_REN(!w[4])"), (T, ".A_ADDR(a[17:12]), .A_DIN(d[95:80])", ".A_ADDR({1'b0, a[16:12]}), .A_DIN(d[95:80])"), (H, "irq | (pend", "(irq & ~pend) | (pend")]
def one(i):
    f, a, b = L[i]; d = f"{W}/m{i}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); src = [os.path.join(R, "chip/rtl/project.v")] + [os.path.join(R, p, x) for p in ("host/rtl", "rtl") for x in sorted(os.listdir(os.path.join(R, p))) if x.endswith(".v")]
    for s in src: shutil.copy(s, d)
    s = open(f"{d}/{f}").read(); assert s.count(a) >= 1, (i, a)
    with open(f"{d}/{f}", "w") as o: o.write(s.replace(a, b, 1))
    r = subprocess.run([os.path.join(HERE, "build.sh")], env={**os.environ, "COPT": "-O1", "OUT": d + "/b", "SRC": " ".join(f"{d}/{os.path.basename(x)}" for x in src)}, capture_output=True, text=True)
    if r.returncode: return i, "BUILD " + r.stdout[-120:].replace("\n", " ")
    r = subprocess.run(["pypy3", os.path.join(HERE, "lock.py"), "5", SEC, d + "/b/liblock.so"], capture_output=True, text=True); shutil.rmtree(d + "/b", ignore_errors=True)
    return i, "found   " + r.stdout[:120].replace("\n", " ") if r.stdout.startswith("FAIL") else "MISSED" if not r.returncode else "ERROR " + r.stderr[-160:].replace("\n", " ")
if __name__ == "__main__":
    bad = 0
    with ThreadPoolExecutor(2) as x:
        for i, r in x.map(one, ONLY or range(len(L))): bad += not r.startswith("found"); print(f"{i:2d} {L[i][0]:14s} {L[i][2][:52]:52s} {r}", flush=True)
    n = len(ONLY or L); print(n - bad, "of", n, "found"); sys.exit(bad)
