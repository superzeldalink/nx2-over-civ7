import struct, sys
d = open('cache/040074a01bf12000/main.img', 'rb').read()
lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
tg = set(int(x, 16) for x in sys.argv[3:])
for a in range(lo, hi, 4):
    w = struct.unpack_from('<I', d, a)[0]
    t = None
    if (w & 0x7C000000) == 0x14000000:
        off = w & 0x3FFFFFF
        if off & 0x2000000: off -= 0x4000000
        t = a + off * 4
    elif (w & 0xFF000010) == 0x54000000 or (w & 0x7E000000) == 0x34000000:
        off = (w >> 5) & 0x7FFFF
        if off & 0x40000: off -= 0x80000
        t = a + off * 4
    elif (w & 0x7E000000) == 0x36000000:
        off = (w >> 5) & 0x3FFF
        if off & 0x2000: off -= 0x4000
        t = a + off * 4
    if t in tg: print('%x -> %x' % (a, t))
