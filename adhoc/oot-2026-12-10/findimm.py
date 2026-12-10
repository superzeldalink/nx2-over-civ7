# places where a register gets a given 32-bit value by movz (+movk), by scanning the code
import sys, struct
img = open(sys.argv[1], 'rb').read()
code_end = int(sys.argv[2], 16)
want = [int(x, 0) for x in sys.argv[3:]]
for off in range(0, code_end - 4, 4):
    w, = struct.unpack_from('<I', img, off)
    # movz w/x
    if (w & 0x7f800000) == 0x52800000:
        rd = w & 31; hw = (w >> 21) & 3; v = ((w >> 5) & 0xffff) << (16 * hw)
        w2, = struct.unpack_from('<I', img, off + 4)
        if (w2 & 0x7f800000) == 0x72800000 and (w2 & 31) == rd:
            hw2 = (w2 >> 21) & 3; v2 = ((w2 >> 5) & 0xffff) << (16 * hw2)
            v = (v & ~(0xffff << (16 * hw2))) | v2
            if v in want: print('%x: movz+movk r%d = %#x (%d)' % (off, rd, v, v))
        elif v in want:
            print('%x: movz r%d = %#x (%d)' % (off, rd, v, v))
