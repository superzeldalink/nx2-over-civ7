import struct
d = open('cache/040074a01bf12000/main.img', 'rb').read()
CODE_END = 0x1b7e460
def u32(a): return struct.unpack_from('<I', d, a)[0]
def is_ldr(w, off):  # ldr xT, [xN, #off]
    return (w & 0xFFC00000) == 0xF9400000 and ((w >> 10) & 0xFFF) == off // 8
hits = []
for a in range(0, CODE_END - 16, 4):
    w = u32(a)
    if not is_ldr(w, 0x78): continue
    rt = w & 31
    for k in range(1, 5):
        x = u32(a + 4 * k)
        if is_ldr(x, 8) and ((x >> 5) & 31) == rt:
            hits.append((a, a + 4 * k, x & 31)); break
        # stop if rt overwritten by another load
        if (x & 31) == rt and (x & 0xFF000000) in (0xF9000000 & 0, ): break
print(len(hits), 'places load [[x+0x78]+8]')
for a, b, r in hits: print('%x %x x%d' % (a, b, r))
