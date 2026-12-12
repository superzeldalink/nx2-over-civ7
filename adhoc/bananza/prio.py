import struct, sys
d = open('cache/040074a01bf12000/main.img', 'rb').read()
CODE_END = 0x1b7e460
want = int(sys.argv[1])
lo = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else CODE_END
n = 0
for a in range(lo, hi, 4):
    w = struct.unpack_from('<I', d, a)[0]
    if (w & 0xFFE00000) == 0x52800000 and ((w >> 5) & 0xFFFF) == want:
        n += 1
        if n <= 80: print('%x: mov w%d, #%d' % (a, w & 31, want))
print(n, 'in all')
