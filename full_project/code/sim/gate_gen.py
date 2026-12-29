"""Memory images for gate_tb.v: per episode a set-up program (128 words) and a random program (128 words)."""
import sys, random
from cosim import *
import fuzz
from ptv import Chip, Engine, Shared, setup_words, assemble
r = random.Random(int(sys.argv[2])); out = open(sys.argv[1], "w")
for ep in range(int(sys.argv[3])):
    c = fuzz.config(r); e = Engine([], c, Shared()); e.cfg["wrap"] = c["wrap"]
    items = [i for i in setup_words(e) if i[0] not in ("DIV", "WRAP")] + [i for i in setup_words(e) if i[0] == "DIV"] + [i for i in setup_words(e) if i[0] == "WRAP"]
    base = 3 * len(items) + 1; code = [l for k, (nm, _) in enumerate(items) for l in ("set x, 0", f"load x, [x + {base + k}]", f"cfg {nm}, x")]
    m = assemble("\n".join(code + ["h: jmp h"]))[0] + [v for _, v in items]; m += [0] * (128 - len(m)); f = [r.choice([0, 1, 1, 3, 6]) + .05 for _ in range(11)]
    for w in m + [fuzz.instr(r, f) if r.random() > .002 else r.getrandbits(32) for _ in range(128)]: out.write("%08x\n" % w)
