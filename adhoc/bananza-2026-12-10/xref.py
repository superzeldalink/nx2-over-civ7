import sys, struct
d = open(sys.argv[1], 'rb').read()
CODE_END = 0x1b7e460
targets = {}
for x in sys.argv[2:]:
    a = int(x, 16); e = d.index(b'\0', a); targets[a] = d[a:e].decode('latin1')
n = CODE_END // 4
words = struct.unpack_from('<%dI' % n, d, 0)
for i, w in enumerate(words):
    if (w & 0x9F000000) == 0x90000000:
        rd = w & 31
        imm = (((w >> 5) & 0x7FFFF) << 2) | ((w >> 29) & 3)
        if imm & (1 << 20): imm -= 1 << 21
        page = ((i * 4) & ~0xFFF) + (imm << 12)
        for j in range(i + 1, min(i + 8, n)):
            w2 = words[j]
            if (w2 & 0xFFC00000) == 0x91000000 and ((w2 >> 5) & 31) == rd:
                t = page + ((w2 >> 10) & 0xFFF)
                if t in targets: print('%x: %s' % (j * 4, targets[t]))
                if (w2 & 31) == rd: break
            elif (w2 & 31) == rd and (w2 & 0x9F000000) == 0x90000000: break
# data pointers
for off in range(0x1b7f000, len(d) - 8, 8):
    v = struct.unpack_from('<Q', d, off)[0]
    if v in targets: print('data %x -> %s' % (off, targets[v]))
