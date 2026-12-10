import sys, struct
d=open('/tmp/claude-1000/s/225278410674/scratchpad/bananza/game/main.img','rb').read()
def strs_near(a, back=0x400, fwd=0x400):
    out=[]
    for i in range((a-back)//4*4, a+fwd, 4):
        w=struct.unpack_from('<I',d,i)[0]
        if (w&0x9F000000)==0x90000000:
            rd=w&31; imm=(((w>>5)&0x7FFFF)<<2)|((w>>29)&3)
            if imm&(1<<20): imm-=1<<21
            page=(i&~0xFFF)+(imm<<12)
            w2=struct.unpack_from('<I',d,i+4)[0]
            if (w2&0xFFC00000)==0x91000000 and ((w2>>5)&31)==rd:
                t=page+((w2>>10)&0xFFF)
                if 0x1b7f000<=t<0x21f9000:
                    e=d.find(b'\0',t)
                    s=d[t:e]
                    if 3<len(s)<80 and all(32<=c<127 for c in s): out.append((i,s.decode()))
    return out
for a in sys.argv[1:]:
    a=int(a,16); print(hex(a), [(hex(i),s) for i,s in strs_near(a)][:14])
