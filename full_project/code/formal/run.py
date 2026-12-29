"""All proofs of the engine blocks. usage: run.py [NAME...]   needs yowasp-yosys and z3-solver (pip).
run.py --selftest plants one bug per proof and checks that the proof then fails, so that none of them is empty."""
import subprocess, sys, os, time, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); RTL = os.path.join(HERE, "..", "rtl"); LIB = os.path.join(os.environ.get("TOOLS", "/home/claude"), "pdk/sg13cmos5l_stdcell_slow_1p08V_125C.lib")
src = " ".join(sorted(f for f in os.listdir(RTL) if f.endswith(".v")))
def sh(cmd, d): return subprocess.run(cmd, cwd=d, shell=True, capture_output=True, text=True)
#        name          top           file         method  defines         depth
JOBS = [("add",        "p_add",      "comb.sv",   "sat", "",             0), ("add_cells", "p_add",      "comb.sv", "sat", "-DPTV_CELLS", 0),
        ("illegal",    "p_illegal",  "comb.sv",   "sat", "",             0), ("cond",      "p_cond",     "comb.sv", "sat", "",             0),
        ("datapath",   "p_datapath", "comb.sv",   "sat", "",             0), ("pins",      "p_pins",     "pins.sv", "smt", "",             4),
        # X.inc is put inside block X, where it sees the internal state
        ("txq",        "ptv_txq",    "txq.inc",   "ind", "",             2), ("rxq",       "ptv_rxq",    "rxq.inc", "ind", "",             2),
        ("crc",        "ptv_crc",    "crc.inc",   "ind", "",             2), ("engine",    "ptv_engine", "engine.inc", "ind", "",          3)]
BUG = {"add": ("ptv_add32.v", "merges(i, 5) & 1)", "merges(i, 4) & 1)"), "add_cells": ("ptv_add32.v", ".A1(p), .A2(gl), .B1(g), .Y(g_out)", ".A1(p), .A2(g), .B1(gl), .Y(g_out)"),
       "illegal": ("ptv_decode.v", "o[16:13] == 4'b0010 | o[0]", "o[0]"), "cond": ("ptv_cond.v", "prior == inv & !blind", "prior == inv"),
       "datapath": ("ptv_datapath.v", "n != 5'd0}", "1'b1}"), "pins": ("ptv_pins.v", "- 6'd24;", "- 6'd23;"), "txq": ("ptv_txq.v", "we & !level[1]", "we"),
       "rxq": ("ptv_rxq.v", "tag & ~{host_pop, served}", "tag & ~{host_pop, 4'd0}"), "crc": ("ptv_crc.v", "cnt <= ~n;", "cnt <= -n;"),
       "engine": ("ptv_engine.v", "(osr_empty ? tx_level[1] : tx_ne)", "tx_ne")}
self_ = "--selftest" in sys.argv; names = [a for a in sys.argv[1:] if a[0] != "-"]
bad = 0
for name, top, f, how, defs, k in JOBS:
    if names and name not in names: continue
    if not os.path.exists(os.path.join(HERE, f)): continue
    t = time.time(); d = tempfile.mkdtemp(); sh(f"cp {RTL}/*.v {HERE}/{f} {d}; cp {LIB} {d}/cells.lib", HERE)
    if self_:
        g, a, b = BUG[name]; v = open(f"{d}/{g}").read(); assert a in v, (name, a); open(f"{d}/{g}", "w").write(v.replace(a, b))
    if f.endswith(".inc"):
        v = open(f"{d}/{top}.v").read(); k0 = v.index("endmodule", v.index(f"module {top} ")); open(f"{d}/{top}.v", "w").write(v[:k0] + open(os.path.join(HERE, f)).read() + v[k0:]); f = ""
    lib = "read_liberty -overwrite -ignore_miss_func cells.lib\n" if defs else ""
    ys = f"read_verilog -sv -formal {defs} {src} {f}\n{lib}prep -flatten -top {top}\n"
    if how == "sat": ys += f"opt -full\nsat -verify -prove ok 1 -show-inputs {top}\n"
    else: ys += "async2sync\nopt -full\ndffunmap\nwrite_smt2 -wires m.smt2\n"
    open(d + "/p.ys", "w").write(ys); r = sh("yowasp-yosys -q p.ys", d); ok = r.returncode == 0; log = r.stdout + r.stderr
    if ok and how != "sat":
        for mode in (f"-t {k + 6}", f"-i -t {k}") if how == "ind" else (f"-t {k}",):
            r = sh(f"yowasp-yosys-smtbmc -s {os.environ.get('SOLVER', 'z3')} {mode} --dump-vcd {d}/t.vcd m.smt2", d); log = r.stdout + r.stderr; ok = ok and "PASSED" in log
            if not ok: break
    if self_: print(f"{name:10s} {'EMPTY PROOF' if ok else 'finds its bug'}", "" if "rror: " not in log and "ERROR: " not in log.replace("ERROR: Called with -verify", "") else log[-300:], flush=True); bad += ok; continue
    bad += not ok; print(f"{name:10s} {'proven' if ok else 'FAILED'}  {time.time() - t:.0f} s", flush=True)
    if not ok: print(log[-2500:], d)
sys.exit(bad)
