# Corrections found by the consistency audit (run 11 Dec 2026). Applied on top of data1-4.py.
# Each entry: (protocol id, field, action, value, reason)
LONG = 65535   # T.LONG means: a single interval longer than 65 535 ticks (1.09 ms), i.e. beyond a 16-bit tick count.

FIXES = [
 (11, "prims", "add", "P.CLKO", "Device role generates the PS/2 clock (open-drain)."),
 (24, "prims", "add", "P.CLKO", "TX side provides TXC to the LIU when we own timing."),
 (25, "prims", "add", "P.CLKO", "TX side provides TXC to the LIU when we own timing."),
 (86, "prims", "add", "P.CLKO", "When we own timing we drive TXC."),
 (101, "tr", "add", "ASYNC", "Bidirectional DShot telemetry reply is start-synchronised."),
 (108, "tr", "add", "ASYNC", "DALI frames start with a start bit; decoded by edge-sync + delayed sampling."),
 (106, "sc", "add", "MULTI", "SOF/EOD/EOF are special symbols."),
 (33, "ip", "add", "MMASTER", "PMBus inherits SMBus multi-master arbitration."),
 (122, "ip", "add", "INBIT", "ADB service request is signalled inside the command stop bit."),
 (54, "dl", "set", None, "UPDI guard time is a minimum gap, not a response deadline."),
 (77, "dl", "set", None, "The 15 ms response limit binds the sensor, not us."),
 (97, "md", "set", 1000, "Quadrature uses the free-running counter for timestamps; no long interval is timed."),
 (108, "integ", "set", "send-twice redundancy for configuration commands; no checksum", "Text contradicted I.CPL."),
]
# T.LONG made consistent with md > LONG
for pid in (4, 5, 6, 28, 29, 30, 34, 35, 36, 37, 38, 46, 54, 56, 58, 59, 60, 61, 70, 73, 76, 78, 80, 81, 83, 91, 103, 115):
    FIXES.append((pid, "prims", "add", "T.LONG", "Longest timed interval exceeds 65 535 ticks (timeouts, gaps, reset detection, plane/period times)."))
for pid in (15, 62, 88, 89):
    FIXES.append((pid, "prims", "remove", "T.LONG", "Longest interval fits in 16 bits (<= 1.09 ms)."))

# Known, accepted exceptions to the audit rules (documented, not changed):
EXCEPTIONS = [
 (134, "P.CLKO without timing reference OWN: XCLK is a free-running reference clock for the camera; data timing follows PCLK."),
 (101, "Deadline set without C.RESP: the line must be turned around (C.TURN) before the ESC replies ~30 us later."),
 ((61, 96, 98, 99, 100), "No bit shifting: these carry one scalar per pulse (duty, distance, step interval, servo position, PPM channel) -> 'duration operand from FIFO', not a bitstream."),
]

def apply(recs):
    by = {r["id"]: r for r in recs}
    for pid, field, action, value, _ in FIXES:
        r = by[pid]
        if action == "add":
            if value not in r[field]: r[field].append(value)
        elif action == "remove":
            if value in r[field]: r[field].remove(value)
        elif action == "set":
            r[field] = value
    return recs
