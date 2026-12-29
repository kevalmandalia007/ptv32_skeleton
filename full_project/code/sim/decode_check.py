"""ptv_decode.illegal against ptv.decode() for words one to three bits away from legal ones, all 16 opcodes. usage: decode_check.py N"""
import sys, random, subprocess, os, tempfile
import cosim
from ptv import decode, Illegal, OP
import fuzz
r = random.Random(4); n = int(sys.argv[1]) if len(sys.argv) > 1 else 400000; d = tempfile.mkdtemp(); bad = 0
with open(d + "/w.hex", "w") as f:
    for k in range(n):
        w = fuzz.instr(r, [1] * 11)
        for _ in range(r.randrange(4)): w ^= 1 << r.randrange(32)
        if k % 50 == 0: w = r.getrandbits(32)
        try: decode(w); i = 0
        except Illegal: i = 1
        bad += i; f.write("%09x\n" % (i << 32 | w))
open(d + "/t.v", "w").write("""module t; reg [32:0] m [0:%d]; reg [31:0] ins; wire ill; integer i, e = 0;
 ptv_decode u(.ins(ins), .illegal(ill)); initial begin $readmemh("%s/w.hex", m); for (i = 0; i < %d; i = i + 1) begin ins = m[i][31:0]; #1; if (ill !== m[i][32]) begin e = e + 1; if (e < 5) $display("%%h", m[i]); end end $display("%%0d wrong", e); end endmodule""" % (n - 1, d, n))
subprocess.run(["iverilog", "-g2012", "-o", d + "/t", d + "/t.v", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../rtl/ptv_decode.v")], check=True)
print(n, "words,", bad, "illegal:", subprocess.run(["vvp", d + "/t"], capture_output=True, text=True).stdout.strip())
