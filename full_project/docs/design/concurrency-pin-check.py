import itertools, csv
# Minimum working pin set per protocol: (bidir, in, out, note). Bidir = same wire driven and read (open-drain / turnaround).
M = {
1:(0,1,1,"TX out, RX in"),2:(0,1,3,"CS SCK MOSI out, MISO in"),3:(0,3,1,"CS SCK MOSI in, MISO out (sole target)"),
4:(2,0,0,"SCL SDA open-drain"),5:(2,0,0,"SCL SDA open-drain"),6:(2,0,0,"D+ D-"),7:(2,0,0,"D+ D-"),
8:(0,1,2,"TD+/TD- out (no pre-emphasis), RD via comparator in"),9:(0,1,3,"TCK TMS TDI out, TDO in (no TRST)"),
10:(1,0,1,"SWCLK out, SWDIO bidir"),11:(2,0,0,"CLK DATA open-drain"),12:(0,1,1,"TXD out, RXD in (transceiver)"),
13:(0,1,1,"PPS out, capture in"),14:(0,1,0,"receive"),15:(0,1,0,"receive"),16:(0,1,0,"receive"),17:(0,1,0,"GNSS TX → us"),
18:(0,1,0,"receive"),19:(0,1,0,"receive"),20:(0,1,0,"receive"),21:(0,1,0,"receive"),22:(0,1,0,"10 MHz in"),23:(0,2,0,"two PPS in"),
24:(0,2,2,"RXD RXC in, TXD TXC out"),25:(0,2,2,"RXD RXC in, TXD TXC out"),26:(1,0,1,"MDC out, MDIO bidir"),27:(1,0,1,"MDC out, MDIO bidir"),
28:(2,0,0,"I2C"),29:(2,0,0,"I2C"),30:(2,0,0,"I2C"),31:(0,3,1,"TX_DISABLE out; TX_FAULT LOS MOD_ABS in"),
32:(2,0,0,"I2C (+1 in for ALERT)"),33:(2,0,0,"I2C (+1 in for ALERT)"),34:(2,0,0,"I2C"),35:(2,0,0,"I2C"),36:(2,0,0,"I2C"),
37:(2,0,0,"SCL SDA"),38:(2,0,0,"I2C"),39:(2,0,0,"I2C-like"),40:(1,7,6,"MII minimal + MDIO"),41:(1,3,4,"RMII + MDIO; chip clk = REF_CLK"),
42:(0,2,3,"PROG_B CCLK DIN out; INIT_B DONE in"),43:(0,2,3,"nCONFIG DCLK DATA0 out; nSTATUS CONF_DONE in"),
44:(0,1,4,"iCE40: CS SCK MOSI CRESET out; CDONE in"),45:(0,1,3,"SPI"),46:(4,0,2,"CS SCK out; IO0-3 bidir"),
47:(0,1,3,"SPI"),48:(2,0,1,"1-bit: CLK out; CMD DAT0 bidir (4-bit: 5 bidir)"),49:(2,0,1,"CLK out; CMD DAT0 bidir"),
50:(1,0,1,"TCKC out, TMSC bidir"),51:(0,1,0,"SWO in"),52:(1,0,1,"SBWTCK out, SBWTDIO bidir"),53:(0,1,3,"SCK MOSI RESET out, MISO in"),
54:(1,0,0,"single wire"),55:(1,0,1,"CLK out, DATA bidir"),56:(1,0,0,"RESET line"),57:(1,0,2,"PGC MCLR out, PGD bidir"),
58:(0,4,0,"4 channels (configurable 1-8)"),59:(0,0,4,"4 channels (configurable 1-8)"),60:(0,1,1,"PWM out, counter in"),
61:(0,1,1,"PWM out, tach in"),62:(1,0,0,"DQ"),63:(1,0,0,"DQ"),64:(0,1,1,"TX RX"),65:(0,1,1,"TX RX"),66:(0,1,2,"TX DE out, RX in"),
67:(0,1,1,"TXD RXD"),68:(0,1,2,"TX DE out, RX in"),69:(0,1,1,"TX RX"),70:(0,1,2,"RS-485"),71:(0,1,2,"RS-485"),72:(0,1,2,"RS-485"),
73:(0,1,2,"RS-485"),74:(0,1,1,"TX RX"),75:(1,0,2,"CLK RST out, I/O bidir"),76:(0,1,0,"receive"),77:(1,0,0,"data line"),
78:(0,1,2,"TX DE out, RX in"),79:(0,1,1,"TX RX"),80:(0,1,1,"TX RX"),81:(0,1,1,"TX RX"),82:(0,1,2,"TX RTS out, RX in"),
83:(0,1,2,"TX EN out, RX in"),84:(0,1,2,"RS-485"),85:(0,1,1,"TX RX"),86:(0,3,1,"TXD out; RXD RXC TXC in"),87:(0,2,0,"D0 D1 in"),
88:(0,0,1,"DIN"),89:(0,0,1,"DIN"),90:(0,0,2,"CI DI"),91:(0,0,13,"HUB75 1/16 scan"),92:(1,0,0,"data"),93:(0,1,1,"PD_SCK out, DOUT in"),
94:(1,0,1,"TM1637: CLK out, DIO bidir"),95:(0,0,3,"74HC595: SER SRCLK RCLK (165 adds 1 in, 1 out)"),96:(0,1,1,"TRIG out, ECHO in"),
97:(0,2,0,"A B (Z +1)"),98:(0,0,2,"STEP DIR"),99:(0,0,1,"PWM"),100:(0,1,0,"receive"),101:(0,0,1,"signal"),102:(0,0,2,"H-bridge IN1 IN2"),
103:(0,1,0,"receive"),104:(0,1,1,"sync out, data in"),105:(0,1,1,"TX RX"),106:(0,1,1,"TX RX"),107:(0,1,1,"TXD RXD"),108:(0,1,1,"TX RX"),
109:(0,2,2,"TX A/B out, RX 1/0 in"),110:(0,2,2,"TX/TXb out, RX/RXb in"),111:(0,1,1,"MA out, SLO in"),112:(0,1,1,"CLK out, DATA in"),
113:(0,1,3,"CLOCK DATA DE out, DATA in"),114:(0,1,2,"TX DE out, RX in"),115:(0,1,1,"BMC TX out, comparator in"),
116:(0,0,1,"IR LED"),117:(0,0,1,"IR LED"),118:(0,0,1,"IR LED"),119:(0,0,1,"IR LED"),120:(0,1,0,"receiver"),121:(1,0,0,"CEC"),
122:(1,0,0,"ADB"),123:(0,1,2,"LATCH CLK out, DATA in"),124:(1,0,0,"data"),125:(0,0,3,"SCK WS SD (TX)"),126:(0,0,3,"BCLK FS SD (TX)"),
127:(0,1,1,"CLK out, DATA in"),128:(0,0,1,"TX"),129:(0,0,1,"TX via RS-422 driver"),130:(0,0,6,"4-bit write-only"),
131:(0,0,12,"8-bit write-only"),132:(0,2,12,"host, Busy + nAck"),133:(0,0,5,"RGB111 + syncs"),134:(2,11,1,"DVP + SCCB"),
}
names={}
for r in csv.DictReader(open('/home/claude/catalogue/protocol_catalogue_implementable.csv')): names[int(r['ID'])]=r['Protocol']
assert set(M)==set(names), set(names)^set(M)
IN,OUT,BI=5,6,8
def uio_need(b,i,o,optA): return b + (max(0,i-IN) if optA else i) + max(0,o-OUT)
def fits(ps,optA):
    b=sum(M[p][0] for p in ps); i=sum(M[p][1] for p in ps); o=sum(M[p][2] for p in ps)
    return uio_need(b,i,o,optA)<=BI
ids=sorted(M)
# per-protocol pin totals
tot={p:sum(M[p][:3]) for p in ids}
from collections import Counter
print("Pins per protocol (minimum):",sorted(Counter(tot.values()).items()))
for opt in (True,False):
    alone=[p for p in ids if not fits([p],opt)]
    print("\nOption","A" if opt else "B","- doesn't fit alone:",[names[p] for p in alone])
    for k in (2,3,4):
        n=f=0
        for c in itertools.combinations(ids,k):
            n+=1; f+=fits(c,opt)
        print(f"  {k} at once: {f}/{n} combinations fit ({100*f/n:.1f}%)")
# how many protocols could run at once if engines were unlimited: greedy by cheapest
def maxpack(optA):
    order=sorted(ids,key=lambda p:(M[p][0]*3+M[p][1]*(1 if optA else 2)+M[p][2], p))
    chosen=[]
    for p in order:
        if fits(chosen+[p],optA): chosen.append(p)
    return len(chosen)
print("\nIf engines were unlimited, max concurrent (cheapest-first): A =",maxpack(True),", B =",maxpack(False))
# heavy protocols: what can run alongside them (option B)
for p in (40,46,48,91,130,131,132,133,134,58):
    for opt in (True,False):
        ok=[q for q in ids if q!=p and fits([p,q],opt)]
        print(f"{names[p][:34]:34s} opt {'A' if opt else 'B'}: can pair with {len(ok)}/133")
# demo sets
demos={
 "Problem-statement core: UART + SPI ctrl + I2C ctrl + JTAG":[1,2,4,9],
 "Problem-statement alt: UART + I2C target + SPI target + CAN":[1,5,3,12],
 "HFT rack mgmt: SFP I2C + MDIO + PPS timestamp + UART console":[28,26,13,1],
 "HFT timing: PPS + IRIG-B + NMEA ToD + 10 MHz monitor":[13,14,17,22],
 "Debug probe: JTAG + SWD + SWO + UART":[9,10,51,1],
 "4 x I2C buses (max)":[4,5,28,32],
 "5 x I2C (needs 5 engines anyway)":[4,5,28,32,34],
 "Storage + display: QSPI + HD44780 + I2C + UART":[46,130,4,1],
}
print()
for d,ps in demos.items():
    b=sum(M[p][0] for p in ps); i=sum(M[p][1] for p in ps); o=sum(M[p][2] for p in ps)
    print(f"{d:62s} b{b} i{i} o{o}  A uio {uio_need(b,i,o,True)}/8 {'OK' if fits(ps,True) else 'NO'}  B uio {uio_need(b,i,o,False)}/8 {'OK' if fits(ps,False) else 'NO'}")
json_out=[(p,names[p],*M[p]) for p in ids]
import json; json.dump(json_out,open('min_pins.json','w'),indent=0)
