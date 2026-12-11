"""Service names an image builds in registers (mov/movk of ASCII), as sm requests carry them.
    python3 -I svcnames.py <image> [text size hex]"""
import struct, sys, collections
img = open(sys.argv[1], 'rb').read()
end = int(sys.argv[2], 16) if len(sys.argv) > 2 else len(img)
found = collections.Counter()
regs = {}
def ok(v):
    b = v.to_bytes(8, 'little').rstrip(b'\0')
    return len(b) >= 2 and all(c in b'abcdefghijklmnopqrstuvwxyz0123456789:-_' for c in b) and b[:1].isalpha(), b
for i in range(0, end - 4, 4):
    w = struct.unpack_from('<I', img, i)[0]
    rd = w & 31
    if (w & 0x7f800000) == 0x52800000 and (w >> 31):  # movz x
        hw = (w >> 21) & 3; imm = (w >> 5) & 0xffff
        regs[rd] = (i, imm << (16 * hw))
    elif (w & 0x7f800000) == 0x72800000 and (w >> 31):  # movk x
        hw = (w >> 21) & 3; imm = (w >> 5) & 0xffff
        if rd in regs and i - regs[rd][0] <= 16:
            v = regs[rd][1] & ~(0xffff << (16 * hw)) | (imm << (16 * hw))
            regs[rd] = (i, v)
            good, b = ok(v)
            if good and len(b) >= 3: found[(b, i)] += 1
names = collections.Counter()
where = {}
for (b, i), c in found.items():
    names[b] += 1; where.setdefault(b, i)
for b, c in sorted(names.items(), key=lambda x: -x[1])[:80]: print(c, b, hex(where[b]))
