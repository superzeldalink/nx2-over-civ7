import struct, sys
d = open('cache/040074a01bf12000/main.img', 'rb').read()
lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
off = int(sys.argv[3], 16)
pat = 0xF9400000 | ((off // 8) << 10)
for a in range(lo, hi, 4):
    w = struct.unpack_from('<I', d, a)[0]
    if (w & 0xFFFFFC00) == pat:
        print('%x: ldr x%d, [x%d, #0x%x]' % (a, w & 31, (w >> 5) & 31, off))
