import sys, re
d = open(sys.argv[1], 'rb').read()
seen = set()
for p in sys.argv[2:]:
    for m in re.finditer(re.escape(p.encode()), d[0x1b7f000:0x21f9000]):
        a = m.start() + 0x1b7f000
        s = a
        while s > 0 and d[s - 1] != 0: s -= 1
        e = d.index(b'\0', a)
        if s in seen: continue
        seen.add(s)
        print(hex(s), d[s:e][:110])
