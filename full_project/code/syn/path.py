"""path.py DIR [ENDPOINT-PREFIX]: worst path of a run with the RTL net names that survived synthesis"""
import re, sys
d = sys.argv[1]; pre = sys.argv[2] if len(sys.argv) > 2 else ""
net = open(d + "/net.v").read(); out = {}
for m in re.finditer(r"sg13cmos5l_\w+ (\S+) \((.*?)\);", net, re.S):
    o = re.search(r"\.(?:X|Y|Q)\((.*?)\)", m.group(2))
    if o: out[m.group(1)] = o.group(1).strip()
alias = {}
for a, b in re.findall(r"assign (\S+(?: \[\d+\])?) = (\S+(?: \[\d+\])?);", net): alias.setdefault(b, []).append(a)
for p in open(d + "/paths.txt").read().split("Startpoint")[1:]:
    if "recovery" in p or not re.search(r"Endpoint: " + pre, p): continue
    for ln in p.splitlines():
        m = re.search(r"([\d.]+)\s+([\d.]+) [\^v] (\S+?)/(\w+) \((\w+)\)", ln)
        if m: i = m.group(3); n = out.get(i, ""); print(m.group(2), i, m.group(5).replace("sg13cmos5l_", ""), n, *alias.get(n, []))
    print(re.search(r"[-\d.]+\s+slack.*", p).group(0)); break
