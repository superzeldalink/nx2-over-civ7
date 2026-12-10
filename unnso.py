"""unnso.py <nso> <out image>: the NSO's memory image"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nso
img, bid, segs, bss = nso.image(open(sys.argv[1], 'rb').read())
open(sys.argv[2], 'wb').write(img)
print('build', bid, 'segments', [(hex(a), hex(s)) for a, s in segs], 'bss', hex(bss))
