"""Phase 3 checks: quantified bottom-up decisions.
Run: python3 checks/decisions.py   (all numbers in ticks of 60 MHz unless stated)
"""
import math

# ---------------------------------------------------------------- D02 delay width
# Timing segments between pin events inside one unit, with allowed error (ticks).
# Values from protocols/ and research/decomposition sheets (micro-sequences).
SEGMENTS = {
 "SPI 15 MHz":        ([2, 2], 0),
 "JTAG 10 MHz":       ([3, 3], 0),
 "SWD 4 MHz":         ([8, 7], 1),
 "HUB75 7.5 MHz":     ([4, 4], 0),
 "I2C 400k":          ([6, 72, 36, 36], 6),     # data setup, low, high (+ margin: minimums)
 "I2C 100k":          ([18, 282, 240, 60], 20),
 "WS2812":            ([24, 51, 48, 27], 8),
 "DShot600":          ([75, 25, 37, 63], 4),
 "1-Wire std":        ([28800, 4200, 360, 3240, 540, 3060], 60),
 "UART 115200 (4x)":  ([130, 130, 130, 130], 3),
 "CAN 1 Mbit":        ([45, 15], 1),
 "USB-LS":            ([40], 0),
 "DMX512":            ([5520, 720, 240], 5),
 "HD44780":           ([27, 33], 3),
 "SENT 3us":          ([900, 1260], 30),
 "NEC IR (gating)":   ([33750, 33750, 101250], 300),
 "PS/2 device":       ([1200, 2400, 2400], 60),
 "MDIO 2.5 MHz":      ([12, 12], 1),
}

def seg_cost(n, maxd):
    """instructions to cover n ticks when one instruction gives 1..2^D ticks; >2 -> timer (2 instr)."""
    per = 1 + maxd
    k = math.ceil(n / per)
    return min(k, 2) if k > 2 else k      # SET timer n ; WAIT timer  = 2 instructions

def best_div(segs, tol, maxd):
    best = None
    for d256 in range(256, 256 * 2000 + 1, 16):    # divider 1.0 .. 2000 in 1/16 steps
        d = d256 / 256
        ns = [max(1, round(s / d)) for s in segs]
        if all(abs(n * d - s) <= tol for n, s in zip(ns, segs)):
            cost = sum(seg_cost(n, maxd) for n in ns)
            if best is None or cost < best[0]:
                best = (cost, d)
    return best

def d02():
    print("D02 delay field width: instructions per unit at the best divider")
    print(f"{'protocol':18} " + " ".join(f"D={D}".rjust(9) for D in (3, 4, 5)))
    tot = {3: 0, 4: 0, 5: 0}
    for name, (segs, tol) in SEGMENTS.items():
        row = []
        for D in (3, 4, 5):
            c, d = best_div(segs, tol, 2 ** D - 1)
            tot[D] += c
            row.append(f"{c}@{d:g}".rjust(9))
        print(f"{name:18} " + " ".join(row))
    print("total instructions:", tot, "| operand bits lost vs D=3:", {3: 0, 4: 1, 5: 2})
    return tot

# ---------------------------------------------------------------- D03 side-set controls
# Controls that must change in the SAME tick as the main action in the protocol's tight loop
# (clock/strobe values, pin directions; 'g' = direction of the whole OUT window).
SIDE = {
 "SPI ctrl": ["SCK"], "SPI target": ["MISO dir"], "JTAG": ["TCK"], "SWD": ["SWCLK", "SWDIO dir"],
 "MDIO": ["MDC", "MDIO dir"], "QSPI": ["CLK", "CS", "g"], "SD native 4-bit": ["CLK", "CMD dir", "g"],
 "cJTAG OScan1": ["TCKC", "TMSC dir"], "Spy-Bi-Wire": ["SBWTCK", "SBWTDIO dir"], "HUB75": ["CLK", "LAT", "OE"],
 "8080 bus": ["WR", "RD", "CS", "g"], "HD44780": ["E", "RW", "g"], "IEEE 1284": ["nStrobe", "nAutoFd"],
 "RS-485": ["DE"], "USB-LS": ["g"], "I2S master": ["BCLK", "LRCLK"], "TDM": ["BCLK", "FS"], "PDM": ["CLK"],
 "MII TX": ["TX_EN"], "RMII TX": ["TX_EN"], "APA102": ["CLK"], "74HC595": ["SRCLK", "RCLK"],
 "BiSS-C": ["MA"], "EnDat": ["CLK", "DE"], "I2C ctrl": ["SCL"], "I3C": ["SCL", "SDA dir"],
 "PS/2 device": ["CLK"], "SSI": ["CLK"], "NES host": ["CLK", "LATCH"], "TM1638": ["CLK", "STB", "DIO dir"],
 "unseen: NAND (ONFI async)": ["WE", "RE", "g"], "unseen: 6800 bus": ["E", "RW", "g"],
}

def d03():
    need = {k: len(v) for k, v in SIDE.items()}
    mx = max(need.values())
    hist = {n: sum(1 for v in need.values() if v == n) for n in range(0, 6)}
    print("\nD03 side-set controls needed in one tick: histogram", hist, "max", mx,
          "->", [k for k, v in need.items() if v == mx])
    for sch, bits in (("a value-only + config dir", 6), ("b value+dir per pin (5)", 11), ("c role-mapped 5", 6), ("c role-mapped 4", 5)):
        print(f"  scheme {sch:28}: rider bits {bits:2}, operand bits left (D=4) {32 - 4 - 4 - bits}")
    print("  WAIT needs cond 7 + target 7 + escape 2 + consume 1 = 17 bits -> requires >= 17 operand bits")
    return mx

# ---------------------------------------------------------------- D06 shift lanes
LANES = {"RMII": 2, "HUB75 RGB111 x2": 6, "VGA RGB222": 6, "QSPI": 4, "MII": 4, "SD 4-bit": 4,
         "HD44780 4-bit": 4, "HD44780 8-bit": 8, "8080": 8, "IEEE 1284": 8, "DVP": 8, "LA": 8,
         "JTAG TMS+TDI": 2, "fields: I2C addr": 7, "MDB 9-bit": 9, "DShot value": 11, "S.BUS channel": 11,
         "HX711 word": 24, "IRIG field": 4, "CAN ID": 11, "CAN ext ID": 29}

def d06():
    s = sorted(set(LANES.values()))
    print("\nD06 shift counts used:", s, "-> distinct", len(s), "(a 3-bit restricted set {1,2,3,4,6,8,16,32} misses",
          [v for v in s if v not in (1, 2, 3, 4, 6, 8, 16, 32)], ")")

# ---------------------------------------------------------------- D09 WAIT resolution
def d09():
    print("\nD09 WAIT wake alignment error vs divider (clocks), and as % of a bit:")
    for name, div, bit in (("UART 9600 (4x)", 156.25, 6250), ("UART 115200 (4x)", 13.02, 520.8),
                           ("PS/2 (div 60)", 60, 3593), ("DALI (div 600)", 600, 50000)):
        print(f"  {name:18}: evaluate on engine ticks -> up to {div:7.1f} clocks ({100*div/bit:4.1f}% of bit); "
              f"evaluate every clock + re-phase -> 1 clock ({100/bit:5.3f}%)")

# ---------------------------------------------------------------- D10 event slots
EVENTS = {"I2C target": ["SDA change while SCL high (START or STOP)"], "I2C ctrl (multi-master)": ["arbitration/STOP watch"],
          "SPI target": ["CS rise (abort)"], "USB-LS": ["SE0"], "CAN": ["bus idle / error"],
          "LA trigger": ["value/mask match on pins"], "quadrature": ["any change A/B"],
          "HDLC": ["flag pattern (matcher)", "abort (7 ones)"], "SD-SPI": ["token 0xFE (matcher)"],
          "IPMB": ["START/STOP", "own address (matcher)"], "E1": ["FAS pattern (matcher)"],
          "DVP": ["VSYNC edge (abort line loop)"], "10BASE-T RX": ["SFD (matcher)", "carrier loss"]}

def d10():
    mx = max(len(v) for v in EVENTS.values())
    print("\nD10 latched events needed at once: max", mx, [k for k, v in EVENTS.items() if len(v) == mx])

# ---------------------------------------------------------------- D08 timer width
MD_BITS = {10: 28, 12: 37, 14: 48, 16: 62, 20: 90, 24: 116, 27: 134}

def d08():
    print("\nD08 timer width: protocols whose longest interval fits at divider 1:", MD_BITS,
          "-> 27 bits = 134/134; 32-bit timer at div 1 = 71.6 s; with the divider (<= 65535) any interval fits in 16 bits + prescale")

if __name__ == "__main__":
    d02(); d03(); d06(); d09(); d10(); d08()
