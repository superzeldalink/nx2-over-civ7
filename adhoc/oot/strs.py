import sys,re
# list string references (adrp+add) in an address range, resolved to strings
d=open(sys.argv[1],'rb').read()
lo,hi=int(sys.argv[3],16),int(sys.argv[4],16)
last={}
for l in open(sys.argv[2]):
    m=re.match(r'\s*([0-9a-f]+):\t[0-9a-f]{8}\s+\t?(\w+)\t(.*)',l)
    if not m: continue
    a=int(m.group(1),16)
    if a<lo: continue
    if a>=hi: break
    op=m.group(2); args=m.group(3)
    if op=='adrp':
        mm=re.match(r'(x\d+), 0x([0-9a-f]+)',args)
        if mm: last[mm.group(1)]=int(mm.group(2),16)
    elif op=='add':
        mm=re.match(r'(x\d+), (x\d+), #0x([0-9a-f]+)',args)
        if mm and mm.group(2) in last:
            t=last[mm.group(2)]+int(mm.group(3),16)
            if 0x158e000<=t<0x2085000:
                s=d[t:t+60].split(b'\0')[0]
                if len(s)>=2 and all(32<=c<127 for c in s): print(hex(a),hex(t),s.decode())
    elif op=='bl' or op=='b':
        pass
