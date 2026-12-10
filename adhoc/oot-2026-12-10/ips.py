import sys, struct, glob
TOP = ''
img = open(TOP + 'cache/0400486024dec000/main.img', 'rb').read()
for at in (0x2C00934, 0x344D78, 0xC30C24, 0xC30C2C): print('main+%x in the game: %08x' % (at, struct.unpack_from('<I', img, at)[0]))
for p in glob.glob(TOP + 'sd/nx2-flow/0400486024dec000/exefs_patches/**/*', recursive=True):
    d = open(p, 'rb').read() if not p.endswith('/') and '.' in p.split('/')[-1] else None
    if d is None: print('folder', p); continue
    print(p, len(d), d[:5], d[-4:])
    o = 5; recs = []
    while d[o:o + 4] != b'EEOF' and o < len(d):
        at, n = struct.unpack_from('>IH', d, o); recs.append((at, d[o + 6:o + 6 + n])); o += 6 + n
    for at, b in recs: print('   at %x: %s' % (at, b.hex()))
    if len(sys.argv) > 1:
        out = b'IPS32'
        for at, b in recs:
            w, = struct.unpack('<I', b)
            if (w & 0xFFFFFFE0) == 0x52830000: w = 0x52818000 | (w & 31)     # movz wN, #6144 -> movz wN, #3072
            out += struct.pack('>IH', at, 4) + struct.pack('<I', w)
        out += b'EEOF'
        open(sys.argv[1], 'wb').write(out); print('written', sys.argv[1], len(out))
