import re,sys
import klayout.db as k
lef=open('/home/claude/ext/pdkl/RM_IHPSG13_1P_64x16_c2.lef').read()
def rects(txt,layer):
    s=re.split(r'LAYER (\w+)\s*;',txt); return [tuple(map(float,x.split()[:4])) for n,b in zip(s[1::2],s[2::2]) if n==layer for x in re.findall(r'RECT\s+([^;]*);',b)]
obs=rects(lef[lef.index('\n  OBS'):],'Metal4')
L=k.Layout(); L.read(sys.argv[1]); t=L.top_cell(); print(t.name,t.dbbox())
reg=lambda q:k.Region([k.Box(*[round(v/L.dbu) for v in a]) for a in q]).merged()
m4=k.Region(t.begin_shapes_rec(L.layer(50,0))).merged()
gap=[a for a in obs if abs(a[1]-39.085)<.01]; other=[a for a in obs if a not in gap]
u=L.dbu**2
print('gap obstructions',len(gap),'area',round(reg(gap).area()*u,1),'real Metal4 inside them',round((m4&reg(gap)).area()*u,3))
for w in ('VDD!','VDDARRAY!','VSS!'):
    p=rects(re.search(r'(?s)\n  PIN '+re.escape(w)+r'(.*?)END '+re.escape(w),lef)[1],'Metal4'); print(w,len(p),'pins; area',round(reg(p).area()*u,1),'real metal',round((m4&reg(p)).area()*u,1))
print('Metal4 total',round(m4.area()*u,1),'gap x list',[(a[0],a[2]) for a in gap])
# metal in the crossing window of each VDD column
v=[a for a in rects(re.search(r'(?s)\n  PIN VDD!(.*?)END VDD!',lef)[1],'Metal4') if a[3]<40]
win=[(a[0],38.825,a[2],45.465) for a in v]; print('VDD column gaps',len(win),'real Metal4 there',round((m4&reg(win)).area()*u,3), 'metal within 0.21 um beside them',round((m4&(reg([(a[0]-.21,a[1]+.21,a[2]+.21,a[3]-.21) for a in win]))).area()*u,3))
