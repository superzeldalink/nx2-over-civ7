import sys, struct
d = open(sys.argv[1],'rb').read()
CODE_END = 0x1b7e460
n = CODE_END // 4
words = struct.unpack_from('<%dI' % n, d, 0)
targets = set(int(x,16) for x in sys.argv[2:])
for i, w in enumerate(words):
    if (w & 0x7C000000) == 0x14000000:  # b / bl
        imm = w & 0x3FFFFFF
        if imm & (1<<25): imm -= 1<<26
        t = i*4 + imm*4
        if t in targets: print('%x: %s %x' % (i*4, 'bl' if w>>31 else 'b', t))
# also data pointers (vtables) to targets
for off in range(0x1b7f000, len(d)-8, 8):
    v = struct.unpack_from('<Q', d, off)[0]
    if v in targets: print('data %x -> %x' % (off, v))
