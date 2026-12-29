import re,ast,json
from collections import defaultdict
src=open('concurrency.py').read()
M=ast.literal_eval(re.search(r"M = (\{.*?\n\})",src,re.S).group(1))
D=json.load(open('/home/claude/decomp/decomposition.json'))
recs={r['id']:r for r in (D['records'] if 'records' in D else next(v for v in D.values() if isinstance(v,list)))}
eng={p:(2 if ('ASYNC' in recs[p]['tr'] and 'FULL' in recs[p]['ip']) else 1) for p in M}
ids=sorted(M); CAP=30
def rates(IN,OUT,optA,E,ks=(2,3,4,5,6)):
    IN=IN if optA else 0
    dp=[defaultdict(int) for _ in range(max(ks)+1)]; dp[0][(0,0,0,0)]=1
    for p in ids:
        b,i,o=M[p][:3]; e=eng[p]
        for c in range(max(ks)-1,-1,-1):
            for (B,I,O,EE),n in list(dp[c].items()):
                dp[c+1][(min(B+b,CAP),min(I+i,CAP),min(O+o,CAP),min(EE+e,9))]+=n
    out={}
    for k in ks:
        f=t=0
        for (B,I,O,EE),n in dp[k].items():
            t+=n; ok=B+max(0,I-IN)+max(0,O-OUT)<=8 and (E is None or EE<=E); f+=n*ok
        out[k]=100*f/t
    return out
def maxpack(IN,OUT,optA):
    IN=IN if optA else 0
    order=sorted(ids,key=lambda p:(M[p][0]*3+M[p][1]*(1 if optA else 2)+M[p][2],p)); ch=[]
    for p in order:
        b=sum(M[q][0] for q in ch+[p]); i=sum(M[q][1] for q in ch+[p]); o=sum(M[q][2] for q in ch+[p])
        if b+max(0,i-IN)+max(0,o-OUT)<=8: ch.append(p)
    return len(ch)
C=[("C0 opt B, SPI host + separate IRQ",5,6,False),
   ("C1 opt A, SPI host + separate IRQ",5,6,True),
   ("C2 opt A, SPI host, IRQ on MISO",5,7,True),
   ("C3 opt A, 2-wire host, IRQ on MISO",6,7,True),
   ("C4 opt A, UART-only host",7,7,True),
   ("C5 opt B, SPI host, IRQ on MISO",5,7,False)]
print("2-timeline protocols:",sum(1 for p in ids if eng[p]==2))
for E in (None,4,6):
    print(f"\n== engines: {E or 'unlimited'} ==  (fit % of all k-protocol combinations)")
    for n,IN,OUT,A in C:
        r=rates(IN,OUT,A,E); print(f"{n:38s}"+"".join(f" k{k}:{v:5.1f}" for k,v in r.items()) + (f"  max:{maxpack(IN,OUT,A)}" if E is None else ""))
