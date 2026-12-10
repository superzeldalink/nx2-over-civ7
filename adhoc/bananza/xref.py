import sys, struct
d = open(sys.argv[1],'rb').read()
CODE_END = 0x1b7e460
targets = [int(x,16) for x in sys.argv[2:]]
tset = set(targets)
n = CODE_END // 4
words = struct.unpack_from('<%dI' % n, d, 0)
# track adrp per register in a small window
for i, w in enumerate(words):
    if (w & 0x9F000000) == 0x90000000:  # adrp
        rd = w & 31
        immlo = (w >> 29) & 3; immhi = (w >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= 1 << 21
        page = ((i*4) & ~0xFFF) + (imm << 12)
        for j in range(i+1, min(i+8, n)):
            w2 = words[j]
            if (w2 & 0xFFC00000) == 0x91000000 and ((w2 >> 5) & 31) == rd:  # add x, x, #imm
                t = page + ((w2 >> 10) & 0xFFF)
                if t in tset: print('%x -> %x (add at %x)' % (i*4, t, j*4))
                if (w2 & 31) == rd: break
            elif (w2 & 31) == rd and (w2 & 0x9F000000) == 0x90000000: break
