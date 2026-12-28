"""Plants one bug at a time in the host block and the bus; the lock-step test must notice each. usage: mutate.py WORKDIR SECONDS"""
import os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); W, SEC = os.path.abspath(sys.argv[1]), sys.argv[2]
L, H, B = "ptv_hlink.v", "ptv_host.v", "ptv_bus.v"
ONLY = [int(x) for x in sys.argv[3:]]
M = [(L, "sck & !sck_d & !cs", "sck & !sck_d"), (L, "sck & !sck_d & !cs", "sck & !cs"), (L, "n == 5'd0 & !hdr", "n == 5'd0"), (L, "hdr & n == 5'd8", "hdr & n == 5'd9"), (L, "if (rise) m <= mosi", "if (rise & !load) m <= mosi"),
     (L, "cs ? 5'd8 :", "cs ? 5'd7 :"), (L, "cs | (hdr & !done)", "hdr & !done"), (L, "done & !hdr;\n            // in", "done;\n            // in"), (L, "(&addr[5:0]) & !sp_fifo", "(&addr[5:0])"), (L, "(&addr[5:0]) & !sp_fifo", "1'b0"),
     (L, "!cmd[3] | tx_room[e]", "tx_room[e]"), (L, "!cmd[2] | rx_word[e]", "1'b1"), (L, "(start & !sck) ? ready", "start ? ready"), (L, "cmd[3] & done & !hdr", "cmd[3] & done"), (L, "cmd[3] & next &", "next &"), (L, ".en(done & hdr)", ".en(done)"),
     (H, "{h_data[23:16], h_data[11:0]}", "{h_data[23:16], h_data[15:12], h_data[7:0]}"), (H, "h_data[15:12] & {4{wreg & sel[0]}}", "h_data[15:12] & {4{wreg}}"), (H, "irq | (pend & {4{!(rreg & sel[0])}})", "(irq | pend) & {4{!(rreg & sel[0])}}"),
     (H, "pend & {4{!(rreg & sel[0])}}", "pend & {4{!(load & sel[0])}}"), (H, "overrun   | (err_tx  & !(rreg & sel[2]))", "overrun | err_tx"), (H, "mem_clash | (err_mem & !(rreg & sel[2]))", "mem_clash | (err_mem & !(rreg & sel[1]))"),
     (H, "flag_set | fw[7:0] | (flags & ~(flag_clr | fw[15:8]))", "(flag_set | fw[7:0] | flags) & ~(flag_clr | fw[15:8])"), (H, "rx_word & en_rx", "rx_word & en_tx"), (H, "|{pend, halted,", "|{pend,"), (H, "(sp_reg & sel[0]) | head", "sp_reg & sel[0]"), (H, "sp_fifo & !head", "sp_fifo"),
     (H, "if (irq[k]) cause", "if (irq[k] & !pend[k]) cause"), (H, "sp_reg & !head", "sp_reg"),
     (B, "h_word | h_pop", "h_word"), (B, "h_word | h_pop", "h_pop"), (B, "full[k] | (tx_level[2*k] & bus_to[k])", "full[k]"), (B, "|(bus_to & full)", "1'b0"), (B, "dst & {4{src == k}}", "dst"), (B, "hold ? h_eng : src", "src"), (B, "dst | ({3'd0, h_push} << h_eng)", "h_push ? {3'd0, h_push} << h_eng : dst & {4{!full[0]}}")]
def one(i):
    f, a, b = M[i]; d = f"{W}/m{i}"; shutil.rmtree(d, ignore_errors=True); shutil.copytree(os.path.join(HERE, "..", "rtl"), d + "/rtl"); s = open(f"{d}/rtl/{f}").read(); assert s.count(a) == 1, (i, a, s.count(a)); open(f"{d}/rtl/{f}", "w").write(s.replace(a, b))
    r = subprocess.run([os.path.join(HERE, "build.sh"), "host"], env={**os.environ, "RTL": d + "/rtl", "OUT": d + "/b"}, capture_output=True, text=True)
    if r.returncode: return i, "BUILD " + r.stdout[-90:].replace("\n", " ")
    r = subprocess.run(["pypy3", os.path.join(HERE, "lockstep.py"), "7", SEC, d + "/b/libhost.so"], capture_output=True, text=True); t = r.stderr.strip().split("\n")[-1]
    return i, "found  " + t[t.find("clock"):][:70] if r.returncode and "Diff" in t else "MISSED" if not r.returncode else "ERROR " + t
bad = 0
with ThreadPoolExecutor(2) as x:
    for i, r in x.map(one, ONLY or range(len(M))): bad += not r.startswith("found"); print(f"{i:2d} {M[i][0]:12s} {" ".join(M[i][2].split())[:58]:58s} {r}", flush=True)
print(len(M) - bad, "of", len(M), "found"); sys.exit(bad)
