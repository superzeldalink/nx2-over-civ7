import sys, struct
img = open(sys.argv[1], 'rb').read()
target = int(sys.argv[2], 16)
end = int(sys.argv[3], 16) if len(sys.argv) > 3 else len(img)
for at in range(0, min(end, len(img) - 3), 4):
    w, = struct.unpack_from('<I', img, at)
    if (w & 0xfc000000) in (0x94000000, 0x14000000):
        off = w & 0x3ffffff
        if off & 0x2000000:
            off -= 0x4000000
        if at + off * 4 == target:
            print('%x %s' % (at, 'bl' if w >> 26 == 0x25 else 'b'))
