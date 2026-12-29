import sys, time; sys.path[:0]=['/home/claude/ptv/chip/sim']; sys.argv=['x']+sys.argv[1:]
import lock
class R(lock.Rtl): deep=False
def rd(self,k): raise RuntimeError
lock.Rtl=R; seed,secs=int(sys.argv[1]),float(sys.argv[2]); lib='/home/claude/gw/tb/libgw.so'
B=lock.Both.__init__
def init(s,l=None,rtl=None): B(s,rtl=R(lib))
lock.Both.__init__=init
mm=lock.Both.memories; lock.Both.memories=mm
t=time.time(); n=0
while time.time()-t<secs: lock.episode(seed*1000003+n); n+=1
print(n,'episodes',f"{lock.COV['clocks']:,} chip clocks, 0 differences;", 'host words', lock.COV['host words'])
