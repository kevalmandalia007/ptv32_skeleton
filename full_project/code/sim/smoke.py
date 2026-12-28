from cosim import *
from ptv import Chip
c=Chip(); w=assemble("s: set x, 5\n l: set pins, 1 [2]\n set pins, 0\n alu y, y + 3\n jmp x--, l\n pull block\n mov isr, osr\n push\n jmp s")[0]
c.add(w,dict(set_base=13,div=1.5),owns=[13]); h=Host(c); h.q[0]=[1,2,3]
for _ in range(400): h.step()
print(h.rx, c.engines[0].halted)
