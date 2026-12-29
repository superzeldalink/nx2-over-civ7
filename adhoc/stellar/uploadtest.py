"""Stellar Blade's upload of its reflection probes (main+972d3f4 to 972d9c0, build 7DD1A600), run in Unicorn: as built, and with
the words of prepare.py that leave out the 128 level. Every texel of each face and level must be where the game's data has it.

  python3 -I uploadtest.py <main.img, as unnso.py makes it>
"""
import os, random, struct, sys

from unicorn import *
from unicorn.arm64_const import *

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import prepare

WORDS = [w[:3] for w in prepare.RECIPES['0400341027e14000']['words']]
img=open(sys.argv[1],'rb').read(); R=lambda n:globals()['UC_ARM64_REG_'+n]
def run(words):
    m=Uc(UC_ARCH_ARM64,UC_MODE_ARM); m.mem_map(0,0x10000000); m.mem_write(0,img)
    for a,o,n in words: m.mem_write(a,struct.pack('<I',n))
    H=0x20000000; m.mem_map(H,0x4000000); obj,cap,arr,rhi,vt,data=H,H+0x3000,H+0x4000,H+0x5000,H+0x6000,H+0x100000
    size=sum((128>>k)**2*48 for k in range(8)); random.seed(1); src=random.randbytes(size); m.mem_write(data,src)
    q=lambda a,v:m.mem_write(a,struct.pack('<Q',v))
    q(obj+0x13b8,arr); q(arr+0x10,H+0x7000); m.mem_write(cap,struct.pack('<I',128)); q(cap+0x10,data)
    q(0xe9ed5e8,rhi); q(rhi,vt); LOCK,UNL=H+0x8000,H+0x8010; q(vt+0x640,LOCK); q(vt+0x648,UNL)
    fp=H+0x90000; sp=fp-0xa0; m.reg_write(R('X29'),fp); m.reg_write(R('SP'),sp); q(fp-0x10,cap)
    for r,v in(('X27',obj),('W28',7),('W19',5)): m.reg_write(R(r),v)
    out={}; cur=[None]; buf=H+0x1000000; g=lambda r:m.reg_read(R(r)); PAD=64
    def hook(mm,a,s,_):
        if a==LOCK:
            face,slot,mip=g('W3'),g('W4'),g('W5'); stride=(128*8+PAD); mm.mem_write(g('X7'),struct.pack('<I',stride)); mm.mem_write(buf,b'\xee'*(stride*128)); assert cur[0] is None; cur[0]=(face,slot,mip,stride)
            mm.reg_write(R('X0'),buf); mm.reg_write(R('PC'),g('X30'))
        elif a==UNL:
            f,sl,mi,st=cur[0]; assert (g('W3'),g('W4'),g('W5'))==(f,sl,mi); out[f,sl,mi]=(st,bytes(mm.mem_read(buf,st*128))); cur[0]=None; mm.reg_write(R('PC'),g('X30'))
        elif a==0xc686ef0:
            mm.mem_write(g('X0'),bytes(mm.mem_read(g('X1'),g('X2')))); mm.reg_write(R('PC'),g('X30'))
    m.hook_add(UC_HOOK_CODE,hook,begin=H,end=H+0xffff); m.hook_add(UC_HOOK_CODE,hook,begin=0xc686ef0,end=0xc686ef0)
    m.emu_start(0x972d3f4,0x972d9c0); return src,out
def check(words,skip):
    src,out=run(words); at=0; n=0
    for lv in range(8):
        w=128>>lv
        for f in range(6):
            if lv>=skip:
                st,b=out.pop((f,5,lv-skip)); n+=1
                for y in range(w): assert b[y*st:y*st+w*8]==src[at+y*w*8:at+(y+1)*w*8],(lv,f,y)
                assert b[w*8:st]==b'\xee'*(st-w*8) and b[w*st:]==b'\xee'*len(b[w*st:])
            at+=w*w*8
    assert not out,out.keys(); return n
print('as built: faces/levels right:',check([],0)); print('patched:  faces/levels right:',check(WORDS,1))
