import sys,re
lo,hi=int(sys.argv[2],16),int(sys.argv[3],16)
for l in open(sys.argv[1]):
    m=re.match(r'\s*([0-9a-f]+):\t([0-9a-f]{8})\s+\t?(.*)',l)
    if m:
        a=int(m.group(1),16)
        if a>=hi: break
        if a>=lo: print(f'{a:x}: {m.group(3).strip()}')
