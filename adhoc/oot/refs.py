"""refs.py <bin> <code end hex> <target hex>...: code places that form the address (adrp+add, adrp+ldr, or bl/b to it)"""
import sys, numpy as np
binp, cend = sys.argv[1], int(sys.argv[2], 16)
code = np.frombuffer(open(binp, 'rb').read()[:cend & ~3], dtype='<u4')
pc = np.arange(len(code), dtype=np.int64) * 4
is_adrp = (code & 0x9F000000) == 0x90000000
immlo = (code >> 29) & 3; immhi = (code >> 5) & 0x7FFFF
imm = ((immhi.astype(np.int64) << 2) | immlo.astype(np.int64))
imm = np.where(imm & (1 << 20), imm - (1 << 21), imm)
page = (pc & ~0xFFF) + (imm << 12)
rd = code & 31
is_bl = (code & 0x7C000000) == 0x14000000
off26 = (code & 0x3FFFFFF).astype(np.int64); off26 = np.where(off26 & (1 << 25), off26 - (1 << 26), off26)
btarget = pc + off26 * 4
def refs(t):
    out = []
    for i in np.nonzero(is_adrp & (page == (t & ~0xFFF)))[0]:
        r = int(rd[i])
        for j in range(i + 1, min(i + 12, len(code))):
            w = int(code[j])
            if (w & 0xFFC00000) == 0x91000000 and ((w >> 5) & 31) == r and ((w >> 10) & 0xFFF) == (t & 0xFFF): out.append((j * 4, 'add')); break
            if (w & 0xFFC00000) == 0xF9400000 and ((w >> 5) & 31) == r and ((w >> 10) & 0xFFF) * 8 == (t & 0xFFF): out.append((j * 4, 'ldr')); continue
            if (w & 0xFFC00000) == 0xF9000000 and ((w >> 5) & 31) == r and ((w >> 10) & 0xFFF) * 8 == (t & 0xFFF): out.append((j * 4, 'STR')); continue
            if (w & 0xFFC00000) == 0xB9400000 and ((w >> 5) & 31) == r and ((w >> 10) & 0xFFF) * 4 == (t & 0xFFF): out.append((j * 4, 'ldrw')); continue
            if (w & 0xFFC00000) == 0xB9000000 and ((w >> 5) & 31) == r and ((w >> 10) & 0xFFF) * 4 == (t & 0xFFF): out.append((j * 4, 'STRW')); continue
            if (w & 0x7C000000) == 0x14000000 or w == 0xD65F03C0 or w == 0xD65F0FFF: break
            if (w & 0x9F00001F) == (0x90000000 | r): break
    for i in np.nonzero(is_bl & (btarget == t))[0]:
        out.append((int(i) * 4, 'bl' if int(code[i]) >> 31 else 'b'))
    return out
for a in sys.argv[3:]:
    t = int(a, 16)
    print(a + ':', ' '.join('%x(%s)' % r for r in refs(t)))
