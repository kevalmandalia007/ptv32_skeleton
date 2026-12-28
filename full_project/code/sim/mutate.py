"""Plant one bug at a time in a copy of the RTL and check that the fuzzer finds it. usage: mutate.py WORKDIR SECONDS [part/of]"""
import sys, subprocess, shutil, os
M = [("ptv_engine.v", "pc == wrap[6:0] ? wrap[13:7]", "pc == wrap[6:0] ? wrap[6:0]"), ("ptv_engine.v", "!is_wait & !in_pend |", "!is_wait |"),
     ("ptv_engine.v", "(osr_empty ? tx_level[1] : tx_ne)", "tx_ne"), ("ptv_engine.v", "| (dry & pull_block)", "| dry"),
     ("ptv_engine.v", "wire if_push  = !ins[15] | isr_full", "wire if_push  = 1'b1"), ("ptv_engine.v", "lo_msb & !timebase[31]", "1'b0"),
     ("ptv_engine.v", "ev_a_now = ev_a | hit_a", "ev_a_now = ev_a"), ("ptv_engine.v", "!(w1c & mv[1])", "1'b1"),
     ("ptv_engine.v", ".rephase(wake)", ".rephase(1'b0)"), ("ptv_engine.v", ".no_history(moved)", ".no_history(1'b0)"),
     ("ptv_engine.v", "active & tick & !(slot & illegal)", "active & tick"), ("ptv_engine.v", "second <= is_ldst;", "second <= 1'b0;"),
     ("ptv_engine.v", "crc_spr & crc_busy)", "1'b0)"), ("ptv_engine.v", "is_push & |ins[14:10] ?", "|ins[14:10] ?"),
     ("ptv_decode.v", "4'd1:    bad = o[16:11] == 6'd3 | o[16:13] == 4'b0010 | o[0];", "4'd1:    bad = o[16:11] == 6'd3 | o[0];"),
     ("ptv_decode.v", "| (!ins[27] & |ins[26:22])", ""), ("ptv_decode.v", "t_alu ? o[13:11] == 3'd1", "t_alu ? o[11]"),
     ("ptv_crc.v", "cnt <= ~n;", "cnt <= -n;"), ("ptv_crc.v", "poly[i] | width[i+1]", "poly[i]"), ("ptv_txq.v", "we & !level[1]", "we & !level[0]"),
     ("ptv_rxq.v", "tag & ~{host_pop, served}", "tag & ~{host_pop, 4'd0}"), ("ptv_tick.v", "hold | rephase | div_we", "hold | rephase"),
     ("ptv_pins.v", "en(hit_v | side_v), .d(hit_v ? w_d[P] : side_d)", "en(hit_v | side_v), .d(side_v ? side_d : w_d[P])"), ("ptv_pins.v", "over[5] ? k[4:0] >= first", "1'b1 ? k[4:0] >= first"),
     ("ptv_cond.v", "code[2:0] ^ flagxor", "code[2:0]"), ("ptv_datapath.v", "ld_size[1] ? mem_rdata[31:16]", "1'b0 ? mem_rdata[31:16]"),
     ("ptv_engine.v", "(paused ? !step : done)", "!step"), ("ptv_engine.v", "& !halted & !paused;", "& !halted;"), ("ptv_engine.v", "osr_pc = from_osr ?", "osr_pc = 1'b1 ?"), ("ptv_engine.v", "(n_out > k)", "(n_out >= k)"),
     ("ptv_engine.v", "if (done) pc <= pc_nxt;", "pc <= pc_nxt;"), ("ptv_datapath.v", "2'd3: base = w[6:0];", "2'd3: base = z[6:0];"), ("ptv_add32.v", "(p_low ^ (FLIP != 0))", "p_low") if False else ("ptv_add32.v", "assign pl = p_low ^ (FLIP != 0);", "assign pl = p_low;")]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); wd, secs = sys.argv[1], sys.argv[2]
part, of = (map(int, sys.argv[3].split("/")) if len(sys.argv) > 3 else (0, 1)); missed = 0
os.makedirs(wd, exist_ok=True)
for d in ("isa", "rtl", "sim"): shutil.copytree(os.path.join(root, d), os.path.join(wd, d), dirs_exist_ok=True)
for k, (f, a, b) in enumerate(M):
    if k % of != part: continue
    src = open(os.path.join(root, "rtl", f)).read(); assert src.count(a) == 1, (f, a, src.count(a))
    open(os.path.join(wd, "rtl", f), "w").write(src.replace(a, b))
    subprocess.run([os.path.join(wd, "sim", "build.sh")], check=True, stdout=subprocess.DEVNULL)
    r = subprocess.run(["pypy3", "fuzz.py", str(100 + k), secs], cwd=os.path.join(wd, "sim"), capture_output=True, text=True).stdout
    hit = r.startswith("FAIL"); missed += not hit
    print(f"{k:2d} {'caught' if hit else 'MISSED'}  {f}: {a[:60]}  {r[:90] if hit else ''}", flush=True)
    open(os.path.join(wd, "rtl", f), "w").write(src)
print("missed:", missed)
