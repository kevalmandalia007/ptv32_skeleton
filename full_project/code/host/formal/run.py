"""Proofs of the host block. usage: run.py [NAME...] | --selftest (plants a bug per proof: it must then fail)"""
import os, subprocess, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "rtl"); E = os.path.join(H, "..", "..", "rtl")
JOBS = {"hlink": ("ptv_hlink.v", 2, [("en(rise), .d(fill", "en(rise & !done), .d(fill"), (".d({", ".d({")]), "bus": ("ptv_bus.v", 3, [("hold = h_word | h_pop", "hold = h_word")]),
        "mempair": ("ptv_mempair.v", 3, [("far[m] ? s_rdata[32*N +: 32]", "!far[m] ? s_rdata[32*N +: 32]")]), "stopped": ("ptv_engine.v", 2, [("wire active = run & (&age)", "wire active = (&age)")]), "pads": ("ptv_pads.v", 3, [("x & (&n)", "x & n[1]")])}
BUG = {"hlink": ("if (rise) m <= mosi;", "if (rise & !load) m <= mosi;")}
SHOW = {"hlink": dict(next=1, sck_d=1, hdr=1, n=5, sh=32, cmd=4), "pads": dict(s1=24, s2=24, q=(8, "{f[7].q, f[6].q, f[5].q, f[4].q, f[3].q, f[2].q, f[1].q, f[0].q}"), n=(16, "{f[7].n, f[6].n, f[5].n, f[4].n, f[3].n, f[2].n, f[1].n, f[0].n}"))}
def sh(c, d): return subprocess.run(c, cwd=d, shell=True, capture_output=True, text=True)
self_ = "--selftest" in sys.argv; names = [a for a in sys.argv[1:] if a[0] != "-"] or JOBS; bad = 0
for n in names:
    f, k, bugs = JOBS[n]; d = tempfile.mkdtemp(); t = time.time(); sh(f"cp {E}/ptv_reg.v {E}/ptv_link.v {E}/ptv_txq.v {E}/ptv_rxq.v {R}/*.v {H}/{n}.sv {d}; rm {d}/ptv_core.v", H)
    for sig, w in SHOW.get(n, {}).items():             # yosys cannot look into an instance: bring the internal state out through extra ports
        w, x = w if isinstance(w, tuple) else (w, sig); v = open(f"{d}/{f}").read(); i = v.index("\n);"); v = v[:i] + f"\n    , output wire [{w - 1}:0] f_{sig}" + v[i:]; j = v.rindex("endmodule"); open(f"{d}/{f}", "w").write(v[:j] + f"    assign f_{sig} = {x};\n" + v[j:])
    if n == "stopped": sh(f"rm {d}/*.v; cp {E}/ptv_*.v {d}", H)
    if self_:
        a, b = BUG.get(n, bugs[0]); s = open(f"{d}/{f}").read(); assert a in s, (n, a); open(f"{d}/{f}", "w").write(s.replace(a, b))
    r = sh(f"yowasp-yosys -q -p 'read_verilog -sv -formal *.v {n}.sv; prep -flatten -top p_{n}; async2sync; opt -full; dffunmap; write_smt2 -wires m.smt2'", d); log = r.stdout + r.stderr; ok = r.returncode == 0
    for m in (f"-t {k + 12}", f"-i -t {k}"):
        if not ok: break
        r = sh(f"timeout 900 yowasp-yosys-smtbmc -s z3 {m} --dump-vcd t.vcd m.smt2", d); log = r.stdout + r.stderr; ok = "PASSED" in log
    if self_: print(f"{n:8s} {'EMPTY PROOF' if ok else 'finds its bug'}", flush=True); bad += ok
    else: print(f"{n:8s} {'proven' if ok else 'FAILED'}  {time.time() - t:.0f} s {d}", flush=True); bad += not ok; print("" if ok else log[-900:], end="")
sys.exit(bad)
