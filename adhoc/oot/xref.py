import sys,re
# find adrp+add pairs resolving to target addresses
targets={int(a,16) for a in sys.argv[2:]}
last={}
for l in open(sys.argv[1]):
    m=re.match(r'\s*([0-9a-f]+):\t[0-9a-f]{8}\s+\t?(\w+)\t(.*)',l)
    if not m: continue
    a=int(m.group(1),16); op=m.group(2); args=m.group(3)
    if op=='adrp':
        mm=re.match(r'(x\d+), 0x([0-9a-f]+)',args)
        if mm: last[mm.group(1)]=(int(mm.group(2),16),a)
    elif op=='add':
        mm=re.match(r'(x\d+), (x\d+), #0x([0-9a-f]+)',args)
        if mm and mm.group(2) in last:
            base,at=last[mm.group(2)]
            if a-at<=64 and base+int(mm.group(3),16) in targets: print(hex(a),hex(base+int(mm.group(3),16)))
    elif op=='adr':
        mm=re.match(r'(x\d+), 0x([0-9a-f]+)',args)
        if mm and int(mm.group(2),16) in targets: print(hex(a),'adr',mm.group(2))
