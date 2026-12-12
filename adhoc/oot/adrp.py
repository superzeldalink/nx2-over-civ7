# every place in code that makes the address <target> with adrp+add (or adrp+ldr), by scanning
import sys, struct
img = open(sys.argv[1], 'rb').read()
code_end = int(sys.argv[2], 16)
targets = [int(x, 16) for x in sys.argv[3:]]
tset = set(targets)
pages = {}
for off in range(0, code_end, 4):
    w, = struct.unpack_from('<I', img, off)
    if (w & 0x9f000000) == 0x90000000:  # adrp
        rd = w & 31
        immlo = (w >> 29) & 3; immhi = (w >> 5) & 0x7ffff
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= 1 << 21
        page = (off & ~0xfff) + (imm << 12)
        # look ahead up to 6 instructions for add rd', rd, #imm
        for k in range(1, 7):
            w2, = struct.unpack_from('<I', img, off + 4*k)
            if (w2 & 0xffc00000) == 0x91000000 and ((w2 >> 5) & 31) == rd:
                a = page + ((w2 >> 10) & 0xfff)
                if a in tset: print('%x: adrp+add -> %x' % (off, a))
                break
