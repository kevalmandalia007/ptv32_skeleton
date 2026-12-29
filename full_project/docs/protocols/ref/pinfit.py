# (bidir, in, out) minimum logic-side needs per protocol (role noted). Pins <=3 with <=3 bidir trivially fit.
need = {
 "2/3 SPI ctrl/target":(0,1,3),"9 JTAG probe (+TRST)":(0,1,4),"24 E1 via LIU":(0,2,2),"25 T1 via LIU":(0,2,2),
 "28-31 SFP mgmt I2C + module pins":(2,3,3),"31 QSFP pins + I2C":(2,2,3),
 "40 MII 10M + MDIO (no CRS/COL/RX_ER)":(1,7,6),"40 MII 10M full":(1,10,6),"41 RMII 10M + MDIO (REF_CLK→clk pin)":(1,3,4),
 "42 Xilinx slave serial":(0,2,3),"43 Intel PS":(0,2,3),"44 Lattice slave SPI":(0,2,3),"45 SPI flash":(0,1,3),
 "46 QSPI flash":(4,0,2),"47 SD SPI mode":(0,1,3),"48 SD 4-bit":(5,0,1),"53 AVR ISP":(0,1,3),
 "58 Logic analyser 8ch":(0,8,0),"59 Pattern generator 8ch":(0,0,8),"95 595+165 expanders":(0,1,4),
 "97 Quadrature A/B/Z":(0,3,0),"91 HUB75 1/32 scan":(0,0,14),"91 HUB75 1/16 scan":(0,0,13),
 "111-113 BiSS/SSI/EnDat (RS-422/485)":(0,1,3),"125/126 I2S/TDM master":(0,1,3),
 "130 HD44780 4-bit write-only":(0,0,6),"130 HD44780 8-bit with busy read":(8,0,3),
 "131 8080 LCD write-only 8-bit":(0,0,12),"131 8080 LCD read+write":(8,0,4),
 "132 IEEE1284 host, full status":(0,5,12),"132 IEEE1284 host, Busy+nAck only":(0,2,12),"132 IEEE1284 printer side":(0,12,5),
 "133 GPIB full (logic-side bidir via 75160/161)":(16,0,3),"133 GPIB listener-only (ext. OC drivers)":(0,11,2),
 "134 VGA RGB222":(0,0,8),"134 VGA RGB111":(0,0,5),"135 DVP camera + SCCB":(2,11,1),
}
def fit(b,i,o,optA):
    uio=8-b
    if uio<0: return None
    if optA: i2=max(0,i-5)
    else: i2=i
    uio-=i2
    if uio<0: return None
    o2=max(0,o-6); uio-=o2
    if uio<0: return None
    return 8-uio  # uio used
print(f"{'protocol':48s} need(b,i,o) total  A(uio used)  B(uio used)")
for k,(b,i,o) in need.items():
    a=fit(b,i,o,True); bb=fit(b,i,o,False)
    print(f"{k:48s} ({b},{i},{o})  {b+i+o:3d}   {('fits/'+str(a)) if a is not None else 'NO':10s}  {('fits/'+str(bb)) if bb is not None else 'NO'}")
