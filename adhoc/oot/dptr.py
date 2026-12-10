import sys,struct
d=open(sys.argv[1],'rb').read()
def s_at(t):
    if 0x158e000<=t<0x2085000:
        s=d[t:t+80].split(b'\0')[0]
        if len(s)>=1 and all(32<=c<127 for c in s): return s.decode()
    return None
for a in sys.argv[2:]:
    t=int(a,16); pat=struct.pack('<Q',t); i=0x158e000
    while True:
        i=d.find(pat,i)
        if i<0: break
        if i%8==0:
            print(f'ptr to {t:x} at {i:x}')
            for k in range(-8,24):
                v=struct.unpack_from('<Q',d,i+k*8)[0]; s=s_at(v)
                print(f'   {i+k*8:x}: {v:16x} {s if s else ""}')
        i+=1
