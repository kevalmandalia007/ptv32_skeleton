"""add / subtract / shift with random and nasty operands on all four engines of the netlist, over the four host wires; results against Python"""
import sys, random; sys.path[:0]=['/home/claude/ptv/chip/sim']
import lock, rp2350; from ptv import assemble
class R(lock.Rtl): deep=False
lib=sys.argv[1]; b=lock.Both(rtl=R(lib)); r=random.Random(5); l=rp2350.Link(4.0,88,0,1); a=rp2350.Api(l); N=int(sys.argv[2]); cnt=[0]
W=assemble("n: pull block\n mov x, osr\n pull block\n mov y, osr\n alu z, x + y\n mov isr, z\n push block\n alu z, x - y\n mov isr, z\n push block\n jmp n")[0]
def v():
    k=r.random(); return r.getrandbits(32) if k<.5 else r.choice([0,1,0xFFFFFFFF,0x80000000,0x7FFFFFFF,0x55555555,0xAAAAAAAA]) if k<.7 else (1<<r.randrange(33))-1 if k<.85 else 1<<r.randrange(32)
def s():
    yield l.wait(6)
    for k in range(4): b.poke(k,0,W)
    yield from a.set_ctrl(on=15); yield from a.set_ctrl(run=15)
    for i in range(N):
        k=i&3; x,y=v(),v(); yield from a.push(k,[x,y]); p,q=yield from a.pop(k,2); assert p==(x+y)&0xFFFFFFFF and q==(x-y)&0xFFFFFFFF,(k,hex(x),hex(y),hex(p),hex(q)); cnt[0]+=2
g=s(); wake=l.t
try:
    while True:
        while wake<=b.t+1: wake=next(g)
        cs,sck,mosi=l.pads(b.t+1); o=b.clock(mosi<<5|sck<<6|cs<<7,0xFF); l.miso(b.t,o[0]>>7)
except StopIteration: print(cnt[0],'results right,',b.t,'clocks')
except (AssertionError,lock.Mismatch) as e: print('WRONG',type(e).__name__,str(e)[:200],'after',cnt[0])
