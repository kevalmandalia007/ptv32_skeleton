def crc(data,w,poly,init,refin,refout,xorout):
    mask=(1<<w)-1; reg=init
    for b in data:
        bits=[(b>>i)&1 for i in range(8)] if refin else [(b>>(7-i))&1 for i in range(8)]
        for x in bits:
            fb=x^((reg>>(w-1))&1); reg=((reg<<1)&mask)^(poly if fb else 0)
    if refout: reg=int(format(reg,'0%db'%w)[::-1],2)
    return reg^xorout
S=b"123456789"
print("CRC-8/MAXIM (1-Wire)", hex(crc(S,8,0x31,0,True,True,0)), "expect 0xa1")
print("CRC-8/SAE-J1850", hex(crc(S,8,0x1D,0xFF,False,False,0xFF)), "expect 0x4b")
print("CRC-16/KERMIT-like OSDP? (0x1021 init 0x1D0F noref)", hex(crc(S,16,0x1021,0x1D0F,False,False,0)),"(=CRC-16/AUG-CCITT check 0xe5cc)")
osdp=bytes([0x53,0x05,0x08,0x00,0x04,0x60]); c=crc(osdp,16,0x1021,0x1D0F,False,False,0)
print("OSDP POLL crc",hex(c),"LE bytes",hex(c&0xff),hex(c>>8),"expect BC 89")
# CCSA ToD: find params giving 0x17 and 0xF7
f1=bytes([0x01,0x20,0x00,0x10,0x00,0x02,0xFF,0x45,0,0,0,0,0x06,0x16,0x0F,0x00,0xFF,0,0,0])
f2=bytes([0x01,0x03,0x00,0x10,0x02,0x00,0x03]+[0]*13)
for refin in (False,True):
  for refout in (False,True):
    for xo in (0,0xFF):
      a=crc(f1,8,0x31,0xFF,refin,refout,xo); b=crc(f2,8,0x31,0xFF,refin,refout,xo)
      if (a,b)==(0x17,0xF7): print("CCSA ToD CRC8 poly31 init FF refin",refin,"refout",refout,"xor",hex(xo))
# BACnet MS/TP header CRC: x^8+x^7+1, reflected implementation, init FF, ones complement
def mstp_hdr(bs):
    c=0xFF
    for b in bs:
        t=(c^b)&0xFF
        t=t^(t<<1)^(t<<2)^(t<<3)^(t<<4)^(t<<5)^(t<<6)^(t<<7)
        c=(t&0xFE)^((t>>8)&1)
    return (~c)&0xFF
# token frame example from ASHRAE 135 Annex G: type 0, DA 0x10, SA 0x05, len 0 -> header CRC 0x73
print("MS/TP hdr CRC token 10<-05", hex(mstp_hdr([0x00,0x10,0x05,0x00,0x00])), "expect 0x73 (Annex G example)")
print("MS/TP hdr as generic CRC8 poly 0x81 refl:", hex(crc(bytes([0x00,0x10,0x05,0,0]),8,0x81,0xFF,True,True,0xFF)))
# IO-Link checksum
def iol(octets):
    x=0x52
    for o in octets: x^=o
    d=[(x>>i)&1 for i in range(8)]
    D5=d[7]^d[5]^d[3]^d[1]; D4=d[6]^d[4]^d[2]^d[0]; D3=d[7]^d[6]; D2=d[5]^d[4]; D1=d[3]^d[2]; D0=d[1]^d[0]
    return D5<<5|D4<<4|D3<<3|D2<<2|D1<<1|D0
print("IO-Link MC A2 CKT 00 ->",hex(iol([0xA2,0x00])),"expect 0 ; reply OD 40 CKS 0x40|chk ->",hex(0x40|iol([0x40,0x40])),"expect 0x6d (real device)")
# LIN PID
def pid(i): p0=(i^(i>>1)^(i>>2)^(i>>4))&1; p1=(~((i>>1)^(i>>3)^(i>>4)^(i>>5)))&1; return i|p0<<6|p1<<7
print("LIN PID 0x3C",hex(pid(0x3C)),"expect 0x3c; 0x3D",hex(pid(0x3D)),"expect 0x7d; 0x10",hex(pid(0x10)),"expect 0x50")
# DShot CRC
def dshot(thr,tel=0):
    v=(thr<<1)|tel; c=(v^(v>>4)^(v>>8))&0xF; return (v<<4)|c
print("DShot throttle 1046 tel0 ->",hex(dshot(1046)),"(16-bit frame)")
# SENT CRC4: poly x^4+x^3+x^2+1 (0xD), seed 0b0101, over data nibbles (not status), SAE 2010 recommends extra 0 nibble
def sent(nibs,aug=True):
    c=5
    for n in nibs+([0] if aug else []):
        for i in range(3,-1,-1):
            fb=((c>>3)&1)^((n>>i)&1); c=((c<<1)&0xF)^(0xD if fb else 0)
    return c
print("SENT CRC example nibbles 0x7,0x4,0xC,0x0,0x0,0x0 ->",hex(sent([7,4,0xC,0,0,0])))
# DCC error byte example: addr 3, cmd 0x6F -> xor
print("DCC addr 0x03 instr 0x6F err",hex(0x03^0x6F))
# Wiegand 26 parity example FC=1 card=1
fc,cn=1,1; bits=format(fc,'08b')+format(cn,'016b'); ep=bits[:12].count('1')%2; op=1-bits[12:].count('1')%2
print("Wiegand26 FC1 card1:",str(ep)+bits+str(op))
# 4b5b USB-PD symbol table sanity: all data codes unique, 5 bits
t=['11110','01001','10100','10101','01010','01011','01110','01111','10010','10011','10110','10111','11010','11011','11100','11101']
print("USB-PD 4b5b unique:",len(set(t))==16)
# ticks per bit table for batch 2/3
for name,rate in [("I2C Hs 3.4M",3.4e6),("I3C 4M push-pull reduced",4e6),("MDIO 2.5M",2.5e6),("E1 2.048M",2.048e6),("T1 1.544M",1.544e6),("Profibus 1.5M",1.5e6),("CAN FD 2M",2e6),("1553 1M",1e6),("T-format 2.5M",2.5e6),("WS2812 800k",8e5),("DShot600",6e5),("S/PDIF 32k cell 4.096M",4.096e6),("I2S 48k*64",3.072e6),("USB-PD 300k",3e5),("IRIG-G 10k",1e4),("VGA pix 25.175M",25.175e6)]:
    print(f"{name:28s} {60e6/rate:8.2f} ticks")
